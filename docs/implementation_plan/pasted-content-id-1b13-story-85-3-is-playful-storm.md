# EPIC-85 wave 1 — review L-C, decide L-D's hook bypass

## Context
Two lane reports were pasted in:
- **L-C / STORY-85.3**: committed as `ad4ee557` on `lane/wp85-lc`. It needs review before wave 1 merges.
- **L-D / STORY-85.4**: 14 files are staged on `lane/wp85-ld` but not committed. The lane asks the user to authorize `git commit --no-verify`, because the hooks failed.

## What I checked (read-only)
**L-C `ad4ee557`** (parent is `75ef95ed`):
- It changes only 6 files. The diff against `75ef95ed` for `src/` and `configs/` is empty.
- SITS adds only `SCR-516` (`threshold_catalog.py`), with an overlay in `seed_script_registry.py`. The matrix count goes 515 → 516.
- The account relation report holds. `risk_pct_per_trade` is 0.01 at `v2_htfcrt_2026_08.json:602`, and the read is at `backtest_v2.py:461`. `per_trade_investment_pct` is 0.1 at `:800`. `max_sl_fraction_of_trade` is absent from both the config and `src/`.
- `write_html.py` (3 bytes) sits untracked at the worktree root. It is not in the commit.
- **Not re-run by me:** the 13 catalog tests and the 794-row pin.

**L-D staged set**:
- All 14 files are new under `src/research/trade_trace/` and `tests/research/`. Tracked `src/` and tests match base.
- The 5 reported failures reproduce on base code. I ran `test_crt_construction_trace_envelope.py` and `test_resolver_metadata.py` and got 5 failed / 23 passed. They assert old counts (for example l2_map 18, but it is now 26) after the schema grew. They are pre-existing reds, not caused by this lane.
- **Still unknown:** the full GREEN_FLOOR failure set on this lane. The hook run was interrupted. The first hook attempt used bare Python 3.14, which has no jsonschema. That is the known hook-interpreter problem.
- Convention concern: lane manifests (`HANDOFF.md`, `completion.json`, `impact.json`, `sample_trace.jsonl`) are inside the `src/` package.

## Recommended approach
1. **Do not authorize a blind `--no-verify`.** First prove the floor reds are pre-existing:
   - Run `venv/Scripts/python.exe scripts/maintenance/check_governance_invariants.py --all` in the L-D worktree, in the background with a log.
   - Run the same command on a clean `75ef95ed` checkout (the L-C worktree's parent is fine; the L-C diff touches no floor target except the new test).
   - If the lane's failing set is the same as base or a subset, `--no-verify` is justified. Record both failure lists in the commit message. Otherwise fix the new reds first.
2. Before the L-D commit, decide whether the 4 manifest/sample files stay in `src/`. My recommendation is to move them under `docs/` or `results/`. That is a lane-ownership question for the user.
3. L-C: re-run `pytest tests/test_threshold_catalog.py` and `threshold_catalog.py --check` in its worktree. Then merge `ad4ee557` into the wave-1 integration branch. `write_html.py` stays untracked: no SCR id and no deletion, per the never-delete rule.
4. Open L-A items, which are user decisions and not changed here: whether to add `max_sl_fraction_of_trade` to the active config, the 769 NEEDS_ID rows, and the L-D schema registration and formula bindings.

## Verification
- Diff the floor failure lists between L-D and base. They must match.
- After the merge: `check_governance_invariants.py --all` on the integration branch, compared against the base failure list.
