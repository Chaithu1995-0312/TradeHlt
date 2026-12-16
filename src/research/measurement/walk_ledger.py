"""walk_ledger.py — stamped Parquet cache of walk results (POPULATION tier).

What it is. One row per (priceable bar x LONG/SHORT) for ONE geometry: entry = the decision
bar's close, stop = `stop_atr` x risk below/above it, target = `target_r` R away, walked over
the next `horizon` bars by the walk authority (`forward_walk.walk_prices` + `level_touches`,
CLAUDE.md §3.5). It is the F-086 every-bar population, computed once and stored, so a control
(`long_only`, `random_entry`) or a cross-thesis question is a row selection, not a re-walk.

What it is NOT. A cache, not a source and not evidence: bars still come from the Corpus SSOT
(`data_ingestion.corpus_store.load`); the ledger carries no identity of its own, can be
deleted and regenerated (`RECOMPUTE != RECOVER`), and a number read from it enters a finding
only through a measurement contract. Gross R, no cost model, no authority (§6.5).

NEVER STALE (same FRESH / STALE / ABSENT contract as `utils.parquet_store`). The manifest pins
every input a row depends on, and a reader refuses a ledger whose stamp no longer matches:

  corpus     sha256 of the source bytes + clock id + row count (the bytes consumed)
  walk code  sha256 of `forward_walk.py` and of THIS file (line endings normalised, so a
             CRLF/LF checkout does not flip it); an edit to either invalidates every ledger
  geometry   `PopulationSpec` (stop/target/levels/horizon/exit model/tie-break/adverse fill)
  risk       basis label + sha256 of the producing source + the configured period, and the
             sha256 of the risk array actually used

Files (results/ is gitignored):
  results/walk_ledger/<INSTR>_<TF>/population_<key16>.parquet   immutable, named by full key
  results/walk_ledger/<INSTR>_<TF>/population_<slot>.json        pointer manifest (current key)
A superseded parquet is left on disk (named by its own key); only the pointer moves.

Use:
  ledger = ensure(corpus, PopulationSpec())          # build if not FRESH, else read
  python -m research.measurement.walk_ledger status|build --csv data/mt5/XAUUSD_M15.csv
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

import numpy as np
import pandas as pd

from research.measurement.forward_walk import AdverseFill, level_touches, walk_prices

# `research.measurement` re-exports a FUNCTION named forward_walk, which shadows the submodule
# attribute; resolve the module itself through sys.modules (only its file path is needed).
_FW_FILE = Path(sys.modules[walk_prices.__module__].__file__)
from research.oracle.labeler import Bar
from utils.parquet_store import ABSENT, FRESH, STALE

KIND = "population"
# No separate schema-version symbol: the stamp pins the sha256 of this module, so a column or
# row-logic change is a different ledger by construction (and needs no schema registry entry).
_ROOT = Path(__file__).resolve().parents[3]
# Where ledgers live. A DERIVED artifact tree (never a corpus); `read` names it in its path
# expression so `corpus_read_lint` classifies the parquet read as DERIVED, not as a corpus read.
LEDGER_REL = "results/walk_ledger"
_DIRECTIONS = ("long", "short")


class LedgerError(RuntimeError):
    """Base class: the ledger cannot be served."""


class LedgerStaleError(LedgerError):
    """A ledger exists but its stamp no longer matches the inputs. Rebuild, never read."""


class LedgerAbsentError(LedgerError):
    """No ledger has been built for this corpus/geometry."""


# ── Geometry ────────────────────────────────────────────────────────────────────

@dataclasses.dataclass(frozen=True)
class PopulationSpec:
    """The geometry every row of one ledger shares. Part of the stamp."""

    stop_atr: float = 1.0                    # stop distance = stop_atr x risk-source value (1R)
    target_r: float = 2.0                    # walked target (production TP2 object), in R
    levels_r: tuple = (1.0, 1.5, 2.0, 3.0)   # first-touch levels recorded per row
    horizon: int = 40                        # bars walked after the entry bar
    exit_model: str = "intrabar_fixed"
    tie_break: str = "production"            # stop first on a shared bar
    stop_slippage: float = 0.0               # AdverseFill.stop_slippage (price units)
    model_gaps: bool = True                  # AdverseFill.model_gaps (SEM-016)
    entry_rule: str = "decision_close"       # entry = close of the decision bar (recorded, fixed)

    def __post_init__(self) -> None:
        if not (math.isfinite(self.stop_atr) and self.stop_atr > 0):
            raise ValueError(f"PopulationSpec.stop_atr must be > 0 (got {self.stop_atr})")
        if not (math.isfinite(self.target_r) and self.target_r > 0):
            raise ValueError(f"PopulationSpec.target_r must be > 0 (got {self.target_r})")
        lv = tuple(float(x) for x in self.levels_r)
        if not lv or any(x <= 0 for x in lv) or list(lv) != sorted(set(lv)):
            raise ValueError(f"PopulationSpec.levels_r must be positive, ascending, unique: {lv}")
        if float(self.target_r) not in lv:
            raise ValueError("PopulationSpec.levels_r must contain target_r so the target's "
                             "production fill bar is recorded")
        if int(self.horizon) < 1:
            raise ValueError("PopulationSpec.horizon must be >= 1")
        if self.entry_rule != "decision_close":
            raise ValueError("only entry_rule='decision_close' is supported")
        object.__setattr__(self, "levels_r", lv)

    def identity(self) -> dict:
        d = dataclasses.asdict(self)
        d["levels_r"] = list(self.levels_r)
        return d

    @property
    def adverse(self) -> AdverseFill:
        return AdverseFill(stop_slippage=float(self.stop_slippage), model_gaps=bool(self.model_gaps))


def level_label(level_r: float) -> str:
    """Column stem of a level: 1.0 -> '1', 1.5 -> '1p5'."""
    return f"{float(level_r):g}".replace(".", "p")


# ── Risk source (the 1R unit) ───────────────────────────────────────────────────

@dataclasses.dataclass(frozen=True)
class RiskSource:
    """Where the per-bar risk unit comes from. `compute(corpus, raw)` returns one price-unit
    value per row of `raw` (NaN where the source cannot price a bar). `descriptor` goes in the
    stamp, so changing the producing code or its configured period makes a ledger STALE."""

    basis: str
    descriptor: dict
    compute: Callable[[Any, pd.DataFrame], np.ndarray]


def _file_sha256_normalized(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def walk_authority_hash() -> str:
    """sha256 of the walk authority's source (`forward_walk.py`), line endings normalised."""
    return _file_sha256_normalized(_FW_FILE)


