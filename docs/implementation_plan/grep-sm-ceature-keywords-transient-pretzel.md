# Commit the SMC alias / FM-130..139 / UNK-008 work only

## Context
The user asked to commit only `raw_distance.py`, `derived_registry.py` and this work's hunks of `market_ontology.yaml`, and to leave the other sessions' work unstaged. Staging is already done. Plan mode switched back on before the commit ran.

## Current index (already staged, verified)
`git diff --cached --stat`:
- `src/features/smc/raw_distance.py`: +32 (new file).
- `src/features/registry/derived_registry.py`: +3, my import plus one registry entry, nothing else.
- `configs/formulas/market_ontology.yaml`: +375 / −0. The staged blob is HEAD's file with only my two scripts re-applied (19 alias lines, the 10 FM-130..139 nodes, UNK-008). None of the other session's SEM-039/041 hunks are in it; their work stays as an unstaged working-tree diff.
- `assistant_project.md`: +10. The staged blob is HEAD's file plus only my session-log entry. **This file was not in the user's list.** It is included because `hooks/commit-msg` (`check_session_log_commit.py`) reads the *staged* log and rejects a `src/**` commit that has no same-day entry. The alternative is to unstage it and put `[nolog]` in the message.

## Steps
1. Re-confirm `git diff --cached --stat` shows only those 4 files.
2. Commit:
   ```
   Register SMC model-review names: aliases, FM-130..139 raw ATR distance, UNK-008

   - market_ontology.yaml: read-side aliases on FM-075..083, FM-097..102, FM-124..127
     (Gemini/ChatGPT/Grok/DeepSeek names from canonical_feature_atlas.html)
   - FM-130..139 <slot>_raw_atr = atanh(clip(slot)), active:false, not vector slots
   - features/smc/raw_distance.py + derived_registry entry
   - UNK-008 fvg_unfilled (code ends an FVG on first touch; FILLED only proposed)
   XAUUSD parity (last 2500 bars): max rel err 3.1e-05 vs independent finder distance.

   Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
   ```
3. **Pre-commit hook:** `src/features/` is a governed path, so the hook runs the green floor. It is currently red with 8 pre-existing failures from other sessions' uncommitted work, none in these files, so the hook will block. I will not use `--no-verify` unless the user explicitly says so. If it blocks, I will report the failures and stop.
4. After the commit: run `git status`. The SEM-039/041 ontology hunks and all other sessions' files must still show as unstaged modifications.

## Verification
- `git show --stat HEAD` lists the 4 files.
- `git diff HEAD -- configs/formulas/market_ontology.yaml` shows only the other session's SEM-039/041 hunks.
- `git diff --cached` is empty.
