"""Gross diagnostic grid. Fills/R belong exclusively to canonical forward_walk.
No scaling, net R, censored-null subtraction, selection or capital simulation.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import itertools
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
from core.gate_intelligence import compute_crt_levels
from features.feature_pipeline import FeaturePipeline, required_warmup_rows
from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH
from features.formula_registry import compute_research, load_ontology, validate_research_registry
from execution.primitives.contracts import Signal
from execution.primitives.forward_walk import forward_walk, AdverseFill, signal_geometry
from research.oracle.labeler import Bar
from research.number_validation.producers import produce_moments, produce_eventual_null
from research.number_validation.data_layer import build_frames, load_pool
from data_ingestion.clock_registry import require_reviewed_clock
from data_ingestion.clock_contract import to_utc_series

ROOT = Path(__file__).resolve().parents[3]
ADVERSE = AdverseFill(stop_slippage=0.0, model_gaps=True)

def locate_first_exit(high, low, entries, stop, target, end, direction):
    """Comparison-only locator. end is exclusive; no future crosses its bound."""
    entries = np.asarray(entries, dtype=np.int64)
    result = np.full(len(entries), -1, dtype=np.int64)
    active = np.arange(len(entries))
    at = entries + 1
    while len(active):
        active = active[at[active] < end]
        if not len(active):
            break
        j = at[active]
        if direction == "long":
            hit = (low[j] <= stop[active]) | (high[j] >= target[active])
        elif direction == "short":
            hit = (high[j] >= stop[active]) | (low[j] <= target[active])
        else:
            raise ValueError("invalid direction")
        result[active[hit]] = j[hit]
        active = active[~hit]
        at[active] += 1
    return result

def walk_selected(signal, bars, exit_index, split_end_index):
    if exit_index < 0:
        return "CENSORED", None, split_end_index - signal.entry_index - 1
    future = bars[signal.entry_index+1:exit_index+1]
    outcome = forward_walk(signal, future, max_forward=len(future),
        exit_model="intrabar_fixed", tie_break="production", adverse_fill=ADVERSE)
    if outcome.outcome == "TIMEOUT" or outcome.duration_candles != len(future):
        raise AssertionError("locator and canonical walk disagree")
    return outcome.outcome, outcome.rr_achieved, outcome.duration_candles

def independent_atr(frame, period, actual):
    """Existing independent audit authority, with canonical absent-prior-close startup."""
    path = ROOT / "tools/feature_audit/audit_primitives.py"
    spec = importlib.util.spec_from_file_location("independent_audit_primitives", path)
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    tr = audit.true_range(frame.high.to_numpy(), frame.low.to_numpy(), frame.close.to_numpy())
    tr[0] = np.nan  # registered pipeline uses an absent prior close on bar zero
    expected = audit.sma(tr, period)
    finite = np.isfinite(expected)
    if not np.array_equal(finite, np.isfinite(actual)):
        raise AssertionError("ATR availability mismatch")
    if not np.allclose(expected[finite], actual[finite], rtol=1e-12, atol=1e-9):
        raise AssertionError("ATR independent parity failed")
    return {"status":"PASS","n_compared":int(finite.sum()),
            "authority":str(path), "first_bar_true_range":"undefined prior close"}

def run(definition_path, out_dir, *, feature_cache_dir=None):
    definition_path, out_dir = Path(definition_path), Path(out_dir)
    if out_dir.exists():
        raise FileExistsError("unique run directory required")
    definition = json.loads(definition_path.read_text(encoding="utf-8"))
    ontology = load_ontology()
    if validate_research_registry(ontology):
        raise ValueError("research registry snapshot invalid")
    active = (ROOT/"configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    config_path = ROOT/"configs/production"/(active+".json")
    config = json.loads(config_path.read_text(encoding="utf-8"))["feature_pipeline"]
    out_dir.mkdir(parents=True)
    sources = [Path(__file__), ROOT/"src/research/number_validation/data_layer.py",
        ROOT/"src/research/resample.py", ROOT/"src/features/feature_pipeline.py",
        ROOT/"src/features/derived_math.py", ROOT/"src/execution/primitives/forward_walk.py",
        ROOT/"src/core/gate_intelligence.py", ROOT/"tools/feature_audit/audit_primitives.py",
        ROOT/"src/research/number_validation/producers.py",config_path]
    sources += list((ROOT/"src/features").rglob("*.py"))
    sources += [ROOT/"configs/production/ACTIVE_VERSION", ROOT/"configs/formulas/market_ontology.yaml",
        ROOT/"configs/data_provenance/market_calendar.json",ROOT/"configs/data_provenance/ohlcv_clock_registry.json",
        ROOT/"src/data_ingestion/clock_registry.py",ROOT/"src/data_ingestion/clock_contract.py"]
    source_hashes = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    declaration = {"definition":str(definition_path),
        "definition_sha256":hashlib.sha256(definition_path.read_bytes()).hexdigest(),
        "source_sha256":source_hashes,"active_version":active,"scaling":"UNCOMPUTED_USER_SELECTED",
        "claim_mode":"GROSS_DIAGNOSTIC_ONLY","economic_claims_allowed":False,
        "net_r":None,"censored_gross_r":None,"null_comparison":"DIAGNOSTIC_ONLY_NO_SUBTRACTION",
        "full_79_slot_independent_audit":"PARTIAL; only used ATR independently checked here",
        "eligibility":"availability [start,end); signal open >= start; future close <= end",
        "generated_utc":datetime.now(timezone.utc).isoformat()}
    (out_dir/"declaration.json").write_text(json.dumps(declaration,indent=2)+"\n",encoding="utf-8")
    native, identities = load_pool(definition)
    frames, data_stats, calendar = build_frames(native)
    if any(data_stats[t]["native_parity"]!="PASS" for t in ("H1","H4")):
        raise AssertionError("H1/H4 canonical UTC parity failed")
    resolved = require_reviewed_clock(Path(definition["corpora"][0]["path"]))
    boundaries = list(to_utc_series(pd.Series(pd.to_datetime(
        definition["split"]["source_clock_boundaries"])), resolved.clock))
    splits = dict(zip(("development","validation","test"), zip(boundaries[:-1],boundaries[1:])))
    summaries, feature_health, parity_rows = [], [], []
    total_rows = 0
    for rule, frame in frames.items():
        frame.to_parquet(out_dir/f"bars_{rule}.parquet",index=False)
        if rule == "W1":
            feature_health += [{"timeframe":rule,"feature":f,"status":"INSUFFICIENT",
                "independent_status":"UNCOMPUTED","rows":len(frame)} for f in CANONICAL_FEATURES]
            for period,buffer,direction,target_r,split in itertools.product(
                    definition["grid"]["atr_periods"],definition["grid"]["stop_buffer_atr"],
                    definition["grid"]["directions"],definition["grid"]["target_r"],splits):
                summaries.append({"timeframe":rule,"status":"INSUFFICIENT","rows":len(frame),
                    "split":split,"atr_period":period,"stop_buffer_atr":buffer,"direction":direction,
                    "target_r":target_r,"labels":0,"counts":{},"null_defined":0,
                    "settled_mean_gross_r":None,"net_r":None,"null_adjusted_edge":None,
                    "reason":"approved short weekly sample; FeaturePipeline does not admit W1"})
            continue
        print(f"FEATURES {rule} rows={len(frame)}",flush=True)
        base_cfg = copy.deepcopy(config)
        base_cfg["atr_period"] = 14
        if len(frame) <= required_warmup_rows(base_cfg):
            feature_frame = pd.DataFrame(columns=["timestamp", *CANONICAL_FEATURES])
        elif feature_cache_dir and (Path(feature_cache_dir)/f"features_{rule}.parquet").is_file():
            cache = Path(feature_cache_dir)
            prior = json.loads((cache/"declaration.json").read_text(encoding="utf-8"))
            excluded = {str(Path(__file__)),str(ROOT/"src/research/number_validation/producers.py"),
                str(ROOT/"src/execution/primitives/forward_walk.py")}
            for name,sha in prior["source_sha256"].items():
                if name not in excluded and hashlib.sha256(Path(name).read_bytes()).hexdigest()!=sha:
                    raise ValueError("feature cache dependency changed")
            if not pd.read_parquet(cache/f"bars_{rule}.parquet").equals(frame):
                raise ValueError("feature cache input bars disagree")
            feature_frame = pd.read_parquet(cache/f"features_{rule}.parquet")
            declaration.setdefault("feature_cache",{})[rule] = {
                "path":str(cache/f"features_{rule}.parquet"),
                "sha256":hashlib.sha256((cache/f"features_{rule}.parquet").read_bytes()).hexdigest(),
                "dependency_and_bar_checks":"PASS"}
            print(f"FEATURE CACHE {rule}: verified dependencies and identical bars",flush=True)
        else:
            feature_frame, _ = FeaturePipeline(frame.copy(),cfg=base_cfg,calendar=calendar,timeframe=rule).run()
        feature_frame.to_parquet(out_dir/f"features_{rule}.parquet",index=False)
        for f in CANONICAL_FEATURES:
            values = feature_frame[f].to_numpy()
            feature_health.append({"timeframe":rule,"feature":f,
                "status":"FINITE" if len(values) and np.isfinite(values).all() else "INSUFFICIENT" if not len(values) else "FAIL_NONFINITE",
                "rows":len(values),"independent_status":"NOT_CHECKED_UNUSED_IN_GROSS_GRID"})
        closes = frame.close.to_numpy()
        signal_times = [ts.to_pydatetime() for ts in frame["timestamp"]]
        availability = frame["available_at"].to_numpy()
        moments = [produce_moments(closes,i,timeframe=rule,clock_id="mt5_icmarkets_xau",ontology=ontology) for i in range(len(frame))]
        mean = np.array([m.value.mean_change if m else np.nan for m in moments])
        variance = np.array([m.value.sample_variance if m else np.nan for m in moments])
        first_moment = next((m for m in moments if m is not None), None)
        declaration.setdefault("null_parameterization_ids", {})[rule] = {side:
            produce_eventual_null(first_moment,stop_distance=1.0,target_distance=1.0,direction=side,ontology=ontology).parameterization_id
            if first_moment is not None else None for side in ("long","short")}
        bars = [Bar(high=r.high,low=r.low,close=r.close,open=r.open,index=i)
            for i,r in enumerate(frame.itertuples(index=False))]
        high, low = frame.high.to_numpy(), frame.low.to_numpy()
        for period in definition["grid"]["atr_periods"]:
            cfg = copy.deepcopy(config);cfg["atr_period"] = period
            pipe = FeaturePipeline(frame.copy(),cfg=cfg,calendar=calendar,timeframe=rule)
            pipe.compute_indicators()
            atr = pipe.df["atr_14_raw"].to_numpy()
            parity = independent_atr(frame, period, atr)
            parity_rows.append({"timeframe":rule,"atr_period":period,**parity})
            for split,(start,end) in splits.items():
                complete = np.flatnonzero((frame.timestamp>=start)&(frame.available_at<=end))
                end_index = int(complete[-1]+1) if len(complete) else 0
                entries0 = np.flatnonzero((frame.timestamp>=start)&(frame.available_at>=start)&
                    (frame.available_at<end)&np.isfinite(atr)&(atr>0))
                for buffer,direction,target_r in itertools.product(definition["grid"]["stop_buffer_atr"],
                        definition["grid"]["directions"],definition["grid"]["target_r"]):
                    sign = 1 if direction=="long" else -1
                    entries, levels, signals, geometries = [], [], [], []
                    for i in entries0:
                        level = compute_crt_levels(float(closes[i]),sign,float(low[i]),float(high[i]),
                            float(atr[i]),float(buffer),float(target_r),float(target_r))
                        if level["risk_dist"]>0 and np.isfinite(level["risk_dist"]):
                            signal = Signal("BTCUSD",signal_times[i],int(i),direction,float(closes[i]),
                                level["risk_dist"]/float(atr[i]),
                                float(target_r)*level["risk_dist"]/float(atr[i]),float(atr[i]))
                            entries.append(i);levels.append(level)
                            signals.append(signal);geometries.append(signal_geometry(signal))
                    entries = np.asarray(entries,dtype=np.int64)
                    stop = np.array([x[2] for x in geometries])
                    target = np.array([x[3] for x in geometries])
                    hits = locate_first_exit(high,low,entries,stop,target,end_index,direction)
                    rows = []
                    for k,i in enumerate(entries):
                        level = levels[k]
                        signal = signals[k]
                        risk_distance, target_distance, _, _ = geometries[k]
                        status,gross,duration = walk_selected(signal,bars,int(hits[k]),end_index)
                        null = None
                        if moments[i] is not None:
                            null = compute_research("eventual_brownian_barrier_null",ontology=ontology,
                                mean_change=float(mean[i]),sample_variance=float(variance[i]),
                                stop_distance=risk_distance,target_distance=target_distance,
                                direction=direction)
                        rows.append({"signal_index":int(i),"signal_available_at":availability[i],
                            "exit_index":int(hits[k]),"duration_bars":duration,"status":status,"gross_r":gross,
                            "risk_distance":risk_distance,"requested_risk_distance":level["risk_dist"],
                            "atr_price_units":float(atr[i]),
                            "mu_prior_256":float(mean[i]),"variance_prior_256":float(variance[i]),
                            "baseline_latest_input_index":int(i-1) if moments[i] else -1,
                            "null_p_target_diagnostic":null.target_probability if null else np.nan,
                            "null_gross_r_diagnostic":null.gross_expected_r if null else np.nan})
                    labels = pd.DataFrame(rows)
                    if labels.empty:
                        labels = pd.DataFrame(columns=["status","gross_r","null_gross_r_diagnostic"])
                    name=f"{rule}_{split}_atr{period}_buf{buffer}_{direction}_r{target_r}"
                    labels.to_parquet(out_dir/(name+".parquet"),index=False)
                    counts = labels.status.value_counts().to_dict()
                    settled = labels.loc[labels.status!="CENSORED","gross_r"]
                    summaries.append({"timeframe":rule,"split":split,"atr_period":period,"stop_buffer_atr":buffer,
                        "direction":direction,"target_r":target_r,"labels":len(labels),
                        "invalid_risk_skipped":len(entries0)-len(entries),"counts":counts,
                        "settled_mean_gross_r":float(settled.mean()) if len(settled) else None,
                        "settled_min_gross_r":float(settled.min()) if len(settled) else None,
                        "null_defined":int(labels.null_gross_r_diagnostic.notna().sum()),
                        "mean_eventual_null_diagnostic":float(labels.null_gross_r_diagnostic.mean()) if labels.null_gross_r_diagnostic.notna().any() else None,
                        "net_r":None,"null_adjusted_edge":None,"iid_inference_allowed":False,
                        "status":"GROSS_ONLY_BASELINE_INSUFFICIENT" if not labels.null_gross_r_diagnostic.notna().any() else "DIAGNOSTIC_ONLY"})
                    total_rows += len(labels)
                print(f"GRID {rule} ATR={period} {split} cumulative_rows={total_rows}",flush=True)
    if source_hashes != {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}:
        raise RuntimeError("source changed during the run; results are invalid")
    for item in definition["corpora"]:
        if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
            raise RuntimeError("input bytes changed during run")
    report = {"status":"GROSS_DIAGNOSTIC_GRID_EXECUTED","total_label_rows":total_rows,
        "economic_claims_allowed":False,"full_hypothesis_validated":False,"scaling":"UNCOMPUTED_USER_SELECTED",
        "null":"EVENTUAL_DIAGNOSTIC_ONLY","net_r":None,"corpora":identities,"data":data_stats,
        "atr_independent_parity":parity_rows,"feature_health":feature_health,"summaries":summaries,
        "limitations":["Overlapping candidates are not independent trades or a capital simulation.",
            "Settled means condition on settlement; never subtract eventual null to claim edge.",
            "Missing M1 observations are reported, never synthesized.",
            "Full independent 79-slot audit remains partial; unused features do not filter candidates.",
            "D1/W1 null baseline insufficient; no shorter lookback substituted."]}
    (out_dir/"declaration.json").write_text(json.dumps(declaration,indent=2)+"\n",encoding="utf-8")
    (out_dir/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(f"DONE {out_dir} labels={total_rows}",flush=True)
    return report
