"""Accepted SE-1 execution and B-1 benchmark adapters. Research only.

Geometry, exit walking, ATR and costs remain canonical. A B-1 link is an
explicit different-basis benchmark, never an exception to require_comparable.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import date, timezone
import hashlib
import json
import math
from pathlib import Path

from research.state_entry.extract import (
    ENTER_SWEEP, ENTER_DISPLACEMENT, ENTER_EXPANSION, ENTER_RETEST, EntryUnit,
)
from research.state_entry.walk import (
    ATR_PERIOD, ARM_SL_FIRST, GEOM_STRUCTURAL, GEOM_FIXED_ATR, Geometry, walk_all,
)
from research.state_entry.evaluate import overlap_count, summarize
from research.study.comparison_contract import (
    COHORT_FIELDS, ComparisonContractError, _digest, freeze_contract, require_comparable,
)

SE1_STAGES = (ENTER_SWEEP, ENTER_DISPLACEMENT, ENTER_EXPANSION, ENTER_RETEST)
SE1_HORIZON = 96  # accepted stage-0 definition: observed M15 bars, not elapsed hours
B1_COMMON_AXES = (
    "cohort", "instrument", "setup", "setup_spec", "fixed_effective_crt_config",
    "feature_pipeline_spec", "feature_window_overrides", "cost_spec", "backtest_spec",
    "planner_spec", "source_sha256", "research_input_policy",
)
POLICY_PATH = Path(__file__).resolve().parents[3]/"configs/research/lifecycle_calibration_round1.json"


def round1_lifecycle_measurements(observation, reference, parent=None):
    """Measure explicit ledger references through registered FMs; never infer a parent.

    Missing/invalid numeric inputs retain NaN. Binding errors reject the packet.
    The caller retains the immutable reference in the research event ledger.
    """
    from features.formula_registry import compute_derived, load_ontology
    from features.registry.semantic_contracts import definition_hash
    from dataclasses import asdict
    ontology = load_ontology()
    names = ("lifecycle_event_age_bars", "lifecycle_invalidation_distance_atr",
             "parent_child_direction_agreement")
    measurements = {}
    for name in names:
        spec = ontology["derived_metrics"][name]
        kwargs = dict(observation=observation, reference=reference)
        if name == "parent_child_direction_agreement":
            if parent is None:
                value, reason = math.nan, "PARENT_REFERENCE_UNAVAILABLE"
            else:
                value = compute_derived(name, **kwargs, parent=parent)
                reason = None if math.isfinite(value) else "DIRECTION_UNAVAILABLE"
        else:
            value = compute_derived(name, **kwargs)
            reason = None if math.isfinite(value) else "NUMERIC_INPUT_UNAVAILABLE"
        measurements[spec["id"]] = {"name": name, "value": value if reason is None else None,
            "available": reason is None, "reason": reason,
            "definition_sha256": definition_hash(spec)}
    def ledger(record):
        if record is None:
            return None
        return {k: v.isoformat() if hasattr(v, "isoformat") else
                None if isinstance(v, float) and not math.isfinite(v) else v
                for k,v in asdict(record).items()}
    return {"profile": "LIFECYCLE-OBSERVATIONS-V1", "observation": ledger(observation),
            "reference": ledger(reference), "parent": ledger(parent),
            "measurements": measurements, "engine_inputs_changed": False}


def _quarantine(ontology=None):
    from features.registry import _ITERATED_SECTIONS, load_ontology
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    ont = ontology if ontology is not None else load_ontology()
    specs = {e["id"]:(name,e) for sec in _ITERATED_SECTIONS for name,e in (ont.get(sec) or {}).items()
             if isinstance(e,dict) and str(e.get("id", "")).startswith("FM-")}
    blocked = set(policy["quarantined_fm_ids"])
    while True:
        names = blocked | {specs[f][0] for f in blocked if f in specs}
        expanded = blocked | {fid for fid,(_,e) in specs.items()
                              if names.intersection(v for v in (e.get("depends_on") or []) if isinstance(v,str))}
        if expanded == blocked:
            break
        blocked = expanded
    names = set(blocked)
    for fid in blocked:
        if fid in specs:
            name, spec = specs[fid]
            names.update([name, *(spec.get("aliases") or [])])
            key = (spec.get("lineage") or {}).get("vector_key")
            if isinstance(key, str):
                names.add(key)
    return policy, blocked, names


def round1_unavailable_reason(fm_id, *, ontology=None):
    policy, blocked, _ = _quarantine(ontology)
    if fm_id in blocked:
        direct = fm_id in policy["quarantined_fm_ids"]
        return "ROUND1_QUARANTINE" if direct else "ROUND1_QUARANTINE_DEPENDENCY"
    return None


def round1_context(features, *, ontology=None):
    """Remove blocked IDs, transports and aliases from research context only.

    Never pass this view to the engine's trained feature-vector boundary.
    Engine inputs remain unchanged, as the owner's scope clarification requires.
    """
    _, _, blocked_names = _quarantine(ontology)
    return {k:v for k,v in features.items() if k not in blocked_names}


def round1_feature_frame(*args, **kwargs):
    """Map-B projection: only admitted FM transports and timestamp, not engine vector."""
    from research.study.input_selection import tf_feature_frame
    if "input_profile" in kwargs:
        raise ComparisonContractError("round-one feature profile cannot be overridden")
    frame, measured, status = tf_feature_frame(*args, **kwargs, input_profile="lifecycle_round1")
    if frame is not None:
        frame = frame.loc[:, list(dict.fromkeys(["timestamp", *measured.values()]))].copy()
    return frame, measured, status


def round1_policy_packet(version=None):
    from config_layer.production_config import get_active_version, get_prod_section
    policy, blocked_ids, blocked_names = _quarantine()
    version = version or get_active_version()
    root = POLICY_PATH.parents[2]
    base_file = root/f"configs/production/{version}.json"
    if (version != policy["base_version"] or hashlib.sha256(base_file.read_bytes()).hexdigest() != policy["base_file_sha256"]):
        raise ComparisonContractError("round-one base differs from the accepted stage-0 file fingerprint")
    runner = get_prod_section("engine_runner", version=version)
    registry_path = root/runner["feature_cluster_similarity_registry_path"]
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    return {**policy, "policy_sha256":hashlib.sha256(POLICY_PATH.read_bytes()).hexdigest(),
            "blocked_context_fm_ids":sorted(blocked_ids),
            "engine_registry_path":registry_path.relative_to(root).as_posix(),
            "engine_registry_sha256":hashlib.sha256(registry_path.read_bytes()).hexdigest(),
            "frozen_engine_feature_order":registry["feature_order"],
            "quarantined_context_names_retained_by_engine":sorted(set(registry["feature_order"]) & blocked_names)}


def freeze_round1_engine_contract(*, cohort, version=None):
    _m15_cohort(cohort)
    c = freeze_contract(cohort=cohort, exit_scope="full_engine", version=version)
    c["basis"].update(profile_id="ENGINE-ROUND1", research_input_policy=round1_policy_packet(c["version"]))
    return _signed(c)


def _signed(contract):
    contract["basis_sha256"] = _digest(contract["basis"])
    return contract


def _m15_cohort(cohort, *, se1=False):
    if not isinstance(cohort, dict) or set(cohort) != set(COHORT_FIELDS):
        raise ComparisonContractError("explicit complete lifecycle cohort required")
    if (cohort["timeframe"] != "M15" or cohort["direction"] not in {"long", "short", "both"}
            or cohort["horizon_clock"] != "observed_bars"
            or type(cohort["horizon"]) is not int or cohort["horizon"] <= 0):
        raise ComparisonContractError("explicit M15 direction and positive observed-bar horizon required")
    if se1 and cohort["horizon"] != SE1_HORIZON:
        raise ComparisonContractError("SE-1 requires 96 observed M15 bars")
    try:
        start, end = (date.fromisoformat(v) for v in cohort["window"].split(".."))
        if start > end:
            raise ValueError("inverted window")
    except (ValueError, AttributeError) as exc:
        raise ComparisonContractError("explicit inclusive UTC window YYYY-MM-DD..YYYY-MM-DD required") from exc


def _window_rows(bars, cohort):
    start, end = (date.fromisoformat(v) for v in cohort["window"].split(".."))
    def utc_date(stamp):
        # CandleLoader supplies canonical UTC-naive stamps; aware inputs retain
        # their explicit offset and are converted, never guessed as broker time.
        return stamp.astimezone(timezone.utc).date() if stamp.tzinfo is not None else stamp.date()
    return [i for i, bar in enumerate(bars) if i >= ATR_PERIOD and start <= utc_date(bar.timestamp) <= end]


def freeze_se1_contract(*, cohort, version=None):
    _m15_cohort(cohort, se1=True)
    c = freeze_contract(cohort=cohort, exit_scope="barrier_reference", version=version)
    b = c["basis"]
    if b["geometry"]["sl_atr_buffer"] != .2 or b["geometry"]["tp2_mult"] != 2.:
        raise ComparisonContractError("SE-1 requires the accepted .2 ATR buffer and 2R TP2")
    b.update(profile_id="SE-1", exit_scope="se1_sweep_barrier",
             geometry_id="structural_sweep_all_stages", reference_level="sweep_extreme",
             entry_price="transition_bar_close", overlap_policy="canonical_exit_bar_occupied_per_stage_direction",
             atr_basis="research.state_entry.walk.atr_at:14_complete_TRs",
             missing_forward="censored_not_a_trade", first_exit_bar="bar_after_entry_close")
    b["research_input_policy"] = round1_policy_packet(c["version"])
    return _signed(c)


def freeze_b1_contract(target, *, risk_atr):
    """Risk multiplier is from the reference trade's canonical initial-risk/ATR.

    The horizon must be fixed in the target contract before outcomes are known;
    never replace it with realized trade duration. Engine open-at-limit handling
    remains its own canonical censoring policy, not a fabricated B-1 engine exit.
    """
    require_comparable(target, target)
    tb = target["basis"]
    _m15_cohort(tb["cohort"])
    if tb.get("profile_id") != "SE-1" and tb["exit_scope"] != "full_engine":
        raise ComparisonContractError("B-1 target must be SE-1 or a full-engine measurement")
    if isinstance(risk_atr, bool) or not math.isfinite(risk_atr) or risk_atr <= 0:
        raise ComparisonContractError("B-1 requires positive finite reference risk in ATR")
    if tb["geometry"]["tp2_mult"] != 2.:
        raise ComparisonContractError("B-1 requires accepted 2R TP2")
    c = freeze_contract(cohort=tb["cohort"], exit_scope="barrier_reference", version=target["version"])
    c["candidate_parameters"] = deepcopy(target["candidate_parameters"])
    b = c["basis"]
    if "research_input_policy" in tb:
        b["research_input_policy"] = round1_policy_packet(target["version"])
    b["geometry"]["fixed_sl_atr_mult"] = float(risk_atr)
    b.update(profile_id="B-1", exit_scope="b1_matched_risk_barrier",
             geometry_id="matched_entry_close_atr", overlap_policy="every_bar_reference_not_portfolio",
             atr_basis="research.state_entry.walk.atr_at:14_complete_TRs",
             reference_binding={"target_basis_sha256":target["basis_sha256"], "risk_atr":float(risk_atr)},
             same_execution_as_target=False)
    return _signed(c)


def require_b1_benchmark(target, benchmark):
    """Validate accepted S0-B common axes; explicitly retain the exit differences."""
    require_comparable(target, target)
    require_comparable(benchmark, benchmark)
    tb, bb = target["basis"], benchmark["basis"]
    if bb.get("profile_id") != "B-1" or bb.get("exit_scope") != "b1_matched_risk_barrier":
        raise ComparisonContractError("explicit B-1 benchmark required")
    binding = bb.get("reference_binding", {})
    if binding.get("target_basis_sha256") != target["basis_sha256"]:
        raise ComparisonContractError("B-1 reference points to a different target")
    expected = freeze_b1_contract(target, risk_atr=binding.get("risk_atr", math.nan))
    require_comparable(benchmark, expected)
    changed = [k for k in B1_COMMON_AXES if tb.get(k) != bb.get(k)]
    if changed:
        raise ComparisonContractError(f"B-1 common-axis mismatch: {changed}")
    return {"benchmark_id":"B-1", "execution_equivalent":False,
            "limitation":"barrier baseline has no engine invalidation; approved matched-risk benchmark only"}


def _services(contract):
    from research.study.stack_walk import calendar, cost_model
    b = contract["basis"]
    return Geometry(**b["geometry"]), cost_model(b["instrument"], contract["version"]), calendar(b["instrument"])


def _admit_unit(unit, bars, contract):
    if unit.entry_kind not in SE1_STAGES or unit.direction not in {"long", "short"}:
        raise ComparisonContractError("SE-1 accepts only the four earlier stages and named direction")
    side = contract["basis"]["cohort"]["direction"]
    if side != "both" and unit.direction != side:
        raise ComparisonContractError("unit direction differs from contract")
    if not (ATR_PERIOD <= unit.entry_row < len(bars) and 0 <= unit.sweep_row <= unit.entry_row):
        raise ComparisonContractError("SE-1 needs complete ATR history and an available founding sweep")
    if unit.entry_row not in _window_rows(bars, contract["basis"]["cohort"]):
        raise ComparisonContractError("entry outside declared UTC window")
    if unit.entry_price != bars[unit.entry_row].close:
        raise ComparisonContractError("SE-1 entry must equal transition close")
    if unit.displacement_row is not None and not unit.sweep_row <= unit.displacement_row <= unit.entry_row:
        raise ComparisonContractError("future/inconsistent displacement reference")
    # Reuse the canonical structural sweep branch for every earlier stage.
    # The stage identity is restored in output; this is not a new sweep event.
    return replace(unit, entry_kind=ENTER_SWEEP, displacement_row=None,
                   engine_levels=None, engine_atr=None)


def walk_se1(units, bars, *, contract):
    """Per-stage/direction occupancy; price exits and net costs use walk_all.

    Counting stages without reading returns should consume only the returned
    occupancy counts, not the result rows. This function is not a grid runner.
    """
    require_comparable(contract, freeze_se1_contract(cohort=contract["basis"]["cohort"], version=contract["version"]))
    g, cost, cal = _services(contract)
    previous, rows, drops = {}, [], {}
    for u in sorted(units, key=lambda u:(u.entry_row, u.entry_kind, u.direction)):
        proxy = _admit_unit(u, bars, contract)
        key = (u.entry_kind, u.direction)
        if key in previous and overlap_count([previous[key], {"entry_row":u.entry_row, "duration":0}]):
            drops["overlap"] = drops.get("overlap", 0)+1
            continue
        got, rejected = walk_all([proxy], bars, g, cost, horizons=(SE1_HORIZON,),
                                 arms=(ARM_SL_FIRST,), geometries=(GEOM_STRUCTURAL,), calendar=cal)
        for reason, n in rejected.items():
            drops[reason] = drops.get(reason, 0)+n
        for row in got:
            row.update(entry_kind=u.entry_kind, profile_id="SE-1", source_sweep_row=u.sweep_row,
                       source_displacement_row=u.displacement_row, basis_sha256=contract["basis_sha256"])
            previous[key] = row
            rows.append(row)
    return rows, drops


def walk_b1(bars, *, target_contract, benchmark_contract):
    """Every ready bar in the declared window, overlap allowed; canonical math."""
    link = require_b1_benchmark(target_contract, benchmark_contract)
    cohort = benchmark_contract["basis"]["cohort"]
    if cohort["direction"] not in {"long", "short"}:
        raise ComparisonContractError("B-1 is evaluated per trade direction, never pooled directions")
    positions = _window_rows(bars, cohort)
    units = [EntryUnit(entry_kind="B1_ALL_BAR", direction=cohort["direction"], entry_row=i,
                       entry_price=bars[i].close, setup_sweep_row=i, sweep_row=i,
                       displacement_row=None, engine_atr=None, event_ts=str(bars[i].timestamp)) for i in positions]
    g, cost, cal = _services(benchmark_contract)
    rows, drops = walk_all(units, bars, g, cost, horizons=(cohort["horizon"],),
                           arms=(ARM_SL_FIRST,), geometries=(GEOM_FIXED_ATR,), calendar=cal)
    for row in rows:
        row.update(profile_id="B-1", target_basis_sha256=target_contract["basis_sha256"],
                   basis_sha256=benchmark_contract["basis_sha256"], execution_equivalent=False)
    statistics = summarize([r["y_net"] for r in rows])
    # All-bar baseline paths overlap: expose the approved mean, not IID tests.
    link.update(reference_n=statistics["n"], mean_net_r=statistics["mean"])
    return rows, drops, link


def count_se1(units, bars, *, contract):
    """Counts-only output for D6; no returns, win/loss labels or payout fields."""
    rows, drops = walk_se1(units, bars, contract=contract)
    return {"profile_id":"SE-1", "counts":{
                stage: {direction:sum(r["entry_kind"] == stage and r["direction"] == direction for r in rows)
                        for direction in ("long", "short")} for stage in SE1_STAGES},
            "drops":drops, "returns_disclosed":False}
