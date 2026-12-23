"""gate.py — the one place that says whether a backtest is worth a human review.

`judge` recomputes every number from the recorded trades with the policy on disk, so an edited or stale
summary cannot pass. A rule that fails is a research result, not a broken build: call
`assert_admissible` where a rule asks for admission, never on every rule in the repository's tests.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from datetime import timezone
from pathlib import Path
from typing import Literal, Optional, Sequence

import numpy as np
from pydantic import Field

from .contracts import BacktestInput, BacktestOutput, Bucket, Contract, Evidence, Trade
from .engine import net_r
from .significance import assess, breakeven_slippage_bps

ROOT = Path(__file__).resolve().parents[3]
POLICY_PATH = ROOT / "configs" / "research" / "honesty_gate_policy.json"


class GatePolicy(Contract):
    """Limits can be made stricter in the config file, never looser than these bounds."""

    confidence_level: float = Field(ge=0.95, lt=1)
    max_ttest_p: float = Field(gt=0, le=0.05)
    min_deflated_sharpe: float = Field(ge=0.95, lt=1)
    min_trades: int = Field(ge=30)
    bootstrap_resamples: int = Field(ge=5000)
    seed: int
    lookahead_checks: int = Field(ge=10)
    tie_gap_warning_r: float = Field(gt=0, le=0.05)

    @classmethod
    def load(cls, path: Path = POLICY_PATH) -> "GatePolicy":
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))


class Verdict(Contract):
    status: Literal["PASS", "FAIL", "IN_SAMPLE"]
    evidence_kind: Literal["FORWARD", "NESTED", "IN_SAMPLE"]
    reasons: tuple[str, ...]
    warnings: tuple[str, ...]


def evidence_kind(inp: BacktestInput, candidates: int, first_test) -> str:
    """FORWARD: frozen before the first test candle. NESTED: picked again inside every training window.
    IN_SAMPLE: one fixed rule on data that was there when it was chosen; splitting that into folds does
    not make it out-of-sample."""
    frozen = inp.search.rule_frozen_at
    if first_test.tzinfo is None:       # the loader's candles are UTC without a timezone label
        first_test = first_test.replace(tzinfo=timezone.utc)
    if frozen is not None and frozen <= first_test:
        return "FORWARD"
    return "NESTED" if candidates > 1 else "IN_SAMPLE"


def rules_counted(inp: BacktestInput, candidates: int, kind: str) -> int:
    """Rules the result must be corrected for. Rules re-picked inside the folds have already paid for
    their selection; rules tried and dropped outside the harness have not."""
    if kind == "FORWARD":
        return 1
    return inp.search.rules_tried_total - candidates + 1


def summarise(trades: Sequence[Trade], inp: BacktestInput, *, rules: int, policy: GatePolicy) -> Optional[BacktestOutput]:
    if not trades:
        return None
    r = [net_r(t, inp) for t in trades]
    ratios = [t.risk_ratio for t in trades]
    hours = defaultdict(list)
    for t, x in zip(trades, r):
        hours[t.signal_at.hour].append(x)
    mean = float(np.mean(r))
    return BacktestOutput(
        n_trades=len(r), mean_r=mean, conservative_mean_r=mean,
        optimistic_mean_r=float(np.mean([net_r(t, inp, optimistic=True) for t in trades])),
        ambiguous_bar_count=sum(t.ambiguous for t in trades),
        risk_constancy_std=float(np.std(ratios)), risk_ratio_mean=float(np.mean(ratios)),
        breakeven_slippage_bps=breakeven_slippage_bps(trades, inp),
        exits=dict(sorted(Counter(t.exit_kind for t in trades).items())),
        by_hour_utc={h: Bucket(trades=len(x), mean_r=float(np.mean(x)), total_r=float(np.sum(x)))
                     for h, x in sorted(hours.items())},
        significance=assess(trades, inp, rules=rules, level=policy.confidence_level,
                            resamples=policy.bootstrap_resamples, seed=policy.seed))


def _same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
    return a == b


def _trades_fit_folds(ev: Evidence) -> bool:
    window = {f.fold: (f.test_from, f.test_to) for f in ev.folds}
    inside = all(t.fold in window and window[t.fold][0] <= t.signal_at <= window[t.fold][1] for t in ev.trades)
    one_at_a_time = all(b.signal_at > a.exit_at for a, b in zip(ev.trades, ev.trades[1:]))
    return inside and one_at_a_time


def judge(ev: Evidence, policy: Optional[GatePolicy] = None) -> Verdict:
    policy = policy or GatePolicy.load()
    kind = evidence_kind(ev.input, ev.candidate_rules, ev.folds[0].test_from)
    rules = rules_counted(ev.input, ev.candidate_rules, kind)
    why, warn = [], []
    if kind == "FORWARD":
        warn.append("a rule with its own pre-registered forward test is decided by that test's terms, not by this result")
    if rules < 1:
        why.append(f"{ev.candidate_rules} rules were tested but only {ev.input.search.rules_tried_total} are declared")
        rules = 1
    out = summarise(ev.trades, ev.input, rules=rules, policy=policy)
    if not _same(None if out is None else out.model_dump(), None if ev.output is None else ev.output.model_dump()):
        why.append("the stored summary does not match the recorded trades")
    if not _trades_fit_folds(ev):
        why.append("trades overlap or fall outside their test fold")
    if ev.trades and ev.lookahead_checks < policy.lookahead_checks:
        why.append(f"only {ev.lookahead_checks} look-ahead checks were run, {policy.lookahead_checks} are required")
    if kind == "IN_SAMPLE":
        why.append("the rule was chosen with this data in view, so these folds are not out-of-sample")
    if out is None:
        why.append("no trades in the test folds")
    else:
        s = out.significance
        if out.n_trades < policy.min_trades:
            why.append(f"{out.n_trades} trades, at least {policy.min_trades} are needed")
        if s.ci_low is None:
            why.append("too few trades or weeks for a confidence interval")
        else:
            if s.ci_low <= 0:
                why.append(f"the lower end of the backtest interval for mean R is {s.ci_low:+.3f}, not above 0")
            if not (out.mean_r > 0 and s.ttest_p < policy.max_ttest_p):
                why.append(f"t-test p is {s.ttest_p:.3f} with mean R {out.mean_r:+.3f}")
            if s.deflated_sharpe < policy.min_deflated_sharpe:
                inside = f" ({ev.candidate_rules} more were re-picked inside the folds)" if kind == "NESTED" else ""
                why.append(f"Deflated Sharpe is {s.deflated_sharpe:.2f} after correcting for {rules} rules{inside}, "
                           f"{policy.min_deflated_sharpe} is needed")
        gap = out.optimistic_mean_r - out.conservative_mean_r
        if gap > policy.tie_gap_warning_r:
            warn.append(f"stop/target ties could move mean R by {gap:.3f}")
    status = "IN_SAMPLE" if kind == "IN_SAMPLE" else "FAIL" if why else "PASS"
    return Verdict(status=status, evidence_kind=kind, reasons=tuple(why), warnings=tuple(warn))


def assert_admissible(path: Path, policy: Optional[GatePolicy] = None) -> Verdict:
    """For a pytest or a review script: raises AssertionError unless the evidence passes, rule count included."""
    from tradehlt_research.rule_count import checked

    raw = Path(path).read_bytes()
    evidence = Evidence.model_validate_json(raw)
    verdict = checked(ROOT, judge(evidence, policy), evidence, raw)
    assert verdict.status == "PASS", json.dumps(verdict.model_dump(), indent=1)
    return verdict
