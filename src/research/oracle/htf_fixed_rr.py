"""Registered HTF quote-phase fixed-RR research adapter. No production wiring."""
from __future__ import annotations

from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace as NS
import json
import math

from config_layer.crt_engine_v2 import Direction
from config_layer.reviewed_lifecycle import FrozenSetup, ReviewedExecution
from governance.measurement_basis import Basis
from execution.primitives.multi_tp_walk import multi_tp_walk
from research.oracle.reference_walker import reference_walk
from semantics.trading.target import fixed_r_target
from semantics.types import Bias

ADAPTER_ID = "HTF-QUOTE-PHASE-FIXED-RR-V1"
WALK_ID = "htf_quote_phase_v1"
BASIS = Basis(walk_kernel=WALK_ID, cost_model_id="reviewed_component_proxy_v1",
              fill_model_id="next_open_bidask_proxy", tie_break="production",
              reference_level="signal_bar_extreme")
WALK_PARAMS = dict(partial_fraction=0, trail_fraction=None, reference_trail_fraction=0,
                   opening_quote_first=True, entry_bar_owner="ReviewedExecution.manage",
                   later_bar_owner="multi_tp_walk+reference_walk",
                   timeout_is_event=False, eof="unresolved", funding="signed_wed_triple")
BAR = timedelta(minutes=15)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def policy_from(root, scenario):
    p = json.loads((Path(root) / "configs/research/reviewed_lifecycle_20261013.json").read_text(encoding="utf-8"))
    p["market_exit_slippage"] = scenario["market_exit_slip"]
    p["cost"].update(half_spread=scenario["spread"] / 2,
                     commission=scenario["commission_per_side"],
                     entry_slippage=scenario["entry_slip"],
                     stop_slippage=scenario["stop_slip"])
    return ReviewedExecution(p)


def _calls(entry, side, stop, target, future, entry_index, tie_break="production"):
    common = dict(partial_fraction=0, tie_break=tie_break, runner_stop_pricing="ledger_blend",
                  timeout_pricing="mark_to_close", max_forward=1, adverse_fill=None,
                  entry_index=entry_index)
    a = multi_tp_walk(entry, side, stop, target, target, future,
                      trail_fraction=None, stop_policy=None, same_bar_update=False, **common)
    b = reference_walk(entry, side, stop, target, target, future, trail_fraction=0.0, **common)
    _require(a.exit_kind == b.exit_kind, "native/reference event divergence")
    _require(abs(a.rr_gross - b.rr_gross) <= 1e-6, "native/reference R divergence")
    _require(a.rr_band == b.rr_band and a.ambiguous == b.ambiguous,
             "native/reference ambiguity divergence")
    return a


def plan_candidate(candidate, bid, multiple, policy, entry_index):
    """Use canonical target and execution planners; retain the frozen stop."""
    _require(multiple in (1.5, 3, 5), "RR outside frozen grid")
    side = candidate["direction"].lower()
    direction = Direction.LONG if side == "long" else Direction.SHORT
    bias = Bias.LONG if side == "long" else Bias.SHORT
    entry, _, _ = policy.prices(bid, direction)
    _require(abs(entry - candidate["entry"]) <= 1e-8, "frozen entry changed")
    stop = candidate["stop"]
    provisional = fixed_r_target(entry, stop, ordinal=2, r_multiple=1,
                                 direction=bias, plan_bar=entry_index, target_policy="fixed_r").price
    policy.setup = FrozenSetup(candidate["id"], None, None, direction, stop, provisional,
                               candidate["features"]["atr_abs"])
    first, reason = policy.plan(bid, direction)
    _require(first is not None and reason in (None, "net_rr_below_min"), "invalid quote admission")
    _require(abs(first["ordinary_loss"] - candidate["ordinary_loss_price"]) <= 1e-8,
             "ordinary risk/input changed")
    raw = _calls(entry, side, stop, provisional, [], entry_index).risk_distance
    gross_multiple = (multiple * first["ordinary_loss"] + policy.market_slip
                      + first["commission_round_trip"] + policy.carry_reserve) / raw
    target = fixed_r_target(entry, stop, ordinal=2, r_multiple=gross_multiple,
                            direction=bias, plan_bar=entry_index, target_policy="fixed_r").price
    policy.setup = FrozenSetup(candidate["id"], None, None, direction, stop, target,
                               candidate["features"]["atr_abs"])
    plan, reason = policy.plan(bid, direction)
    _require(plan is not None and reason in (None, "net_rr_below_min"), "invalid target admission")
    _require(abs(plan["planned_net_rr"] - multiple) <= 1e-10, "planned net RR mismatch")
    return plan


