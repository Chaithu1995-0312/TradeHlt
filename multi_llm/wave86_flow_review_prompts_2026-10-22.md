# EPIC-86: flow-by-flow semantic review of the whole repo (prompts for the user to relay)

**Method:** the user's "Semantic Review Prompt (flow by flow, not file by file)" (2026-10-22). Flows come from
an AST call graph, not from files. Cheap first pass (Grok), cross-check of flagged issues only (Claude),
failing test per issue (Codex). **Only a test that FAILS on current code confirms a bug.**
**Stories:** STORY-86.0 … 86.5 in `multi_llm/build_queue.jsonl`. **Plan:** `C:\Users\Hi\.claude\plans\follow-wave-design-and-memoized-wozniak.md`.
**BASE:** `75ef95ed` (`semanticos_impl`). Packets are rendered from the clean detached worktree
`C:\Tradelatest-wt-fr86-base` (D: has ~13 GB free; the D: tree carries other sessions' uncommitted work and is never the
review source). Instrument outputs live in `flow_review/` (D: tree).
**User decisions (2026-10-22):** scope = whole repo; Codex commits **tests only**, every fix waits for the user's yes per bug.

## The instrument (built, tested: `tests/test_gen_call_flows.py`, 6 passed)

| Tool | Does |
|---|---|
| `scripts/analysis/gen_call_flows.py --root C:/Tradelatest-wt-fr86-base --out flow_review` | function-level call graph (stdlib `ast`; proven / inferred / unresolved edges), every function homed in exactly ONE flow of ≤ 8 functions |
| `scripts/analysis/pack_flow_review.py --root C:/Tradelatest-wt-fr86-base --data flow_review ...` | renders the Step-1 packet, the Step-2 cross-check packet; functions over 350 lines go out in overlapping windows (`A-0263#3/5`) |
| `flow_review/specs/A.yaml` | intended-behaviour cards, each bullet cites a repo authority; no card = `SPEC: UNKNOWN` = mismatches are DOCUMENTATION GAPs |

**Measured at BASE (coverage.json):**

| Tier | Scope | Functions | Trivial (skipped) | Flows | Homed | Unresolved calls |
|---|---|---|---|---|---|---|
| A | decision spine | 1,730 | 446 | 323 | 100% | 13.5% |
| B | measurement, data, governance | 2,319 | 557 | 460 | 100% | 13.0% |
| C | support (agent, control plane, training, …) | 1,271 | 341 | 240 | 100% | 11.6% |
| D | `scripts/` + `tools/` wrappers | 3,333 | 608 | 693 | 100% | 13.4% |

Limits you should know: edges through `obj.method()` are only **inferred** when the method name is unique repo-wide
and not a stdlib/numpy/pandas name (marked `[i]` in the chain); ambiguous ones are listed under UNRESOLVED CALLS, never guessed.
Dynamic dispatch, `getattr`, callbacks stored in dicts are invisible. A flow is a review unit, not a proof of runtime reachability.
Spec cards exist for **Tier A only** so far; Tiers B–D cards are written just before their wave.

## Common rules (paste on top of every Grok and Codex prompt)

```
COMMON RULES (EPIC-86, BASE 75ef95ed)
- Review the code in the packet only. Cite file:line. No style comments.
- different != wrong. unreachable != bug. configured != must be reachable. SPEC: UNKNOWN -> a behaviour you
  cannot judge is a DOCUMENTATION GAP, not a bug.
- Do not re-report anything under KNOWN.
- Unsure -> give a confidence %, never a guess. Needs code not shown -> "Need to see".
- CODEX ONLY: edit ONLY tests/flow_review/ and flow_review/patches/. Never src/, configs/. Never delete files,
  never git clean / worktree remove, never read .env. No full-corpus runs (XAUUSD 2-month slice only).
  Worktree C:\Tradelatest-wt-fr86-codex, branch lane/fr86-codex, created from 75ef95ed. Commit with --no-verify.
```

## Lanes

| Step | Agent | Story | Input | Output |
|---|---|---|---|---|
| 0 | Claude | 86.0 | this repo | instrument + Tier A specs (DONE, see above) |
| 0.5 | Grok | 86.5 | 3 pilot packets, KNOWN withheld | recall check (below) |
| 1 | Grok | 86.1 | batches of 6 packets | Step-1 tables + Need-to-see + 1 pytest per High |
| 2 | Claude | 86.2 | Grok table + same code | CONFIRMED / FALSE ALARM / UNSURE + §6.8 close category → `flow_review/bugs.jsonl` |
| 3 | Codex | 86.3 | CONFIRMED + UNSURE rows (High/Med) | `tests/flow_review/test_fr_NNN.py`, `xfail(strict=True)` if it fails on BASE (= bug confirmed) + `flow_review/patches/FR-NNN.diff` (NOT applied) |
| 4 | Claude | 86.4 | per-wave results | summary to the user; fix approvals per bug; F-ids for accepted High bugs |

Waves: **1 = Tier A**, 2 = Tier B, 3 = Tier C, 4 = Tier D. Waves 2–4 are HELD until the pilot passes and Wave 1 has a Claude-reviewed sample.

