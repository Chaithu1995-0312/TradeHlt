r"""buy_the_dip_probe.py - BTD-20261129: first dip of the day inside a D1/W1 uptrend vs every-bar long.

Pre-registration (owner-approved 2026-11-29, rules frozen; H4/H1 unused accepted; exit object kept = the
every-bar one, a dip-sized stop is a separate later test): docs/implementation_plan/buy-the-dip-uptrend-
prereg-2026-11-29.md. One-shot tracked PROBE like `timing_flow_entry_probe.py`, whose loaders, test pieces
and account check it reuses (one definition). Every run writes a manifest with this file's sha256, the git
commit and every input's sha256 to results/studies/buy_the_dip/<run>/.

Point in time: an entry at the close of M15 bar t reads only D1/W1 bars whose availability (the next bar's
start, never earlier than the true close) is at or before that close, plus the current market day's M15
highs up to and including t. Train only; the reserved holdout is never read. No production authority.

    venv\Scripts\python.exe scripts\research\buy_the_dip_probe.py --windows 1
    venv\Scripts\python.exe scripts\research\buy_the_dip_probe.py --windows 1-7
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

TRENDS = {"D": ("D1", 50), "W": ("W1", 20)}       # close > SMA(period) of that timeframe's closes
DEPTHS = (0.5, 1.0, 1.5)                           # dip in D1 ATR14
HIGH_DAYS = 5
ATR_PERIOD = 14
OUT_ROOT = _ROOT / "results/studies/buy_the_dip"


def _tfe():
    spec = importlib.util.spec_from_file_location("_tfe_probe", Path(__file__).with_name("timing_flow_entry_probe.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_m15(tfe) -> tuple[pd.DataFrame, dict]:
    from data_ingestion import corpus_store
    c = corpus_store.load(tfe.CORPUS, "XAUUSD", "M15", sequence_check=False)
    if c.sha256 != tfe.CORPUS_SHA256:
        raise SystemExit(f"corpus sha256 {c.sha256} != the frames runs' {tfe.CORPUS_SHA256}")
    f = c.frame()
    f["ts"] = pd.to_datetime(f["timestamp"], utc=True)
    f = f[f["ts"] < tfe.HOLDOUT_START].drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    for k in ("open", "high", "low", "close"):
        f[k] = f[k].astype(float)
    return f, {"corpus": tfe.CORPUS, "corpus_sha256": c.sha256}


def htf_table(m15: pd.DataFrame, rule: str, period: int, cal) -> pd.DataFrame:
    """Completed `rule` bars: start, avail (next bar's start), close, SMA(period), ATR14, high (canonical helpers)."""
    from config_layer.crt_engine_v2 import Candle
    from research.indicators import atr, sma
    from research.resample import resample
    # calendar contract (market_calendar.wall / to_utc): naive UTC in, naive UTC out
    candles = [Candle(timestamp=t.tz_convert("UTC").tz_localize(None).to_pydatetime(), open=o, high=h, low=lo, close=c, index=i)
               for i, (t, o, h, lo, c) in enumerate(zip(m15["ts"], m15["open"], m15["high"], m15["low"], m15["close"]))]
    bars = resample(candles, rule, cal)
    rows = []
    for i, b in enumerate(bars[:-1]):                 # the last bar has no successor -> no proven availability
        win = bars[: i + 1]
        rows.append({"start": pd.Timestamp(b.timestamp).tz_localize("UTC"),
                     "avail": pd.Timestamp(bars[i + 1].timestamp).tz_localize("UTC"),
                     "close": float(b.close), "high": float(b.high),
                     "sma": sma(win, period) if len(win) >= period else np.nan,
                     "atr": atr(win, ATR_PERIOD) if len(win) > ATR_PERIOD else np.nan})
    return pd.DataFrame(rows)


def signals(m15: pd.DataFrame, cal) -> tuple[pd.DataFrame, dict]:
    """Per M15 bar (by open stamp): trend flags and dip in D1 ATR, all point in time at the bar's close."""
    from research.resample import bucket_floor
    d1 = htf_table(m15, "D1", TRENDS["D"][1], cal)
    w1 = htf_table(m15, "W1", TRENDS["W"][1], cal)
    d1["high5"] = d1["high"].rolling(HIGH_DAYS, min_periods=HIGH_DAYS).max()
    s = m15[["ts", "high", "close"]].copy()
    s["decide"] = s["ts"] + timedelta(minutes=15)
    s["day"] = [bucket_floor(t.tz_localize(None).to_pydatetime(), "D1", cal) for t in s["ts"].dt.tz_convert("UTC")]
    s["day_high"] = s.groupby("day")["high"].cummax()
    iD = np.searchsorted(d1["avail"].to_numpy(), s["decide"].to_numpy(), side="right") - 1
    iW = np.searchsorted(w1["avail"].to_numpy(), s["decide"].to_numpy(), side="right") - 1
    okD, okW = iD >= 0, iW >= 0
    gD = d1.iloc[np.clip(iD, 0, None)].reset_index(drop=True)
    gW = w1.iloc[np.clip(iW, 0, None)].reset_index(drop=True)
    s["trend_D"] = okD & (gD["close"] > gD["sma"]).to_numpy()
    s["trend_W"] = okW & (gW["close"] > gW["sma"]).to_numpy()
    s["trend_D_known"] = okD & gD["sma"].notna().to_numpy()
    s["trend_W_known"] = okW & gW["sma"].notna().to_numpy()
    recent = np.maximum(gD["high5"].to_numpy(), s["day_high"].to_numpy())
    s["dip_atr"] = np.where(okD, (recent - s["close"].to_numpy()) / gD["atr"].to_numpy(), np.nan)
    # point-in-time audit: the D1 bar read must have closed at or before the decision
    if (okD & (gD["avail"].to_numpy() > s["decide"].to_numpy())).any():
        raise SystemExit("point-in-time violation: a D1 bar read before it was available")
    if (okW & (gW["avail"].to_numpy() > s["decide"].to_numpy())).any():
        raise SystemExit("point-in-time violation: a W1 bar read before it was available")
    rep = {"d1_bars": len(d1), "w1_bars": len(w1),
           "d1_read_lag_hours_min": float(((s["decide"] - gD["avail"]).dt.total_seconds()[okD] / 3600).min())}
    return s.drop(columns=["decide"]), rep


def main(argv=None) -> int:
    tfe = _tfe()
    from features.market_calendar import calendar_for_instrument
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--windows", default="1")
    ap.add_argument("--rotations", type=int, default=tfe.ROTATIONS)
    a = ap.parse_args(argv)
    wins = tfe._windows_arg(a.windows)
    t0 = datetime.now(timezone.utc)
    cal = calendar_for_instrument("XAUUSD")

    eb_all, inputs = tfe.load_every_bar(wins)
    eb = eb_all[eb_all["direction"] == "long"].sort_values(["window", "entry_ts"]).reset_index(drop=True)
    m15, src = load_m15(tfe)
    sig, sig_rep = signals(m15, cal)
    eb = eb.merge(sig.rename(columns={"ts": "entry_ts"}), on="entry_ts", how="left", validate="one_to_one")
    if eb["dip_atr"].isna().any() or not eb["trend_D_known"].all() or not eb["trend_W_known"].all():
        raise SystemExit(f"signal missing on {int(eb['dip_atr'].isna().sum())} every-bar rows "
                         f"(trend D known {eb['trend_D_known'].mean():.3f}, W {eb['trend_W_known'].mean():.3f})")

    def first_per_day(mask: pd.Series) -> np.ndarray:
        sub = eb[mask]
        return sub.groupby(["window", "day"]).head(1).index.to_numpy()

    variants = {f"{t}_dip{k}": first_per_day(eb[f"trend_{t}"] & (eb["dip_atr"] >= k)) for t in TRENDS for k in DEPTHS}
    refs = {f"{t}_trend_all": eb.index[eb[f"trend_{t}"]].to_numpy() for t in TRENDS}
    refs |= {f"{t}_trend_first_bar": first_per_day(eb[f"trend_{t}"]) for t in TRENDS}

    firm, pay, lim = tfe._account()
    data_end = eb["exit_ts"].max()

    def rows_of(ix, frame=eb):
        return frame.loc[np.sort(ix)].sort_values("entry_ts").reset_index(drop=True)

    # null: rotate the long excess within each window (>= 5 days apart); entry times fixed; same 6-variant family
    nb = None
    if len(wins) == len(tfe.FRAMES_RUNS):
        from research.study.stack_staged import min_row_shift
        rng = np.random.default_rng(tfe.SEED)
        groups = [(g.index.to_numpy(), min_row_shift(g["entry_ts"], tfe.MIN_SHIFT_DAYS)) for _, g in eb.groupby("window")]
        x = eb["x"].to_numpy()
        best, infeasible = [], 0
        for _ in range(a.rotations):
            xr = x.copy()
            for ix, lo in groups:
                if len(ix) - 2 * lo < 1:
                    infeasible += 1
                    continue
                xr[ix] = np.roll(x[ix], int(rng.integers(lo, len(ix) - lo + 1)))
            ebr = eb.assign(x=xr)
            ps = [r["p"] for r in (tfe.score(rows_of(v, ebr)) for v in variants.values())
                  if r["mean_excess_r"] > 0 and np.isfinite(r["p"])]
            best.append(min(ps) if ps else 1.0)
        b = np.asarray(best)
        nb = {"rotations": a.rotations, "seed": tfe.SEED, "bar": float(np.quantile(b, tfe.NULL_ALPHA)),
              "q05": float(np.quantile(b, 0.05)), "q50": float(np.quantile(b, 0.5)), "infeasible": infeasible}

    trend_all_mean = {t: float(eb.loc[eb[f"trend_{t}"], "x"].mean()) for t in TRENDS}
    res = []
    for name, ix in {**variants, **refs}.items():
        s = rows_of(ix)
        is_var = name in variants
        r = {"variant": name, "kind": "variant" if is_var else "reference", **tfe.score(s),
             "mean_net_r": float(s["y_net"].mean()), "win_gross": float((s["y_gross"] > 0).mean()),
             "mean_dip_atr": float(s["dip_atr"].mean())}
        if is_var or name.endswith("first_bar"):
            r |= tfe.confirm_and_pay(s, firm, pay, lim, data_end)
        if is_var:
            t = name.split("_")[0]
            r["excess_over_trend_all_r"] = r["mean_excess_r"] - trend_all_mean[t]
            if nb is not None:
                r["passes"] = bool(r["mean_excess_r"] > 0 and r["p"] <= nb["bar"] and r["window_rule"]
                                   and r["seq_mean_excess_r"] > 0 and r["seq_p"] <= nb["bar"])
        res.append(r)
    base_seq = tfe.confirm_and_pay(eb.sort_values("entry_ts").reset_index(drop=True), firm, pay, lim, data_end)

    run = t0.strftime("%Y%m%dT%H%M%SZ") + "-w" + a.windows.replace("-", "to")
    out = OUT_ROOT / run
    out.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(res).to_csv(out / "variants.csv", index=False)
    pd.concat([rows_of(v).assign(variant=k) for k, v in variants.items()]).to_csv(out / "entries.csv", index=False)
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_ROOT, capture_output=True, text=True).stdout.strip()
    manifest = {"task": "BTD-20261129", "prereg": "docs/implementation_plan/buy-the-dip-uptrend-prereg-2026-11-29.md",
                "script": "scripts/research/buy_the_dip_probe.py", "script_sha256": tfe._sha(Path(__file__)),
                "reused": "scripts/research/timing_flow_entry_probe.py",
                "reused_sha256": tfe._sha(Path(__file__).with_name("timing_flow_entry_probe.py")),
                "git_commit": git, "argv": sys.argv[1:], "windows": wins, "started_utc": t0.isoformat(),
                "finished_utc": datetime.now(timezone.utc).isoformat(), "inputs": inputs, "source": src,
                "signals": sig_rep, "rows_every_bar_long": len(eb),
                "baseline_mean_net_r_long": float(eb["y_net"].mean()), "baseline_seq": base_seq,
                "trend_on_share": {t: float(eb[f"trend_{t}"].mean()) for t in TRENDS},
                "trend_all_mean_excess": trend_all_mean, "null": nb, "variants": res,
                "holdout_read": False, "authority": "none (research probe)"}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"out": str(out.relative_to(_ROOT)), "baseline_long": manifest["baseline_mean_net_r_long"],
                      "trend_on_share": manifest["trend_on_share"], "signals": sig_rep, "null": nb}, indent=1, default=str))
    cols = ["variant", "n", "days", "mean_net_r", "mean_excess_r", "p", "window_rule", "excess_over_trend_all_r",
            "win_gross", "seq_trades", "seq_mean_net_r", "phase_1_pass_paths", "min_payout_path_share", "passes"]
    df = pd.DataFrame(res)
    print(df[[c for c in cols if c in df]].to_string(index=False))
    print("every-bar long one at a time:", {k: base_seq.get(k) for k in ("seq_trades", "seq_mean_net_r",
                                                                        "phase_1_pass_paths", "min_payout_path_share")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
