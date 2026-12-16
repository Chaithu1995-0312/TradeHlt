"""Data sources a study may read: a bounded window of a clock-reviewed corpus, or synthetic bars.

Spec strings (one `--source` flag for every study):

  corpus:<repo path>@YYYY-MM-DD..YYYY-MM-DD   same form as the dashboard research route
                                              (control_plane.research_execution). The file must be
                                              clock-reviewed, is loaded through corpus_store.load
                                              (the corpus SSOT, canonical UTC), and the window may
                                              span at most `max_window_months` (config).
  synthetic:seed=<int>,bars=<int>[,start=YYYY-MM-DD][,timeframe=M15]
                                              deterministic random-walk OHLCV for tests. Never a
                                              stand-in for evidence: its identity says SYNTHETIC.
                                              Refused outside pytest (owner ruling 2026-11-20:
                                              only tests use synthetic data).
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from research.study.config import REPO_ROOT, study_config

CORPUS_SPEC = re.compile(
    r"corpus:(?P<path>[A-Za-z0-9_./-]+)@(?P<start>\d{4}-\d{2}-\d{2})\.\.(?P<end>\d{4}-\d{2}-\d{2})")
SYNTHETIC_SPEC = re.compile(r"synthetic:(?P<body>[a-z_]+=[A-Za-z0-9_.-]+(?:,[a-z_]+=[A-Za-z0-9_.-]+)*)")
_TF_MINUTES = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440}


class StudySourceError(ValueError):
    """A study source spec is malformed or refers to data the envelope must refuse."""


@dataclass(frozen=True)
class StudyData:
    """Bars plus the identity a run manifest records. `calendar` is what FeaturePipeline needs."""

    frame: pd.DataFrame
    instrument: str
    timeframe: str
    calendar: Any
    identity: dict = field(default_factory=dict)


def add_months(d: date, months: int) -> date:
    """Calendar month arithmetic, clamping the day (Jan 31 + 1 month = Feb 28/29)."""
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(year, month, day)
        except ValueError:
            continue
    raise StudySourceError(f"cannot add {months} months to {d}")


def _parse_date(text: str, what: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise StudySourceError(f"{what} is not a YYYY-MM-DD date: {text!r}") from exc


def check_window(start: date, end: date, *, cfg: dict | None = None) -> None:
    """Refuse an empty, reversed or over-long window (longer than max_window_months)."""
    cfg = cfg or study_config()
    if end < start:
        raise StudySourceError(f"window ends ({end}) before it starts ({start})")
    limit = int(cfg["max_window_months"])
    if end >= add_months(start, limit):
        raise StudySourceError(
            f"window {start}..{end} is longer than {limit} months; research and analysis runs are "
            f"limited to max_window_months={limit} ({'configs/research/study_envelope.json'})")


def _corpus_timeframe(path: str, cfg: dict) -> tuple[str, str]:
    name = Path(path).name
    tfs = "|".join(re.escape(t) for t in cfg["corpus_timeframes"])
    match = re.fullmatch(r"(?P<inst>[A-Z0-9]+)_(?P<tf>" + tfs + r")\.csv", name)
    if not match:
        raise StudySourceError(
            f"{path}: corpus files are named <INSTRUMENT>_<TF>.csv with TF in {cfg['corpus_timeframes']}")
    return match["inst"], match["tf"]


def load_corpus(spec: str, *, cfg: dict | None = None, root: Path | None = None) -> StudyData:
    """Load a bounded window of a clock-reviewed corpus through the corpus SSOT."""
    cfg = cfg or study_config()
    root = root or REPO_ROOT
    match = CORPUS_SPEC.fullmatch(spec)
    if match is None:
        raise StudySourceError("corpus source must look like corpus:<data path>@YYYY-MM-DD..YYYY-MM-DD")
    start, end = _parse_date(match["start"], "start"), _parse_date(match["end"], "end")
    check_window(start, end, cfg=cfg)
    instrument, timeframe = _corpus_timeframe(match["path"], cfg)
    path = root / match["path"]
    if not path.is_file():
        raise StudySourceError(f"{match['path']} does not exist")

    from data_ingestion.clock_registry import lookup
    record = lookup(path)
    if record is None or not record.user_reviewed:
        raise StudySourceError(f"{match['path']} has no human-reviewed clock record; it cannot be a study source")

    from data_ingestion.corpus_store import load
    from features.market_calendar import calendar_for_instrument
    corpus = load(path, instrument, timeframe, sequence_check=True)
    frame = corpus.frame(parse_dates=["timestamp"])
    stamps = pd.to_datetime(frame["timestamp"], utc=True)
    first = pd.Timestamp(start, tz="UTC")
    last = pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)          # end date is inclusive
    frame = frame[(stamps >= first) & (stamps < last)].reset_index(drop=True)
    if frame.empty:
        raise StudySourceError(f"no {timeframe} bars in {match['path']} between {start} and {end}")
    frame.attrs["instrument"] = instrument
    ts = pd.to_datetime(frame["timestamp"], utc=True)
    identity = {
        "kind": "CORPUS", "spec": spec, "path": match["path"], "sha256": corpus.sha256,
        "admitted_path": Path(corpus.path).resolve().relative_to(root.resolve()).as_posix()
        if root.resolve() in Path(corpus.path).resolve().parents else str(corpus.path),
        "dataset_id": corpus.dataset_id, "corpus_rows": corpus.n_rows,
        "instrument": instrument, "timeframe": timeframe, "clock_id": getattr(record, "clock_id", None),
        "window": {"start": start.isoformat(), "end": end.isoformat(),
                   "first_bar_utc": ts.iloc[0].isoformat(), "last_bar_utc": ts.iloc[-1].isoformat()},
        "rows": int(len(frame)),
    }
    return StudyData(frame, instrument, timeframe, calendar_for_instrument(instrument), identity)


def synthetic_bars(*, seed: int, bars: int, start: str = "2026-01-05", timeframe: str = "M15",
                   cfg: dict | None = None) -> StudyData:
    """Deterministic random-walk OHLCV. Same arguments -> identical frame."""
    cfg = cfg or study_config()
    syn = cfg["synthetic"]
    if timeframe not in _TF_MINUTES:
        raise StudySourceError(f"synthetic timeframe must be one of {sorted(_TF_MINUTES)}")
    if not 1 <= bars <= int(syn["max_bars"]):
        raise StudySourceError(f"synthetic bars must be in 1..{syn['max_bars']}")
    rng = np.random.default_rng(seed)
    steps = rng.normal(0.0, float(syn["step_volatility"]), bars)
    close = float(syn["start_price"]) * np.exp(np.cumsum(steps))
    open_ = np.concatenate([[float(syn["start_price"])], close[:-1]])
    wick = np.abs(rng.normal(0.0, float(syn["wick_volatility"]), (2, bars)))
    high = np.maximum(open_, close) * (1.0 + wick[0])
    low = np.minimum(open_, close) * (1.0 - wick[1])
    volume = float(syn["base_volume"]) * (1.0 + np.abs(rng.normal(0.0, 0.5, bars)))
    t0 = datetime.fromisoformat(_parse_date(start, "start").isoformat())
    stamps = pd.date_range(t0, periods=bars, freq=timedelta(minutes=_TF_MINUTES[timeframe]), tz="UTC")
    frame = pd.DataFrame({"timestamp": stamps, "open": open_, "high": high, "low": low,
                          "close": close, "volume": volume})
    frame.attrs["instrument"] = "SYNTHETIC"
    digest = hashlib.sha256(pd.util.hash_pandas_object(frame, index=False).values.tobytes()).hexdigest()
    identity = {"kind": "SYNTHETIC", "spec": f"synthetic:seed={seed},bars={bars},start={start},timeframe={timeframe}",
                "seed": seed, "bars": bars, "timeframe": timeframe, "sha256": digest,
                "rows": bars, "evidence": "NONE (synthetic data cannot support a market claim)"}
    from features.market_calendar import UTC_CALENDAR
    return StudyData(frame, "SYNTHETIC", timeframe, UTC_CALENDAR, identity)


def load_source(spec: str, *, cfg: dict | None = None, root: Path | None = None) -> StudyData:
    """Resolve one `--source` spec."""
    if spec.startswith("corpus:"):
        return load_corpus(spec, cfg=cfg, root=root)
    if spec.startswith("synthetic:") and not os.environ.get("PYTEST_CURRENT_TEST"):
        # Owner ruling 2026-11-20: only tests use synthetic data; research runs read history.
        raise StudySourceError(
            "synthetic bars are for tests; use corpus:<path>@YYYY-MM-DD..YYYY-MM-DD "
            f"(at most {int((cfg or study_config())['max_window_months'])} months)")
    match = SYNTHETIC_SPEC.fullmatch(spec)
    if match is None:
        raise StudySourceError(
            "source must be corpus:<path>@YYYY-MM-DD..YYYY-MM-DD or synthetic:seed=<n>,bars=<n>[,start=..][,timeframe=..]")
    args = dict(kv.split("=", 1) for kv in match["body"].split(","))
    unknown = set(args) - {"seed", "bars", "start", "timeframe"}
    if unknown or not {"seed", "bars"} <= set(args):
        raise StudySourceError(f"synthetic source needs seed and bars; unknown keys {sorted(unknown)}")
    try:
        seed, bars = int(args["seed"]), int(args["bars"])
    except ValueError as exc:
        raise StudySourceError("synthetic seed and bars must be integers") from exc
    return synthetic_bars(seed=seed, bars=bars, start=args.get("start", "2026-01-05"),
                          timeframe=args.get("timeframe", "M15"), cfg=cfg)
