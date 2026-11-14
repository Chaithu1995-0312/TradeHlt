"""Governance-invariant gate: run the curated green floor when governed paths change.

This is the CONTINUOUS analogue of the E-001 behavioral invariant (Program E-001,
docs/governance/EPISTEMIC_INTEGRITY.md). The behavioral red->green proof in
tests/governance/test_epistemic_invariants.py is real but only runs when someone runs
pytest by hand; this gate makes it run on every governed commit (pre-commit hook) and on
every push/PR (CI) — turning the lesson into infrastructure.

Two entry modes, ONE code path (so the hook and CI cannot drift):
  - default (pre-commit): read the staged diff; run GREEN_FLOOR only if a GOVERNED path
    changed (else exit 0 — a docs/README edit must not trigger a multi-second pytest run,
    or fast-hook discipline erodes into --no-verify habit).
  - ``--all`` (CI): skip the path gate and run GREEN_FLOOR unconditionally.

DESIGN CONSTRAINT (an E-001 lesson applied to itself — do NOT broaden GREEN_FLOOR to the
whole suite): the full suite carries ~66 known reds (config split-brain / branch-TP3 / LLM-env,
F-018). A gate that is permanently red enforces nothing — it is itself decorative wiring
(E-001F). GREEN_FLOOR is the curated currently-green set; it grows MONOTONICALLY as F-018
reds are resolved, and is never replaced by ``pytest`` whole.

Path lists are policy and deserve names — GOVERNED_PREFIXES / GOVERNED_FILES / GREEN_FLOOR
are module constants pinned by tests/test_governance_invariant_check.py so policy can't drift.

Native ``git commit --no-verify`` remains the human escape hatch; no custom token needed.
The pure helper (``requires_run``) is git-free so it unit-tests deterministically.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

# ── policy (named constants — pinned by tests/test_governance_invariant_check.py) ──

# A staged change under one of these prefixes pulls in the governance gate.
GOVERNED_PREFIXES: tuple[str, ...] = (
    "src/research/",
    "docs/governance/",
    "tests/governance/",
    # Gate-6 Construction Contract (2026-07-08): feature-math / ontology surfaces are governed —
    # changes here must run the extended floor (REPOSITORY_CONSTRUCTION_PROTOCOL.md).
    "src/features/",
    "configs/formulas/",
    "scripts/analysis/",
    # SITS PR-3: new ephemera homes pull GREEN_FLOOR (inventory coverage + ratchet)
    "scripts/probes/",
    "scripts/tmp/",
    # PR-3: flipping a sealed MC-* instance off UNRUN must fire the F-083 floor.
    # Scoped to instances/ only — profiles, drafts and the parent-dir CPR contract are
    # out of the scan universe and must not pay the pre-commit tax.
    "configs/research/measurement_contracts/instances/",
    # CORPUS-READ-SEAM P3: corpus_store.py is the sole sanctioned corpus-read gateway
    # (dataset_registry/corpus_gate/clock_detector live here too) — an edit to this
    # directory must run the corpus_read_lint ratchet + corpus_store parity floor.
    "src/data_ingestion/",
    # Research-framework consolidation (2026-09-14): archived originals + their SHA-256 manifests are
    # the zero-loss record — any staged change under archive/ must run the archive-ledger floor.
    "archive/",
    # Semantic OS v2 slice 1: the meaning-plane package and its three registries.
    # configs/formulas/ already covers the yaml; these entries name the surfaces explicitly.
    "src/semantics/",
    "configs/formulas/concept_contracts.yaml",
    "configs/formulas/representation_registry/",
    "configs/formulas/terminal_reason_map.yaml",
)

# Exact files (not under a governed prefix) that also pull in the gate.
GOVERNED_FILES: tuple[str, ...] = (
    "docs/current-findings.md",
    "docs/operations/KNOWN_ILLUSIONS.md",
    "active_models.yaml",  # Gate-6: model-registry truth is a governed surface
    "src/config_layer/model_paths.py",  # ModelPaths layout authority
    "src/config_layer/model_resolver.py",
    "docs/governance/model_paths_literal_debt.json",  # models/ literal freeze ratchet
    # SITS (Script & Implementation Traceability) — inventory authority only:
    "src/governance/script_registry.py",
    "scripts/governance/seed_script_registry.py",
    "scripts/governance/query_scripts.py",
    "tests/test_script_registry.py",
    "tests/test_script_matrix_sync.py",
    "docs/reference/script-matrix.md",
    # JSONL Claim Surface: the catalog loader. The PRIMARY YAML is already covered by the
    # docs/governance/ prefix; src/governance/ is deliberately NOT a prefix (too broad).
    "src/governance/jsonl_claim_catalog.py",
    "src/governance/semantic_grounding.py",  # PR-2: the grounder the surface extends
    "src/governance/measurement_result_log.py",  # PR-3: the module, NOT the log file
    "src/governance/archive_manifest.py",  # archive ledger verifier (floor: tests/governance/)
)

# The curated, currently-green pytest target list — the SINGLE source of truth shared by
# the pre-commit hook and CI. Grows monotonically; never replaced by the whole suite.
GREEN_FLOOR: tuple[str, ...] = (
    "tests/governance/",
    "tests/test_governance_invariant_check.py",  # the gate guards its own policy
    "tests/test_regime_conditioning.py",
    "tests/test_current_findings.py",
    "tests/test_doc_citations.py",
    "tests/test_session_log.py",
    "tests/replay/test_timing_reconstructor.py",
    # Gate-6 Construction Contract additions (all verified green 2026-07-08; monotonic growth):
    "tests/test_formula_registry.py",
    "tests/test_candle_math.py",
    "tests/test_derived_math.py",
    "tests/test_feature_math_lint.py",
    "tests/test_feature_lineage.py",
    "tests/test_geometry_census.py",      # incl. the census FRESHNESS keystone (B1)
    "tests/test_gate2b_closure.py",
    "tests/test_active_models_registry.py",
    "tests/test_construction_protocol.py",
    # ModelPaths Phase 0+: ban new unauthorized models/ path literals (debt ratchet)
    "tests/test_model_paths_literals.py",
    # SITS PR-2: coverage + matrix sync (atomic with enabling 100% path registration)
    "tests/test_script_registry.py",
    "tests/test_script_matrix_sync.py",
    # Closed semantic environment (CT-008): invented nouns/joins must fail closed
    "tests/test_semantic_grounding.py",
    # JSONL Claim Surface PR-1: the CAN/CANNOT catalog is closed + the projection is not hand-edited.
    # The two export/registry floors join here (both measured green 2026-08-25, E-001F).
    "tests/test_jsonl_claim_catalog.py",
    "tests/test_findings_export.py",
    "tests/test_hypothesis_registry.py",
    # PR-2: the JSONL kind + REFUSED status must fail closed on every CANNOT class.
    "tests/test_jsonl_claim_grounding.py",
    # PR-3: a sealed contract claiming a non-UNRUN mt00 needs a real result line (F-083).
    "tests/test_measurement_result_log.py",
    # CORPUS-READ-SEAM P3: shrink-only ratchet over direct (ungated) OHLCV corpus reads.
    "tests/test_corpus_store.py",
    "tests/test_corpus_read_lint.py",
    # Phase 0 model-registry join (2026-09-23): MODEL_CATALOG <-> miar_registry.json <->
    # active_models.yaml now share one semantic_id; this is the floor that keeps them agreeing.
    "tests/test_model_registry_join.py",
    # Semantic OS v2 slice 1: geometry, identity, events, availability, absence, episodes.
    "tests/semantics/",
    # CH-timeframe-ssot-v1: declared timeframe == measured bar size (FeaturePipeline, backtest gap reset,
    # live rail) + shrink-only ratchet over hand-rolled candle merging.
    "tests/test_timeframe_guards.py",
    "tests/test_aggregation_authority.py",
    # CH-timeframe-ssot-v2: the resolver's HTF window equals backtest.htf_candles_per_range (stale copy read 4 vs 16).
    "tests/test_resolver_htf_window_alignment.py",
    # CH-event-bound-inputs (2026-11-04): the ontology's event_bound_inputs bindings name real
    # engine fields / writers / CRT states / resolver fields (a declaration nothing checks is decoration).
    "tests/test_event_bound_inputs.py",
)


def _norm(path: str) -> str:
    return path.replace("\\", "/").strip().strip('"')


def requires_run(changed_paths: list[str]) -> bool:
    """True if any staged path is governed (under a prefix, or an exact governed file)."""
    for raw in changed_paths:
        p = _norm(raw)
        if p.startswith(GOVERNED_PREFIXES) or p in GOVERNED_FILES:
            return True
    return False


# ── git + pytest wiring (impure) ──────────────────────────────────────────────


def _staged_paths() -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    ).stdout
    return [ln for ln in out.splitlines() if ln.strip()]


def _run_green_floor(cwd: str | None = None, env: dict[str, str] | None = None) -> int:
    """Run the curated floor; return pytest's exit code."""
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *GREEN_FLOOR],
        check=False, cwd=cwd, env=env,
    ).returncode


