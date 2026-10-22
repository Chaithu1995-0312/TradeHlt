"""Descriptive schema/range analysis of frozen labels; no indicators or walk."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import itertools
import json
import math
import re
from collections import Counter
from html import escape
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/research/accumulation_long_schema_ranges_20261020"
PAGE = ROOT / "docs/artifacts/2026-10-20_accumulation-long-schema-ranges.html"
REFERENCE = ROOT / "results/research/cpu_lifecycle_alignment_btcusdt_h4_20261019_v2"
RUN_ID = "run_20261019_132120"
CSV_SHA = "e2ce91406a30a70ead00b8f224f575c808407ce46a580d284b3c32b1fced34ed"
CORPUS_SHA = "f40860e8d6b637c2fb0d9f17385595fb7097f09beab933362d5624723f8247c3"
PRICE_LEVELS = {"open", "high", "low", "close", "ema_fast", "ema_slow", "swing_high", "swing_low"}
MIN_DISCOVERY = 15
MIN_LATER = 8


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def zone_helper():
    path = ROOT / "tools/xau_chart/zone_study.py"
    spec = importlib.util.spec_from_file_location("existing_zone_study", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.MIN_RUN == 3
    return module


def read_inputs():
    page_path = ROOT / "BTCUSD Bar Features.html"
    text = page_path.read_text(encoding="utf-8")
    records = json.loads(re.search(r'id="available-runs">(.*?)</script>', text, re.S)[1])
    doc = next(r["document"] for r in records if r["id"] == RUN_ID)
    data = json.loads(re.search(r'id="recorded-run">(.*?)</script>', doc, re.S)[1])
    if data["corpus_sha256"] != CORPUS_SHA:
        raise ValueError("Unexpected recorded corpus")
    csv_path = REFERENCE / "all_bar_reference.csv"
    if sha(csv_path) != CSV_SHA:
        raise ValueError("Frozen reference CSV changed")
    with csv_path.open(encoding="utf-8", newline="") as stream:
        raw = list(csv.DictReader(stream))
    if [h["raw"] for h in data["hypothetical"]["rows"]] != raw:
        raise ValueError("Embedded labels differ from frozen CSV")
    feature_path = ROOT / "results/research/h4_confirmation_close_20261019/feature_states.jsonl"
    features = [json.loads(line) for line in feature_path.read_text(encoding="utf-8").splitlines()]
    by_time = {r["timestamp"].replace("+00:00", "").rstrip("Z"): r for r in features}
    for b in data["bars"]:
        key = b["timestamp"].replace("+00:00", "").rstrip("Z")
        if b["values"] != by_time[key]["supplied_features"]:
            raise ValueError("Chart values differ from recorded source features")
        if list(b["values"]) != data["features"]:
            raise ValueError("Schema order differs across bars")
    profile_path = ROOT / "results/research/h4_confirmation_close_20261019/source_profile.json"
    print(f"Recorded schema: {feature_path}, {len(features)} rows, {len(data['features'])} slots")
    print(f"Frozen labels: {csv_path}, {len(raw)} rows")
    return data, dict(run_id=RUN_ID, corpus_sha256=CORPUS_SHA,
        html=str(page_path), html_sha256=sha(page_path),
        csv=str(csv_path), csv_sha256=CSV_SHA,
        features=str(feature_path), features_sha256=sha(feature_path),
        profile=str(profile_path), profile_sha256=sha(profile_path),
        zone_helper_sha256=sha(ROOT / "tools/xau_chart/zone_study.py"))


def cohort_rows(data):
    bars = {b["timestamp"]: (i, b) for i, b in enumerate(data["bars"])}
    rows = []
    for h in data["hypothetical"]["rows"]:
        if h["direction"] != "long":
            continue
        i, bar = bars[h["timestamp"]]
        if h["amd"] != bar["amd"] or h["entry"] != bar["close"]:
            raise ValueError("Label ancestry mismatch")
        rows.append(dict(pos=i, timestamp=h["timestamp"], known_at=h["known_at"],
            amd=h["amd"], gross_r=h["gross_r"], outcome=h["outcome"],
            number=h["number"], duration=h["duration"], end_timestamp=h["end_timestamp"],
            values=bar["values"]))
    if len(rows) != 326 or len({r["pos"] for r in rows}) != len(rows):
        raise ValueError("Expected one full-horizon long label per eligible candle")
    rows.sort(key=lambda r: r["pos"])
    if any(r["pos"] + 40 >= len(data["bars"]) for r in rows):
        raise ValueError("Incomplete forward horizon")
    return rows


def present_key(feature, schema):
    key = feature.removesuffix("_distance") + "_present"
    return key if feature.endswith("_distance") and key in schema else None


def observed(row, feature, schema):
    key = present_key(feature, schema)
    if key and not row["values"].get(key):
        return None
    v = row["values"].get(feature)
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) else None


def summary(rows):
    if not rows:
        return dict(n=0, positive=0, negative=0, zero=0, win_rate=None, mean_gross_r=None, sum_label_r=None)
    v = np.array([r["gross_r"] for r in rows], dtype=float)
    return dict(n=len(rows), positive=int((v > 0).sum()), negative=int((v < 0).sum()),
        zero=int((v == 0).sum()), win_rate=float((v > 0).mean()),
        mean_gross_r=float(v.mean()), sum_label_r=float(v.sum()))


def span(values):
    if not values:
        return None
    q = np.quantile(values, [0, .25, .5, .75, 1])
    return dict(zip(("min", "q25", "median", "q75", "max"), map(float, q)))


def profitable_zones(all_rows):
    # Keep every eligible candle in the sequence: non-accumulation breaks a run.
    flags = [int(r["amd"] == "ACCUMULATION" and r["gross_r"] > 0) for r in all_rows]
    return zone_helper().runs(flags)


def range_profile(rows, schema, zone_positions):
    result = []
    for feature in schema:
        groups = {}
        for name, selected in [
            ("positive", [r for r in rows if r["gross_r"] > 0]),
            ("negative", [r for r in rows if r["gross_r"] < 0]),
            ("zone", [r for r in rows if r["pos"] in zone_positions]),
            ("outside_zone", [r for r in rows if r["pos"] not in zone_positions]),
        ]:
            vals = [observed(r, feature, schema) for r in selected]
            groups[name] = dict(n=sum(v is not None for v in vals),
                range=span([v for v in vals if v is not None]))
        all_values = [observed(r, feature, schema) for r in rows]
        finite = [v for v in all_values if v is not None]
        presence = present_key(feature, schema)
        result.append(dict(feature=feature, n=len(rows), finite=len(finite),
            missing_or_absent=len(rows)-len(finite), present_guard=presence,
            unique=len(set(finite)), constant=len(set(finite)) <= 1,
            range=span(finite), groups=groups,
            hypothesis_search="excluded_price_level" if feature in PRICE_LEVELS else
                "constant_or_unavailable" if len(set(finite)) <= 1 else "eligible"))
    return result


def partitions(all_rows, horizon=40):
    boundary = len(all_rows) // 2
    validation_start = boundary + horizon
    return ([r for r in all_rows if r["pos"] < boundary and r["amd"] == "ACCUMULATION"],
            [r for r in all_rows if r["pos"] >= validation_start and r["amd"] == "ACCUMULATION"],
            dict(discovery_end_exclusive=boundary, later_start_inclusive=validation_start,
                 purged_h4_bars=horizon, boundary_candle=all_rows[boundary]["timestamp"],
                 later_first_eligible_candle=all_rows[validation_start]["timestamp"]))


def feature_rules(discovery, schema):
    rules = []
    for f in schema:
        if f in PRICE_LEVELS:
            continue
        vals = [observed(r, f, schema) for r in discovery]
        vals = [v for v in vals if v is not None]
        unique = sorted(set(vals))
        if len(unique) <= 1:
            continue
        guard = present_key(f, schema)
        if len(unique) <= 6:
            for v in unique:
                rules.append(dict(feature=f, kind="category", value=v, present_guard=guard))
        else:
            cuts = sorted(set(map(float, np.quantile(vals, [.25, .5, .75]))))
            for low, high in zip([None, *cuts], [*cuts, None]):
                rules.append(dict(feature=f, kind="interval", low=low, high=high, present_guard=guard))
    return rules


def matches(row, rule, schema):
    if rule["kind"] == "and":
        return all(matches(row, c, schema) for c in rule["clauses"])
    v = observed(row, rule["feature"], schema)
    if v is None:
        return False
    if rule["kind"] == "category":
        return v == rule["value"]
    return (rule["low"] is None or v > rule["low"]) and (rule["high"] is None or v <= rule["high"])


def rule_text(rule):
    if rule["kind"] == "and":
        return " AND ".join(rule_text(r) for r in rule["clauses"])
    f = rule["feature"]
    guard = f" [{rule['present_guard']}=1]" if rule["present_guard"] else ""
    if rule["kind"] == "category":
        return f"{f} = {rule['value']:.12g}{guard}"
    lo = "-inf" if rule["low"] is None else format(rule["low"], ".12g")
    hi = "+inf" if rule["high"] is None else format(rule["high"], ".12g")
    return f"{f} in ({lo}, {hi}]{guard}"


def extract(discovery, later, schema):
    baseline, later_baseline = summary(discovery), summary(later)
    candidates = []
    def measure(rule):
        chosen = [r for r in discovery if matches(r, rule, schema)]
        return dict(rule=rule, rule_text=rule_text(rule), discovery=summary(chosen))
    singles = [measure(r) for r in feature_rules(discovery, schema)]
    def promising(c):
        s = c["discovery"]
        return (s["n"] >= MIN_DISCOVERY and s["mean_gross_r"] > 0 and
                s["mean_gross_r"] > baseline["mean_gross_r"] and s["win_rate"] > baseline["win_rate"])
    ranked = sorted([c for c in singles if promising(c)],
        key=lambda c: (-c["discovery"]["mean_gross_r"], -c["discovery"]["n"], c["rule_text"]))
    # Choose one best discovery rule per feature before trying a bounded set of pairs.
    unique = []
    seen = set()
    for c in ranked:
        f = c["rule"]["feature"]
        if f not in seen:
            unique.append(c)
            seen.add(f)
        if len(unique) == 5:
            break
    pairs = [measure(dict(kind="and", clauses=[a["rule"], b["rule"]]))
             for a, b in itertools.combinations(unique, 2)]
    selected = sorted([c for c in singles+pairs if promising(c)],
        key=lambda c: (-c["discovery"]["mean_gross_r"], -c["discovery"]["n"], c["rule_text"]))
    selected = [dict(c) for c in selected]  # keep discovery audit free of later fields
    # Freeze the whole discovery shortlist/ranking; do not select or retune with later labels.
    for i, c in enumerate(selected, 1):
        c["id"] = f"HYP-{i:03d}"
        check = summary([r for r in later if matches(r, c["rule"], schema)])
        c["later"] = check
        clauses = c["rule"].get("clauses", [c["rule"]])
        c["cautions"] = ["Fine precision / saturation-sensitive range" for r in clauses
            if r.get("kind") == "interval" and r["low"] is not None and r["high"] is not None
            and r["high"] - r["low"] < 1e-5]
        if check["n"] < MIN_LATER:
            c["status"] = "INSUFFICIENT_LATER_SUPPORT"
        elif check["mean_gross_r"] <= 0:
            c["status"] = "FAILED_LATER_GROSS"
        elif (check["mean_gross_r"] <= later_baseline["mean_gross_r"] or
              check["win_rate"] <= later_baseline["win_rate"]):
            c["status"] = "POSITIVE_LATER_NO_JOINT_LIFT"
        else:
            c["status"] = "EXPLORATORY_LATER_JOINT_LIFT"
    return dict(baseline_discovery=baseline, baseline_later=later_baseline,
        single_rules_tested=len(singles), pair_rules_tested=len(pairs),
        supported_discovery_rules=sum(c["discovery"]["n"] >= MIN_DISCOVERY for c in singles+pairs),
        discovery_selected=len(selected), hypotheses=selected,
        all_discovery_trials=singles+pairs,
        base_predicate=dict(amd="ACCUMULATION", direction="long"))


def analyze(data, provenance):
    all_rows = cohort_rows(data)
    rows = [r for r in all_rows if r["amd"] == "ACCUMULATION"]
    schema = data["features"]
    zones = profitable_zones(all_rows)
    zone_positions = {all_rows[i]["pos"] for a, b in zones for i in range(a, b+1)}
    discovery, later, split = partitions(all_rows)
    search = extract(discovery, later, schema)
    purged = [r for r in rows if split["discovery_end_exclusive"] <= r["pos"] < split["later_start_inclusive"]]
    return dict(status="EXPLORATORY_SCHEMA_RANGE_ANALYSIS", economic_claims_allowed=False,
        provenance=provenance, schema=schema, schema_slots=len(schema),
        cohort=summary(rows), cohort_start=rows[0]["known_at"], cohort_end=rows[-1]["known_at"],
        outcomes=dict(Counter(r["outcome"] for r in rows)),
        design=dict(entry="Recorded entry-candle close; existing AMD observed at that close",
            labels="Frozen historical 40-bar barrier walk; not aligned CRT structural exits",
            zone="At least 3 consecutive H4 candles with accumulation AMD and gross-positive long labels",
            range="Descriptive full-sample quartiles, not entry thresholds",
            discovery="First half of eligible candles; categories/quartile edges fitted here only",
            later="40-bar purge then remaining eligible candles; already viewed window, not untouched holdout",
            discovery_min_labels=MIN_DISCOVERY, later_min_labels=MIN_LATER,
            price_level_exclusions=sorted(PRICE_LEVELS),
            combinations="Only pairs of the best discovery rule from each of the top five distinct features",
            absence="Distance features tested only where their recorded companion present flag is nonzero",
            interpretation="Many comparisons, overlapping labels, no significance/causality/portfolio claim",
            monitoring="Snapshot report; no live or recurring automation",
            units="Stored feature units unchanged; no indicators or normalization recomputed"),
        split=split, purged_cohort=summary(purged),
        zones=[dict(id=f"Z{i}", start=all_rows[a]["timestamp"], end=all_rows[b]["timestamp"],
            entries=b-a+1, first_close=all_rows[a]["known_at"], last_close=all_rows[b]["known_at"],
            summary=summary(all_rows[a:b+1])) for i, (a,b) in enumerate(zones,1)],
        zone_entry_count=len(zone_positions),
        feature_ranges=range_profile(rows, schema, zone_positions), search=search,
        next_experiment="Freeze candidate predicates before a genuinely new period; apply causal availability, nonoverlap and aligned CRT walk, then measured costs. No production change.")


def num(v):
    return "-" if v is None else f"{v:.5g}" if isinstance(v, float) else str(v)


def html_table(rows, columns):
    return ('<div class="scroll"><table><thead><tr>' +
        "".join("<th>"+escape(label)+"</th>" for _,label in columns) +
        "</tr></thead><tbody>" + "".join("<tr>"+"".join("<td>"+escape(num(r.get(k)))+"</td>"
        for k,_ in columns)+"</tr>" for r in rows)+"</tbody></table></div>")


def range_text(r):
    return "-" if r is None else f"{num(r['q25'])} .. {num(r['q75'])}"


def render(report):
    c, search = report["cohort"], report["search"]
    summary_rows = []
    for name, s in [("All accumulation longs",c),("Discovery",search["baseline_discovery"]),("Purged (excluded from fitting/check)",report["purged_cohort"]),("Later segment",search["baseline_later"])]:
        summary_rows.append(dict(name=name, **s, win_pct=100*s["win_rate"] if s["n"] else None))
    features = [dict(feature=f["feature"],finite=f["finite"],missing=f["missing_or_absent"],
        guard=f["present_guard"] or "-",unique=f["unique"],status=f["hypothesis_search"],
        positive=range_text(f["groups"]["positive"]["range"]),
        negative=range_text(f["groups"]["negative"]["range"]),
        zone=range_text(f["groups"]["zone"]["range"])) for f in report["feature_ranges"]]
    hypotheses = [dict(id=c["id"],rule=c["rule_text"],train_n=c["discovery"]["n"],
        train_win=100*c["discovery"]["win_rate"],train_r=c["discovery"]["mean_gross_r"],
        later_n=c["later"]["n"],later_win=100*c["later"]["win_rate"] if c["later"]["n"] else None,
        later_r=c["later"]["mean_gross_r"],status=c["status"],cautions="; ".join(c["cautions"])) for c in search["hypotheses"]]
    zone_rows = [dict(id=z["id"],start=z["start"],end=z["end"],entries=z["entries"]) for z in report["zones"]]
    top = search["hypotheses"][:5]
    cards = "".join('<article><b>'+escape(h["id"])+'</b><p>'+escape(h["rule_text"])+'</p><p>'+
        escape(f"Discovery {h['discovery']['n']} labels; mean {num(h['discovery']['mean_gross_r'])}R. Later {h['later']['n']}; mean {num(h['later']['mean_gross_r'])}R. {h['status']}")+
        "</p></article>" for h in top)
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Accumulation long - schema ranges and hypotheses</title>
<style>body{{font:14px system-ui;color:#111;background:#fff;max-width:1300px;margin:auto;padding:28px 18px}}h1{{font-size:24px}}h2{{font-size:18px;margin-top:30px}}p{{line-height:1.6}}.note{{color:#666}}.scroll{{overflow:auto;max-height:520px;border:1px solid #ddd}}table{{border-collapse:collapse;width:100%;font:12px monospace}}th,td{{padding:9px;border-bottom:1px solid #ddd;text-align:left;white-space:nowrap}}th{{background:#111;color:white;position:sticky;top:0}}article{{border-left:3px solid #0f766e;padding:8px 16px;margin:12px 0;background:#f7faf9}}input{{padding:9px;min-width:280px}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:11px monospace}}</style></head><body>
<h1>Accumulation + Long: schema ranges and hypotheses</h1>
<p>BTCUSDT H4 · Entry closes {escape(report['cohort_start'])} to {escape(report['cohort_end'])} · recorded run {RUN_ID}</p>
<p><b>79 recorded slots examined. {len(report['zones'])} profitable stretches containing {report['zone_entry_count']} entry labels.</b> These stretches are identified from future outcomes; they are analysis targets, never available as entry signals.</p>
<p class="note">Historical overlapping hypothetical labels. Gross R only; costs/net unknown. This is a snapshot analysis, not live monitoring, a portfolio, an adopted strategy, or an untouched holdout. No indicator or walk was rerun.</p>
<p><a href="../../BTCUSD%20Bar%20Features.html#run={RUN_ID}">BTC chart</a> · <a href="../../results/research/accumulation_long_schema_ranges_20261020/report.json">Full report JSON</a> · <a href="../../results/research/accumulation_long_schema_ranges_20261020/feature_ranges.csv">All feature ranges CSV</a> · <a href="../../results/research/accumulation_long_schema_ranges_20261020/hypotheses.json">Hypotheses JSON</a></p>
<h2>Cohort and time split</h2>
{html_table(summary_rows,[('name','Sample'),('n','Labels'),('positive','Positive'),('win_pct','Win %'),('mean_gross_r','Mean gross R'),('sum_label_r','Sum label R')])}
<p>Discovery boundary: {report['split']['boundary_candle']}. Purge: 40 H4 candles. Later segment begins {report['split']['later_first_eligible_candle']}. Quantile edges, categories and ranking come only from discovery. Later failures remain visible. Both segments were previously observed, so this is exploratory.</p>
<h2>Extracted hypotheses · ranked before later outcomes</h2>
<p>{search['single_rules_tested']} single-feature ranges/categories and {search['pair_rules_tested']} bounded pairs tested; {search['discovery_selected']} meet discovery support and improve both mean gross R and positive-label rate over discovery baseline. Later support floor = {MIN_LATER}. Many comparisons and overlapping labels prevent a validated-edge claim. Every predicate below additionally requires ACCUMULATION AMD and long direction. Saturation-sensitive ranges and correlated features are not independent confirmations.</p>
{cards}
{html_table(hypotheses,[('id','ID'),('rule','Predicate'),('train_n','Discovery n'),('train_win','Discovery win %'),('train_r','Discovery mean R'),('later_n','Later n'),('later_win','Later win %'),('later_r','Later mean R'),('status','Later check'),('cautions','Cautions')])}
<h2>Schema monitor · profitable ranges</h2>
<p>All values are the recorded canonical feature inputs. Ranges below are middle 50% (Q25..Q75), describing positive labels, negative labels and profitable stretches. Their overlap matters: an IQR is not a trading threshold. Presence guards exclude absent-distance sentinels. Raw price levels are described but excluded from rule search. Exact min/max, medians and per-group counts are in JSON/CSV.</p>
<input id="filter" placeholder="Filter feature, guard or status" aria-label="Filter schema rows">
<div id="schema-table">{html_table(features,[('feature','Feature'),('finite','Available n'),('missing','Absent/missing'),('guard','Presence guard'),('unique','Unique'),('positive','Positive IQR'),('negative','Negative IQR'),('zone','Zone IQR'),('status','Search coverage')])}</div>
<h2>Profitable stretches · aggregate ranges, not individual trades</h2>
<p>Existing zone helper minimum: three consecutive positive accumulation-long H4 entry labels. A nonpositive or non-accumulation candle breaks the stretch. Zone timestamps label entry candles, not holding periods.</p>
{html_table(zone_rows,[('id','Zone'),('start','First candle'),('end','Last candle'),('entries','Positive labels')])}
<h2>Next hypothesis test</h2><p>{escape(report['next_experiment'])}</p>
<details><summary>Method and source provenance</summary><pre>{escape(json.dumps(dict(design=report['design'],provenance=report['provenance']),indent=2))}</pre></details>
<script>document.getElementById('filter').addEventListener('input',function(){{const q=this.value.toLowerCase();for(const row of document.querySelectorAll('#schema-table tbody tr'))row.hidden=!row.textContent.toLowerCase().includes(q);}});</script>
</body></html>"""


def write_report(report):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    (OUT/"hypotheses.json").write_text(json.dumps(report["search"],indent=2,allow_nan=False)+"\n",encoding="utf-8")
    rows = []
    for f in report["feature_ranges"]:
        row = {k:v for k,v in f.items() if k not in ("groups","range")}
        for group, g in f["groups"].items():
            row[group+"_n"] = g["n"]
            for k in ("min","q25","median","q75","max"):
                row[group+"_"+k] = None if g["range"] is None else g["range"][k]
        rows.append(row)
    with (OUT/"feature_ranges.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    PAGE.write_text(render(report),encoding="utf-8")
    print(json.dumps(dict(cohort=report["cohort"],zones=len(report["zones"]),
        zone_entries=report["zone_entry_count"],split=report["split"],
        discovery=report["search"]["baseline_discovery"],later=report["search"]["baseline_later"],
        single_tests=report["search"]["single_rules_tested"],pair_tests=report["search"]["pair_rules_tested"],
        candidates=report["search"]["discovery_selected"],
        top=report["search"]["hypotheses"][:5],page=str(PAGE)),indent=2))


def main():
    data, provenance = read_inputs()
    write_report(analyze(data, provenance))


if __name__ == "__main__":
    main()