def ledger_code_hash() -> str:
    """sha256 of this module (the row-building logic), line endings normalised."""
    return _file_sha256_normalized(Path(__file__))


def _pipeline_atr(corpus: Any, raw: pd.DataFrame) -> np.ndarray:
    """FM-074 `atr_14_raw` (price-unit ATR) read DIRECTLY from the FeaturePipeline, aligned to
    `raw` by timestamp. The pipeline drops its own warmup rows, so early bars stay NaN."""
    if "atr_14_raw" in raw.columns:
        # a higher-timeframe projection already carries the pipeline's ATR for ITS candles
        # (`research.bar_pipeline.htf.build_htf_frame`), computed per candle, never from M15
        return raw["atr_14_raw"].to_numpy(dtype="float64")

    from features.feature_pipeline import FeaturePipeline

    ts = pd.to_datetime(raw["timestamp"])
    if ts.duplicated().any():
        raise LedgerError("walk_ledger: duplicate timestamps in the corpus frame")
    enriched, _ = FeaturePipeline(
        raw[["timestamp", "open", "high", "low", "close", "volume"]].copy(),
        calendar=corpus.calendar, timeframe=corpus.timeframe).run()
    atr = pd.Series(enriched["atr_14_raw"].to_numpy(dtype="float64"),
                    index=pd.DatetimeIndex(pd.to_datetime(enriched["timestamp"])))
    if atr.index.duplicated().any():
        raise LedgerError("walk_ledger: duplicate timestamps in the pipeline frame")
    return atr.reindex(pd.DatetimeIndex(ts)).to_numpy(dtype="float64")


