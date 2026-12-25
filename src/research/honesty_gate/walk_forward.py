"""walk_forward.py — pick a rule on the past, trade it on what comes next, repeat, then test the result.

    candles -> family(candles) -> for each TimeSeriesSplit fold: pick on train, trade on test
            -> join the test trades -> bootstrap, t-test, Deflated Sharpe -> evidence.json -> MLflow copy

The pick is repeated inside every training window. A gap of one full holding period separates train from
test, so no training trade can end on a test candle.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence

import numpy as np
from sklearn.model_selection import TimeSeriesSplit

from . import telemetry
from .contracts import BacktestInput, Evidence, Fold, Trade
from .engine import Booked, Engine, Family, Signals
from .gate import GatePolicy, Verdict, evidence_kind, judge, rules_counted, summarise

_TAIL = 50      # candles compared before each cut


class LookaheadError(ValueError):
    pass


@dataclass(frozen=True)
class Result:
    evidence: Evidence
    verdict: Verdict
    path: Path
    mlflow: telemetry.MlflowResult


def check_no_lookahead(family: Family, candles: Sequence, picked: Mapping[int, tuple[str, Signals]], *,
                       checks: int, seed: int) -> int:
    """Re-run rules on data cut off right after a candle; the signal there must not change.

    `picked` maps signal candles that were traded to their rule. Half the cuts are at those candles (a
    signal that needed the future disappears), half at random ones. Returns the number of cuts made.
    This is a sample: it can miss a leak that changes very few signals.
    """
    if not picked:
        return 0
    rng = np.random.default_rng(seed)
    traded = sorted(picked)
    cuts = list(rng.choice(traded, size=min(len(traded), (checks + 1) // 2), replace=False))
    cuts += list(rng.integers(traded[0], len(candles) - 1, size=checks - len(cuts)))
    for n, i in enumerate(map(int, cuts)):
        name, full = picked[i] if i in picked else picked[traded[n % len(traded)]]
        cut = family(candles[:i + 1], [name])[name]
        lo = max(0, i + 1 - _TAIL)
        side, was = np.asarray(cut.side)[lo:], np.asarray(full.side)[lo:i + 1]
        same = len(side) == len(was) and np.array_equal(side, was)
        on = was != 0
        levels = ((np.asarray(cut.stop_distance), np.asarray(full.stop_distance)), (cut.target_at(), full.target_at()))
        if not same or not all(np.allclose(a[lo:][on], b[lo:i + 1][on], rtol=1e-9, atol=0) for a, b in levels):
            raise LookaheadError(f"rule {name!r} gives a different signal at candle {i} ({candles[i].timestamp}) "
                                 "when later candles are removed: it uses data from the future")
    return len(cuts)


def _score(booked: Sequence[Booked]) -> float:
    """t-statistic of net R: rewards a steady average over many trades, not one lucky run."""
    r = np.array([b.net_r for b in booked])
    spread = r.std(ddof=1)
    return float(r.mean() / spread * np.sqrt(len(r))) if spread > 0 else -np.inf


def _mean(booked: Sequence[Booked]) -> Optional[float]:
    return float(np.mean([b.net_r for b in booked])) if booked else None


def _code_sha256(family: Family) -> str:
    digest = hashlib.sha256()
    source = inspect.getsourcefile(inspect.unwrap(family)) if inspect.isfunction(family) else inspect.getsourcefile(type(family))
    for path in [*sorted(Path(__file__).parent.glob("*.py")), Path(source), *getattr(family, "sources", ())]:
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def rule_fingerprint(s: Signals, inp: BacktestInput) -> str:
    """What the rule trades, whatever it is called: its signals, stops and target, timeframe and session limits."""
    side = np.asarray(s.side)
    stops = np.where(side != 0, np.asarray(s.stop_distance, float), 0.0)
    one = np.ndim(s.target_r) == 0
    digest = hashlib.sha256(json.dumps([inp.timeframe, inp.session.fingerprint, float(s.target_r) if one else "price"]).encode())
    digest.update(side.astype(np.int8).tobytes())
    digest.update(np.round(stops, 9).tobytes())
    if not one:
        digest.update(np.round(np.where(side != 0, s.target_at(), 0.0), 9).tobytes())
    return digest.hexdigest()[:16]


def run(candles: Sequence, family: Family, inp: BacktestInput, *, corpus_sha256: str, out_dir: Path,
        policy: Optional[GatePolicy] = None, tracking_uri: Optional[str] = None, use_mlflow: bool = True,
        before_scoring: Optional[Callable[[list[str], str], None]] = None) -> Result:
    """Runs one hypothesis (one rule or a family of rules) and writes `evidence.json` into a new `out_dir`.

    `before_scoring` gets the rules' fingerprints and the code hash before any profit is computed, and may
    refuse the run. The command line uses it to count the rules.
    """
    policy = policy or GatePolicy.load()
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"{out_dir} is not empty; evidence is never overwritten")
    tracer = telemetry.Tracer()
    with tracer.span("honesty_gate.run", strategy_id=inp.strategy_id):
        with tracer.span("signals") as span:
            engine, rules = Engine(candles, inp), dict(family(candles, None))
            for name, s in rules.items():
                engine.check(name, s)
            span.set_attribute("rules", len(rules))
        if not rules:
            raise ValueError("the family returned no rules")
        if inp.search.rules_tried_total < len(rules):
            raise ValueError(f"rules_tried_total is {inp.search.rules_tried_total} but the family has {len(rules)} rules")
        code_sha256 = _code_sha256(family)
        if before_scoring is not None:
            before_scoring([rule_fingerprint(s, inp) for s in rules.values()], code_sha256)

        plan, hold = inp.walk_forward, inp.session.max_hold_candles
        with tracer.span("train.book"):
            # Every training window starts at candle 0, so one pass per rule serves all folds.
            history = {name: engine.book(s, 0, len(candles))[0] for name, s in rules.items()}
        folds, trades, picked, busy_until, unfinished = [], [], {}, -1, 0
        splitter = TimeSeriesSplit(n_splits=plan.n_splits, test_size=plan.test_candles, gap=hold)
        for k, (train, test) in enumerate(splitter.split(np.arange(len(candles)))):
            with tracer.span(f"walk_forward.fold_{k}", fold=k) as span:
                with tracer.span("select"):
                    past = {n: [b for b in h if b.signal_index <= train[-1]] for n, h in history.items()}
                    usable = {n: _score(h) for n, h in past.items() if len(h) >= plan.min_train_trades}
                    best = max(usable, key=lambda n: (usable[n], n)) if usable else None
                booked: list[Booked] = []
                if best is not None:
                    with tracer.span("test"):
                        booked, open_ = engine.book(rules[best], max(int(test[0]), busy_until + 1), int(test[-1]) + 1)
                        unfinished += open_
                if booked:
                    busy_until = booked[-1].exit_index
                picked.update({b.signal_index: (best, rules[best]) for b in booked})
                trades += [b.trade.model_copy(update={"fold": k, "rule": best}) for b in booked]
                is_booked = past[best] if best is not None else []
                folds.append(Fold(
                    fold=k, train_from=candles[train[0]].timestamp, train_to=candles[train[-1]].timestamp,
                    test_from=candles[test[0]].timestamp, test_to=candles[test[-1]].timestamp, picked=best,
                    is_trades=len(is_booked), is_mean_r=_mean(is_booked),
                    oos_trades=len(booked), oos_mean_r=_mean(booked)))
                span.set_attribute("trades", len(booked))
        with tracer.span("lookahead_check"):
            checks = check_no_lookahead(family, candles, picked, checks=policy.lookahead_checks, seed=policy.seed)
        with tracer.span("significance"):
            kind = evidence_kind(inp, len(rules), folds[0].test_from)
            output = summarise(trades, inp, rules=rules_counted(inp, len(rules), kind), policy=policy)
            evidence = Evidence(input=inp, corpus_sha256=corpus_sha256, code_sha256=code_sha256,
                                candidate_rules=len(rules), lookahead_checks=checks, unfinished_trades=unfinished,
                                folds=tuple(folds), trades=tuple(trades), output=output)
            verdict = judge(evidence, policy)

    # The files are the record. MLflow gets a copy afterwards, so losing it loses nothing.
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "evidence.json"
    path.write_text(evidence.model_dump_json(indent=1) + "\n", encoding="utf-8")
    (out_dir / "verdict.json").write_text(verdict.model_dump_json(indent=1) + "\n", encoding="utf-8")
    (out_dir / "spans.json").write_text(json.dumps(tracer.export(), indent=1) + "\n", encoding="utf-8")
    copy = (telemetry.log_to_mlflow(evidence, verdict, tracer, out_dir, tracking_uri=tracking_uri) if use_mlflow
            else telemetry.MlflowResult("OFF"))
    return Result(evidence, verdict, path, copy)
