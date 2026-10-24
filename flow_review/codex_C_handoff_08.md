# Tier C hand-off 08 to Codex - C_batch26..27 (T-grok-029..030), FRC-473+ (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-475** [Med] C-0238 `src/utils/validation_contract.py:84` - with allow_network False, a manifest with no 'network' key defaults to 'none' and records no violation (while a missing dry_run is a violation)
  - check: Code read validation_contract.py:83-87: manifest.get('network', 'none') != 'none'; the next line fails closed for dry_run.
- **FRC-476** [Med] C-0238 `src/utils/validation_contract.py:37` - require_manifest returns json.loads(...) without checking it is an object, so null/[] satisfies the anti-H1 gate
  - check: Code read lines 34-38: returns json.loads(p.read_text()) directly.
- **FRC-477** [Med] C-0239 `src/utils/zone_schema_migrator.py:131-132` - migrate_zone with empty center/radius lists yields an empty-vector zone with no ZoneSchemaError (n > 0 else [])
  - check: Code read zone_schema_migrator.py:121-134: n == 0 gives weights [] and the new_zone is returned; _validate_new_zone (rejecting empty mu) is not called on this arm.
- **FRC-478** [Med] C-0239 `src/utils/zone_schema_migrator.py:222` - an already-new registry is returned without _validate_new_zone
  - check: Not re-verified by me; Grok source read only. 
- **FRC-479** [Med] C-0239 `src/utils/zone_schema_migrator.py:97,229-231` - a zone with both new and legacy keys is kept and the .bak is overwritten by the rewritten file
  - check: Not re-verified by me; Grok source read only. 
- **FRC-480** [Med] C-0239 `src/utils/zone_schema_migrator.py:122` - tuple/None/non-dict legacy inputs raise TypeError/ValueError/AttributeError instead of ZoneSchemaError
  - check: Code read lines 121-124 (float(center) for a non-list, list comprehension for lists only).
- **FRC-482** [Med] C-0240 `src/utils/zone_schema_migrator.py:271-288` - _validate_new_zone does not require finite numeric mu/sigma/weights elements
  - check: Not re-verified by me; Grok source read only. 
- **FRC-484** [Med] C-0032 `src/analytics/performance.py:41-51` - PerformanceAnalyzer.compute counts only WIN/LOSS rows in the pnl averages but charges every other row (BREAKEVEN) a full average loss in expectancy
  - check: Code read performance.py:41-51: wins/losses lists; expectancy = WR*avg_win - (1-WR)*avg_loss with win_rate = len(wins)/total. journal schema allows BREAKEVEN (per Grok).
- **FRC-485** [Med] C-0032 `src/analytics/performance.py:50-51` - profit factor divides by abs(sum of LOSS pnl) whenever the loss list is non-empty, raising ZeroDivisionError when it sums to 0
  - check: Code read lines 49-51 ('if losses else inf' guards emptiness, not a zero sum).
- **FRC-487** [Med] C-0033 `src/analytics/sl_tp_comparator.py:191-209` - simulate_exit takes a TP2 touch before SL (TP2 > SL > TP1) and books the full TP2 R, while the engine resolves same-bar SL first and books a 50% partial at TP1
  - check: Code read sl_tp_comparator.py:191-209 (priority comment 'same as BacktestRunner'); engine order (crt_engine_v2.py:3328-3349) is Grok's read, not re-opened. Related: F-088 (engine tie-break is SL-first, partial at TP1).
- **FRC-488** [Med] C-0033 `src/analytics/sl_tp_comparator.py:250-262` - exit-reason rates count only the exact strings TP2/TP1/SL/TIMEOUT, so TP1_TP2, TP1_BE_STOP, STOPPED_STRUCTURAL etc. fall in no bucket
  - check: Code read lines 590-594 (loader maps only STOPPED and RESET_CLOSE); rate counting per Grok.
- **FRC-490** [Med] C-0033 `src/analytics/sl_tp_comparator.py:476-482` - recommendation always says 'CRT SL is tighter' without comparing the average stop distances (mixes R and ATR)
  - check: Not re-verified by me; Grok source read only. 
- **FRC-491** [Med] C-0033 `src/analytics/sl_tp_comparator.py:464-488` - winner selection assumes higher-is-better for every primary_metric, including max_drawdown_r and sl_rate
  - check: Not re-verified by me; Grok source read only. 
- **FRC-494** [High] C-0035 `src/analytics/sl_tp_comparator.py:137-147,381-388` - legacy SL/TP offsets and sl_dist_atr use the close-relative canonical atr as a price distance (should be atr*close)
  - check: Code read sl_tp_comparator.py:135-148: sl = close - sl_mult * atr with atr = features['atr'] (canonical close-relative, feature_pipeline.py:992-996). F-072/FM-074 class.
- **FRC-495** [Med] C-0035 `src/analytics/sl_tp_comparator.py:383-410` - CRT arm uses ledger pnl_rr_net (costs and partial blend) while the legacy arm uses raw full-target R, so the comparison is not like for like
  - check: Not re-verified by me; Grok source read only.  Consistent with F-088 (production trade object vs simple walk).
- **FRC-496** [Med] C-0035 `src/analytics/sl_tp_comparator.py:386,575` - hold time for the CRT arm is candle_close - candle_open but the trades CSV has duration_candles and no candle_close, so candles_held is 0
  - check: Not re-verified by me; Grok source read only. 
- **FRC-497** [Med] C-0035 `src/analytics/sl_tp_comparator.py:641-650` - the newest instrument trades CSV under the temp dir is loaded even when this run wrote no trades
  - check: Not re-verified by me; Grok source read only. 
- **FRC-498** [Med] C-0035 `src/analytics/sl_tp_comparator.py:384,378` - pnl_rr_net or pnl_rr_raw treats an explicit 0.0 net as missing
  - check: Code read lines 378/384 per Grok (pattern 'a or b' on floats).
- **FRC-499** [Med] C-0035 `src/analytics/sl_tp_comparator.py:592-593` - exit-reason normalisation covers only STOPPED and RESET_CLOSE
  - check: Code read lines 590-594.
