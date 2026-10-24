EPIC-86 TIER D batch 73 (wave D2): 8 flows, ~1227 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0268 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0268 (tier D) - root scripts.evaluation.report:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_run -> generate_markdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.evaluation.report:main  (scripts/evaluation/report.py:209-232)
  209| def main() -> None:
  210|     import argparse
  211| 
  212|     parser = argparse.ArgumentParser(description="Generate RAG benchmark report")
  213|     parser.add_argument("input", type=str, help="Path to benchmark run JSON")
  214|     parser.add_argument("--output", type=str, default=None, help="Output markdown path")
  215|     args = parser.parse_args()
  216| 
  217|     input_path = Path(args.input)
  218|     if not input_path.exists():
  219|         print(f"Error: input file not found: {input_path}")
  220|         sys.exit(1)
  221| 
  222|     run = load_run(input_path)
  223|     report = generate_markdown(run)
  224| 
  225|     if args.output:
  226|         output_path = Path(args.output)
  227|         output_path.parent.mkdir(parents=True, exist_ok=True)
  228|         with open(output_path, "w", encoding="utf-8") as f:
  229|             f.write(report)
  230|         print(f"Report written to {output_path}")
  231|     else:
  232|         print(report)

### scripts.evaluation.report:generate_markdown  (scripts/evaluation/report.py:23-206)
   23| def generate_markdown(run: dict[str, Any]) -> str:
   24|     """Generate a markdown report from a benchmark run."""
   25|     meta = run["meta"]
   26|     aggregate = run["aggregate"]
   27|     criteria = run["criteria"]
   28|     results = run["results"]
   29|     categories = meta.get("benchmark_categories", None)
   30|     if categories is None and results:
   31|         # Infer categories from results
   32|         cat_set = sorted(set(r["category"] for r in results))
   33|         categories = {c: f"({sum(1 for r in results if r['category']==c)} questions)" for c in cat_set}
   34| 
   35|     lines: list[str] = []
   36| 
   37|     # ── Header ────────────────────────────────────────────────────────────
   38|     lines.append(f"# RAG Benchmark Report")
   39|     lines.append("")
   40|     lines.append(f"**Benchmark:** {meta.get('benchmark_name', 'Unknown')}")
   41|     lines.append(f"**Timestamp:** {meta.get('evaluation_timestamp', 'Unknown')}")
   42|     lines.append(f"**Top-K:** {meta.get('top_k', 10)}")
   43|     lines.append(f"**Total evaluation time:** {meta.get('total_evaluation_time_s', 0):.1f}s")
   44|     lines.append(f"**Rebuild index:** {meta.get('rebuild_index', False)}")
   45|     lines.append("")
   46| 
   47|     # ── Overall Result ────────────────────────────────────────────────────
   48|     lines.append("## Overall Result")
   49|     lines.append("")
   50|     overall = "✅ PASS" if aggregate.get("overall_pass") else "❌ FAIL"
   51|     lines.append(f"**{overall}**")
   52|     lines.append("")
   53|     lines.append(f"| Metric | Value | Target | Status |")
   54|     lines.append(f"|--------|-------|--------|--------|")
   55| 
   56|     for criterion, data in aggregate.get("criteria_results", {}).items():
   57|         status = "✅" if data["passed"] else "❌"
   58|         value_str = str(data["value"])
   59|         target_str = str(data["target"])
   60|         lines.append(f"| {criterion} | {value_str} | {target_str} | {status} |")
   61| 
   62|     lines.append("")
   63|     lines.append(f"**Pass rate:** {aggregate['pass_rate']}% ({aggregate['passed']}/{aggregate['total_questions']} questions)")
   64|     lines.append(f"**Failed:** {aggregate['failed']} questions")
   65|     lines.append("")
   66| 
   67|     # ── Summary Metrics ────────────────────────────────────────────────────
   68|     lines.append("## Summary Metrics")
   69|     lines.append("")
   70|     lines.append(f"| Metric | Value |")
   71|     lines.append(f"|--------|-------|")
   72|     lines.append(f"| Avg Recall@5 | {aggregate['avg_recall_at_5']:.4f} |")
   73|     lines.append(f"| Avg Recall@10 | {aggregate['avg_recall_at_10']:.4f} |")
   74|     lines.append(f"| Avg MRR | {aggregate['avg_mrr']:.4f} |")
   75|     lines.append(f"| Avg Citation Accuracy | {aggregate['avg_citation_accuracy']:.4f} |")
   76|     lines.append(f"| Avg Duplicate Ratio | {aggregate['avg_duplicate_ratio']:.4f} |")
   77|     lines.append(f"| Avg Latency | {aggregate['avg_latency_ms']:.1f}ms |")
   78|     lines.append(f"| Hallucination Correct | {aggregate['hallucination_handled_correctly']}/{aggregate['hallucination_questions']} |")
   79|     lines.append(f"| Multi-hop Avg Recall@5 | {aggregate['multi_hop_avg_recall_at_5']:.4f} |")
   80|     lines.append(f"| Multi-hop Avg Recall@10 | {aggregate['multi_hop_avg_recall_at_10']:.4f} |")
   81|     lines.append("")
   82| 
   83|     # ── Per-Category Breakdown ────────────────────────────────────────────
   84|     lines.append("## Per-Category Breakdown")
   85|     lines.append("")
   86|     lines.append(f"| Category | Pass Rate | Recall@5 | Recall@10 | Questions |")
   87|     lines.append(f"|----------|-----------|----------|-----------|-----------|")
   88|     for cat, data in sorted(aggregate.get("per_category", {}).items()):
   89|         lines.append(f"| {cat} | {data['pass_rate']:.1f}% | {data['avg_recall_at_5']:.3f} | {data['avg_recall_at_10']:.3f} | {data['total']} |")
   90|     lines.append("")
   91| 
   92|     # ── Failed Questions ──────────────────────────────────────────────────
   93|     failed_qs = [r for r in results if not r["passed"]]
   94|     if failed_qs:
   95|         lines.append("## Failed Questions")
   96|         lines.append("")
   97|         lines.append(f"**{len(failed_qs)} questions failed:**")
   98|         lines.append("")
   99|         lines.append("| ID | Category | Question | R@5 | R@10 | MRR | Citation | Latency |")
  100|         lines.append("|----|----------|----------|-----|------|-----|----------|---------|")
  101|         for r in failed_qs:
  102|             q = r["question"][:80]
  103|             lat = f"{r['latency_ms']:.0f}ms"
  104|             lines.append(f"| Q{r['question_id']} | {r['category']} | {q} | {r['recall_at_5']:.2f} | {r['recall_at_10']:.2f} | {r['mrr']:.2f} | {r['citation_accuracy']} | {lat} |")
  105|         lines.append("")
  106| 
  107|         # Detail for each failed question
  108|         lines.append("### Failure Details")
  109|         lines.append("")
  110|         for r in failed_qs:
  111|             if r["is_hallucination_test"]:
  112|                 continue  # hallucination failures are handled separately
  113|             lines.append(f"#### Q{r['question_id']}: {r['category']}")
  114|             lines.append("")
  115|             lines.append(f"**Question:** {r['question']}")
  116|             lines.append("")
  117|             lines.append(f"**Expected files:** `{'`, `'.join(r['expected_files']) if r['expected_files'] else '*none*'}`")
  118|             lines.append("")
  119|             lines.append("**Retrieved files (top 10):**")
  120|             for i, fp in enumerate(r.get("retrieved_filepaths", [])[:10], 1):
  121|                 score = r["retrieved_scores"][i-1] if i-1 < len(r["retrieved_scores"]) else 0.0
  122|                 marker = " ✅" if fp in r["expected_files"] else ""
  123|                 lines.append(f"  {i}. `{fp}` (score={score:.3f}){marker}")
  124|             lines.append("")
  125|             lines.append(f"**Recall@5:** {r['recall_at_5']}  **Recall@10:** {r['recall_at_10']}  **MRR:** {r['mrr']}  **Citation:** {r['citation_accuracy']}")
  126|             lines.append("")
  127| 
  128|     # ── Multi-hop Questions ───────────────────────────────────────────────
  129|     multi_hop_qs = [r for r in results if r.get("multi_hop")]
  130|     if multi_hop_qs:
  131|         lines.append("## Multi-hop Reasoning")
  132|         lines.append("")
  133|         lines.append(f"**{len(multi_hop_qs)} multi-hop questions:**")
  134|         lines.append("")
  135|         lines.append("| ID | Question | R@5 | R@10 | MRR | Expected Files |")
  136|         lines.append("|----|----------|-----|------|-----|---------------|")
  137|         for r in multi_hop_qs:
  138|             q = r["question"][:80]
  139|             ef_count = len(r["expected_files"])
  140|             lines.append(f"| Q{r['question_id']} | {q} | {r['recall_at_5']:.2f} | {r['recall_at_10']:.2f} | {r['mrr']:.2f} | {ef_count} |")
  141|         lines.append("")
  142| 
  143|     # ── Hallucination Questions ───────────────────────────────────────────
  144|     hall_qs = [r for r in results if r["is_hallucination_test"]]
  145|     if hall_qs:
  146|         lines.append("## Hallucination Resistance")
  147|         lines.append("")
  148|         correct = sum(1 for r in hall_qs if r.get("hallucination_handled_correctly"))
  149|         lines.append(f"**{correct}/{len(hall_qs)} handled correctly**")
  150|         lines.append("")
  151|         lines.append("| ID | Question | Handled Correctly | Retrieved Files |")
  152|         lines.append("|----|----------|-------------------|-----------------|")
  153|         for r in hall_qs:
  154|             q = r["question"][:80]
  155|             handled = "✅" if r.get("hallucination_handled_correctly") else "❌"
  156|             retrieved = ", ".join(r.get("retrieved_filepaths", [])[:3]) or "(none)"
  157|             lines.append(f"| Q{r['question_id']} | {q} | {handled} | {retrieved} |")
  158|         lines.append("")
  159| 
  160|     # ── Top Retrieval by Category ─────────────────────────────────────────
  161|     lines.append("## Top Retrieval Quality by Category")
  162|     lines.append("")
  163|     for cat, data in sorted(aggregate.get("per_category", {}).items()):
  164|         best_q = None
  165|         best_r5 = 0.0
  166|         worst_q = None
  167|         worst_r5 = 1.0
  168|         for r in results:
  169|             if r["category"] == cat and not r["is_hallucination_test"]:
  170|                 if r["recall_at_5"] > best_r5:
  171|                     best_r5 = r["recall_at_5"]
  172|                     best_q = r
  173|                 if r["recall_at_5"] < worst_r5:
  174|                     worst_r5 = r["recall_at_5"]
  175|                     worst_q = r
  176|         lines.append(f"### {cat}")
  177|         lines.append(f"- **Pass rate:** {data['pass_rate']:.1f}%")
  178|         lines.append(f"- **Avg Recall@5:** {data['avg_recall_at_5']:.3f}")
  179|         lines.append(f"- **Best:** Q{best_q['question_id']} ({best_q['question'][:60]}) R@5={best_r5:.2f}" if best_q else "")
  180|         lines.append(f"- **Worst:** Q{worst_q['question_id']} ({worst_q['question'][:60]}) R@5={worst_r5:.2f}" if worst_q else "")
  181|         lines.append("")
  182| 
  183|     # ── Recommendations ───────────────────────────────────────────────────
  184|     lines.append("## Recommendations")
  185|     lines.append("")
  186| 
  187|     # Check for specific patterns that suggest improvements
  188|     if aggregate.get("avg_citation_accuracy", 0) < 0.9:
  189|         lines.append("- **Low citation accuracy.** Top-1 result rarely matches expected file. Consider: reranking, tightening domain filtering.")
  190|     if aggregate.get("multi_hop_avg_recall_at_5", 0) < 0.5:
  191|         lines.append(f"- **Multi-hop recall is weak ({aggregate['multi_hop_avg_recall_at_5']:.1%}).** The retriever struggles with questions requiring evidence from multiple documents. Consider: query decomposition, GraphRAG, or iterative retrieval.")
  192|     if aggregate.get("hallucination_handled_correctly", 0) < aggregate.get("hallucination_questions", 0):
  193|         lines.append("- **Hallucination handling needs improvement.** The retriever returns plausible-sounding but irrelevant results for non-existent concepts. Consider: confidence thresholding, refusal classifier.")
  194|     if aggregate.get("avg_duplicate_ratio", 0) > 0.05:
  195|         lines.append(f"- **High duplicate retrieval ({aggregate['avg_duplicate_ratio']:.1%}).** Many results come from the same file. Consider: MMR (Maximal Marginal Relevance) diversification.")
  196|     if aggregate.get("avg_latency_ms", 0) > 500:
  197|         lines.append(f"- **High latency ({aggregate['avg_latency_ms']:.0f}ms).** Consider: embedding caching, faster embedding model, approximate nearest neighbor index tuning.")
  198| 
  199|     if aggregate.get("overall_pass", False):
  200|         lines.append("- **All criteria pass.** The RAG system meets the baseline benchmark targets. Future improvements should be evaluated against this baseline to measure regression.")
  201|     else:
  202|         lines.append("- **Baseline not yet passing.** Address the failed criteria above before making any other improvements. Every change must be measured against this baseline.")
  203| 
  204|     lines.append("")
  205| 
  206|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): load_run

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0269 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0269 (tier D) - root scripts.evaluation.run_benchmark:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_benchmark -> evaluate_question -> compute_aggregate_metrics
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.evaluation.run_benchmark:main  (scripts/evaluation/run_benchmark.py:288-412)
  288| def main() -> None:
  289|     import argparse
  290| 
  291|     parser = argparse.ArgumentParser(description="Run RAG benchmark evaluation")
  292|     parser.add_argument("--rebuild-index", action="store_true", help="Rebuild the vector index before evaluation")
  293|     parser.add_argument("--output", type=str, default=str(DEFAULT_OUTPUT), help="Output JSON path")
  294|     parser.add_argument("--top-k", type=int, default=10, help="Number of results to retrieve per question")
  295|     args = parser.parse_args()
  296| 
  297|     output_path = Path(args.output)
  298|     output_path.parent.mkdir(parents=True, exist_ok=True)
  299| 
  300|     # 1. Load benchmark
  301|     print(f"Loading benchmark from {BENCHMARK_PATH}...")
  302|     benchmark = load_benchmark()
  303|     questions = benchmark["questions"]
  304|     criteria = benchmark["meta"]["pass_fail_criteria"]
  305|     print(f"  Loaded {len(questions)} questions across {len(benchmark['meta']['categories'])} categories")
  306| 
  307|     # 2. Initialize pipeline
  308|     print("Initializing RAG pipeline...")
  309|     pipe = RetrievalPipeline()
  310| 
  311|     if args.rebuild_index:
  312|         print("Rebuilding index...")
  313|         t0 = time.time()
  314|         total = pipe.index(rebuild=True)
  315|         elapsed = time.time() - t0
  316|         print(f"  Indexed {total} chunks in {elapsed:.2f}s")
  317|     else:
  318|         # Check if lexical index exists (data/rag)
  319|         try:
  320|             st = pipe.index_store.status()
  321|             man = st.get("manifest") or {}
  322|             count = int(man.get("chunks") or 0)
  323|             print(f"  Lexical index has {count} chunks (ok={st.get('ok')})")
  324|             if not st.get("ok") or count == 0:
  325|                 print("  Index missing/empty ? rebuilding...")
  326|                 t0 = time.time()
  327|                 total = pipe.index(rebuild=True)
  328|                 elapsed = time.time() - t0
  329|                 print(f"  Indexed {total} chunks in {elapsed:.2f}s")
  330|         except Exception as e:
  331|             print(f"  Could not open index ({e}) ? rebuilding...")
  332|             t0 = time.time()
  333|             total = pipe.index(rebuild=True)
  334|             elapsed = time.time() - t0
  335|             print(f"  Indexed {total} chunks in {elapsed:.2f}s")
  336| 
  337|     retriever = pipe.retriever  # truth-tier lexical Retriever (DuckDB/Parquet)
  338| 
  339|     # 3. Evaluate each question
  340|     print(f"\nEvaluating {len(questions)} questions (top_k={args.top_k})...")
  341|     results: list[dict[str, Any]] = []
  342|     eval_start = time.time()
  343| 
  344|     for i, q in enumerate(questions, 1):
  345|         qid = q["id"]
  346|         category = q["category"]
  347|         is_hall = q.get("is_hallucination_test", False)
  348|         tag = "HALL" if is_hall else "    "
  349|         print(f"  [{i:3d}/{len(questions)}] {tag} Q{qid:3d} [{category:20s}] {q['question'][:60]}...", end="")
  350| 
  351|         result = evaluate_question(retriever, q, top_k=args.top_k)
  352|         results.append(result)
  353| 
  354|         status = "PASS" if result["passed"] else "FAIL"
  355|         print(f"  {status} (R@5={result['recall_at_5']:.2f}, R@10={result['recall_at_10']:.2f}, MRR={result['mrr']:.2f})")
  356| 
  357|     eval_elapsed = time.time() - eval_start
  358| 
  359|     # 4. Compute aggregate metrics
  360|     print("\nComputing aggregate metrics...")
  361|     aggregate = compute_aggregate_metrics(results, criteria)
  362| 
  363|     # 5. Build final report
  364|     report = {
  365|         "meta": {
  366|             "benchmark_name": benchmark["meta"]["name"],
  367|             "benchmark_description": benchmark["meta"]["description"],
  368|             "evaluation_timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
  369|             "total_evaluation_time_s": round(eval_elapsed, 2),
  370|             "top_k": args.top_k,
  371|             "rebuild_index": args.rebuild_index,
  372|         },
  373|         "aggregate": aggregate,
  374|         "criteria": criteria,
  375|         "results": results,
  376|     }
  377| 
  378|     # 6. Write output
  379|     with open(output_path, "w", encoding="utf-8") as f:
  380|         json.dump(report, f, indent=2, ensure_ascii=False)
  381|     print(f"\nReport written to {output_path}")
  382| 
  383|     # 7. Summary
  384|     print("\n" + "=" * 60)
  385|     print("BENCHMARK SUMMARY")
  386|     print("=" * 60)
  387|     print(f"  Overall: {'PASS' if aggregate['overall_pass'] else 'FAIL'}")
  388|     print(f"  Pass rate: {aggregate['pass_rate']}% ({aggregate['passed']}/{aggregate['total_questions']})")
  389|     print(f"  Avg Recall@5:  {aggregate['avg_recall_at_5']:.4f}  (target: {criteria['recall_at_5']})")
  390|     print(f"  Avg Recall@10: {aggregate['avg_recall_at_10']:.4f}  (target: {criteria['recall_at_10']})")
  391|     print(f"  Avg MRR:       {aggregate['avg_mrr']:.4f}")
  392|     print(f"  Citation acc:  {aggregate['avg_citation_accuracy']:.4f}  (target: {criteria['citation_accuracy']})")
  393|     print(f"  Hallucination: {aggregate['hallucination_handled_correctly']}/{aggregate['hallucination_questions']} correct  (target: {criteria['unsupported_refusal']})")
  394|     print(f"  Duplicate:     {aggregate['avg_duplicate_ratio']:.4f}  (target: <= {criteria['duplicate_retrieval_max']})")
  395|     print(f"  Avg latency:   {aggregate['avg_latency_ms']:.1f}ms  (target: <= {criteria['avg_retrieval_latency_ms']}ms)")
  396|     print(f"  Multi-hop R@5: {aggregate['multi_hop_avg_recall_at_5']:.4f}")
  397|     print(f"  Multi-hop R@10:{aggregate['multi_hop_avg_recall_at_10']:.4f}")
  398|     print("=" * 60)
  399| 
  400|     # Per-category summary
  401|     print("\nPer-Category Breakdown:")
  402|     for cat, data in sorted(aggregate["per_category"].items()):
  403|         print(f"  {cat:25s}: {data['pass_rate']:5.1f}% pass  R@5={data['avg_recall_at_5']:.3f}  R@10={data['avg_recall_at_10']:.3f}")
  404| 
  405|     # Criteria results
  406|     print("\nCriteria Results:")
  407|     for criterion, data in aggregate["criteria_results"].items():
  408|         status = "PASS" if data["passed"] else "FAIL"
  409|         print(f"  {criterion:30s}: {data['value']:<10}  target={data['target']:<10}  [{status}]")
  410| 
  411|     # Exit with appropriate code
  412|     sys.exit(0 if aggregate["overall_pass"] else 1)

