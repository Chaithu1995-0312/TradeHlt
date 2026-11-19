"""Array parity for the confirmed-position gross exit contract.

Research transcription only. Two CPU oracles: the frozen
``results/research/crt_exit_alignment_20261019_v2/cpu_exit_vectors.json`` (partial-ON
vectors; its one partial-OFF vector predates the TP2-final rule and is reported as
superseded), and the LIVE reference ``research.gpu.cpu_reference.reference_rows``, which
drives today's engine (``execution.primitives.crt_exit_walk.walk_crt``) on the same cases.
TP1 partial off (2026-10-29) = TP1 is not an event; the whole position exits at TP2 or the
original stop. Money (costs, tax, INR) is booked on CPU by ``cpu_reference.book_rows``.
This module does not write that file, does not price cost or net R, and does
not change production behaviour.

Position decisions are the canonical step, batched across cases and scanned
one bar at a time:

- ``CRTEngine.advance_position``
- ``CRTEngine._intrabar_trigger_price`` (stop before target on a spanning bar)
- ``CRTEngine._displacement_origin_kill`` (strict close beyond the origin)
- ``ExecutionEngine.update_trade`` / ``close_structural`` / ``close_timeout``

Ledger prices and the initial-stop floor stay on the Python floats owned by
``backtest_v2._resolve_exit`` and ``TradeJournal.on_trade_opened`` /
``observe_open_bar`` / ``on_trade_closed``. Touch tests use float64. Float32
is refused because it can change a stop decision.

The array step uses only allocation, comparisons, ``where``, and arithmetic so
torch, numpy, and optional cupy cannot grow separate formulas. Default backend
is torch, on CUDA when ``torch.cuda.is_available()`` else CPU.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

# The buffer that produced the frozen ledger stop. Pinned to the helper value
# used when the vectors were frozen (tests/helpers/crt_config.py), not to a
# live config that can move later.
LEDGER_SL_ATR_BUFFER = 0.2
# Half-way trail inside ExecutionEngine.update_trade. The partial fraction
# books the ledger blend and does not move this stop.
TRAIL_FRACTION = 0.5

FROZEN_SHA256 = "358e2863061fddffa66e82b7f8e627515ef9d3eb7675428e713cb0df71d45837"
FROZEN_RELATIVE = "results/research/crt_exit_alignment_20261019_v2/cpu_exit_vectors.json"
RR_GROSS_BASIS = "actual"

_UNCHANGED = 0
_TP1 = 1
_STOPPED = 2
_TP2 = 3
_STRUCT = 4
_TIMEOUT = 5
_RESULT_NAME = {
    _UNCHANGED: "UNCHANGED",
    _TP1: "TP1",
    _STOPPED: "STOPPED",
    _TP2: "TP2",
    _STRUCT: "STOPPED_STRUCTURAL",
    _TIMEOUT: "TIMEOUT",
}
_STATUS_NAME = {
    _UNCHANGED: "OPEN",
    _TP1: "TP1",
    _STOPPED: "STOPPED",
    _TP2: "TP2",
    _STRUCT: "STOPPED_STRUCTURAL",
    _TIMEOUT: "TIMEOUT",
}
_REPO = Path(__file__).resolve().parents[3]


class _Backend:
    """Thin array adapter. Callers stay on allocation, where, and comparisons."""

    def __init__(self, name: str):
        self.kind = name
        if name == "torch":
            import torch
            self.lib = torch
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.cuda_available = bool(torch.cuda.is_available())
        elif name == "numpy":
            import numpy as np
            self.lib = np
            self.device = "cpu"
            self.cuda_available = False
        elif name == "cupy":
            try:
                import cupy as cp
            except ImportError as exc:
                raise ImportError(
                    "cupy is not installed; the default parity backend is torch.float64"
                ) from exc
            self.lib = cp
            self.device = "cuda"
            self.cuda_available = True
        else:
            raise ValueError(f"unknown parity backend {name!r}")

    def f64(self, values):
        if self.kind == "torch":
            return self.lib.tensor(list(values), dtype=self.lib.float64, device=self.device)
        return self.lib.asarray(list(values), dtype=self.lib.float64)

    def i64(self, values):
        if self.kind == "torch":
            return self.lib.tensor(list(values), dtype=self.lib.int64, device=self.device)
        return self.lib.asarray(list(values), dtype=self.lib.int64)

    def boolean(self, values):
        if self.kind == "torch":
            return self.lib.tensor(list(values), dtype=self.lib.bool, device=self.device)
        return self.lib.asarray(list(values), dtype=bool)

    def zeros_f64(self, n: int):
        if self.kind == "torch":
            return self.lib.zeros(n, dtype=self.lib.float64, device=self.device)
        return self.lib.zeros(n, dtype=self.lib.float64)

    def full_i64(self, n: int, value: int):
        if self.kind == "torch":
            return self.lib.full((n,), int(value), dtype=self.lib.int64, device=self.device)
        return self.lib.full(n, int(value), dtype=self.lib.int64)

    def where(self, cond, left, right):
        return self.lib.where(cond, left, right)

    def copy_i64(self, values):
        if self.kind == "torch":
            return values.clone()
        return values.copy()

    def item(self, values, index: int):
        if self.kind == "torch":
            return values[index].detach().cpu().item()
        return values[index].item()


def require_backend(name: str) -> None:
    """Import ``name`` or raise. CupY stays optional."""
    _Backend(name)


def backend_status() -> dict:
    """Report which array libraries import. Does not run a walk."""
    torch_available = False
    cuda_available = False
    try:
        import torch
        torch_available = True
        cuda_available = bool(torch.cuda.is_available())
    except ImportError:
        pass
    cupy_available = False
    try:
        import cupy  # noqa: F401
        cupy_available = True
    except ImportError:
        pass
    return {
        "torch_available": torch_available,
        "cuda_available": cuda_available,
        "cupy_available": cupy_available,
        "default_backend": "torch",
        "default_dtype": "float64",
        "economic_claims_allowed": False,
    }


def frozen_path(root: Path | None = None) -> Path:
    return (root or _REPO) / FROZEN_RELATIVE


def frozen_sha256(path: Path | None = None) -> str:
    target = path or frozen_path()
    return hashlib.sha256(target.read_bytes()).hexdigest()


def ledger_initial_stop(entry_price: float, stop_level: float, entry_atr_value: float, is_long: bool) -> float:
    """TradeJournal minimum-distance floor at zero slippage (entry fill = entry)."""
    minimum = LEDGER_SL_ATR_BUFFER * entry_atr_value
    raw_gap = abs(entry_price - stop_level)
    if entry_atr_value > 0 and raw_gap < minimum:
        if is_long:
            return entry_price - minimum
        return entry_price + minimum
    return stop_level


def _finite_price(value, label: str) -> float:
    if isinstance(value, bool) or not math.isfinite(float(value)) or float(value) <= 0:
        raise ValueError(f"invalid {label}")
    return float(value)


def _admit_bar(bar: dict, label: str) -> None:
    try:
        bar_open = float(bar["open"])
        bar_high = float(bar["high"])
        bar_low = float(bar["low"])
        bar_close = float(bar["close"])
        volume = float(bar["volume"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"invalid {label}") from exc
    if any(isinstance(bar[k], bool) or not math.isfinite(float(bar[k]))
           for k in ("open", "high", "low", "close", "volume")):
        raise ValueError(f"invalid {label}")
    if bar_low <= 0 or volume < 0:
        raise ValueError(f"invalid {label}")
    if bar_high < bar_open or bar_high < bar_low or bar_high < bar_close:
        raise ValueError(f"invalid {label}")
    if bar_low > bar_open or bar_low > bar_high or bar_low > bar_close:
        raise ValueError(f"invalid {label}")
    if not isinstance(bar.get("timestamp"), str) or not bar["timestamp"]:
        raise ValueError(f"{label} timestamp must be a string")
    if type(bar.get("index")) is not int:
        raise ValueError(f"{label} index must be an int")


def _prepare(case: dict) -> dict:
    direction = case["direction"]
    if direction not in ("long", "short"):
        raise ValueError(f"bad direction {direction!r}")
    is_long = direction == "long"
    entry_price = _finite_price(case["entry"], "entry")
    stop_level = _finite_price(case["sl"], "sl")
    target_one = _finite_price(case["tp1"], "tp1")
    target_two = _finite_price(case["tp2"], "tp2")
    if is_long and not (stop_level < entry_price <= target_one <= target_two):
        raise ValueError("invalid long target geometry")
    if (not is_long) and not (stop_level > entry_price >= target_one >= target_two):
        raise ValueError("invalid short target geometry")
    if type(case["entry_index"]) is not int or type(case["max_forward"]) is not int or case["max_forward"] < 1:
        raise ValueError("entry index and positive bar limit must be ints")
    entry_atr_value = _finite_price(case["entry_atr"], "entry_atr")
    for flag in ("intrabar_exits", "structural_enabled", "partial_tp_enabled", "end_of_feed"):
        if type(case[flag]) is not bool:
            raise ValueError(f"{flag} must be boolean")
    fraction = float(case["partial_fraction"])
    if not math.isfinite(fraction) or not 0.0 <= fraction <= 1.0:
        raise ValueError("invalid partial fraction")
    precedence = case["structural_precedence"]
    if precedence not in ("absolute", "after_resting_fills"):
        raise ValueError(f"unknown structural precedence {precedence!r}")
    origin = case["displacement_origin"]
    if origin is None:
        if case["structural_enabled"]:
            raise ValueError("enabled structural exit requires the recorded displacement origin")
        origin_price = 0.0
        has_origin = False
    else:
        origin_price = _finite_price(origin, "displacement origin")
        has_origin = True
    ttl = case["trade_ttl_candles"]
    if ttl is None:
        ttl_on = False
        ttl_value = 0
    elif type(ttl) is int and ttl >= 0:
        ttl_on = True
        ttl_value = ttl
    else:
        raise ValueError("trade TTL must be null or a non-negative int")
    entry_candle = case["entry_candle"]
    _admit_bar(entry_candle, "entry candle")
    if entry_candle["index"] != case["entry_index"]:
        raise ValueError("entry index differs from entry candle")
    future = list(case["future"])
    previous_index = case["entry_index"]
    previous_time = entry_candle["timestamp"]
    for offset, bar in enumerate(future):
        _admit_bar(bar, f"future bar {offset}")
        if bar["index"] != previous_index + 1:
            raise ValueError("future indices must be contiguous and strictly after entry")
        if bar["timestamp"] <= previous_time:
            raise ValueError("future timestamps must be strictly chronological")
        previous_index = bar["index"]
        previous_time = bar["timestamp"]
    ledger_stop = ledger_initial_stop(entry_price, stop_level, entry_atr_value, is_long)
    return {
        "is_long": is_long,
        "entry_price": entry_price,
        "stop_level": stop_level,
        "target_one": target_one,
        "target_two": target_two,
        "entry_index": case["entry_index"],
        "max_forward": case["max_forward"],
        "intrabar": case["intrabar_exits"],
        "structural": case["structural_enabled"],
        "absolute": precedence == "absolute",
        "partial_enabled": case["partial_tp_enabled"],
        "fraction": fraction,
        "end_of_feed": case["end_of_feed"],
        "origin_price": origin_price,
        "has_origin": has_origin,
        "ttl_on": ttl_on,
        "ttl_value": ttl_value,
        "entry_candle": entry_candle,
        "future": future,
        "window": min(len(future), case["max_forward"]),
        "ledger_stop": ledger_stop,
        "risk_distance": abs(entry_price - ledger_stop),
    }


def _ledger_price(before: str, result: str, filled: bool, partial_on: bool, fraction: float,
                  target_one: float, target_two: float, stop_level: float, bar_close: float):
    """Transcription of ``_resolve_exit`` for the engine results this walk can emit."""
    if result == "STOPPED_STRUCTURAL":
        if (before == "TP1" or filled) and partial_on:
            return fraction * target_one + (1.0 - fraction) * bar_close, "TP1_STRUCTURAL_STOP"
        return bar_close, "STOPPED_STRUCTURAL"
    if result == "TIMEOUT":
        if before == "TP1" and partial_on:
            return fraction * target_one + (1.0 - fraction) * bar_close, "TP1_TIMEOUT"
        return bar_close, "TIMEOUT"
    if result == "BACKTEST_END":
        if before == "TP1" and partial_on:
            return fraction * target_one + (1.0 - fraction) * bar_close, "BACKTEST_END"
        return bar_close, "BACKTEST_END"
    if result == "STOPPED":
        if before == "TP1" and partial_on:
            return fraction * target_one + (1.0 - fraction) * stop_level, "TP1_BE_STOP"
        return stop_level, "STOPPED"
    if result == "TP2":
        if before == "TP1" and partial_on:
            return fraction * target_one + (1.0 - fraction) * target_two, "TP1_TP2"
        return target_two, "TP2"
    if result == "TP1":
        return target_one, "TP1"
    raise RuntimeError(f"no ledger price for result {result}")


def _outcome(reason: str, exit_raw: float, entry_price: float, is_long: bool, risk_distance: float,
             duration: int, bars_to_tp1, mfe: float, mae: float) -> dict:
    price_move = (exit_raw - entry_price) if is_long else (entry_price - exit_raw)
    return {
        "outcome": reason,
        "rr_gross": round(price_move / risk_distance, 6),
        "exit_price": round(exit_raw, 8),
        "duration_candles": duration,
        "reached_tp1": bars_to_tp1 is not None,
        "bars_to_tp1": bars_to_tp1,
        "mfe": mfe,
        "mae": mae,
        "risk_distance": risk_distance,
        "exit_kind": reason,
        "gapped_stop": False,
        "ambiguous": False,
        "rr_band": None,
        "n_branches": 1,
        "rr_gross_basis": RR_GROSS_BASIS,
    }


def walk_cases(cases: list[dict], *, backend: str = "torch", dtype: str = "float64") -> list[dict]:
    """Walk confirmed-entry cases. ``dtype`` other than float64 is refused."""
    if dtype != "float64":
        raise ValueError("exit parity is float64 only; float32 touch tests change stop decisions")
    if not cases:
        return []
    prepared = [_prepare(case) for case in cases]
    xp = _Backend(backend)
    n = len(prepared)
    is_long = xp.boolean(row["is_long"] for row in prepared)
    intrabar = xp.boolean(row["intrabar"] for row in prepared)
    structural = xp.boolean(row["structural"] for row in prepared)
    absolute = xp.boolean(row["absolute"] for row in prepared)
    has_origin = xp.boolean(row["has_origin"] for row in prepared)
    partial_enabled = xp.boolean(row["partial_enabled"] for row in prepared)
    ttl_on = xp.boolean(row["ttl_on"] for row in prepared)
    entry_price = xp.f64(row["entry_price"] for row in prepared)
    stop_level = xp.f64(row["stop_level"] for row in prepared)
    target_one = xp.f64(row["target_one"] for row in prepared)
    target_two = xp.f64(row["target_two"] for row in prepared)
    origin_price = xp.f64(row["origin_price"] for row in prepared)
    entry_index = xp.i64(row["entry_index"] for row in prepared)
    ttl_value = xp.i64(row["ttl_value"] for row in prepared)
    window = xp.i64(row["window"] for row in prepared)
    alive = xp.boolean([True] * n)
    status = xp.full_i64(n, _UNCHANGED)
    favourable = xp.zeros_f64(n)
    adverse = xp.zeros_f64(n)
    horizon = max(row["window"] for row in prepared)
    steps: list[list[dict]] = [[] for _ in range(n)]
    bars_to_tp1: list[int | None] = [None] * n
    closed = [False] * n
    outcomes: list[dict | None] = [None] * n

    for t in range(horizon):
        in_window = alive & (window > t)
        bar_high = xp.f64(
            row["future"][t]["high"] if t < row["window"] else 0.0 for row in prepared
        )
        bar_low = xp.f64(
            row["future"][t]["low"] if t < row["window"] else 0.0 for row in prepared
        )
        bar_close = xp.f64(
            row["future"][t]["close"] if t < row["window"] else 0.0 for row in prepared
        )
        bar_index = xp.i64(
            row["future"][t]["index"] if t < row["window"] else 0 for row in prepared
        )
        favour = xp.where(is_long, bar_high - entry_price, entry_price - bar_low)
        adverse_bar = xp.where(is_long, bar_low - entry_price, entry_price - bar_high)
        favourable = xp.where(in_window & (favour > favourable), favour, favourable)
        adverse = xp.where(in_window & (adverse_bar < adverse), adverse_bar, adverse)

        stop_touch = xp.where(is_long, bar_low <= stop_level, bar_high >= stop_level)
        first_touch = xp.where(is_long, bar_high >= target_one, bar_low <= target_one)
        second_touch = xp.where(is_long, bar_high >= target_two, bar_low <= target_two)
        phase_tp1 = status == _TP1
        runner_trigger = xp.where(stop_touch, stop_level, xp.where(second_touch, target_two, bar_close))
        partial_open_trigger = xp.where(stop_touch, stop_level, xp.where(first_touch, target_one, bar_close))
        # TP1 partial off (TP2 final, 2026-10-29): an OPEN trade is triggered by its stop or
        # TP2 only, exactly like the runner (CRTEngine._intrabar_trigger_price).
        open_trigger = xp.where(partial_enabled, partial_open_trigger, runner_trigger)
        touch_trigger = xp.where(phase_tp1, runner_trigger, open_trigger)
        trigger = xp.where(intrabar, touch_trigger, bar_close)

        # ExecutionEngine.update_trade: TP2 > SL > TP1. A trigger through TP2 books TP2 from
        # either status (FR-016: a close-only gap through TP2 on an OPEN trade).
        hit_second = xp.where(is_long, trigger >= target_two, trigger <= target_two)
        hit_stop = xp.where(is_long, trigger <= stop_level, trigger >= stop_level)
        hit_first = (~phase_tp1) & partial_enabled & xp.where(
            is_long, trigger >= target_one, trigger <= target_one)
        res = xp.full_i64(n, _UNCHANGED)
        res = xp.where(hit_first, _TP1, res)
        res = xp.where(hit_stop, _STOPPED, res)
        res = xp.where(hit_second, _TP2, res)

        beyond = xp.where(is_long, bar_close < origin_price, bar_close > origin_price)
        kill = structural & has_origin & beyond
        absolute_fire = in_window & kill & absolute
        trail = entry_price + TRAIL_FRACTION * (target_one - entry_price)
        res = xp.where(in_window, res, _UNCHANGED)
        stop_level = xp.where(in_window & (~absolute_fire) & (res == _TP1), trail, stop_level)
        filled = in_window & (~absolute_fire) & kill & (res == _TP1)
        resting = in_window & (~absolute_fire) & kill & ((res == _UNCHANGED) | (res == _TP1))
        res = xp.where(absolute_fire, _STRUCT, res)
        res = xp.where(resting, _STRUCT, res)
        age = bar_index - entry_index
        ttl_fire = in_window & (res == _UNCHANGED) & ttl_on & (age >= ttl_value)
        res = xp.where(ttl_fire, _TIMEOUT, res)

        before = xp.copy_i64(status)
        after = before
        after = xp.where(res == _TP1, _TP1, after)
        after = xp.where(res == _STOPPED, _STOPPED, after)
        after = xp.where(res == _TP2, _TP2, after)
        after = xp.where(res == _STRUCT, _STRUCT, after)
        after = xp.where(res == _TIMEOUT, _TIMEOUT, after)
        status = xp.where(in_window, after, status)
        keep_open = (res == _UNCHANGED) | ((res == _TP1) & partial_enabled)
        alive = xp.where(in_window, keep_open, alive)

        for i, row in enumerate(prepared):
            if not bool(xp.item(in_window, i)):
                continue
            result_code = int(xp.item(res, i))
            result_name = _RESULT_NAME[result_code]
            before_name = _STATUS_NAME[int(xp.item(before, i))]
            filled_bar = bool(xp.item(filled, i))
            if result_code == _TP1 or filled_bar:
                bars_to_tp1[i] = t + 1
            stop_now = float(xp.item(stop_level, i))
            bar = row["future"][t]
            steps[i].append({
                "index": bar["index"],
                "timestamp": bar["timestamp"],
                "before": before_name,
                "result": result_name,
                "after": _STATUS_NAME[int(xp.item(after, i))],
                "sl": stop_now,
                "tp1_filled_this_bar": filled_bar,
            })
            if bool(xp.item(keep_open, i)):
                continue
            exit_raw, reason = _ledger_price(
                before_name, result_name, filled_bar, row["partial_enabled"], row["fraction"],
                row["target_one"], row["target_two"], stop_now, float(bar["close"]),
            )
            outcomes[i] = _outcome(
                reason, exit_raw, row["entry_price"], row["is_long"], row["risk_distance"],
                bar["index"] - row["entry_index"], bars_to_tp1[i],
                float(xp.item(favourable, i)), float(xp.item(adverse, i)),
            )
            closed[i] = True

    results = []
    for i, row in enumerate(prepared):
        if not closed[i] and row["end_of_feed"] and len(row["future"]) <= row["max_forward"]:
            last = row["future"][-1] if row["future"] else row["entry_candle"]
            exit_raw, reason = _ledger_price(
                _STATUS_NAME[int(xp.item(status, i))], "BACKTEST_END", False,
                row["partial_enabled"], row["fraction"], row["target_one"], row["target_two"],
                float(xp.item(stop_level, i)), float(last["close"]),
            )
            outcomes[i] = _outcome(
                reason, exit_raw, row["entry_price"], row["is_long"],
                row["risk_distance"], last["index"] - row["entry_index"], bars_to_tp1[i],
                float(xp.item(favourable, i)), float(xp.item(adverse, i)),
            )
            walk_status = "CLOSED_AT_FEED_END"
        elif closed[i]:
            walk_status = "CLOSED"
        else:
            walk_status = "OPEN_AT_LIMIT"
        results.append({
            "status": walk_status,
            "outcome": outcomes[i],
            "steps": steps[i],
            "ledger_initial_sl": row["ledger_stop"],
            "economic_claims_allowed": False,
        })
    return results


def _max(current: float, candidate: float) -> float:
    return candidate if candidate > current else current


def compare_walk(expected_rows: list[dict], actual_rows: list[dict], *,
                 exit_abs_tol: float, rr_abs_tol: float) -> dict:
    """Compare walk outputs to frozen expected objects. Tolerance is caller-supplied."""
    if len(expected_rows) != len(actual_rows):
        raise ValueError(f"vector count {len(expected_rows)} != walk count {len(actual_rows)}")
    mismatches: list[str] = []
    max_abs = {"rr": 0.0, "exit": 0.0, "mfe": 0.0, "mae": 0.0, "risk": 0.0,
               "ledger_sl": 0.0, "step_sl": 0.0}
    n_closed = n_open = n_feed_end = 0
    for case, got in zip(expected_rows, actual_rows):
        name = f"{case['name']}/{case['direction']}"
        exp = case["expected"]
        if got["status"] == "CLOSED":
            n_closed += 1
        elif got["status"] == "OPEN_AT_LIMIT":
            n_open += 1
        elif got["status"] == "CLOSED_AT_FEED_END":
            n_feed_end += 1
        if got["status"] != exp["status"]:
            mismatches.append(f"{name} status {got['status']} != {exp['status']}")
        gap = abs(float(got["ledger_initial_sl"]) - float(exp["ledger_initial_sl"]))
        max_abs["ledger_sl"] = _max(max_abs["ledger_sl"], gap)
        if gap > exit_abs_tol:
            mismatches.append(f"{name} ledger_initial_sl diff {gap}")
        if (got["outcome"] is None) != (exp["outcome"] is None):
            mismatches.append(f"{name} outcome presence")
        elif got["outcome"] is not None:
            left, right = got["outcome"], exp["outcome"]
            for key in ("outcome", "exit_kind", "gapped_stop", "ambiguous", "rr_band",
                        "n_branches", "rr_gross_basis", "reached_tp1", "bars_to_tp1",
                        "duration_candles"):
                if left[key] != right[key]:
                    mismatches.append(f"{name} {key} {left[key]!r} != {right[key]!r}")
            for key, bucket, tol in (
                ("rr_gross", "rr", rr_abs_tol),
                ("exit_price", "exit", exit_abs_tol),
                ("mfe", "mfe", exit_abs_tol),
                ("mae", "mae", exit_abs_tol),
                ("risk_distance", "risk", exit_abs_tol),
            ):
                gap = abs(float(left[key]) - float(right[key]))
                max_abs[bucket] = _max(max_abs[bucket], gap)
                if gap > tol:
                    mismatches.append(f"{name} {key} diff {gap}")
            if "cost_r" in left or "y_R_net" in left:
                mismatches.append(f"{name} outcome carries cost or net")
        if len(got["steps"]) != len(exp["steps"]):
            mismatches.append(f"{name} step count {len(got['steps'])} != {len(exp['steps'])}")
        for index, (got_step, exp_step) in enumerate(zip(got["steps"], exp["steps"])):
            for key in ("index", "timestamp", "before", "result", "after", "tp1_filled_this_bar"):
                if got_step[key] != exp_step[key]:
                    mismatches.append(
                        f"{name} step {index} {key} {got_step[key]!r} != {exp_step[key]!r}"
                    )
            gap = abs(float(got_step["sl"]) - float(exp_step["sl"]))
            max_abs["step_sl"] = _max(max_abs["step_sl"], gap)
            if gap > exit_abs_tol:
                mismatches.append(f"{name} step {index} sl diff {gap}")
        if got.get("economic_claims_allowed") is not False:
            mismatches.append(f"{name} economic claim flag")
    return {
        "n_compared": len(actual_rows),
        "n_closed": n_closed,
        "n_open": n_open,
        "n_feed_end": n_feed_end,
        "max_abs_rr": max_abs["rr"],
        "max_abs_exit": max_abs["exit"],
        "max_abs_mfe": max_abs["mfe"],
        "max_abs_mae": max_abs["mae"],
        "max_abs_risk": max_abs["risk"],
        "max_abs_ledger_sl": max_abs["ledger_sl"],
        "max_abs_step_sl": max_abs["step_sl"],
        "n_categorical_mismatches": len(mismatches),
        "mismatches": mismatches,
        "exit_abs_tol": exit_abs_tol,
        "rr_abs_tol": rr_abs_tol,
        "economic_claims_allowed": False,
    }


def compare_frozen(*, backend: str = "torch", exit_abs_tol: float, rr_abs_tol: float,
                   root: Path | None = None) -> dict:
    """Walk the frozen vectors and compare. Does not write the fixture."""
    path = frozen_path(root)
    payload = path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if digest != FROZEN_SHA256:
        raise ValueError(f"frozen exit vectors hash {digest} != {FROZEN_SHA256}")
    import json
    document = json.loads(payload.decode("utf-8"))
    if document.get("gpu_executed") is not False:
        raise ValueError("frozen fixture gpu_executed is not false; refusing to treat it as the CPU oracle")
    # The partial-OFF vectors were frozen when "partial off" closed the whole trade at TP1;
    # since 2026-10-29 it means TP2-only (no config may enable a partial, require_tp2_final).
    # They are reported, not compared; the live CPU reference covers the current policy.
    superseded = [row for row in document["vectors"] if not row["inputs"]["partial_tp_enabled"]]
    vectors = [row for row in document["vectors"] if row["inputs"]["partial_tp_enabled"]]
    walked = walk_cases(
        [{**row["inputs"], "direction": row["direction"]} for row in vectors],
        backend=backend,
    )
    report = compare_walk(vectors, walked, exit_abs_tol=exit_abs_tol, rr_abs_tol=rr_abs_tol)
    report.update({
        "backend": backend,
        "device": str(_Backend(backend).device),
        "dtype": "float64",
        "cuda_available": backend_status()["cuda_available"],
        "cupy_available": backend_status()["cupy_available"],
        "frozen_sha256": digest,
        "frozen_gpu_executed": False,
        "n_superseded": len(superseded),
        "superseded_reason": "partial-OFF vectors frozen under close-at-TP1; TP2 final since 2026-10-29",
        "economic_claims_allowed": False,
    })
    return report
