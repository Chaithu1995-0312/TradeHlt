"""
gate.py — causal "similar past setups" score for CRT trade candidates (research only, SCR-551).

WHAT IT DOES
------------
Every candidate trade (a row of a backtest ``XAUUSD_trades.csv``) is turned into a vector of the
engine's own entry features (names listed in ``configs/research/setup_similarity.json``). A
candidate is scored by the distance-weighted mean net R (``pnl_rr_net``) of its k nearest PAST
candidates, where "past" means *their trade had already closed strictly before this one opened*.
The score can replace the static London/NY session filter (``replace_session_filter``) or sit on
top of it (``veto_only``).

NO LOOKAHEAD, BY CONSTRUCTION
-----------------------------
- A label enters the memory only once ``closed_at < opened_at`` of the candidate being scored
  (``SetupMemory.flush_until``); the vector store also filters on ``closed_ts`` at query time.
- The scaler (median / IQR per feature) is fitted once on the first ``scaler_fit_n`` labels in
  close order and then frozen. Until then — and until ``min_history`` labels exist — every mode
  falls back to the session filter (status COLD).
- Labels come from every candidate, taken or not. That is legitimate: a candidate's outcome is
  observable from price once its exit bar has printed, whether or not we traded it.

WHAT IT DOES NOT DO
-------------------
It is not wired into ``EngineRunner``, ``backtest_v2`` or any production config, and it writes
nothing but its own report. A dropped candidate could in reality have freed the slot for a setup
the engine skipped because a position was open; that counterfactual is not observable from a
trades file and is not modelled.

Backends: ``numpy`` (exact brute force) or ``chroma`` (ChromaDB in-memory collection, optional
import). ``auto`` picks chroma when importable. Both must return the same neighbours; the tests
check that.
"""
from __future__ import annotations

import json
import logging
import math
import uuid
from dataclasses import dataclass
from datetime import datetime, time, timezone
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

import numpy as np

logger = logging.getLogger("research.setup_similarity")

COLD = "COLD"
SCORED = "SCORED"

MODES = ("replace_session_filter", "veto_only")
BACKENDS = ("numpy", "chroma", "auto")
WEIGHTINGS = ("inverse", "uniform")

DEFAULT_CONFIG_PATH = Path("configs") / "research" / "setup_similarity.json"

_REQUIRED_KEYS = (
    "mode", "k", "min_history", "scaler_fit_n", "admit_threshold_r",
    "distance_weighting", "backend", "features", "direction_signed_features",
)


def _require(cfg: dict, key: str) -> Any:
    if key not in cfg:
        raise KeyError(f"setup_similarity config missing required key {key!r}")
    return cfg[key]


@dataclass(frozen=True)
class SimilarityConfig:
    mode: str
    k: int
    min_history: int
    scaler_fit_n: int
    admit_threshold_r: float
    distance_weighting: str
    backend: str
    features: tuple[str, ...]
    direction_signed_features: tuple[str, ...]

    @classmethod
    def from_dict(cls, cfg: dict) -> "SimilarityConfig":
        for key in _REQUIRED_KEYS:
            _require(cfg, key)
        out = cls(
            mode=str(cfg["mode"]),
            k=int(cfg["k"]),
            min_history=int(cfg["min_history"]),
            scaler_fit_n=int(cfg["scaler_fit_n"]),
            admit_threshold_r=float(cfg["admit_threshold_r"]),
            distance_weighting=str(cfg["distance_weighting"]),
            backend=str(cfg["backend"]),
            features=tuple(cfg["features"]),
            direction_signed_features=tuple(cfg["direction_signed_features"]),
        )
        if out.mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, not {out.mode!r}")
        if out.backend not in BACKENDS:
            raise ValueError(f"backend must be one of {BACKENDS}, not {out.backend!r}")
        if out.distance_weighting not in WEIGHTINGS:
            raise ValueError(f"distance_weighting must be one of {WEIGHTINGS}")
        if out.k < 1 or out.scaler_fit_n < 2 or out.min_history < max(out.k, out.scaler_fit_n):
            raise ValueError("need k >= 1, scaler_fit_n >= 2 and min_history >= max(k, scaler_fit_n)")
        unknown = set(out.direction_signed_features) - set(out.features)
        if unknown:
            raise ValueError(f"direction_signed_features not in features: {sorted(unknown)}")
        return out

    @classmethod
    def load(cls, path: Path | str = DEFAULT_CONFIG_PATH) -> "SimilarityConfig":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def with_overrides(self, **kw: Any) -> "SimilarityConfig":
        d = {f: getattr(self, f) for f in self.__dataclass_fields__}
        d.update(kw)
        return SimilarityConfig.from_dict(d)


