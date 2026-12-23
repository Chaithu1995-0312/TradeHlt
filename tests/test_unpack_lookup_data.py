"""Packed lookup data restores byte-exactly (scripts/maintenance/unpack_lookup_data.py)."""
from __future__ import annotations

import gzip
import hashlib
import json
import subprocess
from pathlib import Path

from maintenance import unpack_lookup_data as unpack

_ROOT = Path(__file__).resolve().parents[1]


def _packet(root: Path, data: bytes, sha256: str | None = None) -> Path:
    rel = "docs/analysis/llm_lookup_x/a.jsonl"
    target = root / rel
    target.parent.mkdir(parents=True)
    Path(f"{target}.gz").write_bytes(gzip.compress(data))
    want = {"sha256": sha256 or hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    (root / unpack.INDEX).write_text(json.dumps({"files": {rel: want}}), encoding="utf-8")
    return target


def test_every_committed_packed_file_matches_its_recorded_hash() -> None:
    assert unpack.main(["--check"]) == 0


def test_index_lists_exactly_the_tracked_packed_files() -> None:
    files = json.loads((_ROOT / unpack.INDEX).read_text(encoding="utf-8"))["files"]
    on_disk = {p.relative_to(_ROOT).as_posix()[:-3]
               for p in (_ROOT / "docs/analysis").glob("llm_lookup_*/*.jsonl.gz")}
    assert set(files) == on_disk


def test_unpack_writes_the_original_bytes(tmp_path: Path) -> None:
    target = _packet(tmp_path, b'{"a": 1}\n')
    assert unpack.main(["--check"], root=tmp_path) == 0 and not target.exists()
    assert unpack.main([], root=tmp_path) == 0
    assert target.read_bytes() == b'{"a": 1}\n'


def test_a_mismatch_fails_and_leaves_no_file(tmp_path: Path) -> None:
    target = _packet(tmp_path, b"changed\n", sha256="0" * 64)
    assert unpack.main([], root=tmp_path) == 1
    assert sorted(p.name for p in target.parent.iterdir()) == ["a.jsonl.gz"]


def test_unpacked_files_are_ignored_and_packed_files_are_not() -> None:
    def ignored(path: str) -> bool:
        return subprocess.run(["git", "check-ignore", "--no-index", "-q", path], cwd=_ROOT).returncode == 0

    assert ignored("docs/analysis/llm_lookup_atoms_20261117/atoms.jsonl")
    assert not ignored("docs/analysis/llm_lookup_atoms_20261117/atoms.jsonl.gz")