def _quote(policy, bid, direction):
    return bid if direction == Direction.LONG else policy.prices(bid, direction)[2]


def _literal(policy, bar, direction, stop, target, opening=False):
    """Independent direct event witness; never reads future bars."""
    d = policy.sign(direction)
    opened = _quote(policy, bar.open, direction)
    if opening:
        if d * (opened - stop) <= 0:
            return "SL_HIT", opened
        if d * (opened - target) >= 0:
            return "TP_MARKET", target
        return None, None
    low = _quote(policy, bar.low, direction)
    high = _quote(policy, bar.high, direction)
    hit_stop = low <= stop if d == 1 else high >= stop
    hit_target = high >= target if d == 1 else low <= target
    if hit_stop:
        return "SL_HIT", stop
    if hit_target:
        return "TP_MARKET", target
    return None, None


def _exit(policy, trade, quote_reference, kind):
    bid_reference = quote_reference
    if trade.direction == Direction.SHORT:
        bid_reference -= 2 * policy.cost.half_spread
    return policy.exit_fill(trade, bid_reference, kind)


def walk(candidate, target, bars, entry_index, policy):
    """OPEN prepass, entry-bar reviewed execution, later true-index oracle steps."""
    _require(0 <= entry_index < len(bars), "entry index unavailable")
    _require(bars[entry_index].index == entry_index, "real entry index required")
    direction = Direction.LONG if candidate["direction"] == "LONG" else Direction.SHORT
    side = candidate["direction"].lower()
    entry, stop, loss = candidate["entry"], candidate["stop"], candidate["ordinary_loss_price"]
    raw = _calls(entry, side, stop, target, [], entry_index).risk_distance
    _require(loss > 0 and raw > 0, "nonpositive risk")
    trade = NS(direction=direction, sl_price=stop, tp2_price=target, entry_price=entry,
               execution={}, status="OPEN", open_candle_index=entry_index,
               closed_at=None, pnl=0.)
    engine = NS(state=NS(active_trade=trade), trade_ttl_candles=None)
    steps = 0
    for j in range(entry_index, len(bars)):
        bar = bars[j]
        _require(bar.index == j, "real bar indices required")
        if j > entry_index:
            _require(bar.timestamp > bars[j-1].timestamp, "nonmonotone bars")
        kind, reference = _literal(policy, bar, direction, stop, target, opening=True)
        native_r = None
        ambiguous = False
        if kind is not None:
            phase, owner = "OPEN", "opening_quote_wrapper"
            fill, reference, slip = _exit(policy, trade, reference, kind)
        else:
            expected, expected_ref = _literal(policy, bar, direction, stop, target)
            low = _quote(policy, bar.low, direction)
            high = _quote(policy, bar.high, direction)
            hit_stop = low <= stop if direction == Direction.LONG else high >= stop
            hit_target = high >= target if direction == Direction.LONG else low <= target
            ambiguous = bool(hit_stop and hit_target)
            if j == entry_index:
                owner = "ReviewedExecution.manage+independent_literal"
                result = policy.manage(engine, bar)
                if result == "UNCHANGED":
                    _require(expected is None, "entry-bar literal divergence")
                    continue
                x = trade.execution["exit"]
                kind, reference, fill, slip = x["kind"], x["reference"], x["fill"], x["slippage"]
                _require(kind == expected and abs(reference - expected_ref) <= 1e-8,
                         "entry-bar reviewed/literal divergence")
            else:
                owner = "multi_tp_walk+reference_walk"
                qbar = NS(open=_quote(policy, bar.open, direction), high=high, low=low,
                          close=_quote(policy, bar.close, direction), index=j)
                native = _calls(entry, side, stop, target, [qbar], entry_index)
                steps += 1
                if native.exit_kind == "TIMEOUT":
                    _require(expected is None, "timeout/literal divergence")
                    continue
                kind = "SL_HIT" if native.exit_kind == "SL_HIT" else "TP_MARKET"
                reference = stop if kind == "SL_HIT" else target
                _require(kind == expected and abs(reference - expected_ref) <= 1e-8,
                         "oracle/literal event divergence")
                native_r = native.rr_gross
                if ambiguous:
                    band = _calls(entry, side, stop, target, [qbar], entry_index,
                                  tie_break="observable_only")
                    _require(band.ambiguous and band.rr_band is not None, "missing oracle ambiguity")
                fill, reference, slip = _exit(policy, trade, reference, kind)
            phase = "INTRABAR_OHLC"
        nights, carry = policy.carry(bars[entry_index].timestamp, bar.timestamp, direction)
        d = policy.sign(direction)
        gross_price = d * (fill - entry)
        fees = 2 * policy.cost.commission
        net_price = gross_price - fees + carry
        ordinary = net_price / loss
        bounds = None
        if ambiguous:
            values = []
            for branch, ref in (("SL_HIT", stop), ("TP_MARKET", target)):
                x, _, _ = _exit(policy, trade, ref, branch)
                values.append((d * (x - entry) - fees + carry) / loss)
            bounds = [min(values), max(values)]
        return dict(status="SETTLED", exit_index=j, exit_at=bar.timestamp.isoformat(),
                    exit_available_at=(bar.timestamp if phase == "OPEN" else bar.timestamp + BAR).isoformat(),
                    exit_kind=kind, exit_phase=phase, exit_reference=reference, exit_fill=fill,
                    exit_slip=slip, carry_price=carry, weighted_nights=nights,
                    net_price=net_price, zero_credit_net_price=net_price-max(carry, 0),
                    ambiguous_candles=int(ambiguous), net_r=ordinary,
                    net_ordinary_r=ordinary, net_raw_r=net_price/raw,
                    native_rr_gross=native_r, raw_trigger_r=d*(reference-entry)/raw,
                    ordinary_r_band=bounds, event_owner=owner, oracle_steps=steps,
                    duration_bars=j-entry_index+1,
                    ledger=dict(gross_after_slippage_price=gross_price, commission_price=fees,
                                signed_carry_price=carry, net_price=net_price),
                    adapter_id=ADAPTER_ID, basis=BASIS.as_dict(), walk_params=deepcopy(WALK_PARAMS))
    return dict(status="UNRESOLVED", exit_index=None, ambiguous_candles=0,
                net_ordinary_r=None, net_raw_r=None, native_rr_gross=None,
                ordinary_r_band=None, oracle_steps=steps, adapter_id=ADAPTER_ID,
                basis=BASIS.as_dict(), walk_params=deepcopy(WALK_PARAMS))


