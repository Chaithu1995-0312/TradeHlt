# Plan: "Entry → SL → TP" investigation page, published as an Artifact

## Context
The pasted discussion covered: the 79-slot feature order (schema v9.0), the resolver state
meanings, the backtest and live paths to entry/SL/TP, and where `crt_engine_v2` logic could be
reused to close resolver gaps. You chose: **one doc page with every claim checked against source,
saved in `HtmlArtifacts/` and published as a private Artifact. No runtime code changes.**

## Already checked against source (read-only, this turn)
- `CANONICAL_FEATURES` = 79 dims, schema v9.0 — `src/features/feature_schema.py:340`
- Engine methods at the cited lines: `stop_price` :2515, `build_trade` :2603, `update_trade` :2754,
  `should_reset` :2905, `try_sweep_to_displacement` :1198, `try_displacement_to_expansion` :1525,
  `compute_score` :2186, `approve_with_soft_conf` :2277 (all `src/config_layer/crt_engine_v2.py`)
- `evaluate_retest_geometry` — `src/config_layer/retest_geometry.py:49`, already used by the resolver
  (`crt_state_resolver.py:1582`, STORY-83.11a)
- Resolver RESOLUTION is a heuristic: `_check_resolution` at `crt_state_resolver.py:2354` matches
  the RANGE predicates, and its docstring says real resolution needs PnL tracking. A second path
  resolves on EXECUTION age (:1601)
- `retest_flag` FM-061, `rsi_state` FM-068, `displacement_flag` FM-069 exist in `market_ontology.yaml`
- Live path: `live_engine_hook.py:1174` calls `compute_crt_levels` (`src/core/gate_intelligence.py:24`)
  after `ExecutionPlannerV1_2`. **Correction to the pasted text:** the hook is in `src/runtime/`, not `src/inout/`

## Steps
1. **Check the rest.** Read the remaining sources the page will cite: the `stop_price` / `build_trade`
   bodies (anchor choice, buffer × price-unit ATR, TP1/TP2 policy), the backtest retest-close entry
   (per F-110), the `market_crt_states.yaml` state definitions, the FM-130..139 / alias rows for the
   SMC naming and hour/session aliases, and the six existing HtmlArtifacts pages for style. Mark any
   claim that can't be confirmed `UNVERIFIED` on the page rather than dropping or asserting it.
2. **Load the `artifact-design` skill**, then write `HtmlArtifacts/entry_sl_tp_investigation.html`
   (a new file; `ls` first so nothing is overwritten). Sections:
   - Feature order by family (79 slots), pointing to the existing `canonical_feature_atlas.html`
     instead of repeating it. Note what's certified (hour/session aliases) and what's only reviewed
     (SMC / rejection names, `change_of_character`).
   - A state table with each state's meaning, what it needs beyond the vector, and the source line.
   - Two side-by-side lanes: **backtest** (retest-close entry → `stop_price` → `build_trade`
     risk-multiple targets) and **live** (planner entry → `compute_crt_levels` → Ultron), with the
     stated caveat that they aren't proven equivalent (F-103, F-110).
   - SL and TP formulas, with **thesis invalidation and SL kept as separate meanings**.
   - The reuse map from resolver gap to engine authority, with RESOLUTION first, and the warning that
     calling `update_trade()` alone skips the intrabar trigger and invalidation ordering.
   - Open questions. Label every item *proposal, not implemented*.
   - Each claim cites `path:line`. Light and dark tokens, phone-width layout.
3. **Publish** with the Artifact tool (icon `chart`, a one-line description) and send the link.
4. **Log.** Append the SESSION LOG ENTRY to `assistant_project.md` (§6), using Edit only.

## Out of scope
No `src/` / config / test edits, no findings flip, no commit unless you ask. Concurrent sessions
have uncommitted edits here, so only the new HTML file and the log append get written.

## Verification
- Open the file in the built-in browser pane in light and dark, and at 375px. Check there's no
  horizontal scroll and no console errors.
- Re-grep every `path:line` cited on the page to make sure it lands within ±30 lines.
- Confirm the Artifact publish result returns a URL.