def pipeline_risk_source() -> RiskSource:
    """The default: price-unit ATR from the feature pipeline, stamped with the pipeline's own
    source hash and its configured ATR period (a period change moves every row)."""
    from config_layer.production_config import get_prod_section

    fp = Path(_ROOT / "src" / "features" / "feature_pipeline.py")
    period = int(get_prod_section("feature_pipeline")["atr_period"])
    return RiskSource(
        basis="atr_14_raw",
        descriptor={"pipeline_sha256": _file_sha256_normalized(fp), "atr_period": period},
        compute=_pipeline_atr)


# ── Higher-timeframe projection of an admitted corpus ───────────────────────────

class HtfProjection:
    """H1/H4/D1 candles of an admitted M15 corpus, shaped like a corpus for this module.

    The native HTF files (data/mt5/XAUUSD_H4.csv ...) are FORENSIC / NOT_ADMITTED: the Corpus
    SSOT refuses them. An HTF candle is a projection of the admitted M15 bytes on the
    instrument's market calendar, built by the repo's one merging authority
    (`research.bar_pipeline.htf.build_htf_frame` -> `research.resample.resample`), with the
    pipeline's per-candle price-unit ATR. Nothing is re-derived here.

    Identity: `sha256` covers the parent's bytes, the rule, the calendar and the source of the
    resampler and the HTF builder, so a change to any of them makes a ledger built on the
    projection STALE. `n_rows` is the SOURCE rows consumed; `frame_rows` is the candle count.
    """

    def __init__(self, parent: Any, rule: str = "H4") -> None:
        from research import resample as _rs
        from research.bar_pipeline import htf as _htf

        if rule not in ("H1", "H4", "D1"):
            raise ValueError(f"HtfProjection: unsupported rule {rule!r}")
        if str(parent.timeframe).upper() != "M15":
            raise LedgerError(f"HtfProjection: parent must be an M15 corpus (got {parent.timeframe})")
        self.parent, self.rule = parent, rule
        self.instrument = parent.instrument
        self.timeframe = rule
        self.dataset_id = None
        self.clock = getattr(parent, "clock", None)
        self.n_rows = int(parent.n_rows)
        self.calendar = parent.calendar
        cal = self.calendar
        self.sha256 = hashlib.sha256(_canonical({
            "parent_sha256": str(parent.sha256), "rule": rule,
            "calendar": dataclasses.asdict(cal) if dataclasses.is_dataclass(cal) else repr(cal),
            "resample_sha256": _file_sha256_normalized(Path(_rs.__file__)),
            "htf_sha256": _file_sha256_normalized(Path(_htf.__file__)),
        }).encode("utf-8")).hexdigest()
        self.identity = f"derived:{rule}:{parent.identity}"
        self.stats: dict = {}
        self._frame: Optional[pd.DataFrame] = None

    def frame(self, **_kw: Any) -> pd.DataFrame:
        if self._frame is None:
            from config_layer.crt_engine_v2 import Candle
            from research.bar_pipeline.htf import build_htf_frame

            raw = self.parent.frame(parse_dates=["timestamp"]).reset_index(drop=True)
            candles = [Candle(timestamp=t, open=float(o), high=float(h), low=float(lo),
                              close=float(c), volume=float(v), index=i)
                       for i, (t, o, h, lo, c, v) in enumerate(zip(
                           raw["timestamp"], raw["open"], raw["high"], raw["low"],
                           raw["close"], raw["volume"]))]
            frame, stats = build_htf_frame(candles, self.rule, self.calendar)
            if not str(stats.get("features", "")).startswith("OK") or "atr_14_raw" not in frame:
                raise LedgerError(f"HtfProjection: {self.rule} features unavailable ({stats})")
            for col in ("timestamp", "available_at"):
                t = pd.to_datetime(frame[col])
                frame[col] = t.dt.tz_convert("UTC").dt.tz_localize(None) if t.dt.tz is not None else t
            self.stats, self._frame = stats, frame.reset_index(drop=True)
        return self._frame.copy()

    @property
    def frame_rows(self) -> int:
        return len(self.frame())


