"""STORY-87.3: joining clock-identical corpora. Every test names the defect it would catch."""
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from data_ingestion import corpus_join as cj

ROOT = Path(__file__).resolve().parents[1]
HEADER = "timestamp,open,high,low,close,volume"


def _rows(start, n, base=2000.0):
    t0 = datetime.fromisoformat(start)
    out = []
    for i in range(n):
        ts = (t0 + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M:%S")
        p = base + i
        out.append(f"{ts},{p:.2f},{p + 1:.2f},{p - 1:.2f},{p + 0.5:.2f},{100 + i}")
    return out


def _csv(path: Path, lines, header=HEADER, newline="\r\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((header + newline + newline.join(lines) + newline).encode("utf-8"))
    return path


@pytest.fixture
def parents(tmp_path):
    rows = _rows("2026-03-02 01:00:00", 40)
    a = _csv(tmp_path / "a" / "XAUUSD_M15.csv", rows[:30])     # bars 0..29
    b = _csv(tmp_path / "b" / "XAUUSD_M15.csv", rows[20:])     # bars 20..39, overlap 20..29
    return a, b, rows


def test_join_is_the_union_with_each_row_byte_equal_to_its_parent(parents):
    a, b, rows = parents
    plan = cj.plan_join([a, b], "XAUUSD", "M15")
    assert [line for _, line in plan.rows] == rows            # no row lost, duplicated or reordered
    assert plan.overlaps[0]["rows"] == 10 and plan.overlaps[0]["identical"] is True
    assert plan.data == (HEADER + "\r\n" + "\r\n".join(rows) + "\r\n").encode()   # parent line ending kept
    assert plan.sha256 == hashlib.sha256(plan.data).hexdigest()
    assert [p["rows"] for p in plan.parents] == [30, 20]


def test_a_single_differing_overlap_bar_refuses_the_join(tmp_path, parents):
    a, _, rows = parents
    changed = rows[20:]
    changed[3] = changed[3].rsplit(",", 1)[0] + ",999"         # only the volume of one overlap bar
    b = _csv(tmp_path / "c" / "XAUUSD_M15.csv", changed)
    with pytest.raises(cj.CorpusJoinError, match="1 differing row"):
        cj.plan_join([a, b], "XAUUSD", "M15")


def test_a_bar_missing_from_one_parent_inside_the_overlap_refuses(tmp_path, parents):
    a, _, rows = parents
    b = _csv(tmp_path / "d" / "XAUUSD_M15.csv", rows[20:25] + rows[26:])
    with pytest.raises(cj.CorpusJoinError, match="1 bar\\(s\\) in only one parent"):
        cj.plan_join([a, b], "XAUUSD", "M15")


def _fake(path, clock, text):
    return SimpleNamespace(path=str(path), sha256="x" * 64, n_rows=text.count("\n") - 1,
                           source_start="", source_end="", source_text=text,
                           clock=None if clock is None else SimpleNamespace(clock_id=clock))


def test_parents_on_different_or_missing_clocks_are_refused():
    text = HEADER + "\n" + "\n".join(_rows("2026-03-02 01:00:00", 3)) + "\n"
    clocks = iter(["mt5_icmarkets_xau", "binance_utc"])
    with pytest.raises(cj.CorpusJoinError, match="different clocks"):
        cj.plan_join(["p1", "p2"], "XAUUSD", load=lambda p, *a, **k: _fake(p, next(clocks), text))
    clocks = iter(["mt5_icmarkets_xau", None])
    with pytest.raises(cj.CorpusJoinError, match="configured clock"):
        cj.plan_join(["p1", "p2"], "XAUUSD", load=lambda p, *a, **k: _fake(p, next(clocks), text))


def test_different_headers_and_unordered_parents_are_refused(tmp_path, parents):
    a, _, rows = parents
    b = _csv(tmp_path / "e" / "XAUUSD_M15.csv", rows[20:], header="timestamp,open,high,low,close,tick_volume")
    with pytest.raises(cj.CorpusJoinError, match="different headers"):
        cj.plan_join([a, b], "XAUUSD", "M15")
    swapped = rows[20:]
    swapped[2], swapped[3] = swapped[3], swapped[2]
    text = HEADER + "\n" + "\n".join(swapped) + "\n"
    with pytest.raises(cj.CorpusJoinError, match="strictly increasing"):
        cj.plan_join(["p1", "p2"], "XAUUSD", load=lambda p, *a, **k: _fake(p, "c", text))


def test_write_never_overwrites_and_verify_compares_admitted_bytes_to_the_manifest(tmp_path, parents):
    from data_ingestion import corpus_store

    # pytest's tmp tree is outside the canonical `data/` root, which validate_dataset refuses by
    # design; the full sequence-checked admission is exercised on the real joined file instead.
    def identity_load(path, instrument, timeframe, sequence_check=True):
        return corpus_store.load(path, instrument, timeframe, sequence_check=False)

    a, b, rows = parents
    plan = cj.plan_join([a, b], "XAUUSD", "M15")
    out = tmp_path / "joined" / "XAUUSD_M15.csv"
    manifest = cj.write_join(plan, out)
    assert out.read_bytes() == plan.data
    assert json.loads(out.with_name(out.name + cj.MANIFEST_SUFFIX).read_text())["output"]["sha256"] == plan.sha256
    corpus = cj.verify_joined(out, manifest, load=identity_load)
    assert corpus.n_rows == len(rows) and corpus.sha256 == plan.sha256
    with pytest.raises(cj.CorpusJoinError, match="never overwrites"):
        cj.write_join(plan, out)
    with pytest.raises(cj.CorpusJoinError, match="clock differs"):
        cj.verify_joined(out, {**manifest, "clock_id": "binance_utc"}, load=identity_load)
    out.write_bytes(out.read_bytes() + b"9")
    with pytest.raises(cj.CorpusJoinError, match="differ from the join manifest"):
        cj.verify_joined(out, manifest, load=identity_load)


def _registry(tmp_path):
    real = json.loads((ROOT / "configs/data_provenance/ohlcv_clock_registry.json").read_text(encoding="utf-8"))
    reg = tmp_path / "registry.json"
    reg.write_text(json.dumps({"schema_version": real["schema_version"], "clocks": real["clocks"], "records": []}),
                   encoding="utf-8")
    return reg


def test_clock_declaration_inherits_the_parents_clock_and_refuses_unsafe_cases(tmp_path, parents):
    from data_ingestion import clock_registry as cr

    a, b, _ = parents
    plan = cj.plan_join([a, b], "XAUUSD", "M15")
    out = tmp_path / "joined2" / "XAUUSD_M15.csv"
    manifest = cj.write_join(plan, out)
    manifest = {**manifest, "clock_id": "mt5_icmarkets_xau"}      # the real join's parents' clock
    reg = _registry(tmp_path)
    with pytest.raises(cj.CorpusJoinError, match="attributable reviewer"):
        cj.declare_joined_clock(out, manifest, reviewed_by=" ", registry=reg)
    record = cj.declare_joined_clock(out, manifest, reviewed_by="user-test", registry=reg)
    assert record.clock_id == "mt5_icmarkets_xau" and record.user_reviewed and record.sha256 == plan.sha256
    assert cr.load_registry(reg)[cr.normalize_key(out)].reviewed_by == "user-test"
    with pytest.raises(cj.CorpusJoinError, match="already has a clock record"):
        cj.declare_joined_clock(out, manifest, reviewed_by="user-test", registry=reg)
    other = tmp_path / "joined3" / "XAUUSD_M15.csv"
    m2 = {**cj.write_join(plan, other), "clock_id": "mt5_icmarkets_xau"}
    other.write_bytes(other.read_bytes() + b"x")
    with pytest.raises(cj.CorpusJoinError, match="bytes changed"):
        cj.declare_joined_clock(other, m2, reviewed_by="user-test", registry=reg)


_A = ROOT / "data/mt5/XAUUSD_M15.csv"
_B = ROOT / "data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv"


@pytest.mark.skipif(not (_A.is_file() and _B.is_file()), reason="XAUUSD corpora are local data (gitignored)")
def test_real_xauusd_join_matches_the_recorded_counts():
    plan = cj.plan_join([_A, _B], "XAUUSD", "M15")
    assert len(plan.rows) == 56215
    assert plan.overlaps[0]["rows"] == 2208 and plan.overlaps[0]["start"] == "2026-04-20 01:00:00"
    assert plan.rows[0][0] == "2024-05-22 01:00:00" and plan.rows[-1][0] == "2026-10-06 19:45:00"
    assert plan.clock_id == "mt5_icmarkets_xau"
    assert plan.sha256 == "878c894288ec00e28767c24370eca0700307c088b2948b5d452443f3bf6aaf94"   # the joined corpus on disk
