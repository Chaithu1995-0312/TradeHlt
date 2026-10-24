"""FR-065: retry after a partial append must preserve exactly one of each row."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from runtime.bar_structure_snapshot import BarStructureEmitter


@pytest.mark.xfail(strict=True, reason="FR-065")
def test_partial_flush_retry_neither_duplicates_nor_drops(tmp_path, monkeypatch):
    emitter = BarStructureEmitter.__new__(BarStructureEmitter)
    emitter._path = tmp_path / "snapshot.jsonl"
    emitter._buffer = []
    emitter._rows = 0
    emitter._manifest = None
    emitter.cfg = SimpleNamespace(flush_every=100)
    expected = [{"bar_index": 0}, {"bar_index": 1}]
    for row in expected:
        emitter._write(row)
    real_open = Path.open

    class FailSecondWrite:
        def __enter__(self):
            self.handle = real_open(emitter._path, "a", encoding="utf-8", newline="\n")
            self.writes = 0
            return self

        def write(self, text):
            self.writes += 1
            if self.writes == 2:
                raise OSError("injected second-record write failure")
            return self.handle.write(text)

        def __exit__(self, *args):
            self.handle.close()

    def faulty_open(path, *args, **kwargs):
        if path == emitter._path and args and args[0] == "a":
            return FailSecondWrite()
        return real_open(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", faulty_open)
        with pytest.raises(OSError, match="injected second-record"):
            emitter.flush()
    assert [json.loads(line) for line in emitter._path.read_text().splitlines()] == expected[:1]
    emitter.flush()
    actual = [json.loads(line) for line in emitter._path.read_text().splitlines()]
    assert actual == expected, f"retry duplicated or dropped records: {actual}"
