"""Registry projection must not infer arbitrary strategy/FM compatibility or execute code."""
from pathlib import Path

import pytest

from src.control_plane.research_capabilities import research_capabilities
from src.control_plane.research_capabilities import _computed_reads
import ast


def fixture_registry(tmp_path):
    strategies = tmp_path / "src/strategies"
    strategies.mkdir(parents=True)
    (strategies / "strategy_orchestrator.py").write_text(
        "from strategies.example import Example\n_STRATEGY_CLASSES: dict = {'S1': Example}\n", encoding="utf-8")
    (strategies / "example.py").write_text(
        '"""S1 — Example"""\nraise RuntimeError("must not import strategy")\n'
        'def compute(self, features):\n'
        '    f = lambda k: self._x(features, k)\n'
        '    # body_size in a comment is not a consumer binding\n'
        '    return f("rsi_14")\n', encoding="utf-8")
    formulas = tmp_path / "configs/formulas"
    formulas.mkdir(parents=True)
    (formulas / "market_ontology.yaml").write_text(
        'rolling_indicators:\n  rsi_14:\n    id: FM-042\n    active: true\n'
        '    lifecycle: registered\n    impl: feature_pipeline.compute_indicators\n'
        'primitives:\n  body_size:\n    id: FM-001\n    lifecycle: consumable\n'
        '    impl: candle_math.body_size\n', encoding="utf-8")
    return tmp_path


def test_only_verified_binding_is_offered_without_executing_source(tmp_path):
    root = fixture_registry(tmp_path)
    before = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
    payload = research_capabilities(root)
    assert payload['ok'] is True
    binding = payload['strategies'][0]['bindings'][0]
    assert binding['fm_id'] == 'FM-042'
    assert binding['evidence'] == [{'kind': 'literal feature read', 'line': 6, 'field': 'rsi_14'}]
    assert all(p.read_bytes() == content for p, content in before.items())
    rsi = next(f for f in payload['formulas'] if f['id'] == 'FM-042')
    assert rsi['implementation_resolved'] is True
    assert [m['id'] for m in payload['methods'] if m['available']] == ['registered_design','account_backtest','scanner_results','holdout']


def test_source_edits_change_provenance_and_missing_registry_fails_closed(tmp_path):
    root = fixture_registry(tmp_path)
    before = research_capabilities(root)
    path = root / 'src/strategies/example.py'
    path.write_text(path.read_text(encoding='utf-8') + '\n# changed\n', encoding='utf-8')
    assert before['strategies'][0]['source_sha256'] != research_capabilities(root)['strategies'][0]['source_sha256']
    (root / 'src/strategies/strategy_orchestrator.py').write_text('_STRATEGY_CLASSES = {}', encoding='utf-8')
    with pytest.raises(ValueError, match='unavailable'):
        research_capabilities(root)


def test_rule_evidence_projects_source_and_active_settings_without_imports():
    payload = research_capabilities()
    s2 = next(s for s in payload['strategies'] if s['id'] == 'S2')
    rules = s2['rules']
    assert 'BUY conditions (all required)' in rules['description']
    assert 'optional bonuses' in rules['description']
    assert 'def compute(' in rules['compute_source']
    assert 'rsi < rsi_os' in rules['compute_source']
    import json
    from src.control_plane.research_capabilities import ROOT
    config = json.loads((ROOT / payload['identity_context']['source']).read_text(encoding='utf-8'))
    assert rules['settings'] == [{'section': 'strategy_engine.s02_mean_reversion', 'available': True,
                                  'values': config['strategy_engine']['s02_mean_reversion']}]
    assert {row['id'] for row in payload['conditions']} == {'configured_rule', 'custom_rules'}
    s11 = next(s for s in payload['strategies'] if s['id'] == 'S11')
    assert s11['rules']['settings'][0]['section'] == 'strategy_engine.s11_zone_retest'


def test_missing_rule_configuration_is_explicit_and_strategy_is_never_imported(tmp_path):
    root = fixture_registry(tmp_path)
    path = root / 'src/strategies/example.py'
    path.write_text(path.read_text(encoding='utf-8') +
                    '\ndef settings():\n    return load_strategy_cfg("example", (), "Example")\n', encoding='utf-8')
    rules = research_capabilities(root)['strategies'][0]['rules']
    assert rules['description'] == 'S1 — Example'
    assert rules['settings'] == [{'section': 'strategy_engine.example', 'available': False, 'values': None}]
    assert rules['compute_source'] is None  # fixture has no registered class implementation


