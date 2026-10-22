"""Adversarial checks for the separate H113 minute evidence, not historical label changes."""
import csv
import importlib.util
import io
import json
import zipfile
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("h113_forensics", ROOT / "tools/btc_chart/resolve_h113.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture
def candles():
    return m.parse_archive((m.OUT/m.NAME).read_bytes(), (m.OUT/(m.NAME+".CHECKSUM")).read_bytes())


def test_checksum_rejects_altered_archive():
    with pytest.raises(ValueError, match="checksum"):
        m.parse_archive((m.OUT/m.NAME).read_bytes()+b"corrupt",
                        (m.OUT/(m.NAME+".CHECKSUM")).read_bytes())


@pytest.mark.parametrize("mutation", ["missing", "millisecond"])
def test_missing_or_wrong_epoch_rejected(monkeypatch, mutation):
    with zipfile.ZipFile(m.OUT/m.NAME) as z:
        rows = list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode("ascii"))))
    if mutation == "missing":
        rows.pop(12)
    else:
        rows[12][0] = str(int(rows[12][0])//1000)
    stream = io.StringIO()
    csv.writer(stream).writerows(rows)
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as z:
        z.writestr(m.NAME[:-4]+".csv", stream.getvalue())
    raw = payload.getvalue()
    digest = m.hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(m, "ARCHIVE_SHA", digest)
    with pytest.raises(ValueError, match="1440|epoch"):
        m.parse_archive(raw, f"{digest}  {m.NAME}".encode())


def test_parent_price_and_missing_bucket_reject(candles):
    from dataclasses import asdict
    parent = {c.timestamp: asdict(c) for c in m.resample(candles, "H4")
              if m.START <= c.timestamp < m.END}
    assert m.compare_parent(candles, parent, "H4")["buckets"] == 1
    parent[m.START]["high"] += 1
    with pytest.raises(ValueError, match="price mismatch"):
        m.compare_parent(candles, parent, "H4")
    with pytest.raises(ValueError, match="missing parent"):
        m.compare_parent(candles, {}, "H4")


def test_replay_resolves_order_and_restores_tracer(candles):
    e = json.loads((m.OUT/"evidence.json").read_text(encoding="utf-8"))
    previous = m.sys.gettrace()
    outcome, t = m.replay(candles, e["original"], e["walk_settings"])
    assert m.sys.gettrace() is previous
    assert outcome["outcome"] == "TP1_TP2"
    assert outcome["rr_gross"] == 1.5
    assert outcome["bars_to_tp1"] == 145
    assert outcome["duration_candles"] == 150
    assert t["tp1"]["open_utc"] == "2026-08-18T14:24:00Z"
    assert t["tp2"]["open_utc"] == "2026-08-18T14:29:00Z"
    assert t["min_low_tp1_through_tp2"] == 64684.05
    assert t["runner_stop"] == pytest.approx(64522.45435714286)


def test_possible_same_minute_stop_is_not_resolved(candles):
    from dataclasses import replace
    e = json.loads((m.OUT/"evidence.json").read_text(encoding="utf-8"))
    future = [c for c in candles if c.timestamp >= m.START]
    future[144] = replace(future[144], low=e["timing"]["runner_stop"]-1)
    with pytest.raises(ValueError, match="unresolved"):
        m.prove_order(future, e["original"], e["timing"]["runner_stop"])


def test_evidence_is_separate_and_inputs_still_pinned():
    e = json.loads((m.OUT/"evidence.json").read_text(encoding="utf-8"))
    assert e["original"]["outcome"] == "TP1_BE_STOP"
    assert e["original"]["gross_r"] == .75
    assert e["replay"]["outcome"] == "TP1_TP2"
    assert not e["economic_claims_allowed"]
    assert not e["historical_engine_parity_claimed"]
    assert e["frozen_h4_target_bucket_ohlc_exact"]
    for path, digest in e["input_and_producer_hashes"].items():
        assert m.sha(Path(path)) == digest
    for tf, v in e["parents"].items():
        assert v["ohlc_exact"]
        assert v["max_volume_difference"] == 0
        assert m.sha(Path(v["path"])) == v["sha256"]
    assert [e["parents"][k]["buckets"] for k in ("M5", "M15", "H4")] == [48,16,1]


def test_report_local_links_exist():
    import re
    text = m.PAGE.read_text(encoding="utf-8")
    for link in re.findall(r'href="([^"]+)"', text):
        if not link.startswith("https://"):
            assert (m.PAGE.parent/link).resolve().is_file()