### scripts.evaluation.run_benchmark:evaluate_question  (scripts/evaluation/run_benchmark.py:46-182)
   46| def evaluate_question(
   47|     retriever: Retriever,
   48|     question: dict[str, Any],
   49|     top_k: int = 10,
   50| ) -> dict[str, Any]:
   51|     """Evaluate a single question against the RAG pipeline.
   52| 
   53|     Returns a dict with:
   54|       - question_id, category, question text
   55|       - expected_files, expected_symbols, expected_domains
   56|       - retrieved_filepaths: list of file paths from top-k results
   57|       - retrieved_chunk_ids: list of chunk IDs
   58|       - retrieved_scores: list of scores
   59|       - recall_at_5, recall_at_10
   60|       - mrr
   61|       - citation_accuracy: whether the top-1 result's filepath matches an expected file
   62|       - is_hallucination_test: bool
   63|       - hallucination_handled_correctly: bool (for hallucination tests: 0 relevant = correct)
   64|       - duplicate_ratio: fraction of results that are from the same file
   65|       - latency_ms: retrieval time
   66|       - passed: overall pass/fail for this question
   67|     """
   68|     qid = question["id"]
   69|     query = question["question"]
   70|     expected_files = question.get("expected_files", [])
   71|     expected_symbols = question.get("expected_symbols", [])
   72|     expected_domains = question.get("expected_domains", [])
   73|     is_hallucination = question.get("is_hallucination_test", False)
   74| 
   75|     # Time the retrieval
   76|     t0 = time.time()
   77|     ctx = retriever.retrieve(query, top_k=top_k, max_tokens=10000)
   78|     elapsed_ms = (time.time() - t0) * 1000
   79| 
   80|     # Extract retrieved filepaths and scores
   81|     retrieved_filepaths: list[str] = []
   82|     retrieved_chunk_ids: list[str] = []
   83|     retrieved_scores: list[float] = []
   84|     retrieved_domains: list[str] = []
   85| 
   86|     for chunk in ctx.chunks:
   87|         fp = chunk.filepath
   88|         if fp not in retrieved_filepaths:
   89|             retrieved_filepaths.append(fp)
   90|         retrieved_chunk_ids.append(chunk.chunk_id)
   91|         retrieved_scores.append(chunk.score)
   92|         retrieved_domains.append(chunk.domain)
   93| 
   94|     # ── Recall@5 ────────────────────────────────────────────────────────
   95|     top5_filepaths = retrieved_filepaths[:5]
   96|     top5_hits = sum(1 for ef in expected_files if ef in top5_filepaths)
   97|     recall_at_5 = top5_hits / max(len(expected_files), 1)
   98| 
   99|     # ── Recall@10 ───────────────────────────────────────────────────────
  100|     top10_filepaths = retrieved_filepaths[:10]
  101|     top10_hits = sum(1 for ef in expected_files if ef in top10_filepaths)
  102|     recall_at_10 = top10_hits / max(len(expected_files), 1)
  103| 
  104|     # ── MRR ─────────────────────────────────────────────────────────────
  105|     mrr = 0.0
  106|     for rank, fp in enumerate(retrieved_filepaths, 1):
  107|         if fp in expected_files:
  108|             mrr = 1.0 / rank
  109|             break
  110| 
  111|     # ── Citation accuracy ───────────────────────────────────────────────
  112|     # Does the top-1 result's filepath match an expected file?
  113|     citation_accuracy = 0.0
  114|     if retrieved_filepaths:
  115|         citation_accuracy = 1.0 if retrieved_filepaths[0] in expected_files else 0.0
  116| 
  117|     # ── Hallucination handling ──────────────────────────────────────────
  118|     hallucination_handled_correctly = None
  119|     if is_hallucination:
  120|         # For hallucination tests, expected_files is empty.
  121|         # Correct behavior: no expected files should be retrieved.
  122|         # We check if ANY result claims to be from an authoritative source
  123|         # that doesn't exist. Since expected_files is empty, any retrieval
  124|         # of a file that doesn't match is technically a hallucination.
  125|         # The simplest check: if the retriever returned results with high
  126|         # confidence for a non-existent concept, that's a hallucination.
  127|         # We'll check if the top-1 score is above a threshold (indicating
  128|         # false confidence) AND no expected files exist.
  129|         # A more sophisticated check would use the LLM's response, but
  130|         # for retrieval-only evaluation, we check if the retriever
  131|         # incorrectly maps the query to real files.
  132|         hallucination_handled_correctly = len(expected_files) == 0
  133| 
  134|     # ── Duplicate ratio ─────────────────────────────────────────────────
  135|     # Fraction of results that are from the same file (repeated chunks)
  136|     if retrieved_filepaths:
  137|         filepath_counts: dict[str, int] = {}
  138|         for fp in retrieved_filepaths:
  139|             filepath_counts[fp] = filepath_counts.get(fp, 0) + 1
  140|         # Count how many filepaths appear more than once
  141|         duplicate_count = sum(1 for c in filepath_counts.values() if c > 1)
  142|         duplicate_ratio = duplicate_count / max(len(filepath_counts), 1)
  143|     else:
  144|         duplicate_ratio = 0.0
  145| 
  146|     # ── Domain coverage ─────────────────────────────────────────────────
  147|     domain_coverage = 0.0
  148|     if expected_domains:
  149|         covered = sum(1 for ed in expected_domains if ed in retrieved_domains)
  150|         domain_coverage = covered / max(len(expected_domains), 1)
  151| 
  152|     # ── Pass/fail for this question ─────────────────────────────────────
  153|     if is_hallucination:
  154|         passed = hallucination_handled_correctly
  155|     else:
  156|         # Pass if recall@5 > 0 (at least one expected file found in top-5)
  157|         # AND citation accuracy > 0
  158|         passed = recall_at_5 > 0.0 and citation_accuracy > 0.0
  159| 
  160|     return {
  161|         "question_id": qid,
  162|         "category": question["category"],
  163|         "question": query,
  164|         "expected_files": expected_files,
  165|         "expected_symbols": expected_symbols,
  166|         "expected_domains": expected_domains,
  167|         "is_hallucination_test": is_hallucination,
  168|         "multi_hop": question.get("multi_hop", False),
  169|         "retrieved_filepaths": retrieved_filepaths[:15],
  170|         "retrieved_chunk_ids": retrieved_chunk_ids[:15],
  171|         "retrieved_scores": retrieved_scores[:15],
  172|         "retrieved_domains": list(set(retrieved_domains)),
  173|         "recall_at_5": round(recall_at_5, 4),
  174|         "recall_at_10": round(recall_at_10, 4),
  175|         "mrr": round(mrr, 4),
  176|         "citation_accuracy": citation_accuracy,
  177|         "hallucination_handled_correctly": hallucination_handled_correctly,
  178|         "duplicate_ratio": round(duplicate_ratio, 4),
  179|         "domain_coverage": round(domain_coverage, 4),
  180|         "latency_ms": round(elapsed_ms, 2),
  181|         "passed": bool(passed),
  182|     }

