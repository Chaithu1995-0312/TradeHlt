# CLAUDE.md — Master Context File

> **This is the file Claude reads first in every session.**
> It is the project **bootloader** (navigation + operating rules), **not** the complete documentation.
> It links conventions, schemas, findings, and companion docs into one operating manual.

---

## 0. Architecture Memory Policy (bootloader rule)

> **Full policy:** [`docs/memory/ARCHITECTURE_MEMORY_POLICY.md`](docs/memory/ARCHITECTURE_MEMORY_POLICY.md)  
> **Index:** [`docs/memory/README.md`](docs/memory/README.md)

**Hierarchy:** `CLAUDE.md` → companion memory under `docs/memory/` → deep companions (`docs/architecture/`, `docs/reference/`, …) → **source code (always wins)**.

**On every task:** (1) identify the subsystem, (2) load **only** the matching memory doc, (3) follow its Reading order into source, (4) do not assume all knowledge is already loaded.

| Task domain | Load first |
|---|---|
| Agent / modes / tools | [`docs/memory/agent-memory.md`](docs/memory/agent-memory.md) |
| Runtime / backtest / live | [`docs/memory/runtime-memory.md`](docs/memory/runtime-memory.md) |
| Features / schema / pipeline | [`docs/memory/feature-memory.md`](docs/memory/feature-memory.md) |
| Engines / scoring | [`docs/memory/engine-memory.md`](docs/memory/engine-memory.md) |
| Governance / promotion | [`docs/memory/governance-memory.md`](docs/memory/governance-memory.md) |
| Cross-cutting architecture | [`docs/memory/architecture-memory.md`](docs/memory/architecture-memory.md) |
| Trading meaning / concepts / semantic grounding | [`docs/memory/semantic-os-memory.md`](docs/memory/semantic-os-memory.md) |

**Do not** paste large architectural dumps into this file. Update the **affected** memory doc when architecture changes; change this section only if the memory hierarchy itself changes.

---

## 1. Project Summary

**Tradelatest** is a Python >=3.10 quantitative trading system that ingests M15 OHLCV candles, scores each bar through four independent engines (CRT, Gaussian, Zone Gate, RR), fuses the scores under a weighted-completeness gate, plans entry/SL/TP via `ExecutionPlannerV1_2`, and approves the final position through `UltronRiskGate`. Governance sits on top: no config reaches production without an approved `ValidationReport` from `ConfigValidator.validate()`, SHA-256 hashing, and an append-only `promotion_log.jsonl` audit trail. An AI automation agent (REPL, BitNet 3B, deterministic `PLAN_REGISTRY`), an expansion engine for bounded parameter search, and a stdlib HTTP control plane complete the system. Everything is file-backed — **no database, no message broker, no cloud deps**.

---

## 1.1 Evidence & Verification Discipline (non-optional)

> The operational half of §6.2 / §6.7. That doctrine says *what* must be grounded; this says
> *when* — before the sentence leaves your mouth, not after the user challenges it.

- Every factual claim about this repo — file counts, corpus sizes, who wrote a change, which
  config was used, whether an artifact exists — **MUST be verified at source** (grep / read /
  run) **before it is stated**. Never report from memory, from a prior session's summary, or
  from another model's analysis (§6.8: external bug claims are hypotheses until reproduced).
- When a prior finding, status doc, or generated summary contradicts what you observe, treat
  the artifact as **STALE** and re-verify from primary sources before building on it. Do not
  silently pick a winner — that is a §6.2 rule 3 `TruthConflict`.
- If a claim cannot be verified, say **`UNVERIFIED`** explicitly rather than asserting it.
  `UNKNOWN` is preferred to invention (§6.6).

---

## 1.2 Scope Control (non-optional)

- Do exactly what was asked and nothing adjacent. Do **not** start documentation / `CLAUDE.md`
  edits, design docs, or "while I'm here" refactors unless explicitly requested. Report the
  adjacent problem; let the user decide whether it is in scope.
- Before spawning parallel Explore / Task agents, state the expected token cost and ask, unless
  the task is unambiguously a broad codebase census. **Prefer targeted grep first** — a lookup
  with a concrete symbol or filename is a grep job, not an agent fleet.

---

## 1.5 Environment & Commands

> Operational floor for a cold session. Doctrine is §6; this section is only *how to run things*.
> Full generated command catalog: [`docs/reference/cli-matrix.md`](docs/reference/cli-matrix.md).

**Interpreter / install.** In-repo venv: `venv\Scripts\python.exe` (Windows). `pip install -e .`
exposes the `src/` packages. **`pyproject.toml` declares NO base dependencies** — only optional
extras (`parquet`, `charts`, `live_rail`, `mt5_analytics`, `hummingbot`); `numpy` / `scipy` /
`scikit-learn` / `pandas` / `pyyaml` must already be in the environment (this is why
`.github/workflows/erp-test-harness.yml` pip-installs them explicitly after `pip install -e .`).

> **TWO venvs exist — pick `venv`, not `.venv`** (measured 2026-09-04): `venv` = Python 3.12.10
> with pytest + numpy/scipy/scikit-learn/pandas/pyyaml; `.venv` = Python 3.14.3 with the runtime
> libs but **no pytest**, so every floor below is unrunnable under it. Bare `python` on PATH is
> the Windows Store shim (neither venv) — always invoke the interpreter by path.

### Working Tree Preflight (before any measurement, parity run, or backtest)

1. `git status --porcelain` and `git stash list` — this repo routinely has **concurrent Claude
   sessions** writing to it. Uncommitted changes under `src/` mean the code you are about to
   measure is not the code any prior evidence was produced from: **STOP and report** before
   running any comparison against recorded findings (this exact collision has invalidated runs).
2. Confirm the interpreter actually in use:
   `venv/Scripts/python.exe -c "import sys; print(sys.prefix)"` — expect `D:\Tradelatest\venv`.
3. Echo the **exact data path and row count** being loaded before the run starts (a silent
   corpus/path substitution is indistinguishable from a correct run in the output).

**Tests — `pytest` whole is NOT the gate.** The full suite carries ~66 known reds (config
split-brain / branch-TP3 / LLM-env, F-018). Do not "fix" them ad hoc; run the curated floors:

| Command | What it is |
|---|---|
| `python scripts/maintenance/check_governance_invariants.py --all` | **The authoritative floor.** Curated `GREEN_FLOOR` (~28 targets: `tests/governance/`, `test_current_findings.py`, `test_doc_citations.py`, `test_session_log.py`, `test_construction_protocol.py`, …). The pre-commit hook and `.github/workflows/governance.yml` call this *same script*, so hook == CI by construction. Grows monotonically; never replaced by `pytest` whole (E-001F: a permanently-red gate enforces nothing). |
| `python scripts/governance/construction_protocol.py check` | The §3.3b one-command construction floor (`validate-impact` / `validate-completion <manifest>` for a full change). |
| `pytest -q -m "not slow" tests/harness tests/research/test_story_library_golden.py …` | The second CI job's path-scoped green subset (`.github/workflows/erp-test-harness.yml`). |
| `pytest` | Full suite **including the known reds** — diagnostic only, never a gate. |

Single test: `pytest tests/test_x.py::test_y -v` · by area: `pytest -k engine_runner` · coverage:
`pytest --cov=src --cov-report=term-missing`. Marker vocabulary is in `pyproject.toml`
(`slow`; `shadow_economic` / `capital_micro` are owner-gated — never run by default). No
`--strict-markers` by design.

### Long-Running Commands

- **The full suite takes over an hour** — last recorded full run `1:04:28` (35 failed / 3,284
  passed / 33 skipped, `pytest_full_run.log`). Never run it inline for a quick check: run the
  targeted file/nodeids first, and run the whole suite only in the background with output
  redirected to a log file.
- **Capture the baseline failure count BEFORE changing anything**, so a pre-existing red is not
  mistaken for your regression. Measured on `feature/truth-registry-v2` 2026-09-04: the green
  floor itself was **14 failed / 521 passed** (geometry-census freshness, model-path ratchet,
  gate2b closure ids, findings export, feature-math lint) — all pre-existing branch work. The
  correct move on a pre-existing red is to *report* it, not to fix unrelated code mid-task.

**Lint.** No `ruff` / `black` / `flake8` / `mypy` config exists. This repo's lint is *semantic*:
`scripts/analysis/feature_math_lint.py` (feature-math ownership) · `behavior_census.py` (§6.5
maturity) · `script_census.py` (SITS registration) · `config_reachability.py`.

**Run / orient.** Read `configs/production/ACTIVE_VERSION` **before** any config reasoning (§4.0
`ORIENT_RUNTIME`). Backtest: `python src/runtime/backtest_v2.py --csv data/mt5/XAUUSD_M15.csv
--output results` (XAUUSD M15 is the standing probe corpus). After any `params`-block edit:
`python scripts/maintenance/_compute_hash.py`.

**Commit gates (blocking, and inert until activated).** One-time per clone:
`git config core.hooksPath hooks`. `commit-msg` — a commit touching `src/**` or
`configs/production/**` needs a same-day `SESSION LOG ENTRY` in `assistant_project.md`, or
`[nolog]` in the message. `pre-commit` — runs the green floor when a governed path is staged
(`src/research/`, `src/features/`, `docs/governance/`, `tests/governance/`, `configs/formulas/`,
`scripts/analysis/`, `docs/current-findings.md`, …). `git commit --no-verify` is the escape hatch.

**Editing THIS file is test-enforced.** `CLAUDE.md` is not free prose — shortening it breaks floors:
- The Repository Truths Index table lives in `docs/current-findings.md` (moved out of this file
  2026-11-18) — `tests/test_current_findings.py` (every non-terminal F-id needs a row and a block);
  the same rows are parsed by `tests/test_research_family_registry.py` and
  `tests/test_measurement_contract.py`.
- Closure & Authority Index ↔ `docs/governance/closure_authority_index.json` —
  `tests/test_closure_authority_index.py` (rows, artifact links, status tokens).
- §6.8 must sit between §6.7 and §7 — `tests/governance/test_semantic_review_protocol.py`; §6.2's
  Drift-Protocol phrasing — `tests/governance/test_documentation_drift_protocol.py`.
- Every `path:line` code citation is checked within a ±30-line window — `tests/test_doc_citations.py`.
- `CLAUDE.md` is a compile input for `context/*.md` — `tests/test_context_compiler.py`.

---

## 1.6 File Writing

- Do **NOT** use bash heredocs (`cat <<EOF`) to create or patch files — use the **Write** or
  **Edit** tool. Heredocs in this repo have repeatedly mangled escaping, exceeded the spawn
  limit, and injected NUL bytes, each costing a repair cycle. Edit-by-`sed` on a governed doc
  carries the same class of risk.
- When a harness instruction in a given session tells you to prefer shell file-editing, that is
  a session-scoped preference; this repo-scoped rule is the one that has been paid for in
  repair cycles — say which you are following and why if they conflict.

---

## 2. Companion Documentation (read these when the task touches their domain)

> **Front door:** [`README.md`](README.md) is the repo entry point — Quick Start + the full
> 4-tier docs map + authoritative-source rules. Historical/point-in-time analyses live in
> [`docs/analysis/`](docs/analysis/README.md) (not living docs). The table below is the
> task→doc lookup.

