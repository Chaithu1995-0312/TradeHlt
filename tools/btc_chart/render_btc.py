"""Fill tools/xau_chart/xau_template.html with btc_features.json -> btc_bar_features.html.

One template for both pages: the gold-specific wording is swapped here, and every phrase must be
found (fail closed), so an edit to the XAU template that removes one stops this build instead of
publishing gold text on the BTC page.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
TEMPLATE = HERE.parents[0] / "xau_chart" / "xau_template.html"


# Run views embed their own recorded inputs. No local fetch or trading calculations.
ROOT = HERE.parents[1]


def script_json(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")


def number(value):
    import math
    if value is None or value == "":
        return None
    parsed = float(value)
    return parsed if math.isfinite(parsed) else None


def stamp(value):
    """Join already-canonical UTC bar labels at their recorded second precision."""
    return str(value).replace(" ", "T")[:19]



def load_overlays(result_path, result):
    """Observation overlays from existing helpers, bound to this study's inputs."""
    import importlib.util
    import pandas as pd
    import hashlib
    from features.smc.rejection import find_live_rejection_blocks
    from config_layer.crt_engine_v2 import Candle
    from data_ingestion.corpus_store import load as corpus_load
    from research.resample import resample, _emit

    def helper(name, path):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    profile_path = result_path.parent / "source_profile.json"
    if hashlib.sha256(profile_path.read_bytes()).hexdigest() != result["config"]["source_profile_sha256"]:
        raise ValueError("Overlay profile differs from the recorded research configuration")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    section = lambda name: profile[name]
    zones = helper("btc_run_zones", ROOT / "tools/xau_chart/smc_zone_prices.py")
    amd = helper("btc_run_amd", HERE / "amd_btc.py")
    # These are private helper instances, never the runtime configuration singleton.
    zones.get_prod_section = section
    def rejection_rows(window, k):
        bull, bear = find_live_rejection_blocks(window, k)
        return tuple(None if z is None else (z.low, z.high, z.formed_at_index) for z in (bear, bull))
    zones._rejection_blocks = rejection_rows
    amd.get_prod_section = section
    raw_corpus = corpus_load(result["corpus_provenance"]["corpus_path"], "BTCUSDT", "H4",
                             sequence_check=result["corpus_provenance"]["sequence_checked"])
    if raw_corpus.sha256 != result["corpus_sha256"]:
        raise ValueError("Overlay H4 corpus differs from the sealed run")
    raw = raw_corpus.frame(parse_dates=["timestamp"]).reset_index(drop=True)
    zone_rows, k, max_window = zones.zone_prices(raw)

    m15_path = ROOT / "data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv"
    m15_corpus = corpus_load(m15_path, "BTCUSDT", "M15")
    if m15_corpus.clock is None or m15_corpus.clock.clock_id != raw_corpus.clock.clock_id:
        raise ValueError("AMD overlay and run require the same reviewed clock")
    start = pd.Timestamp(result["start"]).tz_localize(None)
    end = pd.Timestamp(result["end_exclusive"]).tz_localize(None)
    # Preserve the existing AMD helper's 14 completed-day ATR and 8 M15-bar probe.
    chunks = []
    for chunk in pd.read_csv(m15_corpus.path, parse_dates=["timestamp"], chunksize=100000):
        keep = chunk[(chunk.timestamp >= start-pd.Timedelta(days=20)) &
                     (chunk.timestamp < end)]
        if not keep.empty:
            chunks.append(keep)
    m15 = pd.concat(chunks, ignore_index=True)
    expected = pd.date_range(start-pd.Timedelta(days=20),
                             end-pd.Timedelta(minutes=15), freq="15min")
    if list(m15.timestamp) != list(expected):
        raise ValueError("AMD overlay requires complete M15 bars including its daily ATR context")
    print("Overlay M15", m15_corpus.path, "rows", len(m15),
          "sha256", m15_corpus.sha256, flush=True)
    children = [Candle(timestamp=r.timestamp.to_pydatetime(), open=float(r.open),
        high=float(r.high), low=float(r.low), close=float(r.close),
        volume=float(r.volume), index=i) for i,r in enumerate(m15.itertuples(index=False))]
    rebuilt = resample(children, "H4")
    # The canonical streaming resampler intentionally leaves its tail unflushed.
    # Here the final 16 genuine M15 bars prove a complete closed H4 interval.
    tail_start = end-pd.Timedelta(hours=4)
    tail = [c for c in children if c.timestamp >= tail_start]
    if len(tail) != 16 or pd.Timestamp(tail[-1].timestamp)+pd.Timedelta(minutes=15) != end:
        raise ValueError("Final H4 overlay interval is incomplete")
    rebuilt.append(_emit(tail, tail_start.to_pydatetime(), len(rebuilt)))
    rebuilt_by_time = {stamp(c.timestamp):c for c in rebuilt}
    for row in raw.itertuples(index=False):
        if row.timestamp < start:
            continue
        child = rebuilt_by_time[stamp(row.timestamp)]
        if any(float(getattr(row, key)) != float(getattr(child, key))
               for key in ("open", "high", "low", "close")):
            raise ValueError("M15 AMD candle ancestry does not match the H4 run")
    m15["utc"] = m15.timestamp
    amd_states, _, _, asia_end = amd.run(m15)
    state_at = {stamp(t):s for t,s in zip(m15.timestamp,amd_states)}
    output = {}
    for i,row in enumerate(raw.itertuples(index=False)):
        if row.timestamp < start:
            continue
        last_child = row.timestamp+pd.Timedelta(hours=4)-pd.Timedelta(minutes=15)
        output[stamp(row.timestamp)] = dict(amd=state_at[stamp(last_child)],
            observed_at=(row.timestamp+pd.Timedelta(hours=4)).isoformat()+"Z",
            zones={key:None if z is None else list(z) for key,z in zone_rows[i].items()})
    return dict(by_time=output, provenance=dict(
        kind="Observation overlays; not recorded engine inputs or decisions",
        amd_basis="Existing BTC C2 helper on M15; H4 shading shows state at H4 close",
        amd_m15_path=str(m15_corpus.path), amd_m15_sha256=m15_corpus.sha256,
        amd_m15_rows=len(m15), amd_asia_end_utc=asia_end,
        h4_ohlc_matches=len(output), zone_basis="H4; same bounded corpus and saved run feature_pipeline config",
        swing_window=k, smc_max_window=max_window,
        rejection_blocks="Canonical features.smc.rejection (FM-124..127); not an engine trade rejection",
        source_profile=str(profile_path)))


def setup_analysis(bars, trace, events):
    """Observed transitions only: no reconstructed setup math or trade levels."""
    from collections import defaultdict
    import re
    by_time = {stamp(r["timestamp"]): r for r in trace}
    event_at = defaultdict(list)
    for event in events:
        event_at[stamp(event["timestamp"])].append(event)
    output, active, last_range = [], None, None
    structural = {"SWEEP", "SHADOW", "SHADOW_PENDING", "DISPLACEMENT", "EXPANSION", "RETEST"}
    for bar in bars:
        row = by_time[stamp(bar["timestamp"])]
        transitions = row.get("engine.transitions", [])
        if not transitions and bar["before"] != bar["state"]:
            transitions = [{"from": bar["before"], "to": bar["state"],
                            "reason": bar.get("reason") or bar["action"]}]
        if active is None and bar["before"] in structural and not transitions:
            active = dict(number="S"+str(len(output)+1), stages=[], partial_history=True,
                          outcome="In progress", reason="", reference=None, guard_stop=None)
            output.append(active)
        for transition in transitions:
            before, after = transition["from"], transition["to"]
            if active is None and after in structural:
                active = dict(number="S"+str(len(output)+1), stages=[], partial_history=before!="RANGE",
                              outcome="In progress", reason="", reference=None, guard_stop=None)
                output.append(active)
                if before == "RANGE" and last_range is not None:
                    active["stages"].append(dict(state="RANGE", label="Range observed",
                        timestamp=last_range["timestamp"], observed_at=last_range["observed_at"],
                        price=last_range["close"], amd=last_range["amd"],
                        reason="Last recorded RANGE candle; marker uses its close, not a reconstructed formation price"))
            if active is None:
                continue
            reason = transition.get("reason") or bar.get("reason") or bar["action"]
            terminal = after in ("RANGE", "EXECUTION", "RESOLUTION", "EXPIRED")
            if terminal:
                candidates = event_at[stamp(bar["timestamp"])]
                rejected = next((e for e in candidates if e["event"]=="TRADE_BUILD_REJECTED"), None)
                opened = next((e for e in candidates if e["event"]=="TRADE_OPENED"), None)
                if after == "EXPIRED":
                    active["outcome"] = "Expired"
                elif opened or after == "EXECUTION":
                    active["outcome"] = "Approved"
                elif rejected:
                    active["outcome"] = "Entry rejected"
                    reason = (rejected.get("metadata") or {}).get("build_reason") or rejected.get("reason") or reason
                else:
                    active["outcome"] = "Canceled"
                active["reason"] = reason
                match = re.search(r"\bstop=([0-9]+(?:\.[0-9]+)?)", reason)
                if match:
                    active["guard_stop"] = float(match.group(1))
                    active["guard_stop_basis"] = "Read from recorded reset reason; source rounds to 5 decimals"
            label = active["outcome"] if terminal else after.title()
            active["stages"].append(dict(state=after, label=label, timestamp=bar["timestamp"],
                observed_at=bar["observed_at"], price=bar["close"], amd=bar["amd"], reason=reason))
            if after == "SWEEP":
                operands = {o["name"]:o.get("runtime_value") for g in row.get("engine_gates", [])
                            for o in g.get("operands", [])}
                if operands.get("h_ref") is not None and operands.get("l_ref") is not None:
                    active["reference"] = dict(high=operands["h_ref"], low=operands["l_ref"],
                                              known_at=bar["timestamp"])
            active["timestamp"] = bar["timestamp"]
            if terminal:
                active = None
        if active is not None and not active["stages"]:
            active["stages"].append(dict(state=bar["state"], label="Existing "+bar["state"],
                timestamp=bar["timestamp"], observed_at=bar["observed_at"], price=bar["close"],
                amd=bar["amd"], reason="Setup began before visible transition history"))
            active["timestamp"] = bar["timestamp"]
        if bar["state"] == "RANGE":
            last_range = bar
    return output


