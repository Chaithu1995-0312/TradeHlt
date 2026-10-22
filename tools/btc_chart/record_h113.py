"""Appendable H113 casebook from frozen evidence; canonical SMC spot-check only."""
from __future__ import annotations
import json
import sys
import math
from dataclasses import asdict
from datetime import timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools/btc_chart"))
import extract_ranges as frozen
from config_layer.crt_engine_v2 import Candle
from data_ingestion.corpus_store import load
from features.smc.fvg import find_active_fvg
from features.smc.order_block import find_active_order_block
from features.smc.rejection import find_live_rejection_blocks
from features.smc._geometry import signed_atr_distance

OUT = ROOT/"results/research/h113_intrabar_20261020"
PAGE = ROOT/"docs/artifacts/2026-10-20_h113-investigation.html"
NOTE = ROOT/"docs/analysis/2026-10-20_h113-investigation.md"
LABELS = {"fvg":"Bullish FVG","ob":"Bullish order block","rb_bull":"Bullish rejection block"}


def candle_record(c):
    return dict(index=c.index, open_utc=c.timestamp.isoformat()+"Z",
                close_utc=(c.timestamp+timedelta(hours=4)).isoformat()+"Z",
                **{k:getattr(c,k) for k in ("open","high","low","close")})


def verify_zones(recorded, computed):
    for key in ("fvg","ob","rb_bull","rb_bear"):
        z, saved = computed[key], recorded[key]
        if (z is None) != (saved is None):
            raise ValueError("Zone presence differs: "+key)
        if z is not None:
            expected = [z.low,z.high,z.formed_at_index] if key.startswith("rb_") else [
                z.low,z.high,z.bullish,z.formed_at_index]
            if expected != saved:
                raise ValueError("Zone ancestry differs: "+key)


def first_seen(bars, key, zone, at):
    hits = [b for b in bars if b["timestamp"] <= at and b["zones"][key] == zone]
    if not hits:
        raise ValueError("No recorded availability")
    return dict(candle_open_utc=hits[0]["timestamp"], known_at_utc=hits[0]["observed_at"])