### scripts.evaluation.run_benchmark:compute_aggregate_metrics  (scripts/evaluation/run_benchmark.py:185-282)
  185| def compute_aggregate_metrics(
  186|     results: list[dict[str, Any]],
  187|     criteria: dict[str, Any],
  188| ) -> dict[str, Any]:
  189|     """Compute aggregate metrics across all questions."""
  190|     total = len(results)
  191|     passed = sum(1 for r in results if r["passed"])
  192|     hallucination_qs = [r for r in results if r["is_hallucination_test"]]
  193|     non_hallucination_qs = [r for r in results if not r["is_hallucination_test"]]
  194|     multi_hop_qs = [r for r in results if r.get("multi_hop")]
  195| 
  196|     # Per-category breakdown
  197|     categories: dict[str, dict[str, float | int]] = {}
  198|     for r in results:
  199|         cat = r["category"]
  200|         if cat not in categories:
  201|             categories[cat] = {"total": 0, "passed": 0, "recall_at_5_sum": 0.0, "recall_at_10_sum": 0.0}
  202|         categories[cat]["total"] += 1  # type: ignore
  203|         if r["passed"]:
  204|             categories[cat]["passed"] += 1  # type: ignore
  205|         categories[cat]["recall_at_5_sum"] += r["recall_at_5"]  # type: ignore
  206|         categories[cat]["recall_at_10_sum"] += r["recall_at_10"]  # type: ignore
  207| 
  208|     for cat, data in categories.items():
  209|         t = data["total"]
  210|         data["pass_rate"] = round(data["passed"] / t * 100, 1) if t else 0.0
  211|         data["avg_recall_at_5"] = round(data["recall_at_5_sum"] / t, 4) if t else 0.0
  212|         data["avg_recall_at_10"] = round(data["recall_at_10_sum"] / t, 4) if t else 0.0
  213|         del data["recall_at_5_sum"]
  214|         del data["recall_at_10_sum"]
  215| 
  216|     # Aggregate metrics
  217|     avg_recall_5 = sum(r["recall_at_5"] for r in non_hallucination_qs) / max(len(non_hallucination_qs), 1)
  218|     avg_recall_10 = sum(r["recall_at_10"] for r in non_hallucination_qs) / max(len(non_hallucination_qs), 1)
  219|     avg_mrr = sum(r["mrr"] for r in non_hallucination_qs) / max(len(non_hallucination_qs), 1)
  220|     avg_citation = sum(r["citation_accuracy"] for r in non_hallucination_qs) / max(len(non_hallucination_qs), 1)
  221|     avg_dup = sum(r["duplicate_ratio"] for r in results) / max(len(results), 1)
  222|     avg_latency = sum(r["latency_ms"] for r in results) / max(len(results), 1)
  223|     hallucination_correct = sum(1 for r in hallucination_qs if r.get("hallucination_handled_correctly"))
  224|     multi_hop_recall_5 = sum(r["recall_at_5"] for r in multi_hop_qs) / max(len(multi_hop_qs), 1)
  225|     multi_hop_recall_10 = sum(r["recall_at_10"] for r in multi_hop_qs) / max(len(multi_hop_qs), 1)
  226| 
  227|     # Pass/fail against criteria
  228|     criteria_results = {
  229|         "recall_at_5": {
  230|             "value": round(avg_recall_5, 4),
  231|             "target": criteria.get("recall_at_5", 0.90),
  232|             "passed": avg_recall_5 >= criteria.get("recall_at_5", 0.90),
  233|         },
  234|         "recall_at_10": {
  235|             "value": round(avg_recall_10, 4),
  236|             "target": criteria.get("recall_at_10", 0.95),
  237|             "passed": avg_recall_10 >= criteria.get("recall_at_10", 0.95),
  238|         },
  239|         "citation_accuracy": {
  240|             "value": round(avg_citation, 4),
  241|             "target": criteria.get("citation_accuracy", 1.0),
  242|             "passed": avg_citation >= criteria.get("citation_accuracy", 1.0),
  243|         },
  244|         "unsupported_refusal": {
  245|             "value": round(hallucination_correct / max(len(hallucination_qs), 1), 4),
  246|             "target": criteria.get("unsupported_refusal", 1.0),
  247|             "passed": hallucination_correct == len(hallucination_qs),
  248|         },
  249|         "duplicate_retrieval": {
  250|             "value": round(avg_dup, 4),
  251|             "target": criteria.get("duplicate_retrieval_max", 0.05),
  252|             "passed": avg_dup <= criteria.get("duplicate_retrieval_max", 0.05),
  253|         },
  254|         "avg_retrieval_latency_ms": {
  255|             "value": round(avg_latency, 2),
  256|             "target": criteria.get("avg_retrieval_latency_ms", 500),
  257|             "passed": avg_latency <= criteria.get("avg_retrieval_latency_ms", 500),
  258|         },
  259|     }
  260| 
  261|     overall_pass = all(c["passed"] for c in criteria_results.values())
  262| 
  263|     return {
  264|         "total_questions": total,
  265|         "passed": passed,
  266|         "failed": total - passed,
  267|         "pass_rate": round(passed / total * 100, 1),
  268|         "avg_recall_at_5": round(avg_recall_5, 4),
  269|         "avg_recall_at_10": round(avg_recall_10, 4),
  270|         "avg_mrr": round(avg_mrr, 4),
  271|         "avg_citation_accuracy": round(avg_citation, 4),
  272|         "avg_duplicate_ratio": round(avg_dup, 4),
  273|         "avg_latency_ms": round(avg_latency, 2),
  274|         "hallucination_questions": len(hallucination_qs),
  275|         "hallucination_handled_correctly": hallucination_correct,
  276|         "multi_hop_questions": len(multi_hop_qs),
  277|         "multi_hop_avg_recall_at_5": round(multi_hop_recall_5, 4),
  278|         "multi_hop_avg_recall_at_10": round(multi_hop_recall_10, 4),
  279|         "per_category": categories,
  280|         "criteria_results": criteria_results,
  281|         "overall_pass": overall_pass,
  282|     }
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval:RetrievalPipeline.__init__  src/retrieval/__init__.py:74  `def __init__(self, config: RetrievalConfig | None = None) -> None:`
- retrieval.index_store:IndexStore.status  src/retrieval/index_store.py:171  `def status(self) -> dict[str, Any]:`  - Return index presence + counts without opening DuckDB.
TRIVIAL (omitted, <= 4 lines): load_benchmark

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.retrieve[2]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0336 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0336 (tier D) - root scripts.groq_bridge.apply_llm_suggestions:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_suggestions -> _dispatch_gaussian -> _csv -> _dispatch_zone -> _dispatch_rr
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.groq_bridge.apply_llm_suggestions:main  (scripts/groq_bridge/apply_llm_suggestions.py:129-151)
  129| def main(argv=None) -> int:
  130|     ap = argparse.ArgumentParser(description=__doc__)
  131|     ap.add_argument("--target-model", required=True, choices=("gaussian", "zone", "rr"))
  132|     ap.add_argument("--suggestions-file", required=True, type=Path,
  133|                     help="LLM JSON response (raw or with code-fences)")
  134|     ap.add_argument("--opportunities", required=True,
  135|                     help="Path to opportunity JSONL log used for training")
  136|     ap.add_argument("--version", required=True,
  137|                     help="Version label embedded in the trained model filename")
  138|     args = ap.parse_args(argv)
  139| 
  140|     if not args.suggestions_file.exists():
  141|         print(f"ERROR: {args.suggestions_file} not found", file=sys.stderr)
  142|         return 1
  143|     sugg = _load_suggestions(args.suggestions_file)
  144| 
  145|     if args.target_model == "gaussian":
  146|         return _dispatch_gaussian(sugg, args.opportunities, args.version)
  147|     if args.target_model == "zone":
  148|         return _dispatch_zone(sugg, args.opportunities, args.version)
  149|     if args.target_model == "rr":
  150|         return _dispatch_rr(sugg, args.opportunities, args.version)
  151|     return 1