def hypothetical_reference(bars, corpus_sha256):
    """Read frozen historical labels verbatim; join AMD from existing chart bars."""
    import csv
    import hashlib
    from collections import Counter
    folder = ROOT/"results/research/cpu_lifecycle_alignment_btcusdt_h4_20261019_v2"
    path, report_path = folder/"all_bar_reference.csv", folder/"report.json"
    pins = {path:"e2ce91406a30a70ead00b8f224f575c808407ce46a580d284b3c32b1fced34ed",
            report_path:"17ae34e594df046e3cd66ce96f3e2d4645d4b5c538a0742b8be6526d36b71d83"}
    for file, expected in pins.items():
        if hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError("Historical hypothetical reference changed: "+str(file))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report["basis"]["corpus_sha256"] != corpus_sha256:
        raise ValueError("Hypothetical reference corpus differs from chart")
    lookup = {stamp(b["timestamp"]):(i,b) for i,b in enumerate(bars)}
    rows, seen = [], set()
    with path.open(encoding="utf-8",newline="") as stream:
        for n, raw in enumerate(csv.DictReader(stream),1):
            key = stamp(raw["timestamp"])
            if key not in lookup:
                raise ValueError("Hypothetical entry outside displayed run")
            i, bar = lookup[key]
            direction = raw["direction"]
            pair = (key,direction)
            if pair in seen or direction not in ("long","short"):
                raise ValueError("Duplicate/invalid hypothetical direction")
            seen.add(pair)
            if i+report["basis"]["walk"]["horizon"] >= len(bars):
                raise ValueError("Hypothetical reference lacks its full forward horizon")
            entry, sl, tp1, tp2 = [number(raw[k]) for k in ("entry","sl","tp1","tp2")]
            if entry != bar["close"] or any(v is None for v in (sl,tp1,tp2)):
                raise ValueError("Hypothetical reference does not match entry candle")
            duration = int(raw["duration_candles"])
            if duration < 1 or duration > report["basis"]["walk"]["horizon"]:
                raise ValueError("Invalid saved hypothetical duration")
            rows.append(dict(number="H"+str(n), timestamp=bar["timestamp"], direction=direction,
                entry=entry, sl=sl, tp1=tp1, tp2=tp2, outcome=raw["outcome"],
                gross_r=number(raw["y_R_gross"]), duration=duration,
                end_timestamp=bars[i+duration]["timestamp"], amd=bar["amd"],
                known_at=bar["observed_at"], cost_r=None, net_r=None,
                raw=raw))
    counts = Counter(r["outcome"] for r in rows)
    expected = report["cohorts"]["all_bar_reference"]
    if len(rows) != expected["rows"] or dict(counts) != expected["outcomes"]:
        raise ValueError("Hypothetical outcomes differ from their saved report")
    return dict(rows=rows, provenance=dict(csv=str(path), csv_sha256=pins[path],
        report=str(report_path), report_sha256=pins[report_path], basis=report["basis"],
        interpretation="Historical all-bar barrier counterfactual; no CRT entry/structural filters; overlapping labels, not a portfolio",
        amd_basis="Read verbatim from this chart bar at entry-candle close",
        economic_claims_allowed=False, costs=None, net_results=None))


def load_run(result_path, manifest_key, label, overlays=None):
    import csv
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from governance.run_identity import read_crt_consumer_artifacts

    result = json.loads(result_path.read_text(encoding="utf-8"))
    if overlays is None:
        overlays = load_overlays(result_path, result)
    manifest_path = Path(result[manifest_key])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest["instrument"] != "BTCUSDT" or manifest["timeframe"] != "H4"
            or manifest["corpus"]["ssot"]["timestamp_clock"] != "UTC"
            or manifest["corpus"]["ssot"]["corpus_sha256"] != result["corpus_sha256"]):
        raise ValueError("Run identity differs from its recorded H4 study")
    evidence = read_crt_consumer_artifacts(manifest, root=ROOT,
        run_id=manifest["run_id"], corpus_sha=result["corpus_sha256"])
    if evidence["identity_evidence"] != "BOUND_VERIFIED":
        raise ValueError("Run view requires verified recorded artifact bindings")
    events = [json.loads(line) for line in evidence["contents"]["events"].decode("utf-8").splitlines()]
    trace = [json.loads(line) for line in evidence["contents"]["construction_trace"].decode("utf-8").splitlines()]
    features = [json.loads(line) for line in (result_path.parent/"feature_states.jsonl").read_text(encoding="utf-8").splitlines()]
    with (result_path.parent/"enriched_features.csv").open(encoding="utf-8",newline="") as stream:
        enriched = {stamp(row["timestamp"]): row for row in csv.DictReader(stream)}
    states = {stamp(row["timestamp"]): row for row in trace}
    from features.smc._geometry import signed_atr_distance
    import math
    feature_names = {"ob": "order_block", "fvg": "fvg", "brk": "breaker",
                     "mit": "mitigation_block", "rb_bear": "rejection_bear", "rb_bull": "rejection_bull"}
    bars = []
    for feature in features:
        key = stamp(feature["timestamp"])
        row, state = enriched[key], states[key]
        for kind, name in feature_names.items():
            zone = overlays["by_time"][key]["zones"][kind]
            present = float(feature["supplied_features"][name+"_present"])
            if present != float(zone is not None):
                raise ValueError("Zone presence differs from recorded feature: "+name+" at "+key)
            bullish = kind == "rb_bull" if kind.startswith("rb_") else bool(zone[2]) if zone else False
            distance = 0.0 if zone is None else signed_atr_distance(
                float(row["close"]), zone[1] if bullish else zone[0], float(row["atr_14_raw"]),
                favorable_sign=1 if bullish else -1)
            if not math.isclose(distance, float(feature["supplied_features"][name+"_distance"]), abs_tol=1e-4):
                raise ValueError("Zone distance differs from recorded feature: "+name+" at "+key)
        bars.append(dict(timestamp=key+"Z", **{name:number(row[name]) for name in ("open","high","low","close","volume")},
            values=feature["supplied_features"], labels=feature["feature_states"],
            before=state["engine_state_before"], state=state["engine_state_after"],
            action=state["engine_action"], reason=state["engine_reason"],
            handover_id=state["construction.handover_id"],
            engine_atr=state.get("engine.live_context",{}).get("live_atr"), **overlays["by_time"][key]))
    if len(bars) != result["evaluated_bars"] or len({b["timestamp"] for b in bars}) != len(bars):
        raise ValueError("Run feature/state rows must cover its full evaluation window")
    trades = []
    if evidence["contents"].get("trades_csv"):
        import io
        trades = list(csv.DictReader(io.StringIO(evidence["contents"]["trades_csv"].decode("utf-8"))))
    profile = json.loads((result_path.parent/"source_profile.json").read_text(encoding="utf-8"))
    setup = profile["setup"]
    return dict(id=manifest["run_id"], label=label+" · "+manifest["run_id"],
        symbol=manifest["instrument"], timeframe="H4", route=label,
        subtitle=result["start"]+" → "+result["end_exclusive"]+" (exclusive) · UTC",
        corpus_sha256=result["corpus_sha256"], window_bars=len(bars), bars=bars,
        features=list(features[0]["supplied_features"]), events=events, trades=trades,
        manifest=str(manifest_path), overlay_provenance=overlays["provenance"],
        entry_semantics=setup["entry_semantics"], retest_stop_guard=setup["retest_stop_guard"],
        study_status=result["status"], replay_refusal=result.get("replay_refusal"),
        setups=setup_analysis(bars,trace,events), hypothetical=hypothetical_reference(bars,result["corpus_sha256"]),
        economic_claims_allowed=False)