# ── Build (pure) ────────────────────────────────────────────────────────────────

def _opt_int(v: Optional[int]):
    return pd.NA if v is None else int(v)


def _opt_bool(v: Optional[bool]):
    return pd.NA if v is None else bool(v)


def build_population(raw: pd.DataFrame, risk: Sequence[float], spec: PopulationSpec) -> pd.DataFrame:
    """Walk every priceable bar x both directions. Pure: no IO, no config.

    `raw` needs timestamp/open/high/low/close with a 0..n-1 index; `risk[i]` is the 1R distance
    in price units for a decision at bar i (NaN/<=0 = not priceable). A row needs at least one
    bar after the entry bar; fewer than `horizon` -> `censored` (the walk saw a short future).
    """
    n = len(raw)
    risk = np.asarray(risk, dtype="float64")
    if len(risk) != n:
        raise ValueError(f"walk_ledger: risk has {len(risk)} values for {n} bars")
    o, h, l, c = (raw[k].to_numpy(dtype="float64") for k in ("open", "high", "low", "close"))
    ts = pd.to_datetime(raw["timestamp"]).to_numpy()
    bars = [Bar(high=float(h[i]), low=float(l[i]), close=float(c[i]), open=float(o[i]), index=i)
            for i in range(n)]
    adverse = spec.adverse
    levels = spec.levels_r
    labels = [level_label(x) for x in levels]
    hz = int(spec.horizon)
    # a projected (HTF) frame also says how many base bars formed the entry candle and when
    # that candle was complete; carried per row when present, absent for a native corpus
    kids = raw["n_children"].to_numpy() if "n_children" in raw.columns else None
    avail = pd.to_datetime(raw["available_at"]).to_numpy() if "available_at" in raw.columns else None

    cols: dict[str, list] = {k: [] for k in (
        "bar_index", "ts", "direction", "entry", "risk", "outcome", "rr", "r_nominal",
        "exit_price", "exit_bar", "stop_level", "gapped", "mfe_exit_r", "mae_exit_r",
        "mfe_h_r", "mae_h_r", "bars_walked", "censored", "stop_bar", "stop_gap")}
    if kids is not None:
        cols["entry_children"] = []
    if avail is not None:
        cols["decision_at"] = []
    for lb in labels:
        for suffix in ("bar", "gap", "order", "fill"):
            cols[f"r{lb}_{suffix}"] = []

    for i in range(n - 1):
        rk = risk[i]
        if not (math.isfinite(rk) and rk > 0):
            continue
        entry = float(c[i])
        fut = bars[i + 1:i + 1 + hz]
        for d in _DIRECTIONS:
            sgn = 1.0 if d == "long" else -1.0
            sl = entry - sgn * rk                 # rk is already stop_atr x risk-source value (1R)
            tp = entry + sgn * spec.target_r * rk
            pw = walk_prices(d, entry, sl, tp, fut, entry_index=i, risk_distance=rk,
                             max_forward=hz, exit_model=spec.exit_model,
                             adverse_fill=adverse, tie_break=spec.tie_break)
            t = level_touches(d, entry, rk, fut, levels, entry_index=i, max_forward=hz,
                              stop_r=-1.0, caller="walk_ledger")
            oc = pw.outcome
            cols["bar_index"].append(i)
            cols["ts"].append(ts[i])
            cols["direction"].append(d)
            cols["entry"].append(entry)
            cols["risk"].append(float(rk))
            cols["outcome"].append(oc.outcome)
            # exact realized R from the exit price (Outcome.rr_achieved is rounded to 4 dp);
            # every row has >= 1 future bar, so exit_price is never None here
            rr = sgn * (float(pw.exit_price) - entry) / rk
            cols["rr"].append(rr)
            cols["r_nominal"].append(float(spec.target_r) if oc.outcome == "TP_HIT"
                                     else -1.0 if oc.outcome == "SL_HIT" else rr)
            cols["exit_price"].append(np.nan if pw.exit_price is None else float(pw.exit_price))
            cols["exit_bar"].append(int(oc.duration_candles))
            cols["stop_level"].append(float(pw.stop_level))
            cols["gapped"].append(bool(pw.gapped))
            cols["mfe_exit_r"].append(float(oc.mfe) / rk)
            cols["mae_exit_r"].append(float(oc.mae) / rk)
            cols["mfe_h_r"].append(float(t.mfe) / rk)
            cols["mae_h_r"].append(float(t.mae) / rk)
            cols["bars_walked"].append(int(t.bars_walked))
            cols["censored"].append(bool(t.bars_walked < hz))
            cols["stop_bar"].append(_opt_int(t.stop.bar))
            cols["stop_gap"].append(_opt_bool(t.stop.gapped))
            if kids is not None:
                cols["entry_children"].append(int(kids[i]))
            if avail is not None:
                cols["decision_at"].append(avail[i])
            for lb, lt in zip(labels, t.levels):
                cols[f"r{lb}_bar"].append(_opt_int(lt.bar))
                cols[f"r{lb}_gap"].append(_opt_bool(lt.gapped))
                cols[f"r{lb}_order"].append(lt.order)
                cols[f"r{lb}_fill"].append(bool(lt.production_fill))

    frame = pd.DataFrame(cols)
    frame["bar_index"] = frame["bar_index"].astype("int32")
    for k in ("exit_bar", "bars_walked"):
        frame[k] = frame[k].astype("int32")
    for k in [c_ for c_ in frame.columns if c_.endswith("_bar") and c_.startswith("r")] + ["stop_bar"]:
        frame[k] = frame[k].astype("Int32")
    for k in [c_ for c_ in frame.columns if c_.endswith("_gap")]:
        frame[k] = frame[k].astype("boolean")
    return frame


