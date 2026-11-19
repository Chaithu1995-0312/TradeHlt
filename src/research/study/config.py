"""Strict loader for configs/research/study_envelope.json (a missing key raises, no defaults)."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_RELPATH = "configs/research/study_envelope.json"

_REQUIRED = ("max_window_months", "output_root", "corpus_timeframes", "synthetic", "test_timing")
_REQUIRED_SYNTHETIC = ("start_price", "step_volatility", "wick_volatility", "base_volume", "max_bars")
_REQUIRED_TIMING = ("slow_class_seconds", "ledger_path")


class StudyConfigError(KeyError):
    """The study envelope config is missing a required key."""


def _require(block: dict, keys: tuple[str, ...], where: str) -> None:
    missing = [k for k in keys if k not in block]
    if missing:
        raise StudyConfigError(f"{CONFIG_RELPATH}: missing required key(s) {missing} in {where}")


@lru_cache(maxsize=None)
def _load(path: str) -> dict[str, Any]:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    _require(cfg, _REQUIRED, "top level")
    _require(cfg["synthetic"], _REQUIRED_SYNTHETIC, "synthetic")
    _require(cfg["test_timing"], _REQUIRED_TIMING, "test_timing")
    if int(cfg["max_window_months"]) < 1:
        raise StudyConfigError(f"{CONFIG_RELPATH}: max_window_months must be >= 1")
    return cfg


def study_config(path: str | Path | None = None) -> dict[str, Any]:
    """The validated envelope config. `path` overrides the repo file (tests)."""
    return _load(str(Path(path) if path else REPO_ROOT / CONFIG_RELPATH))