def run_document(run):
    # HTML/JS only interprets recorded numbers and states; no indicators or price levels are derived.
    template = r"""<!doctype html><html><head><meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
<style>body{font:13px system-ui;color:#111;margin:0;padding:12px 0 25px;background:white}
.bar{border-top:1px solid #111;border-bottom:1px solid #ddd;padding:10px 0;display:flex;gap:16px;flex-wrap:wrap;align-items:center}
small,.note{color:#666}select{background:white;color:#111;border:1px solid #111;padding:6px;font:12px monospace}
#price{height:440px}#price-wrap{position:relative;height:440px}#overlay{position:absolute;inset:0;pointer-events:none;z-index:2}input[type=checkbox]{accent-color:#111}.bar label{font:12px monospace}#feature-chart{height:180px}table{border-collapse:collapse;width:100%;font:11px monospace}td,th{padding:7px;border-bottom:1px solid #ddd;text-align:left;white-space:nowrap}th{position:sticky;top:0;background:#111;color:white}
.scroll{overflow:auto;max-height:500px;border:1px solid #ddd;margin:10px 0 22px}h2{font-size:14px;margin-top:26px}pre{white-space:pre-wrap;font:11px/1.5 monospace;padding:12px;background:#f7f7f7;overflow-wrap:anywhere}
#bar-readout{font:12px monospace}.facts{display:flex;gap:24px;flex-wrap:wrap;margin:8px 0 18px;font:12px monospace}.facts span{color:#666}
</style></head><body>
<div class="facts" id="facts"></div>
<div class="bar"><b>H4</b><span id="bar-readout"></span></div>

<div class="bar"><b>D1 AMD states</b><label><input type="checkbox" id="amd-show" checked> Show</label><span id="amd-legend"></span></div>
<p class="note">M = Manipulation · E = Distribution early · C = Distribution confirmed · T2 = Direct expansion · unshaded = Accumulation or unavailable (see readout). M15 day-state observed at each H4 close; chart overlay only.</p>
<div class="bar"><b>SMC zones on price · H4</b><span id="zone-controls"></span><label><input type="checkbox" id="zones-all" checked> All</label>
<select id="zone-scope" aria-label="Zone history"><option value="history">All history</option><option value="active">Active at selected bar</option></select></div>
<p class="note" id="zone-readout"></p>
<p class="note">Order block, FVG, breaker and mitigation use the existing canonical SMC producers and saved run settings. Rejection ↑ / ↓ use the canonical confirmed swing-wick producer (FM-124..127). Overlays become visible on the bar that knows them, at its close; they do not change engine decisions.</p>
<div class="bar"><b>Trade price guides</b>
<label><input type="checkbox" id="formation-show" checked> Formation trace</label>
<label><input type="checkbox" id="trades-show" checked> Trades · T#</label>
<label><input type="checkbox" id="rejected-show" checked> Rejected candidates · R#</label>
<label>Focus <select id="trade-focus" aria-label="Trade number"></select></label></div>
<p class="note" id="guide-note"></p><p class="note">Dotted numbered links trace recorded setup stages, not the market price between them. Brown marks the structural SL anchor. Choose a number in Focus to see the full formation.</p>
<div class="bar"><b>Recorded setups · S#</b><label><input type="checkbox" id="setup-show" checked> Show path</label><select id="setup-focus" aria-label="Recorded setup"></select></div>
<div class="bar"><b>Hypothetical reference · H#</b><label><input type="checkbox" id="hyp-show" checked> Show saved levels</label><select id="hyp-amd" aria-label="Hypothetical AMD"><option value="ACCUMULATION">Accumulation</option><option value="all">All AMD states</option><option value="DIRECT_EXPANSION">Direct expansion</option><option value="MANIPULATION">Manipulation</option><option value="DIST_EARLY">Distribution early</option><option value="DIST_CONFIRMED">Distribution confirmed</option><option value="unavailable">AMD unavailable</option></select><select id="hyp-side" aria-label="Hypothetical direction"><option value="long">Long</option><option value="short">Short</option></select><select id="hyp-focus" aria-label="Hypothetical label"></select><button id="hyp-at-bar">Use selected candle</button></div>
<p class="note">S# = recorded setup, including cancellations; dotted points use observed candle closes, not reconstructed setup prices. H# = historical all-bar barrier reference, not an engine trade. AMD is read from this chart at the entry candle's close. H# outcomes use future bars and must not be used as entry signals.</p>
<div id="price-wrap"><div id="price"></div><canvas id="overlay" aria-hidden="true"></canvas></div><p class="note" id="chart-note">Recorded H4 candles. Blue marks a founded RETEST; red marks an execution rejection.</p>
<div class="bar"><b>Feature pane · H4</b><select id="feature-select" aria-label="Feature"></select><span id="feature-value"></span></div>
<div id="feature-chart"></div>
<p class="note">Feature inputs are the selected run's recorded canonical values. The optional H# layer is a separately labeled historical hindsight reference.</p>
<h2>Recorded setup · AMD at each transition</h2><div id="setup-detail"></div>
<h2>Hypothetical reference · saved CPU barrier walk</h2><p id="hyp-cohort-note" class="note"></p><div id="hyp-detail"></div><details open><summary>Matching hypothetical labels · select H# to inspect</summary><div id="hyp-cohort"></div></details>
<p class="note">652 overlapping labels: long and short at 326 candle closes, each with a full 40-bar forward horizon. Historical settings: candle extreme + 0.2 ATR, TP1 = 1R, TP2 = 2R, 50% partial and halfway runner trail. Dotted H# guides extend from entry through the saved ending candle; Initial SL is not the later runner stop. Exit fill price is absent from this CSV and is not drawn. TP1_BE_STOP is the producer's outcome name, not a claim of a zero-R blended result. This reference predates the aligned CRT structural-exit walk; it does not apply CRT entry or structural-exit filters. Costs and net outcomes are unknown; these labels are not a portfolio or a profitability claim.</p>
<details><summary>AMD × direction · saved outcome counts</summary><div id="amd-analysis"></div><p class="note">AMD unavailable is kept separate from accumulation. Counts describe overlapping historical labels; they do not establish a profitable AMD rule.</p></details>
<h2>Trade formation · recorded candles</h2><div id="formation-detail"></div>
<h2>Entry, SL and TP · actual engine decisions</h2><div id="trade-note"></div><div id="trades"></div><div id="decisions"></div>
<h2>States and features · every evaluation bar</h2>
<div class="scroll"><table><thead><tr><th>UTC bar</th><th>Open</th><th>High</th><th>Low</th><th>Close</th><th>State before</th><th>State after</th><th>Action</th><th id="selected-feature-head">Feature</th></tr></thead><tbody id="bars"></tbody></table></div>
<h2>Declared feature labels on selected bar</h2><pre id="labels"></pre>
<details><summary>Recorded events and provenance</summary><pre id="provenance"></pre></details>
<script type="application/json" id="recorded-run">__RUN__</script>
<script>
const RUN=JSON.parse(document.getElementById('recorded-run').textContent);
const $=id=>document.getElementById(id), escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>n==null?'—':typeof n==='number'?Number.isInteger(n)?String(n):n.toFixed(5).replace(/0+$/,'').replace(/\.$/,''):String(n);
const table=(rows,keys)=>rows.length?'<div class="scroll"><table><thead><tr>'+keys.map(k=>'<th>'+escape(k)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+keys.map(k=>'<td>'+escape(fmt(row[k]))+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'';
$('facts').innerHTML=[['Run',RUN.id],['Route',RUN.route],['Evaluation bars',RUN.bars.length],['Timeframe','H4'],['Clock','UTC'],['Entry',RUN.entry_semantics==='approval_bar_close'?'Confirmation close':'Legacy RETEST close'],['Stop guard',RUN.retest_stop_guard?'On':'Off'],['Replay',RUN.replay_refusal?'Refused: no source setups':'Completed']].map(([k,v])=>'<div><span>'+escape(k)+' </span>'+escape(v)+'</div>').join('');
$('feature-select').innerHTML=RUN.features.map(f=>'<option>'+escape(f)+'</option>').join('');
$('feature-select').value=RUN.features.includes('rsi_14')?'rsi_14':RUN.features[0];
const rejections=RUN.events.filter(e=>e.event==='TRADE_BUILD_REJECTED').map((e,i)=>({number:'R'+(i+1),timestamp:e.timestamp,decision:'Rejected',entry:e.metadata.entry,SL:e.metadata.computed_sl,TP1:'Not calculated',TP2:'Not calculated',reason:e.metadata.build_reason}));
$('trade-note').textContent=RUN.trades.length?RUN.trades.length+' recorded trade rows.':'No trade opened. '+(RUN.replay_refusal?'Replay was refused before walking: '+RUN.replay_refusal: 'Rejected candidate prices below are not executed orders.');
$('trades').innerHTML=table(RUN.trades,RUN.trades.length?Object.keys(RUN.trades[0]):[]);
$('decisions').innerHTML=table(rejections,['number','timestamp','decision','entry','SL','TP1','TP2','reason']);
$('provenance').textContent=JSON.stringify({run_id:RUN.id,route:RUN.route,entry_semantics:RUN.entry_semantics,retest_stop_guard:RUN.retest_stop_guard,study_status:RUN.study_status,replay_refusal:RUN.replay_refusal,manifest:RUN.manifest,corpus_sha256:RUN.corpus_sha256,overlay_provenance:RUN.overlay_provenance,hypothetical_provenance:RUN.hypothetical?.provenance,economic_claims_allowed:false,events:RUN.events},null,2);
let selected=RUN.bars[RUN.bars.length-1], price=null, featureChart=null, featureSeries=null;

const AMD={MANIPULATION:['M','#b91c1c'],DIST_EARLY:['E','#d7a317'],DIST_CONFIRMED:['C','#278443'],DIRECT_EXPANSION:['T2','#376bba']};
const ZONES=[['ob','Order block','#e53935'],['fvg','FVG','#2463eb'],['brk','Breaker','#f59e0b'],['mit','Mitigation','#00897b'],['rb_bear','Rejection ↓','#8e24aa'],['rb_bull','Rejection ↑','#c04fd6']];
$('amd-legend').innerHTML=Object.entries(AMD).map(([name,[tag,color]])=>'<span style="color:'+color+';margin-right:12px">'+tag+' '+escape(name.replaceAll('_',' '))+'</span>').join('');
$('zone-controls').innerHTML=ZONES.map(([key,label,color])=>'<label style="color:'+color+';margin-right:12px"><input type="checkbox" id="zone-'+key+'" checked> '+label+'</label>').join('');
let candleSeries=null,engineMarkers=[];

const tradeGuides=[];
let tradeNumber=0,rejectedNumber=0,founding=null;
for(const event of RUN.events){
 const meta=event.metadata||{};
 if(event.event==='RESET')founding=null;
 if(event.event==='BEGIN_SOFT_CONF')founding=meta.construction_handover||null;
 const formation=formationFor((meta.construction_handover||founding)?.payload?.locked,event);
 if(event.event==='TRADE_OPENED'){
  tradeGuides.push({number:'T'+(++tradeNumber),kind:'trade',timestamp:event.timestamp,
   direction:event.direction||'',trade_id:meta.id,event,formation,
   levels:[['Entry',event.price,'#1d4ed8'],['SL',meta.sl,'#b91c1c'],['TP1',meta.tp1,'#15803d'],['TP2',meta.tp2,'#047857']],
   reason:'Recorded opened trade'});
 }else if(event.event==='TRADE_BUILD_REJECTED'){
  tradeGuides.push({number:'R'+(++rejectedNumber),kind:'rejected',timestamp:event.timestamp,event,formation,
   levels:[['Entry',meta.entry,'#1d4ed8'],['SL',meta.computed_sl,'#b91c1c']],
   reason:meta.build_reason});
 }
}
$('trade-focus').innerHTML='<option value="all">All</option>'+tradeGuides.map(g=>'<option value="'+g.number+'">'+g.number+' · '+(g.kind==='trade'?'Trade':'Rejected')+' · '+escape(g.timestamp)+'</option>').join('');
$('trade-focus').value='all';
$('guide-note').textContent=tradeNumber+' opened trades · '+rejectedNumber+' rejected candidates. T = executed trade; R = rejected candidate. Dotted price guides start at the decision bar; their screen length is for readability, not holding duration. Blue = Entry, red = SL, green = TP. Missing TP values are never drawn.';

function formationFor(locked,event){
 if(!locked)return null;
 const stages=[];
 const add=(name,timestamp,value,note='')=>{if(timestamp&&Number.isFinite(Number(value))&&value!=null)stages.push({name,timestamp,value,note});};
 const barAt=ts=>RUN.bars.find(b=>Date.parse(b.timestamp)===Date.parse(ts));
 add('Range',locked.range?.formed_at,locked.range?.equilibrium,'Recorded range H '+fmt(locked.range?.h_ref)+' / L '+fmt(locked.range?.l_ref));
 add('Sweep',locked.sweep?.candle?.timestamp,locked.sweep?.price);
 add('Displacement',locked.displacement?.timestamp,locked.displacement?.close);
 add('Expansion',locked.expansion_entry_timestamp,barAt(locked.expansion_entry_timestamp)?.close);
 add('Retest',locked.retest?.timestamp,locked.retest?.close,'Candidate entry comes from this close');
 add(event.event==='TRADE_BUILD_REJECTED'?'Rejected':'Trade opened',event.timestamp,barAt(event.timestamp)?.close);
 const candle=locked.selectors?.sl_anchor==='sweep_extreme'?locked.sweep?.candle:locked.displacement;
 const anchor=candle?{timestamp:candle.timestamp,value:locked.direction==='LONG'?candle.low:candle.high,
  name:locked.selectors?.sl_anchor==='sweep_extreme'?'Sweep extreme':'Displacement '+(locked.direction==='LONG'?'low':'high')}:null;
 return {stages,anchor,range:locked.range,buffer:locked.config?.sl_atr_buffer,
  atr:barAt(event.timestamp)?.engine_atr};
}
function showFormationDetails(){
 const focus=$('trade-focus').value,rows=[];
 for(const guide of tradeGuides){
  if(focus!=='all'&&focus!==guide.number)continue;
  if(!$(guide.kind==='trade'?'trades-show':'rejected-show').checked)continue;
  if(!guide.formation){rows.push({number:guide.number,stage:'Formation unavailable',UTC:guide.timestamp,price:null,note:'No recorded typed handover'});continue;}
  guide.formation.stages.forEach((stage,i)=>rows.push({number:guide.number+'.'+(i+1),stage:stage.name,UTC:stage.timestamp,price:stage.value,note:stage.note}));
  if(guide.formation.anchor)rows.push({number:guide.number,stage:'SL anchor: '+guide.formation.anchor.name,
   UTC:guide.formation.anchor.timestamp,price:guide.formation.anchor.value,
   note:'Buffer '+fmt(guide.formation.buffer)+' × recorded decision-bar ATR '+fmt(guide.formation.atr)});
 }
 $('formation-detail').innerHTML=table(rows,['number','stage','UTC','price','note']);
}
function drawFormation(ctx,guide,width,height){
 if(!$('formation-show').checked||!guide.formation)return;
 const formation=guide.formation;
 const point=stage=>({x:price.timeScale().timeToCoordinate(epoch(stage.timestamp)),y:candleSeries.priceToCoordinate(Number(stage.value))});
 const stages=formation.stages.map(stage=>({...stage,...point(stage)})).filter(s=>s.x!=null&&s.y!=null);
 const last=price.timeScale().timeToCoordinate(epoch(guide.timestamp));
 ctx.globalAlpha=.85;ctx.strokeStyle='#475569';ctx.lineWidth=1.5;ctx.setLineDash([2,4]);ctx.beginPath();
 stages.forEach((stage,i)=>{if(i===0)ctx.moveTo(stage.x,stage.y);else ctx.lineTo(stage.x,stage.y);});ctx.stroke();
 const first=formation.range&&price.timeScale().timeToCoordinate(epoch(formation.range.formed_at));
 if(first!=null&&last!=null)for(const [name,value] of [['Range H',formation.range.h_ref],['Range L',formation.range.l_ref]]){
  const y=candleSeries.priceToCoordinate(value);if(y==null)continue;
  ctx.strokeStyle='#64748b';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(first,y);ctx.lineTo(last,y);ctx.stroke();
  ctx.font='10px monospace';ctx.fillStyle='#475569';ctx.fillText(guide.number+' '+name+' '+fmt(value),Math.max(4,first+4),y-4);
 }
 stages.forEach((stage,i)=>{
  if(stage.x<0||stage.x>width-12)return;
  const labelY=32+(i%3)*18;
  ctx.strokeStyle='#475569';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(stage.x,stage.y);ctx.lineTo(stage.x,labelY+5);ctx.stroke();
  ctx.setLineDash([]);ctx.fillStyle='#334155';ctx.beginPath();ctx.arc(stage.x,stage.y,3,0,Math.PI*2);ctx.fill();
  const text=guide.number+'.'+(i+1)+' '+stage.name;ctx.font='bold 11px monospace';ctx.lineWidth=3;ctx.strokeStyle='#fff';ctx.strokeText(text,stage.x+4,labelY);ctx.fillText(text,stage.x+4,labelY);ctx.setLineDash([2,4]);
 });
 if(formation.anchor&&last!=null){
  const anchor=point(formation.anchor),sl=guide.levels.find(([name])=>name==='SL')?.[1];
  if(anchor.x!=null&&anchor.y!=null&&sl!=null){
   const stopY=candleSeries.priceToCoordinate(Number(sl));
   ctx.strokeStyle='#92400e';ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(anchor.x,anchor.y);ctx.lineTo(last,anchor.y);if(stopY!=null)ctx.lineTo(last,stopY);ctx.stroke();
   ctx.font='bold 11px monospace';ctx.fillStyle='#92400e';ctx.lineWidth=3;ctx.strokeStyle='#fff';
   const text=guide.number+' SL anchor: '+formation.anchor.name+' '+fmt(formation.anchor.value);
   ctx.strokeText(text,Math.max(4,anchor.x+4),Math.min(height-40,anchor.y+26));ctx.fillText(text,Math.max(4,anchor.x+4),Math.min(height-40,anchor.y+26));
  }
 }
 ctx.setLineDash([]);ctx.globalAlpha=1;
}

function drawTradeGuides(ctx,width,height){
 showFormationDetails();
 const focus=$('trade-focus').value;
 tradeGuides.forEach(guide=>{
  if(focus!=='all'&&focus!==guide.number)return;
  if(!$(guide.kind==='trade'?'trades-show':'rejected-show').checked)return;
  drawFormation(ctx,guide,width,height);
  const start=price.timeScale().timeToCoordinate(epoch(guide.timestamp));
  if(start==null||start<0||start>width-30)return;
  const end=Math.min(width-12,start+180);
  let lastLabelY=8;
  const levels=guide.levels.map(([name,value,color])=>({name,value,color,y:value==null||value===''?null:candleSeries.priceToCoordinate(Number(value))})).filter(l=>l.value!==null&&l.value!==undefined&&l.value!==''&&Number.isFinite(Number(l.value))&&l.y!=null&&l.y>=20&&l.y<=height-32).sort((a,b)=>a.y-b.y);
  levels.forEach(level=>{level.labelY=Math.max(level.y-5,lastLabelY+14);lastLabelY=level.labelY;});
  const overflow=Math.max(0,lastLabelY-(height-40));
  levels.forEach(({name,value,color,y,labelY})=>{
   if(value===null||value===undefined||value===''||!Number.isFinite(Number(value)))return;
   ctx.globalAlpha=1;ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.setLineDash([2,4]);
   ctx.beginPath();ctx.moveTo(start,y);ctx.lineTo(end,y);ctx.stroke();ctx.setLineDash([]);
   const label=guide.number+(guide.kind==='rejected'?' Rejected':'')+' '+name+' '+fmt(Number(value));
   const textY=labelY-overflow;
   ctx.font='bold 11px monospace';ctx.lineWidth=3;ctx.strokeStyle='#fff';ctx.strokeText(label,start+4,textY);
   ctx.fillStyle=color;ctx.fillText(label,start+4,textY);
  });
 });
}


const setups=RUN.setups||[], hypotheses=RUN.hypothetical?.rows||[];
const amdName=value=>value||'Unavailable';
const setupPick=()=>setups.find(s=>s.number===$('setup-focus').value);
const hypPick=()=>hypotheses.find(h=>h.number===$('hyp-focus').value);
$('setup-focus').innerHTML=setups.map(s=>'<option value="'+escape(s.number)+'">'+escape(s.number+' · '+s.outcome+' · '+s.timestamp)+'</option>').join('');
const preferred=setups.find(s=>s.guard_stop!=null)||setups.filter(s=>s.outcome==='Canceled').sort((a,b)=>b.stages.length-a.stages.length)[0]||setups[0];
if(preferred)$('setup-focus').value=preferred.number;
$('hyp-side').value='long';$('hyp-amd').value='ACCUMULATION';
function setupDetails(){
 const s=setupPick();
 $('setup-detail').innerHTML=s?'<p>'+escape(s.number+' · '+s.outcome+(s.partial_history?' · Partial history':'')+' · '+s.reason)+'</p>'+table(s.stages.map((p,i)=>({stage:s.number+'.'+(i+1)+' '+p.label,'UTC candle':p.timestamp,'Known at close':p.observed_at,'Observed close':p.price,AMD:amdName(p.amd),reason:p.reason})),['stage','UTC candle','Known at close','Observed close','AMD','reason']):'<p>No recorded setup transitions in this view.</p>';
}
function hypothesisDetails(){
 const h=hypPick();
 $('hyp-detail').innerHTML=h?'<p>'+escape(h.number+' · HYPOTHETICAL · '+h.direction+' · '+h.timestamp+' · AMD '+amdName(h.amd)+' known at '+h.known_at)+'</p>'+table([{'Entry':h.entry,'Initial SL':h.sl,TP1:h.tp1,TP2:h.tp2,'Saved outcome':h.outcome,'Gross R':h.gross_r,'Future bars':h.duration,'Ending candle':h.end_timestamp,'Costs / net':'Unknown'}],['Entry','Initial SL','TP1','TP2','Saved outcome','Gross R','Future bars','Ending candle','Costs / net']):'<p>No full-horizon hypothetical label at this candle.</p>';
}
function matchingHypotheses(){
 const amd=$('hyp-amd').value;
 return hypotheses.filter(h=>h.direction===$('hyp-side').value&&(amd==='all'||(amd==='unavailable'?h.amd==null:h.amd===amd)));
}
function refreshHypMarkers(){
 if(!candleSeries)return;
 const markers=$('hyp-show').checked?matchingHypotheses().map(h=>({time:epoch(h.timestamp),position:h.direction==='long'?'belowBar':'aboveBar',color:'#0f766e',shape:h.direction==='long'?'arrowUp':'arrowDown',text:h.number+' Hyp '+h.direction})):[];
 candleSeries.setMarkers([...engineMarkers,...markers].sort((a,b)=>a.time-b.time));
}
function rebuildHypotheses(timestamp){
 const rows=matchingHypotheses();
 $('hyp-cohort-note').textContent=rows.length+' hypothetical '+$('hyp-side').value+' labels · AMD '+($('hyp-amd').value==='all'?'all states':$('hyp-amd').value)+' · Entry markers show this cohort; dotted levels show the selected H#. No strategy trades are created.';
 $('hyp-cohort').innerHTML='<div class="scroll"><table><thead><tr>'+['H#','UTC entry candle','Known at close','Direction','AMD','Entry','Initial SL','TP1','TP2','Saved outcome','Gross R'].map(k=>'<th>'+escape(k)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(h=>'<tr><td><button data-hyp="'+escape(h.number)+'">'+escape(h.number)+'</button></td>'+[h.timestamp,h.known_at,h.direction,amdName(h.amd),h.entry,h.sl,h.tp1,h.tp2,h.outcome,h.gross_r].map(v=>'<td>'+escape(fmt(v))+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 refreshHypMarkers();
 $('hyp-focus').innerHTML=rows.map(h=>'<option value="'+escape(h.number)+'">'+escape(h.number+' · '+h.timestamp+' · '+amdName(h.amd)+' · '+h.outcome)+'</option>').join('');
 const h=rows.find(h=>epoch(h.timestamp)===epoch(timestamp))||rows[0];
 $('hyp-focus').value=h?h.number:'';hypothesisDetails();
}
function zoomAnalysis(start,end){
 if(!price)return;
 const a=RUN.bars.findIndex(b=>epoch(b.timestamp)===epoch(start)),b=RUN.bars.findIndex(b=>epoch(b.timestamp)===epoch(end));
 if(a>=0&&b>=0)price.timeScale().setVisibleLogicalRange({from:Math.max(0,a-4),to:Math.min(RUN.bars.length-1,b+6)});
}
function focusSetup(){
 const s=setupPick();setupDetails();
 if(s){zoomAnalysis(s.stages[0].timestamp,s.timestamp);const row=RUN.bars.find(b=>epoch(b.timestamp)===epoch(s.timestamp));if(row)readout(row);}
 scheduleOverlays();
}
function focusHypothesis(){
 const h=hypPick();hypothesisDetails();
 if(h){zoomAnalysis(h.timestamp,h.end_timestamp);const row=RUN.bars.find(b=>b.timestamp===h.timestamp);if(row)readout(row);}
 scheduleOverlays();
}
function drawAnalysis(ctx,width,height){
 const line=(number,name,value,start,end,color,labelY=null)=>{
  const y=candleSeries.priceToCoordinate(value);if(y==null||y<20||y>height-32||start==null||end==null)return;
  if(end<0||start>width)return;
  ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=1.2;ctx.setLineDash([2,4]);ctx.beginPath();ctx.moveTo(Math.max(0,start),y);ctx.lineTo(Math.min(width,end),y);ctx.stroke();
  ctx.font='11px monospace';ctx.fillText(number+' '+name+' '+fmt(value),Math.max(4,start+4),labelY??y-5);
 };
 const s=setupPick();
 if($('setup-show').checked&&s){
  const points=s.stages.map((p,i)=>({...p,i,x:price.timeScale().timeToCoordinate(epoch(p.timestamp)),y:candleSeries.priceToCoordinate(p.price)})).filter(p=>p.x!=null&&p.y!=null);
  ctx.strokeStyle='#7c3aed';ctx.fillStyle='#7c3aed';ctx.lineWidth=1.5;ctx.setLineDash([2,4]);ctx.beginPath();
  points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.stroke();
  points.forEach(p=>{if(p.x<0||p.x>width)return;ctx.setLineDash([]);ctx.beginPath();ctx.arc(p.x,p.y,3,0,Math.PI*2);ctx.fill();ctx.font='11px monospace';ctx.fillText(s.number+'.'+(p.i+1)+' '+p.label+' · '+amdName(p.amd),p.x+4,48+(p.i%3)*18);});
  const x=price.timeScale().timeToCoordinate(epoch(s.timestamp));
  if(s.guard_stop!=null)line(s.number,'Cancellation guard (recorded)',s.guard_stop,x,x==null?null:x+130,'#92400e');
  if(s.reference){
   const a=price.timeScale().timeToCoordinate(epoch(s.reference.known_at));
   line(s.number,'Sweep reference H',s.reference.high,a,x,'#64748b');
   line(s.number,'Sweep reference L',s.reference.low,a,x,'#64748b');
  }
 }
 const h=hypPick();
 if($('hyp-show').checked&&h){
  const a=price.timeScale().timeToCoordinate(epoch(h.timestamp)),b=price.timeScale().timeToCoordinate(epoch(h.end_timestamp));
  const levels=[['Hyp Entry','entry','#2563eb'],['Hyp Initial SL','sl','#b91c1c'],['Hyp TP1','tp1','#15803d'],['Hyp TP2','tp2','#047857']].map(([name,key,color])=>({name,value:h[key],color,y:candleSeries.priceToCoordinate(h[key])})).filter(l=>l.y!=null).sort((a,b)=>a.y-b.y);
  let last=20;for(const l of levels){l.labelY=Math.max(l.y-5,last+14);last=l.labelY;}
  const overflow=Math.max(0,last-(height-48));
  for(const l of levels)line(h.number,l.name,l.value,a,b,l.color,l.labelY-overflow);
  if(a!=null&&a>=0&&a<width){ctx.fillStyle='#0f766e';ctx.fillText(h.number+' HYPOTHETICAL '+h.direction,a+4,height-42);}
 }
 ctx.setLineDash([]);ctx.globalAlpha=1;
}
$('setup-focus').addEventListener('change',focusSetup);
$('setup-show').addEventListener('change',scheduleOverlays);
$('hyp-focus').addEventListener('change',focusHypothesis);
$('hyp-show').addEventListener('change',()=>{refreshHypMarkers();scheduleOverlays();});
for(const id of ['hyp-side','hyp-amd'])$(id).addEventListener('change',()=>{const h=hypPick();rebuildHypotheses(h?.timestamp);focusHypothesis();});
$('hyp-cohort').addEventListener('click',event=>{const number=event.target?.dataset?.hyp;if(matchingHypotheses().some(h=>h.number===number)){$('hyp-focus').value=number;focusHypothesis();}});
$('hyp-at-bar').addEventListener('click',()=>{
 const h=matchingHypotheses().find(h=>h.timestamp===selected.timestamp);
 if(h){$('hyp-focus').value=h.number;focusHypothesis();}
 else $('hyp-detail').innerHTML='<p>No saved label in the selected cohort at this candle; check AMD/direction or the final 40-candle horizon.</p>';
});
const grouped=new Map();
for(const h of hypotheses){const key=amdName(h.amd)+'|'+h.direction;
 if(!grouped.has(key))grouped.set(key,{AMD:amdName(h.amd),Direction:h.direction,Labels:0,STOPPED:0,TP1_BE_STOP:0,TP1_TP2:0,TIMEOUT:0});
 const row=grouped.get(key);row.Labels++;row[h.outcome]++;
}
$('amd-analysis').innerHTML=table([...grouped.values()],['AMD','Direction','Labels','STOPPED','TP1_BE_STOP','TP1_TP2','TIMEOUT']);

function zoneKey(z){return JSON.stringify(z);}
function zoneReadout(){
 $('zone-readout').textContent=selected.timestamp+' · known at '+selected.observed_at+' · D1 AMD '+(selected.amd||'Unavailable')+' · '+ZONES.filter(([k])=>$('zone-'+k).checked).map(([key,label])=>{const z=selected.zones[key];return label+' '+(z?fmt(z[0])+'–'+fmt(z[1]):'none');}).join(' · ');
}
function drawOverlays(){
 zoneReadout();
 if(!price||!candleSeries)return;
 const canvas=$('overlay'),holder=$('price-wrap'),ctx=canvas.getContext('2d'),ratio=window.devicePixelRatio||1;
 canvas.width=holder.clientWidth*ratio;canvas.height=holder.clientHeight*ratio;canvas.style.width=holder.clientWidth+'px';canvas.style.height=holder.clientHeight+'px';ctx.scale(ratio,ratio);
 const w=holder.clientWidth,h=holder.clientHeight,selectedIndex=RUN.bars.indexOf(selected);
 const x=RUN.bars.map(b=>price.timeScale().timeToCoordinate(epoch(b.timestamp)));
 const step=x.length>1&&x[0]!=null&&x[1]!=null?x[1]-x[0]:8;
 ctx.save();ctx.beginPath();ctx.rect(0,0,price.timeScale().width(),Math.max(0,h-28));ctx.clip();
 const active=$('zone-scope').value==='active';
 RUN.bars.forEach((bar,i)=>{
  if(x[i]==null)return;
  const left=x[i]-step/2;
  if(left>w||left+step<0)return;
  const state=AMD[bar.amd];
  if($('amd-show').checked&&state){ctx.globalAlpha=.12;ctx.fillStyle=state[1];ctx.fillRect(left,0,step,h);ctx.globalAlpha=1;
   if(i===0||RUN.bars[i-1].amd!==bar.amd){ctx.fillStyle=state[1];ctx.font='bold 11px monospace';ctx.fillText(state[0],left+3,15);}}
  ZONES.forEach(([key,label,color])=>{
   if(!$('zone-'+key).checked)return;
   const z=bar.zones[key];
   if(!z||(active&&(i>selectedIndex||zoneKey(z)!==zoneKey(selected.zones[key]))))return;
   const a=candleSeries.priceToCoordinate(z[0]),b=candleSeries.priceToCoordinate(z[1]);if(a==null||b==null)return;
   const top=Math.min(a,b),height=Math.max(1,Math.abs(a-b));ctx.fillStyle=color;ctx.globalAlpha=.13;ctx.fillRect(left,top,step,height);
   ctx.globalAlpha=.8;ctx.strokeStyle=color;ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(left,a);ctx.lineTo(left+step,a);ctx.moveTo(left,b);ctx.lineTo(left+step,b);ctx.stroke();ctx.globalAlpha=1;
  });
 });drawTradeGuides(ctx,price.timeScale().width(),h);drawAnalysis(ctx,price.timeScale().width(),h);ctx.restore();
}
let overlayPending=false;
function scheduleOverlays(){if(overlayPending)return;overlayPending=true;requestAnimationFrame(()=>{overlayPending=false;drawOverlays();});}
for(const [key] of ZONES)$('zone-'+key).addEventListener('change',()=>{$('zones-all').checked=ZONES.every(([k])=>$('zone-'+k).checked);scheduleOverlays();});
$('zones-all').addEventListener('change',()=>{for(const [key] of ZONES)$('zone-'+key).checked=$('zones-all').checked;scheduleOverlays();});
$('amd-show').addEventListener('change',scheduleOverlays);$('zone-scope').addEventListener('change',scheduleOverlays);
$('trades-show').addEventListener('change',scheduleOverlays);$('rejected-show').addEventListener('change',scheduleOverlays);
function focusTrade(){const guide=tradeGuides.find(g=>g.number===$('trade-focus').value);if(guide&&price){const i=RUN.bars.findIndex(b=>epoch(b.timestamp)===epoch(guide.timestamp));const first=guide.formation?.stages[0]?.timestamp;const start=first?RUN.bars.findIndex(b=>epoch(b.timestamp)===epoch(first)):i;if(i>=0){readout(RUN.bars[i]);price.timeScale().setVisibleLogicalRange({from:Math.max(0,(start>=0?start:i)-4),to:Math.min(RUN.bars.length-1,i+12)});}}showFormationDetails();scheduleOverlays();}
$('trade-focus').addEventListener('change',focusTrade);
$('formation-show').addEventListener('change',scheduleOverlays);

function readout(row){selected=row;$('bar-readout').textContent=row.timestamp+'  O '+fmt(row.open)+'  H '+fmt(row.high)+'  L '+fmt(row.low)+'  C '+fmt(row.close)+'  '+row.state;
$('feature-value').textContent=fmt(row.values[$('feature-select').value]);$('labels').textContent=JSON.stringify(row.labels,null,2);scheduleOverlays();}
const epoch=timestamp=>Date.parse(timestamp)/1000;
function refreshFeature(){const key=$('feature-select').value;$('selected-feature-head').textContent=key;
$('bars').innerHTML=RUN.bars.map(b=>'<tr>'+[b.timestamp,b.open,b.high,b.low,b.close,b.before,b.state,b.action,b.values[key]].map(v=>'<td>'+escape(fmt(v))+'</td>').join('')+'</tr>').join('');
if(featureSeries)featureSeries.setData(RUN.bars.filter(b=>Number.isFinite(b.values[key])).map(b=>({time:epoch(b.timestamp),value:b.values[key]})));
readout(selected);}
if(typeof LightweightCharts!=='undefined'){
const opts={autoSize:true,layout:{background:{type:'solid',color:'#fff'},textColor:'#111',fontFamily:'monospace',fontSize:11},grid:{vertLines:{color:'#f1f1f1'},horzLines:{color:'#f1f1f1'}},timeScale:{timeVisible:true,secondsVisible:false},rightPriceScale:{borderColor:'#ddd'}};
price=LightweightCharts.createChart($('price'),opts);
const candles=price.addCandlestickSeries({upColor:'#16a34a',downColor:'#dc2626',borderVisible:false,wickUpColor:'#16a34a',wickDownColor:'#dc2626'});
candleSeries=candles;
candles.setData(RUN.bars.map(b=>({time:epoch(b.timestamp),open:b.open,high:b.high,low:b.low,close:b.close})));
const volume=price.addHistogramSeries({priceScaleId:'volume',priceFormat:{type:'volume'}});
price.priceScale('volume').applyOptions({scaleMargins:{top:.84,bottom:0}});
volume.setData(RUN.bars.map(b=>({time:epoch(b.timestamp),value:b.volume,color:b.close>=b.open?'#b7dcc3':'#e6b5b5'})));
engineMarkers=RUN.events.filter(e=>['BEGIN_SOFT_CONF','TRADE_BUILD_REJECTED','TRADE_OPENED'].includes(e.event)).map(e=>{const guide=tradeGuides.find(g=>g.event===e);return {time:epoch(e.timestamp),position:e.event==='TRADE_BUILD_REJECTED'?'aboveBar':'belowBar',color:e.event==='TRADE_BUILD_REJECTED'?'#b91c1c':'#376bba',shape:'circle',text:guide?guide.number+' '+(guide.kind==='rejected'?'Rejected':guide.direction):'RETEST'};});refreshHypMarkers();
featureChart=LightweightCharts.createChart($('feature-chart'),opts);featureSeries=featureChart.addLineSeries({color:'#111',lineWidth:1,priceLineVisible:false});
let syncing=false;for(const [a,b] of [[price,featureChart],[featureChart,price]])a.timeScale().subscribeVisibleLogicalRangeChange(range=>{if(!range||syncing)return;syncing=true;b.timeScale().setVisibleLogicalRange(range);syncing=false;});
price.subscribeCrosshairMove(event=>{const row=RUN.bars.find(b=>epoch(b.timestamp)===event.time);if(row)readout(row);});
price.timeScale().subscribeVisibleLogicalRangeChange(scheduleOverlays);
new ResizeObserver(scheduleOverlays).observe($('price-wrap'));
$('price-wrap').addEventListener('wheel',scheduleOverlays,{passive:true});$('price-wrap').addEventListener('pointerup',scheduleOverlays);
refreshFeature();price.timeScale().fitContent();featureChart.timeScale().fitContent();scheduleOverlays();
}else{$('chart-note').textContent='Chart library unavailable. The selected run’s recorded states, features and decisions remain available below.';refreshFeature();}
$('feature-select').addEventListener('change',refreshFeature);
showFormationDetails();setupDetails();rebuildHypotheses(preferred?.timestamp);focusSetup();
if(tradeGuides.length===1){$('trade-focus').value=tradeGuides[0].number;focusTrade();}
</script></body></html>"""
    return template.replace("__RUN__", script_json(run))


