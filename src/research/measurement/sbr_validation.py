"""Executable frozen SBR validation gates; never selects a variant or changes trading rules."""
from __future__ import annotations
from datetime import datetime
import math
import numpy as np


def daily_book(trades, days):
    """Actual observed broker trading days, including days with zero trades."""
    if days != sorted(set(days)):
        raise ValueError("days must be sorted unique observed broker dates")
    book = {day: [0., 0, 0.] for day in days}
    seen = set()
    last_exit = None
    for t in sorted(trades, key=lambda row: row["entry_at"]):
        key = (t["setup_id"], t["entry_at"])
        if key in seen:
            raise ValueError("duplicate execution unit")
        seen.add(key)
        opened = datetime.fromisoformat(t["entry_at"])
        closed = datetime.fromisoformat(t["exit_at"])
        if closed < opened or (last_exit is not None and opened < last_exit):
            raise ValueError("overlapping or reversed position horizons")
        last_exit = closed
        day = t["decision_available_at"][:10]
        if day not in book:
            raise ValueError("trade decision not in observed scoring days")
        if not all(math.isfinite(float(t[k])) for k in (
                "net_inr", "net_r", "planned_exposure_inr", "risk_budget_inr",
                "net_without_swap_credit_inr")):
            raise ValueError("nonfinite accounting")
        if t["planned_exposure_inr"] <= 0 or t["planned_exposure_inr"] > t["risk_budget_inr"] + 1e-7:
            raise ValueError("ordinary risk exposure breach")
        if abs(t["net_inr"]/t["planned_exposure_inr"] - t["net_r"]) > 1e-8:
            raise ValueError("net R denominator substitution")
        book[day][0] += t["net_r"]
        book[day][1] += 1
        book[day][2] += t["net_without_swap_credit_inr"]/t["planned_exposure_inr"]
    return np.asarray(list(book.values()), dtype=float)


def moving_day_bounds(primary, control, *, block_days, replicates, seed):
    """Matched moving blocks; trade expectancy is ratio of daily totals, not mean daily means."""
    if primary.shape != control.shape or primary.ndim != 2 or primary.shape[1] != 3:
        raise ValueError("unmatched daily books")
    n = len(primary)
    if block_days <= 0 or replicates <= 0:
        raise ValueError("invalid bootstrap declaration")
    if n < block_days:
        return dict(usable=0, zero_count_replicates=replicates,
                    lower=None, upper=None, incremental_lower=None)
    rng = np.random.default_rng(seed)
    means, differences = [], []
    blocks = math.ceil(n/block_days)
    for _ in range(replicates):
        starts = rng.integers(0, n-block_days+1, size=blocks)
        idx = (starts[:, None] + np.arange(block_days)).ravel()[:n]
        differences.append(float((primary[idx, 0]-control[idx, 0]).mean()))
        count = primary[idx, 1].sum()
        if count <= 0:
            continue
        means.append(float(primary[idx, 0].sum()/count))
    if not means:
        return dict(usable=0, zero_count_replicates=replicates,
                    lower=None, upper=None, incremental_lower=None)
    return dict(usable=len(means), zero_count_replicates=replicates-len(means),
                lower=float(np.percentile(means, 5)),
                upper=float(np.percentile(means, 95)),
                incremental_lower=float(np.percentile(differences, 5)),
                method="moving5observed-trading-day blocks; one-sided95percent; ratio of totals")


