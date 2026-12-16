"""spine_signal_source.py — run the production CRT spine, harvest its entries.

SCOPE — CRT-only by design (F-037), when the gate is OFF. The backtest's 4-engine fusion veto
(`EngineRunner` → CRT/Gaussian/ZoneGate/RR → Fusion → RegimeGovernor → Decision) is controlled by
`backtest.engine_gate_enabled` in the production config (STRICT key, F-058, shipped 2026-07-23) —
**the active config sets this `true`**, so the fusion gate runs by default; `BACKTEST_ENGINE_GATE`
is now an explicit env-var OVERRIDE only, and only if set (it WARNs when it disagrees with config,
`backtest_v2.py:2054-2063`). Pre-2026-07-23 this adapter's corpus was produced with an untracked
`.env` forcing the gate OFF, so it harvested only the **CRT state machine**'s entries at the
`EXECUTE`/`TRADE_OPENED` bar — that CRT-only object is what F-019/F-036/qualify_majors call "the
spine," and it remains valid for its pre-2026-07-23 epoch (§6.2 rule 4). Since the config epoch
change, running this adapter WITHOUT an explicit `BACKTEST_ENGINE_GATE=0` override produces the
gate-ON, full-fusion object instead (~14% fewer trades historically: BNB 13→11, SOL 7→6; see
F-036/F-037/F-058). A gate-ON re-measurement to reconcile the current-epoch corpus against those
historical figures is queued as M-GATE-01 (`docs/governance/research_family_registry.json`
`RF-CRT-STRUCTURE.L5`). Callers that need the pre-2026-07-23 CRT-only object must set
`BACKTEST_ENGINE_GATE=0` explicitly and accept the resulting WARNING.

The production backtest, at its core, is a signal generator: at the `EXECUTE`/`TRADE_OPENED`
bar it commits an entry with a planned SL/TP. This adapter runs that spine once per instrument,
deterministically
(invariant #1: replay is deterministic), and exposes each committed entry as a `SpineEntry`
keyed by the candle's *research index* (0-based `CandleLoader` stream position).

WHY run the real BacktestRunner instead of re-implementing the loop:
  * faithfulness — every layer + all 35-dim features are forced through the actual spine;
  * zero drift — the entries ARE the backtest's trades, so the equivalence check is exact;
  * isolation — we import the spine as a proven primitive (like `CandleLoader`), in local
    scope, behind the `SpineSignalSource` Protocol; the spine never imports research.

INDEX CONTRACT (load-bearing — see backtest_v2.py:1627): the backtest increments
`candle_idx` BEFORE the warmup skip, so its `candle_open` is 1-based over the CandleLoader
stream, while the research runner assigns `c.index = i` (0-based). Therefore:

    research_index = candle_open (CSV `candle_idx`) - 1

We harvest entries from the backtest's `{instrument}_trades.csv` artifact (the file-backed
idiom) and re-key to research indices. The research forward-walk then owns exits — this
adapter only supplies the spine's ENTRY geometry (entry, SL, TP, direction).
"""

from __future__ import annotations

import contextlib
import contextvars
import csv
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Protocol, runtime_checkable

from config_layer.strict_config import (
    ConfigKeyMissingError,
    require,
    require_all,
    require_section,
)

log = logging.getLogger("research.adapters.spine")

_CONSUMER = "ProductionSpineSource"


@dataclass(frozen=True)
class SpineEntry:
    """One committed spine entry, expressed in absolute price geometry.

    `risk_distance` / `reward_distance` are price-unit distances (|entry-sl| / |tp1-entry|).
    The hypothesis converts them to ATR multiples at detect() time using the same research
    ATR the toy hypotheses use, so SL/TP semantics are comparable across all hypotheses while
    the 1R / reward distances stay byte-exact.
    """

    entry_index: int            # research 0-based CandleLoader stream position
    entry: float                # spine entry_raw (pre-cost decision price)
    direction: str              # "long" | "short"
    risk_distance: float        # |entry - sl|  (> 0)
    reward_distance: float      # |tp1 - entry| (> 0)
    timestamp: str = ""         # entry candle ISO timestamp (opened_at) — alignment cross-check
    meta: dict = field(default_factory=dict)


