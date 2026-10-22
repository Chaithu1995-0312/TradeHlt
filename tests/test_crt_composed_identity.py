"""The composed CRT declaration is explicit, closed, and grants no activation."""
import ast
from copy import deepcopy
from pathlib import Path

import pytest

from config_layer.crt_identity_schema import (
    CRTIdentityError, DEFAULT_IDENTITY_PATH, derive_composed_constructor_id,
    derive_constructor_id, load_crt_identity_yaml, validate_crt_identity,
)

ROOT = Path(__file__).resolve().parents[1]


def _doc():
    return deepcopy(load_crt_identity_yaml(DEFAULT_IDENTITY_PATH))


def _composed(doc):
    return doc['identity']['constructors']['composed']


def test_registered_composition_has_named_bindings_and_no_eligibility_grant():
    doc = _doc()
    identity = validate_crt_identity(doc)
    composed = _composed(doc)
    assert identity['version'] == 2
    assert set(identity['constructors']) == {'engine', 'resolver', 'composed'}
    assert composed['capability_scope'] == 'engine_composition'
    assert composed['capabilities']['runtime_eligible'] is False
    assert len(composed['capabilities']['blocking_gaps']) == 4
    assert composed['parameterization']['constructor_id'] == derive_composed_constructor_id(composed)
    assert set(composed['states']) == set(identity['states'])
    assert [name for name, record in identity['constructors'].items()
            if record['capabilities']['runtime_eligible']] == ['engine']


def test_legacy_revision_remains_readable_with_unchanged_constructor_ids():
    doc = _doc()
    del doc['identity']['constructors']['composed']
    doc['identity']['version'] = 1
    identity = validate_crt_identity(doc)
    for name in ('engine', 'resolver'):
        param = identity['constructors'][name]['parameterization']
        assert param['constructor_id'] == derive_constructor_id(param)


def test_native_and_replay_profiles_match_the_real_constructor_contract():
    from config_layer.crt_constructor import CRTConstructor, STRUCTURAL_STATES
    from config_layer.crt_construction_schema import load_construction_policy
    from tests.helpers.crt_config import crt_engine_for_test
    composed = _composed(_doc())
    routes = composed['parameterization']['invocation']['routes']
    policy = load_construction_policy()
    for route in routes.values():
        assert route['decider'] in policy['profiles'][route['profile']]['deciders']
    assert routes['shared_native']['decider'] != routes['recorded_replay']['decider']
    assert routes['recorded_replay']['source_profile'] == routes['shared_native']['profile']
    native = crt_engine_for_test()
    native.constructor = CRTConstructor(native, profile=routes['shared_native']['profile'])
    adapter = native.enable_shared_construction_resolver()
    assert adapter.constructor is native.constructor
    assert adapter.context is native.state.setup
    structural = {name for name, binding in composed['states'].items()
                  if binding['owner'] == 'shared_constructor'}
    assert structural == {state.name for state in STRUCTURAL_STATES}


def _resolve_declared_symbol(source):
    parts = source.split('.')
    for split in range(len(parts), 0, -1):
        path = ROOT / 'src' / Path(*parts[:split]).with_suffix('.py')
        if not path.is_file():
            continue
        node = ast.parse(path.read_text(encoding='utf-8'))
        for symbol in parts[split:]:
            matches = []
            for member in node.body:
                if isinstance(member, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and member.name == symbol:
                    matches.append(member)
                if isinstance(member, ast.Assign) and any(isinstance(t, ast.Name) and t.id == symbol for t in member.targets):
                    matches.append(member)
                if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name) and member.target.id == symbol:
                    matches.append(member)
            assert len(matches) == 1, source
            node = matches[0]
        return
    pytest.fail('No registered implementation exists: ' + source)


def test_every_declared_service_and_route_source_exists_in_canonical_code():
    composed = _composed(_doc())
    sources = {node['source'] for node in composed['dependencies'].values()}
    construction = composed['parameterization']['construction']
    sources.update(construction[key] for key in ('constructor_source', 'transition_ops_source', 'setup_context_source'))
    for route in composed['parameterization']['invocation']['routes'].values():
        sources.update(route[key] for key in ('entry_point', 'adapter', 'source_reader', 'schedule', 'commit_source') if key in route)
    for source in sources:
        _resolve_declared_symbol(source)
    policy_path, policy_key = construction['policy_source'].split(':')
    import yaml
    assert policy_key in yaml.safe_load((ROOT / policy_path).read_text(encoding='utf-8'))


