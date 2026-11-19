"""CPU research bridge from sealed CRT trade events to the canonical multi-TP walk.

No engine, lifecycle or production selection is changed. Barrier-only outcomes are
counterfactual research labels, not assertions of full engine-exit parity.
Run: python -m research.oracle.lifecycle_alignment --study ... --contract ... --output ...
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import html
import io
import json
import math
from pathlib import Path

import pandas as pd

from governance.run_identity import read_crt_consumer_artifacts
from config_layer.setup import CONFIRMED_ENTRY_SEMANTICS
from research.oracle.labeler import Bar, label_corpus
from execution.primitives.multi_tp_walk import multi_tp_walk

ROOT = Path(__file__).resolve().parents[3]
PRODUCERS = (
    "src/research/oracle/lifecycle_alignment.py",
    "src/research/oracle/labeler.py",
    "src/execution/primitives/multi_tp_walk.py",
    "src/governance/run_identity.py",
    "src/data_ingestion/corpus_store.py",
    "src/execution/primitives/costs.py",
)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def timestamp(value):
    value = pd.Timestamp(value)
    if value.tzinfo is None:
        # CSV naive labels are consumed only under the verified UTC manifest.
        return value.tz_localize("UTC")
    return value.tz_convert("UTC")


@dataclass(frozen=True)
class WalkSettings:
    horizon: int
    partial_fraction: float
    trail_fraction: float | None
    tie_break: str
    runner_stop_pricing: str
    timeout_pricing: str

    def __post_init__(self):
        if isinstance(self.horizon, bool) or not isinstance(self.horizon, int) or self.horizon < 1:
            raise ValueError("positive integer horizon required")
        if not math.isfinite(self.partial_fraction) or not 0 <= self.partial_fraction <= 1:
            raise ValueError("invalid partial fraction")
        if self.trail_fraction is not None and not math.isfinite(self.trail_fraction):
            raise ValueError("invalid trail fraction")
        if self.tie_break != "production":
            raise ValueError("first alignment contract requires production tie-break")
        if self.runner_stop_pricing != "ledger_blend":
            raise ValueError("first alignment contract requires ledger_blend")
        if self.timeout_pricing != "mark_to_close":
            raise ValueError("first alignment contract requires mark_to_close")

    def kernel_kwargs(self):
        return dict(partial_fraction=self.partial_fraction, trail_fraction=self.trail_fraction,
                    tie_break=self.tie_break, runner_stop_pricing=self.runner_stop_pricing,
                    timeout_pricing=self.timeout_pricing, max_forward=self.horizon)


def validate_feed(raw):
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    if not required <= set(raw.columns):
        raise ValueError("missing OHLCV columns")
    times = [timestamp(t) for t in raw.timestamp]
    if not times or any(pd.isna(t) for t in times) or any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("feed must be strictly chronological and unique")
    for row in raw.itertuples():
        if not all(math.isfinite(float(getattr(row, k))) for k in ("open", "high", "low", "close")):
            raise ValueError("non-finite candle")
        if row.high < max(row.open, row.close, row.low) or row.low > min(row.open, row.close, row.high):
            raise ValueError("invalid candle geometry")
    return times


def walk_opened(events, trace, raw, settings, *, crt_engine=None, partial_tp_enabled=None, end_of_feed=False):
    """Bind actual activation timestamps, translating engine indices to corpus positions."""
    times = validate_feed(raw)
    position = {t: i for i, t in enumerate(times)}
    contexts = {}
    for row in trace:
        t = timestamp(row["timestamp"])
        if t in contexts:
            raise ValueError("duplicate construction timestamp")
        contexts[t] = row
    bars = [Bar(open=float(r.open), high=float(r.high), low=float(r.low),
                close=float(r.close), index=i) for i, r in enumerate(raw.itertuples())]
    output, seen = [], set()
    locked = None
    if crt_engine is not None and type(partial_tp_enabled) is not bool:
        raise ValueError("canonical exit replay requires explicit ledger partial setting")
    for event in events:
        if event.get("event") == "RESET":
            locked = None
        if event.get("event") == "BEGIN_SOFT_CONF":
            locked = (event.get("metadata", {}).get("construction_handover") or {}).get("payload", {}).get("locked")
        if event.get("event") != "TRADE_OPENED":
            continue
        metadata = event.get("metadata") or {}
        if metadata.get("entry_semantics") not in (None, *CONFIRMED_ENTRY_SEMANTICS):
            raise ValueError("unsupported entry semantics; resting orders require an unconfirmed-exit bridge")
        trade_id = metadata.get("id")
        if not isinstance(trade_id, str) or not trade_id or trade_id in seen:
            raise ValueError("missing or duplicate opened trade ID")
        seen.add(trade_id)
        time = timestamp(event["timestamp"])
        if time not in position or time not in contexts:
            raise ValueError("activation missing from source feed or trace")
        engine_index = contexts[time].get("construction.engine_bar_index")
        if engine_index is None or event.get("candle_index") != engine_index:
            raise ValueError("event index differs from trace engine coordinate")
        pos = position[time]
        values = [event.get("price"), metadata.get("sl"), metadata.get("tp1"), metadata.get("tp2")]
        if any(v is None or isinstance(v, bool) for v in values):
            raise ValueError("opened trade has incomplete price levels")
        try:
            entry, stop, tp1, tp2 = map(float, values)
        except (ValueError, TypeError) as exc:
            raise ValueError("invalid opened price values") from exc
        if not all(math.isfinite(v) and v > 0 for v in (entry, stop, tp1, tp2)):
            raise ValueError("opened trade has invalid price levels")
        if metadata.get("entry_semantics") == "approval_bar_close" and entry != float(raw.close.iloc[pos]):
            raise ValueError("confirmation-close entry differs from the recorded activation close")
        side = str(event.get("direction", "")).lower()
        if side == "long":
            valid = stop < entry <= tp1 <= tp2
        elif side == "short":
            valid = stop > entry >= tp1 >= tp2
        else:
            raise ValueError("invalid opened direction")
        if not valid:
            raise ValueError("opened trade has inverted price geometry")
        record = dict(trade_id=trade_id, direction=side, timestamp=time.isoformat(),
                      engine_entry_index=engine_index, corpus_entry_index=pos,
                      entry=entry, sl=stop, tp1=tp1, tp2=tp2,
                      cost_r=None, y_R_net=None, engine_parity="NOT_ASSERTED",
                      interpretation="barrier-only counterfactual from recorded activation")
        if crt_engine is not None:
            from config_layer.crt_engine_v2 import Candle
            from config_layer.crt_setup_handover import execution_snapshot
            from execution.primitives.crt_exit_walk import CRTExitPolicy
            if locked is None:
                raise ValueError("canonical exit replay requires a recorded locked founding")
            execution = execution_snapshot(crt_engine)
            if any(locked.get(k) != execution[k] for k in ("config", "selectors")):
                raise ValueError("canonical exit template differs from recorded founding controls")
            declared = metadata.get("entry_semantics", "approval_bar_legacy")
            if crt_engine.entry_semantics != declared:
                raise ValueError("canonical exit entry selector differs from opened event")
            def exit_candle(i):
                row = raw.iloc[i]
                return Candle(timestamp=times[i].to_pydatetime(), open=float(row.open),
                              high=float(row.high), low=float(row.low), close=float(row.close),
                              volume=float(row.volume), index=i)
            live_atr = contexts[time].get("engine.live_context", {}).get("live_atr")
            if live_atr is None:
                raise ValueError("canonical exit replay requires recorded live entry ATR")
            origin = (locked.get("displacement") or {}).get("open")
            policy = CRTExitPolicy(crt_engine, exit_candle(pos), float(live_atr), origin,
                                   partial_tp_enabled, settings.partial_fraction, end_of_feed)
            outcome = multi_tp_walk(entry, side, stop, tp1, tp2,
                                    [exit_candle(i) for i in range(pos+1, len(raw))],
                                    entry_index=pos, crt_policy=policy, **settings.kernel_kwargs())
            record.update(status=outcome.status, outcome=asdict(outcome),
                          engine_parity="REQUIRES_RECORDED_LEDGER_COMPARISON",
                          interpretation="canonical position service; gross ledger; no unconfirmed exposure")
        elif pos + settings.horizon >= len(bars):
            record.update(status="INSUFFICIENT_FORWARD_WINDOW", outcome=None)
        else:
            outcome = multi_tp_walk(entry, side, stop, tp1, tp2,
                                    bars[pos+1:pos+1+settings.horizon],
                                    entry_index=pos, **settings.kernel_kwargs())
            record.update(status="WALKED", outcome=asdict(outcome))
        output.append(record)
    return output


def load_recorded(study_path):
    """Read validated exact event/trace bytes, original corpus and saved source config."""
    from data_ingestion.corpus_store import load as corpus_load

    study_path = Path(study_path).resolve()
    result_path = study_path / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if result.get("status") != "MIGRATED_H4_REPLAY_COMPLETED":
        raise ValueError("completed typed H4 study required")
    if result.get("instrument") != "BTCUSDT" or result.get("timeframe") != "H4":
        raise ValueError("this diagnostic is bound to BTCUSDT H4")
    profile_path = study_path / "source_profile.json"
    if digest(profile_path) != result["config"]["source_profile_sha256"]:
        raise ValueError("saved source profile hash mismatch")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    if profile.get("setup", {}).get("entry_semantics") not in CONFIRMED_ENTRY_SEMANTICS:
        raise ValueError("diagnostic requires a confirmation-time entry; resting orders need unconfirmed exits")
    corpus = corpus_load(result["corpus_provenance"]["corpus_path"], "BTCUSDT", "H4",
                        sequence_check=result["corpus_provenance"]["sequence_checked"])
    if corpus.sha256 != result["corpus_sha256"] or corpus.clock is None:
        raise ValueError("original source corpus/clock mismatch")
    raw = corpus.frame(parse_dates=["timestamp"]).reset_index(drop=True)
    times = validate_feed(raw)
    if any(b-a != pd.Timedelta(hours=4) for a, b in zip(times, times[1:])):
        raise ValueError("recorded feed is not complete H4")
    runs = {}
    for role, key in (("source", "source_manifest"), ("replay", "replay_manifest")):
        path = Path(result[key])
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if (manifest["instrument"] != "BTCUSDT" or manifest["timeframe"] != "H4"
                or manifest["corpus"]["ssot"]["timestamp_clock"] != "UTC"):
            raise ValueError("run identity does not match diagnostic scope")
        evidence = read_crt_consumer_artifacts(manifest, root=ROOT,
            run_id=manifest["run_id"], corpus_sha=corpus.sha256)
        if evidence["identity_evidence"] != "BOUND_VERIFIED":
            raise ValueError("sealed bound run evidence required")
        parse = lambda key: [json.loads(line) for line in
                             evidence["contents"][key].decode("utf-8").splitlines()]
        events, trace = parse("events"), parse("construction_trace")
        if len(trace) != len(raw) or [timestamp(r["timestamp"]) for r in trace] != times:
            raise ValueError("construction trace does not cover the exact original feed")
        if any(r["run_id"] != manifest["run_id"] or r["corpus_sha256"] != corpus.sha256
               or r["timeframe"] != "H4" for r in trace):
            raise ValueError("trace identity mismatch")
        ledger = []
        if evidence["contents"].get("trades_csv"):
            ledger = list(csv.DictReader(io.StringIO(
                evidence["contents"]["trades_csv"].decode("utf-8"))))
        opened = [e for e in events if e["event"] == "TRADE_OPENED"]
        if profile["setup"]["entry_semantics"] == "approval_bar_close" and any(
                e.get("metadata", {}).get("entry_semantics") != "approval_bar_close" for e in opened):
            raise ValueError("opened event lacks the declared confirmation-close selector")
        if {e["metadata"]["id"] for e in opened} != {r["trade_id"] for r in ledger}:
            raise ValueError("opened events and recorded closed ledger IDs differ")
        runs[role] = dict(run_id=manifest["run_id"], events=events, trace=trace,
                          ledger_rows=len(ledger), manifest_sha256=digest(path))
    return result, profile, corpus, raw, runs


def all_bar_control(raw, trace, contract, settings):
    """Use existing canonical labeler geometry; no duplicate stop/target arithmetic."""
    geometry = contract["control"]["geometry"]
    if geometry not in ("disp_bar", "fixed_atr"):
        raise ValueError("unsupported declared reference geometry")
    times = validate_feed(raw)
    start, end = timestamp(contract["window"]["start"]), timestamp(contract["window"]["end_exclusive"])
    work = raw.copy()
    work["_pos"] = range(len(work))
    by_time = {timestamp(r["timestamp"]): r for r in trace}
    rows = []
    for pos, t in enumerate(times):
        if not start <= t < end:
            continue
        atr = by_time[t]["engine.live_context"]["live_atr"]
        if atr is None or not math.isfinite(float(atr)) or float(atr) <= 0:
            raise ValueError("recorded source engine ATR unavailable")
        rows.append(dict(_pos=pos, timestamp=raw.timestamp.iloc[pos],
                         close=float(raw.close.iloc[pos]), atr_abs=float(atr),
                         trade_intent_long="declared_reference",
                         trade_intent_short="declared_reference"))
    matrix = pd.DataFrame(rows)
    if len(matrix) != contract["window"]["evaluation_bars"]:
        raise ValueError("evaluation coverage differs from frozen contract")
    labels, stats = label_corpus(matrix, work, cost_model=None, adverse_fill=None,
        gross_only=True, charge_swap=False, max_forward=settings.horizon,
        sl_atr_buffer=contract["control"]["sl_atr_buffer"],
        fixed_sl_atr_mult=contract["control"]["fixed_sl_atr_mult"],
        tp2_mult=contract["control"]["tp2_r"],
        crt_cfg={"tp1_atr_multiplier": contract["control"]["tp1_r"]},
        partial_fraction=settings.partial_fraction, trail_fraction=settings.trail_fraction,
        sl_geometries=(geometry,), tie_breaks=(settings.tie_break,))
    return labels, stats


def summarize(rows, outcome_key="outcome"):
    counts = Counter()
    for row in rows:
        value = row.get(outcome_key)
        if isinstance(value, dict):
            value = value["outcome"]
        if value is not None:
            counts[value] += 1
    return dict(rows=len(rows), outcomes=dict(counts), net_results="UNKNOWN",
                profitability_conclusion="NOT_EVALUATED")


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False)
                          + "\n", encoding="utf-8")


def render_report(report):
    e = html.escape
    cohorts = report["cohorts"]
    rows = "".join("<tr><td>"+e(name)+"</td><td>"+str(data["rows"])+"</td><td>"+
                   e(json.dumps(data["outcomes"]))+"</td></tr>" for name, data in cohorts.items())
    return """<!doctype html><html><head><meta charset="utf-8"><title>CPU lifecycle / multi-TP alignment</title>