def require_matching_measurement(left, right, field):
    _require(field in ("net_ordinary_r", "net_raw_r", "native_rr_gross"), "unknown R field")
    for item in (left, right):
        _require(item.get("adapter_id") == ADAPTER_ID, "adapter identity mismatch")
        _require(item.get("basis") == BASIS.as_dict(), "five-axis basis mismatch")
        _require(item.get("walk_params") == WALK_PARAMS, "composed walk parameter mismatch")
        _require(item.get(field) is not None, "unresolved/unowned measurement")
    return True


def validate_source_extension(parent, current):
    """V2 may extend committed registration sources; it may not redefine inputs."""
    from identity.hashes import canonical_json_hash
    excluded = {"source_commit", "source_sha256_lf"}
    a = {k: v for k, v in parent.items() if k not in excluded}
    b = {k: v for k, v in current.items() if k not in excluded}
    _require(canonical_json_hash(a) == canonical_json_hash(b), "frozen input contract changed")
    old, new = parent["source_sha256_lf"], current["source_sha256_lf"]
    _require(set(old) <= set(new), "parent source pin removed")
    allowed_changes = {"src/identity/tokens.py", "configs/formulas/concept_contracts.yaml"}
    changed = {p for p in old if old[p] != new[p]}
    _require(changed <= allowed_changes, "unapproved input producer/source change")
    allowed_additions = {"src/research/oracle/htf_fixed_rr.py",
                         "configs/formulas/representation_registry/research_walks.yaml",
                         "docs/research/htf-rr-adapter-v1/identity.json",
                         # governance.__init__ imports orchestrator before measurement_basis.
                         "src/governance/__init__.py",
                         "src/governance/orchestrator.py",
                         "src/governance/bitnet_governance_executor.py",
                         "src/governance/reflection_buffer_advanced.py",
                         "src/governance/shadow_promotion_gate.py"}
    _require(set(new)-set(old) <= allowed_additions, "unapproved executable source extension")
    return True


