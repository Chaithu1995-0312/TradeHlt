"""crt_constructor.py — the CRT structural constructor (CH-crt-combined-constructor B3).

``CRTConstructor.step`` dispatches the validated construction policy in priority order. Its
handlers preserve the RANGE -> RETEST / EXPIRED logic that used to sit inline in
``CRTEngine.process_candle``, moved here unchanged for the ``engine_compatible`` profile. One
call per candle, after the engine's reset check, trade management and (mode C) resolver founding;
the engine calls it only while the state is one of ``STRUCTURAL_STATES``.

Ownership
  * Setup memory: the engine state's single ``SetupContext`` (``host.state.setup``,
    config_layer/crt_setup_context.py). The constructor reads and writes it through the state's
    delegating attributes; nothing here keeps a second copy.
  * Decisions: the shared rules in ``config_layer/crt_transition_ops.py`` (and the geometry
    modules behind it), called through the engine's ``StateMachine`` wrappers, which keep the
    guard traces and commits.
  * NOT here: confirmation, trade construction and position management. On a confirmed RETEST
    the step returns ``retest_confirmed=True`` and the engine opens its soft-confirmation window
    (and, for ``resting_order``, places the order) — the existing execution services.

Within-candle order (unchanged from the engine; see each branch):
  RANGE: shadow TTL tick -> sweep detection -> shadow resume (SHADOW_PENDING) or SWEEP
  SHADOW_PENDING: integrity check -> SHADOW_PENDING -> SWEEP -> EXPANSION in one candle
      (two transitions; the displayed state is EXPANSION, the intermediate hop is recorded)
  SWEEP: SWEEP -> DISPLACEMENT, else sweep-age expiry -> RANGE, else (backtest.sweep_close_through_reset)
      a close beyond the swept wick -> RANGE
  DISPLACEMENT: DISPLACEMENT -> EXPANSION
  EXPANSION: retest_stop_guard breach -> RANGE, else RETEST (priority 4), else TTL -> EXPIRED
      (priority 3; engine boundary age > limit)
  EXPIRED: -> RANGE

``host`` is the engine (duck-typed: ``state``, ``sm``, ``detector``, ``telemetry``, ``ev_log``,
``config``, ``decider``, ``_sweep_tracer``, ``_retest_stop_guard``, ``_expansion_stop_breach``,
``_sweep_close_through_reset``, ``log``). Attributes are read on every call, so a test that swaps one on the engine still drives
this path.

``strict_founding_v1`` is an opt-in constructor experiment for the engine decider.
It rejects invalid declared inputs before a founding handler, while maintenance
and termination retain their existing behavior. ``last_step`` retains decision
diagnostics (not setup memory). No engine-service or production eligibility is
conferred by this profile; policy_id is not the full constructor/run identity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional
from copy import deepcopy
from types import MappingProxyType

from config_layer.crt_construction_schema import (
    CONSTRUCTOR_HANDLER_IDS, POLICY_SCHEMA_VERSION, ConstructionPolicyError,
    load_construction_policy, rules_for, validate_construction_policy,
)
from config_layer.crt_construction_inputs import (
    ATRObservation, ConstructionInputs, InputAdmission, RuleInputRejection,
    inspect_construction_inputs, inspect_founding_inputs,
)
from config_layer.crt_identity_schema import derive_constructor_id

from config_layer import crt_transition_ops as _OPS
from config_layer.retest_geometry import evaluate_retest_geometry
from config_layer.state_identity import CRTState, Direction
from features import candle_math as _cm
from structure.predicates import swept_high as _swept_high, swept_low as _swept_low
from utils.integrity_events import emit_integrity_event

#: States whose candle is handled by the constructor. RETEST / EXECUTION / RESOLUTION belong to
#: the confirmation and position services.
STRUCTURAL_STATES = frozenset({
    CRTState.RANGE, CRTState.SHADOW_PENDING, CRTState.SWEEP,
    CRTState.DISPLACEMENT, CRTState.EXPANSION, CRTState.EXPIRED,
})

PROFILE_ENGINE_COMPATIBLE = "engine_compatible"
PROFILE_STRICT_FOUNDING = "strict_founding_v1"


def strict_source_policy_identity(policy, *, decider: str) -> str:
    """Identity of the declared strict source; does not select a recipient policy."""
    problems = validate_construction_policy(policy)
    if problems or PROFILE_STRICT_FOUNDING not in policy["profiles"]:
        raise ConstructionPolicyError("strict founding policy changed after admission")
    definition = policy["profiles"][PROFILE_STRICT_FOUNDING]
    if definition["input_admission"] != PROFILE_STRICT_FOUNDING or decider != "engine":
        raise ConstructionPolicyError("strict founding policy or decider changed after admission")
    if definition["atr_producer"]["period_key"] != "crt_engine.atr_period":
        raise ConstructionPolicyError("strict founding cannot resolve the declared ATR period key")
    return derive_constructor_id({
        "construction": {"schema_version": POLICY_SCHEMA_VERSION, "profile": PROFILE_STRICT_FOUNDING,
                         "definition": definition,
                         "rules": [r for r in policy["rules"] if PROFILE_STRICT_FOUNDING in r["supported_profiles"]]},
        "invocation": {"decider": decider},
    })


def _dir_int(direction: Any) -> int:
    return 1 if direction == Direction.LONG else -1 if direction == Direction.SHORT else 0


@dataclass(frozen=True)
class ConstructionStep:
    """What one candle did to the setup.

    ``transitions`` are every state change this step committed, in order (``{"from", "to",
    "reason"}``, the engine's transition_log entries), including intermediate hops such as
    SHADOW_PENDING -> SWEEP -> EXPANSION. ``state_after`` is the displayed state. A collapsed
    display is not an identity edge: the identity graph is ``state_identity.VALID_TRANSITIONS``,
    and every hop here was a legal edge of it.
    """
    state_before: str
    state_after: str
    transitions: tuple = field(default_factory=tuple)
    action: str = "NONE"
    retest_confirmed: bool = False
    evaluated_rules: tuple[str, ...] = ()
    fired_rule: Optional[str] = None
    policy_schema_version: str = POLICY_SCHEMA_VERSION
    profile: str = PROFILE_ENGINE_COMPATIBLE
    policy_id: Optional[str] = None
    input_rejections: tuple[RuleInputRejection, ...] = ()


@dataclass(frozen=True)
class RuleResult:
    """A maintenance rule never fires; a fired rule consumes this candle."""
    fired: bool = False
    retest_confirmed: bool = False


class CRTConstructor:
    def __init__(
        self, host: Any, *, profile: str = PROFILE_ENGINE_COMPATIBLE,
        policy: Optional[Mapping[str, Any]] = None,
    ) -> None:
        self._host = host
        self.policy = deepcopy(dict(policy) if policy is not None else load_construction_policy())
        problems = validate_construction_policy(self.policy)
        if problems:
            raise ConstructionPolicyError("invalid construction_policy:\n  " + "\n  ".join(problems))
        if profile not in (PROFILE_ENGINE_COMPATIBLE, PROFILE_STRICT_FOUNDING) or profile not in self.policy["profiles"]:
            raise ValueError(f"CRTConstructor profile {profile!r} is not implemented")
        if host.decider not in self.policy["profiles"][profile]["deciders"]:
            raise ConstructionPolicyError(f"profile {profile!r} does not support decider {host.decider!r}")
        expected_admission = "legacy_v1" if profile == PROFILE_ENGINE_COMPATIBLE else PROFILE_STRICT_FOUNDING
        if self.policy["profiles"][profile].get("input_admission", "legacy_v1") != expected_admission:
            raise ConstructionPolicyError("profile name disagrees with its input admission binding")
        if frozenset(HANDLERS) != CONSTRUCTOR_HANDLER_IDS:
            raise ConstructionPolicyError("constructor handler registry disagrees with the policy schema")
        self.profile = profile
        self.last_step: Optional[ConstructionStep] = None

    @property
    def context(self):
        """The single setup context owned by this engine instance."""
        return self._host.state.setup

    def inspect_inputs(self, candle: Any, *, atr: Optional[ATRObservation] = None,
                       phase: str = "construction") -> InputAdmission:
        """Read-only inspection; strict founding selects its required inputs from this result.

        Defaults to the observation issued with the engine calculation; an explicit
        observation can be inspected for comparison. Shadow uses pending direction.
        """
        state = self._host.state
        direction = (state.pending_displacement_dir if state.current_state == CRTState.SHADOW_PENDING
                     else state.direction)
        inputs = ConstructionInputs(
            state_name=state.current_state.name, direction=direction,
            candle_open=candle.open, candle_high=candle.high,
            candle_low=candle.low, candle_close=candle.close,
            candle_index=candle.index, engine_index=state.current_candle_index,
            candle_timestamp=candle.timestamp, engine_atr_abs=state.atr_abs,
            atr=state.atr_observation if atr is None else atr,
        )
        return inspect_construction_inputs(
            inputs, atr_contract=self.policy["profiles"][self.profile]["atr_producer"],
            atr_period=self._host.config.atr_period,
            phase=phase,
        )

    def policy_identity(self) -> Optional[str]:
        """Current strict policy identity, without granting execution authority."""
        if self.profile != PROFILE_STRICT_FOUNDING:
            return None
        return strict_source_policy_identity(self.policy, decider=self._host.decider)

    def step(self, candle: Any, action: dict) -> ConstructionStep:
        """Evaluate this arrival state's declared rules; retain every committed hop."""
        h = self._host
        self.last_step = None
        before = h.state.current_state
        log_start = len(h.state.transition_log)
        action_before = action.get("action")
        evaluated: list[str] = []
        fired_rule = None
        retest_confirmed = False
        rejections: list[RuleInputRejection] = []
        policy_id = self.policy_identity()
        for rule in rules_for(self.policy, before.name, self.profile):
            if h.decider not in rule.get("deciders", self.policy["profiles"][self.profile]["deciders"]):
                continue
            evaluated.append(rule["id"])
            if self.profile == PROFILE_STRICT_FOUNDING and rule["kind"] == "founding":
                issues = inspect_founding_inputs(
                    self.inspect_inputs(candle), required_inputs=rule["required_inputs"],
                    setup=h.state.setup, handler=rule["handler"],
                )
                if issues:
                    rejections.append(RuleInputRejection(rule["id"], issues))
                    continue
            result = HANDLERS[rule["handler"]](self, candle, action, rule)
            if not isinstance(result, RuleResult):
                raise ConstructionPolicyError(f"{rule['id']}: handler must return RuleResult")
            if result.fired and not rule["consumes_candle"]:
                raise ConstructionPolicyError(f"{rule['id']}: non-consuming rule returned fired")
            if result.retest_confirmed and not result.fired:
                raise ConstructionPolicyError(f"{rule['id']}: confirmation requires a fired rule")
            if result.fired:
                fired_rule = rule["id"]
                retest_confirmed = result.retest_confirmed
                break
        self.last_step = ConstructionStep(
            state_before=before.name, state_after=h.state.current_state.name,
            transitions=tuple(dict(t) for t in h.state.transition_log[log_start:]),
            action=str(action["action"]) if action.get("action") != action_before else "NONE",
            retest_confirmed=retest_confirmed, evaluated_rules=tuple(evaluated),
            fired_rule=fired_rule,
            profile=self.profile, policy_id=policy_id, input_rejections=tuple(rejections),
            policy_schema_version=self.policy["schema_version"],
        )
        return self.last_step

    def _shadow_ttl_tick(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        _ttl, _expired = _OPS.shadow_ttl_tick(
            h.state.pending_displacement_ttl, candle.index,
            h.state.pending_displacement_created_idx,
        )
        if _ttl != h.state.pending_displacement_ttl:
            h.state.pending_displacement_ttl = _ttl
            if _expired:
                h.log.debug(
                    f"Shadow memory expired (TTL exhausted) at idx={candle.index}"
                )
                h.state.pending_displacement_candle = None
                h.state.pending_displacement_dir    = Direction.NONE
                h.state.pending_displacement_created_idx = 0
        return RuleResult()

    def _range_sweep_founding(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        sweep = h.detector.detect_sweep(
            candle, h.state.active_range,
            h.state.sweep_event, h.state.current_candle_index,  # [PATCH 2]
        )
        # Baseline trace: record that sweep detection was evaluated (even if None).
        if h.sm.trace_hooks is not None:
            _rng = h.state.active_range
            h.sm._trace_guard(
                guard_id="G_RANGE_SWEEP_DETECT",
                guard_name="detect_sweep",
                source_location="crt_engine_v2.CRTEngine.process_candle:RANGE",
                from_state="RANGE",
                candidate_to_state="SWEEP",
                result=bool(sweep),
                operator="RangeDetector.detect_sweep(...)",
                operands=[
                    {"name": "high", "runtime_value": candle.high, "source_class": "RAW_OHLC",
                     "source_name": "candle.high", "source_location": "process_candle:RANGE",
                     "formula_id": None, "feature_id": "high", "config_key": None},
                    {"name": "low", "runtime_value": candle.low, "source_class": "RAW_OHLC",
                     "source_name": "candle.low", "source_location": "process_candle:RANGE",
                     "formula_id": None, "feature_id": "low", "config_key": None},
                    {"name": "close", "runtime_value": candle.close, "source_class": "RAW_OHLC",
                     "source_name": "candle.close", "source_location": "process_candle:RANGE",
                     "formula_id": None, "feature_id": "close", "config_key": None},
                    {"name": "h_ref", "runtime_value": getattr(_rng, "h_ref", None),
                     "source_class": "STATE_MEMORY", "source_name": "active_range.h_ref",
                     "source_location": "process_candle:RANGE",
                     "formula_id": None, "feature_id": None, "config_key": None},
                    {"name": "l_ref", "runtime_value": getattr(_rng, "l_ref", None),
                     "source_class": "STATE_MEMORY", "source_name": "active_range.l_ref",
                     "source_location": "process_candle:RANGE",
                     "formula_id": None, "feature_id": None, "config_key": None},
                ],
                thresholds=[],
                short_circuit_status="NONE" if sweep else "NO_SWEEP",
                failure_reason=None if sweep else "no_sweep_detected",
            )
        if sweep:
            # ── Shadow resume path: sweep matches pending displacement ──
            if _OPS.shadow_direction_matches(
                    h.state.pending_displacement_candle is not None,
                    _dir_int(h.state.pending_displacement_dir), _dir_int(sweep.direction)):
                h.sm.try_range_to_shadow_pending(h.state, sweep, h.ev_log)
                action["action"] = "SHADOW_SWEEP_DETECTED"
                h.telemetry.on_candidate_opened(
                    f"CAND-{candle.index}", candle.index, candle.timestamp.isoformat(),
                    shadow=True,
                )
            else:
                # ── Normal sweep path ──────────────────────────────────
                h.ev_log.record(
                    "SWEEP", candle,
                    direction=sweep.direction.value, price=sweep.price,
                    metadata={"double_confirmed": sweep.double_confirmed},
                )
                h.sm.try_range_to_sweep(h.state, sweep, h.ev_log)
                action["action"] = "SWEEP_DETECTED"
                # [TELEMETRY] Open candidate lifecycle record
                h.telemetry.on_candidate_opened(
                    f"CAND-{candle.index}", candle.index, candle.timestamp.isoformat(),
                    shadow=False,
                )
                # ── Layer 0: Sweep Trace Packet ────────────────────────
                if h._sweep_tracer is not None and h.state.active_range is not None:
                    rng = h.state.active_range
                    _cross_high = _swept_high(candle.high, candle.close, rng.h_ref)
                    _cross_low  = _swept_low(candle.low, candle.close, rng.l_ref)
                    _ref        = rng.h_ref if _cross_high else rng.l_ref
                    _pen_pts    = abs(sweep.price - _ref)
                    _pen_atr    = _pen_pts / h.state.atr_abs if h.state.atr_abs > 0 else 0.0
                    h._sweep_tracer.emit(
                        candle_index      = candle.index,
                        range_high        = rng.h_ref,
                        range_low         = rng.l_ref,
                        candle_open       = candle.open,
                        candle_high       = candle.high,
                        candle_low        = candle.low,
                        candle_close      = candle.close,
                        cross_high        = _cross_high,
                        cross_low         = _cross_low,
                        penetration_points = _pen_pts,
                        penetration_atr   = _pen_atr,
                        decision          = "SWEEP_HIGH" if _cross_high else "SWEEP_LOW",
                        state_before      = "RANGE",
                        state_after       = "SWEEP",
                        expired           = False,
                    )
        return RuleResult(fired=bool(sweep))

    def _shadow_leak_check(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        _stored_sweep = h.state.sweep_event
        _shadow_ok = _OPS.shadow_direction_matches(
            _stored_sweep is not None,
            _dir_int(h.state.pending_displacement_dir),
            _dir_int(_stored_sweep.direction) if _stored_sweep is not None else 0,
        )
        if not _shadow_ok:
            emit_integrity_event(
                "SHADOW_LEAK", "ERROR", "crt_engine",
                {
                    "candidate_id": f"CAND-{candle.index}",
                    "pending_dir":  h.state.pending_displacement_dir.value
                                    if h.state.pending_displacement_dir else "NONE",
                    "sweep_dir":    _stored_sweep.direction.value
                                    if _stored_sweep else "NONE",
                    "candle_index": candle.index,
                },
            )
            h.state.pending_displacement_ttl    = 0
            h.state.pending_displacement_candle = None
            h.state.pending_displacement_dir    = Direction.NONE
            h.state.pending_displacement_created_idx = 0
            h.sm.reset_to_range(
                h.state, "SHADOW_LEAK: sweep invalid or direction mismatch",
                candle, h.ev_log,
            )
            action["action"] = "SHADOW_LEAK"
            return RuleResult(fired=True)

        return RuleResult()

    def _shadow_resume(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        _pending_formed = h.state.pending_displacement_formed_idx
        _pending_src    = h.state.pending_displacement_source_htf
        if h.sm.try_shadow_pending_to_expansion(h.state, candle, h.ev_log):
            action["action"] = "SHADOW_EXPANSION_CONFIRMED"
            action["shadow_source_htf"]      = _pending_src
            action["shadow_formed_idx"]      = _pending_formed
            h.state._came_from_shadow     = True  # persists until reset
            # Phase 4b: compute HTF alignment BEFORE clearing pending_displacement_dir
            # True = pending direction still aligned with HTF range midpoint (discount/premium ok)
            # False = direction conflict; None = no range data available
            _rng = h.state.active_range
            _pdir = h.state.pending_displacement_dir
            if _rng is not None and _pdir != Direction.NONE:
                _htf_mid = (_rng.h_ref + _rng.l_ref) / 2.0
                h.state._shadow_htf_alignment = (
                    (_pdir == Direction.LONG  and candle.close < _htf_mid)
                    or (_pdir == Direction.SHORT and candle.close > _htf_mid)
                )
            else:
                h.state._shadow_htf_alignment = None
            # Clear pending memory now that it has been consumed
            h.state.pending_displacement_ttl            = 0
            h.state.pending_displacement_candle         = None
            h.state.pending_displacement_dir            = Direction.NONE
            h.state.pending_displacement_source_htf     = ""
            h.state.pending_displacement_formed_idx     = 0
            h.state.pending_displacement_age_at_reset   = 0
            h.state.pending_displacement_reason_created = ""
            h.state.pending_displacement_created_idx    = 0
        return RuleResult(fired=action.get("action") == "SHADOW_EXPANSION_CONFIRMED")

    def _sweep_to_displacement(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        if h.sm.try_sweep_to_displacement(h.state, candle, h.ev_log):
            action["action"] = "DISPLACEMENT_CONFIRMED"
            if h.reviewed_execution is not None:
                h.reviewed_execution.capture(h, candle)
            return RuleResult(fired=True)

        return RuleResult()

    def _sweep_age_expiry(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        if h.state.sweep_event and _OPS.sweep_age_exceeded(h.state.current_candle_index, h.state.sweep_event.candle_index, h.config.max_sweep_age_candles):
            if h._sweep_tracer is not None and h.state.active_range is not None:
                rng = h.state.active_range
                _cross_high = _swept_high(candle.high, candle.close, rng.h_ref)
                _cross_low  = _swept_low(candle.low, candle.close, rng.l_ref)
                _ref        = rng.h_ref if _cross_high else rng.l_ref
                if _cross_high:
                    _pen_pts = abs(candle.high - _ref)
                elif _cross_low:
                    _pen_pts = abs(candle.low - _ref)
                else:
                    _pen_pts = 0.0  # expiry bar crossed neither boundary (FR-020)
                _pen_atr    = _pen_pts / h.state.atr_abs if h.state.atr_abs > 0 else 0.0
                h._sweep_tracer.emit(
                    candle_index      = candle.index,
                    range_high        = rng.h_ref,
                    range_low         = rng.l_ref,
                    candle_open       = candle.open,
                    candle_high       = candle.high,
                    candle_low        = candle.low,
                    candle_close      = candle.close,
                    cross_high        = _cross_high,
                    cross_low         = _cross_low,
                    penetration_points = _pen_pts,
                    penetration_atr   = _pen_atr,
                    decision          = "NONE",
                    state_before      = "SWEEP",
                    state_after       = "RANGE",
                    expired           = True,
                )
            h.sm.reset_to_range(h.state, "Sweep expired", candle, h.ev_log)
            action["action"] = "SWEEP_EXPIRED"
            return RuleResult(fired=True)

        return RuleResult()

    def _sweep_close_through(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        # backtest.sweep_close_through_reset (optional, off when absent; 2026-12-21): a close
        # beyond the swept wick extreme means the sweep became a breakout, so the setup ends
        # instead of waiting up to max_sweep_age_candles for a displacement. Off = today.
        h = self._host
        sweep = h.state.sweep_event
        if not h._sweep_close_through_reset or sweep is None:
            return RuleResult()
        if not _OPS.sweep_closed_through(_dir_int(sweep.direction), candle.close, sweep.price):
            return RuleResult()
        h.sm.reset_to_range(
            h.state,
            f"Sweep closed through (close={candle.close:.5f} sweep={sweep.price:.5f})",
            candle, h.ev_log,
        )
        action["action"] = "SWEEP_CLOSED_THROUGH"
        action["reason"] = "sweep_closed_through"
        return RuleResult(fired=True)

    def _displacement_to_expansion(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        if h.sm.try_displacement_to_expansion(h.state, candle, h.ev_log):
            action["action"] = "EXPANSION_CONFIRMED"
            return RuleResult(fired=True)

        return RuleResult()

    def _expansion_stop_guard(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        h.log.debug(f"EXPANSION STATE ACTIVE | idx={candle.index}")

        # ── RC-Closure: RETEST has priority=4 > EXPIRED priority=3.
        # Try retest FIRST so a qualifying retest always wins over TTL expiry
        # on the same candle. If retest fires, we return before the TTL check runs.
        # [STORY-83.11b] decider="resolver": the engine does NOT found its own RETEST.
        # [entry-chain 2026-10-01] retest_stop_guard: ResetLogic deliberately lets EXPANSION
        # outlive the HTF flip (should_reset returns early), so the retrace/extension resets
        # stop applying after the first flip. A bar CLOSE at/through the stop a trade built on
        # this bar would use means the setup is already invalidated: end it here, BEFORE a
        # RETEST can be founded on its bounce. A direct reset (not EXPIRED) keeps the reason
        # truthful (EXPIRED is the TTL archive state) and costs no dead bar.
        _stop_breach = (
            h._expansion_stop_breach(candle) if h._retest_stop_guard else None
        )
        if _stop_breach is not None:
            h.sm.reset_to_range(
                h.state,
                f"stop_breached (close={candle.close:.5f} stop={_stop_breach:.5f})",
                candle, h.ev_log,
            )
            action["action"] = "EXPANSION_STOP_BREACHED"
            action["reason"] = "stop_breached"
            return RuleResult(fired=True)

        return RuleResult()

    def _expansion_to_retest(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        if h.decider == 'engine' and h.sm.try_expansion_to_retest(h.state, candle, h.state.atr_abs, h.ev_log):
            action["action"] = "RETEST_CONFIRMED"
            return RuleResult(fired=True, retest_confirmed=True)

        return RuleResult()

    def _expansion_ttl(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        _max_c = h.config.max_expansion_age_candles
        _max_h = h.config.max_expansion_age_hours
        _exp_age_c = candle.index - h.state._expansion_entry_idx

        # Hour-based age: prefer actual timestamp delta; fall back to M15 approximation
        if h.state._expansion_entry_ts is not None:
            _age_h = (candle.timestamp - h.state._expansion_entry_ts).total_seconds() / 3600.0
        else:
            _age_h = _exp_age_c * h.state.bar_minutes / 60.0   # bars x declared minutes-per-bar

        _ttl_exceeded = _OPS.expansion_ttl_exceeded(
            age_candles=_exp_age_c, age_hours=_age_h,
            max_candles=_max_c, max_hours=_max_h, boundary=self.policy["profiles"][self.profile]["expansion_expiry_boundary"],
        )

        if _ttl_exceeded:
            # ── would_trade_if_alive: structural quality check on displacement candle ──
            _dc = h.state.displacement_candle
            _would_trade = False
            _body_ratio  = 0.0
            if _dc is not None:
                # Route through the canonical primitive (byte-identical to the prior inline
                # body/(high-low) with the rng>0 guard) — single source of truth, no re-derivation.
                _body_ratio  = _cm.body_ratio(_dc.open, _dc.high, _dc.low, _dc.close)
                _would_trade = _body_ratio >= h.config.body_ratio_min

            # freshness_ratio = age/ttl (0.20=fresh, 0.80=aging, >1.0=stale)
            _freshness_ratio = round(_exp_age_c / _max_c, 3) if _max_c > 0 else 0.0
            _age_pct         = round(_freshness_ratio * 100.0, 1)  # % form for on_expansion_ended

            # retest_distance: how far was price from triggering a retest at expiry?
            # depth proxy = the deepest retrace seen this episode = the CLOSEST approach to the
            # swept edge (telemetry min). _expansion_max_depth is the farthest point, the least
            # retraced, so it overstated the distance. No check yet -> 0.0, as before.
            _closest = h.telemetry._expansion_min_depth
            _current_depth_abs   = _closest if _closest is not None else 0.0
            # FR-019: the ceiling must be in PRICE units (same adaptive ceiling the RETEST rule
            # applies); retest_depth_max is a range FRACTION and cannot be compared to a price depth.
            _rng_exp = h.state.active_range
            if _rng_exp is not None:
                _band = evaluate_retest_geometry(
                    is_long=True, close=candle.close, h_ref=_rng_exp.h_ref, l_ref=_rng_exp.l_ref,
                    atr=h.state.atr_abs, displacement_range=None, displacement_atr=h.state.atr_abs,
                    retest_depth_max=h.config.retest_depth_max,
                    retest_atr_depth_fraction=h.config.retest_atr_depth_fraction,
                    retest_min_depth_atr_fraction=h.config.retest_min_depth_atr_fraction,
                    max_displacement_strength=h.config.max_displacement_strength,
                )
                _retest_ceiling, _retest_floor = _band.adaptive_ceiling, _band.min_depth
            else:
                _retest_ceiling = _retest_floor = 0.0   # no range -> no band to measure against
            # The retest needs floor <= depth <= ceiling, so the remaining distance is how far the
            # closest approach stayed outside that band (0 = it got inside on depth).
            _retest_distance_abs = max(0.0, _retest_floor - _current_depth_abs,
                                       _current_depth_abs - _retest_ceiling)
            _retest_depth_pct    = (
                round(_current_depth_abs / _retest_ceiling, 3)
                if _retest_ceiling > 0 else 0.0
            )

            emit_integrity_event("EXPANSION_EXPIRED", "WARNING", "crt_engine", {
                "candidate_id":          f"CAND-{h.state._expansion_entry_idx}",
                "expansion_age_candles": _exp_age_c,
                "expansion_age_hours":   round(_age_h, 1),
                "source":                "shadow" if h.state._came_from_shadow else "normal",
                "shadow_used":           h.state._came_from_shadow,
                "would_trade_if_alive":  _would_trade,
                "freshness_ratio":       _freshness_ratio,     # RC5: 0.20=fresh, 1.20=stale
                "age_pct_of_threshold":  _age_pct,             # e.g. 400/500 → 80.0%
                "retest_distance_abs":   round(_retest_distance_abs, 6),  # RC5
                "retest_depth_pct":      _retest_depth_pct,    # RC5: closest/ceiling, <=1 = inside the ceiling
                "score":                 round(_body_ratio, 4),
                "candle_index":          candle.index,
            })
            h.telemetry.on_expansion_ended(
                candle.index, "EXPIRED",
                end_ts=candle.timestamp,
                shadow_used=h.state._came_from_shadow,
                candidate_age_at_entry=(
                    h.state._expansion_entry_idx - h.state._displacement_entry_idx
                ),
                age_pct_of_threshold=_age_pct,
            )
            h.sm._transition(
                h.state, CRTState.EXPIRED, "expansion_ttl_exceeded", candle, h.ev_log
            )
            action["action"] = "EXPANSION_EXPIRED"
        return RuleResult(fired=bool(_ttl_exceeded))

    def _expired_reset(self, candle: Any, action: dict, rule: dict) -> RuleResult:
        h = self._host
        h.sm.reset_to_range(h.state, "expansion_ttl_exceeded", candle, h.ev_log)
        action["action"] = "EXPANSION_TTL_RESET"
        return RuleResult(fired=True)


HANDLERS = MappingProxyType({
    "shadow_ttl_tick": CRTConstructor._shadow_ttl_tick,
    "range_sweep_founding": CRTConstructor._range_sweep_founding,
    "shadow_leak_check": CRTConstructor._shadow_leak_check,
    "shadow_resume": CRTConstructor._shadow_resume,
    "sweep_to_displacement": CRTConstructor._sweep_to_displacement,
    "sweep_age_expiry": CRTConstructor._sweep_age_expiry,
    "sweep_close_through": CRTConstructor._sweep_close_through,
    "displacement_to_expansion": CRTConstructor._displacement_to_expansion,
    "expansion_stop_guard": CRTConstructor._expansion_stop_guard,
    "expansion_to_retest": CRTConstructor._expansion_to_retest,
    "expansion_ttl": CRTConstructor._expansion_ttl,
    "expired_reset": CRTConstructor._expired_reset,
})
