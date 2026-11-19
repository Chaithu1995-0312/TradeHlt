"""Study registry: every research / training / analysis entry script, its workflow and how it runs.

Built by static analysis only (AST; no script is imported or executed):
  1. parse each top-level script in STUDY_DIRS;
  2. follow its imports transitively through research-owned code (sibling scripts and
     src/research/**) and record which production-spine modules it reaches (stages);
  3. assign one workflow (W1..W10, research.study.envelope.WORKFLOWS) by the first matching rule;
  4. record how it loads data, which engine it drives, whether it already runs on the study
     envelope, and its SITS id (docs/governance/script_registry_stubs.jsonl).

Hand-reviewed fields (`status`, `workflow_override`, `notes`) are kept when the registry is
regenerated; everything else is derived and overwritten.
"""
from __future__ import annotations

import ast
import json
import re
from collections import deque
from pathlib import Path
from typing import Iterable

from research.study.config import REPO_ROOT
from research.study.envelope import WORKFLOWS

STUDY_DIRS = ("scripts/research", "scripts/training", "scripts/analysis")
REGISTRY_RELPATH = "docs/governance/study_registry.json"
SITS_STUBS_RELPATH = "docs/governance/script_registry_stubs.jsonl"
REGISTRY_SCHEMA = "study_registry.v1"
STATUS = ("ACTIVE", "ONE_OFF", "RETIRED")
HAND_FIELDS = ("status", "workflow_override", "notes")

STAGES = {
    "LOAD": ("data_ingestion.corpus_store", "data_ingestion.corpus_gate", "research.bar_pipeline", "research.study"),
    "FETCH": ("data_ingestion.mt5", "data_ingestion.binance", "data_ingestion.fetch", "MetaTrader5", "ccxt",
              "requests", "yfinance"),
    "FEATURES": ("features.feature_pipeline", "features.bar_feature_frame"),
    "STATE": ("features.crt_state_resolver", "config_layer.crt_engine_v2", "engines.crt_engine"),
    "SCORING": ("core.engine_runner", "core.fusion_engine", "core.decision_engine", "core.gate_intelligence",
                "config_layer.execution_planner"),
    "BACKTEST": ("runtime.backtest_v2", "runtime.backtest_bitnet", "governance.strategy_backtest",
                 "research.strategy_execution"),
    "WALK": ("research.measurement", "research.oracle", "semantics.trading.outcome"),
    "COST": ("execution.primitives.costs", "research.mt5_cost_calibration", "governance.measurement_basis"),
    "CONTRACT": ("governance.measurement_contract", "governance.measurement_result_log", "execution.primitives.contracts",
                 "research.experiment_spec"),
    "FRAMEWORK": ("research.runner", "research.registry", "research.hypotheses", "research.controls",
                  "research.qualification", "research.cli"),
    "TRAIN": ("training", "core.model_registry", "sklearn", "torch", "bitnet.contract_c_trainer", "lightgbm",
              "xgboost"),
    "STATS": ("research.mc_kit", "scipy.stats", "statsmodels", "research.qualify_matrix"),
}
_SHARED_PKGS = {"provenance", "config", "contracts", "measurement", "costs", "indicators", "qualification",
                "registry", "hypotheses", "controls", "runner", "resample", "qualify_matrix", "oracle",
                "adapters", "study"}


def _module_file(mod: str, src: Path) -> Path | None:
    p = src / Path(*mod.split("."))
    if p.with_suffix(".py").is_file():
        return p.with_suffix(".py")
    if (p / "__init__.py").is_file():
        return p / "__init__.py"
    return None


def _parse(path: Path) -> ast.Module | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8-sig", errors="replace"))
    except SyntaxError:
        return None


def _imports(tree: ast.Module, path: Path, src: Path) -> list[str]:
    pkg = list(path.relative_to(src).with_suffix("").parts[:-1]) if src in path.parents else None
    out: list[str] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level and pkg is not None:
                up = pkg[:len(pkg) - (n.level - 1)] if n.level > 1 else pkg
                base = ".".join(up + ([base] if base else []))
            out.append(base)
            out += [f"{base}.{a.name}" for a in n.names]
    return [o.removeprefix("src.") for o in out if o]


def _hits(mods: Iterable[str]) -> list[str]:
    mods = list(mods)
    return sorted(st for st, keys in STAGES.items()
                  if any(m == k or m.startswith(k + ".") for m in mods for k in keys))


def _facts(text: str) -> dict:
    t = text.replace("\\", "/")
    load = [k for k, pat in (("corpus_store", "corpus_store"), ("study_envelope", "research.study"),
                             ("read_csv", "read_csv("), ("read_parquet", "read_parquet("),
                             ("phase1_candidate", "xauusd_phase1_candidate")) if pat in text]
    engine = [k for k, pat in (("BacktestRunner", "BacktestRunner("), ("run_backtest", "run_backtest"),
                               ("strategy_execution", "strategy_execution"), ("research.runner", "research.runner"),
                               ("research.probes", "research.probes")) if pat in text]
    return {
        "data_loading": load, "engine": engine,
        "uses_ast": bool(re.search(r"^\s*(import ast|from ast |import inspect|import tokenize)", text, re.M)),
        "reads_results": "results/" in t, "reads_logs": "logs/" in t or ".jsonl" in t,
        "reads_source": any(s in t for s in ('"src/', "'src/", '"docs/', "'docs/", '/ "src"', "/ 'src'",
                                             '/ "docs"', "/ 'docs'")),
        "has_main": bool(re.search(r"if\s+__name__\s*==\s*['\"]__main__['\"]", text)),
    }