def _require_loaded_sources(origins, pins):
    """Check both path membership and post-import bytes; never broaden from observations."""
    missing = sorted(set(origins) - set(pins))
    _require(not missing, "unpinned loaded executable: " + ", ".join(missing))
    changed = sorted(p for p, digest in origins.items() if digest != pins[p])
    _require(not changed, "loaded executable hash drift: " + ", ".join(changed))


def admitted_inputs(root):
    """Committed V2 attestation + original causal input reconstruction before replay."""
    import hashlib
    import subprocess
    root = Path(root).resolve()
    rel = "docs/research/htf-rr-adapter-v1/source-binding.json"
    raw = (root/rel).read_bytes()
    committed = subprocess.check_output(["git", "show", "HEAD:"+rel], cwd=root)
    _require(raw.replace(b"\r\n", b"\n") == committed.replace(b"\r\n", b"\n"),
             "source attestation is not committed")
    doc = json.loads(raw)
    _require(doc["adapter_id"] == ADAPTER_ID and doc["binding_version"] == 2,
             "source attestation identity mismatch")
    for artifact in ("driver", "declaration"):
        path = (root/doc[artifact+"_file"]).resolve()
        _require(path.is_relative_to(root), "attested artifact escapes root")
        _require(hashlib.sha256(path.read_bytes()).hexdigest() == doc[artifact+"_sha256"],
                 "attested replay artifact changed: "+artifact)
    folder = root/"docs/research/htf-source-input-v1"
    freeze_raw = (folder/"freeze.json").read_bytes()
    _require(hashlib.sha256(freeze_raw).hexdigest() ==
             "926afdf9f558672029f025d6da10afd02a2c142036f4eac17aa1fbbdc2c005e4",
             "original input companion freeze changed")
    frozen = json.loads(freeze_raw)
    for p, expected in frozen["frozen_files"].items():
        _require(hashlib.sha256((root/p).read_bytes()).hexdigest() == expected,
                 "original input companion file changed")
    parent = json.loads((folder/"binding.json").read_text(encoding="utf-8"))
    binding = doc["input_binding"]
    validate_source_extension(parent, binding)
    namespace = {"__name__": "htf_input_binding_v2"}
    verify_file = folder/"verify.txt"
    exec(compile(verify_file.read_text(encoding="utf-8"), str(verify_file), "exec"), namespace)
    namespace["verify_sources"](root, binding)
    observed = {k: namespace["importlib"].metadata.version(k) for k in ("numpy", "pandas")}
    observed["python"] = namespace["platform"].python_version()
    _require(observed == binding["runtime_enforced"], "numerical runtime changed")
    _require(namespace["raw_hash"](root/binding["admission_matrix_file"]) ==
             binding["admission_matrix_raw_sha256"], "admission matrix changed")
    rows, matrix, clock, origins = namespace["reconstruct"](root, binding)
    _require_loaded_sources(origins, binding["source_sha256_lf"])
    _require(matrix == json.loads((root/binding["admission_matrix_file"]).read_text(encoding="utf-8"))["rows"],
             "admission rules changed")
    return rows, matrix, binding