# ── staged-snapshot mode (pre-commit only) ─────────────────────────────────────
# Several agents share one working tree. Run in place, the floor tested every session's
# uncommitted edits, so one session's half-done file blocked every other session's commit
# (2026-11-06: 112 uncommitted ontology lines kept the decision-chain floor red for all).
# When `git config governance.snapshotDir <path>` names a dedicated checkout of this repo
# (`git worktree add --detach <path>`), the hook loads the STAGED tree into it and runs the
# floor there — the commit is judged on exactly what it contains, as a fresh CI clone would.
# Unset → old behaviour (run in place). `--all` (CI) is unchanged.

SNAPSHOT_CONFIG_KEY = "governance.snapshotDir"
SNAPSHOT_LOCK_NAME = ".precommit-snapshot.lock"
SNAPSHOT_LOCK_WAIT_S = 45 * 60  # one floor run is ~19 min; two queued commits fit


def _clean_git_env() -> dict[str, str]:
    """Environment without the hook's GIT_* variables.

    During a commit git exports GIT_INDEX_FILE (and sometimes GIT_DIR); a git command run
    for the snapshot checkout — or by a test inside it — would otherwise act on the main
    repository's index instead of the snapshot's own.
    """
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _snapshot_dir() -> str | None:
    out = subprocess.run(
        ["git", "config", "--get", SNAPSHOT_CONFIG_KEY],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    ).stdout.strip()
    return out or None


