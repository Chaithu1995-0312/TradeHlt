"""Cache-integrity floors for `data_ingestion.corpus_store` that need no real corpus.

`tests/test_corpus_store.py` holds equivalence/fail-closed floors against the canonical
XAUUSD corpus and skips when it is absent (CI, cloud). These run on a tiny synthetic
corpus with admission + clock resolution stubbed, and pin CH-corpus-store-cache-integrity-20261221:

  * the manifest pins the Parquet payload (size + sha256), not only the source CSV;
  * build writes atomically (no temp file left; a crash after the Parquet write is STALE);
  * the timestamp column is tz-aware UTC on disk, served as naive UTC `Candle` stamps;
  * the read window is closed on both ends and accepts tz-aware bounds;
  * a 2.0 (naive-timestamp) manifest is STALE by version.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

_SRC = Path(__file__).resolve().parents[2] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")

from data_ingestion import clock_registry  # noqa: E402
from data_ingestion import corpus_store as cs  # noqa: E402

_T0 = datetime(2026, 10, 12, 0, 0)
_BARS = 12  # 3 hours of M15


def _other_parquet(path) -> None:
    """A valid Parquet file that is NOT the one build() pinned (no corpus read involved)."""
    pq.write_table(pa.table({"timestamp": pa.array([_T0], type=pa.timestamp("us", tz="UTC")),
                             "open": [1.0], "high": [1.0], "low": [1.0],
                             "close": [1.0], "volume": [1.0]}), path)


@pytest.fixture()
def corpus(tmp_path, monkeypatch):
    csv = tmp_path / "XAUUSD_M15.csv"
    lines = ["timestamp,open,high,low,close,volume"]
    rows = []
    for i in range(_BARS):
        ts = _T0 + timedelta(minutes=15 * i)
        o = 2400.0 + i
        rows.append((i + 2, ts, o, o + 2, o - 1, o + 1, 100.0 + i))
        lines.append(f"{ts:%Y-%m-%d %H:%M:%S},{o},{o + 2},{o - 1},{o + 1},{100.0 + i}")
    csv.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def fake_admit(path, instrument, write_report=False):
        return SimpleNamespace(filepath=str(path), dataset_id=None, file_hash="sha256:x",
                               bound=False, rewritten=False, decision="APPROVE")

    monkeypatch.setattr(cs, "admit_corpus", fake_admit)
    monkeypatch.setattr(cs, "_stream_candles", lambda path: iter(rows))
    monkeypatch.setattr(
        clock_registry, "resolve_clock",
        lambda path: SimpleNamespace(clock=SimpleNamespace(is_identity=True, clock_id="UTC")),
    )
    return csv


def _build(csv):
    return cs.build("XAUUSD", "M15", csv_path=str(csv))


def test_manifest_pins_parquet_payload(corpus):
    res = _build(corpus)
    manifest = json.loads(Path(res.manifest_path).read_text(encoding="utf-8"))
    ppath = Path(res.parquet_path)
    assert manifest["manifest_version"] == "3.0"
    assert manifest["cache"]["size"] == ppath.stat().st_size
    assert manifest["cache"]["sha256"] == cs._sha256_file(ppath)
    assert cs.status("XAUUSD", "M15", csv_path=str(corpus), strict=True) == cs.FRESH


def test_replaced_parquet_is_stale_never_served(corpus):
    res = _build(corpus)
    ppath = Path(res.parquet_path)
    _other_parquet(ppath)
    assert cs.status("XAUUSD", "M15", csv_path=str(corpus)) == cs.STALE
    with pytest.raises(cs.CorpusStoreError, match="not the Parquet payload"):
        cs.read("XAUUSD", "M15", csv_path=str(corpus))


def test_same_size_parquet_edit_caught_under_strict(corpus):
    res = _build(corpus)
    ppath = Path(res.parquet_path)
    raw = bytearray(ppath.read_bytes())
    raw[len(raw) // 2] ^= 0xFF  # same size, different bytes
    ppath.write_bytes(bytes(raw))
    with pytest.raises(cs.CorpusStoreError, match="sha256"):
        cs.read("XAUUSD", "M15", csv_path=str(corpus), strict=True)


def test_build_leaves_no_temp_files(corpus):
    _build(corpus)
    assert not [p.name for p in corpus.parent.iterdir() if p.name.endswith(".tmp")]


def test_crash_after_parquet_write_reads_as_stale(corpus, monkeypatch):
    _build(corpus)
    real = cs._atomic_write_bytes

    def crash_on_manifest(path, write):
        if path.name.endswith(".manifest.json"):
            raise OSError("simulated crash before the manifest commit")
        real(path, _other_parquet)

    monkeypatch.setattr(cs, "_atomic_write_bytes", crash_on_manifest)
    with pytest.raises(OSError):
        _build(corpus)
    monkeypatch.setattr(cs, "_atomic_write_bytes", real)
    assert cs.status("XAUUSD", "M15", csv_path=str(corpus)) == cs.STALE


def test_timestamps_are_utc_on_disk_and_naive_utc_on_read(corpus):
    res = _build(corpus)
    field = pq.read_schema(res.parquet_path).field("timestamp")
    assert str(field.type) == "timestamp[us, tz=UTC]"
    r = cs.read("XAUUSD", "M15", csv_path=str(corpus))
    assert r.candles[0].timestamp == _T0
    assert r.candles[0].timestamp.tzinfo is None


def test_window_end_is_inclusive(corpus):
    _build(corpus)
    start, end = _T0 + timedelta(minutes=30), _T0 + timedelta(minutes=60)
    r = cs.read("XAUUSD", "M15", csv_path=str(corpus), start=start, end=end)
    assert [c.timestamp for c in r.candles] == [start, start + timedelta(minutes=15), end]
    assert all(r.in_window)


def test_aware_bounds_are_converted_to_utc(corpus):
    _build(corpus)
    plus3 = timezone(timedelta(hours=3))
    start = (_T0 + timedelta(minutes=30)).replace(tzinfo=timezone.utc).astimezone(plus3)
    end = (_T0 + timedelta(minutes=60)).replace(tzinfo=timezone.utc).astimezone(plus3)
    r = cs.read("XAUUSD", "M15", csv_path=str(corpus), start=start, end=end)
    assert [c.timestamp for c in r.candles][0] == _T0 + timedelta(minutes=30)
    assert len(r.candles) == 3


def test_v2_manifest_is_stale_by_version(corpus):
    res = _build(corpus)
    mpath = Path(res.manifest_path)
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    manifest["manifest_version"] = "2.0"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    assert cs.status("XAUUSD", "M15", csv_path=str(corpus)) == cs.STALE
    with pytest.raises(cs.CorpusStoreError, match="manifest_version"):
        cs.read("XAUUSD", "M15", csv_path=str(corpus))