@dataclass(frozen=True)
class Candidate:
    trade_id: str
    direction: int            # +1 LONG, -1 SHORT
    opened_at: datetime       # tz-aware UTC
    closed_at: datetime       # tz-aware UTC
    r: float                  # pnl_rr_net
    features: dict[str, float]
    session_ok: bool          # what the fallback (static session filter) would do


@dataclass(frozen=True)
class GateDecision:
    trade_id: str
    status: str               # COLD | SCORED
    score: Optional[float]
    n_neighbours: int
    admit: bool
    neighbour_ids: tuple[str, ...] = ()


def _to_utc(text: str) -> datetime:
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        raise ValueError(f"naive timestamp {text!r}: trades files carry +00:00")
    return dt.astimezone(timezone.utc)


def in_windows(ts: datetime, windows: Sequence[tuple[str, str]]) -> bool:
    """True if ts's UTC clock time is inside any [start, end] window (minute resolution, inclusive)."""
    t = ts.astimezone(timezone.utc).time().replace(second=0, microsecond=0)
    return any(time.fromisoformat(a) <= t <= time.fromisoformat(b) for a, b in windows)


def load_candidates(trades_csv: Path | str, features: Sequence[str], *,
                    session_ok_ids: Optional[set[datetime]] = None,
                    session_windows: Optional[Sequence[tuple[str, str]]] = None) -> list[Candidate]:
    """Read a backtest trades CSV into candidates, sorted by open time.

    session_ok is decided by ``session_ok_ids`` (the open times of a baseline run's trades: exact
    reproduction of the engine's own filter) when given, else by ``session_windows``.
    """
    if session_ok_ids is None and session_windows is None:
        raise ValueError("give session_ok_ids or session_windows for the fallback filter")
    out = []
    # the repo's existing trades-file reader (a backtest output, not a candle corpus)
    from governance.identity_chain import read_trades_csv
    for row in read_trades_csv(trades_csv):
        missing = [f for f in features if f not in row]
        if missing:
            raise KeyError(f"{trades_csv}: feature columns missing: {missing}")
        opened = _to_utc(row["opened_at"])
        feats = {}
        for f in features:
            v = row[f]
            feats[f] = float(v) if v not in ("", "nan", "NaN", "None") else float("nan")
        ok = opened in session_ok_ids if session_ok_ids is not None else in_windows(opened, session_windows)
        out.append(Candidate(
            trade_id=row["trade_id"],
            direction=1 if row["direction"].upper() == "LONG" else -1,
            opened_at=opened,
            closed_at=_to_utc(row["closed_at"]),
            r=float(row["pnl_rr_net"]),
            features=feats,
            session_ok=bool(ok),
        ))
    out.sort(key=lambda c: (c.opened_at, c.trade_id))
    return out