def _staged_tree() -> str:
    """Tree id of the index being committed (honours the hook's GIT_INDEX_FILE)."""
    return subprocess.run(
        ["git", "write-tree"], capture_output=True, text=True, check=True,
    ).stdout.strip()


def sync_snapshot(snapshot: str, tree: str, head: str | None = None) -> None:
    """Make the snapshot checkout equal the commit being made: HEAD = `head`, index = files = `tree`.

    `read-tree --reset -u` rewrites only files that differ and drops tracked files the tree
    no longer has. It touches tracked paths of the snapshot checkout only — never the main
    working tree, never untracked files. Moving the snapshot's detached HEAD to the main
    HEAD makes `git diff --cached` there show exactly the staged change.
    """
    env = _clean_git_env()
    if head:
        subprocess.run(
            ["git", "-C", snapshot, "update-ref", "--no-deref", "HEAD", head],
            check=True, env=env, capture_output=True, text=True,
        )
    subprocess.run(
        ["git", "-C", snapshot, "read-tree", "--reset", "-u", tree],
        check=True, env=env, capture_output=True, text=True,
    )


def _main_head() -> str | None:
    r = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"],
                       capture_output=True, text=True, check=False)
    return r.stdout.strip() or None  # None on the very first commit


def _acquire_lock(snapshot: str) -> Path:
    """One commit at a time per snapshot checkout; a second commit waits its turn."""
    lock = Path(snapshot) / SNAPSHOT_LOCK_NAME
    deadline = time.monotonic() + SNAPSHOT_LOCK_WAIT_S
    told = False
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"pid={os.getpid()} started={time.strftime('%Y-%m-%d %H:%M:%S')}\n".encode())
            os.close(fd)
            return lock
        except FileExistsError:
            if time.monotonic() > deadline:
                raise TimeoutError(
                    f"snapshot checkout busy for {SNAPSHOT_LOCK_WAIT_S // 60} min: {lock}\n"
                    "  If no other commit is running, that lock file is left over from a crash."
                )
            if not told:
                sys.stderr.write(f"Waiting for another commit's floor run ({lock}) ...\n")
                told = True
            time.sleep(5)


def _run_on_snapshot(snapshot: str) -> int:
    if not (Path(snapshot) / ".git").exists():
        sys.stderr.write(
            f"{SNAPSHOT_CONFIG_KEY}={snapshot} is not a checkout of this repo.\n"
            f"  Create it with: git worktree add --detach {snapshot}\n"
        )
        return 2
    tree = _staged_tree()
    lock = _acquire_lock(snapshot)
    try:
        sync_snapshot(snapshot, tree, _main_head())
        sys.stderr.write(f"Governance floor on the staged files only (tree {tree[:12]}, {snapshot})\n")
        # Run the snapshot's OWN copy of this script: the floor list is policy too, and an
        # unstaged edit to GREEN_FLOOR must not decide which tests a commit is judged by.
        return subprocess.run(
            [sys.executable, "scripts/maintenance/check_governance_invariants.py", "--all"],
            cwd=snapshot, env=_clean_git_env(), check=False,
        ).returncode
    finally:
        lock.unlink(missing_ok=True)  # our own lock file, nothing else


def main(argv: list[str]) -> int:
    run_all = "--all" in argv[1:]

    if not run_all and not requires_run(_staged_paths()):
        return 0  # no governed paths staged — gate not applicable

    snapshot = None if run_all else _snapshot_dir()
    rc = _run_on_snapshot(snapshot) if snapshot else _run_green_floor()
    if rc != 0:
        sys.stderr.write(
            "\nGovernance-invariant gate FAILED (Program E-001).\n"
            "  The curated green floor must stay green for governed changes.\n"
            "  Fix the failing test, or bypass a trivial change with: git commit --no-verify\n"
        )
    return rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
