"""Code citations in docs/architecture/execution_state_equation.md hold their pinned line.

Guard added 2026-11-11 after 43 of the document's 89 `path:N` citations were found stale while
tests/test_doc_citations.py (which reads only `path:N · Symbol`, with 30 lines of slack) and the
Equation Monitor ("drift 0") both passed them. Pins: tools/equation_monitor/citation_pins.json.
When code moves: `python tools/equation_monitor/cite_pins.py --repoint`, then rebuild the pages.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "equation_monitor"))

import cite_pins  # noqa: E402

SRC = ["def a():", "    x = 1", "", ")", "def b():", "    return 2"]
DOC = ["| 1 | x | `src/m.py:2` |", "| 2 | b | `src/m.py:5` `b`, `:6` |"]
PINS = {k: cite_pins.pin_of(SRC, int(k.split(":")[1])) for k in ("src/m.py:2", "src/m.py:5", "src/m.py:6")}


def _read(src):
    return lambda path: src if path == "src/m.py" else None


def test_every_citation_holds_its_pinned_line() -> None:
    doc = (cite_pins.ROOT / cite_pins.DOC).read_text(encoding="utf-8").splitlines()
    cites = cite_pins.collect(doc)
    assert len(cites) >= 89, f"only {len(cites)} citations found; the collector stopped seeing them"
    problems = cite_pins.check(doc, cite_pins.load_pins())
    assert not problems, "\n".join(p["msg"] for p in problems) + (
        "\nfix: python tools/equation_monitor/cite_pins.py --repoint (or --write after review)")


def test_short_form_citations_are_collected() -> None:
    got = [(c["path"], c["line"]) for c in cite_pins.collect(DOC)]
    assert got == [("src/m.py", 2), ("src/m.py", 5), ("src/m.py", 6)]


def test_holding_lines_pass() -> None:
    assert cite_pins.check(DOC, PINS, _read(SRC)) == []


def test_a_line_inserted_above_is_caught_and_located() -> None:
    moved = ["# new comment"] + SRC
    probs = cite_pins.check(DOC, PINS, _read(moved))
    assert [(p["kind"], p["line"], p["found_at"]) for p in probs] == [
        ("drift", 2, [3]), ("drift", 5, [6]), ("drift", 6, [7])]


def test_a_cite_to_a_blank_or_bracket_line_fails() -> None:
    doc = ["`src/m.py:3`", "`src/m.py:4`"]
    assert [p["kind"] for p in cite_pins.check(doc, {}, _read(SRC))] == ["empty_line", "empty_line"]


def test_repoint_moves_only_the_drifted_number(tmp_path, monkeypatch) -> None:
    doc = tmp_path / "eq.md"
    doc.write_bytes("\r\n".join(DOC + ["`src/m.py:2` stays put text"]).encode("utf-8"))
    monkeypatch.setattr(cite_pins, "PINS", tmp_path / "pins.json")
    monkeypatch.setattr(cite_pins, "read_repo_file", _read(["# new"] + SRC))
    assert cite_pins.repoint(doc, dict(PINS)) == 0
    raw = doc.read_bytes().decode("utf-8")
    assert raw.split("\r\n") == ["| 1 | x | `src/m.py:3` |", "| 2 | b | `src/m.py:6` `b`, `:7` |",
                                 "`src/m.py:3` stays put text"]
    assert cite_pins.check(raw.split("\r\n"), cite_pins.load_pins(), _read(["# new"] + SRC)) == []


def test_a_repeated_line_is_located_by_its_neighbours() -> None:
    src = ["def a():", "    if flag:", "        return 1", "def b():", "    if flag:", "        return 2"]
    pin = cite_pins.pin_of(src, 5)
    assert cite_pins.locate(["# new"] + src, pin) == [6]


def test_unpinned_missing_and_out_of_range_fail() -> None:
    doc = ["`src/m.py:1`", "`src/gone.py:1`", "`src/m.py:99`"]
    assert [p["kind"] for p in cite_pins.check(doc, {}, _read(SRC))] == [
        "unpinned", "missing_file", "out_of_range"]