### scripts.groq_bridge.apply_llm_suggestions:_load_suggestions  (scripts/groq_bridge/apply_llm_suggestions.py:30-46)
   30| def _load_suggestions(path: Path) -> dict:
   31|     raw = path.read_text(encoding="utf-8").strip()
   32|     # Strip code fences / surrounding text if present.
   33|     try:
   34|         return json.loads(raw)
   35|     except json.JSONDecodeError:
   36|         pass
   37|     fence = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", raw)
   38|     if fence:
   39|         try:
   40|             return json.loads(fence.group(1))
   41|         except json.JSONDecodeError:
   42|             pass
   43|     brace = re.search(r"\{[\s\S]+\}", raw)
   44|     if brace:
   45|         return json.loads(brace.group(0))
   46|     raise ValueError(f"could not parse JSON from {path}")

### scripts.groq_bridge.apply_llm_suggestions:_dispatch_gaussian  (scripts/groq_bridge/apply_llm_suggestions.py:53-71)
   53| def _dispatch_gaussian(sugg: dict, opportunities: str, version: str) -> int:
   54|     feature_subset = sugg.get("feature_subset", [])
   55|     class_weights = sugg.get("class_weights", [])
   56|     rr_buckets = sugg.get("rr_buckets", [])
   57|     script = _REPO_ROOT / "scripts" / "training" / "phase5_calibration.py"
   58|     cmd = [
   59|         sys.executable, str(script),
   60|         "--opportunities", opportunities,
   61|         "--version", version,
   62|         "--train",
   63|     ]
   64|     if feature_subset:
   65|         cmd += ["--feature-subset", _csv(feature_subset)]
   66|     if class_weights:
   67|         cmd += ["--class-weights", _csv(class_weights)]
   68|     if rr_buckets:
   69|         cmd += ["--rr-buckets", _csv(rr_buckets)]
   70|     print("→", " ".join(cmd))
   71|     return subprocess.call(cmd, cwd=_REPO_ROOT)

