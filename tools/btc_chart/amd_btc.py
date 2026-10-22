"""BTCUSDT day-state. Separate from the gold AMD module.

The probe arithmetic (C2: 0.15 / 0.75 x D1 ATR, 8-bar reclaim, 12:00 UTC cutoff)
stays the one in tools/xau_chart/amd_state.py. Two BTC changes are applied on a
private copy of that module, so the gold file is left as it is:

- The Asia pool uses feature_pipeline.session_windows_utc ASIA (live config,
  00:00-09:00 UTC). The gold module's 06:00 bound is not used.
- A UTC day that opens at 00:00 is kept, including Saturday and Sunday. The gold
  file's note about the FX Sunday 22:00-24:00 stub is not applied here.
"""
from __future__ import annotations

import importlib.util
import inspect
from pathlib import Path

from config_layer.production_config import get_prod_section

_GOLD = Path(__file__).resolve().parents[1] / "xau_chart" / "amd_state.py"


def asia_end_hour() -> int:
    windows = get_prod_section("feature_pipeline")["session_windows_utc"]
    start, end = windows["ASIA"]
    if int(start) != 0:
        raise ValueError(f"BTC AMD expects ASIA to start at 00:00 UTC, got {start}")
    return int(end)


def run(df):
    """df needs open/high/low/close and naive-UTC `utc`. Returns (states, triggers, days, asia_end)."""
    spec = importlib.util.spec_from_file_location("btc_amd_private", _GOLD)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {_GOLD}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    end = asia_end_hour()
    mod.ASIA_END_HOUR = end
    # Gold keeps the Asia high/low on a literal `< 6`. Eligibility already
    # reads ASIA_END_HOUR. Both have to move together or the pool is still
    # the 00:00-06:00 range while it only becomes tradable at the new hour.
    source = inspect.getsource(mod.run)
    needle = "if uhour[i] < 6"
    if source.count(needle) != 1:
        raise RuntimeError("gold AMD Asia pool bound moved; refuse to guess a replacement")
    source = source.replace(needle, "if uhour[i] < ASIA_END_HOUR", 1)
    exec(source, mod.__dict__)
    states, triggers, info = mod.run(df)
    return states, triggers, info, end
