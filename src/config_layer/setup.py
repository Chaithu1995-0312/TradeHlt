"""Setup value object — the execution-side variant surface (STORY-83.11, EPIC-83 S3).

See docs/implementation_plan/setup-overlay-spec-2026-09.md for the full design and the
recorded user decisions (§10). A Setup = a production config (by version) plus the small
declared overlay of §3, whose every key defaults to today's behaviour (§3.1). Frozen: read
once, never re-read mid-run — same idiom as runtime.layer_trace.LayerTraceConfig.from_prod_config
(src/runtime/layer_trace.py:108-130).

Dependency direction (§4): research imports execution; execution never imports research
(verified: `git grep -n 'from research\\.|import research\\b' -- src/':!src/research'` → 0 hits).
This module lives in config_layer precisely so research MAY import it without creating the
reverse edge.

Not the overlay's authority (§6.5): the overlay grants tunability, never authority. Whether a
Setup's non-default value ever reaches production is a separate, later, authorized decision
(S5, hand registration) — this module only resolves and validates the declared value.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

#: §3.2 key 2 allowed values.
TARGET_POLICIES = ("fixed_r", "structural_tp2")
#: §3.2 key 4 allowed values.
DECIDERS = ("engine", "resolver")
CONSTRUCTION_ROUTES = ("legacy", "shared_native")


def validate_construction_route(route, decider, entry_semantics):
    """Configuration authority for the selected constructor/resolver route."""
    if route not in CONSTRUCTION_ROUTES:
        raise ValueError(f"setup.construction_route must be one of {CONSTRUCTION_ROUTES}, got {route!r}")
    if route == "shared_native" and (decider != "engine" or entry_semantics not in CONFIRMED_ENTRY_SEMANTICS):
        raise ValueError("shared_native construction_route requires engine decider and confirmation-time entry")
    return route
#: Entry-chain key 1 (2026-10-01). `approval_bar_legacy` = today: the trade is built at the
#: RETEST bar's close but only opened on the NEXT bar, after soft-confirmation approves, and the
#: approval bar is never walked for SL/TP. `resting_order` = the order fills at the retest close
#: and every soft-confirmation bar is walked; an unconfirmed setup is flattened at that bar's close.
ENTRY_SEMANTICS = ("approval_bar_legacy", "resting_order", "approval_bar_close", "reviewed_next_quote")
# Confirmation-time entries have no live position during soft confirmation.
CONFIRMED_ENTRY_SEMANTICS = ("approval_bar_legacy", "approval_bar_close")
#: §3.2 key 1 / K23 F3 allowed values (existing, mirrors BacktestConfig.from_prod_config).
SL_ANCHORS = ("displacement", "sweep_extreme")
#: §3.2 key 6 / K23 F2 allowed values (existing).
SESSION_WINDOW_BASES = ("broker_static", "exchange_local")

#: The v5 baseline value of every §3.2 key. EPIC-84 (no defaults): this is NOT a fallback --
#: every key must be declared in the config. It is used only by `non_default_keys()` to
#: describe which declared values differ from the v5 baseline (§3.7 stamping).
V5_BASELINE: dict = {
    "sl_anchor": "displacement",
    "target_policy": "fixed_r",
    "trade_ttl_candles": None,
    "decider": "engine",
    "construction_route": "legacy",
    "entry_semantics": "approval_bar_legacy",
    "retest_stop_guard": False,
    "retrace_reset_pct": 0.5,
    "session_window_basis": "broker_static",
    "htf_reset_exempt_sweep": False,
    "htf_reset_exempt_displacement": False,
    "tp1_partial": True,
}


@dataclass(frozen=True)
class Setup:
    """Resolved Setup: the seven §3.2 keys, at one stated production config `version`.

    Keys 1 and 5-7 (`sl_anchor`, `retrace_reset_pct`, `session_window_basis`,
    `htf_reset_exempt_sweep`) are EXISTING config keys (K23 F1/F2/F3/F4) — a Setup reads them
    here only for its own self-description (§3.7 stamping / §10 Q9 "inherit, not re-state").
    `BacktestConfig.from_prod_config` (src/runtime/backtest_v2.py) remains their real load path
    into the engine; this class does not re-declare or re-validate them for that purpose, only
    reads the same value under the same rule so a Setup can describe itself completely.
    Keys 2-4 (`target_policy`, `trade_ttl_candles`, `decider`) are new and load ONLY here
    (§3.3 Option A — one new top-level `setup` section, user decision 2026-09-28).
    """

    version: str
    sl_anchor: str
    target_policy: str
    trade_ttl_candles: Optional[int]
    decider: str
    construction_route: str
    #: Entry-chain keys (2026-10-01), `setup` section like keys 2-4. Strictly required.
    entry_semantics: str
    retest_stop_guard: bool
    retrace_reset_pct: float
    session_window_basis: str
    htf_reset_exempt_sweep: bool
    htf_reset_exempt_displacement: bool
    #: Required when session_window_basis == "exchange_local"; None (declared "off") otherwise.
    exchange_session_windows: Optional[dict]
    #: EXISTING key execution_planner.partial_tp_breakeven_enabled (user 2026-10-29): False =
    #: no partial at TP1, the whole position exits at TP2 or the stop.
    tp1_partial: bool

    @classmethod
    def from_prod_config(cls, version: str) -> "Setup":
        """Build a Setup for `version`.

        EPIC-84 (user rule 2026-09-28: no defaults, no fallbacks): the `setup`, `backtest` and
        `crt_engine` sections and every key read here are REQUIRED. A missing section or key
        raises (ConfigKeyMissingError / RuntimeError) at load; a present key is validated.
        """
        from config_layer.production_config import get_prod_section
        from config_layer.strict_config import require

        setup_section = get_prod_section("setup", version=version)

        def _req(section: dict, name: str, key: str):
            return require(section, key, section_name=name, consumer="Setup.from_prod_config",
                           version=version)

        target_policy = _req(setup_section, "setup", "target_policy")
        if target_policy not in TARGET_POLICIES:
            raise ValueError(
                f"Setup: setup.target_policy={target_policy!r} must be one of {TARGET_POLICIES}"
            )

        trade_ttl_candles = _req(setup_section, "setup", "trade_ttl_candles")
        if trade_ttl_candles is not None:
            if (
                not isinstance(trade_ttl_candles, int)
                or isinstance(trade_ttl_candles, bool)
                or trade_ttl_candles < 1
            ):
                raise ValueError(
                    "Setup: setup.trade_ttl_candles must be an int >= 1 or null (no time-stop), "
                    f"got {trade_ttl_candles!r}"
                )

        decider = _req(setup_section, "setup", "decider")
        if decider not in DECIDERS:
            raise ValueError(f"Setup: setup.decider={decider!r} must be one of {DECIDERS}")

        entry_semantics = _req(setup_section, "setup", "entry_semantics")
        if entry_semantics not in ENTRY_SEMANTICS:
            raise ValueError(
                f"Setup: setup.entry_semantics={entry_semantics!r} must be one of {ENTRY_SEMANTICS}"
            )
        construction_route = validate_construction_route(
            _req(setup_section, "setup", "construction_route"), decider, entry_semantics)
        retest_stop_guard = _req(setup_section, "setup", "retest_stop_guard")
        if not isinstance(retest_stop_guard, bool):
            raise ValueError(
                f"Setup: setup.retest_stop_guard must be a JSON boolean, got {retest_stop_guard!r}"
            )

        backtest = get_prod_section("backtest", version=version)
        sl_anchor = _req(backtest, "backtest", "sl_anchor")
        if sl_anchor not in SL_ANCHORS:
            raise ValueError(f"Setup: backtest.sl_anchor={sl_anchor!r} must be one of {SL_ANCHORS}")
        session_window_basis = _req(backtest, "backtest", "session_window_basis")
        if session_window_basis not in SESSION_WINDOW_BASES:
            raise ValueError(
                f"Setup: backtest.session_window_basis={session_window_basis!r} must be "
                f"one of {SESSION_WINDOW_BASES}"
            )
        htf_reset_exempt_sweep = _req(backtest, "backtest", "htf_reset_exempt_sweep")
        if not isinstance(htf_reset_exempt_sweep, bool):
            raise ValueError(
                "Setup: backtest.htf_reset_exempt_sweep must be a JSON boolean, got "
                f"{htf_reset_exempt_sweep!r}"
            )
        htf_reset_exempt_displacement = _req(backtest, "backtest", "htf_reset_exempt_displacement")
        if not isinstance(htf_reset_exempt_displacement, bool):
            raise ValueError(
                "Setup: backtest.htf_reset_exempt_displacement must be a JSON boolean, got "
                f"{htf_reset_exempt_displacement!r}"
            )

        execution_planner = get_prod_section("execution_planner", version=version)
        from core.position_sizing import require_tp2_final
        tp1_partial = require_tp2_final(execution_planner, consumer="Setup")

        crt_engine = get_prod_section("crt_engine", version=version)
        retrace_reset_pct = _req(crt_engine, "crt_engine", "retrace_reset_pct")
        if (
            not isinstance(retrace_reset_pct, (int, float))
            or isinstance(retrace_reset_pct, bool)
            or not (0 < float(retrace_reset_pct) <= 1)
        ):
            raise ValueError(
                f"Setup: crt_engine.retrace_reset_pct={retrace_reset_pct!r} must be in (0, 1]"
            )

        exchange_session_windows = None
        if session_window_basis == "exchange_local":
            from features.broker_clock import parse_exchange_session_windows
            exchange_session_windows = dict(
                _req(backtest, "backtest", "exchange_session_windows"))
            parse_exchange_session_windows(exchange_session_windows)  # fail at LOAD

        return cls(
            version=version,
            sl_anchor=sl_anchor,
            target_policy=target_policy,
            trade_ttl_candles=trade_ttl_candles,
            decider=decider,
            construction_route=construction_route,
            entry_semantics=entry_semantics,
            retest_stop_guard=retest_stop_guard,
            retrace_reset_pct=float(retrace_reset_pct),
            session_window_basis=session_window_basis,
            htf_reset_exempt_sweep=htf_reset_exempt_sweep,
            htf_reset_exempt_displacement=htf_reset_exempt_displacement,
            exchange_session_windows=exchange_session_windows,
            tp1_partial=tp1_partial,
        )

    def non_default_keys(self) -> dict:
        """§3.7 stamping: every overlay key whose declared value differs from the v5 baseline.

        A run must stamp this in its own summary — an empty dict means the Setup is v5 itself
        (§8 P-1 inertness); a non-empty dict names exactly what makes this run not reproducible
        from v5 alone.
        """
        return {
            key: getattr(self, key)
            for key, baseline in V5_BASELINE.items()
            if getattr(self, key) != baseline
        }
