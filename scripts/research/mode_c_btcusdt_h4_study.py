
"""Bounded BTCUSDT H4 Mode C research replay.

Default: strict shared-native H4 source packets feed the migrated typed Mode C route.
Legacy CSV replay remains an explicitly selected diagnostic option. Research only.
No entry, stop, target, exit or PnL formula is reimplemented here.
"""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import csv
import hashlib
import html
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/binance/btcusdt_2020_2026/BTCUSDT_H4.csv"
CORPUS_SHA = "ea3ef9af495fd81536f205b5ccd8bf9814c1b005f2ea1dd273bcde84507a61d7"
START = "2026-08-09T00:00:00+00:00"
END = "2026-10-09T00:00:00+00:00"
CONTEXT_BARS = 84


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean(value):
    """Report-only null for non-finite metadata; never modifies engine inputs."""
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [clean(v) for v in value]
    if hasattr(value, "item"):
        return clean(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def write_json(path, value):
    Path(path).write_text(json.dumps(clean(value), indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read_trade_rows(path, approved_trades):
    """The canonical runner omits its CSV when no trades were approved."""
    if path is None:
        if approved_trades != 0:
            raise ValueError("Missing trade CSV for nonzero approved trades")
        return []
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def source_snapshot():
    paths = sorted((ROOT / "src").rglob("*.py"))
    paths += sorted((ROOT / "configs/formulas").rglob("*.yaml"))
    paths += [ROOT / "active_models.yaml", Path(__file__)]
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def select_window(frame, start, end, context=CONTEXT_BARS):
    import pandas as pd
    from features.calendar_periods import BAR_MINUTES, modal_bar_minutes
    ts = pd.to_datetime(frame["timestamp"], utc=True)
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("Explicit UTC-aware bounds required")
    if end <= start or end > start + pd.DateOffset(months=2):
        raise ValueError("Window must be positive and no longer than two calendar months")
    positions = [i for i, t in enumerate(ts) if start <= t < end]
    if not positions or positions[0] < context:
        raise ValueError("Evaluation window or prior warmup context is unavailable")
    if positions != list(range(positions[0], positions[-1] + 1)):
        raise ValueError("Non-contiguous evaluation selection")
    subset = frame.iloc[positions[0] - context:positions[-1] + 1].copy()
    if modal_bar_minutes(subset["timestamp"], min_share=0.5) != BAR_MINUTES["H4"]:
        raise ValueError("The requested study requires actual H4 bars")
    return subset, positions[0] - context, len(positions)



def load_study_profile(request):
    """Read one immutable profile input; overrides affect only the research copy."""
    active = (ROOT / "configs/production/ACTIVE_VERSION").read_text().strip()
    path = Path(request["base_profile"]) if request.get("base_profile") else (
        ROOT / "configs/production" / (active + ".json"))
    raw = path.read_bytes()
    config = json.loads(raw)
    request["base_config"] = dict(version=config.get("version", active),
        path=str(path.resolve()), sha256=hashlib.sha256(raw).hexdigest())
    guard = request.get("retest_stop_guard")
    if guard is not None and not isinstance(guard, bool):
        raise ValueError("research retest_stop_guard must be bool or None")
    if guard is not None:
        config["setup"]["retest_stop_guard"] = guard
    request["effective_retest_stop_guard"] = config["setup"]["retest_stop_guard"]
    return config

def prepare_context(out, request):
    """Fresh relative config tree; original production files are never written."""
    config = load_study_profile(request)
    for folder in ("formulas", "data_provenance"):
        shutil.copytree(ROOT / "configs" / folder, out / "configs" / folder)
    # Explicit predeclared experiment settings; not a grid or threshold optimization.
    config["setup"]["decider"] = "resolver"
    from config_layer.setup import CONFIRMED_ENTRY_SEMANTICS
    entry_semantics = request.get("entry_semantics", "approval_bar_legacy")
    if entry_semantics not in CONFIRMED_ENTRY_SEMANTICS:
        raise ValueError("research route requires a confirmation-time entry")
    config["setup"]["entry_semantics"] = entry_semantics
    config["backtest"].update(timeframe="H4", htf_clock_basis="count",
        htf_candles_per_range=6, gap_reset_minutes=1920, warmup_candles=83)
    config["parent_crt"]["timeframe"] = "D1"
    if request["route"] == "typed_mode_c":
        config["crt_construction_trace"] = dict(enabled=True, schema_version="3.0.0",
            comparison_mode="shared_only", output_dir=str(out / "logs/crt_construction/source"),
            filename_suffix="_construction.jsonl", flush_every=50,
            ontology_source="configs/formulas/market_crt_states.yaml", injection="none",
            record_engine_gates=True, emit_on_warmup_bars=True, record_resolver_engine=True)

    version = "research_mode_c_btcusdt_h4_20261019"
    config["version"] = version
    config["config_id"] = version
    directory = out / "configs/production"
    directory.mkdir()
    write_json(directory / (version + ".json"), config)
    (directory / "ACTIVE_VERSION").write_text(version + "\n", encoding="utf-8")
    import yaml
    target = out / "configs/formulas/market_crt_states.yaml"
    resolver = yaml.safe_load(target.read_text(encoding="utf-8"))
    resolver["thresholds"]["lifecycle"].update(htf_candles_per_range=6, gap_reset_minutes=1920)
    target.write_text(yaml.safe_dump(resolver, sort_keys=False), encoding="utf-8")
    shutil.copy2(ROOT / "active_models.yaml", out / "active_models.yaml")
    for name in ("data", "models", "docs"):
        source = ROOT / name
        if not source.is_dir():
            continue
        target = out / name
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(target), str(source)],
                           check=True, stdout=subprocess.DEVNULL)
        else:
            target.symlink_to(source, target_is_directory=True)
    request["research_config_sha256"] = digest(directory / (version + ".json"))
    request["resolver_config_sha256"] = digest(out / "configs/formulas/market_crt_states.yaml")


def worker(request_path):
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    if request["route"] == "typed_mode_c":
        return typed_worker(request_path)
    os.chdir(Path(request_path).parent)
    sys.path.insert(0, str(ROOT / "src"))
    import pandas as pd
    import numpy as np
    from config_layer.production_config import PROD_VERSION, load_prod_config_from_registry
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader, MultiInstrumentRunner
    from runtime.crt_bar_driver import HTFBuilder
    from features.feature_pipeline import FeaturePipeline
    from features.feature_states import FeatureStateEncoder
    from features.crt_state_resolver import CRTStateResolver
    from features.resolver_supply import build_resolver_supply
    from charts.resolver_overlay import cache_dir, _founding_row, FOUNDING_FIELDS

    before = source_snapshot()
    loader = CandleLoader(request["csv"], "BTCUSDT")
    if loader.corpus.sha256 != CORPUS_SHA:
        raise ValueError("The predeclared H4 corpus SHA changed; do not substitute a source")
    from runtime.crt_replay_source import require_utc_corpus
    require_utc_corpus(loader.corpus)
    frame = loader.corpus.frame()
    subset, offset, evaluated = select_window(frame, request["start"], request["end"])
    candles = []
    for i, candle in enumerate(loader.stream()):
        if i >= offset + len(subset):
            break
        if i >= offset:
            candles.append(candle)
    if len(candles) != len(subset):
        raise ValueError("Loader/frame selection disagreement")
    print("RESEARCH_INPUT", loader.filepath, "SHA", loader.corpus.sha256,
          "H4_ROWS", evaluated, "CONTEXT_ROWS", CONTEXT_BARS, flush=True)
    crt = load_prod_config_from_registry(PROD_VERSION, "BTCUSDT")
    cfg = BacktestConfig.from_prod_config("BTCUSDT", MultiInstrumentRunner.INSTRUMENT_PIP["BTCUSDT"],
        crt, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
    if cfg.timeframe != "H4" or cfg.decider != "resolver":
        raise ValueError("Research configuration did not select H4 Mode C")
    pipeline = FeaturePipeline(subset, calendar=loader.corpus.calendar, timeframe="H4")
    enriched, vectors = pipeline.run()
    if not np.isfinite(np.asarray(vectors, dtype=float)).all():
        raise ValueError("Non-finite canonical feature vector")
    times = list(pd.to_datetime(enriched["timestamp"]))
    mapping = {t.strftime("%Y-%m-%d %H:%M:%S"): i for i, t in enumerate(times)}
    extras = {n: enriched[n].to_numpy() if n in enriched else None
              for n in ("displacement_flag", "retest_flag", "rsi_state")}
    resolver = CRTStateResolver(config_path=Path("configs/formulas/market_crt_states.yaml"), crt_config=crt)
    resolver.record_resolver_evidence = True
    supply, supply_stats = build_resolver_supply(resolver, enriched, vectors)
    timeline = HTFBuilder(cfg.htf_candles_per_range, "BTCUSDT", clock_basis=cfg.htf_clock_basis)
    ids = {}
    for c in candles:
        timeline.push(c)
        ids[pd.Timestamp(c.timestamp)] = timeline.current_htf_id
    for c in candles[:CONTEXT_BARS]:
        resolver.seed_ohlc(c.open, c.high, c.low, c.close, htf_id=ids[pd.Timestamp(c.timestamp)])
    resolver.finalize_seed_range()
    encoder = FeatureStateEncoder()
    rows, foundings = [], []
    previous = None
    positions = {t: i for i, t in enumerate(times)}
    with Path("feature_states.jsonl").open("w", encoding="utf-8") as output:
        for i, (t, supplied) in enumerate(zip(times, supply)):
            if not (pd.Timestamp(request["start"]) <= pd.to_datetime(t, utc=True) < pd.Timestamp(request["end"])):
                continue
            metadata = asdict(resolver.resolve_metadata(supplied, timestamp=t))
            state = resolver.resolve(supplied, timestamp=t, htf_id=ids[t])
            evidence = resolver.last_resolver_evidence or {}
            rows.append(dict(timestamp=t.isoformat(), state_before=previous, resolver_state=state,
                             resolution_site=evidence.get("resolution_site"), memory=asdict(resolver.memory)))
            if state == "RETEST" and previous != "RETEST":
                foundings.append(_founding_row(resolver.memory, positions[t], times))
            output.write(json.dumps(clean(dict(timestamp=t.isoformat(),
                supplied_features=supplied, feature_states=encoder.classify(supplied),
                predicates_before_resolution=metadata)), allow_nan=False) + "\n")
            previous = state
    if len(rows) != evaluated:
        raise ValueError("One resolver observation required per evaluation bar")
    Path("resolver_states.jsonl").write_text("".join(json.dumps(clean(r))+"\n" for r in rows), encoding="utf-8")
    enriched.to_csv("enriched_features.csv", index=False)
    cdir = cache_dir("BTCUSDT", loader.corpus.sha256)
    cdir.mkdir(parents=True, exist_ok=False)
    with (cdir / "founding.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FOUNDING_FIELDS)
        w.writeheader()
        w.writerows(foundings)
    write_json(cdir / "meta.json", dict(corpus_sha256=loader.corpus.sha256,
        founding_rows=len(foundings), research_only=True, timeframe="H4",
        start=request["start"], end=request["end"], supply_stats=supply_stats))
    with Path("foundings.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FOUNDING_FIELDS); w.writeheader(); w.writerows(foundings)
    print("RESOLVER_COMPLETE", dict(Counter(r["resolver_state"] for r in rows)),
          "RETEST_FOUNDINGS", len(foundings), flush=True)
    runner = BacktestRunner(cfg, csv_path=loader.filepath, prebuilt_features=(vectors, mapping, extras))
    runner.run(iter(candles), len(candles), output_dir=str(Path("backtest").resolve()))
    manifests = list(Path("backtest").rglob("run_manifest.json"))
    if len(manifests) != 1:
        raise ValueError("Exactly one completed backtest manifest required")
    manifest_path = manifests[0]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    def artifact(key):
        raw = manifest["artifacts"][key]
        if not raw:
            return None
        p = Path(raw)
        if p.is_absolute(): return p
        candidate = manifest_path.parent / p
        return candidate if candidate.exists() else p.resolve()
    events_path, trades_path = artifact("events"), artifact("trades_csv")
    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    summary = json.loads(artifact("summary").read_text(encoding="utf-8"))
    trades = read_trade_rows(trades_path, summary["approved_trades"])
    snapshot_files = list(Path("logs/bar_structure").rglob("*_bar_structure.jsonl"))
    if len(snapshot_files) != 1:
        raise ValueError("Exactly one bar structure trace required")
    snapshots = [json.loads(x) for x in snapshot_files[0].read_text(encoding="utf-8").splitlines()]
    rejections = [e for e in events if e.get("event") == "TRADE_BUILD_REJECTED"]
    after = source_snapshot()
    drift = sorted(k for k in before if before[k] != after.get(k))
    result = dict(status="INVALIDATED_SOURCE_DRIFT" if drift else "RESEARCH_REPLAY_COMPLETED",
        instrument="BTCUSDT", timeframe="H4", route="legacy_mode_c", typed_migrated_route=False,
        start=request["start"], end_exclusive=request["end"], evaluated_bars=evaluated,
        context_bars=CONTEXT_BARS, resolver_occupancy=dict(Counter(r["resolver_state"] for r in rows)),
        foundings=len(foundings), event_counts=dict(Counter(e.get("event", e.get("type", "UNKNOWN")) for e in events)),
        trades=len(trades), trade_rows=trades, run_manifest=str(manifest_path.resolve()),
        events=str(events_path.resolve()), trades_csv=str(trades_path.resolve()) if trades_path else None,
        trade_build_rejections=rejections, rejection_reasons=summary["rejection_reasons"],
        engine_state_distribution_including_init=summary["state_distribution"],
        bar_structure_trace=str(snapshot_files[0].resolve()),
        trace_phases=dict(Counter(s["phase"] for s in snapshots)),
        gap_resets=summary["gap_resets"],
        source_drift=drift, source_sha256=before, corpus_sha256=loader.corpus.sha256,
        corpus_dataset_id=getattr(loader.corpus, "dataset_id", None), economic_claims_allowed=False,
        config=request, limitations=["M15-tuned bar-count parameters evaluated on actual H4 bars.",
          "Legacy Mode C; no claim of migrated strict-H4 or production eligibility.",
          "Dataset-id binding is UNBOUND; reviewed UTC clock and measured source SHA are recorded.",
          "Backtest ledger assumptions are not verified Binance execution costs or live risk admission.",
          "Existing bar_structure trace incorrectly labels timeframe M15 although admitted input and cfg are H4; raw artifact preserved.",
          "FeatureStateEncoder labels are observations; the resolver consumes controlled numeric features, not these display labels.",
          "No active Gaussian model: canonical NoOpScorer disables Gaussian gating.",
          "BTCUSDT instrument_specs absent: inherited capital curve uses legacy ounce sizing, not a verified Binance sizing model."])
    write_json("result.json", result)
    render_report(result, rows, foundings, events)
    print("RUN_RESULT", result["status"], "TRADES", len(trades), "EVENTS", len(events), flush=True)
    if drift:
        raise RuntimeError("Source changed during measurement; outputs are diagnostic only")


def render_report(result, states, foundings, events):
    def table(records, columns):
        if not records: return "<p>No rows.</p>"
        return "<div class='table'><table><tr>"+"".join("<th>"+html.escape(k)+"</th>" for k in columns)+"</tr>"+"".join(
            "<tr>"+"".join("<td>"+html.escape(str(r.get(k, "")))+"</td>" for k in columns)+"</tr>" for r in records)+"</table></div>"
    first = result["trade_rows"][0] if result["trade_rows"] else None
    rejections = result.get("trade_build_rejections", [])
    text = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>BTCUSDT H4 Mode C research</title><style>body{background:#0d1117;color:#e6edf3;font:15px/1.6 system-ui;margin:30px auto;padding:20px;max-width:1300px}a{color:#79b8ff}h1,h2{color:#6ce2bb}.table{overflow:auto}table{border-collapse:collapse;font-size:12px}th,td{border:1px solid #30363d;padding:9px;text-align:left;white-space:nowrap}pre{background:#161b22;padding:18px;white-space:pre-wrap;overflow-wrap:anywhere}.note{border-left:3px solid #f2c078;padding:15px;background:#211f1a}section{margin:30px 0}</style></head><body><h1>BTCUSDT Â· H4 Â· Mode C</h1>"""
    text += "<p>"+html.escape(result["start"])+" â†’ "+html.escape(result["end_exclusive"])+" (exclusive)</p>"
    text += "<div class='note'>Research only. Legacy resolver handoff, not the M15-only migrated typed route. No predictive, live execution or economic certification.</div>"
    text += "<section><h2>How a bar reaches a trade</h2><pre>Reviewed-clock H4 corpus â†’ canonical FeaturePipeline(H4)\nâ†’ registered FeatureStateEncoder states + controlled resolver_supply\nâ†’ CRTStateResolver: range / sweep / displacement / expansion / RETEST\nâ†’ canonical founding.csv timestamp handoff\nâ†’ engine buffer admission + shared RETEST commit\nâ†’ ordinary soft confirmation and risk score\nâ†’ engine build_trade (entry / SL / TP1 / TP2)\nâ†’ engine exits and BacktestLedger</pre></section>"
    text += "<section><h2>Observed resolver occupancy</h2><pre>"+html.escape(json.dumps(result["resolver_occupancy"], indent=2))+"</pre><p>RETEST founding rows: "+str(len(foundings))+" Â· completed ledger rows: "+str(result["trades"])+"</p></section>"
    text += "<section><h2>Actual entry / SL / TP rows</h2>"
    text += table(result["trade_rows"], list(first) if first else [])+"</section>"
    text += "<section><h2>Actual trade-build rejections</h2><pre>"+html.escape(json.dumps(rejections, indent=2))+"</pre><p>When the stop guard rejects, TP calculation is not reached. No target prices are fabricated.</p></section>"
    text += "<section><h2>Engine event counts / rejection reasons</h2><pre>"+html.escape(json.dumps(result["event_counts"], indent=2))+"</pre></section>"
    text += "<p>The resolver reads numeric feature values and lifecycle memory. FeatureStateEncoder loads ontology labels for observation; those labels do not feed this resolver. Engine states are a separate trace, not assumed equal to resolver states.</p>"
    text += "<section><h2>Resolver founding handoffs</h2>"+table(foundings, ["timestamp","direction","h_ref","l_ref","sweep_ts","displacement_ts","retest_ts"])+"</section>"
    text += "<section><h2>Every H4 resolver state</h2>"+table(states, ["timestamp","state_before","resolver_state","resolution_site"])+"</section>"
    text += "<section><h2>Engine event trace</h2><details><summary>Show original event records</summary><pre>"+html.escape(json.dumps(clean(events), indent=2))+"</pre></details></section>"
    text += "<section><h2>Research settings and limits</h2><pre>"+html.escape(json.dumps(result["config"], indent=2))+"</pre><pre>"+html.escape("\n".join(result["limitations"]))+"</pre></section>"
    text += '<p><a href="result.json">Result + provenance</a> Â· <a href="feature_states.jsonl">Feature values / declared states / predicates</a> Â· <a href="resolver_states.jsonl">Resolver memory by bar</a> Â· <a href="foundings.csv">RETEST handoffs</a></p></body></html>'
    Path("mode_c_trace.html").write_text(text, encoding="utf-8")


def materialize_window(parent, offset, rows, out):
    """Rebuild-verified verbatim cache with existing reviewed-parent clock lineage."""
    lines = parent.data.splitlines(keepends=True)
    if len(lines) != parent.n_rows + 1 or any(not line.strip() for line in lines):
        raise ValueError("Verbatim window requires one nonblank source row per candle")
    expected = b"".join([lines[0], *lines[offset + 1:offset + rows + 1]])
    target = out / "filtered_inputs/BTCUSDT_H4_window.csv"
    target.parent.mkdir(parents=True)
    target.write_bytes(expected)
    if target.read_bytes() != b"".join([lines[0], *lines[offset + 1:offset + rows + 1]]):
        raise ValueError("Derived window differs from authoritative source rebuild")
    write_json(target.with_suffix(".parent.json"), dict(derived_from=parent.provenance(),
        derived_corpus_sha256=digest(target), rows=rows,
        source_row_offset=offset, selection_rule="Fixed UTC window plus prior context; verbatim source rows"))
    return target


def typed_worker(request_path):
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    out = Path(request_path).parent
    os.chdir(out)
    sys.path.insert(0, str(ROOT / "src"))
    import pandas as pd
    import numpy as np
    from dataclasses import replace
    from config_layer.production_config import PROD_VERSION, load_prod_config_from_registry
    from config_layer.crt_construction_schema import load_construction_policy
    from config_layer.crt_constructor import strict_source_policy_identity
    from config_layer.crt_setup_handover import HandoverError
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader, MultiInstrumentRunner
    from features.feature_pipeline import FeaturePipeline
    from features.feature_states import FeatureStateEncoder
    from features.feature_schema import CANONICAL_FEATURES
    from charts.recorded_foundings import load_recorded_foundings

    before = source_snapshot()
    parent_loader = CandleLoader(request["csv"], "BTCUSDT", timeframe="H4")
    parent = parent_loader.corpus
    if parent.sha256 != CORPUS_SHA:
        raise ValueError("The predeclared H4 parent corpus changed")
    selected, offset, evaluated = select_window(parent.frame(), request["start"], request["end"])
    cache = materialize_window(parent, offset, len(selected), out)
    loader = CandleLoader(str(cache), "BTCUSDT", timeframe="H4")
    corpus = loader.corpus
    if corpus.n_rows != len(selected) or evaluated != 366:
        raise ValueError("Fixed experiment row count differs from its declared contract")
    print("MIGRATED_H4_INPUT", str(cache), "ROWS", corpus.n_rows, "SHA", corpus.sha256,
          "PARENT_SHA", parent.sha256, "EVALUATION", evaluated, flush=True)
    enriched, vectors = FeaturePipeline(corpus.frame(), calendar=corpus.calendar, timeframe="H4").run()
    if not np.isfinite(np.asarray(vectors, dtype=float)).all():
        raise ValueError("Non-finite canonical features")
    times = list(pd.to_datetime(enriched["timestamp"]))
    mapping = {t.strftime("%Y-%m-%d %H:%M:%S"): i for i, t in enumerate(times)}
    extras = {n: enriched[n].to_numpy() if n in enriched else None
              for n in ("displacement_flag", "retest_flag", "rsi_state")}
    encoder = FeatureStateEncoder()
    feature_rows = []
    for i, t in enumerate(times):
        if pd.Timestamp(request["start"]) <= pd.to_datetime(t, utc=True) < pd.Timestamp(request["end"]):
            feature_rows.append(dict(timestamp=t.isoformat(),
                supplied_features=dict(zip(CANONICAL_FEATURES, vectors[i])),
                feature_states=encoder.classify_vector(vectors[i])))
    Path("feature_states.jsonl").write_text("".join(json.dumps(clean(r))+"\n" for r in feature_rows),encoding="utf-8")
    enriched.to_csv("enriched_features.csv",index=False)
    crt = load_prod_config_from_registry(PROD_VERSION, "BTCUSDT")
    cfg = BacktestConfig.from_prod_config("BTCUSDT", MultiInstrumentRunner.INSTRUMENT_PIP["BTCUSDT"], crt, scorer_mode="calibrated",
                                         allow_router_crt_config=False, strategy_id="")
    bundles = (vectors, mapping, extras)

    def read_run(directory):
        manifests = list(directory.rglob("run_manifest.json"))
        if len(manifests) != 1:
            raise ValueError("Exactly one run manifest required per route")
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        if manifest["timeframe"] != "H4" or manifest["corpus"]["ssot"]["timeframe"] != "H4":
            raise ValueError("H4 artifact identity was not preserved")
        def path(key):
            raw = manifest["artifacts"][key]
            if not raw:
                return None
            value = Path(raw)
            return value if value.is_absolute() else out/value
        summary = json.loads(path("summary").read_text(encoding="utf-8"))
        events = [json.loads(x) for x in path("events").read_text(encoding="utf-8").splitlines()]
        trace_path = path("construction_trace")
        trace = [json.loads(x) for x in trace_path.read_text(encoding="utf-8").splitlines()]
        if len(trace) != corpus.n_rows or any(row["timeframe"] != "H4"
                or row["run_id"] != manifest["run_id"] or row["corpus_sha256"] != corpus.sha256 for row in trace):
            raise ValueError("Construction trace lost H4 run/corpus identity")
        return dict(manifest=manifest, manifest_path=str(manifests[0]), summary=summary,
                    events=events, trace=trace, trades=read_trade_rows(path("trades_csv"), summary["approved_trades"]))

    native = BacktestRunner(replace(cfg, decider="engine"), csv_path=str(cache), prebuilt_features=bundles)
    native.use_shared_construction()
    native.run(CandleLoader.from_admitted_corpus(corpus).stream(), corpus.n_rows,
               output_dir=str(out/"shared_native"))
    source = read_run(out/"shared_native")
    policy = strict_source_policy_identity(load_construction_policy(), decider="engine")
    recorded = load_recorded_foundings(Path(source["manifest_path"]).parent,
        run_id=source["manifest"]["run_id"], instrument="BTCUSDT", corpus_sha=corpus.sha256,
        expected_policy_id=policy, timeframe="H4")
    print("STRICT_H4_SOURCE", "TYPED_FOUNDINGS",len(recorded.entries), "LEGACY",recorded.legacy_foundings,flush=True)
    # Preserve both local research profiles. Only the observation sink changes
    # between completed runs, so replay cannot overwrite the sealed source trace.
    profile_path = out / "configs/production" / (PROD_VERSION + ".json")
    shutil.copy2(profile_path, out / "source_profile.json")
    request["source_profile_sha256"] = digest(profile_path)
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    profile["crt_construction_trace"]["output_dir"] = str(out / "logs/crt_construction/replay")
    write_json(profile_path, profile)
    shutil.copy2(profile_path, out / "replay_profile.json")
    request["replay_profile_sha256"] = digest(profile_path)

    replay, refusal = None, None
    recipient = BacktestRunner(cfg, csv_path=str(cache), prebuilt_features=bundles)
    recipient.use_recorded_foundings(run_dir=Path(source["manifest_path"]).parent,
        run_id=source["manifest"]["run_id"], source_policy_id=policy)
    try:
        recipient.run(CandleLoader.from_admitted_corpus(corpus).stream(), corpus.n_rows,
                      output_dir=str(out/"recorded_replay"))
        replay = read_run(out/"recorded_replay")
    except HandoverError as exc:
        if recorded.entries or recorded.legacy_foundings:
            raise
        refusal = str(exc)
        if "nonempty complete packet evidence" not in refusal:
            raise
    after = source_snapshot()
    drift = sorted(k for k in before if before[k] != after.get(k))
    result = dict(status=("INVALIDATED_SOURCE_DRIFT" if drift else
        "MIGRATED_H4_REPLAY_COMPLETED" if replay else "MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE"),
        instrument="BTCUSDT", timeframe="H4", route="recorded_replay", typed_migrated_route=True,
        start=request["start"], end_exclusive=request["end"], evaluated_bars=evaluated,
        context_bars=CONTEXT_BARS, parent_corpus_sha256=parent.sha256, corpus_sha256=corpus.sha256,
        corpus_provenance=corpus.provenance(), window_lineage=str(cache.with_suffix(".parent.json")),
        founding_policy_id=policy, typed_foundings=len(recorded.entries), legacy_foundings=recorded.legacy_foundings,
        source_manifest=source["manifest_path"], replay_manifest=replay["manifest_path"] if replay else None,
        source_summary=source["summary"], replay_summary=replay["summary"] if replay else None,
        source_trades=source["trades"], trade_rows=replay["trades"] if replay else [],
        trades=len(replay["trades"]) if replay else None, replay_refusal=refusal,
        source_drift=drift, source_sha256=before, config=request, economic_claims_allowed=False,
        limitations=["Opt-in research route; no production eligibility or economic certification.",
          "M15-tuned indicator lookbacks remain bar-count based on H4.",
          "Source corpus has no dataset-id approval; inherited reviewed Binance UTC clock is recorded.",
          "No active Gaussian model: canonical NoOpScorer disables Gaussian gating.",
          "BTCUSDT sizing is inherited legacy ounce math, not verified Binance sizing.",
          "Empty typed-source admission remains fail-closed; never falls back to legacy CSV."])
    write_json("result.json", result)
    write_json("source_events.json",source["events"])
    write_json("replay_events.json",replay["events"] if replay else [])
    write_json("typed_foundings.json", {ts: packet.to_dict() for ts,packet in recorded.entries})
    render_typed_report(result, source, replay, feature_rows)
    print("RUN_RESULT",result["status"],"TYPED_FOUNDINGS",len(recorded.entries),"TRADES",result["trades"],flush=True)
    if drift:
        raise RuntimeError("Source changed during research measurement")


def render_typed_report(result, source, replay, features):
    def esc(value):
        return html.escape(str(value))
    def table(records, columns):
        if not records:
            return "<p>No rows.</p>"
        return "<div style='overflow:auto'><table><tr>"+"".join("<th>"+esc(c)+"</th>" for c in columns)+"</tr>"+"".join(
            "<tr>"+"".join("<td>"+esc(r.get(c,""))+"</td>" for c in columns)+"</tr>" for r in records)+"</table></div>"
    def block(value):
        return "<pre>"+esc(json.dumps(clean(value),indent=2))+"</pre>"
    text = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Migrated BTCUSDT H4 Mode C</title><style>body{font:15px/1.6 system-ui;background:#101720;color:#dfebf3;max-width:1300px;margin:25px auto;padding:20px}h1,h2,a{color:#73dcc1}pre{padding:15px;background:#192330;white-space:pre-wrap;overflow-wrap:anywhere}table{border-collapse:collapse;font-size:12px}td,th{padding:8px;border:1px solid #405064;text-align:left}section{margin:30px 0}</style></head><body><h1>Migrated BTCUSDT · H4 · Mode C</h1>"""
    text += "<p>"+esc(result["start"])+" → "+esc(result["end_exclusive"])+" exclusive. Market timestamps are UTC.</p>"
    text += "<p><b>"+esc(result["status"])+"</b> · "+str(result["evaluated_bars"])+" evaluation bars + "+str(result["context_bars"])+" prior context bars.</p>"
    text += "<h2>How states reach entry, SL and TP</h2><pre>Reviewed H4 source → verbatim bounded cache + inherited parent clock\n→ canonical FeaturePipeline(H4), ontology labels logged separately\n→ selected SharedCRTStateResolver → engine-owned CRTConstructor(strict_founding_v1)\n→ one shared SetupContext → actual strict RETEST handover packet\n→ source run / corpus / policy / file hashes checked\n→ Mode C TypedFoundingSchedule → current feed / ATR / config rechecked\n→ canonical RETEST commit → soft confirmation → risk → build_trade\n→ declared entry (confirmation close or legacy retest close) → stop_price → wrong-side stop guard\n→ TP1 / TP2 only if guards pass → engine exits / BacktestLedger</pre>"
    text += "<p>The migrated shared resolver delegates to the engine-owned constructor. It does not advance the historical feature-only resolver or keep a second setup memory. Ontology labels are observations; numeric features and the registered construction policy drive decisions.</p>"
    text += "<h2>Typed source and replay outcome</h2>"+block({k:result[k] for k in ("typed_foundings","legacy_foundings","founding_policy_id","trades","replay_refusal")})
    for name,run in [("Shared-native strict source",source),("Mode C typed replay",replay)]:
        text+="<section><h2>"+name+"</h2>"
        if run is None:
            text+="<p>Replay was refused before walking. No synthetic packets or legacy fallback were used.</p></section>"
            continue
        summary=run["summary"]
        text+=block({k:summary.get(k) for k in ("total_candles","total_setups","approved_trades","rejected_trades","rejection_reasons","state_distribution","gap_resets")})
        text+="<h3>Actual entry / SL / TP rows</h3>"+table(run["trades"],list(run["trades"][0]) if run["trades"] else [])
        relevant=[e for e in run["events"] if e["event"] in ("BEGIN_SOFT_CONF","TRADE_BUILD_REJECTED","TRADE_OPENED","TRADE_CONFIRMED","TYPED_FOUNDING_REJECTED","TYPED_FOUNDING_SKIPPED")]
        text+="<h3>Founding and execution events</h3>"+block(relevant)
        trace=[r for r in run["trace"] if result["start"][:19] <= str(r["timestamp"])[:19] < result["end_exclusive"][:19]]
        text+="<h3>Every evaluation bar</h3>"+table(trace,["timestamp","engine_state_before","engine_state_after","engine_action","construction.status","construction.handover_id"])
        text+="</section>"
    text+="<h2>Feature state examples</h2>"+block(features[:1])
    text+="<h2>Limits</h2>"+block(result["limitations"])+"<h2>Settings and provenance</h2>"+block(result["config"])+block(result["corpus_provenance"])
    text+='<p><a href="result.json">Result and fingerprints</a> · <a href="feature_states.jsonl">All feature values and labels</a> · <a href="typed_foundings.json">Actual typed handovers</a> · <a href="source_events.json">Source events</a> · <a href="replay_events.json">Replay events</a></p></body></html>'
    Path("mode_c_trace.html").write_text(text,encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", default=str(CORPUS))
    p.add_argument("--route", choices=("typed_mode_c", "legacy_mode_c"), default="typed_mode_c")
    p.add_argument("--start", default=START)
    p.add_argument("--end", default=END)
    p.add_argument("--output", type=Path)
    p.add_argument("--base-profile", type=Path, help="Frozen read-only base JSON; only the research copy is edited")
    from config_layer.setup import CONFIRMED_ENTRY_SEMANTICS
    p.add_argument("--entry-semantics", choices=CONFIRMED_ENTRY_SEMANTICS, default="approval_bar_legacy")
    p.add_argument("--retest-stop-guard", choices=("inherit", "on", "off"), default="inherit",
                   help="Explicit research flag; defaults to the base profile setting")
    p.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args.worker:
        worker(args.worker.resolve())
        return 0
    if Path(args.csv).resolve() != CORPUS.resolve():
        raise ValueError("This predeclared study only accepts the reviewed BTCUSDT H4 source")
    out = args.output or ROOT / "results/research" / ("mode_c_btcusdt_h4_"+datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"))
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    request = dict(csv=str(CORPUS.resolve()), start=args.start, end=args.end,
        context_bars=CONTEXT_BARS, research_only=True, economic_claims_allowed=False,
        instrument="BTCUSDT", timeframe="H4", route=args.route)
    if args.base_profile is not None:
        request["base_profile"] = str(args.base_profile.resolve())
    if args.retest_stop_guard != "inherit":
        request["retest_stop_guard"] = args.retest_stop_guard == "on"
    if args.entry_semantics != "approval_bar_legacy":
        request["entry_semantics"] = args.entry_semantics
    prepare_context(out, request)
    request_path = out / "request.json"
    write_json(request_path, request)
    with (out / "worker.log").open("x", encoding="utf-8") as log:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(request_path)],
            cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1", "PYTHONUTF8":"1", "PYTHONIOENCODING":"utf-8"})
    result = json.loads((out/"result.json").read_text(encoding="utf-8"))
    print(json.dumps(dict(output=str(out),status=result["status"],trades=result["trades"],
                         occupancy=result.get("resolver_occupancy", {})),indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
