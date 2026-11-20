"""
production_config.py
═══════════════════════════════════════════════════════════════════════════════
PRODUCTION CONFIG — Registry-driven, hash-verified, auditable.

Architecture contract (hardened):
  - PROD_VERSION is resolved automatically from configs/production/ACTIVE_VERSION
    (written by PromotionManager on every successful promotion).
  - The hardcoded fallback below is used only when no pointer file exists
    (e.g. fresh clone, first run before any promotion).
  - PROD_PARAMS are NOT hardcoded. They are loaded from the registry JSON.
    This eliminates the dual-source drift problem.
  - get_prod_config(instrument) loads from registry → verifies hash → builds config.
  - If registry file is missing → RuntimeError (never run with engine defaults).
  - If config_hash mismatch → RuntimeError (tampering detected).
  - load_prod_config_from_registry() is the shared loader for both live and replay.

Version history:
  v1_multi_2026_03 — initial multi-instrument tuned config (2026-03-24)

Usage:
    from production_config import get_prod_config, PROD_VERSION

    cfg = get_prod_config("EURUSD")   # FOREX profile + prod overrides
    cfg = get_prod_config("BTCUSDT")  # CRYPTO profile + prod overrides

    # Historical replay
    cfg = load_prod_config_from_registry("v2_htfcrt_2026_08", "XAUUSD")  # incomplete configs refuse (EPIC-84)
═══════════════════════════════════════════════════════════════════════════════
"""

from __future__ import annotations

import contextlib
import contextvars
import hashlib
import json
import warnings
from datetime import time as dt_time
from pathlib import Path
from typing import Any, Mapping, Optional

import logging as _logging

from config_layer.config_builder import ConfigBuilder, _validate_override_keys
from config_layer.state_identity import CRTConfig
from config_layer.strict_config import ConfigKeyMissingError, require_section

_log = _logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# PRODUCTION VERSION
# Resolved from configs/production/ACTIVE_VERSION (pointer file written by
# PromotionManager on every successful promotion). Raises RuntimeError if the
# file is absent or empty — never silently falls back to a hardcoded version.
# ─────────────────────────────────────────────────────────────────────────────

PRODUCTION_REGISTRY_DIR: str = "configs/production"

_ACTIVE_VERSION_FILE: Path = Path(PRODUCTION_REGISTRY_DIR) / "ACTIVE_VERSION"


def get_active_version() -> str:
    """Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty."""
    if not _ACTIVE_VERSION_FILE.exists():
        raise RuntimeError(
            "No active version pointer found at configs/production/ACTIVE_VERSION. "
            "Run promotion_manager.py promote first."
        )
    try:
        resolved = _ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(
            f"Failed to read configs/production/ACTIVE_VERSION: {exc}"
        ) from exc
    if not resolved:
        raise RuntimeError(
            "configs/production/ACTIVE_VERSION is empty. "
            "Run promotion_manager.py promote first."
        )
    _log.info("Active production config: %s", resolved)
    return resolved


PROD_VERSION: str = get_active_version()


# ─────────────────────────────────────────────────────────────────────────────
# INTEGRITY CHECK
# ─────────────────────────────────────────────────────────────────────────────

