# Tier C hand-off 09 to Codex - C_batch28..29 (T-grok-031..032), FRC-500+ (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-503** [Med] C-0134 `src/msip/interpretation_config.py:173-175` - label_bands lt validation rejects NaN only, so +inf/-inf load (the error text says finite)
  - check: Code read interpretation_config.py:165-176: only 'lt_f == lt_f' is tested. Effect on labels (every value gets the inf band) follows from shadow_emitter per Grok.
- **FRC-504** [Med] C-0134 `src/msip/interpretation_config.py:205-220` - instrument/timeframe override label_bands are stored raw and never run through the monotonic validator
  - check: Code read lines 203-222: overrides only check object-ness and allowed keys; label_bands=_validate_label_bands applies to the top-level bands only.
- **FRC-505** [Med] C-0134 `src/msip/interpretation_config.py:177-178` - a band with no lt is accepted in any position and shadows later thresholds
  - check: Code read lines 177-178 (lt None appended without a position check).
- **FRC-506** [Med] C-0134 `src/msip/interpretation_config.py:232-242,270-284,185` - bool() coercion of config flags makes the string 'false' truthy; missing-enabled behaviour contradicts the schema default
  - check: Not re-verified by me; Grok source read only. 
- **FRC-508** [Med] C-0135 `src/msip/isolation.py:57-66` - the shadow-isolation scan is a substring check (name( on one line) so whitespace/split calls and a 'def name' suffix on the same line hide forbidden calls
  - check: Code read isolation.py:55-67: f'{name}(' in line and f'def {name}' not in line; skips only lines starting with '#'.
- **FRC-510** [Med] C-0136 `src/msip/market_state_vector.py:60-63,192-194` - FIELD_AUTHORITY for crt_phase_observation omits bar_index although the emitter writes it
  - check: Not re-verified by me; Grok source read only. 
- **FRC-513** [Med] C-0138 `src/msip/shadow_emitter.py:197-200,251-254` - a dropped HOW label sets both invalid_how and partial, and the ladder tests 'invalid_how and partial' first, so the INVALID_HOW status is unreachable
  - check: Code read shadow_emitter.py:197-200 (invalid_how = True; partial = True) and :251-258 (first branch returns PARTIAL; INVALID_HOW arm needs invalid_how without partial).
- **FRC-514** [Med] C-0138 `src/msip/shadow_emitter.py:194-196` - per_label_band_source_path always names the base label_bands key even when an override supplied the bands
  - check: Not re-verified by me; Grok source read only. 
- **FRC-515** [Med] C-0138 `src/msip/shadow_emitter.py:112-117,94-97` - override label_bands are applied without the loader's max->lt normalisation or validation
  - check: Code read: overrides stored raw (interpretation_config.py:203-222, see the FRC for override validation); same root cause.
- **FRC-517** [Med] C-0116 `src/interpreters/adapter.py:53-63` - a Signal is built from NaN/Inf entry or ATR because is_directional only checks is not None
  - check: Code read contract.py:76-84 (is_directional: five 'is not None' checks); adapter geometry per Grok.
- **FRC-518** [Med] C-0117 `src/interpreters/contract.py:80-84` - is_directional is True for NaN/Inf geometry fields
  - check: Code read contract.py:76-84.
- **FRC-519** [Med] C-0119 `src/interpreters/point_and_figure.py:61-63,69-71` - on a column reversal the new extreme is set without testing it against the prior same-direction extreme, so a reversal bar that already gaps through emits nothing (nor a later non-extending bar)
  - check: Code read point_and_figure.py:48-72: the reversal branch assigns direction/col_* and does not append; only the 'b > col_top' / 'b < col_bottom' branches test prev_x_top / prev_o_bottom. F-028 recorded the P&F interpreter as no standalone edge (research only).
- **FRC-521** [Med] C-0119 `src/interpreters/point_and_figure.py:105-107` - a NaN box (ATR) passes 'box <= 0' and raises in math.floor
  - check: Code read: comparisons with NaN are false (Python semantics); box guard per Grok at lines 105-107.
