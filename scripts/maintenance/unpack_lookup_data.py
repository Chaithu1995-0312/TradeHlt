"""unpack_lookup_data.py — restore the gzip-packed docs/analysis/llm_lookup_* data files.

The lookup packets' .jsonl files are tracked as .jsonl.gz. This writes the original .jsonl next to
each .gz (gitignored) and checks every byte against docs/analysis/llm_lookup_packed_files.json, whose
hashes are the ones the packets' own manifests already pin. Unpack before searching the data or
replaying a packet's generation.md.

Usage
    python scripts/maintenance/unpack_lookup_data.py            # restore all files (about 706 MB)
    python scripts/maintenance/unpack_lookup_data.py --check    # verify the packed bytes, write nothing
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = "docs/analysis/llm_lookup_packed_files.json"
_BLOCK = 1 << 20


def restore(root: Path, rel: str, expected: dict, write: bool) -> bool:
    """Stream one packed file, verify it, and optionally write the original. False on a mismatch."""
    target = root / rel
    part = target.with_name(target.name + ".part")
    digest, size = hashlib.sha256(), 0
    out = part.open("wb") if write else None
    try:
        with gzip.open(root / f"{rel}.gz", "rb") as packed:
            while block := packed.read(_BLOCK):
                digest.update(block)
                size += len(block)
                if out:
                    out.write(block)
        good = digest.hexdigest() == expected["sha256"] and size == expected["bytes"]
        if out:
            out.close()
            if good:
                os.replace(part, target)
        return good
    finally:
        if out:
            out.close()
            part.unlink(missing_ok=True)


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(prog="unpack_lookup_data", description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="verify the packed files without writing")
    args = ap.parse_args(argv)
    files = json.loads((root / INDEX).read_text(encoding="utf-8"))["files"]
    bad = [rel for rel, want in files.items() if not restore(root, rel, want, not args.check)]
    for rel in bad:
        print(f"MISMATCH {rel}")
    print(f"{'verified' if args.check else 'restored'} {len(files) - len(bad)} of {len(files)} files")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