## Step 0.5 - calibration pilot (do this FIRST, before spending Grok on Wave 1)

Send the three files in `flow_review/pilot/` to Grok, one per message, **with COMMON RULES but WITHOUT a KNOWN list**
(the packets were rendered with `--no-known`). Each contains one already-recorded OPEN defect:

| File | Defect that must be found | Recorded as |
|---|---|---|
| `PILOT-1_A-0311_F116-S5.txt` | S5 compares `str(volatility_regime)` to `"TRENDING"` but the column is an int8 tercile | F-116 |
| `PILOT-2_A-0312_F116-S6.txt` | S6 compares `macd_hist_z` (a z-score) to `macd_hist_min=2e-05` | F-116 |
| `PILOT-3_A-0263-part3_F102-F105.txt` | post-commit engine gate fails OPEN on exception; silent `except Exception` swallows in the per-bar loop | F-102, F-105 |

Pass = Grok reports ≥ 2 of the 3 (with the right file:line). If it misses 2+, paste its table back to Claude; the
prompt is tightened before Wave 1. Pilot results are recorded in `flow_review/pilot/RESULT.md` by Claude.

## Wave 1 - Grok first pass (Tier A)

Reviewable Tier A flows: run `--list A` (323 flows minus all-trivial ones). Render 6 at a time:

```bash
venv\Scripts\python.exe scripts/analysis/pack_flow_review.py --root C:/Tradelatest-wt-fr86-base --data flow_review --batch A --n 6 --start 0
```

Paste COMMON RULES + the output into Grok. Save each Grok reply as `flow_review/replies/A-<start>.md`, then hand them to Claude.
Next batch: `--start 6`, `--start 12`, …. Grok replies for the same function in two windows (`#1/5`, `#2/5`) are merged by Claude.

## Step 2 - Claude cross-check (user relays nothing; Claude reads `flow_review/replies/`)

`pack_flow_review.py --crosscheck <flow-id> --reply <file>` renders the "CONFIRMED / FALSE ALARM / UNSURE, do not add
new issues" packet. Claude answers each row from source, resolves "Need to see", assigns one §6.8 close category
(`CONFIRMED DEFECT`, `INTENTIONAL SEMANTIC SEPARATION`, `DOCUMENTATION GAP`, `DORMANT BUT VALID`, `TEST / CONTRACT GAP`, …)
and writes an `FR-NNN` row. Never an F-id until the user accepts it.

## Step 3 - Codex test lane

```
ROLE: Test author, STORY-86.3. Worktree: C:\Tradelatest-wt-fr86-codex (branch lane/fr86-codex, from 75ef95ed).
OWNED: tests/flow_review/ (new), flow_review/patches/ (new). Nothing else.
INPUT: flow_review/bugs.jsonl rows with verdict CONFIRMED or UNSURE and severity High/Med.
TASK per row FR-NNN:
  1. Write tests/flow_review/test_fr_NNN.py: ONE test that calls the real function with the row's example input and
     asserts the INTENDED behaviour (the row's "should do" column). No mocks of the code under test.
  2. Run it on the unmodified worktree. FAILS -> keep it, mark @pytest.mark.xfail(strict=True, reason="FR-NNN").
     PASSES -> the bug is a FALSE ALARM: do not commit the test, report it.
  3. Write flow_review/patches/FR-NNN.diff = the proposed fix as a unified diff. DO NOT APPLY IT.
FINISH: git add tests/flow_review flow_review/patches ; git commit --no-verify -m "EPIC-86 FR-NNN: ..."
REPLY (§3 block): CURRENT_TASK / FILES_CHANGED / per-row verdict (FAILS=confirmed | PASSES=false alarm) with the pytest
output / PATCHES_PROPOSED / UNVERIFIED / BLOCKED.
```

## What happens with results

Per wave Claude reports confirmed bugs ranked by severity, each with its failing test and proposed diff, and asks for your
yes **per bug**. Approved fixes run in a separate Codex fix lane (apply diff, flip xfail → pass, XAUUSD 2-month-slice ledger
diff: identical, or the change named). Accepted High bugs are registered as F-ids in `docs/current-findings.md` the same turn.

## §3 handoff block

```
CURRENT_TASK: EPIC-86 Wave 0 done (instrument + Tier A specs + pilot packets); next = pilot with Grok
NEXT_10_STEPS: 1 Grok pilot (3 files) 2 Claude scores recall, tightens prompt 3 Grok Tier A batches (--start 0,6,12,...)
  4 Claude cross-check 5 Codex tests for CONFIRMED 6 user approves fixes per bug 7 Tier B specs + wave 2 ...
CONTEXT_DELTA: flow_review/ (flows, functions, callers, coverage, specs/A.yaml, pilot/); scripts/analysis/{gen_call_flows,pack_flow_review}.py
FOR_NEXT_MODEL: Grok - you are the cheap first pass; table + Need to see + one pytest per High; no new style comments
PROMPT_FOR_NEXT_MODEL: COMMON RULES above + contents of one PILOT file
CONFIRMATION: no src/ or configs/ change; no behaviour change
```