def build():
    data, ancestry = frozen.read_inputs()
    target = next(b for b in data["bars"] if b["timestamp"]=="2026-08-18T08:00:00Z")
    h = next(r for r in data["hypothetical"]["rows"] if r["number"]=="H113")
    profile_path = ROOT/"results/research/h4_confirmation_close_20261019/source_profile.json"
    result_path = profile_path.with_name("result.json")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    result = json.loads(result_path.read_text(encoding="utf-8"))
    path = Path(result["corpus_provenance"]["corpus_path"])
    producers = [Path(__file__),ROOT/"tools/btc_chart/extract_ranges.py",
        ROOT/"tools/btc_chart/render_btc.py",ROOT/"src/features/smc/fvg.py",
        ROOT/"src/features/smc/order_block.py",ROOT/"src/features/smc/rejection.py",
        ROOT/"src/features/smc/_geometry.py",ROOT/"src/features/candle_math.py",
        ROOT/"src/data_ingestion/corpus_store.py"]
    inputs = [Path(ancestry[k]) for k in ("html","csv","features","profile")]
    inputs += [result_path,path,OUT/"evidence.json",OUT/"minute_window.csv",
        ROOT/"docs/artifacts/2026-10-20_equation-trade-account-table.html",
        ROOT/"results/research/accumulation_long_equation_check_20261020/contract.json",
        ROOT/"results/research/accumulation_long_equation_check_20261020/investment_table.csv",
        ROOT/"results/research/accumulation_long_equation_check_20261020/investment_report.json"]
    pins = {str(p):frozen.sha(p) for p in inputs+producers}
    minute = json.loads((OUT/"evidence.json").read_text(encoding="utf-8"))
    if minute["original"] != h:
        raise ValueError("Timing evidence is not this frozen row")
    corpus = load(path,"BTCUSDT","H4",sequence_check=False)
    if corpus.sha256 != frozen.CORPUS_SHA or corpus.clock.clock_id != "binance_utc":
        raise ValueError("Unexpected bounded corpus identity")
    frame = corpus.frame(parse_dates=["timestamp"])
    print(f"Casebook H4 input: {corpus.path}, {len(frame)} rows, {corpus.sha256}")
    candles = [Candle(timestamp=r.timestamp.to_pydatetime(),open=r.open,high=r.high,
        low=r.low,close=r.close,volume=r.volume,index=i) for i,r in enumerate(frame.itertuples(index=False))]
    pos = next(i for i,c in enumerate(candles) if c.timestamp.isoformat()+"Z"==target["timestamp"])
    cfg = profile["feature_pipeline"]
    k, maximum = int(cfg["swing_window"]), int(cfg["smc_max_window"])
    window = candles[max(0,pos+1-maximum):pos+1]
    bull,bear = find_live_rejection_blocks(window,k)
    checked = dict(fvg=find_active_fvg(window),ob=find_active_order_block(window,k),
                   rb_bull=bull,rb_bear=bear)
    verify_zones(target["zones"],checked)
    zones = []
    for key in ("fvg","ob","rb_bull"):
        z=checked[key]
        first=first_seen(data["bars"],key,target["zones"][key],target["timestamp"])
        feature_name={"fvg":"fvg","ob":"order_block","rb_bull":"rejection_bull"}[key]
        score=target["values"][feature_name+"_distance"]
        canonical=signed_atr_distance(target["close"],z.high,target["engine_atr"],favorable_sign=1)
        if not math.isclose(score,canonical,abs_tol=1e-4):
            raise ValueError("Saved distance/zone disagreement")
        zones.append(dict(kind=key,name=LABELS[key],low=z.low,high=z.high,
            bullish=z.bullish,origin=candle_record(candles[z.formed_at_index]),
            first_recorded_availability=first,present=target["values"][feature_name+"_present"],
            saved_distance_score=score))
    history=[dict(candle_open_utc=b["timestamp"],known_at_utc=b["observed_at"],
                  zones=b["zones"]) for b in data["bars"]
             if "2026-08-16T20:00:00Z"<=b["timestamp"]<=target["timestamp"]]
    e=dict(case="H113",original=h,entry_snapshot=target,zones=zones,
        bearish_rejection_present=target["values"]["rejection_bear_present"],
        context_candles=[candle_record(candles[i]) for i in (125,131,132,133,134,135,136,140)],
        recorded_zone_selection_history=history,minute_timing=minute["timing"],
        minute_outcome=minute["replay"],input_and_producer_hashes=pins,
        historical_observations="Verbatim saved chart zones and recorded feature states",
        current_canonical_check="Entry-only SMC finders agree with saved zones; not historical engine parity",
        admission=dict(sequence_check=False,basis="Matches original identity-only bounded corpus admission",
                       clock=corpus.clock.clock_id,identity=corpus.identity),
        saved_swing_window=k,saved_smc_max_window=maximum,
        historical_labels_unchanged=True,economic_claims_allowed=False)
    for p,digest in pins.items():
        if frozen.sha(Path(p)) != digest:
            raise ValueError("Concurrent source drift: "+p)
    return e