@runtime_checkable
class SpineSignalSource(Protocol):
    """Supplies the spine's committed entries for an instrument, keyed by research index."""

    def entries(self, instrument: str) -> dict[int, SpineEntry]:
        ...


def _normalize_direction(raw: str) -> str | None:
    """Map a TradeRecord.direction string (incl. enum repr like 'Direction.LONG') to long/short."""
    s = str(raw).strip().lower()
    if "long" in s or "buy" in s or "bull" in s or s in ("1", "+1", "l", "b"):
        return "long"
    if "short" in s or "sell" in s or "bear" in s or s in ("-1", "s"):
        return "short"
    return None


_CSV_PINS: "contextvars.ContextVar[Optional[Mapping[str, str]]]" = contextvars.ContextVar("spine_csv_pins", default=None)


@contextlib.contextmanager
def pinned_spine_csv(pins: Mapping[str, str]):
    """Pin the corpus file each instrument's spine run reads, for the duration of the block.

    Study-envelope use: the envelope cuts one dated window of an admitted corpus; inside this block
    `ProductionSpineSource` reads that window instead of resolving `universe.data_dir/pattern`. The
    pin FAILS CLOSED: asking for an instrument that is not pinned raises (a run has one source per
    instrument), it never falls back to the universe glob. Outside the block nothing changes."""
    token = _CSV_PINS.set(dict(pins))
    try:
        yield
    finally:
        _CSV_PINS.reset(token)


