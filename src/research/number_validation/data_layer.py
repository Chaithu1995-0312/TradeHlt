"""Approved BTCUSD pool -> calendar-closed frames through canonical aggregation."""
from __future__ import annotations
import hashlib
from collections import Counter
from datetime import timedelta
from pathlib import Path
import pandas as pd
from config_layer.crt_engine_v2 import Candle
from data_ingestion.clock_registry import require_reviewed_clock
from data_ingestion.clock_contract import to_utc_series
from features.market_calendar import calendar_for_instrument
from research.resample import resample, bucket_floor

RULES = ("M1", "M5", "M15", "H1", "H4", "D1", "W1")
MINUTES = {"M1":1, "M5":5, "M15":15, "H1":60, "H4":240, "D1":1440, "W1":10080}

def close_times(stamps, rule, calendar):
    return pd.to_datetime([calendar.to_utc(calendar.wall(ts.to_pydatetime()) +
        timedelta(minutes=MINUTES[rule])) for ts in pd.to_datetime(stamps)])

def load_pool(definition):
    native, identities = {}, []
    for item in definition["corpora"]:
        path = Path(item["path"])
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != item["sha256"]:
            raise ValueError(f"corpus hash changed: {path}")
        resolved = require_reviewed_clock(path)
        if resolved.clock.clock_id != "mt5_icmarkets_xau":
            raise ValueError("unapproved clock")
        df = pd.read_csv(path)
        if len(df) != item["rows"]:
            raise ValueError(f"row count changed: {path}")
        rule = path.stem.split("_")[-1]
        print(f"INPUT {path} rows={len(df)} sha256={sha}", flush=True)
        df["timestamp"] = to_utc_series(pd.to_datetime(df["timestamp"]), resolved.clock)
        if not df["timestamp"].is_monotonic_increasing or df["timestamp"].duplicated().any():
            raise ValueError("nonunique or unordered timestamps")
        df.attrs["instrument"] = "BTCUSD"
        native[rule] = df
        identities.append({"timeframe":rule, "path":str(path), "rows":len(df), "sha256":sha,
                           "clock_id":resolved.clock.clock_id})
    return native, identities

def build_frames(native):
    cal = calendar_for_instrument("BTCUSD")
    source = native["M1"]
    candles = [Candle(timestamp=r.timestamp.to_pydatetime(), open=r.open, high=r.high,
        low=r.low, close=r.close, volume=r.volume, index=i)
        for i,r in enumerate(source.itertuples(index=False))]
    frames, stats = {}, {}
    for rule in RULES:
        if rule == "M1":
            frame = source.copy()
            counts = {c.timestamp:1 for c in candles}
            removed = 0
        else:
            parents = resample(candles, rule, cal)
            counts = Counter(cal.to_utc(bucket_floor(c.timestamp, rule, cal)) for c in candles)
            retained = [c for c in parents if c.timestamp >= candles[0].timestamp]
            removed = len(parents) - len(retained)
            frame = pd.DataFrame([{"timestamp":c.timestamp,"open":c.open,"high":c.high,
                "low":c.low,"close":c.close,"volume":c.volume} for c in retained])
        frame["available_at"] = close_times(frame["timestamp"], rule, cal)
        frame["n_m1_children"] = [counts[t.to_pydatetime()] for t in frame["timestamp"]]
        frame["missing_m1_slots"] = MINUTES[rule] - frame["n_m1_children"]
        frame.attrs["instrument"] = "BTCUSD"
        # Exact OHLC parity on identical calendar labels; provider W1 labels may differ.
        joined = frame.merge(native[rule], on="timestamp", suffixes=("_built","_native"))
        fields = ("open","high","low","close")
        bad = pd.Series(False, index=joined.index)
        for field in fields:
            bad |= joined[field+"_built"] != joined[field+"_native"]
        stats[rule] = {"rows":len(frame), "left_truncated_buckets_removed":removed,
            "trailing_bucket_policy":"canonical authority drops unclosed tail",
            "buckets_with_missing_m1_slots":int((frame["missing_m1_slots"]>0).sum()),
            "missing_m1_slots":int(frame["missing_m1_slots"].sum()),
            "native_overlap":len(joined), "native_ohlc_mismatches":int(bad.sum()),
            "native_parity":"PASS" if len(joined) and not bad.any() else "NO_OVERLAP" if not len(joined) else "FAIL"}
        frames[rule] = frame.reset_index(drop=True)
        print(f"DATA {rule}: {stats[rule]}", flush=True)
    return frames, stats, cal