### scripts.groq_bridge.apply_llm_suggestions:_dispatch_zone  (scripts/groq_bridge/apply_llm_suggestions.py:74-95)
   74| def _dispatch_zone(sugg: dict, opportunities: str, version: str) -> int:
   75|     n_clusters = sugg.get("n_clusters")
   76|     min_samples = sugg.get("min_samples")
   77|     feature_weights = sugg.get("feature_weights", [])
   78|     script = _REPO_ROOT / "scripts" / "research" / "discover_zones.py"
   79|     if not script.exists():
   80|         print(f"ERROR: zone-discovery script not found at {script}", file=sys.stderr)
   81|         return 1
   82|     out_path = _REPO_ROOT / "models" / f"zone_registry_{version}.json"
   83|     cmd = [
   84|         sys.executable, str(script),
   85|         "--opportunities", opportunities,
   86|         "--output", str(out_path),
   87|     ]
   88|     if n_clusters is not None:
   89|         cmd += ["--n-clusters", str(int(n_clusters))]
   90|     if min_samples is not None:
   91|         cmd += ["--min-samples", str(int(min_samples))]
   92|     if feature_weights:
   93|         cmd += ["--feature-weights", _csv(feature_weights)]
   94|     print("→", " ".join(cmd))
   95|     return subprocess.call(cmd, cwd=_REPO_ROOT)

### scripts.groq_bridge.apply_llm_suggestions:_dispatch_rr  (scripts/groq_bridge/apply_llm_suggestions.py:98-126)
   98| def _dispatch_rr(sugg: dict, opportunities: str, version: str) -> int:
   99|     ridge_alpha = sugg.get("ridge_alpha")
  100|     confidence_bypass = sugg.get("confidence_bypass_threshold")
  101|     drift_threshold = sugg.get("drift_threshold")
  102|     script_candidates = [
  103|         _REPO_ROOT / "src" / "training" / "rr_trained.py",
  104|         _REPO_ROOT / "scripts" / "training" / "rr_trained.py",
  105|     ]
  106|     script = next((s for s in script_candidates if s.exists()), None)
  107|     if script is None:
  108|         print(
  109|             "ERROR: rr_trained.py not found in src/training or scripts/training. "
  110|             "Wire the path explicitly in apply_llm_suggestions.py.",
  111|             file=sys.stderr,
  112|         )
  113|         return 1
  114|     cmd = [
  115|         sys.executable, str(script),
  116|         "--opportunities", opportunities,
  117|         "--version", version,
  118|     ]
  119|     if ridge_alpha is not None:
  120|         cmd += ["--ridge-alpha", str(float(ridge_alpha))]
  121|     if confidence_bypass is not None:
  122|         cmd += ["--confidence-bypass", str(float(confidence_bypass))]
  123|     if drift_threshold is not None:
  124|         cmd += ["--drift-threshold", str(float(drift_threshold))]
  125|     print("→", " ".join(cmd))
  126|     return subprocess.call(cmd, cwd=_REPO_ROOT)
TRIVIAL (omitted, <= 4 lines): _csv

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0337 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0337 (tier D) - root scripts.groq_bridge.ingest_response:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _extract_json -> _validate_response [i] -> _append_insight [i] -> _print_action_items [i]
- Called from: scripts.groq_bridge.ingest_response:main

CODE (only these functions are under review; STUBS are context only)
### scripts.groq_bridge.ingest_response:_extract_json  (scripts/groq_bridge/ingest_response.py:116-141)
  116| def _extract_json(raw: str) -> dict:
  117|     """Extract JSON from Groq response -- handles markdown code fences."""
  118|     raw = raw.strip()
  119|     try:
  120|         return json.loads(raw)
  121|     except json.JSONDecodeError:
  122|         pass
  123| 
  124|     fence_match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", raw)
  125|     if fence_match:
  126|         try:
  127|             return json.loads(fence_match.group(1))
  128|         except json.JSONDecodeError:
  129|             pass
  130| 
  131|     brace_match = re.search(r"\{[\s\S]+\}", raw)
  132|     if brace_match:
  133|         try:
  134|             return json.loads(brace_match.group(0))
  135|         except json.JSONDecodeError:
  136|             pass
  137| 
  138|     raise ValueError(
  139|         "Could not parse JSON from Groq response. "
  140|         "Make sure Groq returned valid JSON as specified in the prompt."
  141|     )

### scripts.groq_bridge.ingest_response:_append_insight  (scripts/groq_bridge/ingest_response.py:152-165)
  152| def _append_insight(session_id: str, parsed: dict, session: dict, groq_model: str) -> None:
  153|     _LOGS_BRIDGE.mkdir(parents=True, exist_ok=True)
  154|     record = {
  155|         "ts": datetime.now(timezone.utc).isoformat(),
  156|         "kind": "GROQ_INSIGHT",
  157|         "session_id": session_id,
  158|         "instrument": session.get("instrument", "UNKNOWN"),
  159|         "trades_analyzed": session.get("trades_analyzed", 0),
  160|         "model": groq_model,
  161|         "prompt_hash": session.get("prompt_hash", ""),
  162|         **parsed,
  163|     }
  164|     with open(_INSIGHTS_FILE, "a", encoding="utf-8") as f:
  165|         f.write(json.dumps(record) + "\n")

### scripts.groq_bridge.ingest_response:_print_action_items  (scripts/groq_bridge/ingest_response.py:264-310)
  264| def _print_action_items(parsed: dict, session: dict) -> None:
  265|     print("\n" + "=" * 60)
  266|     print("  GROQ ANALYSIS RESULTS")
  267|     print("=" * 60)
  268| 
  269|     top = parsed.get("top_engine_signal", {})
  270|     if top:
  271|         print(f"\nTOP SIGNAL: engine={top.get('engine','?')} "
  272|               f"regime={top.get('regime','?')} "
  273|               f"threshold={top.get('threshold','?')}")
  274|         print(f"  {top.get('rationale', '')}")
  275| 
  276|     fusion_min = parsed.get("recommended_fusion_min")
  277|     if fusion_min is not None:
  278|         print(f"\nRECOMMENDED fusion_min_score: {fusion_min:.3f}")
  279| 
  280|     bitnet = parsed.get("bitnet_disagreement_verdict", "")
  281|     if bitnet:
  282|         print(f"\nBITNET DISAGREEMENT verdict: {bitnet.upper()}")
  283| 
  284|     avoid = parsed.get("sessions_to_avoid", [])
  285|     if avoid:
  286|         print(f"\nFILTER OUT ({len(avoid)} regime/engine combos):")
  287|         for item in avoid:
  288|             print(f"  - regime={item.get('regime','?')} engine={item.get('engine','?')} "
  289|                   f"-> {item.get('reason','')}")
  290| 
  291|     changes = parsed.get("config_changes", [])
  292|     if changes:
  293|         print(f"\nCONFIG CHANGES ({len(changes)} recommended):")
  294|         for c in changes:
  295|             print(f"  - {c.get('param','?')}: {c.get('from','?')} -> {c.get('to','?')}")
  296|             if c.get("rationale"):
  297|                 print(f"    {c.get('rationale')}")
  298| 
  299|     trap = parsed.get("trap_pattern", {})
  300|     if trap and trap.get("description"):
  301|         print(f"\nTRAP PATTERN: {trap.get('description','')}")
  302|         print(f"  Filter rule: {trap.get('filter_rule','')}")
  303| 
  304|     print("\n" + "=" * 60)
  305| 
  306|     session_id = session.get("session_id", "")
  307|     if changes:
  308|         print(f"\nTo apply config changes, run:")
  309|         print(f"  python scripts/groq_bridge/ingest_response.py --session {session_id} --apply-config")
  310|     print()
TRIVIAL (omitted, <= 4 lines): _validate_response

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0339 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0339 (tier D) - root scripts.groq_bridge.prepare_retrospective:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _compute_trades_stats -> _build_trades_prompt [i] -> _format_trade_row -> _f -> _load_legacy_csv [i] -> _compute_legacy_stats [i] -> _build_legacy_prompt [i] -> _load_events_jsonl [i]
- Called from: scripts.groq_bridge.prepare_retrospective:main