def _compute_params_hash(params: dict) -> str:
    """Compute SHA-256 of params dict (sorted keys for determinism)."""
    canonical = json.dumps(params, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _verify_config_hash(params: dict, stored_hash: str) -> None:
    """
    Verify that params match the stored hash.
    Raises RuntimeError if mismatch — indicates accidental edit or tampering.
    """
    computed = _compute_params_hash(params)
    if computed != stored_hash:
        raise RuntimeError(
            f"Config integrity check FAILED.\n"
            f"  Stored hash:   {stored_hash}\n"
            f"  Computed hash: {computed}\n"
            f"  The production registry file may have been manually edited.\n"
            f"  Use promotion_manager.py to update configs safely."
        )


# ─────────────────────────────────────────────────────────────────────────────
# INTERNAL HELPERS
# ─────────────────────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────────────────────
# RUN-SCOPED IN-MEMORY OVERRIDES (research arms; no governed file is written)
# ─────────────────────────────────────────────────────────────────────────────
# A research arm that differs from a production version by one value (BitNet on, the legacy
# normalization basis) runs the SAME version with that value replaced for the duration of one
# `with config_overrides(...)` block. Owner ruling 2026-11-21 (P9): in-memory, not shadow version
# files. Scope: this module's three loaders (get_prod_section, get_full_config_dict,
# load_prod_config_from_registry); modules that open a registry file themselves do not see it.
# `params` (hash-covered) is never overridable; every path must already exist in the version.
_CONFIG_OVERRIDES: contextvars.ContextVar = contextvars.ContextVar("prod_config_overrides", default=None)


@contextlib.contextmanager
def config_overrides(version: str, overrides: Mapping[str, Any]):
    """Replace `overrides` ({"section.key[.sub]": value}) in `version`'s config inside the block."""
    if not overrides:
        raise ValueError("config_overrides: no overrides given (an arm with no change is the version itself)")
    for path in overrides:
        if not isinstance(path, str) or path.count(".") < 1 or path.split(".")[0] == "params":
            raise ValueError(f"config_overrides: {path!r} must be 'section.key' and may not touch 'params'")
    token = _CONFIG_OVERRIDES.set((str(version), dict(overrides)))
    try:
        yield
    finally:
        _CONFIG_OVERRIDES.reset(token)


def _apply_config_overrides(version: str, data: dict) -> dict:
    cur = _CONFIG_OVERRIDES.get()
    if cur is None or cur[0] != version:
        return data
    for path, value in cur[1].items():
        parts = path.split(".")
        node: Any = data
        for part in parts[:-1]:
            if not isinstance(node, dict) or part not in node:
                raise RuntimeError(f"config_overrides: {path!r} is not present in version {version!r} (no key is added)")
            node = node[part]
        if not isinstance(node, dict) or parts[-1] not in node:
            raise RuntimeError(f"config_overrides: {path!r} is not present in version {version!r} (no key is added)")
        node[parts[-1]] = value
    return data


def _get_registry_path(version: str, registry_dir: str = PRODUCTION_REGISTRY_DIR) -> Path:
    return Path(registry_dir) / f"{version}.json"


def _assert_registry_exists(path: Path) -> None:
    """Fail fast if the registry file is missing — never run with engine defaults."""
    if not path.exists():
        available = sorted(path.parent.glob("*.json")) if path.parent.exists() else []
        available_versions = [p.stem for p in available if not p.name.startswith("promotion_log")]
        raise RuntimeError(
            f"\n{'═'*60}\n"
            f"  ❌ PRODUCTION CONFIG NOT FOUND\n\n"
            f"  Expected: {path}\n\n"
            f"  This is a hard stop. Never run with engine defaults in\n"
            f"  execution mode — that bypasses all tuning and validation.\n\n"
            f"  To fix:\n"
            f"    1. Check that production_configs/ exists.\n"
            f"    2. Run: python promotion_manager.py list\n"
            f"    3. Update PROD_VERSION in production_config.py.\n\n"
            f"  Available versions: {available_versions or 'none'}\n"
            f"{'═'*60}\n"
        )


# ─────────────────────────────────────────────────────────────────────────────
# SESSION-OVERRIDE RESOLVERS  (single source of truth — shared by the registry
# loader, ConfigValidator, and the analysis sweeps)
#
# Instrument-scoped session expansion lets BNBUSDT run +ASIA +OFF_SESSION without
# touching ETH/BTC. See plan: trd-m6-stays-downstream.
# ─────────────────────────────────────────────────────────────────────────────

def _canon_session(raw: str) -> str:
    """
    Canonicalize a session label to the engine-facing form.

    The engine compares against `session_windows` keys ("LONDON"/"NEWYORK"/
    "ASIA"/"OVERLAP") which strip underscores, BUT the off-session sentinel must
    stay "OFF_SESSION" — "OFFSESSION" would never match and off-session trades
    would be silently rejected.
    """
    s = str(raw).upper()
    if s.replace("_", "") == "OFFSESSION":
        return "OFF_SESSION"
    return s.replace("_", "")


def resolve_allowed_sessions(
    engine_runner_cfg: Optional[dict], instrument: str
) -> tuple[str, ...]:
    """
    Resolve the canonical allowed-session tuple for an instrument.

    A per-instrument entry in `engine_runner.allowed_sessions_overrides` (matched
    case-insensitively) wins over the global `engine_runner.allowed_sessions`.

    EPIC-84 (no defaults): the section, the per-symbol map (`{}` = no symbol differs) and the
    global list are all REQUIRED -- missing raises ConfigKeyMissingError (it used to return
    None so the caller kept whatever sessions it already had).
    """
    from config_layer.strict_config import ConfigKeyMissingError, require

    consumer = "resolve_allowed_sessions"
    if not isinstance(engine_runner_cfg, dict):
        raise ConfigKeyMissingError(["<section>"], section="engine_runner", consumer=consumer)
    overrides = require(engine_runner_cfg, "allowed_sessions_overrides",
                        section_name="engine_runner", consumer=consumer)
    if not isinstance(overrides, dict):
        raise TypeError("engine_runner.allowed_sessions_overrides must be a mapping")
    lut = {str(k).upper(): v for k, v in overrides.items()}
    if str(instrument).upper() in lut:
        return tuple(_canon_session(s) for s in lut[str(instrument).upper()])
    return tuple(_canon_session(s) for s in require(
        engine_runner_cfg, "allowed_sessions", section_name="engine_runner", consumer=consumer))


def resolve_breakout_disp_threshold(
    crt_engine_cfg: Optional[dict], instrument: str, params: Optional[dict] = None
) -> float:
    """
    Resolve the per-symbol BREAKOUT displacement threshold.

    A per-instrument entry in `crt_engine.breakout_disp_threshold_overrides`
    (case-insensitive) wins over the global `crt_engine.breakout_disp_threshold`.
    Shared by the CRT engine and ExecutionPlanner so backtest and live can never
    diverge on intent classification.

    EPIC-84 (no defaults; user decision O1 2026-09-28): BOTH keys are REQUIRED in crt_engine:
    `breakout_disp_threshold_overrides` (a mapping, `{}` = no symbol differs) and the global
    `breakout_disp_threshold`. Missing -> ConfigKeyMissingError (it used to return None so each
    caller picked its own 1.5). The global value follows the loader's precedence: a `params`
    entry wins over `crt_engine`. The loader writes this result into CRTConfig, so the CRT
    engine and the ExecutionPlanner use the identical per-symbol value.
    """
    from config_layer.strict_config import ConfigKeyMissingError, require

    consumer = "resolve_breakout_disp_threshold"
    if not isinstance(crt_engine_cfg, dict):
        raise ConfigKeyMissingError(["<section>"], section="crt_engine", consumer=consumer)
    overrides = require(crt_engine_cfg, "breakout_disp_threshold_overrides",
                        section_name="crt_engine", consumer=consumer)
    if not isinstance(overrides, dict):
        raise TypeError("crt_engine.breakout_disp_threshold_overrides must be a mapping")
    lut = {str(k).upper(): v for k, v in overrides.items()}
    if str(instrument).upper() in lut:
        return float(lut[str(instrument).upper()])
    if isinstance(params, dict) and "breakout_disp_threshold" in params:
        return float(params["breakout_disp_threshold"])
    return float(require(crt_engine_cfg, "breakout_disp_threshold", section_name="crt_engine",
                         consumer=consumer))


def resolve_instrument_overrides(
    crt_engine_cfg: Optional[dict], instrument: str
) -> dict:
    """
    Resolve per-instrument CRTConfig field overrides.

    A per-instrument entry in `crt_engine.instrument_overrides` (matched
    case-insensitively) supplies CRTConfig field values that win over the global
    `params`/`crt_engine` config for that instrument ONLY. Keys are validated
    against the CRTConfig schema (fail-fast on typos); values are coerced to
    CRTConfig types (e.g. conf_weights list → tuple) via `_coerce_crt_engine`.

    EPIC-84 (no defaults): `crt_engine.instrument_overrides` is REQUIRED (`{}` = no symbol
    differs); missing raises ConfigKeyMissingError. Returns {} only when the declared map has
    no entry for this instrument.

    This is the governed per-instrument deployment vehicle — the SAME pattern as
    `resolve_allowed_sessions`, and the ONLY supported place for instrument-scoped
    CRT param divergence. Never hardcode per-instrument params in market_router.
    """
    from config_layer.strict_config import ConfigKeyMissingError, require

    consumer = "resolve_instrument_overrides"
    if not isinstance(crt_engine_cfg, dict):
        raise ConfigKeyMissingError(["<section>"], section="crt_engine", consumer=consumer)
    overrides = require(crt_engine_cfg, "instrument_overrides",
                        section_name="crt_engine", consumer=consumer)
    if not isinstance(overrides, dict):
        raise TypeError("crt_engine.instrument_overrides must be a mapping")
    lut = {str(k).upper(): v for k, v in overrides.items()}
    if str(instrument).upper() not in lut:
        return {}
    hit = lut[str(instrument).upper()]
    if not isinstance(hit, dict):
        raise TypeError(f"crt_engine.instrument_overrides[{instrument!r}] must be a mapping")
    coerced = _coerce_crt_engine(hit)
    _validate_override_keys(coerced)  # ValueError on unknown CRTConfig field
    return coerced


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────────────────

def get_prod_config(instrument: str) -> CRTConfig:
    """
    Build the production CRTConfig for the given instrument.

    Loads params from the production registry (PROD_VERSION).
    Verifies config hash before building — detects accidental edits.
    Market router automatically applies FOREX or CRYPTO base profile.

    Parameters
    ----------
    instrument : str
        Trading instrument (e.g. 'EURUSD', 'BTCUSDT').

    Returns
    -------
    CRTConfig
        Frozen, immutable config. Ready for CRTEngine or BacktestRunner.

    Raises
    ------
    RuntimeError
        If production registry file is missing (never run with defaults).
    RuntimeError
        If config_hash mismatch (file was tampered).
    """
    return load_prod_config_from_registry(PROD_VERSION, instrument)


def get_prod_version() -> str:
    """Return the current production version string."""
    return PROD_VERSION


def get_prod_metadata() -> dict:
    """
    Return the full production registry entry for the current version.
    Includes params, validation_summary, hash, and notes.
    """
    registry_path = _get_registry_path(PROD_VERSION)
    _assert_registry_exists(registry_path)
    with open(registry_path, encoding="utf-8") as f:
        return json.load(f)


def _require_crt_complete(crt_engine: dict, params: dict, engine_runner: dict, *,
                          consumer: str, version: str, source: str) -> None:
    """Raise ConfigKeyMissingError naming every CRTConfig field not declared in its owning
    section (crt_engine / params / engine_runner). Reuses crt_config_completeness."""
    from config_layer.crt_config_completeness import (
        missing_externally_owned_fields,
        missing_nonscalar_fields,
        missing_scalar_fields,
    )

    missing = sorted(
        {f"crt_engine|params:{k}" for k in missing_scalar_fields(crt_engine, params)}
        | {f"crt_engine:{k}" for k in missing_nonscalar_fields(crt_engine)}
        | {f"engine_runner:{k}" for k in missing_externally_owned_fields(engine_runner)}
    )
    if missing:
        raise ConfigKeyMissingError(
            missing, section="CRTConfig", consumer=consumer, version=version, source=source,
        )


def load_prod_config_from_registry(
    version: str,
    instrument: str,
    registry_dir: str = PRODUCTION_REGISTRY_DIR,
    verify_hash: bool = True,
) -> CRTConfig:
    """
    Load a versioned config from the production registry and build a CRTConfig.

    Parameters
    ----------
    version : str
        Version string, e.g. 'v1_multi_2026_03'.
    instrument : str
        Trading instrument.
    registry_dir : str
        Path to the production_configs/ folder.
    verify_hash : bool
        If True (default), verifies config_hash before building.
        Set False only for debugging — never in production.

    Returns
    -------
    CRTConfig
        Frozen config built from the stored params.

    Raises
    ------
    RuntimeError
        If the registry file is missing.
    RuntimeError
        If config_hash verification fails.
    """
    registry_path = _get_registry_path(version, registry_dir)
    _assert_registry_exists(registry_path)

    with open(registry_path, encoding="utf-8") as f:
        data = _apply_config_overrides(version, json.load(f))

    if "params" not in data:
        raise ConfigKeyMissingError(
            ["params"], section="<root>", consumer="load_prod_config_from_registry",
            version=version, source=str(registry_path),
        )
    params = data["params"]
    if not params:
        raise RuntimeError(
            f"Production registry {registry_path} has no 'params' key.\n"
            "This file may be corrupted. Re-run promotion_manager.py to rebuild."
        )

    # ── Hash verification ──────────────────────────────────────────────────
    if verify_hash:
        stored_hash = data.get("config_hash")
        if stored_hash:
            _verify_config_hash(params, stored_hash)
        else:
            raise RuntimeError(
                f"Registry {registry_path} has no 'config_hash' field — "
                "refusing to load an unhashed config. "
                "Run promotion_manager.py to regenerate with hash."
            )

    # ── Merge crt_engine section into overrides ────────────────────────────
    # crt_engine.* fields map 1-to-1 with CRTConfig fields. params section
    # wins over crt_engine defaults (tuned params take precedence).
    # EPIC-84: no defaults, no fallbacks. Both sections are required, and every CRTConfig
    # field must be declared (crt_engine / params / engine_runner) before the build, so a
    # missing key fails closed here instead of silently taking the CRTConfig code value.
    _where = dict(consumer="load_prod_config_from_registry", version=version,
                  source=str(registry_path))
    crt_engine = require_section(data, "crt_engine", **_where)
    _er = require_section(data, "engine_runner", **_where)
    _require_crt_complete(crt_engine, params, _er, **_where)
    coerced = _coerce_crt_engine(crt_engine)
    # `instrument_overrides` is a meta sub-dict (handled by
    # resolve_instrument_overrides below from the raw crt_engine), NOT a
    # CRTConfig field — strip it so ConfigBuilder key-validation doesn't reject.
    coerced.pop("instrument_overrides", None)
    # `breakout_disp_threshold_overrides` is a per-symbol meta map (O1, mandatory): resolved
    # below into CRTConfig.breakout_disp_threshold, never a CRTConfig field itself.
    coerced.pop("breakout_disp_threshold_overrides", None)
    merged = {**coerced, **params}   # params (tuned) wins over crt_engine
    merged["breakout_disp_threshold"] = resolve_breakout_disp_threshold(
        crt_engine, instrument, params)

    # ── Resolve allowed_sessions (global + per-instrument override) ─────────
    # JSON stores lowercase ("london", "new_york"); the engine wants canonical
    # keys ("LONDON", "NEWYORK", "OFF_SESSION"). resolve_allowed_sessions is the
    # single source of truth shared with ConfigValidator and the sweeps.
    merged["allowed_sessions"] = resolve_allowed_sessions(_er, instrument)

    # ── Per-instrument CRT overrides (governed; applied LAST so they win) ────
    # The ONLY supported place for instrument-scoped CRT param divergence.
    # Merged after params/crt_engine/allowed_sessions so they are never
    # silently overwritten (the failure mode of hardcoding in market_router).
    _inst_over = resolve_instrument_overrides(crt_engine, instrument)
    if _inst_over:
        if ("breakout_disp_threshold" in _inst_over
                and float(_inst_over["breakout_disp_threshold"])
                != merged["breakout_disp_threshold"]):
            raise ValueError(
                f"{registry_path}: breakout_disp_threshold for {instrument} is set by both "
                f"crt_engine.instrument_overrides ({_inst_over['breakout_disp_threshold']}) and "
                f"the resolved breakout_disp_threshold_overrides/global "
                f"({merged['breakout_disp_threshold']}). Declare it in one place (EPIC-84 O1)."
            )
        merged.update(_inst_over)

    from config_layer.crt_config_provenance import ConstructionMode

    # P1 observe: stamp PRODUCTION_MERGED directly (no intermediate ROUTER_BASE warning).
    return ConfigBuilder.build(
        instrument,
        overrides=merged,
        stamp_mode=ConstructionMode.PRODUCTION_MERGED,
        stamp_version=version,
        stamp_note=(
            "load_prod_config_from_registry — crt_engine∪params (params win)"
            "∪instrument_overrides"
        ),
    )


def _coerce_crt_engine(raw: dict) -> dict:
    """
    Coerce JSON-native types in the crt_engine section to the types expected
    by CRTConfig fields (tuples, datetime.time objects, etc.).
    """
    result = dict(raw)

    # conf_weights: JSON list → tuple (CRTConfig expects tuple)
    if "conf_weights" in result and isinstance(result["conf_weights"], list):
        result["conf_weights"] = tuple(result["conf_weights"])

    # sizing_bands: JSON list-of-lists → list[tuple]
    if "sizing_bands" in result and isinstance(result["sizing_bands"], list):
        result["sizing_bands"] = [
            tuple(band) for band in result["sizing_bands"]
        ]

    # session_windows: JSON {"NAME": ["HH:MM", "HH:MM"]} → {name: (time, time)}
    if "session_windows" in result and isinstance(result["session_windows"], dict):
        parsed = {}
        for name, bounds in result["session_windows"].items():
            h0, m0 = map(int, bounds[0].split(":"))
            h1, m1 = map(int, bounds[1].split(":"))
            parsed[name] = (dt_time(h0, m0), dt_time(h1, m1))
        result["session_windows"] = parsed

    return result


def get_prod_section(section: str, version: Optional[str] = None) -> dict:
    """
    Return a raw dict section from the production config JSON.

    Used by subsystems (rr_trained, crt_gaussian_scorer, llama_gate, etc.)
    to load their own config blocks without going through CRTConfig.

    Parameters
    ----------
    section : str
        Top-level key in the JSON, e.g. 'rr_model', 'gaussian_scorer',
        'tuner', 'portfolio', 'llama_gate', 'training'.
    version : str | None
        Config version. Defaults to PROD_VERSION.

    Returns
    -------
    dict
        The section dict.

    Raises
    ------
    RuntimeError
        If the registry file is missing or the section is absent.
    """
    v = version or PROD_VERSION
    registry_path = _get_registry_path(v)
    _assert_registry_exists(registry_path)
    with open(registry_path, encoding="utf-8") as f:
        data = _apply_config_overrides(v, json.load(f))
    if section not in data:
        raise RuntimeError(
            f"Section '{section}' not found in production config {registry_path}.\n"
            f"Available sections: {sorted(k for k in data if not k.startswith('_'))}\n"
            f"Add the missing section to v1_multi_2026_03.json."
        )
    return data[section]


# ─────────────────────────────────────────────────────────────────────────────
# FULL CONFIG ACCESSOR
# ─────────────────────────────────────────────────────────────────────────────

def get_full_config_dict(version: Optional[str] = None) -> dict:
    """
    Return the entire production registry JSON for the given version.

    Unlike get_prod_section(), which fetches one section, this returns every
    top-level key (params, engine_runner, crt_engine, fusion_engine, …) as a
    single dict.  Useful for config dumps and audit tooling.

    Parameters
    ----------
    version : str | None
        Config version string.  Defaults to PROD_VERSION.

    Returns
    -------
    dict
        Raw registry JSON (no hash verification — audit-only path).
    """
    v = version or PROD_VERSION
    registry_path = _get_registry_path(v)
    _assert_registry_exists(registry_path)
    with open(registry_path, encoding="utf-8") as f:
        return _apply_config_overrides(v, json.load(f))


# ─────────────────────────────────────────────────────────────────────────────
# VALIDATION ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "═" * 60)
    print("  Production Config — Smoke Test")
    print("═" * 60)

    print(f"\n  Version : {PROD_VERSION}")
    print(f"  Registry: {_get_registry_path(PROD_VERSION)}")

    try:
        meta = get_prod_metadata()
        print(f"\n  Registry entry loaded:")
        print(f"    created_at:   {meta.get('created_at', '?')[:10]}")
        h = meta.get('config_hash', '⚠️  MISSING')
        print(f"    config_hash:  {h[:24]}...")
        print(f"\n  Params:")
        for k, v in meta.get("params", {}).items():
            print(f"    {k:<35} = {v}")
    except RuntimeError as e:
        print(f"\n  ERROR: {e}")
        exit(1)

    print(f"\n  Building configs:")
    for instr in ["EURUSD", "GBPUSD", "BTCUSDT", "XAUUSD"]:
        try:
            cfg = get_prod_config(instr)
            market = ConfigBuilder.market_type(instr)
            print(
                f"    {instr:<10} [{market}]  "
                f"retest_depth_max={cfg.retest_depth_max}  "
                f"body_ratio_min={cfg.body_ratio_min}  "
                f"atr_mult={cfg.atr_multiplier_min}"
            )
        except Exception as e:
            print(f"    {instr:<10} ERROR: {e}")

    print(f"\n  Immutability check:")
    try:
        import dataclasses as _dc
        cfg = get_prod_config("EURUSD")
        cfg.body_ratio_min = 0.99
        print("  ❌ FAILED — config is mutable!")
    except (_dc.FrozenInstanceError, AttributeError):
        print("  ✅ PASSED — FrozenInstanceError raised correctly")

    print(f"\n  Hash integrity check:")
    try:
        cfg = get_prod_config("EURUSD")
        print("  ✅ PASSED — hash verified on load")
    except RuntimeError as e:
        print(f"  ❌ FAILED — {e}")

    print("\n" + "═" * 60 + "\n")