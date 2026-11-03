"""SB-03 / Wave 2a: backtest.strategy_observation_schedule.

`candidate` keeps today's behaviour (strategy state advances only on CRT trade-candidate bars);
`every_bar` observes every closed candle that has a feature row, after the engine step and
independent of candidate approval. Constructed 28-bar runner fixture (bars 0-1 WARMUP, 2-3 INIT,
trade candidates on bars 12 and 24): controlled evidence only, not a market claim. The EngineRunner
gate is switched ON for these tests because the orchestrator's only consumer is that gate.
"""
from __future__ import annotations

import hashlib
import json
import re

import pytest

from tests.test_crt_replay_runner import _artifacts, _run, _select, full_run  # noqa: F401  (fixture)

#: sha256 of the normalized candidate-mode outputs captured on the pre-change code (post-Wave-1).
#: Captured 2026-10-27 on the unmodified post-Wave-1 code, twice per timeframe (stable). Gate ON,
#: 2 orchestrator calls (the two trade-candidate bars), empty trade ledger (the gate vetoes the
#: zero-feature fixture), events + construction trace non-empty.
CANDIDATE_BASELINE: dict[str, str] = {
    "M15": "797920e2c079b4fdfaabffe91140b0f57d8ba0870834acd96f73c852f0a51e2b",
    "H4": "f8b0128313971ee8ae8f0390ee9e32a26504f7d25d02f844b80dcd65076449e9",
}

#: The same candidate-mode run's outputs WITHOUT the call log (trades + events + trace).
CANDIDATE_OUTPUTS: dict[str, str] = {
    "M15": "b346d844689737ffe8d5ce7983a930cef93e5ca70a78e5c9152a0866e1dabd4c",
    "H4": "9da7f36c9973aef43b82a6f112c3ad1b6646dcbdbf377e896d914175cc153146",
}

#: Fields that legitimately differ run to run or with the code under test: run/intent identifiers,
#: wall-clock, temp paths, and the package hash (it covers backtest_v2.py itself).
_VOLATILE = re.compile(r"run_id|intent_id|generated|written|created|elapsed|wall|_at$|duration_ms"
                       r"|package_sha256|corpus_path|_path$|_dir$", re.I)


def _norm(value):
    if isinstance(value, dict):
        return {k: _norm(v) for k, v in sorted(value.items()) if not _VOLATILE.search(k)}
    if isinstance(value, list):
        return [_norm(v) for v in value]
    return value


def _backtest_overrides(monkeypatch, drop=(), **keys):
    """Wrap the fixture's config projection so the `backtest` section carries ``keys`` (minus ``drop``)."""
    import config_layer.production_config as prod
    base = prod.get_prod_section

    def section(name, version=None):
        value = base(name) if version is None else base(name, version)
        if name != "backtest":
            return value
        return {**{k: v for k, v in value.items() if k not in drop}, **keys}

    monkeypatch.setattr(prod, "get_prod_section", section)


@pytest.fixture
def orch_calls(monkeypatch):
    """Every StrategyOrchestrator.compute call, by bar timestamp."""
    from strategies import strategy_orchestrator as so
    calls = []
    original = so.StrategyOrchestrator.compute

    def record(self, features, candle):
        result = original(self, features, candle)
        calls.append((str(candle.get("timestamp")), result.signal, round(float(result.score), 10),
                      round(float(result.confidence), 10)))
        return result

    monkeypatch.setattr(so.StrategyOrchestrator, "compute", record)
    return calls


_PARTS: dict[str, str] = {}


def _outputs(fixture):
    """(trades, events, trace) of the recipient run; a missing optional artifact reads as []."""
    import csv
    from pathlib import Path
    manifest_path, = (fixture.root / "recipient").glob("*/run_manifest.json")
    paths = json.loads(manifest_path.read_text(encoding="utf-8"))["artifacts"]

    def lines(key):
        p = paths.get(key)
        return Path(p).read_text(encoding="utf-8").splitlines() if p and Path(p).is_file() else []

    trades = []
    if paths.get("trades_csv") and Path(paths["trades_csv"]).is_file():
        with Path(paths["trades_csv"]).open(encoding="utf-8", newline="") as stream:
            trades = list(csv.DictReader(stream))
    return trades, [json.loads(x) for x in lines("events")], [json.loads(x) for x in lines("construction_trace")]


def _payload(fixture, calls=None) -> dict:
    trades, events, trace = _outputs(fixture)
    payload = {"trades": [_norm(t) for t in trades], "events": [_norm(e) for e in events],
               "trace": [_norm(t) for t in trace]}
    if calls is not None:
        payload["calls"] = calls
    return payload


def _hash(payload) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _signature(fixture, calls) -> str:
    payload = _payload(fixture, calls)
    _PARTS.update({k: _hash(v)[:10] for k, v in payload.items()})
    return _hash(payload)


def _outputs_signature(fixture) -> str:
    """Outputs only (no orchestrator call log): equal across schedules when consensus is NO_TRADE."""
    return _hash(_payload(fixture))


