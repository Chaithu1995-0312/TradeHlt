# Tier C hand-off 11 to Codex - C_batch33 (T-grok-036), FRC-589+ (2026-10-24)

One failing pytest per row under tests/flow_review/test_frc_NNN.py. Use tmp_path/monkeypatch; never write the real tree. Only a failing test confirms;
a passing one is a FALSE ALARM; if the intended behaviour is not established by a repo authority, say INSUFFICIENT EVIDENCE.
The check text says what I verified myself ('Not re-verified' = Grok's claim only). Full rows: flow_review/bugs_C.jsonl.

- **FRC-589** [High] C-0125 `src/llm_research/forward_tester.py:144-145` - engine_fires requires engine_result['event'] == 'TRADE_OPENED' but EngineRunner.run returns a decision dict ('decision' execute/REJECT/HOLD), so baseline and hybrid never trade
  - check: Code read forward_tester.py:145 (engine_result.get('event') == 'TRADE_OPENED'). That EngineRunner.run returns no 'event' key is Grok's read of engine_runner/DecisionResult, not re-opened.
- **FRC-590** [High] C-0125 `src/llm_research/forward_tester.py:154-159,250-256` - planner.plan is called with one dict although it needs (engine_result, features, context); the TypeError is swallowed, pnl becomes 0.0 and _record_trade counts it as a loss
  - check: Code read forward_tester.py:154-157: planner.plan(engine_result if engine_fires else {...}) single argument. Signature of ExecutionPlannerV1_2.plan verified earlier (execution_planner.py:193).
- **FRC-591** [High] C-0125 `src/llm_research/forward_tester.py:207` - the report reads policy._source, which PolicyEngine never sets
  - check: grep: _source is read at forward_tester.py:207 and set nowhere in policy_builder.py.
- **FRC-592** [Med] C-0125 `src/llm_research/forward_tester.py:184-185` - filtered_by_policy counts every non-TRADE policy row, not trades blocked by policy
  - check: Not re-verified by me; Grok source read only. 
- **FRC-594** [Med] C-0125 `src/llm_research/forward_tester.py:237-239` - a missing CSV is logged and produces a zeroed report
  - check: Not re-verified by me; Grok source read only. 
- **FRC-596** [Med] C-0126 `src/llm_research/pattern_extractor.py:163-171,64,85-92` - _parse_policy builds ExtractedPolicy without the required trade_count_analyzed, so a well-formed LLM body raises TypeError and falls back to the fixed policy
  - check: grep: trade_count_analyzed is a required dataclass field (line 64), assigned after parsing at line 88 and in the fallback at line 200; _parse_policy construction not re-opened.
- **FRC-598** [Med] C-0126 `src/llm_research/pattern_extractor.py:133-138` - unguarded float() on outcome cells raises or leaves NaN in neither bucket; the caller reports an LLM failure
  - check: Not re-verified by me; Grok source read only. 
- **FRC-599** [Med] C-0126 `src/llm_research/pattern_extractor.py:158-162` - regex \{.*\} takes first { to last }, so trailing prose with a brace breaks JSON parsing
  - check: Not re-verified by me; Grok source read only. 
- **FRC-600** [Med] C-0126 `src/llm_research/pattern_extractor.py:105-107` - a missing trades file is logged and extraction continues
  - check: Not re-verified by me; Grok source read only. 
- **FRC-604** [Med] C-0128 `src/llm_research/policy_builder.py:94-98` - _compute_confidence substitutes feature names in dict order, so a short key corrupts a longer token; the except returns neutral_confidence
  - check: Code read policy_builder.py:88-98: for k, v in features.items(): expr.replace(k, ...) with no longest-first sort; except Exception returns the neutral value. _eval_condition sorting claim per Grok.
- **FRC-605** [High] C-0128 `src/llm_research/policy_builder.py:96,136` - LLM-authored formulas and conditions are run through eval() with only name substitution (no AST allow-list)
  - check: grep: eval(expr) at policy_builder.py:96 and :136. The policy text comes from an LLM (pattern_extractor), so an LLM response is executed as Python. Contract: CLAUDE.md 4 LLM is a tie-breaker; sandboxed numeric formula claim in the comment is not true of eval.
- **FRC-606** [Med] C-0128 `src/llm_research/policy_builder.py:100-116` - _classify_tier never returns TIER_3 when tier rules exist but miss, because the confidence fallback can still return TIER_1/TIER_2
  - check: Code read policy_builder.py:100-116.
- **FRC-607** [Med] C-0128 `src/llm_research/policy_builder.py:57-58,132-138` - a filter condition that fails to parse evaluates False and the row can still TRADE
  - check: Not re-verified by me; Grok source read only. 
- **FRC-608** [Med] C-0175 `src/scanner/ranker.py:66-72` - RR is documented as clipped to [0,1] but only the upper bound is applied, so negative RR yields a negative score
  - check: Not re-verified by me; Grok source read only. 
- **FRC-609** [Med] C-0175 `src/scanner/ranker.py:62-64,94` - one non-numeric signal field aborts the whole rank batch
  - check: Not re-verified by me; Grok source read only. 
- **FRC-610** [Med] C-0175 `src/scanner/ranker.py:95` - a NaN score passes the threshold test and is kept
  - check: Not re-verified by me; Grok source read only. 