# ── Stamp ───────────────────────────────────────────────────────────────────────

def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def _corpus_ref(corpus: Any) -> dict:
    clock = getattr(corpus, "clock", None)
    return {
        "identity": str(corpus.identity),
        "dataset_id": getattr(corpus, "dataset_id", None),
        "sha256": str(corpus.sha256),
        "instrument": str(corpus.instrument),
        "timeframe": str(corpus.timeframe),
        "n_rows": int(corpus.n_rows),
        "clock_id": getattr(clock, "clock_id", None),
    }


def stamp_fields(corpus: Any, spec: PopulationSpec, risk_source: RiskSource, *, risk_values=None) -> dict:
    """Everything a row depends on. Equal stamp_fields => the ledger is valid for these inputs."""
    c = _corpus_ref(corpus)
    if risk_values is None:
        risk_values = risk_source.compute(corpus, corpus.frame())
    risk_array = np.nan_to_num(np.asarray(risk_values, dtype="float64"), nan=-1.0)
    return {
        "kind": KIND,
        "corpus_sha256": c["sha256"],
        "corpus_clock_id": c["clock_id"],
        "corpus_n_rows": c["n_rows"],
        "walk_authority_sha256": walk_authority_hash(),
        "ledger_code_sha256": ledger_code_hash(),
        "spec": spec.identity(),
        "risk_basis": risk_source.basis,
        "risk_source": risk_source.descriptor,
        "risk_array_sha256": hashlib.sha256(risk_array.tobytes()).hexdigest(),
    }


def stamp_key(fields: dict) -> str:
    return hashlib.sha256(_canonical(fields).encode("utf-8")).hexdigest()