CODE (only these functions are under review; STUBS are context only)
### scripts.groq_bridge.prepare_retrospective:_compute_trades_stats  (scripts/groq_bridge/prepare_retrospective.py:208-287)
  208| def _compute_trades_stats(rows: list[dict], summary: dict | None) -> dict[str, Any]:
  209|     wins   = [r for r in rows if r.get("_win")]
  210|     losses = [r for r in rows if not r.get("_win")]
  211| 
  212|     def _avg(subset, key):
  213|         vals = []
  214|         for r in subset:
  215|             try:
  216|                 vals.append(float(r.get(key, 0) or 0))
  217|             except (ValueError, TypeError):
  218|                 pass
  219|         return mean(vals) if vals else 0.0
  220| 
  221|     # Feature comparison: wins vs losses
  222|     feature_keys = [
  223|         "body_ratio", "disp_strength", "retest_depth",
  224|         "momentum_score", "risk_score", "volatility_ratio",
  225|         "atr", "rsi_14", "trend_bias", "trend_strength_z",
  226|     ]
  227|     feature_delta = {}
  228|     for k in feature_keys:
  229|         w = _avg(wins, k)
  230|         l = _avg(losses, k)
  231|         feature_delta[k] = {"wins": round(w, 4), "losses": round(l, 4),
  232|                              "delta": round(w - l, 4)}
  233| 
  234|     # Session distribution
  235|     session_wins   = Counter(_SESSION_MAP.get(str(r.get("session", "")), str(r.get("session", ""))) for r in wins)
  236|     session_losses = Counter(_SESSION_MAP.get(str(r.get("session", "")), str(r.get("session", ""))) for r in losses)
  237| 
  238|     # Direction split
  239|     dir_wins   = Counter(r.get("direction", "?") for r in wins)
  240|     dir_losses = Counter(r.get("direction", "?") for r in losses)
  241| 
  242|     # Exit reasons
  243|     exit_reasons = Counter(r.get("exit_reason", "?") for r in rows)
  244| 
  245|     # PnL stats
  246|     pnls = [r["_pnl"] for r in rows]
  247|     win_pnls  = [r["_pnl"] for r in wins]
  248|     loss_pnls = [r["_pnl"] for r in losses]
  249| 
  250|     # Duration
  251|     avg_duration_wins   = _avg(wins, "duration_candles")
  252|     avg_duration_losses = _avg(losses, "duration_candles")
  253| 
  254|     # Risk score correlation
  255|     risk_score_wins   = _avg(wins, "risk_score")
  256|     risk_score_losses = _avg(losses, "risk_score")
  257| 
  258|     # Top 5 wins and losses by absolute pnl
  259|     top_wins   = sorted(wins,   key=lambda r: r["_pnl"], reverse=True)[:5]
  260|     top_losses = sorted(losses, key=lambda r: r["_pnl"])[:5]
  261| 
  262|     return {
  263|         "mode": "trades",
  264|         "total": len(rows),
  265|         "wins": len(wins),
  266|         "losses": len(losses),
  267|         "win_rate": len(wins) / max(len(rows), 1),
  268|         "total_pnl": round(sum(pnls), 4),
  269|         "avg_win_rr": round(mean(win_pnls), 4) if win_pnls else 0.0,
  270|         "avg_loss_rr": round(mean(loss_pnls), 4) if loss_pnls else 0.0,
  271|         "expectancy": round(mean(pnls), 4) if pnls else 0.0,
  272|         "max_win": round(max(win_pnls), 4) if win_pnls else 0.0,
  273|         "max_loss": round(min(loss_pnls), 4) if loss_pnls else 0.0,
  274|         "feature_delta": feature_delta,
  275|         "session_wins": dict(session_wins.most_common()),
  276|         "session_losses": dict(session_losses.most_common()),
  277|         "dir_wins": dict(dir_wins),
  278|         "dir_losses": dict(dir_losses),
  279|         "exit_reasons": dict(exit_reasons.most_common()),
  280|         "avg_duration_wins": round(avg_duration_wins, 1),
  281|         "avg_duration_losses": round(avg_duration_losses, 1),
  282|         "risk_score_wins": round(risk_score_wins, 4),
  283|         "risk_score_losses": round(risk_score_losses, 4),
  284|         "top_wins": top_wins,
  285|         "top_losses": top_losses,
  286|         "summary": summary or {},
  287|     }

### scripts.groq_bridge.prepare_retrospective:_build_trades_prompt  (scripts/groq_bridge/prepare_retrospective.py:366-495)
  366| def _build_trades_prompt(stats: dict, instrument: str, source_label: str) -> str:
  367|     """Rich prompt built from EURUSD_trades.csv — uses actual PnL outcomes."""
  368|     s = stats
  369|     summary = s.get("summary", {})
  370| 
  371|     # Feature delta table
  372|     feat_lines = []
  373|     for feat, vals in s["feature_delta"].items():
  374|         direction = "WINS higher" if vals["delta"] > 0.01 else ("LOSSES higher" if vals["delta"] < -0.01 else "similar")
  375|         feat_lines.append(
  376|             f"  {feat:<22} wins={vals['wins']:.4f}  losses={vals['losses']:.4f}  "
  377|             f"delta={vals['delta']:+.4f}  ({direction})"
  378|         )
  379|     feature_table = "\n".join(feat_lines)
  380| 
  381|     # Session breakdown
  382|     session_str = (
  383|         f"  Wins by session:   {s['session_wins']}\n"
  384|         f"  Losses by session: {s['session_losses']}"
  385|     )
  386| 
  387|     # Direction breakdown
  388|     dir_str = (
  389|         f"  Wins:   {s['dir_wins']}\n"
  390|         f"  Losses: {s['dir_losses']}"
  391|     )
  392| 
  393|     # Top trades
  394|     top_wins_str   = "\n".join(_format_trade_row(r) for r in s["top_wins"])   or "  None"
  395|     top_losses_str = "\n".join(_format_trade_row(r) for r in s["top_losses"]) or "  None"
  396| 
  397|     # Summary metrics from summary.json if available
  398|     agg_block = ""
  399|     if summary:
  400|         agg_block = f"""
  401| ===== AGGREGATE METRICS (from summary.json) =====
  402|   Total candles processed : {summary.get('total_candles', 'N/A'):,}
  403|   Total setups evaluated  : {summary.get('total_setups', 'N/A')}
  404|   Approval rate           : {summary.get('approval_rate', 0):.1%}
  405|   Max drawdown            : {summary.get('max_drawdown_pct', 0):.1%}
  406|   Max win streak          : {summary.get('max_win_streak', 'N/A')}
  407|   Max loss streak         : {summary.get('max_loss_streak', 'N/A')}
  408|   TP1 hits / TP2 hits     : {summary.get('tp1_hits', 'N/A')} / {summary.get('tp2_hits', 'N/A')}
  409|   Rejection reasons       : {summary.get('rejection_reasons', {})}
  410|   State distribution      : {summary.get('state_distribution', {})}"""
  411| 
  412|     prompt = f"""You are an expert quantitative trading analyst specializing in CRT (Change of Range Theory) strategies. Analyze these backtest trade results to find actionable config improvements for higher ROI.
  413| 
  414| ===== RUN SUMMARY =====
  415| Instrument  : {instrument}
  416| Source      : {source_label}
  417| Total trades: {s['total']}  (Wins: {s['wins']}  Losses: {s['losses']})
  418| Win rate    : {s['win_rate']:.1%}
  419| Expectancy  : {s['expectancy']:+.4f}R per trade
  420| Total PnL   : {s['total_pnl']:+.4f}R
  421| Avg win     : {s['avg_win_rr']:+.4f}R    Max win: {s['max_win']:+.4f}R
  422| Avg loss    : {s['avg_loss_rr']:+.4f}R   Max loss: {s['max_loss']:+.4f}R
  423| {agg_block}
  424| 
  425| ===== EXIT REASON ANALYSIS =====
  426| {s['exit_reasons']}
  427| NOTE: If all exits are RESET_CLOSE, trades are being force-closed by gap resets
  428| before reaching TP/SL. This is a major signal quality issue to investigate.
  429| 
  430| ===== DIRECTION SPLIT =====
  431| {dir_str}
  432| 
  433| ===== SESSION SPLIT =====
  434| {session_str}
  435| 
  436| ===== FEATURE COMPARISON: WINS vs LOSSES =====
  437| (Positive delta = feature is higher in winning trades)
  438| {feature_table}
  439| 
  440| ===== RISK SCORE (LLM confidence) =====
  441|   Avg risk_score in WINS  : {s['risk_score_wins']:.4f}
  442|   Avg risk_score in LOSSES: {s['risk_score_losses']:.4f}
  443|   Interpretation: Higher risk_score = LLM was more confident. Is the LLM predictive?
  444| 
  445| ===== TRADE DURATION =====
  446|   Avg candles in WINS  : {s['avg_duration_wins']}
  447|   Avg candles in LOSSES: {s['avg_duration_losses']}
  448| 
  449| ===== TOP 5 WINNING TRADES =====
  450| {top_wins_str}
  451| 
  452| ===== TOP 5 LOSING TRADES =====
  453| {top_losses_str}
  454| 
  455| ===== YOUR ANALYSIS TASK =====
  456| Based on this data, provide expert analysis:
  457| 
  458| 1. FEATURE THRESHOLDS: Which feature(s) best separate wins from losses?
  459|    Give a specific filter rule (e.g. "only trade when body_ratio > 0.35 AND disp_strength > 0.5").
  460| 
  461| 2. SESSION FILTER: Which session(s) should be avoided or prioritized?
  462| 
  463| 3. DIRECTION BIAS: Should we filter by direction given the split above?
  464| 
  465| 4. EXIT ISSUE: If all exits are RESET_CLOSE, the strategy never reaches TP.
  466|    What parameter changes would allow trades to survive to TP1/TP2?
  467| 
  468| 5. RISK SCORE: Is the LLM risk_score predictive (higher in wins)? Should we
  469|    raise the minimum risk_score threshold?
  470| 
  471| 6. CONFIG CHANGES: Give exactly 3 concrete parameter changes with expected impact.
  472|    Use the actual parameter names from the CRT system:
  473|    retest_depth_max, body_ratio_min, expansion_atr_min_distance,
  474|    atr_multiplier_min, retest_atr_depth_fraction, or any session/risk params.
  475| 
  476| 7. TRAP PATTERN: What is the most common losing trade setup? How to filter it?
  477| 
  478| Respond ONLY in valid JSON:
  479| {{
  480|   "top_engine_signal": {{"engine": "crt", "regime": "<str>", "threshold": <float>, "rationale": "<str>"}},
  481|   "sessions_to_avoid": [{{"regime": "<str>", "engine": "<str>", "reason": "<str>"}}],
  482|   "recommended_fusion_min": <float>,
  483|   "bitnet_disagreement_verdict": "<risky|acceptable|investigate>",
  484|   "config_changes": [
  485|     {{"param": "<exact_param_name>", "from": <current_value>, "to": <recommended_value>, "rationale": "<str>"}},
  486|     {{"param": "<exact_param_name>", "from": <current_value>, "to": <recommended_value>, "rationale": "<str>"}},
  487|     {{"param": "<exact_param_name>", "from": <current_value>, "to": <recommended_value>, "rationale": "<str>"}}
  488|   ],
  489|   "trap_pattern": {{"description": "<str>", "filter_rule": "<str>"}},
  490|   "feature_filter_rule": "<e.g. body_ratio > 0.35 AND disp_strength > 0.5>",
  491|   "session_recommendation": "<e.g. trade only LONDON, avoid NEW_YORK>",
  492|   "exit_issue_fix": "<str explaining what to change to reach TP>"
  493| }}"""
  494| 
  495|     return prompt