class ProductionSpineSource:
    """Runs the real BacktestRunner per instrument and caches its entries.

    Heavy on first call per instrument (one full backtest pass), O(1) thereafter. The cache
    is keyed by instrument, so a single registry-singleton hypothesis can serve `run`,
    `qualify`, and forensics within one process without recomputation or state leakage.
    """

    def __init__(self, config_path: str | None = None, *,
                 out_root: str = "results/research/_spine_entries") -> None:
        import os
        if config_path:
            self._config_path = config_path
        elif "RESEARCH_SPINE_CONFIG" in os.environ:
            self._config_path = os.environ["RESEARCH_SPINE_CONFIG"]
        else:
            raise ConfigKeyMissingError(
                ["RESEARCH_SPINE_CONFIG"], section="env", consumer=_CONSUMER,
            )
        self._out_root = Path(out_root)
        # cache keyed by (instrument, prod_version) so v2 and v4 entries coexist in one process.
        self._cache: dict[tuple[str, str, str], dict[int, SpineEntry]] = {}
        self._spine_cfg: dict | None = None

    # -- config (lazy) --------------------------------------------------------
    def _cfg(self) -> dict:
        if self._spine_cfg is None:
            self._spine_cfg = json.loads(Path(self._config_path).read_text(encoding="utf-8"))
        return self._spine_cfg

    def _spine_block(self) -> dict:
        return require_section(self._cfg(), "spine", consumer=_CONSUMER)

    def _resolve_version(self) -> str:
        """The production registry version to measure (spine.prod_version).

        The explicit value "ACTIVE" means the version `configs/production/ACTIVE_VERSION` names at run
        time (owner ruling 2026-11-21: research follows the latest version); it is resolved here, once,
        and the resolved name is what the run records. Any other value is a pinned version name."""
        v = str(require(
            self._spine_block(), "prod_version",
            section_name="spine", consumer=_CONSUMER,
        ))
        if v == "ACTIVE":
            from config_layer.production_config import get_active_version
            return get_active_version()
        return v

    def _config_overrides(self) -> dict:
        """spine.config_overrides: {"section.key": value} replaced in the measured version, in memory,
        for this arm only (config_layer.production_config.config_overrides). Absent = none."""
        ov = self._spine_block().get("config_overrides")
        if ov is None:
            return {}
        if not isinstance(ov, dict) or not ov:
            raise ValueError(f"{_CONSUMER}: spine.config_overrides must be a non-empty object or absent")
        return {str(k): v for k, v in ov.items()}

    def _override_tag(self) -> str:
        ov = self._config_overrides()
        if not ov:
            return ""
        import hashlib
        return "__ov" + hashlib.sha256(json.dumps(ov, sort_keys=True).encode()).hexdigest()[:8]

    def _resolve_csv(self, instrument: str) -> str:
        pins = _CSV_PINS.get()
        if pins is not None:                       # envelope run: the pinned window or nothing
            if instrument not in pins:
                raise KeyError(
                    f"ProductionSpineSource: no pinned window for {instrument!r}; this run's source covers "
                    f"{sorted(pins)}. A study run has one source per instrument (no universe fallback).")
            return str(pins[instrument])
        uni = require_all(
            require_section(self._cfg(), "universe", consumer=_CONSUMER),
            ["data_dir", "pattern"],
            section_name="universe", consumer=_CONSUMER,
        )
        data_dir = Path(uni["data_dir"])
        pattern = uni["pattern"]
        for p in sorted(data_dir.glob(pattern)):
            if p.stem.split("_")[0] == instrument:
                return str(p)
        # Convention fallback: data/<INSTRUMENT>_M15.csv
        fallback = data_dir / f"{instrument}_M15.csv"
        if fallback.exists():
            return str(fallback)
        raise FileNotFoundError(
            f"ProductionSpineSource: no CSV for {instrument} under {data_dir}/{pattern}")

    # -- public ---------------------------------------------------------------
    def entries(self, instrument: str) -> dict[int, SpineEntry]:
        key = (instrument, self._resolve_version() + self._override_tag(),
               str(Path(self._resolve_csv(instrument)).resolve()))
        if key not in self._cache:
            self._cache[key] = self._compute_entries(instrument, self._resolve_version())
        return self._cache[key]

    # -- the spine run (local-scope imports: the only research→spine coupling) -
    def _compute_entries(self, instrument: str, version: str) -> dict[int, SpineEntry]:
        # Imported here (not module-top) to keep import-time isolation and mirror the
        # established `from runtime.backtest_v2 import CandleLoader` primitive pattern.
        import config_layer.production_config as _pc
        import runtime.backtest_v2 as _bt

        spine_block = self._spine_block()
        csv_path = self._resolve_csv(instrument)
        _vtag = _safe_name(version) + self._override_tag()
        out_dir = self._out_root / f"{instrument}__{_vtag}"
        if _CSV_PINS.get() is not None:            # a window run must never overwrite a full-corpus entry cache
            out_dir = self._out_root / f"{instrument}__{_vtag}__{_safe_name(Path(csv_path).stem)}"
        out_dir.mkdir(parents=True, exist_ok=True)

        # Measure the REQUESTED registry version without touching the governance pointer
        # (ACTIVE_VERSION). get_prod_section / get_full_config_dict / from_prod_config read the
        # module-global PROD_VERSION at call time, so set it (in both modules — backtest_v2
        # binds its own copy for trade-record stamping) for the run, then restore in finally.
        _pc_prev, _bt_prev = _pc.PROD_VERSION, _bt.PROD_VERSION
        _crt = logging.getLogger("CRT")
        _crt_prev = _crt.level
        _crt.setLevel(logging.ERROR)   # spine is deterministic (invariant #1); silence its noise
        _ov = self._config_overrides()
        _stack = contextlib.ExitStack()
        if _ov:
            _stack.enter_context(_pc.config_overrides(version, _ov))
        try:
            _pc.PROD_VERSION = version
            _bt.PROD_VERSION = version
            crt_cfg = _pc.load_prod_config_from_registry(version, instrument)
            cfg = _bt.BacktestConfig.from_prod_config(
                instrument=instrument,
                pip_size=_bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
                crt_config=crt_cfg,
                scorer_mode="calibrated",
                allow_router_crt_config=False,
                strategy_id="",
            )
            cfg.scorer_mode = require(
                spine_block, "scorer_mode", section_name="spine", consumer=_CONSUMER,
            )
            # CH-timeframe-ssot-v2: a spine run on non-M15 data must DECLARE its timeframe and a gap-reset limit
            # longer than one bar (FeaturePipeline and the backtest refuse the production file's M15 declaration on
            # an H1/H4 stream). Optional pair: absent = the production file's own timeframe and gap (M15 runs unchanged).
            _tf = spine_block.get("timeframe")
            if _tf is not None:
                from features.calendar_periods import BAR_MINUTES
                if _tf not in BAR_MINUTES:
                    raise ValueError(f"ProductionSpineSource: spine.timeframe={_tf!r} is not one of {sorted(BAR_MINUTES)}")
                _gap_bars = int(require(spine_block, "gap_reset_bars", section_name="spine", consumer=_CONSUMER))
                cfg.timeframe = _tf
                cfg.gap_reset_minutes = _gap_bars * BAR_MINUTES[_tf]   # bars held constant (Program 3A BAR_COUNT_CONSTANT)
            loader = _bt.CandleLoader(csv_path, instrument)
            runner = _bt.BacktestRunner(cfg, csv_path=csv_path, overrides={"_spine_adapter": "1"})
            runner.run(loader.stream(), loader.count(), str(out_dir))
        finally:
            _stack.close()
            _pc.PROD_VERSION = _pc_prev
            _bt.PROD_VERSION = _bt_prev
            _crt.setLevel(_crt_prev)

        # ReportWriter nests output under a run-scoped subdir (run_<RUN_ID>_<instrument>/),
        # so locate the trades artifact recursively and take the most recent.
        trades = sorted(out_dir.rglob(f"{instrument}_trades.csv"), key=lambda p: p.stat().st_mtime)
        if not trades:
            log.warning("ProductionSpineSource: no trades CSV found under %s for %s", out_dir, instrument)
            return {}
        return self._parse_trades(trades[-1], instrument)

    def _parse_trades(self, path: Path, instrument: str) -> dict[int, SpineEntry]:
        out: dict[int, SpineEntry] = {}
        if not path.exists():
            log.warning("ProductionSpineSource: no trades written for %s (%s)", instrument, path)
            return out
        # Which planned target defines the reward distance. The spine scales out (tp1=1R first
        # target, tp2=2R full target); single-TP research can't replicate scale-out, so we pick
        # one lens. Default tp2 keeps the spine in the same 2R regime as the toy hypotheses.
        tp_col = require(
            self._spine_block(), "tp_target", section_name="spine", consumer=_CONSUMER,
        )
        if tp_col not in ("tp1", "tp2"):
            raise ValueError(
                f"ProductionSpineSource: spine.tp_target={tp_col!r} is not tp1 or tp2"
            )
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    direction = _normalize_direction(row["direction"])
                except KeyError:
                    continue
                if direction is None:
                    continue
                try:
                    candle_idx = int(float(row["candle_idx"]))        # 1-based stream position
                    entry = float(row["entry_raw"])
                    sl = float(row["sl"])
                    tp = float(row[tp_col])
                except (KeyError, ValueError):
                    continue
                risk = abs(entry - sl)
                reward = abs(tp - entry)
                if risk <= 0.0 or reward <= 0.0:
                    continue
                research_index = candle_idx - 1                        # see INDEX CONTRACT
                out[research_index] = SpineEntry(
                    entry_index=research_index, entry=entry, direction=direction,
                    risk_distance=risk, reward_distance=reward,
                    timestamp=row.get("opened_at", ""),
                    meta={
                        "sl": sl, "tp_target": tp_col, "tp": tp,
                        "tp1": _safe_float(row.get("tp1")),
                        "tp2": _safe_float(row.get("tp2")),
                        "backtest_exit_reason": row.get("exit_reason", ""),
                        "backtest_pnl_rr_net": _safe_float(row.get("pnl_rr_net")),
                        "risk_score": _safe_float(row.get("risk_score")),
                        "session": row.get("session", ""),
                    },
                )
        log.info("ProductionSpineSource: %s -> %d spine entries", instrument, len(out))
        return out


def _safe_float(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _safe_name(s: str) -> str:
    """Filesystem-safe slug for a version string (which may contain spaces / punctuation)."""
    return re.sub(r"[^0-9A-Za-z._-]+", "_", str(s)).strip("_")
