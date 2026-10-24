# Tier C hand-off 06 to Codex - C_batch22..23 (T-grok-025..026), FRC-409+ (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-409** [Med] C-0227 `src/utils/parquet_store.py:727-749` - verify_projection with partition_by compares canonical (sort_keys) multisets and never runs the flatten key-order check
  - check: Not re-verified by me; Grok source read only.  Non-partitioned loop (:752-770) read: it does call _order_violation.
- **FRC-410** [Med] C-0227 `src/utils/parquet_store.py:754-774` - verify_projection zips source and projection and only compares the count of zipped pairs to manifest rows, so extra trailing projection rows pass
  - check: Code read parquet_store.py:752-774: rows counts zip pairs; 'if rows != manifest[rows]' uses that count, which cannot exceed the shorter side. Module contract: projection must not contain rows the source lacks (per Grok :21-23).
- **FRC-413** [Med] C-0209 `src/utils/config_dumper.py:109-115` - dump_config swallows OSError and still returns the path as if written
  - check: Not re-verified by me; Grok source read only. 
- **FRC-416** [High] C-0211 `src/utils/duckdb_query.py:166-175` - the SQL write screen strips comments before string literals, so a '/*' or '--' inside a quoted string can hide a following COPY from the keyword scan
  - check: Code read duckdb_query.py:164-175: _BLOCK_COMMENT_RE then _LINE_COMMENT_RE then _STRING_LITERAL_RE. Whether the DuckDB driver runs multi-statement text in one execute is not verified; the screen defect is. Contract: read-only query layer refuses writes (CLAUDE.md 4 exception, STORY-43.1).
- **FRC-418** [Med] C-0213 `src/utils/engine_telemetry.py:144-154` - result.get('score', fallback) returns None for a present null, and float(None) raises before the fallbacks
  - check: Code read engine_telemetry.py:232-238 (same pattern in DecisionLineage.add_engine); emit lines 144-154 per Grok.
- **FRC-421** [Med] C-0214 `src/utils/engine_telemetry.py:239` - DecisionLineage.add_engine defaults passed to True, so a score-0 reason-only reject is recorded as passed
  - check: Code read engine_telemetry.py:239 (bool(result.get('passed', True))). Producers (trap_validator_engine.py:58, candle_commitment.py:84) per Grok, not opened.
- **FRC-422** [Med] C-0214 `src/utils/engine_telemetry.py:234-238` - lineage score ignores opportunity_score (emit reads it) and a present None raises
  - check: Code read lines 234-238: chain is score, final_score, capital_quality_score, 0.0.
- **FRC-423** [Med] C-0214 `src/utils/engine_telemetry.py:63-71` - any exception in make_event_envelope falls back to a partial envelope that flush still writes
  - check: Not re-verified by me; Grok source read only. 
- **FRC-424** [Med] C-0214 `src/utils/engine_telemetry.py:69` - fallback timestamp uses local strftime with a literal Z (also event_fabric.py:153)
  - check: Not re-verified by me; Grok source read only.  Clock-label class (F-066/F-120).
- **FRC-426** [High] C-0215 `src/utils/episode_summarizer.py:150-170,194-205 + runtime/backtest_v2.py:3700-3705` - the episode is flushed on the transition into RANGE, but on_trade_closed (called later in the same bar) only stores pnl on the already-reset object, so the episode that held the trade is written with pnl null / outcome NO_SIGNAL and the pnl lands on a later episode (or is dropped)
  - check: Code read episode_summarizer.py:157-170 (flush+reset on to_state == RANGE) and :194-205 (on_trade_closed stores only; no flush/_in_episode check); backtest_v2.py:3698-3705 notifies the transition before the trade-close handlers (grep on_trade_closed callers at 3658+). Ordering per Grok for the 4382/4447/4509 call sites, not re-opened.
- **FRC-427** [Med] C-0215 `src/utils/episode_summarizer.py:163` - state_path records only the net prev->curr per candle, so a close candle's EXECUTION->RESOLUTION->RANGE becomes EXECUTION->RANGE
  - check: Not re-verified by me; Grok source read only. 
- **FRC-432** [Med] C-0218 `src/utils/isolated_config_root.py:132` - subprocess.run(text=True) decodes the child's UTF-8 pipes with the parent locale (cp1252) and strict errors
  - check: Not re-verified by me; Grok source read only. 
- **FRC-434** [Med] C-0220 `src/utils/llm_logger.py:375,503,524` - export() calls auto_detect_anomalies every time and flag_anomaly does not dedup, so print_for_llm after export doubles every auto anomaly
  - check: Code read llm_logger.py:372-376 (append without dedup), :500-505 (export calls auto_detect_anomalies), :520-526 (print_for_llm calls export). _main calling both per Grok. Diagnostic-log tool only.
- **FRC-435** [Med] C-0220 `src/utils/llm_logger.py:394` - pip-distance anomaly flags only 0 < sl_pips < 1; a zero-distance stop or non-positive entry is not flagged
  - check: Not re-verified by me; Grok source read only. 
- **FRC-436** [Med] C-0220 `src/utils/llm_logger.py:577` - pip approximation treats any price above 10 as JPY-like (x100), mis-sizing XAUUSD/BTC stops
  - check: Not re-verified by me; Grok source read only.  Unit-mixing class.
- **FRC-437** [Med] C-0220 `src/utils/llm_logger.py:472` - Area 5 summary hard-codes runs_per_strategy 1000
  - check: Not re-verified by me; Grok source read only. 
