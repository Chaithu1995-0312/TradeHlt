"""
corpus_window.py
================
One authority for cutting a dated window out of an admitted corpus.

A window is a DERIVED corpus: its rows are a true sub-range of the parent, written in the
parent's SOURCE timestamp representation, with a ``.parent.json`` sidecar naming the parent.
`clock_registry` reads that sidecar so the window inherits the parent's declared clock
(CH-corpus-clock-contract-v1, contract §13).

The rule (moved here unchanged from `control_plane.backtest_lab_api.prepare_launch`, 2026-11-16,
so the dashboard and the `backtest_v2 --start/--end` CLI cut windows the same way):

  inside   = bars whose canonical-UTC day is in [start_day, end_day]
  row0     = first(inside) - warmup_bars            (floored at 0)
  row0     = (row0 // htf_bars) * htf_bars           only when htf_clock_basis == "count"
             (HTF periods count bars from the file's first row: an unaligned slice re-tiles
             every period)
  window   = parent rows [row0, last(inside)]

Callers pass warmup / HTF values read from their config; nothing here has a default.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


class WindowError(ValueError):
    """The requested window cannot be cut (empty, reversed, or outside the corpus)."""


def window_file_name(instrument: str, start_day: datetime, end_day: datetime, row0: int) -> str:
    # <SYM>_W<from>-to-<to>.csv never matches the corpus gate's legacy <SYM>_M15* rewrite.
    return f"{instrument}_W{start_day:%Y-%m-%d}-to-{end_day:%Y-%m-%d}-r{row0}.csv"


def derive_window(parent: Any, instrument: str, start_day: datetime, end_day: datetime, *,
                  warmup_bars: int, htf_bars: int, htf_clock_basis: str, out_dir: Path,
                  selection_rule: str) -> dict[str, Any]:
    """Write the window of ``parent`` (an `AdmittedCorpus`) and its sidecar; return what was cut.

    ``selection_rule`` is the human sentence recorded in the sidecar (the caller says why the
    window exists). Raises WindowError on an empty or reversed period.
    """
    if start_day > end_day:
        raise WindowError("period start is after end")
    if warmup_bars < 0 or htf_bars < 1:
        raise WindowError(f"warmup_bars must be >= 0 and htf_bars >= 1 (got {warmup_bars}, {htf_bars})")
    df = parent.frame()
    day = df["timestamp"].astype(str).str.slice(0, 10)
    inside = ((day >= start_day.strftime("%Y-%m-%d")) & (day <= end_day.strftime("%Y-%m-%d"))).to_numpy().nonzero()[0]
    if len(inside) == 0:
        raise WindowError(f"no {instrument} bars between {start_day:%Y-%m-%d} and {end_day:%Y-%m-%d} "
                          f"(corpus {df['timestamp'].iloc[0]} .. {df['timestamp'].iloc[-1]})")
    first, last = int(inside[0]), int(inside[-1])
    row0 = max(0, first - warmup_bars)
    if str(htf_clock_basis) == "count":
        row0 = (row0 // htf_bars) * htf_bars
    kept = df.iloc[row0: last + 1].copy()
    out_rows = parent.to_source_rows(kept).reset_index(drop=True)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / window_file_name(instrument, start_day, end_day, row0)
    out_rows.to_csv(path, index=False)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix(".parent.json").write_text(json.dumps({
        "derived_from": parent.provenance(),
        "parent_dataset_id": parent.dataset_id,
        "derived_corpus_sha256": sha,
        "window_start_utc": str(kept["timestamp"].iloc[0]),
        "window_end_utc": str(kept["timestamp"].iloc[-1]),
        "selection_rule": selection_rule,
        "clock_inherited_from": parent.sha256,
        "rows": int(len(out_rows)),
    }, indent=2, default=str), encoding="utf-8")
    return {"path": path, "rows": int(len(out_rows)), "sha256": sha,
            "first_utc": str(kept["timestamp"].iloc[0]), "last_utc": str(kept["timestamp"].iloc[-1]),
            "warmup_bars": first - row0, "row0": row0}