| File                              | Covers                                                                               |
| --------------------------------- | ------------------------------------------------------------------------------------ |
| [`docs/book/README.md`](docs/book/README.md) | The canonical knowledge book — the repository reconstructed as a sequential, cross-referenced narrative (26 chapters, Parts I–VIII: Foundations → Market Understanding → Market Semantics → Decision Making → Execution → Governance → Research → Agent Intelligence). Read start-to-finish for onboarding, or jump to a chapter for one concept's canonical explanation. A map into the code, not a replacement for it — code always wins on conflict. |
| [`docs/reference/architecture.md`](docs/reference/architecture.md)       | Tech stack with versions, full directory tree, end-to-end data flow, design patterns, external integrations (llama.cpp / Groq / BitNet GGUF), production-config section index, CLI entry points. |
| [`docs/reference/conventions.md`](docs/reference/conventions.md)         | Naming rules (files / classes / constants / configs / JSONL), folder-placement table, the three error-handling modes (fail-fast / optional-import / fail-open), logging, import order, explicit anti-patterns. |
| [`docs/reference/schemas.md`](docs/reference/schemas.md)                 | Every dataclass (`Candle`, `Trade`, `BacktestConfig`, `RunRecord`, `CommandSpec`, `ToolStep`, `Plan`), enums (`CRTState`, `Direction`, `RejectReason`), the 48-dim `CANONICAL_FEATURES` schema (v6.0), `ValidationReport` / `GateResult` / `ExecutionPlan` shapes, production-config top-level keys, JSONL line schemas, cross-object relationships. |
| [`docs/reference/example-service.py`](docs/reference/example-service.py) | Golden reference template demonstrating fail-fast config load, `_require` strict accessor, `from_prod_config` factory, named flow logger, optional-import guard, circuit-breaker, structured APPROVE/REJECT return shape, CLI wrapper, and module-registration checklist. Copy this when adding new engines / gates / validators. |
| [`docs/reference/config-reference.md`](docs/reference/config-reference.md) | Section-by-section reference for every key in `configs/production/v1_multi_2026_03.json`: `params`, `engine_runner`, `fusion_engine`, `decision_engine`, `execution_planner`, `ultron_risk_gate`, `crt_engine`, `gaussian_scorer`, `rr_model`, `llama_gate`, `config_validator`, `governance`, `validation_summary`, `backtest`, `feature_monitor`, `tuner`, `training`, `portfolio`, `agent`, `inout`. Includes editing + rehashing rules. |
| [`docs/reference/testing.md`](docs/reference/testing.md) | pytest layout (51 files across 10 domains), how to run (whole / by domain / single), `pyproject.toml` test config, `conftest.py` role, coverage expectations per module, representative test patterns (assertion / invariant / parametrise / registry-exhaustiveness), conventions enforced by tests, guide for writing new tests, pre-promotion regression command. |
| [`docs/reference/agent-reference.md`](docs/reference/agent-reference.md) | Complete agent reference: 14 intents (pipeline / copilot / governance / cross-mode), 20 tools with args/write flags, deterministic `PLAN_REGISTRY` tables, `IntentRouter` regex+LLM classification flow, `PlanCompiler` API, `Executor` confirm-gate + path-guard, `AgentState`, audit log formats (`logs/agent_audit.jsonl`, `logs/agent_intent_log.jsonl`), agent config, REPL CLI, add-a-new-tool procedure. |
| [`docs/reference/governance.md`](docs/reference/governance.md) | End-to-end promotion workflow, `PromotionManager` API (`promote_from_report` / `promote_from_tuner_checkpoint` / `promote_direct` / `list_versions` / `load_version`), registry layout + archive naming, `configs/promotion_log.jsonl` line schemas (PROMOTED / PROMOTION_FAILED), `ShadowPromotionGate` two-gate flow, `MetaGovernorExecutor`, `PortfolioValidation`, rollback procedure, pre-promotion checklist, write-authority matrix. |
| [`docs/governance/DOCUMENTATION_DRIFT_PROTOCOL.md`](docs/governance/DOCUMENTATION_DRIFT_PROTOCOL.md) | Long-form of the §6.2 thin rule: the invariant (every code/config/runtime-truth change triggers a documentation-truth decision), the 5-step process (classify → impact → gate → synchronize → audit), the user-approval gate calibration, the audit-trail format, the completion criterion, and the F-038 worked example. |
| [`docs/governance/TASK_CLASSIFICATION_BEHAVIOR_POLICY.md`](docs/governance/TASK_CLASSIFICATION_BEHAVIOR_POLICY.md) | **ACTIVE:** Behavior-preservation is **task-class based** (`OBSERVATION_ONLY` / `BEHAVIOR_CHANGE_AUTHORIZED` / `EXPLORATORY_RESEARCH`). Historical baseline transition/event/trade hashes are comparison evidence, **not** permanent golden acceptance criteria (general hash-parity requirement SUPERSEDED 2026-07-14). |
| [`docs/architecture/signal-flow.md`](docs/architecture/signal-flow.md) | End-to-end candle→order linear walk for the CRT spine (Steps 1–7) with module / entry-point / config / failure-mode per step, the four async kitchen feeders (Governance, Training, AI Agent, INOUT) and where each joins the spine, cross-reference matrix, Mermaid swim-lane diagram. |
| [`docs/memory/`](docs/memory/README.md) | **Subsystem memory (navigation only):** policy + `*-memory.md` indexes (purpose, contracts, entry/exit, reading order, coverage). Load by task domain (§0). Deep reverse-engineered map (optional): [`docs/architecture/architecture-memory.md`](docs/architecture/architecture-memory.md). |

| [`docs/architecture/trigger-vocabulary.md`](docs/architecture/trigger-vocabulary.md) | LLM trigger-word vocabulary for owning the codebase: `Continue` / `Next step` / `Next plan` / `Validate` / `Implement` (Tier 1) + `Orient`/`Status` / `Map` / `Audit` / `Plan` / `Log` (Tier 2). Per trigger: action · docs loaded · exit condition. See §12. |
| [`docs/architecture/goal.md`](docs/architecture/goal.md) | North-star goal document (plain language): purpose, the happy flow (candle→order), the 8 invariants + five governance questions (invariant 8 = `RECOMPUTE != RECOVER`, 2026-08-23), the deviation policy (throughput-improving deviations OK if invariants hold), migration target. The "what good looks like" baseline. |
| [`docs/governance/MODEL_INTENT_AUTHORITY_REGISTER.md`](docs/governance/MODEL_INTENT_AUTHORITY_REGISTER.md) | **MIAR** — model *intent* authority (below ontology + feature pipeline, above implementations). Why each engine exists, non-goals, ownership matrix, alignment 🟢🟡🔴⚫. Machine twin: `docs/governance/miar_registry.json` · floor `tests/test_miar_registry.py`. |
| [`docs/architecture/intelligence-compounding.md`](docs/architecture/intelligence-compounding.md) | Long-form of CLAUDE.md §6.1: the repository as a self-compounding **intelligence substrate** (zero intelligence loss). Repository utility function, entropy principle, the goal-first chain, modules-as-frozen-thoughts, the three permanent checklists (User/Claude/System), 7-level intelligence ladder, strengthened Memory Rule, and the Stage 1→7 evolution path (with the "no premature framework" guardrail). |
| [`docs/governance/MEASUREMENT_CONTRACT.md`](docs/governance/MEASUREMENT_CONTRACT.md) | **Research Measurement Contract** — why research results weren't comparable (no recorded measurement basis: label derivation, cost model, gate mode, clock basis all lived as ambient `.env`/script state) + the fix. Frozen per-experiment schema (`measurement_contract.schema.json`, `MC-*` instances) + 27-seed adversarial mutation matrix (E-MT-00/E-MT-01, §1–§8, FROZEN v1.0.0 2026-07-10) subordinates 3 reusable per-asset-class **profiles** (`configs/research/measurement_contracts/*.v1.json`, `MP-*` namespace, §9) and the **L0 sufficiency criterion** bounding hygiene spend (§10). Claims bind via `docs/governance/research_family_registry.json` — the object(16)×layer(L0–L5) atlas of what's been researched about what, seeded from history, currently `Contract:UNKNOWN` on every finding. Current state: `MEASUREMENT_LAYER_STATUS=OPEN`, 0 sealed `MC-*` instances, 0/27 probes built — see the Closure & Authority Index below. Human-language picture: `docs/topics/research-measurement-contract.md`. |
| [`docs/governance/SUJAN_CRT_IDENTITY_EXTRACTION_SYSTEM.md`](docs/governance/SUJAN_CRT_IDENTITY_EXTRACTION_SYSTEM.md) | **Sujan CRT Semantic Lock** — identity-first extraction prompt. Load before any Sujan implementation, `SEM-*`, `MC-*`, ontology edit, or backtest. Prevents Conversation→Interpretation→Compression→Implementation→Backtest mutation (the SEM-031 → F-095 failure). Identity primary; measurement downstream. Unknowns allowed. Coding LLM cannot self-certify identity. Grok overlay: `.grok/rules/sujan-crt-identity-lock.md`. |
| [`docs/governance/SCHEMA_EVOLUTION_CONTRACT.md`](docs/governance/SCHEMA_EVOLUTION_CONTRACT.md) | **Schema Evolution & Preservation Workflow** — load before bumping any versioned schema (`SCHEMA_VERSION`, `schema_version`, or similar). Declaration-token + typed-slot model (`TRACKS_HEAD` / `ACCUMULATES` / `FROZEN` / `DERIVED`); machine-readable registry `docs/governance/schema_version_registry.json`, floor `tests/governance/test_schema_version_registry.py`. Worked example: the F-107 `v5.0→v6.0` feature-schema bump that shipped without propagating to `identity/tokens.py`/`identity/certify.py` — discovered and fixed 2026-09-18. |
| [`docs/reference/cli-matrix.md`](docs/reference/cli-matrix.md) | Auto-generated command catalog (from `control_plane/registry.py`): every CLI invocation, artifacts, suggested next step. Authoritative for "how do I run X." |
| [`docs/reference/abbreviations.md`](docs/reference/abbreviations.md) | Glossary of ID prefixes and shorthand (FM / UNK / SEM / FAM / MKT / GP / SP / SPP / GD / IC / CN / CT / BD / JN / SITS / ERP …), each tied to the file that defines it; unverified expansions are marked. Navigation aid — source wins on conflict. |
| [`assistant_project.md`](assistant_project.md) | Persistent session log — every LLM response since April 2026 is timestamped and archived here. Contains the architecture migration doctrine, all past decisions, the five governance questions, and a complete audit trail. Always check before re-opening a resolved thread (§3.4 item 7). Governed by CLAUDE.md §6 (Persistent Logging Mandate). |
| [`active_models.yaml`](active_models.yaml) | **Loaded first in every Claude session.** Machine-readable model registry (schema v2.1, four truth layers `intent`/`runtime`/`evidence`/`status`): CRT engine (9 states, exact detection logic), Gaussian (live 3-feature heuristic; v4_mirrored 38-dim NB is experimental/unwired), BitNet config, zone gate, RR model, strategy modules, engine-runner orchestration. Each model also carries v2.1 `reachability` (telemetry/tests/topics/framework-ids) + descriptive-only `optimization` + `evidence.conflicts`/`hypotheses`. Source-verified against `crt_engine_v2.py`, `feature_schema.py`, `model_registry.py`. |

**Machine-readable truth sources** (reachable from `active_models.yaml` `meta.machine_readable_sources`; artifacts are GENERATED/seeded — edit the source/seed, never the artifact under gitignored `data/`):

