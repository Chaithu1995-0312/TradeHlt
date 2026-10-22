"""Adversarial provenance checks; synthetic candles only, no corpus studies."""
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timezone, timedelta
from types import MappingProxyType
import json

import pytest

from config_layer.crt_engine_v2 import Candle
from governance.run_identity import (CandleFeedIdentity, RunIdentity, bind_crt_identity,
    build_identity, build_crt_run_binding, can_join, identity_digest, valid_crt_run_binding)


def package(route="shared_native"):
    components = {k: identity_digest(k) for k in
                  ("configuration", "features", "capabilities", "implementation", "selection")}
    feed = {"corpus_sha256": "b" * 64, "stream_sha256": "c" * 64, "rows": 2,
            "start": "2026-01-01T00:00:00+00:00", "end": "2026-01-01T00:15:00+00:00", "timestamp_clock": "UTC"}
    source = (None if route == "shared_native" else
              {"run_id": "source", "policy_id": "d" * 64, "manifest_sha256": "e" * 64, "events_sha256": "f" * 64})
    selection = {"constructor_id": "a" * 64, "profile": "strict_founding_v1" if route == "shared_native" else "engine_compatible",
                 "source": source}
    return build_crt_run_binding("run", route, components, feed, selection)


def identity(config_hash="a" * 64):
    return build_identity("run", "v1", config_hash, "b" * 64, "2026-01-01T00:00:00+00:00")


@pytest.mark.parametrize("route", ["shared_native", "recorded_replay"])
def test_package_roundtrip_and_join(route):
    record = bind_crt_identity(identity(), package(route))
    restored = RunIdentity.from_dict(json.loads(json.dumps(record.to_dict())))
    assert can_join(record, restored)[0]
    assert restored.crt_run_binding["production_eligible"] is False
    restored.to_dict()["crt_run_binding"]["route"] = "changed"
    assert can_join(record, restored)[0]  # returned mappings are detached


@pytest.mark.parametrize("component", ["configuration", "features", "capabilities", "implementation", "selection"])
def test_join_denies_changed_actual_package_even_with_same_legacy_fields(component):
    original = package()
    changed = deepcopy(original)
    changed["components"][component] = identity_digest("different")
    changed["package_sha256"] = identity_digest({k: v for k, v in changed.items() if k != "package_sha256"})
    assert valid_crt_run_binding(changed, "run")
    assert not can_join(bind_crt_identity(identity(), original), bind_crt_identity(identity(), changed))[0]


def test_join_denies_route_mismatch_or_missing_extension():
    bound = bind_crt_identity(identity(), package())
    assert not can_join(bound, identity())[0]
    assert not can_join(identity(), bound)[0]
    assert not can_join(bound, bind_crt_identity(identity(), package("recorded_replay")))[0]


@pytest.mark.parametrize("field,value", [
    ("schema_version", "future"), ("production_eligible", True), ("binding_status", "UNKNOWN"),
    ("run_id", "other"), ("route", "legacy"), ("feed", {}), ("components", {}),
    ("selection", {}), ("package_sha256", "x"), ("unexpected", True),
])
def test_invalid_extensions_deny_even_when_legacy_status_says_verified(field, value):
    record = bind_crt_identity(identity(), package()).to_dict()
    record["crt_run_binding"][field] = value
    changed = RunIdentity.from_dict(record)
    assert not can_join(changed, changed)[0]
    with pytest.raises(ValueError):
        bind_crt_identity(identity(), record["crt_run_binding"])


def test_bound_unverified_record_is_never_upgraded():
    record = bind_crt_identity(identity(config_hash=""), package())
    assert record.identity_status == "UNVERIFIED"
    assert "UNVERIFIED_OPERAND" in can_join(record, record)[1]


def test_dataset_cannot_be_relabelled_by_binding():
    with pytest.raises(ValueError, match="dataset"):
        bind_crt_identity(replace(identity(), dataset_hash="d" * 64), package())


def test_closed_encoder_supports_immutable_records_and_refuses_unknown_objects():
    @dataclass(frozen=True)
    class Config:
        parameters: object
    assert identity_digest(Config(MappingProxyType({"x": 1}))) == identity_digest(Config({"x": 1}))
    assert identity_digest({"x": 1, "y": 2}) == identity_digest({"y": 2, "x": 1})
    assert identity_digest({"x": 1}) != identity_digest({"x": 2})
    with pytest.raises(ValueError, match="unsupported"):
        identity_digest(object())