def test_declaration_hash_is_order_independent_but_covers_dependency_edges():
    doc = _doc()
    composed = _composed(doc)
    original = derive_composed_constructor_id(composed)
    composed['dependencies'] = dict(reversed(list(composed['dependencies'].items())))
    for node in composed['dependencies'].values():
        node['requires'].reverse()
    assert derive_composed_constructor_id(composed) == original
    composed['dependencies']['reset']['requires'].append('confirmation')
    assert derive_composed_constructor_id(composed) != original
    with pytest.raises(CRTIdentityError, match='manifest hash'):
        validate_crt_identity(doc)
    composed['parameterization']['constructor_id'] = derive_composed_constructor_id(composed)
    variant = deepcopy(composed)
    for route in variant["parameterization"]["invocation"]["routes"].values():
        route["entry_semantics"] = "approval_bar_close"
    composed["entry_variants"]["approval_bar_close"]["constructor_id"] = derive_composed_constructor_id(variant)
    validate_crt_identity(doc)


def test_gap_evidence_is_governance_status_not_construction_identity():
    doc = _doc()
    composed = _composed(doc)
    original = composed['parameterization']['constructor_id']
    composed['capabilities']['blocking_gaps'][0]['evidence'] += ' (reviewed declaration-only)'
    assert derive_composed_constructor_id(composed) == original
    validate_crt_identity(doc)


@pytest.mark.parametrize('case,match', [
    ('unknown_constructor', 'unknown/forbidden'), ('missing_registration', 'revision 2'),
    ('unknown_field', 'unknown/forbidden'), ('standalone_scope', 'no standalone'),
    ('state_owner', 'state owner'), ('state_reference', 'binding reference'), ('missing_state', 'every identity state'),
    ('duplicate_coverage', 'capability coverage'), ('unknown_service', 'registered services'),
    ('service_owner', 'service owner'), ('service_source', 'service owner'),
    ('unknown_dependency', 'unknown dependency'), ('duplicate_dependency', 'duplicate'),
    ('missing_dependency', 'required dependencies'), ('cycle', 'cycle'),
    ('native_profile', 'route contract'), ('replay_source_profile', 'route contract'),
    ('replay_entry', 'route contract'), ('execution_identity', 'execution constructor identity'),
    ('unknown_parameter', 'unknown/forbidden'), ('bad_hash', 'manifest hash'),
    ('missing_gap', 'required eligibility gaps'), ('duplicate_gap', 'duplicate'),
    ('empty_gap_evidence', 'non-empty'), ('eligibility', 'runtime_eligible'),
])
def test_composition_rejects_incoherent_or_unsupported_declarations(case, match):
    doc = _doc()
    composed = _composed(doc)
    deps = composed['dependencies']
    param = composed['parameterization']
    if case == 'unknown_constructor':
        doc['identity']['constructors']['unvalidated'] = {}
    elif case == 'missing_registration':
        del doc['identity']['constructors']['composed']
    elif case == 'unknown_field':
        composed['eval'] = 'arbitrary_callable'
    elif case == 'standalone_scope':
        composed['capability_scope'] = 'standalone_resolver'
    elif case == 'state_owner':
        composed['states']['EXECUTION']['owner'] = 'shared_constructor'
    elif case == 'state_reference':
        composed['states']['RETEST']['binding_ref'] = 'identity.constructors.engine.states.RANGE'
    elif case == 'missing_state':
        del composed['states']['RANGE']
    elif case == 'duplicate_coverage':
        composed['capabilities']['covers_states'].append('RANGE')
    elif case == 'unknown_service':
        deps['local_execution_model'] = deepcopy(deps['trade_geometry'])
    elif case == 'service_owner':
        deps['trade_geometry']['owner'] = 'resolver'
    elif case == 'service_source':
        deps['trade_geometry']['source'] = '__import__(untrusted)'
    elif case == 'unknown_dependency':
        deps['confirmation']['requires'].append('unregistered')
    elif case == 'duplicate_dependency':
        deps['confirmation']['requires'].append('setup_memory')
    elif case == 'missing_dependency':
        deps['trade_geometry']['requires'].remove('risk_approval')
    elif case == 'cycle':
        deps['setup_memory']['requires'] = ['construction']
    elif case == 'native_profile':
        param['invocation']['routes']['shared_native']['profile'] = 'engine_compatible'
    elif case == 'replay_source_profile':
        param['invocation']['routes']['recorded_replay']['source_profile'] = 'engine_compatible'
    elif case == 'replay_entry':
        param['invocation']['routes']['recorded_replay']['entry_semantics'] = 'resting_order'
    elif case == 'execution_identity':
        param['construction']['execution_constructor_id'] = '0' * 64
    elif case == 'unknown_parameter':
        param['construction']['local_formula'] = 'unregistered'
    elif case == 'bad_hash':
        param['constructor_id'] = '0' * 64
    elif case == 'missing_gap':
        composed['capabilities']['blocking_gaps'].pop()
    elif case == 'duplicate_gap':
        composed['capabilities']['blocking_gaps'].append(deepcopy(composed['capabilities']['blocking_gaps'][0]))
    elif case == 'empty_gap_evidence':
        composed['capabilities']['blocking_gaps'][0]['evidence'] = ''
    else:
        composed['capabilities']['runtime_eligible'] = True
    with pytest.raises(CRTIdentityError, match=match):
        validate_crt_identity(doc)

