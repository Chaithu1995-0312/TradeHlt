# EPIC-85 L-G: real-knob triage of the 769 NEEDS_ID literals (prompt for the user to relay to Codex)

Proposed story: **STORY-85.7** (not yet in `multi_llm/build_queue.jsonl`; L-A adds it).
Assignee: Codex. Wave 1 follow-on to STORY-85.3. Worktree `C:\Tradelatest-wt-wp85-lg`, branch
`lane/wp85-lg` at `ad4ee557` (L-C catalog included). No data junction: this lane runs no backtest.

Paste the **Common rules** block from `multi_llm/wave85_prompts_2026-10-18.md` first, then:

```
ROLE: Executor, STORY-85.7 (L-G). Worktree: C:\Tradelatest-wt-wp85-lg (branch lane/wp85-lg)
OWNED: docs/research/threshold_knob_triage.jsonl (new), docs/research/threshold_knob_triage.md (new),
  tests/test_threshold_knob_triage.py (new).
INPUT: scripts/analysis/threshold_catalog.py build_catalog()["needs_id"] (769 rows, keyed by
  threshold_id TH-<10 hex>). Do not edit the catalog, its pin, src/ or any config.
TASK: give every one of the 769 rows exactly one verdict, with the source file:line you read:
  REAL_KNOB      a behavioural cutoff/weight/multiplier a sweep could change (e.g. the 0.3/0.7/5/0.6
                 trade-intent cutoffs at crt_engine_v2.py:2613-2617, build_trade 0.005/0.015).
  STRUCTURAL     identity/guard/index/counter/unit constant (0.0 default, 1 increment, 100 percent,
                 -1 sentinel, array index) - changing it changes meaning, not tuning.
  CONFIG_SHADOW  the same value is already a config key read elsewhere; name the key + reader line.
  UNCLEAR        cannot decide from source; say what is missing.
  For each REAL_KNOB also give: what it gates (one sentence), unit, the value that runs today, and
  any existing id it could bind to (only ids that exist; otherwise NEEDS_ID). Do NOT mint ids and
  do NOT propose ranges - L-A mints ids, ranges stay UNDECLARED until 85.6.
  Group duplicates: rows that are the same knob at several sites share a "knob_group" string.
TESTS: every needs_id threshold_id appears exactly once in the JSONL; no extra ids; verdict in the
  4-value set; every REAL_KNOB row has unit + gates + source; the test fails when the catalog gains a
  NEEDS_ID row the triage does not cover.
REPORT: counts per verdict and per file, the REAL_KNOB list grouped by knob_group, and the UNCLEAR list.
No behaviour change; no engine run is needed.
```