def classify(path: str, stages: list[str], facts: dict) -> str:
    """First matching rule wins (see docs/implementation_plan/research-workflow-coverage-plan-2026-11-19.md)."""
    s = set(stages)
    if path.startswith("scripts/training") or "TRAIN" in s:
        return "W1"
    if "FRAMEWORK" in s:
        return "W2"
    if ("CONTRACT" in s and ("WALK" in s or "COST" in s)) or ("WALK" in s and not {"BACKTEST", "SCORING"} & s):
        return "W3"
    if "BACKTEST" in s or "SCORING" in s:
        return "W4"
    if "STATE" in s or "FEATURES" in s:
        return "W5"
    if "LOAD" in s or "STATS" in s:
        return "W6"
    if "FETCH" in s or re.search(r"fetch|ingest|telegram|live_alert", path):
        return "W7"
    if facts["uses_ast"] or (facts["reads_source"] and not facts["reads_results"]):
        return "W9"
    if facts["reads_results"] or facts["reads_logs"]:
        return "W10"
    return "W8"


def _family(path: str, research_pkgs: list[str]) -> str:
    own = [p for p in research_pkgs if p not in _SHARED_PKGS]
    if own:
        return own[0]
    m = re.match(r"(?:run_|build_|train_|qualify_|_)?([a-z0-9]+(?:_[a-z0-9]+)?)", Path(path).stem)
    return m.group(1) if m else Path(path).stem


def _sits_ids(root: Path) -> dict[str, str]:
    p = root / SITS_STUBS_RELPATH
    if not p.is_file():
        return {}
    ids = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            ids[rec["path"]] = rec["id"]
    return ids


def scan(root: Path | None = None) -> list[dict]:
    """Derived rows for every top-level entry script (sorted by path)."""
    root = root or REPO_ROOT
    src = root / "src"
    sits = _sits_ids(root)
    rows = []
    for d in STUDY_DIRS:
        for p in sorted((root / d).glob("*.py")):
            if p.name == "__init__.py":
                continue
            tree = _parse(p)
            rel = p.relative_to(root).as_posix()
            if tree is None:
                rows.append({"path": rel, "parse_error": True})
                continue
            seen, queue, touched, pkgs, sib = {p}, deque([p]), set(), set(), set()
            while queue:
                f = queue.popleft()
                t = tree if f == p else _parse(f)
                if t is None:
                    continue
                for m in _imports(t, f, src):
                    touched.add(m)
                    nxt = None
                    sibling = p.parent / (m.split(".")[0] + ".py")
                    if "." not in m and sibling.is_file() and sibling != p:
                        nxt = sibling
                        sib.add(sibling.name)
                    elif m.startswith("research."):
                        nxt = _module_file(m, src)
                        if nxt:
                            pkgs.add(m.split(".")[1])
                    if nxt and nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            facts = _facts(text)
            stages = _hits(touched)
            sits_path = rel.removeprefix("scripts/") if rel.removeprefix("scripts/") in sits else rel
            rows.append({
                "path": rel, "scr_id": sits.get(rel) or sits.get(sits_path), "workflow": classify(rel, stages, facts),
                "family": _family(rel, sorted(pkgs)), "stages": stages, "research_packages": sorted(pkgs),
                "sibling_scripts": sorted(sib), "envelope": "ENVELOPE" if "research.study" in touched else "LEGACY",
                "lines": text.count("\n") + 1, **facts,
            })
    return rows


def build(root: Path | None = None, previous: dict | None = None) -> dict:
    """Registry document: derived rows merged with previously hand-reviewed fields."""
    root = root or REPO_ROOT
    if previous is None:
        p = root / REGISTRY_RELPATH
        previous = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"rows": []}
    hand = {r["path"]: {k: r[k] for k in HAND_FIELDS if k in r} for r in previous.get("rows", [])}
    rows = []
    for r in scan(root):
        kept = hand.get(r["path"], {})
        row = {**r, "status": kept.get("status", "ACTIVE"), "workflow_override": kept.get("workflow_override"),
               "notes": kept.get("notes", "")}
        if not r.get("parse_error"):
            row["effective_workflow"] = row["workflow_override"] or row["workflow"]
        rows.append(row)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.get("effective_workflow", "PARSE_ERROR")] = counts.get(r.get("effective_workflow", "PARSE_ERROR"), 0) + 1
    return {"schema": REGISTRY_SCHEMA, "workflows": WORKFLOWS, "study_dirs": list(STUDY_DIRS),
            "counts": dict(sorted(counts.items())), "rows": rows}


def validate(doc: dict) -> list[str]:
    """Problems with a registry document (empty list = valid)."""
    errs = []
    for r in doc.get("rows", []):
        if r.get("parse_error"):
            errs.append(f"{r['path']}: does not parse")
            continue
        if r.get("status") not in STATUS:
            errs.append(f"{r['path']}: status {r.get('status')!r} not in {STATUS}")
        for k in ("workflow", "effective_workflow"):
            if r.get(k) not in WORKFLOWS:
                errs.append(f"{r['path']}: {k} {r.get(k)!r} not a workflow")
        if r.get("workflow_override") not in (None, *WORKFLOWS):
            errs.append(f"{r['path']}: workflow_override {r['workflow_override']!r} not a workflow")
        if not r.get("scr_id"):
            errs.append(f"{r['path']}: no SITS id (register the script: script_census.py --write-stubs)")
    return errs


def write(doc: dict, root: Path | None = None) -> Path:
    p = (root or REPO_ROOT) / REGISTRY_RELPATH
    p.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return p
