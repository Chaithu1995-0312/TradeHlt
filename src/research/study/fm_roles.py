"""fm_roles: which registered FMs may serve as context / setup / trigger / exit in a stack strategy search.

Design: docs/implementation_plan/htf-stack-payout-strategy-search-design-2026-11-24.md §2.2 (owner
approved the four decisions 2026-11-24). The role list lives in ``configs/research/fm_strategy_roles.yaml``,
drafted by Claude and approved by the owner (``status: APPROVED``) before any search run: ``require_approved``
refuses otherwise. A timeframe is never stored on an FM; the file's ``stacks`` say which timeframe each
layer reads. Every FM id in the registry must appear in the file (roles may be empty), and no other id.

``search_size`` counts the candidates a search would test, per track and stack, so the owner sees the
multiple-testing family before the run (design §2.5):
  context options = sum over context FMs of context_states x context timeframes
  setup options   = setup FMs x setup timeframes
  trigger options = 1 (track A, the CRT event pool, see `stack_search`) or trigger FMs (track B)
  candidates      = context x setup x trigger x directions
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
ROLES_PATH = ROOT / "configs/research/fm_strategy_roles.yaml"
ROLE_VOCAB = ("context", "setup", "trigger", "exit")
TIMEFRAMES = ("W1", "D1", "H4", "H1", "M15")


class FmRolesError(ValueError):
    pass


def registry_ids(ontology_path: Path | None = None) -> set[str]:
    """Every FM-<n> id the canonical ontology registers (migration / alignment notes excluded)."""
    return set(_registry_ids(str(ontology_path or ROOT / "configs/formulas/market_ontology.yaml")))


@lru_cache(maxsize=4)
def _registry_ids(path: str) -> frozenset[str]:
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    found: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            v = node.get("id")
            if isinstance(v, str) and re.fullmatch(r"FM-\d+", v):
                found.add(v)
                return
            for x in node.values():
                walk(x)
        elif isinstance(node, list):
            for x in node:
                walk(x)

    for sec, node in d.items():
        if sec not in ("migration_candidates", "semantic_alignment"):
            walk(node)
    return frozenset(found)


def load(path: Path | None = None, *, ontology_path: Path | None = None) -> dict:
    """The role file, validated against the registry and the role vocabulary."""
    d = yaml.safe_load((path or ROLES_PATH).read_text(encoding="utf-8"))
    if d.get("schema") != "fm_strategy_roles.v1":
        raise FmRolesError(f"unknown schema {d.get('schema')!r}")
    if d.get("status") not in ("DRAFT", "APPROVED"):
        raise FmRolesError("status must be DRAFT or APPROVED")
    if tuple(d.get("role_vocabulary") or ()) != ROLE_VOCAB:
        raise FmRolesError(f"role_vocabulary must be {list(ROLE_VOCAB)}")
    fms = d.get("fms") or {}
    reg = registry_ids(ontology_path)
    missing, extra = sorted(reg - set(fms)), sorted(set(fms) - reg)
    if missing or extra:
        raise FmRolesError(f"role file out of step with the registry: missing {missing[:10]}, unknown {extra[:10]}")
    for fm, e in fms.items():
        bad = [r for r in e.get("roles") or [] if r not in ROLE_VOCAB]
        if bad:
            raise FmRolesError(f"{fm}: unknown role(s) {bad}")
        if "context" in (e.get("roles") or []):
            n = e.get("context_states")
            if not isinstance(n, int) or n < 2:
                raise FmRolesError(f"{fm}: a context FM needs context_states >= 2")
    order = {tf: k for k, tf in enumerate(TIMEFRAMES)}
    for s in d.get("stacks") or []:
        tfs = list(s["context"]) + list(s["setup"]) + [s["trigger"]]
        if any(tf not in order for tf in tfs):
            raise FmRolesError(f"stack {s['pair']}: unknown timeframe")
        if any(order[x] >= order[s["trigger"]] for x in s["setup"]):
            raise FmRolesError(f"stack {s['pair']}: setup must be above the trigger timeframe")
        if any(order[x] >= order[s["trigger"]] for x in s["context"]):
            raise FmRolesError(f"stack {s['pair']}: context must be above the trigger timeframe")
    if not d.get("stacks"):
        raise FmRolesError("no stacks declared")
    return d


def require_approved(d: dict) -> dict:
    if d.get("status") != "APPROVED" or not d.get("approved"):
        raise FmRolesError("the FM role list is not approved by the owner (configs/research/fm_strategy_roles.yaml "
                           "status / approved); no search run may start")
    return d


def by_role(d: dict, role: str) -> list[str]:
    return sorted((fm for fm, e in d["fms"].items() if role in (e.get("roles") or [])), key=lambda x: int(x[3:]))


def search_size(d: dict) -> dict:
    ctx, setup, trig = by_role(d, "context"), by_role(d, "setup"), by_role(d, "trigger")
    ctx_states = sum(int(d["fms"][fm]["context_states"]) for fm in ctx)
    dirs = len(d["directions"])
    rows, totals = [], {"A": 0, "B": 0}
    for s in d["stacks"]:
        c, u = ctx_states * len(s["context"]), len(setup) * len(s["setup"])
        for track, t in (("A", 1), ("B", len(trig))):
            n = c * u * t * dirs
            totals[track] += n
            rows.append({"pair": s["pair"], "track": track, "context_options": c, "setup_options": u,
                         "trigger_options": t, "directions": dirs, "candidates": n})
    return {"status": d["status"], "fms": {"context": len(ctx), "setup": len(setup), "trigger": len(trig),
                                           "exit": len(by_role(d, "exit"))},
            "context_states_total": ctx_states, "rows": rows, "totals": totals}
