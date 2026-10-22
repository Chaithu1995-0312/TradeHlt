You are Codex, TEST LANE 2 of EPIC-86 (flow-by-flow semantic review). Tests only, no fixes.

SETUP
- Repo: D:\Tradelatest (do not edit there). Create your own worktree on C: :
  git worktree add C:/Tradelatest-wt-fr86-codex2 -b lane/fr86-codex2 e519ab25
- e519ab25 is the committed tip of semanticos_impl BEFORE the FR-014 merge. It already contains the
  maintainer's own S5/S6 changes (features.strategy_context swing prices, S6 spread_pct NO_TRADE guard),
  so S5/S6 differ from the old BASE 75ef95ed. Re-test every claim against THIS tree.
- The corpus (data/mt5) and gitignored models are not in a fresh worktree: copy data/mt5 from D: (cp -rn)
  and use the XAUUSD 2-month slice only. NEVER full-corpus runs. Use venv: D:\Tradelatest\venv\Scripts\python.exe.

RULES
- Edit only tests/flow_review/ and flow_review/patches/. Never src/, configs/, .env. Never delete,
  never git clean, never worktree remove. Commit with --no-verify. Reuse tests/flow_review/conftest.py
  and replay_probe.py from branch lane/fr86-codex (git show lane/fr86-codex:tests/flow_review/...).
- A bug is CONFIRMED only if your test FAILS on this tree for the stated reason. A test that passes
  = FALSE ALARM: report it, do not commit it. Failing tests are committed as
  @pytest.mark.xfail(strict=True, reason="FR-NNN"). different != wrong; unreachable != bug.

TASKS (one test file each: tests/flow_review/test_fr_NNN.py)
1. FR-001 + FR-005: tests/flow_review/test_fr_001.py and test_fr_005.py from lane/fr86-codex.
   Run them on this tree. They were written against 75ef95ed; the maintainer's S5/S6 edits may have
   fixed them. Report PASS (already fixed) or FAIL (still a bug) per test.
2. FR-003 src/strategies/s05_grid.py (~128-130): missing zone_strength / rejection_wick silently
   default to 0.0 / False so the confirmation bonuses never apply. Test: does the real caller
   (BacktestRunner orchestrator dict, or strategy_backtest adapter) ever supply them? If never supplied
   anywhere, assert that and report it as a dead-input finding.
3. FR-007 src/strategies/s06_scalping.py: early returns (session/spread/vol) happen before
   _macd_buf.append, so MACD cross detection compares NON-ADJACENT bars. Test: feed bars where bar 2 is
   rejected by the session guard; assert the cross is computed on adjacent bars. Fails => confirmed.
4. FR-012 src/runtime/backtest_v2.py (~3799-3803): FeatureMonitor drift exception logged at DEBUG, the
   drift veto stays False. Test: force FeatureMonitor to raise; assert the exception is surfaced above DEBUG
   or the veto fails closed. Fails => confirmed (note F-105 silent-except class; report the class).
5. FR-013 src/runtime/backtest_v2.py (~3732-3782): drift cooldown vetoes cooldown+1 bars (trigger bar
   plus N). First read the config key meaning of cooldown_candles; if intent is "N bars total" and the
   code vetoes N+1, confirmed; if intent is unclear say INSUFFICIENT EVIDENCE.

REPLY (section 3 block): per FR row: CONFIRMED / FALSE ALARM / INSUFFICIENT, test nodeid, run output
(pass/fail line), commit sha. No src edits. Stop after these five.

ADDITIONAL TASKS (Grok batch 1; rows in flow_review/bugs.jsonl, same rules: a test that FAILS on this tree = CONFIRMED, PASS = FALSE ALARM)
6. FR-016 src/config_layer/crt_engine_v2.py update_trade (~2810): ExecutionEngine OPEN LONG entry 100 SL 90 TP1 110 TP2 120;
   update_trade(trade, 120.0). Claim: result "TP1", status stays TP1, SL 105, runner open (TP2 branch needs status==TP1) although the
   comment says TP2 wins on the same candle. Assert result == "TP2" and pnl == 15.0. Also read how BacktestRunner feeds prices to
   update_trade (staged intrabar trigger price?) and report whether a gap-through price can reach it.
   (Context: runner-stop pnl 5 vs 7.5 is a DECLARED engine-vs-ledger basis gap, multi_tp_walk.py:32-37 - do NOT test it.)
7. FR-018 crt_config_provenance.py:254 compare_surfaces: version passed to CRTConfig but market_router read via get_prod_section with no version.
8. FR-019 crt_constructor.py:384-388 expansion-expiry distance subtracts retest_depth_max (fraction) from a price-unit depth.
9. FR-021 crt_engine_v2.py:869-887 dwell percentile index int(p*n): n=10 dwells [1]*9+[20000]; is UNBOUNDED_STATE emitted?
10. FR-023 crt_engine_v2.py:652 on_reset stores age_pct_of_threshold=0.0 for expansions ended by reset.
11. FR-024 crt_engine_v2.py:655-667 candidate death looks for 'expired' but TTL reason is 'expansion_ttl_exceeded'.
