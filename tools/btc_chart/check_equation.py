"""Freeze a candidate equation; audit saved-label overlap, never run an engine."""
from __future__ import annotations

import csv
from datetime import datetime, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/research/accumulation_long_equation_check_20261020"
PAGE = ROOT / "docs/artifacts/2026-10-20_accumulation-long-equation-check.html"
LOW = 0.2772085964679718
HIGH = 0.44798438251018524
POLICIES = ("accumulation", "fvg", "equation")
FORWARD_START = "2026-10-09T00:00:00Z"


def helpers():
    path = ROOT/"tools/btc_chart/extract_ranges.py"
    spec = importlib.util.spec_from_file_location("recorded_ranges",path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def frozen_contract():
    return dict(id="ACCUMULATION-FVG-WICK-001", frozen_date="2026-10-20",
        status="FROZEN_AFTER_EXPLORATION", instrument="BTCUSDT", timeframe="H4",
        predicate=dict(amd="ACCUMULATION", direction="long", fvg_present=1,
            lower_wick_ratio=dict(low_exclusive=LOW,high_inclusive=HIGH)),
        availability="All inputs observed at H4 candle close; no outcome inputs",
        exit_basis="Existing frozen 40-bar gross barrier labels, not CRT structural exits",
        baseline_policies=list(POLICIES),
        one_at_a_time="Each policy starts flat per segment; accept first matching candle strictly after previous saved ending candle",
        forward_start=FORWARD_START,
        new_period_minimum_nonoverlap_examples=30,
        future_comparison="Hold predicate, geometry and label ruler fixed on newly admitted data; measure aligned CRT exits as a separately identified policy",
        costs="UNKNOWN", economic_claims_allowed=False,
        prohibited=["retuning bounds using check period","substituting old dates as new forward evidence",
                    "production adoption","portfolio earnings claim"])


def freeze(path, contract):
    encoded=(json.dumps(contract,indent=2,sort_keys=True,allow_nan=False)+"\n").encode("utf-8")
    if path.exists() and path.read_bytes()!=encoded:
        raise ValueError("Frozen contract differs; use a new hypothesis identity")
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(encoded)
    return hashlib.sha256(encoded).hexdigest()


def accepts(row, policy):
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    if row["amd"]!="ACCUMULATION":
        return False
    if policy=="accumulation":
        return True
    if row["values"]["fvg_present"]!=1:
        return False
    if policy=="fvg":
        return True
    return LOW < row["values"]["lower_wick_ratio"] <= HIGH


def select(rows, policy, one_at_a_time):
    if any(a["pos"]>=b["pos"] for a,b in zip(rows,rows[1:])):
        raise ValueError("Rows must be strictly chronological")
    chosen, audit, busy = [], [], -1
    for row in rows:
        if not accepts(row,policy):
            continue
        duration=row["duration"]
        if type(duration) is not int or not 1 <= duration <= 40:
            raise ValueError("Invalid saved duration")
        accepted=not one_at_a_time or row["pos"]>busy
        previous_busy=busy
        if accepted:
            chosen.append(row)
            if one_at_a_time:
                busy=row["pos"]+duration
        audit.append(dict(number=row["number"],timestamp=row["timestamp"],pos=row["pos"],
            saved_ending_candle=row["end_timestamp"],saved_duration=duration,
            saved_gross_r=row["gross_r"],saved_outcome=row["outcome"],
            accepted=accepted,previous_busy_through_pos=previous_busy,
            reason="selected" if accepted else "overlaps_prior_saved_label"))
    return chosen,audit


def inventory():
    result=[]
    for tf in ("H4","M15"):
        path=ROOT/f"data/binance/btcusdt_2020_2026/BTCUSDT_{tf}.csv"
        with path.open(encoding="utf-8-sig",newline="") as stream:
            rows=csv.DictReader(stream)
            first=next(rows)
            last=first
            n=1
            for row in rows:
                last=row
                n+=1
        result.append(dict(timeframe=tf,path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            rows=n,first=first["timestamp"],last=last["timestamp"]))
    return result


def forward_status(feeds):
    by_tf={r["timeframe"]:r for r in feeds}
    latest=datetime.fromisoformat(by_tf["H4"]["last"])
    start=datetime.fromisoformat(FORWARD_START.rstrip("Z"))
    eligible=latest-timedelta(hours=4*40)
    first_outcome_end=start+timedelta(hours=4*40)
    available=(latest>=first_outcome_end and
        datetime.fromisoformat(by_tf["M15"]["last"])>=first_outcome_end+timedelta(hours=3,minutes=45))
    return dict(status="NOT_RUN_REQUIRES_NEW_ADMISSION" if available else "NOT_RUN_DATA_UNAVAILABLE",
        proposed_entry_candle_start=FORWARD_START,
        latest_possible_full_horizon_entry=eligible.isoformat()+"Z",
        required_last_h4_candle_for_first_new_entry=first_outcome_end.isoformat()+"Z",
        reason="No new-window features or labels are generated by this saved-label diagnostic",
        executed=False)


def analyze(data, provenance, contract_sha256, feeds):
    h=helpers()
    rows=h.cohort_rows(data)
    lookup={b["timestamp"]:i for i,b in enumerate(data["bars"])}
    for r in rows:
        if lookup[r["end_timestamp"]]!=r["pos"]+r["duration"]:
            raise ValueError("Saved duration disagrees with recorded ending candle")
    _,later,split=h.partitions(rows)
    full=[r for r in rows if r["amd"]=="ACCUMULATION"]
    comparisons,audit=[],[]
    for segment,group in (("full_explored_period",full),("later_explored_segment",later)):
        for policy in POLICIES:
            for one in (False,True):
                selected,records=select(group,policy,one)
                mode="one_at_a_time" if one else "overlapping_reference"
                comparisons.append(dict(segment=segment,policy=policy,mode=mode,
                    candidates=len(records),skipped=sum(not r["accepted"] for r in records),
                    **h.summary(selected)))
                audit.extend(dict(segment=segment,policy=policy,mode=mode,**r) for r in records)
    return dict(status="FROZEN_EQUATION_SAVED_LABEL_DIAGNOSTIC",
        economic_claims_allowed=False,contract_sha256=contract_sha256,
        provenance={**provenance, "analysis_source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    "range_helper_sha256":hashlib.sha256((ROOT/"tools/btc_chart/extract_ranges.py").read_bytes()).hexdigest()},
        contract=frozen_contract(),split=split,comparisons=comparisons,
        data_inventory=feeds,forward_evaluation=forward_status(feeds),
        cautions=["Previously explored data; not independent validation",
            "Nonoverlap removes simultaneous reference positions, not serial dependence",
            "Saved barrier outcomes/durations only; no actual execution, CRT structural exits, costs, slippage, account sizing or portfolio equity",
            "Each segment starts flat; selected labels have complete 40-bar feed support",
            "Counts and sums are descriptive label summaries; no net earnings claim"]),audit


def render(report):
    h=helpers()
    rows=[dict(**r,win_pct=100*r["win_rate"] if r["n"] else None) for r in report["comparisons"]]
    columns=[("segment","Segment"),("policy","Fixed condition"),("mode","Sample"),
        ("n","Selected"),("skipped","Overlap skipped"),("win_pct","Positive %"),
        ("mean_gross_r","Mean gross R"),("sum_label_r","Sum label R")]
    tables=""
    for mode,title in [("one_at_a_time","One-at-a-time saved-label check"),
                       ("overlapping_reference","Overlapping reference comparison")]:
        tables+="<h2>"+title+"</h2>"+h.html_table([r for r in rows if r["mode"]==mode],columns)
    forward=report["forward_evaluation"]
    feed=h.html_table(report["data_inventory"],[("timeframe","Timeframe"),("rows","Rows"),
        ("first","First candle"),("last","Last candle")])
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Frozen accumulation-long equation check</title><style>body{{font:14px system-ui;max-width:1300px;margin:auto;padding:28px 18px;color:#111;background:white}}h1{{font-size:24px}}h2{{font-size:18px;margin-top:28px}}p{{line-height:1.6}}.eq{{padding:20px;background:#f1f7f5;font:15px/1.8 monospace}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font:12px monospace}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left;white-space:nowrap}}th{{background:#111;color:white}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:11px monospace}}</style></head><body>
<h1>Frozen accumulation-long equation</h1>
<div class="eq">Long(t) = [AMD(t) = ACCUMULATION] AND [fvg_present(t) = 1]<br>AND [{LOW!r} &lt; lower_wick_ratio(t) &le; {HIGH!r}]</div>
<p>Inputs are the existing recorded features, observed at H4 close. The exact bounds are frozen after exploration, not claimed as a preregistration of this already-seen window.</p>
<p><a href="../../results/research/accumulation_long_equation_check_20261020/contract.json">Frozen contract</a> · <a href="../../results/research/accumulation_long_equation_check_20261020/report.json">Report JSON</a> · <a href="../../results/research/accumulation_long_equation_check_20261020/selections.csv">Selection audit CSV</a> · <a href="2026-10-20_accumulation-long-schema-ranges.html">Schema range study</a></p>
{tables}
<p>Each policy starts flat in each segment and accepts its first matching candle. It skips matching entries through the previous selected label's saved ending candle, then allows the next candle. Selection never uses the sign of the previous or next outcome. The fixed saved duration determines when that reference position has ended. This avoids overlapping reference positions; it is not an engine or account backtest and does not create independent samples.</p>
<p>Full period entry candles: 9 August to 2 October 2026. Later segment begins {report['split']['later_first_eligible_candle']}, after the earlier study's 40-bar purge. That segment was already inspected. Historical barrier labels are gross; costs/net unknown. CRT structural-exit alignment was not rerun.</p>
<h2>Forward evaluation: {forward['status']}</h2>
{feed}
<p>Proposed new entry candles start {forward['proposed_entry_candle_start']}. The first entry requires complete H4 future candles through {forward['required_last_h4_candle_for_first_new_entry']} and matching closed M15 children. Current latest possible full-horizon entry is {forward['latest_possible_full_horizon_entry']}. No newer data was fetched or substituted. Forward results are NOT RUN.</p>
<h2>Next test, fixed before new data</h2>
<p>Keep the equation and baselines fixed. Obtain newly admitted BTCUSDT H4/M15 data, apply the same saved-profile feature and AMD observation rules and barrier label contract, then check one-at-a-time outcomes and measured costs. Target at least 30 selected examples; that floor alone does not establish an edge. Treat an aligned CRT exit experiment as a separately identified policy.</p>
<details><summary>Exact contract and provenance</summary><pre>{h.escape(json.dumps(report,indent=2))}</pre></details>
</body></html>"""


def main():
    h=helpers()
    data,provenance=h.read_inputs()
    contract=frozen_contract()
    contract_sha=freeze(OUT/"contract.json",contract)
    feeds=inventory()
    report,audit=analyze(data,provenance,contract_sha,feeds)
    (OUT/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    with (OUT/"selections.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(audit[0]))
        writer.writeheader()
        writer.writerows(audit)
    PAGE.write_text(render(report),encoding="utf-8")
    print(json.dumps(dict(contract_sha256=contract_sha,forward=report["forward_evaluation"],
        nonoverlap=[r for r in report["comparisons"] if r["mode"]=="one_at_a_time"],
        html=str(PAGE)),indent=2))


if __name__=="__main__":
    main()
