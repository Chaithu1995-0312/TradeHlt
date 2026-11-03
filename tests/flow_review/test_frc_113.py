"""FRC-113: exercise chart API timezone normalization before window slicing."""
from datetime import datetime

from pathlib import Path
import shutil

import pytest


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    active = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", active + ".json", "v1_multi_2026_03.json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    return tmp_path


def test_api_bounds_with_offsets_slice_canonical_utc_bars(sandbox):
    from charts.chart_api import _parse_iso
    from charts.chart_series import slice_window
    from config_layer.crt_engine_v2 import Candle

    bar = Candle(timestamp=datetime(2026, 10, 1, 12), open=1.0,
                 high=2.0, low=0.5, close=1.5, volume=10)
    start = _parse_iso("2026-10-01T13:00:00+01:00")
    end = _parse_iso("2026-10-01T12:00:00Z")
    assert start == end == bar.timestamp
    assert slice_window([bar], start, end) == ([bar], [0])