def documents(e):
    rows = [f"| {z['name']} | {z['low']:,.2f}–{z['high']:,.2f} | {z['origin']['open_utc']} | "
            f"{z['first_recorded_availability']['known_at_utc']} | {z['saved_distance_score']:.6f} |"
            for z in e["zones"]]
    candle_rows = [f"| {c['open_utc']} | {c['close_utc']} | {c['open']:,.2f} | {c['high']:,.2f} | "
                   f"{c['low']:,.2f} | {c['close']:,.2f} |" for c in e["context_candles"]]
    parts = [
("Scope and identity",
"H113 only: ACCUMULATION-FVG-WICK-001, BTCUSDT Binance spot H4. Signal candle 18 August 2026 "
"08:00–12:00 UTC; long activation at its 12:00 close, 64,351.19. Frozen reference stop "
"64,008.66128571429, TP1 64,693.718714285715, TP2 65,036.24742857143. This is a hypothetical "
"all-bar equation selection; the recorded CRT state remains RANGE with action NONE. It is not an executed CRT trade."),
("Why this row matched",
"At the entry close: AMD ACCUMULATION, fvg_present=1, lower_wick_ratio=0.35305532813072205. "
"The frozen equation requires 0.2772085964679718 < lower_wick_ratio <= 0.44798438251018524. "
"Order-block presence and rejection-block presence are context; neither is a requirement of this equation."),
("Investigation chronology",
"1. The frozen H4 walk recorded TP1_BE_STOP, +0.75R gross. Its production branch makes one state transition per bar; "
"the 12:00–16:00 H4 bar spans both targets, without separately processing both target transitions.\n\n"
"2. M15 narrowed both target touches to 14:15–14:30 UTC, but could not order competing touches.\n\n"
"3. Same-venue M5 narrowed TP1 to 14:20–14:25 and TP2 to 14:25–14:30. The TP1 M5 candle's low "
"was below the future raised stop, leaving its ordering unresolved.\n\n"
"4. Official Binance M1 archive for 18 August was downloaded and SHA-256 checked against its official checksum. "
"All 1,440 minutes are contiguous; UTC microsecond timestamps are decoded explicitly. Canonical aggregation "
"exactly reproduces 48 M5, 16 M15 and one H4 candle for 12:00–16:00, including volume and the frozen H4 target bucket.\n\n"
"5. M1 establishes TP1 during 14:24–14:25, then TP2 during 14:29–14:30 UTC. From the TP1 minute through "
"the TP2 minute the lowest low is 64,684.05, above the canonical raised stop 64,522.45435714286. "
"The initial stop was not touched before TP1. Exact seconds remain unknown.\n\n"
"6. A separately identified current-code canonical M1 walk closes TP1_TP2 at +1.5R gross with 50% at each target. "
"Original H4 labels, account table, totals and win rates remain unchanged. This is not live-fill evidence or historical engine parity."),
("FVG formation and availability",
"The bullish FVG uses three H4 candles: 17 August 08:00–12:00, 12:00–16:00 (middle/origin index 135), "
"and 16:00–20:00 UTC. The first candle high is 63,781.69 and the third candle low is 63,979.30. "
"The gap becomes knowable at 20:00 on 17 August, after the third candle closes. It is selected and unfilled "
"at H113's entry close. A newer FVG [64,227.27, 64,266.00] temporarily replaced it in the saved "
"17 August 20:00 candle snapshot; after that newer gap was filled, the older surviving gap was selected again. "
"Presence means an active gap exists; it does not mean the entry candle touched it."),
("Order-block formation and availability",
"The order-block origin is the bearish 16 August 20:00–17 August 00:00 UTC candle: open 63,108.80, "
"high 63,140.00, low 62,716.00, close 62,900.00. The zone uses its full low-to-high range. "
"The first saved bullish OB appears on the 17 August 00:00–04:00 candle, known at 04:00. "
"That candle closes at 63,429.21 above the previously confirmed swing high 63,175.00. "
"The code looks for the nearest prior opposite-colour candle and excludes the confirming break candle "
"from subsequent mitigation checks. Later break events can reuse this same origin; its origin time is not its confirmation time."),
("Rejection-block formation and availability",
"The bullish rejection block is the lower wick of that same origin candle: [62,716.00, 62,900.00]. "
"The saved swing half-window k=2 requires two H4 candles to the right before publication: the "
"17 August 00:00 and 04:00 candles. It first appears at the 04:00–08:00 candle close, 08:00 UTC. "
"It remains live at entry. The entry snapshot records no live bearish rejection block. "
"A rejection block is a wick zone, not an order rejection and not a rejection pattern on the entry candle itself."),
("What these zones mean for H113",
"All three selected bullish zones lie below the entry candle low, 64,087.98. The entry candle did not revisit "
"any of them. The future H4 12:00–16:00 low is 64,027.85, still above the FVG top 63,979.30. "
"The initial stop is also above that FVG. Thus this example supports only the observation that an existing "
"bullish FVG and deeper bullish context were present; it does not demonstrate an FVG/OB/rejection retest entry. "
"Distance scores are signed ATR-normalized tanh values, not prices or win probabilities. "
"Entry-bar pin_lower, hammer and rejection_intensity_lower are all 0 in the recorded schema."),
("Evidence boundaries",
"Saved chart zones are observation overlays, not recorded execution decisions; presence/distance values are "
"independently stored in feature_states.jsonl and match this entry snapshot. The current canonical SMC "
"finders agree with the saved zone ranges and origins for this row only. Their source hashes are recorded. "
"The bounded corpus uses the original identity-only admission and Binance UTC clock; the earlier M1 parent "
"reconstruction used full sequence checks. No production feature, configuration, execution or old performance result was changed."),
("Continuing investigation — row-only handoff",
"Completed: timing order, same-venue reconstruction, entry-close schema, exact zone ranges, origin versus "
"availability times, and whether this candle retested those zones.\n\n"
"Open: whether these context conditions explain any performance across other examples is untested. "
"Actual costs and executable fills are unverified. Before any aggregate revision, define a consistent finer-cadence "
"measurement policy and apply it to the whole selected set, retaining original labels beside revised evidence. "
"Do not use H113 alone to retune the equation or infer a win rate. Continue from these evidence files without "
"overwriting the archive or silently recomputing the old portfolio. No background monitoring has been started."),
]
    links = [
        ("Timing report","../artifacts/2026-10-20_h113-intrabar-evidence.html"),
        ("Full timing evidence","../../results/research/h113_intrabar_20261020/evidence.json"),
        ("This row's zone evidence","../../results/research/h113_intrabar_20261020/zone_context.json"),
        ("Minute window","../../results/research/h113_intrabar_20261020/minute_window.csv"),
        ("Original account table","../artifacts/2026-10-20_equation-trade-account-table.html"),
        ("Frozen equation","../../results/research/accumulation_long_equation_check_20261020/contract.json"),
        ("FVG authority","../../src/features/smc/fvg.py"),
        ("Order-block authority","../../src/features/smc/order_block.py"),
        ("Rejection authority","../../src/features/smc/rejection.py"),
        ("Chart overlay provenance","../../tools/btc_chart/render_btc.py")]
    note="# H113 investigation and continuation record\n\nAll dates below are UTC. Historical results remain frozen.\n\n"
    note+="## Entry-close zone snapshot\n\n| Zone | Range USDT | Origin candle opens UTC | First recorded availability UTC | Distance score |\n|---|---|---|---|---|\n"+"\n".join(rows)+"\n\n"
    note+="\n\n".join("## "+title+"\n\n"+text for title,text in parts)
    note+="\n\n## Relevant H4 candles\n\n| Candle opens UTC | Candle closes UTC | Open | High | Low | Close |\n|---|---|---|---|---|---|\n"+"\n".join(candle_rows)
    note+="\n\n## Source trail\n\n"+"\n".join(f"- [{label}]({path})" for label,path in links)+"\n"
    headers=["Zone","Range USDT","Origin candle opens UTC","First available UTC","Distance score"]
    def table(lines,heads):
        return "<table><tr>"+"".join("<th>"+escape(x)+"</th>" for x in heads)+"</tr>"+"".join(
            "<tr>"+"".join("<td>"+escape(v.strip())+"</td>" for v in line.strip("|").split("|"))+"</tr>"
            for line in lines)+"</table>"
    html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>H113 · investigation record</title><style>body{font:16px system-ui;max-width:1150px;margin:32px auto;padding:0 24px;color:#17212b}h1{font-size:26px}h2{font-size:20px;margin-top:28px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}p{line-height:1.6}.intro{padding:16px;background:#eaf7ef}details{border-bottom:1px solid #ddd;padding:16px 0}summary{cursor:pointer;font-weight:650}.scroll{overflow-x:auto}</style><h1>H113 · investigation and continuation</h1><p class="intro">One row only · Binance BTCUSDT H4 · 18 August 2026, 08:00–12:00 UTC. TP1 then TP2 resolved using M1. Original H4 outcomes and totals remain unchanged.</p><h2>Zones known at the 12:00 entry close</h2><div class="scroll">'+table(rows,headers)+'</div><p>No bearish rejection block. These are pre-existing context zones; the entry candle did not touch them.</p>'
    for i,(title,text) in enumerate(parts):
        html+=f'<details{" open" if i in (0,1,9) else ""}><summary>{escape(title)}</summary>'+''.join('<p>'+escape(p)+'</p>' for p in text.split("\n\n"))+'</details>'
    html+='<details><summary>Relevant H4 candles</summary><div class="scroll">'+table(candle_rows,["Candle opens UTC","Candle closes UTC","Open","High","Low","Close"])+'</div></details><h2>Source trail</h2><ul>'
    for label,path in links:
        pagepath=path.replace("../artifacts/","") if path.startswith("../artifacts/") else path
        html+=f'<li><a href="{escape(pagepath)}">{escape(label)}</a></li>'
    html+='</ul><p><a href="../analysis/2026-10-20_h113-investigation.md">Persistent investigation record</a></p></html>'
    return note,html


def main():
    e=build()
    note,html=documents(e)
    (OUT/"zone_context.json").write_text(json.dumps(e,indent=2)+"\n",encoding="utf-8")
    NOTE.write_text(note,encoding="utf-8")
    PAGE.write_text(html,encoding="utf-8")
    print(json.dumps(dict(case=e["case"],zones=e["zones"],note=str(NOTE),page=str(PAGE)),indent=2))


if __name__=="__main__":
    main()
