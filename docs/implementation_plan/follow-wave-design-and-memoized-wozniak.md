# EPIC-86 — Flow-by-flow semantic review of the whole repo (wave design)

## Context
The user wants a semantic (logic/intent, not style) review of the whole repo, organised by **call
flow** rather than by file, run across three agents: **Grok** (cheap first pass), **Claude**
(instructor: builds the tooling, writes the intended-behaviour specs, cross-checks), **Codex**
(writes a pytest per flagged bug; only a test that FAILS on current code confirms a bug). User
decisions (2026-10-22): scope = **whole repo**; Codex commits **tests only** — every fix waits for
the user's per-bug yes.

Measured size: `src/` 744 files / 5,756 defs, `scripts/` 487 / 3,385, `tools/` 63 / 348; ~490
`__main__` entry points + 45 control-plane `CommandSpec`s. `pyan` is **not installed** in `venv`,
and the repo already rejected pyan output as too large (`gen_code_map.py` docstring) — Step 0 is
therefore **stdlib `ast` only**, reusing the patterns of `scripts/analysis/gen_code_map.py` and
`gen_flow_graphs.py` (which give module-level graphs; we need function-level chains).

Wave format follows `multi_llm/wave85_prompts_2026-10-18.md`: COMMON RULES block + lane table +
paste blocks + §3 reply block, worktrees on **C:** (D: is near full), BASE pinned to a commit.
EPIC-85 lanes are still unmerged, so this is **EPIC-86**, BASE `75ef95ed`, and packets are built
from a clean worktree at BASE — never from the dirty `D:\Tradelatest` tree (other sessions' WIP).

## Wave 0 — Claude builds the instrument (one lane, before any review)
New, stdlib-only:
1. `scripts/analysis/gen_call_flows.py`
   - Parse every `.py` under `src/ scripts/ tools/` (same exclusions as `gen_code_map`).
   - Entry points: `if __name__ == "__main__"` modules, `control_plane/registry.py` CommandSpec
     targets, `agent/tool_registry.py` handlers, public functions/methods with zero in-repo callers.
   - Call resolution: local defs, `import`/`from` aliases, `self.m()` within class, `Cls()` →
     `__init__`; anything else recorded as `unresolved` (feeds the packet's "Need to see").
   - Grouping: DFS from each entry; chain cut into flows of ≤8 functions. **Every function is
     homed in exactly one flow** (first by tier priority); in other flows it appears as a
     signature+docstring stub only → each function body reviewed once (token saving).
   - Trivial defs (≤4 body lines, pure getters, dataclass boilerplate) homed but marked `skip`.
   - Outputs → `flow_review/flows.json`, `flow_review/callers.json`, `flow_review/coverage.json`
     (homed %, unresolved %, per tier). Deterministic (sorted), byte-identical reruns.
2. `scripts/analysis/pack_flow_review.py --flow <id> | --batch <tier> --n 6`
   - Renders the user's Step-1 prompt per flow: project line, flow name, call chain, **spec card**,
     code with `file:line`, callers of the flow's head, unresolved calls, and **KNOWN — do not
     re-report**: F-ids from `docs/current-findings.md` whose text cites those files (F-102,
     F-105, F-110, F-122… already-known defects).
   - Also renders the Step-2 cross-check packet from a Grok reply.
3. `flow_review/specs/<tier>.yaml` — intended behaviour per flow group, written by Claude from repo
   authorities only (ontology, `signal-flow.md`, `schemas.md`, MIAR, config docs, docstrings).
   Where no authority exists the card says `SPEC: UNKNOWN` and reviewers must classify, per §6.8,
   as DOCUMENTATION GAP, never as a bug.
4. `flow_review/ledger.jsonl` — one row per flow: tier, status (PENDING/GROK_DONE/CROSSCHECKED/
   TESTED), and `flow_review/bugs.jsonl` — `FR-NNN` rows (not F-ids): file:line, claim, Grok
   severity/confidence, Claude verdict + §6.8 close category, Codex test nodeid + pass/fail.
5. Tests `tests/test_gen_call_flows.py` (fixture mini-package with known graph: resolution, ≤8 cap,
   exactly-once homing, determinism) + `tests/test_pack_flow_review.py`. SITS registration
   (`script_census.py --write-stubs` → `seed_script_registry.py` → `generate_script_matrix.py`).
6. **Calibration pilot (recall check before spending tokens):** pack 3 flows that contain a known
   OPEN defect (F-102 EngineRunner fail-open, F-105 silent excepts, F-116 S5/S6 type mismatch) with
   the KNOWN list *withheld*; send to Grok. If Grok misses ≥2 of 3, tighten the prompt before Wave 1.
7. Write `multi_llm/wave86_flow_review_prompts_2026-10-22.md` (common rules, lane table, paste
   blocks) and add STORY-86.0…86.5 to `multi_llm/build_queue.jsonl`.

## Review waves (tiered so the money path is reviewed first)
| Wave | Tier | Packages |
|---|---|---|
| 1 | A decision spine | `runtime core engines features config_layer execution inout live strategies structure regime portfolio` |
| 2 | B measurement + data + governance | `research data_ingestion identity journal governance validation_access semantics events` |
| 3 | C support | `agent control_plane training bitnet analytics monitoring replay cognitive interpreters expansion scanner search retrieval llm_research msip multi_llm feedback uat ui charts utils logs` |
| 4 | D thin wrappers | `scripts/ tools/` — review only argv → call meaning (wrong default, wrong path, wrong unit passed) |

Each wave runs the same 3-step loop; the next wave's Grok pass may start while the previous wave is
in Codex testing.

| Step | Agent | Input | Output |
|---|---|---|---|
| 1 First pass | Grok | batches of 6 flow packets (pasted by user) | the Step-1 table + Need-to-see + one pytest per High |
| 2 Cross-check | Claude | Grok table + same code | CONFIRMED / FALSE ALARM / UNSURE + one-line reason + §6.8 category; no new issues; resolves Need-to-see from source; writes `bugs.jsonl` rows |
| 3 Test | Codex (worktree `C:\Tradelatest-wt-fr86-codex`, branch `lane/fr86-codex`) | CONFIRMED + UNSURE High/Med rows | one test per row under `tests/flow_review/test_fr_NNN.py`; run on BASE; FAIL → bug CONFIRMED, committed as `xfail(strict=True, reason="FR-NNN")` so floors stay green and a later fix flips it; PASS → FALSE ALARM, test discarded (not committed); plus `flow_review/patches/FR-NNN.diff` proposed fix, **not applied** |

Then Claude: per wave, a summary to the user (confirmed bugs ranked by severity, each with its failing
test and proposed diff) and asks for per-bug fix approval. High-severity confirmed defects are also
registered as F-ids in `docs/current-findings.md` + the CLAUDE.md index (Findings Mandate) once the
user accepts them. Approved fixes go in a separate Codex fix lane: apply diff, flip xfail → pass,
XAUUSD 2-month slice ledger diff reported (identical, or the change named).

## COMMON RULES (pasted on top of every Grok/Codex prompt)
- Review code at BASE only; cite `file:line`; no style comments; unsure → confidence %, not a guess.
- `different ≠ wrong`, `unreachable ≠ bug`, `SPEC: UNKNOWN` → DOCUMENTATION GAP (CLAUDE.md §6.8).
- Do not re-report anything in the KNOWN list.
- Codex: edit only `tests/flow_review/`, `flow_review/patches/`; never `src/`, `configs/`, never
  delete, never `git clean`/`worktree remove`, never read `.env`; no full-corpus runs (XAUUSD slice
  only); commit `--no-verify`; reply with the §3 block.

## Critical files
- New: `scripts/analysis/gen_call_flows.py`, `scripts/analysis/pack_flow_review.py`, `flow_review/`
  (flows/callers/coverage json, specs, ledger, bugs, patches), `tests/test_gen_call_flows.py`,
  `tests/test_pack_flow_review.py`, `tests/flow_review/`, `multi_llm/wave86_flow_review_prompts_2026-10-22.md`.
- Reused: `scripts/analysis/gen_code_map.py` (file walk + exclusions), `flow_context/*.json`
  (flow names/doc pointers for spec cards), `docs/current-findings.md` (KNOWN list),
  `src/control_plane/registry.py`, `src/agent/tool_registry.py` (entry points).
- Touched: `multi_llm/build_queue.jsonl`, `HANDOFF.md` (§13.7), SITS registry, `assistant_project.md`.

## Verification
- `venv\Scripts\python.exe -m pytest tests/test_gen_call_flows.py tests/test_pack_flow_review.py -q`.
- Run generator twice → byte-identical outputs; `coverage.json` reports homed % (target: every
  non-excluded def homed exactly once) and unresolved % per tier, stated before Wave 1.
- Calibration pilot result (recall on 3 known defects) recorded in the prompt doc.
- `python scripts/maintenance/check_governance_invariants.py --all` before/after (baseline red count
  captured first, per CLAUDE.md §1.5); SITS coverage test green for the two new scripts.
- Per wave: every CONFIRMED bug has a committed failing test (xfail strict) whose nodeid is in
  `bugs.jsonl`; no `src/`/`configs/` change on `lane/fr86-codex`.