def _slot(corpus: Any, spec: PopulationSpec, risk_source: RiskSource) -> str:
    """Stable per (corpus file identity x geometry x risk basis): the pointer's name. A changed
    corpus/walk/code changes the KEY (-> STALE) but not the slot, so staleness is detectable."""
    return hashlib.sha256(_canonical({
        "kind": KIND, "instrument": str(corpus.instrument), "timeframe": str(corpus.timeframe),
        "spec": spec.identity(), "risk_basis": risk_source.basis}).encode("utf-8")).hexdigest()[:16]


def ledger_dir(corpus: Any, root: "Path | str | None" = None) -> Path:
    base = Path(root) if root is not None else _ROOT / LEDGER_REL
    return base / f"{str(corpus.instrument).upper()}_{str(corpus.timeframe).upper()}"


def _paths(corpus: Any, spec: PopulationSpec, risk_source: RiskSource, key: str,
           root: "Path | str | None") -> tuple[Path, Path]:
    d = ledger_dir(corpus, root)
    return d / f"{KIND}_{key[:16]}.parquet", d / f"{KIND}_{_slot(corpus, spec, risk_source)}.json"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def status(corpus: Any, spec: PopulationSpec, risk_source: RiskSource, *,
           root: "Path | str | None" = None) -> tuple[str, str]:
    """(FRESH | STALE | ABSENT, reason). Recompute risk identity, never walk outcomes."""
    want = stamp_fields(corpus, spec, risk_source)
    key = stamp_key(want)
    pq_path, ptr_path = _paths(corpus, spec, risk_source, key, root)
    if not ptr_path.is_file():
        return ABSENT, f"no ledger pointer at {ptr_path}"
    try:
        manifest = json.loads(ptr_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return STALE, f"unreadable manifest: {exc}"
    have = manifest.get("stamp", {})
    if have != want:
        diff = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
        return STALE, f"stamp differs on: {', '.join(diff)}"
    target = ptr_path.parent / str(manifest.get("parquet", pq_path.name))
    if not target.is_file():
        return ABSENT, f"manifest points at missing {target.name}"
    if _sha256_file(target) != manifest.get("parquet_sha256"):
        return STALE, "parquet bytes do not match the manifest sha256"
    return FRESH, "stamp matches"


# ── IO ──────────────────────────────────────────────────────────────────────────

def write(frame: pd.DataFrame, corpus: Any, spec: PopulationSpec, risk_source: RiskSource, *,
          risk: np.ndarray, meta: Optional[dict] = None,
          root: "Path | str | None" = None) -> dict:
    """Write the immutable parquet (named by key) and move the pointer manifest to it."""
    fields = stamp_fields(corpus, spec, risk_source, risk_values=risk)
    key = stamp_key(fields)
    pq_path, ptr_path = _paths(corpus, spec, risk_source, key, root)
    pq_path.parent.mkdir(parents=True, exist_ok=True)
    if not pq_path.is_file():
        tmp = pq_path.with_suffix(".parquet.tmp")
        frame.to_parquet(tmp, engine="pyarrow", index=False)
        tmp.replace(pq_path)
    risk_arr = np.nan_to_num(np.asarray(risk, dtype="float64"), nan=-1.0)
    manifest = {
        "stamp": fields,
        "key": key,
        "parquet": pq_path.name,
        "parquet_sha256": _sha256_file(pq_path),
        "parquet_bytes": pq_path.stat().st_size,
        "rows": int(len(frame)),
        "n_bars": int(corpus.n_rows),
        "n_priceable": int((np.asarray(risk, dtype="float64") > 0).sum()),
        "risk_array_sha256": hashlib.sha256(risk_arr.tobytes()).hexdigest(),
        "corpus": _corpus_ref(corpus),
        "built_at": datetime.now(timezone.utc).isoformat(),
        "cost_model": "none (gross R)",
        "authority": "none; a cache of walk results, not evidence",
        "meta": meta or {},
    }
    ptr_tmp = ptr_path.with_suffix(".json.tmp")
    ptr_tmp.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    ptr_tmp.replace(ptr_path)
    return manifest


def read(corpus: Any, spec: PopulationSpec, risk_source: RiskSource, *,
         root: "Path | str | None" = None, columns: Optional[Sequence[str]] = None) -> pd.DataFrame:
    """The ledger rows, only when FRESH. Refuses STALE/ABSENT (rebuild with `ensure`)."""
    state, why = status(corpus, spec, risk_source, root=root)
    if state == STALE:
        raise LedgerStaleError(f"walk ledger is STALE ({why}); rebuild with ensure()")
    if state != FRESH:
        raise LedgerAbsentError(f"walk ledger is {state} ({why}); build it with ensure()")
    key = stamp_key(stamp_fields(corpus, spec, risk_source))
    pq_path, _ = _paths(corpus, spec, risk_source, key, root)
    # Same location as `ledger_dir`, spelled in the call so the census sees a DERIVED path.
    return pd.read_parquet(
        (Path(root) if root is not None else _ROOT / LEDGER_REL) / pq_path.parent.name / pq_path.name,
        columns=list(columns) if columns else None)


def ensure(corpus: Any, spec: Optional[PopulationSpec] = None, *,
           risk_source: Optional[RiskSource] = None, root: "Path | str | None" = None,
           force: bool = False) -> pd.DataFrame:
    """Return the FRESH ledger, building it first when it is ABSENT or STALE."""
    spec = spec or PopulationSpec()
    risk_source = risk_source or pipeline_risk_source()
    if not force and status(corpus, spec, risk_source, root=root)[0] == FRESH:
        return read(corpus, spec, risk_source, root=root)
    raw = corpus.frame(parse_dates=["timestamp"]).reset_index(drop=True)
    expected = int(getattr(corpus, "frame_rows", corpus.n_rows))
    if len(raw) != expected:
        raise LedgerError(f"walk_ledger: frame has {len(raw)} rows, corpus says {expected}")
    unit = np.asarray(risk_source.compute(corpus, raw), dtype="float64")
    risk = unit * float(spec.stop_atr)
    frame = build_population(raw, risk, spec)
    meta = {"first_priceable_index": int(np.argmax(risk > 0)) if (risk > 0).any() else None,
            "directions": list(_DIRECTIONS), "bars": int(len(raw))}
    if "n_children" in raw.columns:
        meta["children_histogram"] = {str(k): int(v) for k, v in
                                      raw["n_children"].value_counts().sort_index().items()}
    if isinstance(corpus, HtfProjection):
        meta["projection"] = {"rule": corpus.rule, "parent_identity": str(corpus.parent.identity),
                              "parent_sha256": str(corpus.parent.sha256), "stats": corpus.stats}
    write(frame, corpus, spec, risk_source, risk=risk, meta=meta, root=root)
    return read(corpus, spec, risk_source, root=root)


# ── CLI ─────────────────────────────────────────────────────────────────────────

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("status", "build"))
    ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
    ap.add_argument("--instrument", default="")
    ap.add_argument("--timeframe", default="M15")
    ap.add_argument("--htf", default="", choices=("", "H1", "H4", "D1"),
                    help="build on the HTF projection of the admitted M15 corpus")
    ap.add_argument("--root", default=None)
    args = ap.parse_args(argv)

    from data_ingestion.corpus_store import load as corpus_load

    corpus = corpus_load(args.csv, args.instrument, args.timeframe)
    if args.htf:
        corpus = HtfProjection(corpus, args.htf)
    spec, src = PopulationSpec(), pipeline_risk_source()
    print(f"corpus {getattr(corpus, 'path', corpus.identity)} source_rows={corpus.n_rows} "
          f"sha256={corpus.sha256}")
    state, why = status(corpus, spec, src, root=args.root)
    print(f"ledger {state}: {why}")
    if args.action == "build":
        df = ensure(corpus, spec, risk_source=src, root=args.root)
        print(f"ledger rows={len(df)} cols={len(df.columns)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
