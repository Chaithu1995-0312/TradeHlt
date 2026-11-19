"""The study envelope: one run folder, one manifest, one way to read data, for every study script.

A script keeps its own logic and only hands it to `run_study`:

    SPEC = StudySpec("crt_state_census", workflow="W5", title="CRT state occupancy on a window")

    def body(run: StudyRun, data: StudyData, args) -> dict:
        ...                                   # the study itself
        run.write_csv("states.csv", table)    # every artifact goes through the run
        return {"bars": len(data.frame)}      # summary recorded in the manifest

    if __name__ == "__main__":
        raise SystemExit(run_study(SPEC, body))

The run folder is `<output_root>/<study_id>/<run_id>/` (or `--out`). `study_manifest.json` is
always written, also when the body raises (status FAILED, error recorded, exception re-raised),
so a failed study is visible rather than silently missing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import traceback
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

from research.study.config import REPO_ROOT, study_config
from research.study.sources import StudyData, load_source

MANIFEST_NAME = "study_manifest.json"
MANIFEST_SCHEMA = "study_manifest.v1"
WORKFLOWS = {
    "W1": "Model training / offline model evaluation",
    "W2": "Hypothesis framework",
    "W3": "Measurement-contract trade study",
    "W4": "Production-spine replay / backtest",
    "W5": "Feature / CRT-state characterization",
    "W6": "Market-process statistics",
    "W7": "Data / live ingestion",
    "W8": "Inspection, reporting, one-off helpers",
    "W9": "Repository static census / lint / code maps",
    "W10": "Run-artifact / log analysis",
}


@dataclass(frozen=True)
class StudySpec:
    study_id: str
    workflow: str
    title: str
    family: str = ""

    def __post_init__(self) -> None:
        if not self.study_id or not self.study_id.replace("_", "").replace("-", "").isalnum():
            raise ValueError(f"study_id must be [A-Za-z0-9_-]+, got {self.study_id!r}")
        if self.workflow not in WORKFLOWS:
            raise ValueError(f"workflow must be one of {sorted(WORKFLOWS)}, got {self.workflow!r}")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class StudyRun:
    """One run of one study. Artifacts written through it are hashed into the manifest."""

    def __init__(self, spec: StudySpec, run_dir: Path, run_id: str):
        self.spec, self.dir, self.run_id = spec, Path(run_dir), run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self._artifacts: list[str] = []
        self.notes: dict[str, Any] = {}

    def path(self, name: str) -> Path:
        """A path inside the run folder, registered as an artifact. Refuses escaping the folder."""
        p = (self.dir / name).resolve()
        if self.dir.resolve() not in p.parents and p != self.dir.resolve():
            raise ValueError(f"artifact {name!r} escapes the run folder")
        p.parent.mkdir(parents=True, exist_ok=True)
        rel = p.relative_to(self.dir.resolve()).as_posix()
        if rel not in self._artifacts:
            self._artifacts.append(rel)
        return p

    def write_json(self, name: str, obj: Any) -> Path:
        p = self.path(name)
        p.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        return p

    def write_text(self, name: str, text: str) -> Path:
        p = self.path(name)
        p.write_text(text, encoding="utf-8")
        return p

    def write_csv(self, name: str, frame) -> Path:
        p = self.path(name)
        frame.to_csv(p, index=False)
        return p

    def artifact_records(self) -> list[dict]:
        out = []
        for rel in self._artifacts:
            p = self.dir / rel
            if p.is_file():
                out.append({"path": rel, "sha256": _sha256(p), "bytes": p.stat().st_size})
            else:
                out.append({"path": rel, "sha256": None, "bytes": None, "missing": True})
        return out


def _provenance() -> dict:
    """Code and config identity. Failure to read either is recorded, never invented."""
    prov: dict[str, Any] = {}
    try:
        from research.provenance import git_commit
        prov["git_commit"] = git_commit()
    except Exception as exc:  # recorded, not swallowed silently
        prov["git_commit"] = f"UNAVAILABLE: {exc}"
    try:
        from utils.run_manifest import active_version_and_hash
        prov["ACTIVE_VERSION"], prov["config_hash"] = active_version_and_hash()
    except Exception as exc:
        prov["ACTIVE_VERSION"] = prov["config_hash"] = f"UNAVAILABLE: {exc}"
    return prov


def study_parser(spec: StudySpec, description: Optional[str] = None) -> argparse.ArgumentParser:
    """The standard flags. Scripts add their own arguments to the returned parser."""
    p = argparse.ArgumentParser(description=description or spec.title)
    p.add_argument("--source", required=True,
                   help="corpus:<path>@YYYY-MM-DD..YYYY-MM-DD (at most max_window_months) "
                        "or, in tests only, synthetic:seed=<n>,bars=<n>")
    p.add_argument("--out", default=None, help="run folder (default <output_root>/<study_id>/<run_id>)")
    p.add_argument("--run-id", default=None, help="run id (default UTC stamp + random suffix)")
    return p


def run_study(
    spec: StudySpec,
    body: Callable[[StudyRun, StudyData, argparse.Namespace], Optional[dict]],
    argv: Optional[Sequence[str]] = None,
    parser: Optional[argparse.ArgumentParser] = None,
) -> int:
    """Parse args, load the source, run `body` inside a run folder, write the manifest. Returns 0."""
    for stream in (sys.stdout, sys.stderr):          # a cp1252 console must not turn a symbol into a FAILED run
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = parser or study_parser(spec)
    args = parser.parse_args(list(argv) if argv is not None else None)
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    out = Path(args.out) if args.out else REPO_ROOT / study_config()["output_root"] / spec.study_id / run_id
    run = StudyRun(spec, out, run_id)
    manifest: dict[str, Any] = {
        "schema": MANIFEST_SCHEMA, "study": asdict(spec), "run_id": run_id,
        "argv": list(argv) if argv is not None else sys.argv[1:], "started_utc": _utc(),
        "provenance": _provenance(), "status": "RUNNING",
    }
    t0 = time.perf_counter()
    try:
        data = load_source(args.source)
        manifest["source"] = data.identity
        summary = body(run, data, args)
        manifest.update(status="COMPLETED", summary=summary if summary is not None else {})
        return 0
    except BaseException as exc:
        manifest.update(status="FAILED", error={"type": type(exc).__name__, "message": str(exc),
                                                "traceback": traceback.format_exc(limit=8)})
        raise
    finally:
        manifest.update(finished_utc=_utc(), duration_s=round(time.perf_counter() - t0, 3),
                        notes=run.notes, artifacts=run.artifact_records())
        (run.dir / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2, sort_keys=True, default=str) + "\n",
                                             encoding="utf-8")
