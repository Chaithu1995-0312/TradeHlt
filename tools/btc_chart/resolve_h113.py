"""H113 same-venue M1 forensic replay. Never rewrites the frozen H4 study."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import urlopen
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/btc_chart"))
import extract_ranges as frozen
from config_layer.crt_engine_v2 import Candle
from data_ingestion.corpus_store import load
from research.resample import resample
from execution.primitives.multi_tp_walk import multi_tp_walk

OUT = ROOT / "results/research/h113_intrabar_20261020"
PAGE = ROOT / "docs/artifacts/2026-10-20_h113-intrabar-evidence.html"
NAME = "BTCUSDT-1m-2026-08-18.zip"
URL = "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/" + NAME
ARCHIVE_SHA = "6ec5f99eac9926b140a34c47220dc36a801caeeaed3b2b096ed11f1ec7cfca18"
START = datetime(2026, 8, 18, 12)
END = START + timedelta(hours=4)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_archive(payload, checksum):
    digest, name = checksum.decode("ascii").strip().split()
    if name != NAME or digest != ARCHIVE_SHA or hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError("Official archive checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if archive.namelist() != [NAME[:-4] + ".csv"]:
            raise ValueError("Unexpected archive member")
        records = list(csv.reader(io.StringIO(archive.read(archive.namelist()[0]).decode("ascii"))))
    if len(records) != 1440:
        raise ValueError("Expected a complete 1440-minute day")
    result = []
    day = START.replace(hour=0, tzinfo=timezone.utc)
    for i, r in enumerate(records):
        expected = int((day + timedelta(minutes=i)).timestamp()) * 1_000_000
        if len(r) != 12 or int(r[0]) != expected or int(r[6]) != expected + 59_999_999:
            raise ValueError("Invalid microsecond UTC epoch or missing minute")
        o, h, l, c, v = map(float, r[1:6])
        if not all(math.isfinite(x) for x in (o, h, l, c, v)):
            raise ValueError("Nonfinite candle")
        if l > min(o, c) or h < max(o, c) or l > h or v < 0:
            raise ValueError("Invalid OHLCV")
        result.append(Candle(timestamp=(day + timedelta(minutes=i)).replace(tzinfo=None),
                             open=o, high=h, low=l, close=c, volume=v, index=i))
    return result


def archive_candles():
    OUT.mkdir(parents=True, exist_ok=True)
    cache, check = OUT / NAME, OUT / (NAME + ".CHECKSUM")
    payload = cache.read_bytes() if cache.exists() else urlopen(URL, timeout=25).read()
    checksum = check.read_bytes() if check.exists() else urlopen(URL + ".CHECKSUM", timeout=25).read()
    candles = parse_archive(payload, checksum)  # refuse before writing unverified bytes
    if not cache.exists():
        cache.write_bytes(payload)
    if not check.exists():
        check.write_bytes(checksum)
    print(f"Forensic input: {cache}, {len(candles)} rows, UTC microseconds")
    return candles


def compare_parent(children, parent, timeframe):
    aggregated = {c.timestamp: c for c in resample(children, timeframe) if START <= c.timestamp < END}
    if set(aggregated) != set(parent):
        raise ValueError(f"{timeframe} missing parent buckets")
    max_volume_difference = 0.0
    for stamp, c in aggregated.items():
        p = parent[stamp]
        for field in ("open", "high", "low", "close"):
            if float(getattr(c, field)) != float(p[field]):
                raise ValueError(f"{timeframe} parent price mismatch at {stamp}: {field}")
        difference = abs(float(c.volume) - float(p["volume"]))
        max_volume_difference = max(max_volume_difference, difference)
        if difference > 1e-7:
            raise ValueError(f"{timeframe} parent volume mismatch")
    return dict(buckets=len(aggregated), ohlc_exact=True, volume_tolerance=1e-7,
                max_volume_difference=max_volume_difference)


def parents(candles):
    evidence = {}
    for tf in ("M5", "M15", "H4"):
        path = ROOT / f"data/binance/btcusdt_2020_2026/BTCUSDT_{tf}.csv"
        expected_sha = {"M5": "3754d47c6e4096a98721d633cec01489d897fab6ba2722f88abb249d84d8e43d",
                        "M15": "73777a93936cb63da844e029d0ecc0b0a81359749496908c3641f0bea5d8127b",
                        "H4": "ea3ef9af495fd81536f205b5ccd8bf9814c1b005f2ea1dd273bcde84507a61d7"}[tf]
        if sha(path) != expected_sha:
            raise ValueError("Pinned parent changed")
        corpus = load(path, instrument="BTCUSDT", timeframe=tf, sequence_check=True)
        if corpus.sha256 != expected_sha:
            raise ValueError("Consumed parent bytes differ from pin")
        if corpus.clock.clock_id != "binance_utc" or Path(corpus.path).resolve() != path.resolve():
            raise ValueError("Unexpected parent clock or corpus rewrite")
        frame = corpus.frame(parse_dates=["timestamp"])
        print(f"Parent input: {path}, {len(frame)} rows, {corpus.clock.clock_id}")
        subset = frame[(frame.timestamp >= START) & (frame.timestamp < END)]
        parent = {r["timestamp"].to_pydatetime(): r for r in subset.to_dict("records")}
        result = compare_parent(candles, parent, tf)
        result.update(path=str(path), sha256=corpus.sha256, clock_id=corpus.clock.clock_id,
                      dataset_id=corpus.dataset_id, registry_bound=corpus.bound, identity=corpus.identity,
                      sequence_check=True, rows=len(frame))
        evidence[tf] = result
    return evidence


def interval(c):
    return dict(open_utc=c.timestamp.isoformat() + "Z",
                close_utc=(c.timestamp + timedelta(minutes=1)).isoformat() + "Z",
                open=c.open, high=c.high, low=c.low, close=c.close)


def prove_order(future, h, trail):
    first1 = next((i for i, c in enumerate(future) if c.high >= h["tp1"]), None)
    first2 = next((i for i, c in enumerate(future) if c.high >= h["tp2"]), None)
    if first1 is None or first2 is None or first2 <= first1:
        raise ValueError("Target touch order unresolved at M1")
    if any(c.low <= h["sl"] for c in future[:first1 + 1]):
        raise ValueError("Initial SL competition before TP1")
    # Including the entire TP1 minute is conservative: no invented order inside it.
    if any(c.low <= trail for c in future[first1:first2 + 1]):
        raise ValueError("Runner stop competition unresolved at M1")
    return dict(tp1=interval(future[first1]), tp2=interval(future[first2]),
                runner_stop=trail,
                min_low_tp1_through_tp2=min(c.low for c in future[first1:first2 + 1]),
                initial_sl_untouched_before_tp1=True, active_runner_stop_untouched_through_tp2=True,
                exact_tick_times_known=False)


def replay(candles, h, settings):
    if h["known_at"] != START.isoformat() + "Z" or h["direction"] != "long":
        raise ValueError("Unexpected frozen H113 entry")
    future = [c for c in candles if c.timestamp >= START]
    bars = [SimpleNamespace(open=c.open, high=c.high, low=c.low, close=c.close, index=i+1)
            for i, c in enumerate(future)]
    trace = {}
    def capture(frame, event, arg):
        if frame.f_code is multi_tp_walk.__code__ and event == "return":
            trace["trail_level"] = frame.f_locals.get("trail_level")
        return capture
    previous = sys.gettrace()
    try:
        sys.settrace(capture)
        result = multi_tp_walk(h["entry"], h["direction"], h["sl"], h["tp1"], h["tp2"], bars,
            entry_index=0, max_forward=int(settings["horizon"]) * 240,
            **{k: settings[k] for k in ("partial_fraction", "trail_fraction", "tie_break",
                                      "runner_stop_pricing", "timeout_pricing")})
    finally:
        sys.settrace(previous)
    if result.outcome != "TP1_TP2" or trace.get("trail_level") is None:
        raise ValueError("Expected a fully closed canonical replay; no timeout inference permitted")
    return asdict(result), prove_order(future, h, trace["trail_level"])


def render(e):
    t = e["timing"]
    rows = []
    for label, v in (("TP1: half exits", t["tp1"]), ("TP2: remaining half exits", t["tp2"])):
        rows.append(f"<tr><td>{label}</td><td>{escape(v['open_utc'])}</td><td>{escape(v['close_utc'])}</td>"
                    f"<td>{v['low']:,.2f}</td><td>{v['high']:,.2f}</td></tr>")
    parent_rows = "".join(f"<tr><td>{k}</td><td>{v['buckets']}</td><td>Exact</td></tr>"
                          for k, v in e["parents"].items())
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>H113 · Binance minute evidence</title>
<style>body{{font:16px system-ui;margin:32px auto;padding:0 24px;max-width:1050px;color:#17212b}}
h1{{font-size:26px}}table{{border-collapse:collapse;width:100%;margin:22px 0}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #ddd}}
.proof{{padding:18px;background:#eaf7ef;border-left:4px solid #288345}}code{{overflow-wrap:anywhere}}small{{color:#566}}</style>
<h1>H113 · BTCUSDT · same-venue timing evidence</h1>
<p class="proof"><strong>TP1 → TP2 before the active runner stop.</strong> Binance spot M1 candles resolve the competing H4 touches.
This is a separate fixed-level M1 replay; the original H4 result stays archived.</p>
<p>Long activated at <strong>18 August 2026, 12:00 UTC</strong>. Entry {e['original']['entry']:,.2f},
initial SL {e['original']['sl']:,.2f}, TP1 {e['original']['tp1']:,.2f}, TP2 {e['original']['tp2']:,.2f} USDT.</p>
<table><thead><tr><th>Event</th><th>Minute opens UTC</th><th>Minute closes UTC</th><th>Low</th><th>High</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p>At TP1 the canonical walk raises the runner stop to <strong>{t['runner_stop']:,.5f}</strong>.
The lowest minute low from the TP1 minute through the TP2 minute is <strong>{t['min_low_tp1_through_tp2']:,.2f}</strong>,
above that stop. The initial SL was not touched before TP1. Exact seconds within each minute are unknown.</p>
<table><tr><th>Measurement</th><th>Outcome</th><th>Gross R</th></tr>
<tr><td>Original frozen H4 labels</td><td>TP1_BE_STOP</td><td>+0.75R</td></tr>
<tr><td>Separate current-code M1 replay</td><td>{e['replay']['outcome']}</td><td>+{e['replay']['rr_gross']:.2f}R</td></tr></table>
<p>The H4 production walk processes one state transition per candle; a candle reaching both targets
does not resolve both in that step. The minute path gives TP1 and TP2 separate steps.
This is hypothetical touch-exact research, before fees, spread, slippage and funding. No live fill is claimed.</p>
<h2>Parent reconstruction · 12:00–16:00 UTC</h2>
<table><tr><th>Existing same-venue parent</th><th>Buckets checked</th><th>OHLC match</th></tr>{parent_rows}</table>
<p>Complete 1,440-minute archive; official checksum verified. Parent data entered through the corpus authority with sequence checks
and Binance UTC clock. These local files are registry-unbound; this report pins their consumed SHA-256 content identities. Volume tolerance: 0.0000001 BTC.</p>
<p><a href="{URL}">Official Binance archive</a> · <a href="{URL}.CHECKSUM">Official checksum</a> ·
<a href="https://github.com/binance/binance-public-data">Binance timestamp/format documentation</a> ·
<a href="../../results/research/h113_intrabar_20261020/evidence.json">Full evidence and hashes</a> ·
<a href="../../results/research/h113_intrabar_20261020/minute_window.csv">Minute candles</a> ·
<a href="2026-10-20_equation-trade-account-table.html">Original account table</a></p>
<p><small>Raw M1 archive retained as forensic evidence, not silently admitted as a production corpus. Current shared replay source differs
from the historical producer. This is not historical engine parity. Other 22 selected examples are unexamined here;
aggregate outcomes, win rates and cash totals have not been recalculated.</small></p></html>"""