def bars():
    return [Candle(datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=15*i),
                   100., 102., 99., 101., 3., i) for i in range(2)]


@pytest.mark.parametrize("field,value", [("open", 101.), ("high", 103.), ("low", 98.), ("close", 100.),
    ("volume", 4.), ("index", 7), ("timestamp", datetime(2025, 1, 1)), ("close", float("nan"))])
def test_feed_rejects_foreign_values_before_admission(field, value):
    expected = bars()
    check = CandleFeedIdentity(iter(expected), corpus_sha256="b" * 64, rows=2)
    with pytest.raises(ValueError, match="feed"):
        check.admit(replace(expected[0], **{field: value}))
    assert check.count == 0


def test_feed_allows_utc_representation_only_and_binds_full_order():
    expected = bars()
    check = CandleFeedIdentity(iter(expected), corpus_sha256="b" * 64, rows=2)
    check.admit(replace(expected[0], timestamp=expected[0].timestamp.replace(tzinfo=None)))
    check.admit(replace(expected[1], timestamp=expected[1].timestamp.astimezone(timezone(timedelta(hours=5)))))
    assert check.finish()["rows"] == 2
    with pytest.raises(ValueError, match="mismatch"):
        check.admit(expected[-1])


@pytest.mark.parametrize("count", [0, 1])
def test_feed_refuses_truncated_input(count):
    expected = bars()
    check = CandleFeedIdentity(iter(expected), corpus_sha256="b" * 64, rows=2)
    for candle in expected[:count]:
        check.admit(candle)
    with pytest.raises(ValueError, match="incomplete"):
        check.finish()


def test_explicit_null_extension_is_invalid_not_an_old_record():
    data = identity().to_dict()
    data['crt_run_binding'] = None
    record = RunIdentity.from_dict(data)
    assert not record.is_verified
    assert not can_join(record, record)[0]


def test_bound_join_cli_uses_the_same_gate(tmp_path):
    import subprocess
    import sys
    record = bind_crt_identity(identity(), package()).to_dict()
    artifact = tmp_path / 'run_identity.json'
    artifact.write_text(json.dumps(record), encoding='utf-8')
    result = subprocess.run([sys.executable, '-B', '-m', 'governance.run_identity',
                             'validate-join', str(artifact), str(artifact)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert 'JOIN_ALLOWED' in result.stdout


def test_numpy_representation_and_callable_defaults_are_part_of_identity():
    import numpy as np
    from governance.run_identity import callable_fingerprint
    assert identity_digest(np.array([1.], dtype='float32')) != identity_digest(np.array([1.], dtype='float64'))
    def method(value=1):
        return value
    first = callable_fingerprint(method)
    method.__defaults__ = (2,)
    assert callable_fingerprint(method) != first


@pytest.mark.parametrize('malformed', [[], ['configuration', 'features', 'capabilities', 'implementation', 'selection'], 7, None])
def test_malformed_component_containers_deny_without_raising(malformed):
    record = package()
    record['components'] = malformed
    assert not valid_crt_run_binding(record, 'run')


def test_serialized_dataset_must_match_the_bound_feed_even_when_both_artifacts_agree():
    record = bind_crt_identity(identity(), package()).to_dict()
    record['dataset_hash'] = '0' * 64
    forged = RunIdentity.from_dict(record)
    assert not can_join(forged, forged)[0]

def test_callable_fingerprint_survives_event_constant_retention_but_detects_code_change():
    import marshal
    from types import FunctionType, SimpleNamespace
    from governance.run_identity import callable_fingerprint
    from config_layer.crt_engine_v2 import CRTEngine
    original = CRTEngine._begin_confirmation
    # A detached code object gives constants no references left by earlier tests.
    method = FunctionType(marshal.loads(marshal.dumps(original.__code__, 2)), original.__globals__)
    method.__kwdefaults__ = dict(original.__kwdefaults__)
    events = []
    host = SimpleNamespace(state=SimpleNamespace(active_trade=None),
        constructor=SimpleNamespace(profile="engine_compatible"),
        ev_log=SimpleNamespace(record=lambda *args, **kw: events.append((args,kw))),
        entry_semantics="approval_bar_legacy")
    before = callable_fingerprint(method)
    method(host, None, {})
    assert events and events[0][1]["reason"]
    assert callable_fingerprint(method) == before
    reason = events[0][1]["reason"]
    method.__code__ = method.__code__.replace(co_consts=tuple(
        "changed reason" if value == reason else value for value in method.__code__.co_consts))
    assert callable_fingerprint(method) != before
