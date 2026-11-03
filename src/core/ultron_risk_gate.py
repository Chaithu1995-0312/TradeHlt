"""
ultron_risk_gate.py
===================
CANONICAL NAMING:
  UltronRiskGate  (THIS FILE) = CAPITAL PROTECTION LAYER.
                    Validates position sizing, drawdown, and exposure limits.
                    Called externally by live_engine_hook.py AFTER
                    EngineRunner.run() + ExecutionPlannerV1_2.plan().

  RegimeGovernor  (regime_governor.py) = SIGNAL-QUALITY FILTER.
                    Step 6 inside EngineRunner. Regime-based penalties + daily quota.
                    NOT a capital gate. (Class name: UltronGovernor — backward compat.)

Ultron Risk Gate v1 — final approval layer before execution.

Architecture position:
    Layer 1 (Intelligence) → EngineRunner.run()         → decision + score + regime
    Layer 2 (Planner)      → ExecutionPlannerV1_2.plan() → entry/SL/TP/RR/hint
    Layer 3 (This module)  → UltronRiskGate.evaluate()   → final approval + final size
    Layer 4 (Executor)     → broker stub (offline)

Design principles:
    - Deterministic: same inputs always produce same output.
    - No external dependencies (only datetime, typing) + the sizing bridge.
    - Pure class with config injected at construction.
    - Hard-reject on any limit breach; no partial overrides.
    - Separation of concerns: position sizing is FINAL here, not in planner.
    - Sizing is risk-based in the DEPOSIT currency (INR) and emits broker LOTS via
      core.position_sizing.size_trade_lots (D11, 2026-09-30). Below the broker's
      minimum lot the trade is REJECTED ("size_below_min_lot") — never rounded up.
"""

from __future__ import annotations
import json
import logging
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from utils.logging_config import get_flow_logger
from config_layer.strict_config import (
    ConfigKeyMissingError,  # noqa: F401  (re-exported for callers/tests)
    missing_keys,
    missing_reason,
    require_all,
)
# D11 (2026-09-30): sizing no longer happens here. The ONE sizing bridge is
# core.position_sizing.size_trade_lots — Ultron's final size, the live hook's
# position_size_hint and the backtest CapitalCurve all call it, so the three rails
# cannot disagree in units. `final_position_size` therefore means LOTS, not ounces.
from core.position_sizing import (
    REASON_SIZE_BELOW_MIN_LOT,  # noqa: F401  (re-exported for callers/tests)
    SPEC_SECTION,
    AccountRules,
    NetTargetPolicy,
    evaluate_net_target,
    floor_to_lot_step,
    instrument_spec,
    size_trade_lots,
    stop_round_trip_cost_per_unit,
)

logger = get_flow_logger("ULTRON_RISK_GATE")

# FRAG-1 fix: persisted kill-switch state file.
# Written atomically on first trip; cleared only by reset_kill_switch().
# Lives outside the registry dir so it survives config reloads.
_KS_STATE_PATH = Path(__file__).resolve().parents[2] / "logs" / "kill_switch_state.json"

# EPIC-84 STORY-84.2: the module-level DEFAULT_CONFIG and its merge are gone. Every key in
# ``UltronRiskGate._REQUIRED_KEYS`` must be declared in the ``ultron_risk_gate`` config section;
# a missing key raises ``ConfigKeyMissingError`` at construction. Per-trade / portfolio payload
# values listed in ``_REQUIRED_TRADE_KEYS`` / ``_REQUIRED_PORTFOLIO_KEYS`` that are absent at
# trade time REJECT that one trade with reason ``config_key_missing:<payload>.<key>`` (the
# engine keeps running) instead of substituting a literal (was: risk_percent 0.5,
# account_balance 10000.0, rr_ratio/entry/stop 0.0, counters 0).