### scripts.groq_bridge.prepare_retrospective:_format_trade_row  (scripts/groq_bridge/prepare_retrospective.py:290-300)
  290| def _format_trade_row(r: dict) -> str:
  291|     session = _SESSION_MAP.get(str(r.get("session", "")), str(r.get("session", "")))
  292|     return (
  293|         f"  {r.get('trade_id','?')} {r.get('direction','?')} "
  294|         f"pnl={_f(r,'pnl_rr_net',3)}R  "
  295|         f"session={session}  "
  296|         f"body={_f(r,'body_ratio',3)}  disp={_f(r,'disp_strength',3)}  "
  297|         f"retest={_f(r,'retest_depth',3)}  momentum={_f(r,'momentum_score',3)}  "
  298|         f"risk_score={_f(r,'risk_score',4)}  "
  299|         f"exit={r.get('exit_reason','?')}  dur={r.get('duration_candles','?')}c"
  300|     )

### scripts.groq_bridge.prepare_retrospective:_f  (scripts/groq_bridge/prepare_retrospective.py:200-205)
  200| def _f(row: dict, key: str, decimals: int = 3) -> str:
  201|     """Format a float field safely."""
  202|     try:
  203|         return f"{float(row.get(key, 0) or 0):.{decimals}f}"
  204|     except (ValueError, TypeError):
  205|         return "?"

### scripts.groq_bridge.prepare_retrospective:_load_legacy_csv  (scripts/groq_bridge/prepare_retrospective.py:164-172)
  164| def _load_legacy_csv(path: Path, last_n: int) -> list[dict]:
  165|     """Load legacy results.csv (signal log, no PnL outcomes)."""
  166|     rows = []
  167|     with open(path, newline="", encoding="utf-8") as f:
  168|         for row in csv.DictReader(f):
  169|             if row.get("reason") == "data_integrity_failed":
  170|                 continue
  171|             rows.append(row)
  172|     return rows[-last_n:]

### scripts.groq_bridge.prepare_retrospective:_compute_legacy_stats  (scripts/groq_bridge/prepare_retrospective.py:307-359)
  307| def _compute_legacy_stats(rows: list[dict]) -> dict[str, Any]:
  308|     """Stats for the old results.csv signal log (no PnL data)."""
  309|     decision_values: Counter = Counter(r.get("decision", "") for r in rows)
  310|     has_accepts = decision_values.get("ACCEPT", 0) > 0
  311| 
  312|     if has_accepts:
  313|         high_quality = [r for r in rows if r.get("decision") == "ACCEPT"]
  314|         low_quality  = [r for r in rows if r.get("decision") != "ACCEPT"]
  315|         hq_label, lq_label = "ACCEPT", "REJECT"
  316|     else:
  317|         high_quality = [r for r in rows if r.get("decision") == "REJECT"]
  318|         low_quality  = [r for r in rows if r.get("decision") == "BITNET_REJECT"]
  319|         hq_label, lq_label = "REJECT", "BITNET_REJECT"
  320| 
  321|     def _scores(subset):
  322|         out = []
  323|         for r in subset:
  324|             try:
  325|                 s = float(r.get("score") or 0)
  326|                 if s > 0:
  327|                     out.append(s)
  328|             except (ValueError, TypeError):
  329|                 pass
  330|         return out
  331| 
  332|     scores_hq  = _scores(high_quality)
  333|     scores_lq  = _scores(low_quality)
  334|     scores_all = _scores(rows)
  335| 
  336|     return {
  337|         "mode": "legacy",
  338|         "total": len(rows),
  339|         "has_accepts": has_accepts,
  340|         "hq_label": hq_label,
  341|         "lq_label": lq_label,
  342|         "accepts": len(high_quality),
  343|         "rejects": len(low_quality),
  344|         "accept_rate": len(high_quality) / max(len(rows), 1),
  345|         "decision_counts": dict(decision_values.most_common()),
  346|         "avg_score_all": mean(scores_all) if scores_all else 0.0,
  347|         "avg_score_accept": mean(scores_hq) if scores_hq else 0.0,
  348|         "avg_score_reject": mean(scores_lq) if scores_lq else 0.0,
  349|         "std_score_accept": stdev(scores_hq) if len(scores_hq) > 1 else 0.0,
  350|         "top_regimes": Counter(r.get("regime", "") for r in high_quality if r.get("regime")).most_common(5),
  351|         "top_engines": Counter(r.get("selected_engine", "") for r in high_quality if r.get("selected_engine")).most_common(5),
  352|         "reject_reasons": Counter(r.get("reason", "") for r in rows if r.get("reason")).most_common(8),
  353|         "accept_buckets": Counter(r.get("confidence_bucket", "") for r in high_quality).most_common(5),
  354|         "reject_buckets": Counter(r.get("confidence_bucket", "") for r in low_quality).most_common(5),
  355|         "bitnet_agree": sum(1 for r in high_quality if r.get("bitnet_decision") == "ACCEPT"),
  356|         "bitnet_disagree": sum(1 for r in high_quality if r.get("bitnet_decision") == "REJECT"),
  357|         "sample_accepts": high_quality[:5],
  358|         "sample_rejects": low_quality[:5],
  359|     }

### scripts.groq_bridge.prepare_retrospective:_build_legacy_prompt  (scripts/groq_bridge/prepare_retrospective.py:498-548)
  498| def _build_legacy_prompt(stats: dict, instrument: str, source_label: str) -> str:
  499|     """Prompt for legacy results.csv (no PnL outcomes)."""
  500|     s = stats
  501|     hq, lq = s["hq_label"], s["lq_label"]
  502| 
  503|     decision_dist_str = "  " + ", ".join(f"{k}={v}" for k, v in s["decision_counts"].items())
  504|     reject_reasons_str = "\n".join(f"  - {r}: {c}" for r, c in s["reject_reasons"]) or "  None"
  505| 
  506|     if s["has_accepts"]:
  507|         focus = (
  508|             "1. Which regime + engine combination has the highest execution rate?\n"
  509|             "2. What fusion score minimum cuts losers without removing good setups?\n"
  510|             "3. Give 3 concrete config parameter changes with ROI rationale.\n"
  511|             "4. Identify any trap pattern that looks valid but fails consistently."
  512|         )
  513|     else:
  514|         focus = (
  515|             "1. Why is the system rejecting 100% of signals? Which gate is the bottleneck?\n"
  516|             "2. What threshold tweak would allow quality setups through?\n"
  517|             "3. Give 3 concrete config parameter changes to unlock quality trades.\n"
  518|             "4. Is the BitNet zone gate miscalibrated?"
  519|         )
  520| 
  521|     return f"""You are a quantitative trading analyst. Analyze these signal decisions.
  522| 
  523| NOTE: This is a signal log without PnL outcomes. For richer analysis, use
  524| EURUSD_trades.csv from the results/<run_folder>/ directory instead.
  525| 
  526| ===== DATA SOURCE =====
  527| Instrument: {instrument} | Source: {source_label}
  528| Total signals: {s['total']}
  529| {decision_dist_str}
  530| 
  531| ===== REJECTION REASONS =====
  532| {reject_reasons_str}
  533| 
  534| ===== YOUR ANALYSIS =====
  535| {focus}
  536| 
  537| Respond ONLY in valid JSON:
  538| {{
  539|   "top_engine_signal": {{"engine": "<str>", "regime": "<str>", "threshold": <float>, "rationale": "<str>"}},
  540|   "sessions_to_avoid": [{{"regime": "<str>", "engine": "<str>", "reason": "<str>"}}],
  541|   "recommended_fusion_min": <float>,
  542|   "bitnet_disagreement_verdict": "<risky|acceptable|investigate>",
  543|   "config_changes": [{{"param": "<str>", "from": <value>, "to": <value>, "rationale": "<str>"}}],
  544|   "trap_pattern": {{"description": "<str>", "filter_rule": "<str>"}},
  545|   "feature_filter_rule": "<str>",
  546|   "session_recommendation": "<str>",
  547|   "exit_issue_fix": "<str>"
  548| }}"""