class SetupMemory:
    """Labels that have closed, a frozen robust scaler, and a k-NN search over scaled vectors."""

    def __init__(self, cfg: SimilarityConfig):
        self.cfg = cfg
        self._pending: list[Candidate] = []      # not yet closed as of the last flush
        self._labels: list[Candidate] = []       # closed, in close order
        self._raw: list[np.ndarray] = []
        self._center: Optional[np.ndarray] = None
        self._scale: Optional[np.ndarray] = None
        self._scaled: list[np.ndarray] = []
        self._backend = self._pick_backend(cfg.backend)
        self._collection = None

    @staticmethod
    def _pick_backend(name: str) -> str:
        if name == "numpy":
            return "numpy"
        try:
            import chromadb  # noqa: F401
            return "chroma"
        except Exception:
            if name == "chroma":
                raise ImportError("backend 'chroma' needs chromadb (pip install chromadb 'tokenizers<1')")
            return "numpy"

    @property
    def backend(self) -> str:
        return self._backend

    @property
    def frozen(self) -> bool:
        return self._scale is not None

    def __len__(self) -> int:
        return len(self._labels)

    def vector(self, c: Candidate) -> np.ndarray:
        signed = set(self.cfg.direction_signed_features)
        return np.array([c.features[f] * (c.direction if f in signed else 1) for f in self.cfg.features],
                        dtype=float)

    def submit(self, c: Candidate) -> None:
        """Queue a candidate; its label becomes visible only after its close time."""
        self._pending.append(c)

    def flush_until(self, t: datetime) -> None:
        """Move every pending label with closed_at < t into the memory, in close order."""
        ready = sorted((c for c in self._pending if c.closed_at < t), key=lambda c: (c.closed_at, c.trade_id))
        if not ready:
            return
        ids = {id(c) for c in ready}
        self._pending = [c for c in self._pending if id(c) not in ids]
        for c in ready:
            self._labels.append(c)
            self._raw.append(self.vector(c))
            if self.frozen:
                self._add_scaled([c], [self._apply(self._raw[-1])])
            elif len(self._labels) >= self.cfg.scaler_fit_n:
                self._freeze()

    def _freeze(self) -> None:
        m = np.vstack(self._raw[: self.cfg.scaler_fit_n])
        center = np.nanmedian(m, axis=0)
        q75, q25 = np.nanpercentile(m, [75, 25], axis=0)
        iqr = q75 - q25
        # a feature constant over the fit window carries no distance information yet: scale 1
        scale = np.where(np.isfinite(iqr) & (iqr > 0), iqr, 1.0)
        self._center = np.where(np.isfinite(center), center, 0.0)
        self._scale = scale
        self._add_scaled(self._labels, [self._apply(v) for v in self._raw])

    def _apply(self, raw: np.ndarray) -> np.ndarray:
        z = (raw - self._center) / self._scale
        return np.where(np.isfinite(z), z, 0.0)   # NaN feature -> the fit-window median

    def _add_scaled(self, cands: Sequence[Candidate], vecs: Sequence[np.ndarray]) -> None:
        self._scaled.extend(vecs)
        if self._backend == "chroma":
            if self._collection is None:
                import chromadb
                client = chromadb.EphemeralClient()
                # EphemeralClient shares one in-process store, and id() values get reused: use a uuid
                name = f"setup_similarity_{uuid.uuid4().hex}"
                self._collection = client.create_collection(name=name, embedding_function=None,
                                                            metadata={"hnsw:space": "l2"})
            self._collection.add(
                ids=[c.trade_id for c in cands],
                embeddings=[v.tolist() for v in vecs],
                metadatas=[{"closed_ts": c.closed_at.timestamp(), "r": c.r} for c in cands],
            )

    def neighbours(self, c: Candidate) -> list[tuple[Candidate, float]]:
        """k nearest closed labels (closed_at < c.opened_at), nearest first, with L2 distance."""
        if not self.frozen:
            return []
        q = self._apply(self.vector(c))
        cutoff = c.opened_at.timestamp()
        visible = [i for i, lab in enumerate(self._labels) if lab.closed_at.timestamp() < cutoff]
        if not visible:
            return []
        k = min(self.cfg.k, len(visible))
        if self._backend == "chroma":
            by_id = {self._labels[i].trade_id: self._labels[i] for i in visible}
            res = self._collection.query(query_embeddings=[q.tolist()], n_results=k,
                                         where={"closed_ts": {"$lt": cutoff}})
            # chroma's l2 distance is squared
            got = [(by_id[i], math.sqrt(max(d, 0.0))) for i, d in zip(res["ids"][0], res["distances"][0])]
            got.sort(key=lambda x: (x[1], x[0].trade_id))
            return got
        m = np.vstack([self._scaled[i] for i in visible])
        d = np.sqrt(((m - q) ** 2).sum(axis=1))
        order = sorted(range(len(visible)), key=lambda j: (d[j], self._labels[visible[j]].trade_id))[:k]
        return [(self._labels[visible[j]], float(d[j])) for j in order]


class SimilarityGate:
    def __init__(self, cfg: SimilarityConfig):
        self.cfg = cfg
        self.memory = SetupMemory(cfg)

    def decide(self, c: Candidate) -> GateDecision:
        self.memory.flush_until(c.opened_at)
        nb = self.memory.neighbours(c) if len(self.memory) >= self.cfg.min_history else []
        if not nb:
            return GateDecision(c.trade_id, COLD, None, 0, c.session_ok)
        if self.cfg.distance_weighting == "inverse":
            w = [1.0 / (1.0 + d) for _, d in nb]
        else:
            w = [1.0] * len(nb)
        score = math.fsum(wi * lab.r for wi, (lab, _) in zip(w, nb)) / math.fsum(w)
        passed = score > self.cfg.admit_threshold_r
        admit = passed if self.cfg.mode == "replace_session_filter" else (passed and c.session_ok)
        return GateDecision(c.trade_id, SCORED, score, len(nb), admit, tuple(lab.trade_id for lab, _ in nb))


def replay(candidates: Iterable[Candidate], cfg: SimilarityConfig) -> list[GateDecision]:
    """Walk candidates in open order; decide each, then queue its label for after its close."""
    gate = SimilarityGate(cfg)
    out = []
    for c in sorted(candidates, key=lambda c: (c.opened_at, c.trade_id)):
        out.append(gate.decide(c))
        gate.memory.submit(c)
    return out