def main():
    protected = [
        ROOT / "BTCUSD Bar Features.html",
        ROOT / "results/research/h4_confirmation_close_20261019/feature_states.jsonl",
        ROOT / "results/research/h4_confirmation_close_20261019/source_profile.json",
        frozen.REFERENCE / "all_bar_reference.csv", frozen.REFERENCE / "report.json",
        ROOT / "docs/artifacts/2026-10-20_equation-trade-account-table.html",
        ROOT / "results/research/accumulation_long_equation_check_20261020/contract.json",
        ROOT / "results/research/accumulation_long_equation_check_20261020/investment_table.csv",
        ROOT / "results/research/accumulation_long_equation_check_20261020/investment_report.json",
    ]
    producers = [Path(__file__), ROOT / "tools/btc_chart/extract_ranges.py",
                 ROOT / "src/execution/primitives/multi_tp_walk.py", ROOT / "src/execution/primitives/stop_policy.py",
                 ROOT / "src/research/resample.py", ROOT / "src/data_ingestion/corpus_store.py",
                 ROOT / "src/data_ingestion/dataset_registry.py",
                 ROOT / "configs/data_provenance/ohlcv_clock_registry.json"]
    before = {str(p): sha(p) for p in protected + producers}
    data, ancestry = frozen.read_inputs()
    h = next(r for r in data["hypothetical"]["rows"] if r["number"] == "H113")
    historical = json.loads((frozen.REFERENCE / "report.json").read_text(encoding="utf-8"))
    candles = archive_candles()
    reconciliation = parents(candles)
    recorded = next(b for b in data["bars"] if b["timestamp"] == START.isoformat() + "Z")
    rebuilt = next(c for c in resample(candles, "H4") if c.timestamp == START)
    if any(float(recorded[k]) != getattr(rebuilt, k) for k in ("open", "high", "low", "close")):
        raise ValueError("Frozen bounded H4 candle differs from M1 reconstruction")
    outcome, timing = replay(candles, h, historical["basis"]["walk"])
    for p in protected + producers:
        if sha(p) != before[str(p)]:
            raise ValueError(f"Concurrent source drift: {p}")
    for v in reconciliation.values():
        if sha(Path(v["path"])) != v["sha256"]:
            raise ValueError("Concurrent parent drift")
    evidence = dict(case="H113", venue="Binance spot", instrument="BTCUSDT", cadence="M1",
        archive_url=URL, archive_sha256=ARCHIVE_SHA, archive_rows=len(candles), original=h,
        original_ancestry=ancestry, historical_walk_hash=historical["basis"]["current_producer_hashes"]["src/research/oracle/multi_tp_walk.py"],
        historical_engine_parity_claimed=False, input_and_producer_hashes=before,
        parents=reconciliation, frozen_h4_target_bucket_ohlc_exact=True, timing=timing, replay=outcome,
        walk_settings=historical["basis"]["walk"], minute_horizon_limit=9600,
        index_basis="entry boundary 12:00 UTC is index 0; minute starting 12:00 is future index 1",
        timestamp_contract="UTC; Binance spot post-2025 microsecond epochs; candle-open labels",
        original_labels_and_aggregates_preserved=True, economic_claims_allowed=False,
        created_utc=datetime.now(timezone.utc).isoformat())
    window = [interval(c) | dict(volume=c.volume) for c in candles if START <= c.timestamp < END]
    with (OUT / "minute_window.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(window[0])); w.writeheader(); w.writerows(window)
    (OUT / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    PAGE.write_text(render(evidence), encoding="utf-8")
    print(json.dumps(dict(replay=outcome, timing=timing, parents=reconciliation, page=str(PAGE)), indent=2))


if __name__ == "__main__":
    main()
