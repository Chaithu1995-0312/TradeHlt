"""Join clock-identical OHLCV corpora into one identified corpus (EPIC-87 / STORY-87.3).

Why: the 2-year XAUUSD M15 corpus ends 2026-05-21 and a later, separately reviewed file runs to
2026-10-06. The EPIC-87 train window (2024-05-22..2026-07-05) and holdout (2026-07-06..2026-10-06)
need one corpus with one identity (Corpus SSOT, F-119).

Rules (all fail closed):
- every parent is admitted through `corpus_store.load` (identity + configured clock) and carries
  the SAME `clock_id`; a parent without a clock is refused (F-120). Parents are admitted at
  identity level because a dated parent filename (`XAUUSD_M15_2026-04-20_to_...csv`) fails
  `validate_dataset`'s filename-symbol check; ordering is checked here instead, and the JOINED
  file, written under a plain `<SYMBOL>_<TF>.csv` name, must pass the full sequence-checked
  admission (`verify_joined`);
- parents share one header; each parent's timestamps strictly increase;
- rows are joined in SOURCE representation, so each output row is byte-equal to the row it came
  from and the joined file stays on the parents' clock;
- inside any range two parents both cover, they must hold the same timestamps AND byte-identical
  rows; one differing bar refuses the join (the overlap is the evidence the parents agree);
- the output is never overwritten, and a manifest beside it records parents, overlap and output.

Declaring the joined file's clock in `configs/data_provenance/ohlcv_clock_registry.json` is a
separate, explicit step (`declare_joined_clock`) that needs an attributable reviewer.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, Sequence

MANIFEST_SUFFIX = ".join_manifest.json"


class CorpusJoinError(ValueError):
    """A join that cannot be proven safe. Nothing is written."""


@dataclass(frozen=True)
class JoinPlan:
    header: str
    newline: str
    rows: tuple            # (timestamp_cell, line) in output order
    clock_id: str
    parents: tuple         # dicts: path, sha256, rows, source_start, source_end, clock_id
    overlaps: tuple        # dicts: parents, start, end, rows, identical
    instrument: str
    timeframe: str
    data: bytes = field(repr=False, default=b"")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()

    def manifest(self, out_path: "str | Path") -> dict:
        return {
            "kind": "corpus_join",
            "authority": "data_ingestion.corpus_join",
            "story": "STORY-87.3",
            "instrument": self.instrument,
            "timeframe": self.timeframe,
            "clock_id": self.clock_id,
            "representation": "SOURCE (parents' clock; canonical UTC is produced by corpus_store.load)",
            "parents": list(self.parents),
            "overlaps": list(self.overlaps),
            "output": {
                "path": _key(out_path),
                "sha256": self.sha256,
                "rows": len(self.rows),
                "source_start": self.rows[0][0] if self.rows else None,
                "source_end": self.rows[-1][0] if self.rows else None,
            },
        }


def _key(path) -> str:
    """Repo-relative POSIX path (the clock registry's key form), so manifests read the same anywhere."""
    from data_ingestion.clock_registry import normalize_key

    return normalize_key(path)


def _parse_ts(cell: str) -> datetime:
    from data_ingestion.ohlcv_schema import parse_ohlcv_timestamp

    return parse_ohlcv_timestamp(cell)


def _split(corpus) -> tuple:
    """(header, newline, [(ts_cell, parsed_ts, line)]) from a parent's SOURCE text."""
    text = corpus.source_text
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise CorpusJoinError(f"{corpus.path}: no data rows")
    header = lines[0]
    cols = [c.strip().strip('"').lower() for c in header.split(",")]
    if "timestamp" not in cols:
        raise CorpusJoinError(f"{corpus.path}: no timestamp column")
    t = cols.index("timestamp")
    out, previous = [], None
    for line in lines[1:]:
        cell = line.split(",")[t].strip()
        ts = _parse_ts(cell)
        if previous is not None and ts <= previous:
            raise CorpusJoinError(f"{corpus.path}: timestamps not strictly increasing at {cell}")
        out.append((cell, ts, line))
        previous = ts
    return header, newline, out


def plan_join(parents: Sequence["str | Path"], instrument: str, timeframe: str = "M15", *,
              load: Optional[Callable] = None) -> JoinPlan:
    """Prove the parents agree and build the joined rows in memory. Writes nothing."""
    if len(parents) < 2:
        raise CorpusJoinError("a join needs at least two parents")
    if load is None:
        from data_ingestion.corpus_store import load
    admitted = [load(p, instrument, timeframe, sequence_check=False) for p in parents]
    clocks = {c.clock.clock_id if c.clock else None for c in admitted}
    if None in clocks:
        raise CorpusJoinError("every parent needs a configured clock (F-120); one has none")
    if len(clocks) != 1:
        raise CorpusJoinError(f"parents are on different clocks: {sorted(clocks)}")
    split = [_split(c) for c in admitted]
    headers = {h for h, _, _ in split}
    if len(headers) != 1:
        raise CorpusJoinError(f"parents have different headers: {sorted(headers)}")
    newline = split[0][1]

    by_ts: dict = {}
    for k, (_, _, rows) in enumerate(split):
        for cell, ts, line in rows:
            by_ts.setdefault(ts, {})[k] = (cell, line)

    overlaps = []
    for a in range(len(split)):
        for b in range(a + 1, len(split)):
            lo = max(split[a][2][0][1], split[b][2][0][1])
            hi = min(split[a][2][-1][1], split[b][2][-1][1])
            if lo > hi:
                continue
            stamps = sorted(ts for ts in by_ts if lo <= ts <= hi)
            missing = [ts for ts in stamps if not {a, b} <= set(by_ts[ts])]
            differ = [ts for ts in stamps if {a, b} <= set(by_ts[ts]) and by_ts[ts][a][1] != by_ts[ts][b][1]]
            if missing or differ:
                first = (missing + differ)[:3]
                raise CorpusJoinError(
                    f"overlap {lo}..{hi} of {admitted[a].path} and {admitted[b].path} disagrees: "
                    f"{len(missing)} bar(s) in only one parent, {len(differ)} differing row(s); first {first}")
            overlaps.append({"parents": [_key(admitted[a].path), _key(admitted[b].path)],
                             "start": by_ts[stamps[0]][a][0], "end": by_ts[stamps[-1]][a][0],
                             "rows": len(stamps), "identical": True})

    rows = []
    for ts in sorted(by_ts):
        k = min(by_ts[ts])
        rows.append(by_ts[ts][k])
    data = (split[0][0] + newline + newline.join(line for _, line in rows) + newline).encode("utf-8")
    return JoinPlan(
        header=split[0][0], newline=newline, rows=tuple(rows), clock_id=clocks.pop(),
        parents=tuple({"path": _key(c.path), "sha256": c.sha256, "rows": c.n_rows,
                       "source_start": c.source_start, "source_end": c.source_end,
                       "clock_id": c.clock.clock_id} for c in admitted),
        overlaps=tuple(overlaps), instrument=instrument, timeframe=timeframe, data=data)


def write_join(plan: JoinPlan, out_path: "str | Path") -> dict:
    """Write the joined CSV and its manifest. Refuses to overwrite either."""
    out = Path(out_path)
    manifest_path = out.with_name(out.name + MANIFEST_SUFFIX)
    if out.exists() or manifest_path.exists():
        raise CorpusJoinError(f"{out} or its manifest already exists; a join never overwrites")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("xb") as fh:
        fh.write(plan.data)
    manifest = plan.manifest(out)
    manifest["created_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with manifest_path.open("x", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    return manifest


def verify_joined(out_path: "str | Path", manifest: dict, *, load: Optional[Callable] = None):
    """Full sequence-checked admission of the joined file; its identity must equal the manifest."""
    if load is None:
        from data_ingestion.corpus_store import load
    corpus = load(out_path, manifest["instrument"], manifest["timeframe"], sequence_check=True)
    if corpus.sha256 != manifest["output"]["sha256"] or corpus.n_rows != manifest["output"]["rows"]:
        raise CorpusJoinError(f"{out_path}: admitted bytes differ from the join manifest")
    if (corpus.clock.clock_id if corpus.clock else None) != manifest["clock_id"]:
        raise CorpusJoinError(f"{out_path}: admitted clock differs from the parents' clock")
    return corpus


def declare_derived_clock(path: "str | Path", *, sha256: str, clock_id: str, parents: list, note: str,
                          reviewed_by: str, registry: Optional[Path] = None):
    """Add one clock record for a file derived from declared parents (a join, or a built timeframe).

    The record carries the parents' configured clock and an attributable reviewer. Refuses when the file's
    bytes no longer match `sha256`, when a record already exists, or when the clock is not configured."""
    from data_ingestion import clock_registry as cr

    if not reviewed_by.strip():
        raise CorpusJoinError("a clock declaration needs an attributable reviewer")
    sha = cr.sha256_file(Path(path))
    if sha != sha256:
        raise CorpusJoinError(f"{path}: bytes changed since it was derived (sha {sha[:12]}..)")
    records = cr.load_registry(registry)
    key = cr.normalize_key(path)
    if key in records:
        raise CorpusJoinError(f"{key} already has a clock record")
    clock = cr.load_clocks(registry).get(clock_id)
    if clock is None:
        raise CorpusJoinError(f"clock {clock_id!r} is not configured")
    names = ", ".join(f"{p['path']} ({p['sha256'][:12]})" for p in parents)
    records[key] = cr.ClockRecord(
        path=key, sha256=sha, timezone="", user_reviewed=True, reviewed_by=reviewed_by,
        reviewed_at=cr.utcnow_iso(), notes=f"{note}; parents {names}; clock inherited from the parents.",
        provider=clock.provider, broker=clock.broker, clock_id=clock_id)
    cr.save_registry(records, registry)
    return records[key]


def declare_joined_clock(out_path: "str | Path", manifest: dict, *, reviewed_by: str,
                         registry: Optional[Path] = None):
    """Add the joined file's clock record: the parents' configured clock, attributed to a reviewer.

    Refuses when the file's bytes no longer match the manifest, or when a record already exists."""
    return declare_derived_clock(
        out_path, sha256=manifest["output"]["sha256"], clock_id=manifest["clock_id"], parents=manifest["parents"],
        note=(f"STORY-87.3 join; overlap rows byte-identical ({sum(o['rows'] for o in manifest['overlaps'])})"),
        reviewed_by=reviewed_by, registry=registry)