def test_candidate_schedule_matches_the_pre_change_baseline(full_run, orch_calls, monkeypatch):
    _backtest_overrides(monkeypatch, engine_gate_enabled=True, strategy_observation_schedule="candidate")
    _select(full_run)
    _run(full_run)
    got = _signature(full_run, orch_calls)
    assert CANDIDATE_BASELINE.get(full_run.timeframe) == got, (
        f"{full_run.timeframe}: candidate-mode signature {got} parts={_PARTS} calls={orch_calls}")
    # candidate mode: strategies are computed only on the two trade-candidate bars (indices 12, 24)
    assert len(orch_calls) == 2
    assert CANDIDATE_OUTPUTS.get(full_run.timeframe) == _outputs_signature(full_run), (
        f"{full_run.timeframe}: outputs {_outputs_signature(full_run)}")


# ── every_bar ────────────────────────────────────────────────────────────────

POST_INIT_BARS = 24            # 28 bars minus 2 WARMUP and 2 INIT
CANDIDATE_BARS = (12, 24)


@pytest.fixture
def orch_rows(monkeypatch):
    """(bar timestamp, the rsi_14 slot the strategies were handed) for every compute call."""
    from strategies import strategy_orchestrator as so
    rows = []
    original = so.StrategyOrchestrator.compute

    def record(self, features, candle):
        rows.append((str(candle.get("timestamp")), features.get("rsi_14")))
        return original(self, features, candle)

    monkeypatch.setattr(so.StrategyOrchestrator, "compute", record)
    return rows


def test_every_bar_observes_each_post_init_bar_exactly_once(full_run, orch_calls, orch_rows, monkeypatch):
    import numpy as np
    from features.feature_schema import CANONICAL_FEATURES
    _backtest_overrides(monkeypatch, engine_gate_enabled=True, strategy_observation_schedule="every_bar")
    runner = full_run.runner
    # Give every feature row a distinct rsi_14 (= its row index) so each observation can be traced to
    # the row it read: a future-row read would show up as an rsi_14 above the bar's own index.
    runner.feature_vectors[:, list(CANONICAL_FEATURES).index("rsi_14")] = np.arange(
        len(runner.feature_vectors), dtype=float)
    _select(full_run)
    _run(full_run)

    stamps = [ts for ts, *_ in orch_calls]
    # one computation per admitted bar (the two candidate bars are cache hits, not second advances)
    assert len(stamps) == POST_INIT_BARS == len(set(stamps))
    bar_ts = [str(ts) for _, _, ts in full_run.phases]
    assert stamps == bar_ts[28 - POST_INIT_BARS:]                  # in bar order, nothing before INIT
    # candidate bars were observed too (independently of approval), without a second compute
    assert {bar_ts[i] for i in CANDIDATE_BARS} <= set(stamps)
    # each observation read its OWN row, never a later one
    by_ts = {str(k): v for k, v in runner.feature_ts_to_idx.items()}
    for ts, rsi in orch_rows:
        assert rsi == by_ts[ts.replace("+00:00", "")], (ts, rsi)


def test_every_bar_leaves_outputs_unchanged_when_consensus_is_no_trade(full_run, orch_calls, monkeypatch):
    """The zero-feature fixture scores NO_TRADE on every bar, so widening the observation schedule must
    not change a single output byte versus candidate mode (the candidate-bar results are identical)."""
    _backtest_overrides(monkeypatch, engine_gate_enabled=True, strategy_observation_schedule="every_bar")
    _select(full_run)
    _run(full_run)
    assert CANDIDATE_OUTPUTS[full_run.timeframe] == _outputs_signature(full_run)
    assert {c[1:] for c in orch_calls} == {("NO_TRADE", 0.0, 0.0)}


# ── strictness and the declared-config floor ─────────────────────────────────

def test_schedule_key_is_strict_missing_and_unknown_values_raise(full_run, monkeypatch):
    _backtest_overrides(monkeypatch, engine_gate_enabled=True, drop=("strategy_observation_schedule",))
    _select(full_run)
    with pytest.raises(KeyError, match="strategy_observation_schedule"):
        _run(full_run)


def test_unknown_schedule_value_is_refused(full_run, monkeypatch):
    _backtest_overrides(monkeypatch, engine_gate_enabled=True, strategy_observation_schedule="sometimes")
    _select(full_run)
    with pytest.raises(ValueError, match="candidate' or 'every_bar'"):
        _run(full_run)


def _backtest_configs():
    from pathlib import Path
    prod = Path(__file__).resolve().parents[1] / "configs" / "production"
    for path in sorted(prod.glob("*.json")):
        if "archived" in path.name:
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict) and isinstance(data.get("backtest"), dict):
            yield path.name, data["backtest"]


@pytest.mark.parametrize("name,section", list(_backtest_configs()), ids=lambda v: v if isinstance(v, str) else "")
def test_every_backtest_config_declares_the_schedule(name, section):
    assert section.get("strategy_observation_schedule") in ("candidate", "every_bar"), (
        name, section.get("strategy_observation_schedule"))