class UltronRiskGate:
    """
    Deterministic risk validator. Consumes Execution Planner output and
    portfolio state; returns approve/reject with final position size.

    Checks (in order — first failure rejects immediately):
        1. TTL enforcement    — signal expired?
        2. RR floor           — rr_ratio < min?
        3. Daily trade limit  — too many trades today?
        4. Kill switch        — daily loss limit breached?
        5. Portfolio exposure — would exceed max_portfolio_risk_pct?
        6. SL distance        — entry == SL? (divide-by-zero guard)
        7. Position sizing    — compute final_position_size in BROKER LOTS
                                (risk-INR -> USD -> units -> lots; below the broker
                                minimum lot REJECTS with "size_below_min_lot")
        8. Min net target     — only when a NetTargetPolicy is injected: TP2 profit at
                                the final size, after measured round-trip cost and tax,
                                must reach the declared share of the trade's investment
                                ("net_target_below_min"; unpriceable -> "net_target_unpriced")

    Usage
    -----
        gate = UltronRiskGate(config)
        result = gate.evaluate(trade, portfolio_state)
    """

    # ── Required configuration keys (ultron_risk_gate section; no defaults) ──
    _REQUIRED_KEYS: tuple[str, ...] = (
        "disabled",
        "max_portfolio_risk_pct",
        "max_trades_per_day",
        "max_daily_loss_pct",
        "min_rr_ratio",
        # Execution cost tax (audit fix 2026-05-14): 0.0 / 0.0 disables the tax.
        "spread_pips",
        "slippage_pips",
        "pip_size",
        # FRAG-6 minimum SL distance: 0.0 disables the guard.
        "min_sl_pips",
    )

    # ── Per-trade payload values: absent at trade time -> REJECT (never a literal) ──
    _REQUIRED_TRADE_KEYS: tuple[str, ...] = (
        "rr_ratio",
        "entry_price",
        "stop_loss",
        "direction",
        "take_profit_1",
    )
    _REQUIRED_PORTFOLIO_KEYS: tuple[str, ...] = (
        "account_balance",
        "total_open_risk_pct",
        "trades_today",
        "daily_loss_pct",
        "open_positions",
    )

    def __init__(
        self,
        config: dict[str, Any],
        *,
        instrument_specs: dict[str, Any] | None = None,
        usd_inr_rate: float | None = None,
        net_target_policy: NetTargetPolicy | None = None,
        account_rules: AccountRules | None = None,
        tp1_fraction: float | None = None,
        safety_state_path: Path | None = None,
        allow_demo_assumptions: bool = False,
    ) -> None:
        """
        Parameters
        ----------
        config : dict
            The ``ultron_risk_gate`` config section. Every key in ``_REQUIRED_KEYS``
            must be present; a missing key raises ``ConfigKeyMissingError`` naming it.
        instrument_specs : dict | None
            The TOP-LEVEL ``instrument_specs`` section (broker contract facts:
            contract_size / lot_step / lot_min / lot_max). Required to size anything:
            absent/unresolved -> each trade REJECTS with
            ``config_key_missing:instrument_specs...`` (never a literal size).
        usd_inr_rate : float | None
            The declared ``capital_management.usd_to_inr_rate``. REQUIRED here rather
            than re-declared in this section. Absent -> per-trade REJECT.

        net_target_policy : NetTargetPolicy | None
            The user's min-net-target rule, resolved by the caller with
            ``NetTargetPolicy.from_capital_management`` (None = declared off). When set,
            every trade needs ``take_profit_1`` and ``take_profit_2`` and is judged after
            sizing on the completed trade (Check 8).
        tp1_fraction : float | None
            Share of the lots closed at TP1 (``tp1_fraction_from_execution_planner``).
            Required when ``net_target_policy`` is set; absent -> per-trade REJECT.

        Construction deliberately does NOT require the two sizing inputs: callers that
        only exercise non-sizing checks (RR floor, TTL, kill switch, exposure) keep
        working unchanged, and the sizing step fails closed on its own.
        """
        require_all(
            config, self._REQUIRED_KEYS,
            section_name="ultron_risk_gate", consumer="UltronRiskGate",
        )
        self.config: dict[str, Any] = dict(config)
        self._allow_demo_assumptions = allow_demo_assumptions
        self._safety_path = Path(safety_state_path) if safety_state_path is not None else _KS_STATE_PATH
        # D11 sizing context (top-level instrument_specs + capital_management rate).
        # Kept as a plain dict / float; validated per trade so a config regression
        # REJECTS the trade instead of taking down the engine (STORY-84.2 shape).
        self._instrument_specs: dict[str, Any] = (
            dict(instrument_specs) if isinstance(instrument_specs, dict) else {}
        )
        self._usd_inr_rate: float | None = (
            None if usd_inr_rate is None else float(usd_inr_rate)
        )
        self._net_target_policy: NetTargetPolicy | None = net_target_policy
        self._tp1_fraction: float | None = None if tp1_fraction is None else float(tp1_fraction)
        # Account rules (user 2026-10-21): the selected account's stop budget
        # (max_sl_fraction_of_trade x per_trade_investment_pct x K) replaces the
        # trade's risk_percent / max_risk_per_trade_pct. None -> sizing REJECTS.
        self._account_rules: AccountRules | None = account_rules
        # FRAG-1 fix: load persisted kill-switch state from disk so the gate
        # cannot be bypassed across instantiations by resetting daily_loss_pct.
        self._kill_switch_tripped: bool = self._load_ks_state()

    def gate_limit(self, name: str) -> float:
        """A per-account limit (user 2026-11-02): the selected account's own value, else this gate's."""
        if self._account_rules is None:
            return float(self.config[name])
        return self._account_rules.gate_limit(name, self.config)

    # ── Kill-switch state persistence (FRAG-1 fix) ───────────────────────────

    def _load_ks_state(self) -> bool:
        """Read shared state; corrupt safety state blocks admission."""
        try:
            from uat.safety_state import read
            return read(getattr(self, '_safety_path', _KS_STATE_PATH))['tripped']
        except Exception:
            return True

    def _save_ks_state(self, tripped: bool, reason: str = "") -> None:
        """Mutate only the risk latch; preserve loss/operator state."""
        from uat.safety_state import automatic
        automatic('risk', tripped, reason, path=getattr(self, '_safety_path', _KS_STATE_PATH))

    def is_tripped(self) -> bool:
        """Read-only kill-switch view. Does not call evaluate() and does not write the file."""
        return bool(self._load_ks_state())

    def reset_kill_switch(self) -> None:
        """
        Clear the persisted kill-switch state — operator admin action.

        Call this at the start of a new trading day or after manual review
        confirms the risk condition has been resolved.  The gate will resume
        approving trades on the next evaluate() call after reset.
        """
        self._kill_switch_tripped = False
        self._save_ks_state(False, reason="reset_by_operator")
        logger.warning("UltronRiskGate: kill switch reset by operator call.")

    # ── Public interface ──────────────────────────────────────────────────────

    def evaluate(
        self,
        trade: dict[str, Any],
        portfolio_state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Evaluate a trade plan against portfolio risk constraints.

        Parameters
        ----------
        trade : dict
            Output from ExecutionPlannerV1_2.plan() with decision == "execute".
            Required keys:
                execution_id, entry_price, stop_loss, rr_ratio, risk_percent,
                expires_at, position_size_hint (may be None).
        portfolio_state : dict
            Current portfolio snapshot.
            Required keys:
                account_balance (float)   — total account balance in base currency
                total_open_risk_pct (float) — sum of risk% for all open positions
                trades_today (int)        — count of trades taken today
                daily_loss_pct (float)    — realized loss today as % of balance
                open_positions (int)      — number of currently open positions

        Returns
        -------
        dict with keys:
            decision           : "approve" | "reject"
            execution_id       : str
            final_position_size: float  (BROKER LOTS; 0.0 on reject)
            risk_reason        : str
            portfolio_state    : dict with updated total_risk and open_positions
        """
        # ── Gate disabled (backtest / testing bypass) ────────────────────────
        if self.config["disabled"]:
            logger.info("UltronRiskGate: DISABLED — pass-through (no risk checks applied)")
            # The pass-through size is a per-trade value: absent -> REJECT, never 0.0.
            _missing_size = missing_keys(trade, ("position_size",))
            if _missing_size:
                return self._reject(trade, missing_reason("trade", _missing_size), portfolio_state)
            return {
                "decision": "approve",
                "risk_reason": "gate_disabled",
                "execution_id": trade.get("execution_id", "UNKNOWN"),
                "final_position_size": float(trade["position_size"]),
                "portfolio_state": portfolio_state,
            }

        execution_id = trade.get("execution_id", "UNKNOWN")

        # ── Check 0: Persisted kill-switch state (FRAG-1 fix) ────────────────
        # Guards against callers that reset daily_loss_pct between calls to
        # bypass the stateless Check 4.  The flag is cleared only via
        # reset_kill_switch() — an explicit operator action.
        if self.is_tripped():
            logger.warning(
                "UltronRiskGate: kill switch ACTIVE (persisted) — "
                "blocking execution_id=%s. Call reset_kill_switch() to re-enable.",
                execution_id,
            )
            return self._reject(trade, "kill_switch_active", portfolio_state)

        # ── Check 0b: per-trade payload completeness (EPIC-84 STORY-84.2) ────
        # A value the trade or portfolio snapshot must carry is never substituted by a
        # literal: the trade is REJECTED with a named reason; the engine keeps running.
        _missing_trade = missing_keys(trade, self._REQUIRED_TRADE_KEYS)
        if _missing_trade:
            return self._reject(trade, missing_reason("trade", _missing_trade), portfolio_state)
        _missing_ps = missing_keys(portfolio_state, self._REQUIRED_PORTFOLIO_KEYS)
        if _missing_ps:
            return self._reject(
                trade, missing_reason("portfolio_state", _missing_ps), portfolio_state,
            )

        # Unknown capital/exposure/loss cannot establish permission to trade. Validate
        # before comparisons or integer coercion (NaN comparisons otherwise skip limits).
        from numbers import Real
        for key in self._REQUIRED_PORTFOLIO_KEYS:
            value = portfolio_state[key]
            if (isinstance(value, bool) or not isinstance(value, Real)
                    or not math.isfinite(value) or value < 0
                    or (key in ("trades_today", "open_positions") and not float(value).is_integer())):
                return self._reject(trade, f"invalid_portfolio_state:{key}", portfolio_state)

        # ── Check 1: TTL ─────────────────────────────────────────────────────
        expires_at_raw = trade.get("expires_at")
        if expires_at_raw:
            try:
                expires_at = datetime.fromisoformat(str(expires_at_raw))
                # Make timezone-aware if naive
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                if now > expires_at:
                    return self._reject(trade, "expired_signal", portfolio_state)
            except (ValueError, TypeError):
                # Malformed timestamp — treat as expired for safety
                return self._reject(trade, "malformed_expires_at", portfolio_state)

        # ── Check 2: RR floor (with spread+slippage tax) ────────────────────
        # The supplied score cannot establish a correctly sided economic bracket.
        from features.reward_bracket import reward_risk_clears
        try:
            entry = float(trade["entry_price"])
            sl = float(trade["stop_loss"])
            target = float(trade["take_profit_1"])
            supplied_rr = float(trade["rr_ratio"])
        except (ValueError, TypeError, OverflowError):
            return self._reject(trade, "invalid_price_or_rr", portfolio_state)
        direction = trade['direction']
        if (isinstance(direction, bool) or direction not in (-1, 1)
                or not all(math.isfinite(v) for v in (entry, sl, target, supplied_rr))
                or supplied_rr < 0):
            return self._reject(trade, "invalid_price_or_rr", portfolio_state)
        if entry == sl:
            return self._reject(trade, "invalid_sl_distance", portfolio_state)
        if not reward_risk_clears(entry, sl, target, math.ulp(1.0), direction):
            return self._reject(trade, "invalid_directional_bracket", portfolio_state)
        if 'take_profit_2' in trade:
            try:
                target2 = float(trade['take_profit_2'])
            except (ValueError, TypeError, OverflowError):
                return self._reject(trade, "invalid_directional_bracket", portfolio_state)
            if not reward_risk_clears(entry, sl, target2, math.ulp(1.0), direction):
                return self._reject(trade, "invalid_directional_bracket", portfolio_state)
            target = target2   # TP2 is the final target in every config: rr_ratio is reward to TP2
        # Conservative supplied RR may already include planner costs. It may lower
        # admission but can never inflate the actual forward bracket's RR.
        rr_ratio = min(supplied_rr, abs(target - entry) / abs(entry - sl))
        min_rr     = float(self.config["min_rr_ratio"])
        # Execution cost tax: deduct spread+slippage as a fraction of sl_distance.
        # Only applied when both pip_size > 0 and cost pips > 0.
        spread_pips   = float(self.config["spread_pips"])
        slippage_pips = float(self.config["slippage_pips"])
        pip_size      = float(self.config["pip_size"])
        total_cost_pips = spread_pips + slippage_pips
        if total_cost_pips > 0 and pip_size > 0:
            entry = float(trade["entry_price"])
            sl    = float(trade["stop_loss"])
            sl_distance = abs(entry - sl)
            if sl_distance > 0:
                cost_as_rr_fraction = (total_cost_pips * pip_size) / sl_distance
                rr_ratio = max(0.0, rr_ratio - cost_as_rr_fraction)
        if rr_ratio < min_rr:
            return self._reject(trade, "rr_too_low_after_costs", portfolio_state)

        # ── Check 2.5: Per-symbol duplicate position guard (FRAG-2) ──────────
        # Only enforced when the caller populates portfolio_state["positions"].
        # Legacy callers that omit "positions" are unaffected (empty dict = skip).
        instrument = trade.get("symbol", trade.get("instrument", ""))
        if instrument:
            open_pos_map = portfolio_state.get("positions", {})
            if open_pos_map.get(instrument):
                logger.warning(
                    "UltronRiskGate: position already open for %s — "
                    "rejecting duplicate (FRAG-2).", instrument,
                )
                return self._reject(trade, "position_already_open", portfolio_state)

        # ── Check 3: Daily trade limit ────────────────────────────────────────
        trades_today = int(portfolio_state["trades_today"])
        if trades_today >= int(self.config["max_trades_per_day"]):
            return self._reject(trade, "daily_limit", portfolio_state)

        # ── Check 4: Kill switch (daily loss) ────────────────────────────────
        daily_loss = float(portfolio_state["daily_loss_pct"])
        max_daily_loss = self.gate_limit("max_daily_loss_pct")
        if daily_loss >= max_daily_loss:
            # FRAG-1: persist flag so subsequent calls are blocked even if the
            # caller resets daily_loss_pct to 0.  Cleared only by reset_kill_switch().
            self._kill_switch_tripped = True
            self._save_ks_state(
                True,
                reason=(
                    f"daily_loss_pct={daily_loss:.2f}% >= "
                    f"max_daily_loss_pct={max_daily_loss}%"
                ),
            )
            logger.error(
                "UltronRiskGate: kill switch TRIPPED — daily_loss=%.2f%% >= limit=%.2f%%. "
                "State persisted to %s. Call reset_kill_switch() to re-enable.",
                daily_loss, max_daily_loss, _KS_STATE_PATH,
            )
            return self._reject(trade, "kill_switch", portfolio_state)

        # ── Check 5: Portfolio exposure cap ──────────────────────────────────
        open_risk = float(portfolio_state["total_open_risk_pct"])
        # Account rules (2026-10-21): the per-trade risk is the selected account's stop
        # budget SL_max / K, in PERCENT here (portfolio caps are percent). Fail closed.
        if self._account_rules is None:
            return self._reject(
                trade, missing_reason("config", ["capital_management.active_account"]),
                portfolio_state,
            )
        allowed_risk = self._account_rules.max_sl_fraction_of_capital * 100.0

        max_portfolio = self.gate_limit("max_portfolio_risk_pct")
        if open_risk + allowed_risk > max_portfolio:
            return self._reject(trade, "over_exposure", portfolio_state)

        # ── Check 6: Valid SL distance ────────────────────────────────────────
        entry = float(trade["entry_price"])
        sl = float(trade["stop_loss"])
        risk_per_unit = abs(entry - sl)
        if risk_per_unit == 0.0:
            return self._reject(trade, "invalid_sl_distance", portfolio_state)

        # ── Check 6b: Minimum SL distance enforcement (FRAG-6) ───────────────
        # Prevents trades where the SL is so tight that spread + slippage
        # would consume the entire risk distance.  Only enforced when
        # min_sl_pips > 0 and pip_size > 0 (0.0 = disabled, backtest default).
        min_sl_pips = float(self.config["min_sl_pips"])
        if min_sl_pips > 0 and pip_size > 0:
            sl_pips = risk_per_unit / pip_size
            # Effective minimum: the larger of min_sl_pips and 2× spread
            from config_layer.semantic_parameters import policy
            min_from_spread = spread_pips * policy('ultron.stop.spread_multiplier')
            effective_min_sl_pips = max(min_sl_pips, min_from_spread)
            if sl_pips < effective_min_sl_pips:
                logger.warning(
                    "UltronRiskGate: SL too tight — sl_pips=%.2f < effective_min=%.2f "
                    "(min_sl_pips=%.2f, spread×2=%.2f). Rejecting (FRAG-6).",
                    sl_pips, effective_min_sl_pips, min_sl_pips, min_from_spread,
                )
                return self._reject(trade, "sl_distance_too_tight", portfolio_state)

        # ── Check 7: Position sizing (final, in BROKER LOTS) ──────────────────
        # D11 (2026-09-30): the risk budget is in the DEPOSIT currency (INR). It is
        # converted USD-side, turned into instrument units and then into LOTS by the
        # ONE shared bridge — the same function the live hook's position_size_hint and
        # the backtest CapitalCurve call. A budget that cannot buy the broker's
        # minimum lot REJECTS this trade; it is never rounded up.
        balance = float(portfolio_state["account_balance"])   # INR (deposit currency)
        # SL_max = max_sl_fraction_of_trade x I, I = per_trade_investment_pct x K (selected account).
        # The live balance does not size the trade (the account rules fix K), but an empty
        # account can never trade.
        risk_capital_inr = self._account_rules.max_sl_inr
        if risk_capital_inr <= 0 or balance <= 0:
            return self._reject(trade, "position_size_zero", portfolio_state)

        # `missing_keys` only checks key PRESENCE — self._usd_inr_rate/_instrument_specs
        # are always present as attributes (possibly None/{}), so it would never catch
        # an unconfigured gate and Check 7 would crash on float(None) below instead of
        # rejecting. Check the actual sizing-context values directly.
        missing_sizing = [
            name for name, value in (
                ("usd_inr_rate", self._usd_inr_rate),
                ("instrument_specs", self._instrument_specs),
            ) if not value
        ]
        if missing_sizing:
            return self._reject(
                trade, missing_reason("sizing", missing_sizing), portfolio_state,
            )
        instrument = str(trade.get("symbol", trade.get("instrument", "")))
        try:
            spec = instrument_spec(
                self._instrument_specs, instrument, consumer="UltronRiskGate",
            )
        except (ConfigKeyMissingError, TypeError) as exc:
            # An undeclared instrument fails CLOSED: a size is never guessed from a
            # missing contract spec (F-110). Reason names the exact key.
            logger.error(
                "UltronRiskGate: no declared broker contract spec for %r — rejecting "
                "(sizing is never guessed). %s", instrument, exc,
            )
            keys = list(getattr(exc, "missing", ()) or ()) or [instrument or "<instrument>"]
            return self._reject(trade, missing_reason(SPEC_SECTION, keys), portfolio_state)

        # Fixed ₹3,000 (user 2026-10-29): size against the stop distance PLUS the measured
        # round-trip cost of a stop exit, so a full stop never loses more than the budget.
        # An instrument with no declared cost block sizes on the price distance alone.
        try:
            stop_cost = stop_round_trip_cost_per_unit(
                self._instrument_specs, instrument, consumer="UltronRiskGate",
                price=max(entry, sl), allow_demo_assumptions=self._allow_demo_assumptions) or 0.0
        except Exception as exc:   # declared but incomplete/unmeasured: fail closed
            return self._reject(trade, f"sizing_cost_unpriced:{exc}", portfolio_state)
        lots, size_reason = size_trade_lots(
            risk_capital_inr,
            float(self._usd_inr_rate),
            risk_per_unit + stop_cost,
            float(spec["contract_size"]),
            float(spec["lot_step"]),
            float(spec["lot_min"]),
            float(spec["lot_max"]),
        )
        if lots is None:
            logger.warning(
                "UltronRiskGate: sizing REJECT (%s) — execution_id=%s instrument=%s "
                "risk=%.2f INR (=%.4f USD) stop_distance=%.6f contract_size=%s "
                "lot_min=%s. Below the broker minimum lot is never rounded up.",
                size_reason, execution_id, instrument, risk_capital_inr,
                risk_capital_inr / float(self._usd_inr_rate), risk_per_unit,
                spec["contract_size"], spec["lot_min"],
            )
            return self._reject(
                trade, size_reason or REASON_SIZE_BELOW_MIN_LOT, portfolio_state,
            )

        # A caller-supplied hint is a CEILING — it may only REDUCE the size — and it is
        # denominated in LOTS by the same bridge (live hook: position_size_hint). It is
        # floored onto the broker's step grid here so a sub-step hint can never be
        # rounded UP by the venue's own lot rounding.
        final_size = lots
        hint = trade.get("position_size_hint")
        if hint is not None:
            try:
                hint = float(hint)
            except (TypeError, ValueError):
                hint = None
            if hint is not None:
                if hint <= 0:
                    return self._reject(trade, "position_size_zero", portfolio_state)
                hint_lots = floor_to_lot_step(hint, float(spec["lot_step"]))
                if hint_lots < float(spec["lot_min"]):
                    return self._reject(
                        trade, REASON_SIZE_BELOW_MIN_LOT, portfolio_state,
                    )
                final_size = min(hint_lots, lots)

        final_size = round(final_size, 6)

        # ── Check 8: Minimum net target (user account rules 2026-10-17) ───────
        # The COMPLETED trade at the final lot size (user 2026-10-29: tp1_fraction at TP1,
        # runner at TP2), after the measured round-trip cost and tax, must reach
        # min_net_target_fraction_of_trade x per_trade_investment_pct x the INR balance.
        # Same function the backtest calls. Fails closed when TP1, TP2, the TP1 split or the
        # instrument's cost is not declared.
        if self._net_target_policy is not None:
            _nt_missing = [k for k in ("take_profit_1", "take_profit_2") if k not in trade]
            if _nt_missing:
                return self._reject(trade, missing_reason("trade", _nt_missing), portfolio_state)
            if self._tp1_fraction is None:
                return self._reject(
                    trade, missing_reason("execution_planner", ["partial_tp_fraction"]),
                    portfolio_state,
                )
            nt_ok, nt_reason, nt_detail = evaluate_net_target(
                self._net_target_policy,
                instrument_specs=self._instrument_specs,
                instrument=instrument,
                entry=entry,
                tp1=float(trade["take_profit_1"]),
                tp2=float(trade["take_profit_2"]),
                tp1_fraction=self._tp1_fraction,
                lots=final_size,
                capital_inr=self._account_rules.capital_inr,
                usd_inr_rate=float(self._usd_inr_rate),
                consumer="UltronRiskGate",
                allow_demo_assumptions=self._allow_demo_assumptions,
            )
            if not nt_ok:
                logger.warning(
                    "UltronRiskGate: %s — execution_id=%s instrument=%s lots=%s net=%.2f "
                    "min=%.2f INR", nt_reason, execution_id, instrument, final_size,
                    nt_detail.get("net_inr", float("nan")),
                    nt_detail.get("min_net_target_inr", float("nan")),
                )
                return self._reject(trade, nt_reason or "net_target_below_min", portfolio_state)

        # ── Approve ───────────────────────────────────────────────────────────
        return {
            "decision":            "approve",
            "execution_id":        execution_id,
            "final_position_size": final_size,
            "risk_reason":         "ok",
            "allowed_risk_pct":    allowed_risk,
            "portfolio_state": {
                "total_risk":     round(open_risk + allowed_risk, 4),
                "open_positions": int(portfolio_state["open_positions"]),
            },
        }

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _reject(
        self,
        trade: dict[str, Any],
        reason: str,
        portfolio_state: dict[str, Any],
    ) -> dict[str, Any]:
        """Build a standardised REJECT response."""
        return {
            "decision":            "reject",
            "execution_id":        trade.get("execution_id", "UNKNOWN"),
            "final_position_size": 0.0,
            "risk_reason":         reason,
            "allowed_risk_pct":    0.0,
            "portfolio_state":     portfolio_state,
        }


# ─────────────────────────────────────────────────────────────────────────────
# SELF-REVIEW
# ─────────────────────────────────────────────────────────────────────────────
#
# Assumptions
# -----------
# - `expires_at` is an ISO-8601 string (with or without timezone suffix).
# - `account_balance` is the account's DEPOSIT currency (INR) — NOT the instrument's.
# - `position_size_hint` from the planner is denominated in LOTS, by the same bridge
#   (core.position_sizing.size_trade_lots); it can only REDUCE the risk-derived size.
# - `instrument_specs` (top-level) and `capital_management.usd_to_inr_rate` are the
#   only brokers/currency facts the sizing step needs, injected at construction.
# - `total_open_risk_pct` accumulates monotonically until Ultron deducts it.
#
# Edge Cases
# ----------
# - expires_at missing/None → TTL check skipped (no rejection).
# - expires_at malformed string → treated as expired → reject.
# - risk_per_unit == 0 → reject with "invalid_sl_distance".
# - position_size_hint is None → the risk-derived lot size is used directly.
# - position_size_hint <= 0 → reject "position_size_zero" (unchanged semantics).
# - position_size_hint > 0 but below lot_min → reject "size_below_min_lot".
# - instrument not declared in instrument_specs → reject
#   "config_key_missing:instrument_specs.<SYM>" (fail closed, never guessed).
# - usd_inr_rate / instrument_specs not injected → reject "config_key_missing:sizing.*".
# - per-trade risk = AccountRules stop budget (selected account); no account_rules -> reject
#   "config_key_missing:config.capital_management.active_account".
#
# Failure Modes
# -------------
# - account_balance = 0 → risk_capital_inr = 0 → reject "position_size_zero".
# - Risk budget below the cheapest broker lot → reject "size_below_min_lot"
#   (measured XAUUSD case: 0.5% of INR 1L with a stop wider than ~5.95 USD).
# - Float precision: risk_per_unit near machine-epsilon could produce a huge unit
#   count, but lots are clamped to the declared lot_max.
# - Clock skew: if system clock is behind the signal clock, a valid signal may
#   appear expired. Mitigation: accept ±0s margin (caller responsibility).
#
# Test Cases (example)
# --------------------
# 1. Happy path: XAUUSD, balance=100000 INR (1 lakh), risk=0.5%, entry-sl=5.0351,
#    rate=84, contract_size=100, step/min=0.01, max=10
#    → risk 500 INR = 5.9524 USD → 1.1822 oz → 0.01 lots → approve size=0.01
# 2. Expired: expires_at in the past → reject "expired_signal"
# 3. Over exposure: open_risk=4.8%, allowed_risk=0.5% → 5.3 > 5.0 → reject "over_exposure"
# 4. Kill switch: daily_loss_pct=3.1 → reject "kill_switch"
# 5. Hint smaller than the risk size: hint=0.01 lot < 0.02 lot → final_size=0.01
# 6. Wide stop: same budget with entry-sl=12.0 → 0.0049 lots → reject
#    "size_below_min_lot" (never rounded up to 0.01)
#
# Risks
# -----
# - Ultron does NOT update portfolio_state in place. Caller must persist
#   the returned portfolio_state (total_risk, open_positions) between calls.
# - Ultron does NOT verify that entry/SL/TP form a valid trade structure.
#   That is the Execution Planner's responsibility.
#
# Integration Notes
# -----------------
# Integration point after ExecutionPlannerV1_2.plan():
#
#     planner = ExecutionPlannerV1_2(config)
#     gate    = UltronRiskGate(config)
#
#     trade_plan = planner.plan(engine_result, features, context)
#     if trade_plan["decision"] == "execute":
#         risk_result = gate.evaluate(trade_plan, portfolio_state)
#         if risk_result["decision"] == "approve":
#             send_to_broker(trade_plan, risk_result["final_position_size"])


# ─────────────────────────────────────────────────────────────────────────────
# SELF-TEST
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from datetime import timedelta

    # Explicit config: the values of the active ultron_risk_gate section (no defaults).
    gate = UltronRiskGate({
        "disabled": False, "max_portfolio_risk_pct": 5.0,
        "max_trades_per_day": 10, "max_daily_loss_pct": 3.0, "min_rr_ratio": 1.5,
        "spread_pips": 0.0, "slippage_pips": 0.0, "pip_size": 0.0001, "min_sl_pips": 0.0,
    },
        # D11: the top-level instrument_specs section + the REUSED
        # capital_management.usd_to_inr_rate (never re-declared in this section).
        instrument_specs={
            "XAUUSD": {
                "contract_size": 100.0, "lot_step": 0.01, "lot_min": 0.01, "lot_max": 10.0,
            },
        },
        usd_inr_rate=84.0,
        account_rules=AccountRules(account_id="B", capital_inr=100000.0,
                                   per_trade_investment_fraction=0.1, max_sl_fraction_of_trade=0.3),
    )

    base_trade = {
        "execution_id":        "EX_abc123def456",
        "symbol":              "XAUUSD",
        "entry_price":         2600.0,
        "stop_loss":           2594.9649,   # risk distance 5.0351 USD/oz
        "take_profit_1":       2610.0702,
        "rr_ratio":            2.0,
        "risk_percent":        0.5,
        "position_size_hint":  None,
        "expires_at":          (datetime.now(timezone.utc) + timedelta(seconds=300)).isoformat(),
    }

    base_portfolio = {
        "account_balance":      100000.0,   # INR — the DEPOSIT currency (1 lakh)
        "total_open_risk_pct":  1.0,
        "trades_today":         2,
        "daily_loss_pct":       0.5,
        "open_positions":       2,
    }

    # The kill switch PERSISTS to disk (logs/kill_switch_state.json). Clear it first so
    # this harness is re-runnable: a previous run's trip would otherwise block Test 1.
    gate.reset_kill_switch()

    # Test 1: Happy path — SL_max = 0.3 x 0.1 x 1 lakh = 3000 INR = 35.714 USD over a 5.0351
    #         stop = 7.0930 oz = 0.070930 lots → floored to 0.07 lots.
    r1 = gate.evaluate(base_trade, base_portfolio)
    assert r1["decision"] == "approve", f"Expected approve, got {r1}"
    assert abs(r1["final_position_size"] - 0.07) < 1e-9, r1
    print(f"Test 1 PASS: approve, size={r1['final_position_size']} LOTS")

    # Test 2: Expired signal
    expired_trade = {**base_trade, "expires_at": "2020-01-01T00:00:00+00:00"}
    r2 = gate.evaluate(expired_trade, base_portfolio)
    assert r2["decision"] == "reject" and r2["risk_reason"] == "expired_signal"
    print(f"Test 2 PASS: {r2['risk_reason']}")

    # Test 3: RR too low
    low_rr_trade = {**base_trade, "rr_ratio": 1.0}
    r3 = gate.evaluate(low_rr_trade, base_portfolio)
    assert r3["decision"] == "reject" and r3["risk_reason"] == "rr_too_low_after_costs"
    print(f"Test 3 PASS: {r3['risk_reason']}")

    # Test 4: Kill switch
    bad_portfolio = {**base_portfolio, "daily_loss_pct": 3.5}
    r4 = gate.evaluate(base_trade, bad_portfolio)
    assert r4["decision"] == "reject" and r4["risk_reason"] == "kill_switch"
    print(f"Test 4 PASS: {r4['risk_reason']}")
    gate.reset_kill_switch()  # Test 4's trip persists; later tests need it cleared

    # Test 5: Over exposure
    fat_portfolio = {**base_portfolio, "total_open_risk_pct": 4.8}
    r5 = gate.evaluate(base_trade, fat_portfolio)
    assert r5["decision"] == "reject" and r5["risk_reason"] == "over_exposure"
    print(f"Test 5 PASS: {r5['risk_reason']}")

    # Test 6: Invalid SL distance (entry == stop_loss)
    bad_sl_trade = {**base_trade, "stop_loss": 2600.0}
    r6 = gate.evaluate(bad_sl_trade, base_portfolio)
    assert r6["decision"] == "reject" and r6["risk_reason"] == "invalid_sl_distance"
    print(f"Test 6 PASS: {r6['risk_reason']}")

    # Test 7: Risk budget below the broker minimum lot → REJECT, never rounded up.
    #         3000 INR = 35.714 USD over a 40.0 stop = 0.00893 lots < lot_min 0.01.
    wide_stop_trade = {**base_trade, "stop_loss": 2560.0}
    r7 = gate.evaluate(wide_stop_trade, base_portfolio)
    assert r7["decision"] == "reject" and r7["risk_reason"] == "size_below_min_lot", r7
    print(f"Test 7 PASS: {r7['risk_reason']}")

    # Test 8: An instrument with no declared broker spec fails CLOSED (never guessed).
    undeclared_trade = {**base_trade, "symbol": "EURUSD"}
    r8 = gate.evaluate(undeclared_trade, base_portfolio)
    assert r8["decision"] == "reject"
    assert r8["risk_reason"] == "config_key_missing:instrument_specs.EURUSD", r8
    print(f"Test 8 PASS: {r8['risk_reason']}")

    print("\n=== All UltronRiskGate tests passed ===")
