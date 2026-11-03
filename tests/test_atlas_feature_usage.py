"""Atlas references must preserve source uncertainty rather than certify by name."""
from pathlib import Path
import importlib.util
import json
import re

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('atlas_feature_usage', ROOT / 'scripts/atlas_update.py')
atlas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atlas)


def _row(fid, name, aliases=(), impl=None):
    return {'id': fid, 'name': name, 'aliases': list(aliases),
            'spec': {'impl': impl} if impl else {}}


def _source_tree(tmp_path, body):
    path = tmp_path / 'src/strategies'
    path.mkdir(parents=True)
    (path / 'strategy_orchestrator.py').write_text(
        'from strategies.s01_test import Strategy\n_STRATEGY_CLASSES: dict = {"S1": Strategy}\n', encoding='utf-8')
    (path / 'base_strategy.py').write_text(
        'class BaseStrategy:\n'
        '    def _trend(self, features):\n        return features["trend_bias"]\n', encoding='utf-8')
    (path / 's01_test.py').write_text(body, encoding='utf-8')
    return tmp_path


def test_alias_and_ambiguous_names_never_become_confirmed_links(tmp_path):
    root = _source_tree(tmp_path, 'class Strategy:\n    def compute(self, features, candle):\n'
                        '        return features["old"], features["same"], features["unique"]\n')
    result = atlas.collect_strategy_usage(root, [_row('FM-001', 'new', ['old']),
        _row('FM-002', 'same'), _row('FM-003', 'same'), _row('FM-004', 'unique')])
    assert {item['fm_id'] for item in result['evidence']} == {'FM-004'}
    assert {item['resolution'] for item in result['unresolved']} == {'AMBIGUOUS', 'UNRESOLVED_OR_ALIAS_ONLY'}


def test_current_helper_walk_keeps_strict_and_inherited_reads(tmp_path):
    root = _source_tree(tmp_path, 'class Strategy:\n    def compute(self, features, candle):\n'
        '        f = lambda k: self._x(features, k)\n'
        '        return f("body_ratio"), self._trend(features), candle["close"]\n')
    result = atlas.collect_strategy_usage(root, [_row('FM-001', 'body_ratio'),
        _row('FM-002', 'trend_bias'), _row('FM-003', 'close')])
    assert {item['fm_id'] for item in result['evidence']} == {'FM-001', 'FM-002', 'FM-003'}
    assert any(item['path'].endswith('base_strategy.py') for item in result['evidence'])


def test_source_is_not_imported_and_dynamic_keys_remain_unresolved(tmp_path):
    root = _source_tree(tmp_path, 'raise RuntimeError("must never import strategy")\nclass Strategy:\n'
        '    def compute(self, features, candle):\n        return features[key]\n')
    result = atlas.collect_strategy_usage(root, [_row('FM-001', 'anything')])
    assert not result['evidence']
    assert result['unresolved'][0]['resolution'].startswith('DYNAMIC_KEY')


def test_declared_callable_reference_keeps_import_alias(tmp_path):
    root = _source_tree(tmp_path, 'from features.reward_bracket import reward_risk_clears as gate\n'
        'class Strategy:\n    def compute(self, features, candle):\n        return gate(1, 2, 3, 4)\n')
    result = atlas.collect_strategy_usage(root, [_row('FM-129', 'gate', impl='reward_bracket.reward_risk_clears')])
    assert result['evidence'][0]['fm_id'] == 'FM-129'
    assert result['evidence'][0]['relation'] == 'DECLARED_CALLABLE_REFERENCE'


def test_multi_key_declaration_preserves_each_explicit_key():
    row = _row('FM-001', 'packet')
    row['spec']['lineage'] = {'vector_key': ['left', 'right']}
    assert atlas.declared_keys(row) == {'packet', 'left', 'right'}


def test_shipped_column_matches_current_sources_and_all_three_scopes():
    content = atlas.ATLAS.read_text(encoding='utf-8')
    data = json.loads(re.search(r'<script id="atlas-data" type="application/json">(.*?)</script>', content, re.S)[1])
    expected = atlas.collect_strategy_usage(ROOT, [row for row in data['registry'] if row['id'].startswith('FM-')])
    assert data['strategy_usage_review']['evidence'] == expected['evidence']
    assert data['strategy_usage_review']['unresolved'] == expected['unresolved']
    for key, digest in expected['sources'].items():
        assert data['strategy_usage_review']['sources'][key] == digest
    assert len(expected['strategies']) == 17
    for collection in ('features', 'registry', 'stateful'):
        for row in data[collection]:
            sites = [site for site in expected['evidence'] if site['fm_id'] == row['id']]
            assert row['strategy_evidence'] == sites
            assert set(row['strategies']) == {site['strategy'] for site in sites}
            assert row['strategy_candidates'] == [site for site in expected['unresolved']
                                                 if row['id'] in site.get('candidate_ids', [])]
    assert data['feature_column_summary']['state_labels'] == sum(len(row['states']) for row in data['stateful'])
    assert content.count('id="feature-usage-summary"') == 1
    import yaml
    resolver = yaml.safe_load((ROOT / 'configs/formulas/market_crt_states.yaml').read_text(encoding='utf-8'))
    assert data['resolver_states'] == resolver['states']
    assert data['feature_state_references'] == resolver['feature_states']


def test_regeneration_is_idempotent_for_column_and_does_not_drop_usage():
    content = atlas.ATLAS.read_text(encoding='utf-8')
    data = json.loads(re.search(r'<script id="atlas-data" type="application/json">(.*?)</script>', content, re.S)[1])
    data, regenerated = atlas.refresh_measurement_contracts(data, content)
    data, regenerated = atlas.refresh_feature_usage(data, regenerated)
    assert regenerated.count('id="feature-usage-summary"') == 1
    body = next(row for row in data['features'] if row['name'] == 'body_ratio')
    assert {'S6', 'S8', 'S10'} <= set(body['strategies'])
    assert 'No bounded source link recorded; not proof of non-use' in regenerated
