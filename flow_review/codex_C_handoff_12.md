# Tier C hand-off 12 to Codex - C_batch34 (T-grok-037), FRC-612+ (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-613** [Med] C-0177 `src/scanner/universe.py:52-53,59-61` - a string value for an asset class is iterated per character
  - check: Not re-verified by me; Grok source read only. 
- **FRC-614** [Med] C-0177 `src/scanner/universe.py:59-62 + scanner.py:66-81` - symbols(None) concatenates classes without de-dupe, so a symbol in two classes is scanned twice
  - check: Not re-verified by me; Grok source read only. 
- **FRC-615** [Med] C-0178 `src/scanner/signal_pool.py:54,59,71-72` - k = min(k, _MAX_K) leaves a negative k unchanged: signals[:k] returns almost all signals without a correlation engine and [] with one
  - check: Code read signal_pool.py:50-62 (k = min(k, _MAX_K); signals[:k]) and :66-72 (len(selected) >= k breaks at once for negative k). Scanner/ExecutionLoop stack is orphaned on the live path (F-013), so reach is small.
- **FRC-617** [Med] C-0179 `src/scanner/spine_adapter.py:97-106` - the execute return sets confidence=final_score then **result overwrites it with the runner's own confidence (p_win/kernel score)
  - check: Code read spine_adapter.py:97-106: mapped keys precede **result at the end of the dict literal, so result['confidence'] (and decision) win.
- **FRC-618** [Med] C-0179 `src/scanner/spine_adapter.py:95-105` - rr comes from result['engine_scores']['rr'] which EngineRunner does not return, so rr is always 0.0 and zone is never set
  - check: Code read lines 95-105; that EngineRunner.run returns no engine_scores is Grok's read of engine_runner.py:1084-1093 (not re-opened).
- **FRC-619** [Med] C-0179 `src/scanner/spine_adapter.py:82-94` - a missing or zero selected_direction maps to BUY (direction >= 0)
  - check: Code read line 93: action = 'BUY' if direction >= 0 else 'SELL'; default direction 0. types.py defines 0 as no direction (per Grok).
- **FRC-623** [Med] C-0180 `src/scanner/universe.py:39` - an override symbol map is stored by reference, so add_symbol/remove_symbol mutate the caller's dict
  - check: Not re-verified by me; Grok source read only. 
- **FRC-624** [Med] C-0180 `src/scanner/universe.py:76-83` - remove_symbol removes only the first class occurrence but returns True
  - check: Not re-verified by me; Grok source read only. 
- **FRC-625** [Med] C-0078 `src/charts/chart_series.py:269,314` - an UNAVAILABLE:<reason> CRT source is treated as present (only exact NONE is absent), turning on the colour layer and aliasing note
  - check: Not re-verified by me; Grok source read only. 