def frame_document(content, run_id, hide_header=False, prefix="btc"):
    # Isolate each chart's globals and event handlers; swapping destroys the old view.
    style="<style>body{margin:0!important;padding:0!important}.wrap{max-width:none!important}header{display:none!important}</style>" if hide_header else ""
    monitor=r"""<script>(()=>{const send=()=>parent.postMessage({type:'btc-run-height',run:__ID__,height:document.documentElement.scrollHeight},'*');new ResizeObserver(send).observe(document.body);addEventListener('load',send);setTimeout(send,500);})();</script>"""
    return content+style+monitor.replace("btc-run-height",prefix+"-run-height").replace("__ID__",script_json(run_id))


def selector_document(snapshot_html, snapshot_meta, studies=None):
    import re
    from html import unescape
    snapshot_id="snapshot:BTCUSD:M15:"+snapshot_meta["generated_utc"]
    source_note = re.search(r'<p class="sub">(.*?)</p>',snapshot_html,re.S)
    snapshot_subtitle = (unescape(source_note.group(1)) if source_note else
                         snapshot_meta["raw_first"]+" → "+snapshot_meta["raw_last"]+" · UTC")
    runs=[dict(id=snapshot_id,label="Snapshot · BTCUSD M15 · "+snapshot_meta["generated_utc"],
        symbol="BTCUSD",route="MT5 snapshot · hindsight studies",
        subtitle=snapshot_subtitle,
        document=frame_document(snapshot_html,snapshot_id,hide_header=True))]
    if studies is None:
        research = ROOT/"results/research"
        studies=sorted([*research.glob("mode_c_btcusdt_h4_*/result.json"),
                        *research.glob("h4_confirmation_close_*/result.json")])
    seen={snapshot_id}
    for path in studies:
        result=json.loads(Path(path).read_text(encoding="utf-8"))
        status = result.get("status")
        if status not in ("MIGRATED_H4_REPLAY_COMPLETED", "MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE"):
            continue
        if result.get("source_drift"):
            raise ValueError("Run view refuses a study with source drift")
        refused = status == "MIGRATED_H4_REPLAY_REFUSED_EMPTY_SOURCE"
        if refused and (result.get("replay_manifest") is not None or result.get("typed_foundings") != 0
                        or result.get("trades") is not None or not result.get("replay_refusal")):
            raise ValueError("Empty-source refusal must not claim an executed replay")
        overlays = load_overlays(Path(path), result)
        selected = [("source_manifest","Strict construction source")]
        if not refused:
            selected.append(("replay_manifest","Mode C replay"))
        for key,label in selected:
            run=load_run(Path(path),key,label,overlays=overlays)
            if run["entry_semantics"] == "approval_bar_close":
                run["label"] += " · confirmation close · guard "+("on" if run["retest_stop_guard"] else "off")
            if refused:
                run["label"] += " · replay refused"
                run["route"] += " · replay refused before walking"
            if run["id"] in seen:
                raise ValueError("Duplicate recorded run ID")
            seen.add(run["id"])
            runs.append(dict(id=run["id"],label=run["label"],symbol=run["symbol"],
                route=run["route"],subtitle=run["subtitle"],
                document=frame_document(run_document(run),run["id"])))
    return selector_shell(runs)


