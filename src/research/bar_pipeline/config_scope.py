"""config_scope.py — run against a named registry version without touching ACTIVE_VERSION.

`get_prod_section` / `get_prod_config` / `from_prod_config` read the module-global
`PROD_VERSION` at call time, and `backtest_v2` binds its own copy for trade stamping, so
both are set for the duration of the block and restored in `finally`. This is the same
pattern `research.adapters.spine_signal_source` and `crt_occupancy_lib` already use; it is
kept here as a context manager so the pipeline's stages cannot forget the restore.
"""
from __future__ import annotations

import contextlib
from pathlib import Path


@contextlib.contextmanager
def registry_version(version: str | None):
    """Yield with `PROD_VERSION` pointed at `version` (None = leave the active version)."""
    import config_layer.production_config as _pc
    import runtime.backtest_v2 as _bt

    if version is None:
        yield _pc.PROD_VERSION
        return
    path = Path(_pc.PRODUCTION_REGISTRY_DIR) / f"{version}.json"
    if not path.exists():
        raise FileNotFoundError(f"registry_version: no registry file {path}")
    prev = (_pc.PROD_VERSION, _bt.PROD_VERSION)
    _pc.PROD_VERSION = _bt.PROD_VERSION = version
    try:
        yield version
    finally:
        _pc.PROD_VERSION, _bt.PROD_VERSION = prev