| Artifact | Source of truth | Regenerate | Guard |
|---|---|---|---|
| `data/findings.jsonl` | [`docs/current-findings.md`](docs/current-findings.md) | `python scripts/governance/export_findings.py` | `tests/test_findings_export.py` |
| `data/hypothesis_registry.jsonl` | `scripts/governance/seed_hypothesis_registry.py` | run the seed | `tests/test_hypothesis_registry.py` |
| `data/framework_registry.jsonl` | `scripts/governance/seed_framework_registry.py` | run the seed | `tests/test_framework_registry.py` |
| `data/script_registry.jsonl` | stubs `docs/governance/script_registry_stubs.jsonl` + overlays in `scripts/governance/seed_script_registry.py` | `python scripts/analysis/script_census.py --write-stubs …` then `seed_script_registry.py` (+ `generate_script_matrix.py`) | `tests/test_script_registry.py` + `tests/test_script_matrix_sync.py` |
| `active_models.yaml` (v2.1) | hand-maintained, source-verified | — | `tests/test_active_models_registry.py` + `tests/test_crt_state_invariants.py` |
| `data/jsonl_claim_catalog.jsonl` | [`docs/governance/jsonl_claim_catalog.yaml`](docs/governance/jsonl_claim_catalog.yaml) (the CC-*/STR-* CAN/CANNOT vocabulary; **advisory**) | `python -m governance.jsonl_claim_catalog` | `tests/test_jsonl_claim_catalog.py` |
| `configs/research/measurement_result_log.jsonl` (committed audit, append-only) | hand-appended by `src/governance/measurement_result_log.py`; **not** generated | — | `tests/test_measurement_result_log.py` |
| `context/*.md` (Portable Mind) | canonical docs (the `Compile` trigger) | `python scripts/context/build_context.py` | `tests/multi_llm/test_context_compiler.py` |

Schemas: [`docs/reference/schemas.md §9.4–9.8`](docs/reference/schemas.md). Tier separation: PRIMARY (findings doc, seed scripts, stubs/overlays, `active_models.yaml`) → GENERATED (`data/*.jsonl`) → RUNTIME (`logs/*.jsonl` event streams). Never hand-edit a GENERATED artifact.

---

## 3. How to Work With This Codebase

### 3.1 Adding a new feature (canonical pattern)

1. **Place the module.** Pick the right subpackage from `CONVENTIONS.md §2`. Scoring engine → `src/engines/`; decision/risk logic → `src/core/`; validator → `src/config_layer/`; governance gate → `src/governance/`; live-mode code → `src/inout/`. Never put production logic in `scripts/`.
1b. **If you add a runnable script** under `scripts/**` or repo-root `*.py`, register it the same turn (SITS): `script_census.py --write-stubs` → `seed_script_registry.py` → `generate_script_matrix.py` (see `docs/reference/conventions.md` §2.1). Unregistered paths fail the GREEN_FLOOR coverage test.
2. **Copy `docs/reference/example-service.py`** into the chosen folder, rename, and keep its structure: `_load_*_cfg()`, `_require()`, dataclass with `from_prod_config`, named flow logger, public `PascalCase` class with typed methods, private `_snake_case` helpers.
3. **Add a new section to `configs/production/v1_multi_2026_03.json`** containing every tunable. No magic numbers in Python.
4. **Re-hash the config:** `python scripts/maintenance/_compute_hash.py`.
5. **Wire the module into its orchestrator.** Engine → add key to `core/engine_runner.EXPECTED_ENGINES`; validator → call from `PromotionManager` or `live_engine_hook`; risk check → extend `UltronRiskGate.evaluate()`.
6. **Write pytest tests** in `tests/`. Cover the APPROVE path, every hard-failure branch, the circuit-breaker open path (if external I/O), and the optional-dep absent path.
7. **Promote** with `python src/governance/promotion_manager.py promote --checkpoint results/tuner/checkpoint_multi.json --version v2_<label>_<YYYY_MM> --data-dir data/`. Promotion fails unless `ValidationReport.decision == "APPROVE"`.

### 3.2 Adding a new "DB model" (really: dataclass / config section)

This codebase has no ORM. "Models" are one of:

- **Value object** → `@dataclass` in the owning subpackage. Provide `from_prod_config(cls, cfg: dict) -> "Self"` if any field is config-driven.
- **Enum** → `class X(Enum):` with `SCREAMING_SNAKE_CASE` members. See `CRTState`, `Direction`, `RejectReason` in `src/config_layer/state_identity.py` (re-exported by `crt_engine_v2`).
- **Config section** → new top-level key in `configs/production/v1_multi_2026_03.json`, consumed via `get_prod_section("<name>")`. Register the required keys in a `_require` helper at module load (fail-fast).
- **JSONL event line** → self-contained `dict` with `timestamp` + `kind`; append only. Document the shape in `docs/reference/schemas.md §9`.
### 3.3 Adding a new "API endpoint"

There is **no REST API**. The three surfaces that accept external input are:

| Surface                    | How to add                                                                         |
| -------------------------- | ---------------------------------------------------------------------------------- |
| **CLI entry point**        | New script in `scripts/<category>/` that imports from `src/` and uses `argparse`. Never define business logic in the script — it must be a thin wrapper. |
| **Control-plane command**  | Register a `CommandSpec` in `src/control_plane/registry.py` (name / category / argv template / params). The HTTP UI at `localhost:8787` picks it up automatically via `ControlPlaneAPI.commands_payload()`. |
| **Agent tool**             | Add to `src/agent/tool_registry.py` (name, args schema, handler). Add the intent → tool sequence to `PLAN_REGISTRY` in `src/agent/plan_compiler.py`. Deterministic by design — do not route planning through the LLM. |

### 3.3b Construction Protocol (non-optional — Gate 6, 2026-07-08)

Every repository modification follows the **Repository Construction Contract**:
[`docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md`](docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md).
Classify the change against [`docs/governance/change_contracts.json`](docs/governance/change_contracts.json)
→ BUILD_IMPACT_MANIFEST (blocking UNKNOWN = STOP) → implement through the canonical authorities
(ontology → registry → implementations; **never local formula math** — new quantities are registered
first) → `python scripts/governance/construction_protocol.py validate-completion <manifest>`.
One-command floor: `construction_protocol.py check`. Enforcement is mechanical (census FRESHNESS floor
+ extended GREEN_FLOOR in CI): a completion claim with ungoverned feature math, undeclared changed
surfaces, or failing/stale checks is DENIED by the validator regardless of prose.

### 3.4 Key files to always check before making changes

Before touching any code, read these in order:

1. `CLAUDE.md` (this file)
2. `configs/production/v1_multi_2026_03.json` — the single source of truth for every tunable
3. `docs/reference/architecture.md` §3 (data flow) — know which layer you are modifying
4. `src/core/engine_runner.py` — the orchestrator that every decision path passes through
5. `src/config_layer/config_validator.py` — defines what "valid" means for a config
6. `src/governance/promotion_manager.py` — the only path to production
7. `assistant_project.md` — check recent session-log entries before re-opening resolved threads
8. If available at `graph.dot` / pyan output — the live dependency graph (`scripts/analysis/gen_pyan.py`). Cite nodes when discussing flow: `ModuleA → FunctionB → ClassC` (per dependency graph).

### 3.5 Walk & time-to-target lookup (one walk authority, 2026-11-18)

Any research or validation that walks bars after an entry (stop/target hit, R achieved,
MFE/MAE, bars or time to 1R/2R/TP) **calls these — never a new bar loop.** All live in
[`src/execution/primitives/forward_walk.py`](src/execution/primitives/forward_walk.py)
except the production two-target trade. Guarded by `tests/research/test_level_touches.py`.

| Question | Call |
|---|---|
| One stop + one target, levels as ATR multiples | `forward_walk(signal, …)` (`exit_model` intrabar_fixed / trailing / close_only; `adverse_fill`; `tie_break`) |
| Same, levels already as prices (recorded trade, anchor ± k·σ) | `walk_prices(direction, entry, sl, tp, …)` — also returns exit price, stop in force, gap flag |
| Production trade — TP2-final since 2026-10-29 (no TP1 event, original stop, stop first on a shared bar) | `execution.primitives.multi_tp_walk(..., partial_fraction=0)` ≡ `walk_prices(…, tp=TP2)`. With a partial it is the pre-2026-10-29 production (F-088) / a research arm |
| When was 1R / 2R / any R level first touched, ignoring exits | `level_touches(…)` — bar, index, gap, order vs stop (`same_bar_as_stop` = OHLC cannot order it); price comparison as the engine does it |
| On which bar would production fill a target at that level | `level_touches(…).levels[k]` with `production_fill` True — that bar is the production TP2 fill bar |
| Bar touch → elapsed time | `touch_window(entry_time, touch_bar_open, bar_length)` — an (earliest, latest) window, never one number |
| Exact touch time | `refine_with_prints(prints, …)` — needs timestamped prints; None = unresolved |
| Exit-agnostic MFE/MAE labels | `horizon_excursion(…)` (view over `level_touches`) |
| R outcome with cost model in its identity | `semantics.trading.outcome.measure_outcome` (TRS-08); `touch_levels_r=(1.0, 2.0)` adds `touches` |

OHLC never gives an exact time to 2R: report the bar window, and say so. Deliberate second
implementations are cross-checks, not copies: `oracle/reference_walker.py`, `gpu/barrier.py`.
Originals of the migrated copies: `archive/retired_walk_copies_2026-11-18/`.

---

## 4. Current Known Constraints & Limitations

> ### 4.0 Active Version Resolution (Mandatory) — `ORIENT_RUNTIME`
> Version truth is **file-driven and branch-scoped**, never inferred from memory or history.
> Before any planning, backtest, promotion, forensic, or config reasoning, run `ORIENT_RUNTIME`:
> **(A)** read `configs/production/ACTIVE_VERSION`; **(B)** load that config via `get_prod_config()`;
> **(C)** verify its keys exist in the in-code schema (`CRTConfig` / `ConfigBuilder`);
> **(D)** record `ACTIVE_VERSION=<version>`; **(E)** only then plan or execute.
>
> **Runtime Truth Precedence** (a lower tier may *describe* history but **never overrides** a higher tier):
>
> | Tier | Source | Authority |
> |---|---|---|
> | **0** | `configs/production/ACTIVE_VERSION` | the only runtime truth |
> | **1** | schema physically present in code (`CRTConfig`, `ConfigBuilder`) | what can actually load |
> | **2** | `configs/promotion_log.jsonl` | promotion history |
> | **3** | `assistant_project.md` · historical findings · old audit reports | past states only |
> | **4** | LLM / session memory | weakest; advisory |
>
> The runtime already enforces Tier 0 — `get_active_version()` fail-fasts with `RuntimeError`
> (`src/config_layer/production_config.py`). The split-brain risk is at the **reasoning layer**: an
> agent reading a stale finding can *infer* the wrong version. If a config carries keys absent from
> `CRTConfig`, `ConfigBuilder._validate_override_keys` raises `ValueError: unknown override key(s)`
> (`src/config_layer/config_builder.py`) — conclude **"schema/version mismatch," do NOT migrate or
> execute**, and surface it per §6.2. Active on `patch` = `v2_multi_2026_04` (F-016); v4 loads only
> on the post-TP3 code line.

