# Tier C hand-off 07 to Codex - C_batch24..25 (T-grok-027..028), FRC-441+ (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-441** [Med] C-0223 `src/utils/logging_config.py:261-266` - the aggregate trade_system file handler uses the BASE_FORMAT formatter that needs %(flow_name)s, but that logger has no FlowLogFilter, so records raise KeyError and are dropped
  - check: Code read logging_config.py:152 (BASE_FORMAT has %(flow_name)s) and :258-266 (handler with fmt; no filter). Whether `fmt` is the BASE_FORMAT formatter is not re-read.
- **FRC-442** [Med] C-0223 `src/utils/logging_config.py:234,209` - DATE_FORMAT ends in a literal Z but Formatter converts with localtime, labelling local time as UTC
  - check: Code read logging_config.py:153 (literal Z). Formatter.converter default is time.localtime (stdlib). Clock-label class (F-066/F-120).
- **FRC-443** [Med] C-0223 `src/utils/logging_config.py:275-281` - close_coin_logging pops the registry before flush/close/removeHandler and swallows the exception
  - check: Not re-verified by me; Grok source read only. 
- **FRC-444** [Med] C-0223 `src/utils/logging_config.py:227-246` - handlers for a new symbol stack on the shared flow loggers when a previous symbol was not closed
  - check: Not re-verified by me; Grok source read only. 
- **FRC-445** [Med] C-0224 `src/utils/logging_config.py:290` - setup_logging's root basicConfig uses BASE_FORMAT (needs flow_name), which non-flow records lack
  - check: Code read line 290: format=BASE_FORMAT on the root handler.
- **FRC-447** [Med] C-0225 `src/utils/parquet_store.py:197` - an all-int list keeps numeric_list_only and gets the list_f64 policy, coercing ints to floats
  - check: Code read parquet_store.py:194-199 (isinstance int/float, not bool) and :371-373 (float(x) for list_f64).
- **FRC-449** [Med] C-0226 `src/utils/parquet_store.py:373` - list_f64 keeps NaN/Inf while scalar columns null them
  - check: Not re-verified by me; Grok source read only. 
- **FRC-451** [High] C-0229 `src/utils/pattern_hasher.py:35-43,66-68` - the CRT path code map has 7 states; SHADOW_PENDING and EXPIRED fall back to first-character codes 'S' and 'E', which collide with SWEEP and EXPANSION and decode wrongly
  - check: Code read pattern_hasher.py:35-43 and :66-68 (t.to_state[:1] fallback); state_identity.py:8,61-62 confirms SHADOW_PENDING and EXPIRED are legal states. Decode map is built from the same 7 entries.
- **FRC-452** [Med] C-0229 `src/utils/pattern_hasher.py:104,122` - the pattern hash reads features['_regime'], a key not in the canonical vector, so regime is always UNKNOWN and volatility_regime never enters the fingerprint
  - check: Code read pattern_hasher.py:122 (features.get('_regime', 'UNKNOWN')). That volatility_regime is the canonical slot and that callers pass the canonical dict is Grok's reading (backtest_v2.py:3670,4369,4434), not re-opened.
- **FRC-455** [High] C-0232 `src/utils/run_id_last_ran.py:56-73` - a corrupt or non-dict map file is treated as {} and overwritten with only the new record, dropping every other run_id
  - check: Code read run_id_last_ran.py:54-73: except Exception: data = {}; then write_text(json.dumps(data)).
- **FRC-457** [Med] C-0232 `src/utils/run_id_last_ran.py:44-50,72` - the upsert replaces the whole entry, nulling source/instrument/artifact_path when the new call omits them
  - check: Code read: data[rid] = rec with rec built from this call's arguments (lines 64-72).
- **FRC-458** [Med] C-0232 `src/utils/run_id_last_ran.py:73-78` - the map is written before the history append; an append failure leaves the incremented count
  - check: Code read lines 72-76 (write_text then _HIST_PATH.open append).
- **FRC-460** [Med] C-0233 `src/utils/run_manifest.py:8-9,101` - required-provenance check treats '', [] and the 'unknown' git sentinel as present
  - check: Not re-verified by me; Grok source read only. 
- **FRC-464** [Med] C-0235 `src/utils/sweep_trace_logger.py:58,157-172` - a fully filled emit scores 14/16 because the counter marks only 14 of the 16 required slots, costing a 0.10 meta-confidence penalty
  - check: Not re-verified by me; Grok source read only. 
- **FRC-465** [Med] C-0235 `src/utils/sweep_trace_logger.py:163` - decision 'NONE' is counted as missing, penalising the expiry emit
  - check: Not re-verified by me; Grok source read only. 
- **FRC-466** [Med] C-0235 `src/utils/sweep_trace_logger.py:70-85` - close-rejection score does not use the swept range, so a close outside the range still scores
  - check: Not re-verified by me; Grok source read only. 
- **FRC-467** [Med] C-0235 `src/utils/sweep_trace_logger.py:109-117` - a NaN penetration falls through every '<' test to EXTREME
  - check: Code read: bucket tests are '<' comparisons (False for NaN) with EXTREME as the final else (Grok; lines not re-opened).
- **FRC-470** [Med] C-0236 `src/utils/trade_logger.py:217-223` - a failed flat-file write is logged but the lifecycle envelope is still appended
  - check: Not re-verified by me; Grok source read only. 
- **FRC-471** [Med] C-0236 `src/utils/trade_logger.py:256-268,219-220` - feature values are float()-coerced (True -> 1.0) and NaN is written as the non-JSON token NaN
  - check: Not re-verified by me; Grok source read only. 