def selector_shell(runs, symbol="BTCUSD", prefix="btc", label="Run"):
    html=r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTCUSD Bar Features</title>
<style>body{background:#fff;color:#111;font:14px system-ui;margin:0;padding:24px 16px}.wrap{max-width:1240px;margin:auto}
.heading{display:flex;gap:12px 24px;align-items:center;flex-wrap:wrap}h1{font-size:20px;font-weight:600;margin:0}h1 b{font-family:monospace}
.run-control{display:flex;align-items:center;gap:8px;margin-left:auto;font-size:12px;color:#666}
select{font:12px monospace;background:#fff;color:#111;border:1px solid #111;padding:8px;max-width:min(520px,85vw)}
select:focus-visible{outline:2px solid #111;outline-offset:2px}.sub{font-size:12px;color:#666;line-height:1.6;margin:12px 0 6px}
#run-status{font:11px monospace;margin:0 0 18px;color:#555;overflow-wrap:anywhere}iframe{width:100%;min-height:1000px;border:0;display:block}
@media(max-width:700px){.run-control{margin-left:0;width:100%}select{min-width:0;width:100%}}
</style></head><body><main class="wrap"><header><div class="heading"><h1><b id="instrument">BTCUSD</b> · bar features after warm-up</h1>
<label class="run-control" for="run-select">Run <select id="run-select" aria-label="Run ID"></select></label></div>
<p class="sub" id="run-subtitle"></p><p id="run-status" role="status" aria-live="polite"></p></header>
<iframe id="run-view" title="Selected run details" sandbox="allow-scripts"></iframe>
<noscript>Selecting runs requires JavaScript.</noscript></main>
<script type="application/json" id="available-runs">__RUNS__</script><script>
const RUNS=JSON.parse(document.getElementById('available-runs').textContent);
const selector=document.getElementById('run-select'),frame=document.getElementById('run-view');
for(const run of RUNS){const option=document.createElement('option');option.value=run.id;option.textContent=run.label;selector.append(option);}
let current=null;
function selectRun(id){const run=RUNS.find(item=>item.id===id);if(!run)throw new Error('Unavailable run ID');
current=run.id;selector.value=run.id;document.getElementById('instrument').textContent=run.symbol;
document.getElementById('run-subtitle').textContent=run.subtitle;
document.getElementById('run-status').textContent=run.route+' · '+run.id;
document.title=run.symbol+' Bar Features · '+run.id;frame.style.height='1000px';frame.srcdoc=run.document;
try{localStorage.setItem('btc_selected_run',run.id);}catch(e){}
try{history.replaceState(null,'','#run='+encodeURIComponent(run.id));}catch(e){}}
selector.addEventListener('change',()=>selectRun(selector.value));
addEventListener('message',event=>{const data=event.data;if(event.source!==frame.contentWindow||!data||data.type!=='btc-run-height'||data.run!==current)return;
if(Number.isFinite(data.height)&&data.height>100&&data.height<1000000)frame.style.height=Math.ceil(data.height)+30+'px';});
let initial=RUNS[0].id;try{const requested=new URLSearchParams(location.hash.slice(1)).get('run')||localStorage.getItem('btc_selected_run');if(RUNS.some(run=>run.id===requested))initial=requested;}catch(e){}
selectRun(initial);
</script></body></html>"""
    from html import escape
    html = html.replace("BTCUSD",escape(symbol)).replace("btc_selected_run",prefix+"_selected_run").replace("btc-run-height",prefix+"-run-height")
    html = html.replace(">Run <select",">"+escape(label)+" <select")
    return html.replace("__RUNS__",script_json(runs))


def main() -> int:
    html = TEMPLATE.read_text(encoding="utf-8")
    data = (HERE / "btc_features.json").read_text(encoding="utf-8")
    meta = json.loads(data)["meta"]
    days = meta["raw_first"][:10] + " → " + meta["raw_last"][:10]
    swaps = [  # (old, new) — exact, in order; specific sentences before the global words
        ('<p class="sub">MT5 terminal data from 28 Sep · broker-server time</p>',
         f'<p class="sub">MT5 BTCUSD pool (ICMarkets, on disk) · window {days} · UTC · '
         'gross: costs not measured · 1 lot taken as 1 BTC</p>'),
        ("Cost <span id=\"ocost\"></span> $/oz round trip, from the repo's measured XAUUSD broker calibration "
         "(F-082): half-spread, commission and entry slippage in, half-spread and commission out. Overnight swap "
         "is not charged because it has not been measured. Net per lot = 100 oz.",
         "Cost <span id=\"ocost\"></span>: nothing is charged. BTCUSD CFD spread, commission, slippage and "
         "swap have not been measured, and the XAUUSD calibration is not reused, so every figure is GROSS. "
         "Net per lot assumes 1 lot = 1 BTC (not verified from the terminal)."),
        ("(P0 = 00:00 UTC open, 03:00 server in this window)", "(P0 = 00:00 UTC open; BTC trades every day)"),
        ('<option value="2">≥ $2</option><option value="5">≥ $5</option><option value="10">≥ $10</option>',
         '<option value="100">≥ $100</option><option value="250">≥ $250</option><option value="500">≥ $500</option>'),
        ("Marker times on the chart are server time.", "Marker times on the chart are UTC."),
        ("past PDL/PDH/Asia range that closes back inside",
         f"past PDL/PDH/Asia range (Asia = {meta['amd_asia_utc'].replace('-', '–')} UTC, the live config's "
         "ASIA session) that closes back inside"),
        # a gold-only measured fact; no BTC equivalent has been measured
        ("Over two years 353 of 369 direct-expansion days come from acceptance, mostly price holding outside "
         "the Asia range or the prior day's range for two hours. ", ""),
        ("toISOString().slice(11,16)} server`", "toISOString().slice(11,16)} UTC`"),
        ("<th>bar (server)</th>", "<th>bar (UTC)</th>"),
        ("<th>start (server)</th>", "<th>start (UTC)</th>"),
        ("because gold rose over these two years", "because BTC rose over this pool"),
        ("“1st yr / 2nd yr” are the two halves", "“1st half / 2nd half” are the two halves"),
        ("<th>1st yr</th><th>2nd yr</th>", "<th>1st half</th><th>2nd half</th>"),
        ("<th>2-yr halves</th>", "<th>full-pool halves</th>"),
        ("entering on these features does not pay after cost.",
         "entering on these features pays only on the long side, about as much as entering long on every bar "
         "(BTC rose over this pool), and no costs are charged here."),
        ("2-year XAUUSD file", "full BTCUSD pool"),
        ("2-year", "full-pool"),
        ("2 years", "full pool (~60 days)"),
        ("these ten days", "this window"),
        ("10 days", "window"),
        ("$/oz", "$/BTC"),
        ("'xau_", "'btc_"),
        ("XAUUSD", "BTCUSD"),
    ]
    for old, new in swaps:
        if old not in html:
            raise SystemExit(f"render_btc: template phrase not found (XAU template changed?): {old[:80]!r}")
        html = html.replace(old, new)
    if "__DATA__" not in html:
        raise SystemExit("render_btc: __DATA__ placeholder missing")
    out = HERE / "btc_bar_features.html"
    # charset first: the published skeleton adds one, but a local copy served without it shows mojibake
    snapshot = '<meta charset="utf-8">\n' + html.replace("__DATA__", data)
    rendered = selector_document(snapshot, meta)
    out.write_text(rendered, encoding="utf-8")
    (ROOT / "BTCUSD Bar Features.html").write_text(rendered, encoding="utf-8")
    print("ok", out, out.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