<style>body{font:14px/1.6 system-ui;max-width:1100px;margin:30px auto;padding:0 20px;color:#111}
h1{font-size:23px}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:12px;text-align:left}
pre{background:#f7f7f7;padding:16px;white-space:pre-wrap}a{color:#2456a5}.note{border-left:3px solid #a14a29;padding:12px}</style></head><body>
<h1>CPU lifecycle → multi-TP alignment</h1><p class="note">GROSS DIAGNOSTIC ONLY. Costs and net profitability are unknown.
This is not historical-engine parity, a trading strategy, an optimization or a GPU result.</p>
<table><thead><tr><th>Cohort</th><th>Rows</th><th>Barrier outcomes</th></tr></thead><tbody>""" + rows + """</tbody></table>
<h2>What can be concluded</h2><p>""" + e(report["conclusion"]) + """</p>
<p>Actual event geometry and reference all-bar geometry are different arms. Compare the reference geometry on selected
activation bars against the full reference control to isolate selection. Never attribute their geometry difference to selection alone.</p>
<h2>Recorded rejection events</h2><pre>""" + e(json.dumps(report["candidate_events"], indent=2)) + """</pre>
<h2>Declared basis and limits</h2><pre>""" + e(json.dumps(report["basis"], indent=2)) + """</pre>
<p><a href="report.json">Full report / provenance</a> · <a href="all_bar_reference.csv">All-bar labels</a> ·
<a href="selected_reference.csv">Same-geometry selected subset</a> · <a href="source_walk.json">Source event walks</a> ·
<a href="replay_walk.json">Replay event walks</a> · <a href="contract.json">Frozen contract</a></p></body></html>"""


def run_study(study_path, contract_path, output):
    contract_path = Path(contract_path).resolve()
    contract_sha = digest(contract_path)
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    if contract["basis"] != "GROSS_ONLY_UNMEASURED_COSTS" or contract["economic_claims_allowed"]:
        raise ValueError("first diagnostic must not claim net/economic evidence")
    if contract["control"]["tp1_r"] != 1 or contract["control"]["tp2_r"] != 2:
        raise ValueError("first control requires frozen 1R/2R reference")
    settings = WalkSettings(**contract["walk"])
    before = {p: digest(ROOT/p) for p in PRODUCERS}
    result, profile, corpus, raw, runs = load_recorded(study_path)
    if result["corpus_sha256"] != contract["corpus_sha256"]:
        raise ValueError("contract corpus differs from recorded run")
    if (timestamp(result["start"]) != timestamp(contract["window"]["start"])
            or timestamp(result["end_exclusive"]) != timestamp(contract["window"]["end_exclusive"])):
        raise ValueError("contract study window mismatch")
    print("EXACT_SOURCE", corpus.path, "ROWS", len(raw), "SHA256", corpus.sha256, flush=True)
    labels, label_stats = all_bar_control(raw, runs["source"]["trace"], contract, settings)
    walks = {role: walk_opened(r["events"], r["trace"], raw, settings)
             for role, r in runs.items()}
    selected_keys = {(r["corpus_entry_index"], r["direction"]) for r in walks["replay"]}
    mask = pd.Series([(int(r["_pos"]), r["direction"]) in selected_keys
                      for r in labels.to_dict("records")], index=labels.index, dtype=bool)
    selected = labels.loc[mask].copy()
    candidate_events = [{k: e.get(k) for k in ("timestamp", "event", "reason", "metadata")}
                        for e in runs["replay"]["events"]
                        if e["event"] in ("TRADE_BUILD_REJECTED", "CONFIRMATION_FAILED",
                                          "FILTER_REJECTED", "TYPED_FOUNDING_REJECTED",
                                          "TYPED_FOUNDING_SKIPPED")]
    after = {p: digest(ROOT/p) for p in PRODUCERS}
    if before != after or digest(contract_path) != contract_sha:
        raise ValueError("producer or declaration drift invalidated diagnostic")
    report = dict(status="CPU_BARRIER_DIAGNOSTIC_COMPLETE",
        economic_claims_allowed=False, costs=None, net_results=None,
        basis=dict(contract_sha256=contract_sha, corpus_sha256=corpus.sha256,
                   study_result_sha256=digest(Path(study_path)/"result.json"),
                   source_run=runs["source"]["run_id"], replay_run=runs["replay"]["run_id"],
                   manifest_hashes={k:v["manifest_sha256"] for k,v in runs.items()},
                   current_producer_hashes=before, walk=asdict(settings),
                   control=contract["control"], entry_clock="actual TRADE_OPENED activation",
                   index_basis="original bounded corpus; mapped from timestamp",
                   reference_atr="recorded source engine live_atr; price units",
                   entry_price_basis="verbatim event.price; no automatic repricing",
                   exclusions=["full engine structural/unconfirmed/position-service parity",
                               "account sizing and tax", "net profitability", "GPU", "search or holdout claim"],
                   tail_policy="full forward horizon required; trailing labels excluded",
                   overlapping_labels="not an independent-trade portfolio",
                   reference_intent="declared fixed 1R target; not a classifier prediction",
                   source_profile_entry_semantics=profile["setup"]["entry_semantics"]),
        cohorts=dict(source_actual_geometry=summarize(walks["source"]),
                     replay_actual_geometry=summarize(walks["replay"]),
                     all_bar_reference=summarize(labels.to_dict("records")),
                     selected_same_reference=summarize(selected.to_dict("records"))),
        candidate_events=candidate_events, control_stats=label_stats,
        conclusion=("No executed lifecycle trades in this recorded window. The gross all-bar control is available, "
                    "but lifecycle capture, economic edge and engine-exit parity remain unproven."
                    if not walks["replay"] else
                    "Barrier-only event walks and a same-reference selected cohort are recorded. "
                    "Engine service parity and net profitability remain unproven."))
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/"contract.json", contract)
    write_json(output/"report.json", report)
    for role in walks:
        write_json(output/(role+"_walk.json"), walks[role])
    labels.to_csv(output/"all_bar_reference.csv", index=False)
    selected.to_csv(output/"selected_reference.csv", index=False)
    (output/"report.html").write_text(render_report(report), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_study(args.study, args.contract, args.output)
    print(json.dumps(report["cohorts"], indent=2))


if __name__ == "__main__":
    main()