@pytest.mark.parametrize("revision", [0, 3, True, "2"])
def test_unsupported_or_non_integer_revision_is_rejected(revision):
    doc = _doc()
    doc["identity"]["version"] = revision
    with pytest.raises(CRTIdentityError, match="supported declaration revision"):
        validate_crt_identity(doc)


def test_mapping_gap_is_closed_but_each_remaining_eligibility_gap_is_required():
    doc = _doc()
    composed = _composed(doc)
    gaps = composed['capabilities']['blocking_gaps']
    expected = {'GAP-COMPOSED-001', 'GAP-COMPOSED-002', 'GAP-COMPOSED-004', 'GAP-COMPOSED-005'}
    assert {gap['id'] for gap in gaps} == expected
    assert composed['capabilities']['runtime_eligible'] is False
    for gap_id in expected:
        changed = deepcopy(doc)
        target = _composed(changed)
        target['capabilities']['blocking_gaps'] = [g for g in target['capabilities']['blocking_gaps'] if g['id'] != gap_id]
        with pytest.raises(CRTIdentityError, match='required eligibility gaps'):
            validate_crt_identity(changed)


def test_older_revision_two_documents_retaining_the_closed_mapping_gap_remain_readable():
    doc = _doc()
    composed = _composed(doc)
    original = composed['parameterization']['constructor_id']
    composed['capabilities']['blocking_gaps'].append({
        'id': 'GAP-COMPOSED-003', 'capability': 'execution_semantic_mapping',
        'summary': 'Historical declaration before conditional mapping closure.',
        'evidence': 'CH-crt-b6d-execution-mapping retains the prior gap entry.',
    })
    validate_crt_identity(doc)
    assert derive_composed_constructor_id(composed) == original

def test_confirmation_close_variant_is_distinct_and_legacy_id_is_stable():
    from config_layer.crt_identity_schema import composed_entry_variant
    doc = _doc()
    composed = _composed(doc)
    legacy_id = composed["parameterization"]["constructor_id"]
    without_variants = deepcopy(composed)
    without_variants.pop("entry_variants")
    assert derive_composed_constructor_id(without_variants) == legacy_id
    assert composed_entry_variant(composed, "approval_bar_legacy") == composed
    selected = composed_entry_variant(composed, "approval_bar_close")
    assert selected["parameterization"]["constructor_id"] != legacy_id
    assert selected["parameterization"]["constructor_id"] == derive_composed_constructor_id(selected)
    assert all(r["entry_semantics"] == "approval_bar_close"
               for r in selected["parameterization"]["invocation"]["routes"].values())
    assert selected["capabilities"] == composed["capabilities"]
    assert selected["capabilities"]["runtime_eligible"] is False
    assert all(r["entry_semantics"] == "approval_bar_legacy"
               for r in composed["parameterization"]["invocation"]["routes"].values())
    with pytest.raises(CRTIdentityError, match="unregistered"):
        composed_entry_variant(composed, "resting_order")


@pytest.mark.parametrize("case", ["bad_id", "extra_mode", "missing_registration"])
def test_confirmation_close_registration_fails_closed(case):
    from config_layer.crt_identity_schema import composed_entry_variant
    doc = _doc()
    composed = _composed(doc)
    if case == "bad_id":
        composed["entry_variants"]["approval_bar_close"]["constructor_id"] = "0"*64
    elif case == "extra_mode":
        composed["entry_variants"]["resting_order"] = {}
    else:
        del composed["entry_variants"]
        validate_crt_identity(doc)  # Historical legacy-only declarations remain readable.
        with pytest.raises(CRTIdentityError, match="unregistered"):
            composed_entry_variant(composed, "approval_bar_close")
        return
    with pytest.raises(CRTIdentityError):
        validate_crt_identity(doc)
