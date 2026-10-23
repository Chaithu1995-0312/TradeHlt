You are Codex, TEST LANE 5 of EPIC-86 (flow-by-flow semantic review). Tests only, no fixes.

SETUP
- Repo: D:\Tradelatest (do not edit there). Create your own worktree on C: :
  git worktree add C:/Tradelatest-wt-fr86-codex5 -b lane/fr86-codex5 3870ec9c
- 3870ec9c is the committed tip of semanticos_impl and holds the rows in flow_review/bugs.jsonl. Re-test every
  claim against THIS tree (rows were read at 75ef95ed; the file:line values for backtest_v2.py differ at HEAD, e.g.
  journal spread lines are 1286 and 1410 here).
- Corpus (data/mt5) is not in a fresh worktree: cp -rn from D: and use the XAUUSD 2-month slice only. NEVER
  full-corpus runs. Interpreter: D:\Tradelatest\venv\Scripts\python.exe.

RULES
- Edit only tests/flow_review/ and flow_review/patches/. Never src/, configs/, .env. Never delete, never git clean,
  never worktree remove. Commit with --no-verify. Reuse tests/flow_review/conftest.py from lane/fr86-codex.
- A bug is CONFIRMED only if your test FAILS on this tree for the stated reason. A passing test = FALSE ALARM:
  report it, do not commit it. Failing tests are committed as @pytest.mark.xfail(strict=True, reason="FR-NNN").
  different != wrong; unreachable != bug. Grok's sample tests were never executed: constructor signatures may be
  wrong, read the real classes and fix the test, but keep its assertion intent.

TASKS (one file each: tests/flow_review/test_fr_NNN.py)
1. FR-053 (HIGH) src/runtime/backtest_v2.py TradeJournal.on_trade_opened (~1286) and on_trade_closed (~1410):
   entry_fill = entry + e_slip + spread_half and exit_fill = exit_raw + x_slip - spread_half for EVERY direction.
   Slippage is direction-adverse, spread is not, so a SHORT is credited the spread. Test the REAL TradeJournal
   (not SlippageModel.compute_fill_prices, which is uncalled): spread_half=0.5, slippage fraction 0, SHORT
   entry 100 sl 102 exit 98 -> expect entry_price_fill 99.5, exit_price_fill 98.5, pnl_rr_net 0.4; plus a LONG
   control (entry fill 100.5, exit fill 101.5, same 0.4) so a one-sided edit cannot pass. Also report how
   spread_half reaches the journal (runner site, simulated_spread_pct) in one line.
2. FR-041 src/config_layer/stack_version.py compute_stack_version (~208-217): an executes_checkpoint family
   whose artifact_path file is missing gets artifact hash None in who_enabled and behavior_hash is still emitted;
   the module docstring (~138) says a partially missing stack must raise StackVersionError. Test with a stub
   bundle member (executes_checkpoint=True, artifact_path to a nonexistent file); assert StackVersionError.
3. FR-054 src/runtime/backtest_v2.py CapitalCurve.position_size (~719-726) + TradeJournal.on_trade_opened
   (~1265): size_trade_lots returning None gives size 0.0, the TradeRecord is still stored and on close its
   pnl_rr_net is counted in wins/total R. Test: risk budget below lot_min; assert the order is NOT counted as a
   closed trade (or is recorded as a rejection). Fails => confirmed.
4. FR-055 backtest_v2.py _roi_block (~1807,1815): years/weeks use total_candles*15. Test with a stub run of
   H4 bars (bar size 240 min): assert years == total_candles*240/(365*24*60). Report if BAR_MINUTES/cfg.timeframe
   is reachable from there.
5. FR-057 backtest_v2.py BacktestRunner (~2648,2715,2785,2901,2945,4398): emitters hardcode timeframe="M15".
   Test: construct the bar-structure and construction-trace emitters through the runner with
   backtest.timeframe=H4 (or inspect the constructor kwargs with a spy) and assert they receive "H4".
6. Low rows, only if time allows, each one tiny test (same rules): FR-037 crt_bar_driver.py GapDetector.check
   reason string must show previous -> current timestamp; FR-058 CandleLoader.count() vs yielded rows with a
   trailing blank line; FR-059 CandleLoader on a zero-byte file raises a named error, not RuntimeError.

REPLY (section 3 block): per FR row: CONFIRMED / FALSE ALARM / INSUFFICIENT, test nodeid, pass/fail line,
commit sha. No src edits. Stop after these tasks.
