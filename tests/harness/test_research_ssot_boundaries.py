"""Adversarial contracts for the standalone, non-executing research prototype."""
import copy
import json

import pytest

from tests.harness.test_research_ssot_framework import base_manifest
from research_ssot.core import build_plan, inspect_python_file, inventory, load_manifest, validate_manifest


@pytest.mark.parametrize(('path', 'value', 'expected'), [
    (('external_inputs', 0, 'id'), '', 'EXTERNAL_INPUT_ID_MISSING'),
    (('external_inputs', 1, 'id'), 'cfg_a', 'EXTERNAL_INPUT_DUPLICATE'),
    (('external_inputs', 0, 'kind'), 'shell', 'EXTERNAL_INPUT_KIND_INVALID'),
    (('external_inputs', 0, 'ref'), '', 'EXTERNAL_INPUT_REF_MISSING'),
    (('nodes', 1, 'node_id'), 'source_a', 'NODE_ID_DUPLICATE'),
    (('nodes', 0, 'reuse_policy'), 'TRUST_ANYTHING', 'REUSE_POLICY_INVALID'),
    (('nodes', 0, 'required'), 1, 'REQUIRED_INVALID'),
    (('nodes', 2, 'inputs'), [7], 'INPUT_REFERENCE_INVALID'),
    (('nodes', 0, 'state_producer'), 'unknown', 'STATE_PRODUCER_INVALID'),
    (('nodes', 0, 'state_producer'), {'kind': 'crt', 'config_ref': 'absent'}, 'STATE_PRODUCER_CONFIG_INVALID'),
    (('nodes', 0, 'state_producer'), {'kind': 'crt', 'config_ref': 'bridge_contract'}, 'STATE_PRODUCER_CONFIG_INVALID'),
    (('external_inputs', 0, 'state_producer'), 'none', 'STATE_PRODUCER_INVALID'),
    (('external_inputs', 5, 'state_producer'), 'inherit', 'STATE_PRODUCER_INVALID'),
    (('nodes', 2, 'operation'), 'bridge', 'BRIDGE_CONTRACT_REQUIRED'),
    (('nodes', 0, 'depends_on'), ['out'], 'DEPENDENCY_CYCLE'),
    (('intents', 'test', 'root_nodes'), [], 'INTENT_ROOT_MISSING'),
    (('intents', 'test', 'root_nodes'), ['absent'], 'INTENT_ROOT_UNKNOWN'),
    (('intents', 'test', 'required_claims'), [], 'CLAIMS_SCHEMA_INVALID'),
    (('intents', 'test', 'required_claims'), {'claim': []}, 'CLAIM_EVIDENCE_EMPTY'),
    (('intents', 'test', 'required_claims'), {'claim': 'out.result'}, 'CLAIM_EVIDENCE_EMPTY'),
    (('intents', 'test', 'required_claims'), {'claim': [9]}, 'CLAIM_EVIDENCE_UNKNOWN'),
    (('intents', 'test', 'required_claims'), {'claim': ['source_b.b']}, 'CLAIM_EVIDENCE_UNKNOWN'),
])
def test_invalid_manifest_is_diagnosed_and_cannot_be_planned(path, value, expected):
    manifest = base_manifest()
    owner = manifest
    for key in path[:-1]:
        owner = owner[key]
    owner[path[-1]] = value
    untouched = copy.deepcopy(manifest)
    issues = validate_manifest(manifest)
    assert any(issue['code'] == expected and issue['severity'] == 'ERROR' for issue in issues)
    with pytest.raises(ValueError, match='Manifest validation failed'):
        build_plan(manifest, 'test')
    assert manifest == untouched


@pytest.mark.parametrize('field', ['purpose', 'operation', 'inputs', 'outputs', 'depends_on', 'reuse_policy', 'required'])
def test_required_node_fields_are_diagnosed(field):
    manifest = base_manifest()
    del manifest['nodes'][2][field]
    assert any(i['code'] == 'NODE_FIELD_MISSING' and field in i['message'] for i in validate_manifest(manifest))
    with pytest.raises(ValueError, match='Manifest validation failed'):
        build_plan(manifest, 'test')


@pytest.mark.parametrize(('change', 'message'), [
    ({'schema_version': '1.0'}, 'schema_version'),
    ({'nodes': {}}, "'nodes' array"),
    ({'intents': []}, "'intents' object"),
    ({'external_inputs': {}}, "'external_inputs' must be an array"),
])
def test_manifest_loader_rejects_incompatible_shapes(tmp_path, change, message):
    manifest = base_manifest()
    manifest.update(change)
    path = tmp_path / 'manifest.json'
    path.write_text(json.dumps(manifest), encoding='utf-8')
    with pytest.raises(ValueError, match=message):
        load_manifest(path)


@pytest.mark.parametrize('raw', [b'def broken(:', b'\xff\xfe'])
def test_inventory_records_parse_errors_without_execution(tmp_path, raw):
    path = tmp_path / 'broken.py'
    path.write_bytes(raw)
    result = inspect_python_file(path, tmp_path)
    assert result['parse_status'] == 'ERROR'
    assert result['parse_error']
    assert result['execution_verified'] is False
    assert result['path'] == 'broken.py'


def test_inventory_extracts_only_literal_paths_without_running_script(tmp_path):
    folder = tmp_path / 'scripts/analysis'
    folder.mkdir(parents=True)
    marker = tmp_path / 'MUST_NOT_EXIST'
    source = '''from pathlib import Path
import json
from . import helper
def task():
    """Declared task intent."""
    open('input.csv')
    open('output.csv', 'w')
    open('keyword.csv', mode='a')
    read_csv(dynamic_path)
    savefig(fname='chart.png')
    to_csv(path_or_buf='table.csv')
    write_text('text.txt')
    (lambda: None)()
'''
    (folder / 'sample.py').write_text(source + f'Path({str(marker)!r}).touch()\n', encoding='utf-8')
    ignored = folder / '__pycache__'
    ignored.mkdir()
    (ignored / 'excluded.py').write_text('raise RuntimeError("must ignore")')
    result = inventory(tmp_path, include_dirs=('scripts/analysis', 'scripts/analysis', 'missing'))
    assert result['script_count'] == 1
    item = result['scripts'][0]
    assert item['imports'] == ['.', 'json', 'pathlib']
    assert item['likely_reads'] == ['input.csv', 'keyword.csv', 'output.csv']
    assert item['likely_writes'] == ['chart.png', 'keyword.csv', 'output.csv', 'table.csv', 'text.txt']
    assert item['intent_candidate'] == 'Declared task intent.'
    assert item['intent_confidence'] == 'LOW'
    assert result['counts']['execution_verified'] == 0
    assert not marker.exists()


def test_inventory_rejects_missing_repository(tmp_path):
    with pytest.raises(ValueError, match='not a directory'):
        inventory(tmp_path / 'missing')


def test_unknown_intent_cannot_be_planned():
    with pytest.raises(ValueError, match='Unknown intent_id'):
        build_plan(base_manifest(), 'absent')