def test_live_registry_ids_and_binding_targets_are_consistent():
    payload = research_capabilities()
    ids = {f['id'] for f in payload['formulas']}
    assert len(ids) == len(payload['formulas'])
    assert len({s['id'] for s in payload['strategies']}) == len(payload['strategies'])
    assert all(b['fm_id'] in ids for s in payload['strategies'] for b in s['bindings'])
    assert all(b['evidence'] for s in payload['strategies'] for b in s['bindings'])
    assert all(len(s['source_sha256']) == 64 for s in payload['strategies'])
    assert payload['identity_context']['status'] == 'resolved'
    for candidate in payload['formulas']:
        if candidate['identity_status'] == 'NOT_SELECTED_BY_CONFIG':
            assert candidate['selectable'] is False
    assert next(f for f in payload['formulas'] if f['id'] == 'FM-042')['selectable'] is True


def test_s11_computed_zone_reads_are_bound_without_evaluating_expressions():
    payload = research_capabilities()
    s11 = next(s for s in payload['strategies'] if s['id'] == 'S11')
    computed = {item['fm_id'] for item in s11['bindings'] if any(e['kind'] == 'computed feature read from literal enumeration' for e in item['evidence'])}
    assert {'FM-075','FM-076','FM-077','FM-078','FM-097','FM-098','FM-099','FM-100'} <= computed
    malicious = ast.parse("_ZONES = dangerous()\nresult = sum(f(z + '_present') for z in _ZONES)")
    assert _computed_reads(malicious, {'f'}) == {}


def test_explicit_registered_resolution_binds_its_exact_fm_identity():
    payload = research_capabilities()
    s4 = next(s for s in payload['strategies'] if s['id'] == 'S4')
    fm030 = next(binding for binding in s4['bindings'] if binding['fm_id'] == 'FM-030')
    assert any(e['kind'] == 'explicit registered FM resolution' for e in fm030['evidence'])
    assert fm030['selection_basis'] == 'explicit_callable'
    assert fm030['selectable'] is True


def test_qualified_callable_alias_is_resolved_without_executing_source(tmp_path):
    root = fixture_registry(tmp_path)
    path = root / 'src/strategies/example.py'
    path.write_text(path.read_text(encoding='utf-8') + '\nfrom features.candle_math import body_size as geometry\ndef size():\n    return geometry(2, 1)\n', encoding='utf-8')
    payload = research_capabilities(root)
    binding = next(b for b in payload['strategies'][0]['bindings'] if b['fm_id'] == 'FM-001')
    assert binding['selection_basis'] == 'explicit_callable'
    assert any(e.get('callable') == 'features.candle_math.body_size' for e in binding['evidence'])


@pytest.mark.parametrize('basis,sweep,selected,unselected', [
    ('atr_absolute','e01_lifecycle',{'FM-030','FM-031','FM-090','FM-095'},{'FM-022','FM-023','FM-058','FM-021'}),
    ('atr_relative','latest_unconsumed',{'FM-022','FM-023','FM-058','FM-021'},{'FM-030','FM-031','FM-090','FM-095'}),
])
def test_runtime_selectors_resolve_identity_without_editing_ontology(tmp_path,basis,sweep,selected,unselected):
    import json
    from src.control_plane.research_capabilities import ROOT
    from features.formula_registry import load_ontology
    import shutil
    root = tmp_path
    (root / 'src/strategies').mkdir(parents=True)
    for path in (ROOT / 'src/strategies').glob('*.py'):
        shutil.copyfile(path, root / 'src/strategies' / path.name)
    (root / 'configs/formulas').mkdir(parents=True)
    shutil.copyfile(ROOT / 'configs/formulas/market_ontology.yaml', root / 'configs/formulas/market_ontology.yaml')
    (root / 'configs/production').mkdir()
    (root / 'configs/production/ACTIVE_VERSION').write_text('test', encoding='utf-8')
    config = {'feature_pipeline': {'normalization_basis':basis,'sweep_semantics':sweep}}
    (root / 'configs/production/test.json').write_text(json.dumps(config), encoding='utf-8')
    before=(root / 'configs/formulas/market_ontology.yaml').read_bytes()
    payload = research_capabilities(root)
    by_id={f['id']:f for f in payload['formulas']}
    assert all(by_id[fid]['identity_status']=='SELECTED_BY_CONFIG' for fid in selected)
    assert all(by_id[fid]['selectable'] is False for fid in unselected)
    assert all(by_id[fid]['runtime_fields'] for fid in selected if by_id[fid]['replaces'])
    assert (root / 'configs/formulas/market_ontology.yaml').read_bytes()==before