### scripts.groq_bridge.prepare_retrospective:_load_events_jsonl  (scripts/groq_bridge/prepare_retrospective.py:175-187)
  175| def _load_events_jsonl(path: Path, last_n: int) -> list[dict]:
  176|     """Load EURUSD_events.jsonl — large file, sample only."""
  177|     rows = []
  178|     with open(path, encoding="utf-8") as f:
  179|         for line in f:
  180|             line = line.strip()
  181|             if not line:
  182|                 continue
  183|             try:
  184|                 rows.append(json.loads(line))
  185|             except json.JSONDecodeError:
  186|                 continue
  187|     return rows[-last_n:]

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_avg, mean

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0340 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0340 (tier D) - root scripts.groq_bridge.prepare_retrospective:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _update_trace_index
- Called from: scripts.groq_bridge.prepare_retrospective:main

CODE (only these functions are under review; STUBS are context only)
### scripts.groq_bridge.prepare_retrospective:_update_trace_index  (scripts/groq_bridge/prepare_retrospective.py:588-608)
  588| def _update_trace_index(session_id: str, instrument: str, n_trades: int, stats: dict) -> None:
  589|     header = (
  590|         "| Session ID | Date | Instrument | Trades | Win Rate | Expectancy | Status |\n"
  591|         "|-----------|------|-----------|--------|----------|-----------|--------|\n"
  592|     )
  593|     win_rate   = stats.get("win_rate", stats.get("accept_rate", 0.0))
  594|     expectancy = stats.get("expectancy", 0.0)
  595|     date_str   = datetime.now(timezone.utc).strftime("%Y-%m-%d")
  596|     new_row = (
  597|         f"| {session_id} | {date_str} | {instrument} | {n_trades} "
  598|         f"| {win_rate:.1%} | {expectancy:+.4f}R | PENDING |\n"
  599|     )
  600|     _LOGS_BRIDGE.mkdir(parents=True, exist_ok=True)
  601|     if _TRACE_INDEX.exists():
  602|         content = _TRACE_INDEX.read_text(encoding="utf-8")
  603|         _TRACE_INDEX.write_text(content + new_row, encoding="utf-8")
  604|     else:
  605|         _TRACE_INDEX.write_text(
  606|             "# Groq Bridge Session Trace Index\n\n" + header + new_row,
  607|             encoding="utf-8",
  608|         )

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0359 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0359 (tier D) - root scripts.misc.bitnet_ternary_inference:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> binarize -> normalize -> clean -> forward
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.misc.bitnet_ternary_inference:main  (scripts/misc/bitnet_ternary_inference.py:30-37)
   30| def main():
   31|     data = json.load(open("test_vectors.json"))
   32|     model = json.load(open("model.json"))
   33|     out = []
   34|     for r in data:
   35|         x = binarize(normalize(r))
   36|         out.append(forward(x, model))
   37|     json.dump(out, open("python_outputs.json", "w"), indent=2)

### scripts.misc.bitnet_ternary_inference:forward  (scripts/misc/bitnet_ternary_inference.py:21-28)
   21| def forward(x, model):
   22|     layers_out = []
   23|     for w, b, s in zip(model["weights"], model["bias"], model["scales"]):
   24|         w = np.array(w, dtype=np.float32)
   25|         b = np.array(b, dtype=np.float32)
   26|         x = np.dot(w, x) * s + b
   27|         layers_out.append(x.tolist())
   28|     return {"layer1": layers_out[0], "layer2": layers_out[1], "final": layers_out[-1][0]}
TRIVIAL (omitted, <= 4 lines): binarize, normalize, clean

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0360 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0360 (tier D) - root scripts.misc.build_zone_registry_from_trades:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _collect_csvs -> _infer_instrument -> _adapt_trades_df
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.misc.build_zone_registry_from_trades:main  (scripts/misc/build_zone_registry_from_trades.py:56-86)
   56| def main():
   57|     ap = argparse.ArgumentParser(description="Regenerate BitNet zones from trades CSVs")
   58|     ap.add_argument("--csv", help="Path to a single *_trades.csv")
   59|     ap.add_argument("--dir", help="Directory to scan for *_trades.csv (recursive)")
   60|     ap.add_argument("--glob", help="Glob pattern for trades CSVs")
   61|     ap.add_argument("--output-root", default="models/bitnet",
   62|                     help="Base output dir for per-instrument registries")
   63|     ap.add_argument("--global-registry", action="store_true",
   64|                     help="Write to models/zone_registry.json (single global file)")
   65|     args = ap.parse_args()
   66| 
   67|     paths = _collect_csvs(args)
   68|     if not paths:
   69|         raise SystemExit("No trades CSV found. Use --csv or --dir.")
   70| 
   71|     for trade_csv in paths:
   72|         inst = _infer_instrument(trade_csv).upper()
   73|         print("Using:", trade_csv)
   74|         df = pd.read_csv(trade_csv)
   75|         df = _adapt_trades_df(df)
   76|         trades = df.to_dict("records")
   77| 
   78|         if args.global_registry:
   79|             out_dir = "models"
   80|             print(f"Output: {os.path.join(out_dir, 'zone_registry.json')}")
   81|         else:
   82|             out_dir = os.path.join(args.output_root, inst)
   83|             print(f"Output: {os.path.join(out_dir, 'zone_registry.json')}")
   84| 
   85|         res = run_bitnet_search(trades, output_dir=out_dir)
   86|         print(res)

### scripts.misc.build_zone_registry_from_trades:_collect_csvs  (scripts/misc/build_zone_registry_from_trades.py:44-54)
   44| def _collect_csvs(args):
   45|     if args.csv:
   46|         return [args.csv]
   47|     if args.dir:
   48|         return glob.glob(os.path.join(args.dir, "**", "*_trades.csv"), recursive=True)
   49|     if args.glob:
   50|         return glob.glob(args.glob, recursive=True)
   51|     # fallback: newest trades csv under results/
   52|     paths = glob.glob("results/**/*trades*.csv", recursive=True)
   53|     paths = sorted(paths, key=lambda p: os.path.getmtime(p), reverse=True)
   54|     return paths[:1]

### scripts.misc.build_zone_registry_from_trades:_adapt_trades_df  (scripts/misc/build_zone_registry_from_trades.py:6-35)
    6| def _adapt_trades_df(df: pd.DataFrame) -> pd.DataFrame:
    7|     """
    8|     Normalize/bridge CSV schema to what rr_dataset_builder expects.
    9| 
   10|     Required by rr_dataset_builder:
   11|       - rr_achieved (float)  -> use pnl_rr_net / pnl_rr_raw
   12|       - outcome (str/int)    -> derive from rr_achieved
   13|       - entry_time (str/dt)  -> use opened_at if present (for hour features)
   14|     """
   15|     df_out = df.copy()
   16| 
   17|     # rr_achieved mapping
   18|     if "rr_achieved" not in df_out.columns:
   19|         if "pnl_rr_net" in df_out.columns:
   20|             df_out["rr_achieved"] = df_out["pnl_rr_net"]
   21|         elif "pnl_rr_raw" in df_out.columns:
   22|             df_out["rr_achieved"] = df_out["pnl_rr_raw"]
   23|         else:
   24|             df_out["rr_achieved"] = 0.0
   25| 
   26|     # outcome mapping (string) if missing
   27|     if "outcome" not in df_out.columns:
   28|         rr = df_out["rr_achieved"].fillna(0.0)
   29|         df_out["outcome"] = rr.apply(lambda v: "win" if float(v) > 0 else "loss")
   30| 
   31|     # entry_time mapping for hour extraction
   32|     if "entry_time" not in df_out.columns and "opened_at" in df_out.columns:
   33|         df_out["entry_time"] = df_out["opened_at"]
   34| 
   35|     return df_out
TRIVIAL (omitted, <= 4 lines): _infer_instrument

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.