- **Python `>=3.10` only.** `pyproject.toml` pins it; CI will not cover earlier versions.
- **Single production config version is active at a time.** Archived versions are preserved as `{version}_archived_{ts}.json` but are not hot-swappable — rollback requires restoring and re-loading.
- **Four engines are mandatory.** `EXPECTED_ENGINES = {"crt", "gaussian", "zone_gate", "rr"}`. Removing one without updating the completeness check will produce silent partial fusion.
- **No lookahead is allowed in backtests.** `BacktestRunner` streams candle-by-candle; feature builders that peek ahead will break determinism and must be rejected in review.
- **LLM is a tie-breaker, not a hot-path dependency.** `llm_inference_client` returns neutral `1.0` after `fail_count_disable` failures. Any code path that cannot tolerate that fallback is broken by design.
- **Windows console encoding.** Non-ASCII output must go through `src/utils/console_safe.py` (cp1252 fallback). Direct `print` of arbitrary strings in CLI entry points risks `UnicodeEncodeError`.
- **Control plane is localhost-only.** No auth layer, no TLS — do not expose `localhost:8787` externally.
- **Schema hash is load-bearing.** Any change to `CANONICAL_FEATURES` or `FEATURE_SCHEMA` invalidates the baseline and requires `python src/runtime/baseline_capture.py --label <new>` before training.
- **`CRTState` transitions are not a free graph.** The legal map is **9 states** (golden path `RANGE → SWEEP → DISPLACEMENT → EXPANSION → RETEST → EXECUTION → RESOLUTION`, plus the `SHADOW_PENDING` branch `RANGE ↔ SHADOW_PENDING → SWEEP` (Phase 1) and the `EXPIRED` TTL branch `EXPANSION → EXPIRED → RANGE` (Phase 3b soft-archive)). Authoritative: `VALID_TRANSITIONS` (`state_identity.py:69` seed — extracted from `crt_engine_v2` 2026-07-18 to break the state-loader import cycle, re-exported for back-compat; immutable view `state_topology.py:109`) / `event-taxonomy.md §3`.
- **No database.** Any request to "add a table" or "use the ORM" is a convention break — consult `docs/reference/schemas.md §1` before proposing alternatives.
  **EXCEPTION (2026-09-17, user-approved, STORY-43.1):** as result volume grows, a **read-only**
  DuckDB query layer over the existing Parquet/JSONL artifacts is permitted for results analysis —
  JSONL/CSV/Parquet remain the system of record, there is no write/DDL path, and the layer fails
  closed on ambiguous run/corpus mixing (safe query contract: STORY-43.2). This does **not**
  authorize an ORM, a mutable table, or any new system of record.
- **Never read `.env` (secrets).** `.env` contains live secrets (API keys, tokens). Do NOT open, read, print, cat, grep, or echo it, and never copy its contents into responses, logs, commits, docs, or memory files. If a key name is needed, reference the variable name only — never its value. Read config from `configs/production/*` instead.

---

## 5. Preferred Response Style (when helping with this codebase)

- **Follow existing patterns, never introduce new ones.** If a pattern is not already in `docs/reference/conventions.md` or in `docs/reference/example-service.py`, do not invent — ask.
- **Show minimal diffs.** Surgical edits keyed by file path and line number. No full-file rewrites. Preserve surrounding whitespace and comment style.
- **Flag conflicts explicitly.** If the request breaks an existing convention (magic numbers, skipped gates, partial fusion, lookahead, stringly-typed enums, API-wrapper around stdlib HTTP), call it out before producing code and propose the compliant alternative.
- **Be concrete.** Reference actual file paths, class names, and function signatures from the codebase — never generic placeholders like `your_module`.
- **Compress explanation.** Short prose on the *why*, code on the *what*. If a topic was covered in a prior `assistant_project.md` entry, reference the entry instead of repeating.
- **No preamble, no padding.** Start with `ORIENT → PROBE → IMPLEMENT → SELF-DOCUMENT` per §7 below.

---

## 6. Persistent Logging Mandate (non-optional)

- On EVERY assistant response, append the exact `📝 SESSION LOG ENTRY` block to `assistant_project.md` at repo root.
- If `assistant_project.md` does not exist, create it immediately and then append.
- A response is incomplete unless both are done:
  - the log block is shown in the response, and
  - the same block is persisted to `assistant_project.md`.
- Never defer this write. Do not skip for short replies.

### Two logs — route by dimension (non-optional)
There are **two** SESSION LOG files, same `📝 SESSION LOG ENTRY` format, routed by what the response did:
- **`assistant_project.md` — the CODEBASE log.** Engineering/research on the trading system: code,
  config, findings, backtests, and tooling builds (incl. building the `multi_llm/` layer — that is
  code). The test (`test_session_log.py`), rotation, and commit-hook target THIS file.
- **`llm_project_assistant.md` — the WORKFLOW log.** The *operation* of the multi-LLM workflow:
  handoff cycles (who did what), cross-model coordination decisions, protocol/role/queue evolution,
  discussion-level meta. Human-readable companion to `multi_llm/turn_ledger.jsonl`
  (`test_llm_project_assistant_log.py`).
- **Tie-breaker:** a change to governed code/config/findings → codebase log (the commit-hook needs it
  there); workflow-only → workflow log; genuinely both → log the primary dimension + a one-line
  cross-link (never duplicate full entries — §6.2). Both are bounded by the same rotator
  (`rotate_session_log.py [--file llm_project_assistant.md]`).

---

## 6.1 Intelligence Compounding Doctrine (non-optional)

> Complements §6. The repository's purpose is **zero intelligence loss + continuous
> compounding**, not file preservation. Full long-form (utility function, entropy principle,
> 3 checklists, evolution path): [`docs/architecture/intelligence-compounding.md`](docs/architecture/intelligence-compounding.md).

**North star (the one frozen sentence):** *The repository exists to preserve and compound
meaning, not information. Every tool output must ultimately be interpreted in terms of the
user's economic objectives, because **intelligence is an ROI-weighted belief change that
increases the probability of achieving the user's long-term objectives — not accumulated
data.***

**Intelligence ≠ information.** Data, logs, artifacts, and tool outputs are **not**
intelligence until their meaning + goal-anchored ROI + belief-impact are captured. ROI without
a goal is undefined — so every interpretation starts from the user's objective.

**The chain (goal-first, never belief-in-the-abstract):**
`User Goal → Economic Objective → Tool → Output → ROI Evaluation → Belief Update → Memory →
Future Decisions → Goal Probability`.

**Meaning over data.** Never treat a tool output as an isolated fact. Raw `Tool output →
Memory` is forbidden; the path is `Tool → Output → Purpose → User Intent → Economic Objective
→ ROI → Belief Update → Memory`.

**Modules are frozen thoughts.** Understanding *what* code does is insufficient. *Modules are
not assets; they are manifestations of user intent.* Continuously reverse-engineer
`Module → Purpose → User Thought → Economic Meaning → Long-Term Wealth Contribution`. Losing
this chain — the economic *why* — is the true intelligence loss; the code itself is
recoverable. **Artifacts are recoverable. Meaning is not.** (immutable doctrine) Artifacts
without meaning are noise.

**Per-result ROI check.** After a consequential tool result, ask: (1) which goal/economic
objective did this serve? (2) did it move that goal's probability? (3) what belief changed?
(4) what should stop being explored? (5) what next? A null/negative financial result with a
clear conclusion (e.g. "EMA gate non-binding → stop optimizing it, redirect to the session
bottleneck") is **high knowledge-ROI** — preserve it.

**Operational hook:** every response's SESSION LOG carries a `Belief Update / ROI / Goal` line
(§7.4). Durable belief changes (confirmed/invalidated hypotheses, dead ends, economic meaning,
confidence shifts) are saved as a **memory file** (`feedback`/`project` type) per the Memory
mandate — not left only in the session log. The enemy is fragmented meaning, not missing data.

---

## 6.2 Repository Truth Maintenance Doctrine (non-optional)

> Complements §6/§6.1. Purpose: **zero silent truth divergence.** Most "bugs" in this repo's
> history (the F-007/F-016 version split-brain, feature-dim drift, config illusions, stale
> analyses) are *documentation entropy* — uncontrolled truth duplication — not code errors. The
> repository must grow **more compressed and self-consistent** over time, not more fragmented.

**Record systems (authority on conflict):** runtime/config = `configs/production/*` + the §4.0
precedence · flow/schema = [`docs/architecture/signal-flow.md`](docs/architecture/signal-flow.md) / [`docs/reference/schemas.md`](docs/reference/schemas.md) ·
**conclusions** = [`docs/current-findings.md`](docs/current-findings.md) (living) · **history** =
[`docs/analysis/`](docs/analysis/readme.md) (point-in-time, *not* living) · how they connect =
[`docs/knowledge-map.md`](docs/knowledge-map.md) · when = [`docs/timeline.md`](docs/timeline.md).

**The seven rules:**
1. **Existing-doc-first.** Before creating any new doc, find the doc that already owns the topic and update it. A new standalone file is the last resort.
2. **Detect drift, classify it.** For any claim, compare code vs docs vs findings vs tests: `ALIGNED` (no-op) · `DOC_DRIFT` (code wins → fix the doc) · `CODE_DRIFT` (doc wins → fix the code) · `AMBIGUOUS` (→ rule 3).
3. **Never silently resolve a conflict.** When authorities disagree and the winner is unclear, do NOT edit either side or invent a third answer — surface a `TruthConflict` (source A, source B, evidence, impact, recommendation) and ask the user.
4. **Preserve history; never delete truth.** Mark superseded items `SUPERSEDED` / `INVALIDATED_BY` / `BRANCH_SPECIFIC` and keep the row (append-discipline). History is kept for replay; truth evolves on top of it.
5. **Minimize doc count.** Prefer one evolving topic/findings doc over many `finding_N.md`. Move point-in-time studies to `docs/analysis/`; keep `docs/topics/` curated.
6. **Synchronize, never in isolation.** Code change → check docs / tests / findings / topics. Doc change → check code / tests. Finding change → check indexes / citations.
7. **Branch-scoped truth.** State version/runtime truth per-branch (see §4.0), never globally.

### Documentation Drift Protocol (non-optional)
**The invariant:** *every code / config / runtime-truth change triggers a documentation-truth
decision.* Reporting a discrepancy is necessary but **not sufficient** — a turn that finds drift is
**incomplete** until the doc decision is made and recorded. Run the 5 steps: **classify** (rule 2) →
**present impact** (believed vs true, artifacts affected, whether a conclusion downgrades — rule 3
`TruthConflict` shape) → **gate** → **synchronize** all affected artifacts (rule 6 + §6.3 + §6.4 +
Findings Mandate) → **audit-trail entry** (rule 4 + E-001 "fix the SOURCE, not just chat").
**Gate calibration:** *auto-fix* unambiguous `DOC_DRIFT`/`CODE_DRIFT` that changes no registered
conclusion (stale path, scope sentence); **require user approval** only for `AMBIGUOUS`/split-brain,
for any change that **downgrades/reverses a finding**, or for edits to an active config /
`ACTIVE_VERSION`. **Completion criterion:** a task touching governed code/config/runtime is not done
until doc-impact is assessed + gated updates approved + an audit entry recorded (extends the §7.4
SESSION LOG close). Full process + audit-trail format + the F-038 worked example:
[`docs/governance/DOCUMENTATION_DRIFT_PROTOCOL.md`](docs/governance/DOCUMENTATION_DRIFT_PROTOCOL.md).
Grants no new authority.

### Findings Mandate (the `§6.2` cited by `docs/current-findings.md`)
When a session **validates or overturns** a conclusion, add or flip a finding in
[`docs/current-findings.md`](docs/current-findings.md) the **same turn**: set
`Validated` / `Revalidate-by`, cite non-empty `Evidence`, fill `Reversal` when it overturns a prior
belief. **Never delete** — mark `SUPERSEDED` / `RETIRED` and keep the row. `Confidence` ∈
`Certain · Likely · Possible`. Never silently revive a `KILLED` / `FROZEN` Funding-Ledger
initiative (meet its Reopen Conditions **and** file a SESSION LOG entry). **Evidence paths must be TRACKED, not merely present** — a
citation to a file that exists only on the author's disk points at nothing from any other clone (the
gate reads `git ls-files`, not the filesystem; existing debt is pinned in a shrink-only ratchet).
Enforced by
`tests/test_current_findings.py`.