def adjudicate(folds, plan, *, measurement_trusted):
    """A single final gate. Forward outcomes are supplied by an admitted, separate run.

    Synthetic test books may exercise this function but are never a market verdict.
    Diagnostic p-values, gross P&L, account A/B and tail stress never select the primary.
    """
    trace = {"measurement_trusted": bool(measurement_trusted)}
    consumed = ["net_r", "net_inr", "planned_exposure_inr", "risk_budget_inr",
                "net_without_swap_credit_inr", "decision_available_at", "entry_at", "exit_at",
                "setup_id", "unresolved", "insolvency", "observed_days", "integrity",
                "fixed_fold_boundaries", "repeat_identity"]
    def answer(status, reason, **extra):
        return dict(status=status, reason=reason, gate_trace=dict(trace),
                    consumed_fields=consumed, production_authority=False, **extra)
    if not folds:
        return answer("UNTESTED", "forward data not supplied")
    if not measurement_trusted:
        return answer("UNTRUSTED_PENDING_REPLICATION", "measurement seal not valid")
    declared = plan["forward"]["folds"]
    if len(folds) != len(declared):
        return answer("UNTESTED", "fixed folds incomplete")
    required = {(a["id"], c["id"], account) for a in plan["arms"]
                for c in plan["cost_scenarios"] for account in plan["account_ids"]}
    primary, spread, controls = [], [], []
    floor = plan["inference"]["sample_floor"]
    counts = {"BASE": [0, set()], "SPREAD_011": [0, set()]}
    sample_ok = True
    try:
        for fold, fixed in zip(folds, declared):
            if any(fold[k] != fixed[k] for k in ("id", "start", "end_exclusive")):
                raise ValueError("fold dates differ from preregistration")
            if not fold["integrity"] or not fold["repeat_identity"]:
                raise ValueError("admission or repeat integrity failed")
            cells = fold["cells"]
            if set(cells) != required:
                raise ValueError("missing or extra declared cells")
            if any(c["unresolved"] or c["insolvency"] for c in cells.values()):
                return answer("INSUFFICIENT", "unresolved position or account insolvency")
            days = fold["observed_days"]
            books = {}
            for cell in cells.values():
                daily_book(cell["trades"], days)
            for cost_id in ("BASE", "SPREAD_011"):
                trades = cells[("SBR", cost_id, "baseline")]["trades"]
                if any(not datetime.fromisoformat(fixed["start"]) <= datetime.fromisoformat(t["decision_available_at"]) < datetime.fromisoformat(fixed["end_exclusive"])
                       for t in trades):
                    raise ValueError("decision outside its fold")
                book = daily_book(trades, days)
                books[cost_id] = book
                n = len(trades)
                entry_days = {t["decision_available_at"][:10] for t in trades}
                sample_ok &= n >= floor["per_fold_fills"] and len(entry_days) >= floor["per_fold_entry_days"]
                counts[cost_id][0] += n
                counts[cost_id][1] |= entry_days
            primary.append(books["BASE"])
            spread.append(books["SPREAD_011"])
            controls.append(daily_book(cells[("NO_TOUCH_CONTROL", "BASE", "baseline")]["trades"], days))
    except (ValueError, KeyError, TypeError) as exc:
        return answer("UNTRUSTED_PENDING_REPLICATION", str(exc))
    for n, days in counts.values():
        sample_ok &= n >= floor["total_fills"] and len(days) >= floor["distinct_entry_days"]
    trace["samples"] = bool(sample_ok)
    if not sample_ok:
        return answer("INSUFFICIENT", "prespecified fill/day floors unmet")
    pooled = np.concatenate(primary)
    pooled_control = np.concatenate(controls)
    bounds = moving_day_bounds(pooled, pooled_control, block_days=5,
                               replicates=10000, seed=20261013)
    trace["usable_bootstrap"] = bounds["usable"] >= 9990
    if not trace["usable_bootstrap"]:
        return answer("INSUFFICIENT", "fewer than9990usable resamples", bounds=bounds)
    trace["positive_pooled_lower"] = bounds["lower"] > 0
    trace["positive_incremental_lower"] = bounds["incremental_lower"] > 0
    trace["positive_each_fold"] = all(b[:,0].sum() > 0 for b in primary)
    trace["positive_spread_each_and_pooled"] = all(b[:,0].sum() > 0 for b in spread)
    trace["positive_without_swap_credits"] = bool(pooled[:,2].sum() > 0)
    if all(trace.values()):
        return answer("SUPPORTED", "every fixed net gate passes; model-conditional research only", bounds=bounds)
    if bounds["upper"] < 0:
        return answer("HARMFUL", "trusted adequate sample; upper95percent net expectancy below0", bounds=bounds)
    return answer("INSUFFICIENT", "precision/increment/robustness conditions unmet", bounds=bounds)
