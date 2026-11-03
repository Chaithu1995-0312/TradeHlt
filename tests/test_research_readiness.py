import hashlib
import json
from types import SimpleNamespace

import pytest

from src.control_plane import research_readiness as readiness


@pytest.fixture
def run(tmp_path, monkeypatch):
    handle = SimpleNamespace(run_id='r1', run_dir=tmp_path)
    monkeypatch.setattr(readiness.dashboard_api, '_resolve_run', lambda instrument, run_id: handle if instrument == 'XAUUSD' and run_id == 'r1' else None)
    return tmp_path


def receipt(root, name='protocol', **changes):
    source = root / 'evidence-source.csv'
    source.write_text('recorded evidence', encoding='utf-8')
    payload = {'schema':'research_evidence_receipt_v1','instrument':'XAUUSD','run_id':'r1',
               'method':'holdout','direction':'LONG','recorded_at':'2026-11-01T00:00:00Z',
               'sources':[{'path':source.name,'sha256':hashlib.sha256(source.read_bytes()).hexdigest()}]}
    payload.update(changes)
    path = root / 'research_validation/holdout/long' / f'{name}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding='utf-8')
    return path


@pytest.mark.parametrize('method', list(readiness.METHODS))
def test_every_method_has_a_read_only_fail_closed_readiness_audit(run, method):
    audit = readiness.research_readiness('XAUUSD','r1',method)
    assert audit['ok'] is True
    assert len(audit['requirements']) == 3
    assert len(audit['missing_requirements']) == 3
    assert audit['execution_available'] is False
    assert audit['validation'] == 'NOT_VALIDATED'
    assert not list(run.iterdir())


def test_verified_sources_do_not_certify_an_experiment(run):
    for name in ('protocol','chronology','evaluation'):
        receipt(run, name)
    audit = readiness.research_readiness('XAUUSD','r1','holdout')
    assert audit['status'] == 'INPUTS_RECORDED_REVIEW_REQUIRED'
    assert audit['validation'] == 'NOT_VALIDATED'
    assert audit['execution_available'] is False
    assert all(item['status'] == 'recorded' for item in audit['requirements'])
    (run / 'evidence-source.csv').write_text('modified after receipt', encoding='utf-8')
    assert readiness.research_readiness('XAUUSD','r1','holdout')['requirements'][0]['status'] == 'invalid'


@pytest.mark.parametrize('change', [
    {'instrument':'BTCUSDT'}, {'direction':'SHORT'}, {'run_id':'another'}, {'method':'cpcv'},
    {'recorded_at':'2026-11-01T00:00:00'}, {'sources':[]}, {'sources':[{'path':'../outside.csv','sha256':'x'}]},
    {'sources':[{'path':'C:/outside.csv','sha256':'x'}]}, {'schema':'invented'},
])
def test_foreign_or_malformed_receipts_are_never_accepted(run, change):
    receipt(run, **change)
    audit = readiness.research_readiness('XAUUSD','r1','holdout')
    assert audit['requirements'][0]['status'] == 'invalid'


def test_size_limit_and_unknown_scope_fail_closed(run, monkeypatch):
    path = receipt(run)
    monkeypatch.setattr(readiness, 'MAX_RECEIPT_BYTES', 10)
    assert readiness.research_readiness('XAUUSD','r1','holdout')['requirements'][0]['status'] == 'invalid'
    assert path.exists()
    for args in [('XAUUSD','r1','unknown'), ('XAUUSD','../outside','holdout'), ('../XAU','r1','holdout')]:
        with pytest.raises(ValueError):
            readiness.research_readiness(*args)
    assert readiness.research_readiness('BTCUSDT','r1','holdout')['ok'] is False


def test_source_byte_budget_is_enforced(run, monkeypatch):
    receipt(run)
    monkeypatch.setattr(readiness, 'MAX_SOURCE_BYTES_PER_AUDIT', 1)
    item = readiness.research_readiness('XAUUSD','r1','holdout')['requirements'][0]
    assert item['status'] == 'invalid'
    assert 'byte limit' in item['reason']