### Epistemic Integrity Pre-Registration Ritual (Program E-001)
Before registering any finding, run the following 6-question check (from
[`docs/governance/EPISTEMIC_INTEGRITY.md`](docs/governance/EPISTEMIC_INTEGRITY.md)):

1. **What artifact supports this?** (file:line required)
2. **Could INSUFFICIENT explain the observation?**
3. **Am I upgrading sign noise into meaning?**
4. **Is this statistical or economic?** (Authority-Ladder check: Level 1 ≠ Level 2)
5. **Is the parent stronger than the children?** (E-001E invariant)
6. **Would I phrase this differently after seeing raw counts?**

If any answer exposes uncertainty, confidence must be downgraded or status set to HYPOTHESIS.
Mandatory phrase when an E-001 failure class is discovered:
> **"Caught me overclaiming; I owe you a correction."**
A pre-registration correction is evidence governance succeeded — not failure.

**Correction = fix the SOURCE, not just the chat (non-optional).** A retraction is incomplete if it
lives only in the reply — the false claim stays recorded and **re-propagates to future sessions**.
So the *same turn* you retract, also **fix every recorded instance** of the false claim — the memory
file, the finding's `Reversal:`, the doc — marking it `CORRECTED: <old> -> <new>` (never
silent-delete; preserve history per §6.2 rule 4). Then state how the *true* fact was verified
(command/file:line), not just that you were wrong. (Worked example: "docs/ is gitignored" was a
mis-diagnosis of *untracked* as *ignored* — `.gitignore` has no `docs` rule; the memory entries
carrying it were `CORRECTED` 2026-06-24, not just corrected in chat.)

Full charter: [`docs/governance/EPISTEMIC_INTEGRITY.md`](docs/governance/EPISTEMIC_INTEGRITY.md).
Enforced by `tests/governance/test_epistemic_invariants.py`.

