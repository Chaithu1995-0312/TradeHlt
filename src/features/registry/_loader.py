"""Ontology loader — leaf module (no intra-package deps) so registry submodules can share it
without import cycles. Lazy PyYAML import keeps the hot path free of a hard dependency."""
from __future__ import annotations

import pickle
from pathlib import Path

# Repo-root-relative path to the WHAT authority (configs/formulas/market_ontology.yaml).
_ONTOLOGY_PATH = Path(__file__).resolve().parents[3] / "configs" / "formulas" / "market_ontology.yaml"
# value: (mtime_ns, pickled ontology). Every call returns a fresh, independent copy (callers may
# mutate it); unpickling the cached bytes is ~4x faster than copy.deepcopy of the parsed dict.
_CACHE: dict[Path, tuple[int, bytes]] = {}


def load_ontology(path: Path | None = None) -> dict:
    """Load and return the market ontology dict. Lazy PyYAML import."""
    import yaml  # lazy — importing the registry never forces PyYAML onto the hot path
    p = (path or _ONTOLOGY_PATH).resolve()
    mtime_ns = p.stat().st_mtime_ns
    cached = _CACHE.get(p)
    if cached is None or cached[0] != mtime_ns:
        _CACHE[p] = (mtime_ns, pickle.dumps(yaml.safe_load(p.read_text(encoding="utf-8")),
                                            protocol=pickle.HIGHEST_PROTOCOL))
    return pickle.loads(_CACHE[p][1])