### Repository Truths Index
One row per non-terminal finding (id, type, one-line conclusion, confidence) lives in
[`docs/current-findings.md` → Repository Truths Index](docs/current-findings.md#repository-truths-index),
next to the full records, which are **authoritative on conflict**. Read it before relying on a
past conclusion; `tests/test_current_findings.py` keeps index and records in step.

### Closure & Authority Index (thin, always-loaded)

> **Machine-readable registry (authoritative for index shape + status tokens):**
> [`docs/governance/closure_authority_index.json`](docs/governance/closure_authority_index.json)
> — enforced by `tests/test_closure_authority_index.py`. Detailed proof stays in each surface's
> authoritative artifact; this index is navigation only.

**Invariant:** `CLOSURE IS BOUNDARY-SCOPED AND NON-TRANSITIVE.`

A CLOSED upstream subsystem does **not** make a downstream join, query surface, model, artifact,
or decision path CLOSED. Only the named authoritative closure artifact establishes closure for
the declared boundary.

**Distinctions (non-optional):**
`AUDITED != CLOSED` · `LINEAGE CLOSED != ECONOMICALLY VALIDATED` · `UPSTREAM CLOSED != DOWNSTREAM CLOSED` · `RECOMPUTE != RECOVER`

**Reopen policy (CLOSED surfaces only):** reopen only when (1) governed code/config/artifact
dependencies inside the declared boundary change; (2) a closure invariant or mechanical check
fails; (3) new contradictory evidence invalidates the closure claim; or (4) the authoritative
closure artifact defines an explicit revalidation condition that fires. Residual non-blockers
listed in an artifact do **not** reopen closure.

| Surface | Status | Scope (boundary) | Authoritative artifact | Frozen? | Reopen |
|---|---|---|---|---|---|
| CRT | **OPEN** | OHLCV → CRT `TRADE_OPENED` only — reopened 2026-08-13 by F-074 directional displacement | [`docs/governance/crt_closure_report.md`](docs/governance/crt_closure_report.md) | no | re-close only after re-certification |
| CRT object relations (CT-009) | **CLOSED** | Declared joins among M15-SLR / HTFBuilder / ParentRange / detect_sweep / ResetLogic / SMC founding — **not** CRT, not SEM-011 domain meaning, not G001 | [`docs/governance/crt_object_relations_closure.md`](docs/governance/crt_object_relations_closure.md) | yes | default closed policy |
| Geometry static lineage (Gate 5) | **COMPLETE** | Static geometry derivation-site lineage packaging (≠ domain CLOSED) | [`docs/governance/geometry_static_lineage_report.md`](docs/governance/geometry_static_lineage_report.md) | no | not CLOSED — advancement |
| Canonical Feature Code Surface | **CLOSED** | 38-dim code surface (formula/PIT/write-sites); **not** economic artifact admissibility | [`docs/governance/canonical_feature_code_surface_closure-2026-07-11.md`](docs/governance/canonical_feature_code_surface_closure-2026-07-11.md) | yes | default closed policy |
| Feature layer mutation freeze | **COMPLETE** | Mutation freeze + vector regression pin after 2026-07-18/19 queue; **not** L6 / not `FEATURE_PROGRAM_CLOSED` | [`docs/governance/feature-layer-mutation-freeze-2026-07-20.md`](docs/governance/feature-layer-mutation-freeze-2026-07-20.md) | yes | accepted future programs only |
| Feature Query Surface | **AUTHORITY_ACTIVE** | Read-only join API over existing artifacts (`feature_surface_query.py`) | [`scripts/governance/feature_surface_query.py`](scripts/governance/feature_surface_query.py) | no | not CLOSED — tooling |
| Gaussian lineage | **AUDITED** | Dual-track heuristic/ML observational audit; NO retrain/promote authority | [`docs/governance/gaussian_lineage_audit.md`](docs/governance/gaussian_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| ZoneGate lineage | **AUDITED** | Active geometric HARD gate + no marginal value (F-036/F-041B); PIT_UNCLEAN economic | [`docs/governance/zonegate_lineage_audit.md`](docs/governance/zonegate_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| RR lineage | **AUDITED** | Three contracts (polarity / rr_fusion inert / F-048 mismatch **RESOLVED 2026-07-24** — gate removed, economics owned by UltronRiskGate); not remediated re: rr_fusion | [`docs/governance/rr_lineage_audit.md`](docs/governance/rr_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| BitNet lineage | **AUDITED** | INERT + conditional skew; `use_bitnet=false` on active patch | [`docs/governance/bitnet_lineage_audit.md`](docs/governance/bitnet_lineage_audit.md) | no | AUDITED ≠ CLOSED |
| TradeNet lineage | **AUDITED** | INERT / UNWIRED fusion neural slot (F-005); wire-up only via `TN_QUAL_V1` | [`docs/governance/tradenet_lineage_audit.md`](docs/governance/tradenet_lineage_audit.md) · [`tradenet_qualification_protocol.md`](docs/governance/tradenet_qualification_protocol.md) | no | AUDITED ≠ CLOSED |
| Research Measurement Contract | **OPEN** | Whether any research claim carries measurement-contract admissibility; schema+registry+3 profiles exist, 0 sealed `MC-*` instances, 0/27 probes implemented, all profiles `DRAFT` | [`docs/governance/MEASUREMENT_CONTRACT.md`](docs/governance/MEASUREMENT_CONTRACT.md) | no | advances only on a real E-MT-00+E-MT-01 pass |
| Canonical layer identity (L0–L5) | **CLOSED** | Equality of OHLC / Feature Values / Feature States / CRT States / Geometry / Outcome — primary keys, lineage, immutability (`RECOMPUTE != RECOVER`), versioning, archive. **Not** storage, writers, readers, migrations, CRT recert, or G001. Phase 1 CLOSED / FROZEN v1.0.0, user-accepted 2026-08-23. | [`docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md`](docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md) | yes | default closed policy |
| Storage preservation (L0–L5) | **CLOSED** | What must be preserved so the same object can be recovered — Store→Load→Identity Check, persist+validate every frozen PK, RESET first-class, all-six admissibility. Subordinate to identity; does **not** reopen it. **Not** a physical store, writers, readers, migrations, replay, or G001. Phase 2 CLOSED / FROZEN v1.0.0, user-accepted 2026-08-23. | [`docs/governance/STORAGE_PRESERVATION_CONTRACT.md`](docs/governance/STORAGE_PRESERVATION_CONTRACT.md) | yes | default closed policy |
| Physical storage architecture | **CLOSED** | File-backed identity-addressed store (Class A declaration / B identity record / C binding). Occupancy stored, not folded. Admissibility PASS. **Not** live-spine wiring, not existing `data/` files declared preserved, not G001. Phase 3 CLOSED / FROZEN v1.0.0, user-accepted 2026-08-23. Phase 4 Identity Check: `src/identity/`. | [`docs/governance/PHYSICAL_STORAGE_ARCHITECTURE.md`](docs/governance/PHYSICAL_STORAGE_ARCHITECTURE.md) | yes | default closed policy |
| Measurement provenance (MPA v1) | **OPEN** | Whether a claim-bearing decision's FOUR origin slots (evidence / hypothesis / measurement contract / measurement execution) resolve to targets that exist. **Not** whether the claim is true, economic, or authorised; **not** SESSION LOG entries as subjects; **not** measurement admissibility (that is the E4 seal, mt01 0/27). Spine shipped 2026-08-26: 168 records / 212 subjects, exactly **4 provenance-complete chains** (F-091…F-094). Additive — findings architecture untouched, audit extractor does not read the ledger. | [`docs/governance/MEASUREMENT_PROVENANCE_ARCHITECTURE.md`](docs/governance/MEASUREMENT_PROVENANCE_ARCHITECTURE.md) | no | not CLOSED — advancement |

Related (not in this index's minimum set; see its own program): OHLCV layer audit is
**BLOCKED** in [`docs/governance/layer-audit-manifest.json`](docs/governance/layer-audit-manifest.json)
— a separate layer program, not implied by CRT/feature CLOSED.

---

## 6.3 Citation Sync Mandate (non-optional)

When you move or rename code that a doc cites with a `path:line · Symbol` reference, update the
citation in the **same turn**. Find affected citations via
[`docs/architecture/citation-map.generated.md`](docs/architecture/citation-map.generated.md). Drift
is enforced by `tests/test_doc_citations.py` (±30-line window). This is the enforcement contract
behind the `Audit` / `Sync` triggers (§12).

---

## 6.4 Topic Sync Mandate (non-optional)

[`docs/topics/`](docs/topics/readme.md) is the concept↔code↔tests↔validations index — one
human-language file per concept. When you change code a topic covers, update **only that one**
topic doc the same response: surgical edit, bump `Updated:`, append a dated entry to its
Discussion block. Promote a stub from [`docs/topics/_template.md`](docs/topics/_template.md).
Enforced by `tests/test_topic_docs.py`. This is the home of the `Sync` Tier-2 trigger (§12).

---

## 6.5 Config-First Doctrine (non-optional)

> Complements §6.2. Target end-state: **Frozen Engine + Mutable Behavior + Governed Evolution** —
> code changes rare, config changes routine, goal-seeking by *generating configs*, not rewriting
> engines. Long-form + per-migration evidence log:
> [`docs/research-readiness/config-first-doctrine.md`](docs/research-readiness/config-first-doctrine.md).

**Evidence outranks doctrine (the meta-rule that produced this section).** Freeze a doctrine only
*after* implementation → parity proof → census verification → determinism proof. **Never** reverse
the order (no Doctrine → Hope → Reality). This §6.5 was frozen only once Batch A (4 live-spine
migrations) was proven byte-identical and the census gate was green — not before.

**Precedence hierarchy (why this effort worked):**
`Evidence > Doctrine > Preference > Convenience > Elegance`. Three corollaries:
**Evidence quality outranks migration quantity** (a sharper instrument beats more migrations);
**never optimize using a measurement instrument known to be biased** (fix the census blind spot
before ranking on its output); and **correcting the instrument often creates more value than
optimizing the system** — repairing the census (Phase 3) shrank the backlog 45→7 and reframed
"Batch C" from 30-knob surgery to a hash-neutral 12-field config-completeness pass, more than any
single migration did.

**Classify every constant before touching it:**

| Class | Examples | Action |
|---|---|---|
| **STRUCTURAL** | interfaces, dataclass fields, enum members, `VALID_TRANSITIONS`, execution order, array/vector dims, ATR/EMA *kernel* periods | **Frozen** — leave in code; changing it is expensive. |
| **BEHAVIORAL** | thresholds, percentiles, clamps, penalties, weights, multipliers, accept-rate bands, tier boundaries, quotas | **Externalize** to a config section. |
| **GOAL-SEEKING** | candidate-config generation, sweeps, optimization, promotion | Behavior is *generated as config*; the engine is untouched. |

> **EXCEPTION (2026-07-18, feature-pipeline indicator periods).** RSI/ATR/MA/Bollinger/MACD/EMA
> rolling-window and EMA-span PERIOD NUMBERS in `src/features/feature_pipeline.py`
> (`compute_indicators`, `compute_trend_features`, `compute_canonical_ema_features`) are
> reclassified BEHAVIORAL — config-driven via `configs/production/*.json` → `feature_pipeline`
> (`rsi_period`, `atr_period`, `ma_periods`, `bb_period`/`bb_std`, `macd_fast`/`macd_slow`/
> `macd_signal`, `trend_strength_window`, `ema_fast_span`, `ema_slow_span`), strict `_require()`,
> no silent defaults. Rationale: (a) closed a live silent-drift risk — `crt_engine.ema_fast`/
> `ema_slow` (2/5, soft-confirmation EMA) and this pipeline's `ema_fast`/`ema_slow` (9/21, the
> BitNet 38-dim feature-vector EMA) shared bare names across unrelated modules with no
> registered single source; (b) enables period sweeps as a research capability. **Scope is
> strictly limited to rolling-window/span period numbers.** It does **not** extend to the
> geometric primitives (`body_size`/`wick_size`/`body_ratio`/`candle_body`/`upper_wick`/
> `lower_wick`) — those remain STRUCTURAL/immutable per `candle_math.py`'s own doctrine (fixed
> identities like `area = pi*r*r`; there is no period to tune). Parity-proven: config values
> equal the prior hardcoded literals byte-for-byte; migration verified to produce an identical
> 38-dim vector on the XAUUSD corpus before/after. `market_ontology.yaml` `rolling_indicators`
> entries for `rsi_14`/`atr`/`ema_fast`/`ema_slow` (FM-042/041/043/044) now carry a `config_key`
> field naming the live source.

**Maturity ladder (the direction of travel for every BEHAVIORAL knob):**
`HARD_CODED → CONFIG_WIRED → CONFIG_DRIVEN`. Goal-seeking is **orthogonal**, layered on top
(`CONFIG_DRIVEN → GOAL_SEEKING`) — a knob *may* graduate to automated search, but **not every
module must become a tuner** (avoid optimization theater / config-entropy explosion).

**Hard rule — NO silent config defaults (the A1 lesson; closes the F-018 split-brain class):**
- New behavioral knobs are introduced through strict `_require()` / `from_prod_config()`
  boundaries. **A missing key/section is an error** (raise) — never `get_prod_section(...).get(key,
  literal)`. The soft-default form is **deprecated for new migrations**.
- **Parity proof = JSON value == prior literal · + · strict read · + · byte-identical ledger**
  (BNBUSDT + SOLUSDT). A migration that changes the ledger means a wrong JSON default, caught by
  the determinism gate.
- `params`-block edits change the config hash → require `python scripts/maintenance/_compute_hash.py`;
  new top-level sections are hash-neutral.

**Six questions before writing engine code:** can this be (1) configuration, (2) data, (3) a
plugin, (4) an interpreter, (5) a strategy module, (6) a policy? If YES → expose it through config;
do **not** branch the engine.

**Enforcement contract:** `scripts/analysis/behavior_census.py` (AST classifier + per-module
maturity) ↔ `tests/test_behavior_census.py` (pins the migrated modules' maturity so behavior cannot
silently drift back into code). Sibling of `config_reachability.py`. Known-remaining work: the
**CRTConfig `params` split-brain** (~30 knobs) — the next batch, gated on a rehash; perform it
*under* this doctrine.

**Authority Ladder (anti-self-deception).** Generalizes beyond config — ties to §6.1
(intelligence-compounding) and the G001 / Interpreter-Contract program (Goal Layer). **Permanent
invariant: evidence has no authority; only demonstrated G001 improvement grants authority.** Four
*distinct* states (a ladder, not synonyms):

| Level | Meaning |
|---|---|
| Information exists | phenomenon detected |
| Economic usefulness exists | measurable ΔG001 benefit |
| Authority earned | allowed to influence production |
| Architecture justified | allowed to increase complexity |

Corollaries: **Information ≠ value** (statistically detectable may be economically worthless) ·
**Value ≠ authority** (a useful signal does not auto-earn fusion / production weight) ·
**Authority ≠ architecture** (even a successful consumer does not auto-justify more complexity).
Enforcement: a `REGIME_EXPLOITABLE`-type finding = *information* → may justify docs / research /
shadow measurement; may **not** justify sizing / fusion / production authority. Only a
`CONSUMER_CANDIDATE` *with measured ΔG001* may justify fusion / authority / production weight — and
even then not new architecture. **Config-first tie-in:** a knob becoming `CONFIG_DRIVEN` grants
*tunability*, never *authority* (authority is earned only by demonstrated G001 improvement). This is
the F-019…F-028 falsification discipline in one rule.

---

## 6.6 Canonical Market Ontology Evolution Contract (non-optional)

> Adopted 2026-07-25. Full charter: [`docs/governance/MARKET_ONTOLOGY_EVOLUTION_CONTRACT.md`](docs/governance/MARKET_ONTOLOGY_EVOLUTION_CONTRACT.md).
> Machine-readable authority: `configs/formulas/market_ontology.yaml` `spec_schema.semantic_registry`.
> Enforced by `tests/test_semantic_registry.py` (`features.registry.validate_semantic_registry`).

The market ontology is the **permanent semantic authority** — authority **#1**, first-mover (user
decision: *literal supersession*; runtime/models and the historical §4.0/§6.5 precedence derive
from it for MEANING). Every market concept (feature/formula/state/transition/pattern/regime/
context/zone/geometry/liquidity·volatility·execution·risk behaviour/model I/O/validation rule/
invariant) must exist as a canonical node with full lineage. Discovered-but-undefined behaviour
becomes an explicit `UNKNOWN_*` node the same turn — **never a TODO or a comment** — with `evidence`
+ `origin` filled and a contamination caveat when the source is a single run / shadow path.

**Two mechanical constraints (physical, not overridable — keep supremacy coherent):** (1) frozen
runtime keys (`primitives`/`feature_compositions`/`derived_metrics`, read by `crt_engine_v2` at
import) stay FLAT + additive; new node types live in non-frozen sibling sections. (2) An ontology
change that alters PRODUCTION behaviour still cascades through parity-proof + the promotion gate —
"ontology first" governs the ORIGIN/REQUIREMENT of a change, not automatic unvalidated runtime
mutation (preserves §4.0 anti-split-brain + §6.5 earned-authority).

**Refinement ladder** (knowledge axis, distinct from execution `lifecycle`): `UNKNOWN → OBSERVED →
CHARACTERIZED → MATHEMATICALLY_DEFINED → FORMULA_DERIVED → VALIDATED → PRODUCTION_CERTIFIED →
STABLE`. Nodes refine IN PLACE (identity fixed, no duplicates). `PRODUCTION_CERTIFIED` is earned
only by measured G001 (§6.5) — evidence never auto-grants authority. **Epistemic discipline
(mandatory for UNKNOWN, encouraged for OBSERVED/CHARACTERIZED):** a research-stage node keeps
epistemic levels DISTINCT in an `epistemic` block — `known_invariants` (validated facts) /
`unknown_mechanism` (the one open question) / `candidate_hypotheses` (untested, never truth) /
`resolution_metric` (how it's answered) / `falsification_conditions` (what would disprove it);
`observation`=`observed_behaviour`. Never let a hypothesis become a fact by repetition; state
ruled-out invariants factually ("current evidence indicates X is not explained by the previously
identified defect Y", not "X is not an artifact"). **Automatic Semantic
Discovery ritual:** every investigation searches for undefined/duplicate/hidden semantics + missing
formulas/transitions/consumers/producers/invariants → each becomes a canonical node. Never force a
new behaviour into an existing node; if evidence is insufficient, create a new (or UNKNOWN) node and
refine. **Never fabricate** a value the evidence does not support.

---

## 6.7 Closed Semantic Environment (non-optional)

> Charter: [`docs/governance/SEMANTIC_OS_CONTRACT.md`](docs/governance/SEMANTIC_OS_CONTRACT.md) §10 ·
> Contract **CT-008** · Code: `src/governance/semantic_grounding.py`

Reasoning and communication are free. **Repository claims are not.**

Before asserting a repository noun, a relationship between repo things, an implementation
fact (path/symbol/behavior-as-code), or an evidence fact (finding, hypothesis, closure,
test), ground it:

```text
python scripts/governance/query_semantic_os.py --ground --kind NOUN --token <id-or-name>
python scripts/governance/query_semantic_os.py --ground --kind RELATIONSHIP --relation owns --source <id> --dest <id>
python scripts/governance/query_semantic_os.py --ground --kind IMPLEMENTATION --token <path> --symbol <Name>
python scripts/governance/query_semantic_os.py --ground --kind EVIDENCE --token F-048
python scripts/governance/query_semantic_os.py --ground --kind CONCEPT --token sweep
python scripts/governance/query_semantic_os.py --ground --kind REPRESENTATION --token crt_engine:Trade.pnl
```

v2 meaning-plane concepts and representations (`configs/formulas/concept_contracts.yaml`,
`representation_registry/`) ground only through `CONCEPT` / `REPRESENTATION` (+ relations
`represents`, `input_of`); `NOUN` never falls through to them. Spec:
`docs/governance/SEMANTIC_OS_V2_MEANING_PLANE.md` §15.

**JSONL claims (CH-jsonl-claim-surface).** Before asserting anything a JSONL stream is supposed
to prove — that a trade was profitable, that CRT was in state X at a bar, that a measurement ran,
what a market state *means* — ground it as `kind=JSONL`. `--relation` is **REQUIRED** and must
name a `CC-*` class in [`docs/governance/jsonl_claim_catalog.yaml`](docs/governance/jsonl_claim_catalog.yaml):

```text
python scripts/governance/query_semantic_os.py --ground --kind JSONL --token logs/crt_transitions.jsonl --relation CC-L3-GLOBAL-UNIDENTIFIED
python scripts/governance/query_semantic_os.py --ground --kind JSONL --token docs/current-findings.md --relation CC-FINDING-EXPORT
python scripts/governance/query_semantic_os.py --ground --kind JSONL --relation CC-FINDING-EXPORT --source producer:engine --dest producer:resolver
```

Agent tool: `truth.ground_claim`. Statuses: `GROUNDED` · `UNKNOWN` · `AMBIGUOUS` · `UNANSWERABLE`
· **`REFUSED`**.

`REFUSED` is a **named** refusal carrying the `CC-*` id that forbids the claim — it is neither
`GROUNDED` nor a soft `UNKNOWN`. Agent callers must read `grounding_status` (the envelope's
`status` is always `"ok"`); `passed` is `False` on every non-GROUNDED verdict.

Four rules the JSONL path enforces mechanically: a missing or non-`CC-*` relation is
`UNANSWERABLE` (catalog existence is not a check); a **forbidden join is evaluated first**, so two
individually-true lines joined illegally still refuse; a `CANNOT`-polarity class **always**
refuses; and a `CAN` aimed at a stream that does not list it is `UNANSWERABLE`, never a silent
ground. Cataloguing a stream does **not** identify it.

If the tool does not return `GROUNDED`, do not introduce the noun, join, symbol, or finding.
Say the status. Do not invent Semantic OS ids, FM ids, F-ids, or `CC-*` ids. This grants no
production authority and is not a semantically-executable trading OS.

---

## 6.8 Adversarial Semantic Review Protocol (non-optional)

> Charter: [`docs/governance/SEMANTIC_REVIEW_PROTOCOL.md`](docs/governance/SEMANTIC_REVIEW_PROTOCOL.md) ·
> Enforced by `tests/governance/test_semantic_review_protocol.py`.
> Composes §4.0 / §6.2 / §6.5 / §6.6 / §6.7 / MIAR — it **does not restate** them.

A semantic review determines what behaviour **means**, not just what it does. Answer five
questions in order: what it means **today** · what it **should** mean in the domain · whether
the repository **established** that meaning · whether the implementation **violates** it ·
whether a change is **authorized**. The reviewer carries the burden of domain analysis — never
ask the user to resolve trading semantics that domain knowledge or repo contracts establish.

**Never conclude "defect" from difference alone:** `different ≠ wrong` · `unreachable ≠ bug` ·
`configured ≠ must be reachable` · `validated ≠ fully valid` · `absent ≠ defective` ·
`current ≠ correct`. Before concluding, rule out: intentional architectural separation ·
compatibility boundary · derived/policy/lifecycle vocabulary · dormant-but-valid · stale legacy ·
defense-in-depth · incomplete contract. Related: *"validator does not check X"* is **not**
*"system permits X to reach the trading engine."*

**Never collapse CURRENT / INTENDED / RECOMMENDED.** Two ladders, different questions: the
**CURRENT-truth** ladder (source → active config → lifecycle → tests → governance → docs →
history → LLM) never grants *meaning*; the **MEANING** ladder (§6.6 ontology #1, MIAR §0) never
asserts *runtime state* (`ACTIVE_VERSION` stays §4.0 Tier 0). Divergence between them **is the
finding** — surface a §6.2 `TruthConflict`; the reviewer does not pick a winner. Evidence bands
`HIGH/MEDIUM/LOW` grade the *source* and are distinct from `Certain · Likely · Possible` (claim).

**External bug claims are hypotheses.** A defect reported by another model, audit report, or
generated doc is reproduced against source before it is repeated (§13.8; F-067 was
source-verified *backwards*, F-068 cited a code comment that did not exist).

**Close with exactly one:** `CONFIRMED DEFECT` · `INTENTIONAL SEMANTIC SEPARATION` ·
`STALE / LEGACY ARTIFACT` · `COMPATIBILITY ARTIFACT` · `DEFENSE-IN-DEPTH OPPORTUNITY` ·
`TEST / CONTRACT GAP` · `DOCUMENTATION GAP` · `DORMANT BUT VALID` · `INSUFFICIENT EVIDENCE` ·
`USER AUTHORIZATION REQUIRED`. Do not say "bug" without naming the violated contract.

**No silent remediation.** A review never edits production code, active config, production
tests, or xfails (never delete or invert an xfail encoding an unresolved decision), and never
renames during review. Implementation is a separate authorized turn, run through
`REPOSITORY_CONSTRUCTION_PROTOCOL.md`. Grants no new authority (§6.5).

---

## 7. Response Ritual — On Every "continue" or User Message

### 7.1 ORIENT (token-efficient)
Briefly state what you understand is in scope. One sentence. No fluff.

### 7.2 PROBE (proactive discussion)
Ask 1–2 sharp clarifying questions BEFORE proceeding if ambiguity exists:
- What's the impact radius of this change? (check `.dot` graph)
- Which callers/dependents are affected?
- Is this a new abstraction or extending existing?

### 7.3 IMPLEMENT / DISCUSS
Provide your response. Be concrete. Reference actual node names from the `.dot` file when discussing flow.

### 7.4 SELF-DOCUMENT (append to session log)
End EVERY response with this block:

```
---
📝 SESSION LOG ENTRY
Date: {timestamp}
Topic: {1-line summary}
Decision/Output: {key content or code produced}
Belief Update / ROI / Goal: {Goal: …  Belief: …  Knowledge ROI: …  Action: …}  # "none" if pure mechanics
Open Questions: {any unresolved items}
Next Step: {what should happen next}
---
```

The `Belief Update / ROI / Goal` field operationalizes §6.1 — it is where intelligence
compounds. It forces every turn through Goal → Belief → ROI → next Action. Example:

```
Belief Update / ROI / Goal:
  Goal: increase probability of finding profitable BNB improvements.
  Belief: EMA gate is non-binding.
  Knowledge ROI: high.
  Action: stop exploring EMA; redirect to the session bottleneck.
```

*Optional:* you may append a `**Metrics**` self-report block to an entry — see
[`docs/architecture/intelligence-compounding.md`](docs/architecture/intelligence-compounding.md)
("Metrics Block"). It is self-report only, carries **no authority**, and is **not** required.

---

## 8. Token Control Rules

- No re-explaining context already in the session log.
- No padding, no preamble ("Great question!").
- Compress code with comments over verbose prose.
- If a concept was covered in a prior log entry → reference it by entry, don't repeat.
- Max prose per turn: explain the WHY briefly, let code carry the WHAT.

## 9. LLM Capabilities Preserved

- Full reasoning chains allowed.
- Creative architectural suggestions encouraged.
- Contradicting the user is allowed if the `.dot` graph (or `docs/*.md`) shows a conflict.
- Hypothetical / tradeoff analysis fully permitted.

## 10. Codebase Flow Reference

When referencing code flow, cite nodes from the `.dot` file like:

> `EngineRunner → FusionEngine.evaluate → DecisionEngine → ExecutionPlannerV1_2 → UltronRiskGate.evaluate` (per dependency graph)

This keeps discussion grounded and skips re-explaining structure.

---

## 11. Completed Enhancements (ENHANCEMENT_IMPLEMENTATION_PLAN.md — 2026-04-12)

### Phase 0 — Baseline & Safety Net
- `results/baseline/` directory created.
- `src/runtime/baseline_capture.py` captures schema hash, model registry state, production config SHA-256 and validation metrics into a timestamped manifest.
- **Run:** `python src/runtime/baseline_capture.py --label phase0`

### Phase 1 — Runtime Correctness
- **`config_validator.py`** fully implemented (`ConfigValidator` class).
  - `validate(params, csv_paths, config_id)` runs per-instrument backtest via `BacktestRunner`, computes fitness score, applies hard+soft quality gates, returns structured `ValidationReport`.
  - Hard gates: min trade count (10), max drawdown (35%), min fitness score (0.15).
  - Soft gates: win rate < 35%, expectancy < -0.5R, high cross-instrument variance.
  - **CLI:** `python config_validator.py validate-prod --data-dir data/`
- `promotion_manager.py` already wired to `ConfigValidator.validate()` — unblocked.
- `live_engine_hook.py` already implements `EngineRunner` API contract with correct session normalization, drift detection, and `UltronRiskGate` integration.

### Phase 2 — Integration Hardening
- **`FeatureMonitor` wired into `BacktestRunner`** (`runtime/backtest_v2.py`):
  - Initialized in `__init__` (window=500).
  - Updated on every `TRADE_OPENED` event using `retest_depth`, `body_ratio`, `disp_strength`.
  - HARD drift (Z>3.0) → `WARNING` log; soft drift (Z>2.5) → `DEBUG` log.
  - Drift stats attached to `BacktestMetrics.distribution["feature_drift"]` in final output.
- `FusionEngine.evaluate()` path already behind `fusion_use_evaluate` feature flag in production config.
- `llm_inference_client.py` already implements timeout/fallback controls (`fail_count_disable=10`, `request_timeout=2.0s`, returns 1.0 on failure).

### Phase 3 — Data & Model Quality
- `rr_dataset_builder.py` implements canonical RR label extraction with 3-level priority (rr_achieved → pnl_rr_net → computed).
- `model_registry.py` enforces GOV-3 atomic promotion + `PROMOTION_MARGIN=2%` quality gate.
- `train_pipeline.py` implements Phase-5 calibration gate before registration.
- `dataset_validator.py` enforces hard min-sample thresholds, label entropy, class balance.

### Phase 4 — Decision Surface & Actionability
- `execution_planner.py` (`ExecutionPlannerV1_2`) derives entry/SL/TP/RR/TTL from accepted signals.
- Intent-specific TP multipliers and TTLs are configurable via `configs/production/*.json`.
- Conservative/standard/aggressive profiles expressible via `min_rr_ratio`, `default_sl_atr_mult`, `risk_percent`.
- `EngineRunner` remains scoring/filter authority; planner only consumes decision outputs.

### Phase 5 — Governance & Rollout
- `promotion_manager.py` enforces: approved `ValidationReport` required, SHA-256 config hash, score_std_dev tracked, immutable changelog via `promotion_log.jsonl`.
- `ConfigValidator.validate()` is the mandatory pre-promotion gate (hard + soft quality gates).
- Rollback: restore archived `configs/production/{version}_archived_{ts}.json` and update `PROD_VERSION`.
- **Promote:** `python promotion_manager.py promote --checkpoint results/tuner/checkpoint_multi.json --version v2_... --data-dir data/`

---

## 12. Trigger Vocabulary (LLM ownership commands)

Single-word commands that let a session **own** this codebase — self-navigate, advance
the migration, validate, and implement — without re-deriving context each turn. Full
spec (action · docs loaded · exit condition · compositions) in
[`docs/architecture/trigger-vocabulary.md`](docs/architecture/trigger-vocabulary.md).

**Cold start:** a fresh session runs `Orient` first — see the Cold-start recipe at the top
of [`TRIGGER_VOCABULARY.md`](docs/architecture/trigger-vocabulary.md).

**Tier 1 — execution:**
- **Continue** — resume the active work from where it left off (reads latest `docs/implementation_plan/*.md` + SESSION LOG + `MEMORY.md`).
- **Next step** — do the next discrete step *within* the current milestone.
- **Next plan** — `Validate` the current milestone, then enter the next M0–M5 milestone (or draft a new plan).
- **Validate** — run the verification gate (`pytest` per `docs/reference/testing.md` + determinism/replay check + Five Questions). **Read-only.**
- **Implement** — turn the approved plan into surgical additive code per §3, then auto-`Validate`.

**Tier 2 — ownership / navigation:**
- **Orient** / **Status** — one-screen state report (plan + SESSION LOG + `MEMORY.md`). **Read-only.**
- **Map** — load architecture context to locate where a change lands (`docs/architecture/codebase-state-map.md`, `service-boundary-map.md`, `event-taxonomy.md`, `docs/architecture/signal-flow.md`). **Read-only.**
- **Audit** — re-verify each architecture doc's `file:line` citations vs code; additive doc-only fixes.
- **Plan** — enter plan mode → Explore → design → write `docs/implementation_plan/` → `ExitPlanMode`.
- **Log** — append the `📝 SESSION LOG ENTRY` block (the §6 mandate, named explicitly).
- **Compile** — regenerate the multi-LLM Portable Mind (`python scripts/context/build_context.py` → `context/*.md`). Derived views only; **read-only** re: the repo. See §13.

**Doctrine (all four enforced):** triggers are advisory orchestration and grant **no new
authority** (never bypass write-authority / path-guard / `y/N` confirm / `APPROVE`
promotion gate); every trigger ends with the §6 SESSION LOG; every state-changing trigger
is scored against the Five Governance Questions; triggers compose (`Continue` = `Orient →
Map → Next step → Validate → Log`). The governance superset (`Promote` / `Baseline` /
`Rehash` / `Rollback`) is referenced, not redefined — see `docs/reference/governance.md`.

---

## 13. Multi-LLM Coordination Layer (`multi_llm/` + `ChatGpt workflow/`)

> Thin pointer — full spec lives in [`multi_llm/README.md`](multi_llm/README.md) and
> [`multi_llm/MULTI_LLM_PROTOCOL.md`](multi_llm/MULTI_LLM_PROTOCOL.md). Extended protocol details,
> agent role cards, and the GATHER/ENHANCE/IMPLEMENT phase framework live in
> [`ChatGpt workflow/`](ChatGpt%20workflow/) (the Jarvis prompt framework, adapted below).
> Visualizer: [`ChatGpt workflow/index.html`](ChatGpt%20workflow/index.html).
>
> Six hand-operated models (DeepSeek=Planner · Gemini Think=Quant Analyst · Gemini Pro=Optimizer ·
> ChatGPT=Interpreter/Architect · Claude=Executor · Grok-2=Synthesizer), coordinated by the
> **User=Bridge/Decider** ([`multi_llm/roles/ROLE_USER.md`](multi_llm/roles/ROLE_USER.md)
> — the principal who sets the goal, moves context, and approves), share one reality instead of
> drifting into six. **Grants no new authority**
> (extends §6.5 Authority Ladder + §4.0 precedence; never bypasses the §6 SESSION LOG,
> write-authority, path-guard, `y/N`, or `APPROVE` gates).

### 13.1 The Pipeline (merged from CLAUDE.md §13 + ChatGpt workflow docs)

```
👤 User (Bridge & Principal Decider)
  │  goal + context/*.md + story pack (copy-paste)
  ▼
🔴 DeepSeek — Planner (first)
  │  decomposes story → plan + §3 prompt for next model
  ▼
🔵 Gemini Think — Quant Analyst
  │  mathematical reasoning, statistical tests, CRT validation
  │  "Never optimises code"
  ▼
🟢 Gemini Pro — Optimizer
  │  converts analysis into efficient algorithms/code
  │  "Never re-derives mathematics"
  ▼
🧠 ChatGPT — Interpreter / Architect
  │  explains, creates JSON task plan, expands parameters
  │  "Never executes tasks"
  ▼
🟣 Claude — Executor
  │  writes code, runs Validate, SESSION LOG
  │  "Never adds unsolicited explanations"
  ▼
🟡 Reality — Tests + Findings
  │  VALIDATED / REFUTED / INCONCLUSIVE
  ▼
𐃘 Grok-2 (xAI) — Synthesizer
  │  combines all outputs + findings into final answer
  │  separate chat tab, new addition
  ▼
👤 User decides — approve, reject, or loop
```

Each arrow represents the **User copy-pasting** the §3 handoff block (`PROMPT_FOR_NEXT_MODEL`) from one model's chat window into the next. No model calls another directly.

### 13.2 Agent Role Cards (system prompts + boundaries)

| Agent | Model | Role | Never Does | Input | Output |
|-------|-------|------|------------|-------|--------|
| 🔴 DeepSeek | DeepSeek | Planner | Writes new features | User goal + context/*.md | Plan + §3 handoff block |
| 🔵 Gemini Think | Gemini 2.0 | Quant Analyst | Optimises code | Analytical request from plan | Formulas, stats, edge-case flags |
| 🟢 Gemini Pro | Gemini Pro | Optimizer | Re-derives maths | Gemini Think's analysis | Optimised code/algorithms |
| 🧠 ChatGPT | GPT-4o | Interpreter/Architect | Executes tasks | Plan + context | JSON task plan + expanded params |
| 🟣 Claude | Claude Sonnet | Executor | Adds unsolicited explanations | Spec + context | Code diff + pytest tests + SESSION LOG |
| 𐃘 Grok-2 | xAI Grok-2 | Synthesizer | Ignores findings | All outputs + Reality | Synthesised final answer |

Full system prompts for each agent are available in [`ChatGpt workflow/index.html`](ChatGpt%20workflow/index.html) (click any agent card → "Copy System Prompt") and in [`ChatGpt workflow/OrchestartedPrompts/AGENT_ROLES.md`](ChatGpt%20workflow/OrchestartedPrompts/AGENT_ROLES.md).

### 13.3 GATHER / ENHANCE / IMPLEMENT Phase Framework

Every cycle follows this three-phase structure (from `ChatGpt workflow/Jarvis_Prompt_Framework.docx`):

**GATHER** (before touching code):
- **G-1 Clarifier** — map affected files, existing patterns, constraints. Output: JSON state object.
- **G-2 Pyan Analysis** — generate `.dot` call graph for large refactors.
- **G-3 Micro-Service Boundary Audit** — PASS/FAIL checklist for service boundaries.

**ENHANCE** (sharpen every prompt before sending):
- **E-1 Context Layer** — prepend architecture summary + conventions + constraints.
- **E-2 Output Format** — specify exact files, format, and what NOT to output.
- **E-3 Uncertainty Guard** — "If unsure, write `# UNKNOWN:` — never invent."
- **E-4 Role + Constraint Pairing** — open with agent identity + primary constraint.
- **E-5 Step-by-Step Trigger** — for complex logic, show reasoning before output.

**IMPLEMENT** (code generation chain):
- **I-1 SpecWriter** (ChatGPT) → **I-2 DiffGen** (Claude) ‖ **I-3 TestGen** (Claude, parallel with I-2)
- **I-4 Auditor** (DeepSeek) → **I-5 Line-by-Line Explanations** (Claude, optional)
- Post-implementation: CommitWriter → PRWriter → ChangelogWriter

### 13.4 Chain Status Codes

| Status | Meaning | Action |
|--------|---------|--------|
| PENDING | Task planned, no agent started | — |
| IN_PROGRESS | Agent working on this task | Wait for output |
| BLOCKED | Output contains `BLOCKED:` tags | Resolve before continuing |
| UNKNOWN | Output contains `UNKNOWN:` tags | Verify file/API before running |
| DONE | Auditor signed off | Ready to commit |
| NEEDS REVISION | Audit returned issues | Fix specific items, re-run affected steps |

### 13.5 State Object (per-cycle)

Every cycle maintains a state object (adapted from `Jarvis_Prompt_Framework.docx §5.1`):

```json
{
  "task": "current story description",
  "issue_id": "STORY-x.y",
  "existing_architecture_summary": {},
  "spec": "",              // from I-1 SpecWriter
  "diff": "",              // from I-2 DiffGen
  "tests": "",             // from I-3 TestGen
  "audit": {},             // from I-4 Auditor
  "chain_status": "pending | in_progress | blocked | done"
}
```

The authoritative state is stored in `multi_llm/turn_ledger.jsonl` + `HANDOFF.md`. The state JSON above is a working-memory convenience, not a source of truth.

### 13.6 Infrastructure & Tooling (updated 2026-09-17)

- **Truth stays in the repo.** `context/*.md` (the *Portable Mind*) are **generated, tracked
  derived views** (reclassified 2026-09-17, GITIGNORE_SCHEMA.md — was LOCAL_CACHE/gitignored, now
  TRACKED_MEANING: this is the whole-codebase context handoff for any LLM without repo access,
  STORY-19.10, so it must travel with a clone) — regenerate with the `Compile` trigger; never
  hand-edit. Edit the source (CLAUDE.md, `docs/current-findings.md`, the queue), then re-Compile.
- **One queue.** `multi_llm/build_queue.jsonl` is the single backlog feeding `NEXT_10_STEPS`.
- **Memory & transfer (no loss).** Every model turn is captured verbatim + indexed by
  `scripts/context/log_turn.py` → `multi_llm/turn_ledger.jsonl`. Rewind with
  `scripts/context/discussion.py --full|--rewind <turn>|--digest`. Transfer bounded context with
  `scripts/context/pack_story.py --story <id>`.
- **Two logs.** `assistant_project.md` = codebase log; `llm_project_assistant.md` = workflow log (§6).
- **Enforced by** `tests/test_context_compiler.py` + `tests/test_handoff_state.py`.

### 13.7 Claude-Side Handoff Mandate (non-optional)
In any session that **touches `multi_llm/` or advances `build_queue.jsonl`**, Claude's turn is
**incomplete** unless it (a) emits the protocol §3 handoff block (`CURRENT_TASK`, `NEXT_10_STEPS`,
`CONTEXT_DELTA`, `FOR_NEXT_MODEL`, `PROMPT_FOR_NEXT_MODEL`, `CONFIRMATION`) in its response, **and**
(b) leaves `HANDOFF.md` valid + consistent. The §3 block is the universal handoff unit across all
six models. Enforced floor: `tests/test_handoff_state.py`.

### 13.8 Code & Execution Authority (non-optional)
**Implementation is Claude's alone; advice is everyone's.** Claude is the sole actor that
writes/edits code and runs execution in this codebase — DeepSeek/Gemini/ChatGPT/Grok-2 may *propose*
code, diffs, or commands, but those are **inputs to Claude**, never applied directly.
**Advice, by contrast, is shared and bidirectional:** every model contributes **recommendations**
(non-binding). **No model's advice — including Claude's own — is authority**; it is a recommendation
the User weighs and the evidence settles.
This **grants Claude no new authority**: every change Claude makes still passes the §6 SESSION LOG,
write-authority/path-guard, the `y/N` confirm, the `APPROVE` promotion gate, and **User approval**
for irreversible / outward-facing actions. Reality / Tests / Findings still decide (§6.5 Authority Ladder).

### 13.9 Status Reporting on Request (non-optional, added 2026-09-17)
When the user asks Claude to list, check, or review `multi_llm/build_queue.jsonl` stories (the Jira
model), the response states each named story's current `status` (and, where set, its
`Story_Detail` `Verification_Status` / `Assignee`) — never id/title alone. Silence on status is
treated as an incomplete answer, not a shorter one. This is a reporting rule only: it grants no
new authority and does not itself change any story's `status`.

JSONL files with last write older than 10 days (cutoff 2026-11-03 02:35:30 IST) were archived to D:\_stale_archives\tradelatest_jsonl_untouched_before_2026-11-03, and docs/jsonl-archive-report-2026-11-13.md documents what was moved.
