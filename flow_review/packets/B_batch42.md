
============================== PACKET B-0359 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0359 (tier B) - root research.sujan_manipulation.bulk_proxy:_TopNProxySelector.__init__
- Intended behaviour (spec):
  [research.sujan_manipulation.bulk_proxy] (authority: src/research/sujan_manipulation/bulk_proxy.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SEM-034 — the bulk-candle proxy. APPROVED by the human bridge, UNVALIDATED.
  - WHAT THIS IS ------------ UNK-007 (`UNKNOWN_FOUNDING__SUJAN_BULK_CANDLE`) asks which candle counts as the "parent bulk candle" SEM-033 monitors. The recorded evidence is four statements and no threshold:
  - visually dominant / often large-bodied / may also be wick-dominant / no approved percentage threshold exists
  - This module does NOT answer that question. It is a **mechanical proxy** the human bridge approved on 2026-08-29 (drift log Record 6) to produce a SHORTLIST for visual confirmation. Its status is `UNVALIDATED`: no agreement check against a hand-labelled set exists yet, because this build is what finally produces that set.
  - The identity charter permits a proxy only when it is (1) bridge-approved, (2) recorded, and (3) still linked to the original. All three hold: the approval is in Record 6, the node is SEM-034, and UNK-007 stays OPEN pointing at it.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _TopNProxySelector.__init__ -> _TopNProxySelector.n [i] -> _TopNProxySelector.ranking [i] -> _TopNProxySelector.source [i] -> _TopNProxySelector.select [i] -> _TopNProxySelector.rank -> TopNRangeSelector._magnitude [i] -> TopNBodySelector._magnitude [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.bulk_proxy:_TopNProxySelector.__init__  (src/research/sujan_manipulation/bulk_proxy.py:82-87)
   82|     def __init__(self, n: int) -> None:
   83|         if not isinstance(n, int) or isinstance(n, bool):
   84|             raise TypeError(f"n must be an int, got {type(n).__name__}")
   85|         if n < 1:
   86|             raise ValueError(f"n must be >= 1, got {n}")
   87|         self._n = n

### research.sujan_manipulation.bulk_proxy:_TopNProxySelector.rank  (src/research/sujan_manipulation/bulk_proxy.py:101-124)
  101|     def rank(self, bars: Sequence[Bar]) -> tuple[RankedCandidate, ...]:
  102|         """Shortlist in RANK order (largest first).
  103| 
  104|         Ties break by ascending bar index, explicitly — leaving it to sort stability would
  105|         make the output depend on the input order rather than on the data.
  106|         """
  107|         if not bars:
  108|             raise ValueError("no bars supplied to the bulk-candle proxy")
  109|         ordered = sorted(bars, key=lambda b: (-self._magnitude(b), b.index))
  110|         return tuple(
  111|             RankedCandidate(
  112|                 parent=ParentBulkCandle(
  113|                     timestamp=bar.timestamp,
  114|                     high=bar.high,
  115|                     low=bar.low,
  116|                     index=bar.index,
  117|                     source=self.source,
  118|                 ),
  119|                 rank=i + 1,
  120|                 magnitude=self._magnitude(bar),
  121|                 ranking=self._ranking,
  122|             )
  123|             for i, bar in enumerate(ordered[: self._n])
  124|         )
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
TRIVIAL (omitted, <= 4 lines): _TopNProxySelector.n, _TopNProxySelector.ranking, _TopNProxySelector.source, _TopNProxySelector.select, TopNRangeSelector._magnitude, TopNBodySelector._magnitude

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?._magnitude[2], research.sujan_manipulation.parent.ParentBulkCandle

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


============================== PACKET B-0360 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0360 (tier B) - root research.sujan_manipulation.parent:ParentRange.__post_init__
- Intended behaviour (spec):
  [research.sujan_manipulation.parent] (authority: src/research/sujan_manipulation/parent.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - The FOUNDING layer for SEM-033 — still incomplete, now with an approved proxy.
  - BULK_CANDLE_SELECTOR = APPROVED_PROXY_UNVALIDATED ------------------------------------------------- A "parent bulk candle" is, on current evidence, a VISUAL CONCEPT: a visually dominant candle that defines a range. The evidence says it is *often* large-bodied and *may* be wick-dominant, and **no approved percentage threshold exists**.
  - Until 2026-08-29 this package shipped NO selector at all and the constant read ``UNRESOLVED``. The human bridge then approved a **mechanical proxy** (drift log Record 6): top-N over the whole corpus by ``candle_range`` and, separately, by ``body_size``. That proxy is SEM-034 and its status is ``UNVALIDATED`` — it has never been agreement-checked against a hand-labelled set, so it shortlists for confirmation and does not define the concept. **UNK-007 stays OPEN.**
  - The charter permits a proxy only when it is bridge-approved, recorded, and still linked to the original; all three hold. What is still forbidden is a SECOND selector appearing here without its own recorded freeze.
  - Two conforming implementations therefore ship:
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentRange.__post_init__ -> ParentSelector.select [i] -> ExplicitTimestampSelector.timestamps [i] -> ExplicitTimestampSelector.source [i] -> ExplicitTimestampSelector.select [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.parent:ExplicitTimestampSelector.select  (src/research/sujan_manipulation/parent.py:147-166)
  147|     def select(self, bars: Sequence[Bar]) -> tuple[ParentBulkCandle, ...]:
  148|         by_ts = {bar.timestamp: bar for bar in bars}
  149|         missing = [ts for ts in self._timestamps if ts not in by_ts]
  150|         if missing:
  151|             shown = ", ".join(ts.isoformat(sep=" ") for ts in missing[:5])
  152|             raise ValueError(
  153|                 f"{len(missing)} supplied parent timestamp(s) match no bar in the corpus: {shown}"
  154|                 " — no nearest-bar fallback exists; supply timestamps that match the corpus grid"
  155|             )
  156|         chosen = [by_ts[ts] for ts in self._timestamps]
  157|         return tuple(
  158|             ParentBulkCandle(
  159|                 timestamp=bar.timestamp,
  160|                 high=bar.high,
  161|                 low=bar.low,
  162|                 index=bar.index,
  163|                 source=self._source,
  164|             )
  165|             for bar in sorted(chosen, key=lambda b: b.index)
  166|         )
TRIVIAL (omitted, <= 4 lines): ParentRange.__post_init__, ParentSelector.select, ExplicitTimestampSelector.timestamps, ExplicitTimestampSelector.source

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


============================== PACKET B-0361 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0361 (tier B) - root research.sujan_manipulation.parquet_check:CrossCheckResult.as_dict
- Intended behaviour (spec):
  [research.sujan_manipulation.parquet_check] (authority: src/research/sujan_manipulation/parquet_check.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Cross-check the proxy's CSV-derived magnitudes against the Parquet projection.
  - WHY THIS EXISTS --------------- The bulk-candle proxy ranks over `data/mt5/XAUUSD_M15.csv` — the tracked, complete, label-free corpus. The Parquet layer independently carries the SAME two quantities as precomputed columns (`features.candle_range` = FM-002, `features.body_size` = FM-001, both recorded MATCH_EXACT against `candle_math`). Comparing them turns "the two agree" from an assumption into a measurement.
  - Parquet is the CHECK, not the source. Three reasons it is not the source:
  - 1. `data/mt5/XAUUSD_M15.csv` has NO Parquet twin — nothing exists under `data/` at all. The XAUUSD projections live under `logs/` and `results/`, both gitignored, and the Sujan measurement contract forbids citing evidence inside a gitignored tree. 2. Grain differs: one row per (bar x direction), 47,166 timestamps x 2 sides, which is ~109 bars SHORT of the CSV's 47,275 (78-bar feature warmup plus edge trim). 3. `clean_labels` carries `y_R_net` / `y_tp1` / `y_mfe_r` in the same table. Selecting the founding from a label-bearing ledger puts forward outcomes in the read path.
  - FAIL CLOSED ----------- `parquet_store.iter_records` silently degrades to reading the JSONL source when pyarrow is missing — and pyarrow is installed only in the project venvs, not the bare `python` on PATH. A silent degrade here would make a SKIPPED check indistinguishable from a PASSED one: the F-079 / F-083 / F-085 failure class. So this module refuses to run without pyarrow rather than quietly reading a 299 MB JSONL and reporting success.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CrossCheckResult.as_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.parquet_check:CrossCheckResult.as_dict  (src/research/sujan_manipulation/parquet_check.py:72-89)
   72|     def as_dict(self) -> dict[str, Any]:
   73|         return {
   74|             "status": self.status,
   75|             "source_path": self.source_path,
   76|             "projection_status": self.projection_status,
   77|             "csv_bars": self.csv_bars,
   78|             "parquet_rows_read": self.parquet_rows_read,
   79|             "compared": self.compared,
   80|             "csv_only": self.csv_only,
   81|             "parquet_only": self.parquet_only,
   82|             "mismatch_count": len(self.mismatches),
   83|             "mismatches": list(self.mismatches[:20]),
   84|             "tolerance": _TOL,
   85|             "note": (
   86|                 "Parquet is a CHECK, not the source. csv_only is EXPECTED (~109: 78-bar "
   87|                 "feature warmup plus edge trim) and is not a failure."
   88|             ),
   89|         }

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


============================== PACKET B-0362 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0362 (tier B) - root research.sujan_manipulation.__main__:_candidates
- Intended behaviour (spec):
  [research.sujan_manipulation.driver] (authority: src/research/sujan_manipulation/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SUJAN_MANIPULATION_RESEARCH_PHASE_1 run driver (SEM-033). Research only.
  - Loads a corpus, resolves EXTERNALLY-SUPPLIED parent bulk candles, streams bars through the Phase-1 state machine, and writes the alert stream plus a manifest recording exactly what was measured and what was not.
  - NOT IN THIS FILE, BY SPECIFICATION ---------------------------------- No entry, no stop, no target, no ``forward_walk``, no cost model, no controls, no split, no expectancy, no measurement contract. Phase 1 emits an alert and stops. The alert COUNT is an observation, never a result: nothing here derives a rate, a quality, or an economic reading from it.
  - ``runtime.backtest_v2`` is deliberately not used for loading — the CSV parse is local, matching the isolation idiom every ``src/research/`` program uses.
  [research.sujan_manipulation.label_page] (authority: src/research/sujan_manipulation/label_page.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Render the bulk-candle confirmation page — a CURATION TOOL, not a measurement instrument.
  - The SEM-034 proxy produces a shortlist; this page lets the human bridge look at each candidate on a chart and say whether it is actually a parent bulk candle. That confirmation is the only thing that turns a candidate into a parent, and it is also the hand-labelled set UNK-007's `resolution_metric` asks for in order to ever validate the proxy.
  - DELIBERATELY NOT BLINDED. `scripts/analysis/blind_label_sample.py` is the visual precedent for this page (its SVG candle renderer and frozen-question pattern), but it is a measurement instrument and hides timestamps to protect an inference. This page is the opposite: the bridge needs the timestamps, because the output IS a parents file. Saying so on the page prevents anyone later mistaking a curated list for a blind label set.
  - That module is also NOT imported: it transitively pulls in `features.feature_pipeline`, which is on this package's forbidden-import list. The renderer below is stdlib-only.
  [research.sujan_manipulation.parquet_check] (authority: src/research/sujan_manipulation/parquet_check.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Cross-check the proxy's CSV-derived magnitudes against the Parquet projection.
  - WHY THIS EXISTS --------------- The bulk-candle proxy ranks over `data/mt5/XAUUSD_M15.csv` — the tracked, complete, label-free corpus. The Parquet layer independently carries the SAME two quantities as precomputed columns (`features.candle_range` = FM-002, `features.body_size` = FM-001, both recorded MATCH_EXACT against `candle_math`). Comparing them turns "the two agree" from an assumption into a measurement.
  - Parquet is the CHECK, not the source. Three reasons it is not the source:
  - 1. `data/mt5/XAUUSD_M15.csv` has NO Parquet twin — nothing exists under `data/` at all. The XAUUSD projections live under `logs/` and `results/`, both gitignored, and the Sujan measurement contract forbids citing evidence inside a gitignored tree. 2. Grain differs: one row per (bar x direction), 47,166 timestamps x 2 sides, which is ~109 bars SHORT of the CSV's 47,275 (78-bar feature warmup plus edge trim). 3. `clean_labels` carries `y_R_net` / `y_tp1` / `y_mfe_r` in the same table. Selecting the founding from a label-bearing ledger puts forward outcomes in the read path.
  - FAIL CLOSED ----------- `parquet_store.iter_records` silently degrades to reading the JSONL source when pyarrow is missing — and pyarrow is installed only in the project venvs, not the bare `python` on PATH. A silent degrade here would make a SKIPPED check indistinguishable from a PASSED one: the F-079 / F-083 / F-085 failure class. So this module refuses to run without pyarrow rather than quietly reading a 299 MB JSONL and reporting success.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _parse_ts -> _temporal_coverage [i] -> _candidate_record [i] -> write_candidates [i] -> render -> _render_candles_svg -> _window -> confirmed_parents_template
- Called from: research.sujan_manipulation.__main__:_candidates, research.sujan_manipulation.driver:run_candidates, research.sujan_manipulation.parquet_check:_projection_rows
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.parquet_check:_parse_ts  (src/research/sujan_manipulation/parquet_check.py:92-101)
   92| def _parse_ts(raw: Any) -> datetime | None:
   93|     if isinstance(raw, datetime):
   94|         return raw
   95|     if not raw:
   96|         return None
   97|     s = str(raw).strip().replace("T", " ")
   98|     try:
   99|         return datetime.fromisoformat(s[:19])
  100|     except ValueError:
  101|         return None

### research.sujan_manipulation.driver:_temporal_coverage  (src/research/sujan_manipulation/driver.py:244-273)
  244| def _temporal_coverage(
  245|     bars: Sequence[Bar], ranked: dict[str, Sequence[RankedCandidate]]
  246| ) -> dict[str, Any]:
  247|     """Where the shortlist actually falls in time.
  248| 
  249|     Recorded because "top-N over the whole corpus" has a known and unavoidable property:
  250|     it concentrates on the most volatile stretches, so quiet months can contribute NOTHING.
  251|     That is the rule behaving as specified, not a defect — but a reader must not mistake a
  252|     shortlist for a survey of the corpus. Measured here so the artifact says it out loud.
  253|     """
  254|     corpus_months = sorted({bar.timestamp.strftime("%Y-%m") for bar in bars})
  255|     out: dict[str, Any] = {
  256|         "corpus_months": len(corpus_months),
  257|         "note": (
  258|             "Top-N over the whole corpus concentrates on high-volatility periods by "
  259|             "construction. Months with zero candidates are NOT evidence that they contain "
  260|             "no bulk candles."
  261|         ),
  262|     }
  263|     for ranking, cands in ranked.items():
  264|         hit: dict[str, int] = {}
  265|         for c in cands:
  266|             key = c.parent.timestamp.strftime("%Y-%m")
  267|             hit[key] = hit.get(key, 0) + 1
  268|         out[ranking] = {
  269|             "months_represented": len(hit),
  270|             "months_empty": len(corpus_months) - len(hit),
  271|             "by_month": dict(sorted(hit.items())),
  272|         }
  273|     return out

### research.sujan_manipulation.driver:_candidate_record  (src/research/sujan_manipulation/driver.py:228-241)
  228| def _candidate_record(c: RankedCandidate) -> dict[str, Any]:
  229|     return {
  230|         "timestamp": c.parent.timestamp.isoformat(sep=" "),
  231|         "bar_index": c.parent.index,
  232|         "rank": c.rank,
  233|         "ranking": c.ranking,
  234|         "magnitude": c.magnitude,
  235|         "high": c.parent.high,
  236|         "low": c.parent.low,
  237|         "proxy_id": PROXY_ID,
  238|         "proxy_status": PROXY_STATUS,
  239|         "confirmed": False,
  240|         "economic_claims_allowed": False,
  241|     }

### research.sujan_manipulation.driver:write_candidates  (src/research/sujan_manipulation/driver.py:365-393)
  365| def write_candidates(report: dict[str, Any], out_dir: Path) -> None:
  366|     out_dir = Path(out_dir)
  367|     out_dir.mkdir(parents=True, exist_ok=True)
  368| 
  369|     for ranking, rows in report["candidates"].items():
  370|         (out_dir / f"candidates_{ranking}.jsonl").write_text(
  371|             "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8"
  372|         )
  373| 
  374|     (out_dir / "candidates.html").write_text(
  375|         render_label_page(
  376|             report["_bars"],
  377|             report["_ranked"],
  378|             corpus_path=report["corpus"]["path"],
  379|             overlap=report["_overlap"],
  380|         ),
  381|         encoding="utf-8",
  382|     )
  383| 
  384|     manifest = {
  385|         k: v for k, v in report.items() if k not in ("candidates", "_bars", "_ranked", "_overlap")
  386|     }
  387|     manifest["candidate_counts"] = {k: len(v) for k, v in report["candidates"].items()}
  388|     (out_dir / "candidates_manifest.json").write_text(
  389|         json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
  390|     )
  391|     (out_dir / "confirmed_parents.template.json").write_text(
  392|         confirmed_parents_template(), encoding="utf-8"
  393|     )

### research.sujan_manipulation.label_page:render  (src/research/sujan_manipulation/label_page.py:91-172)
   91| def render(
   92|     bars: Sequence[Bar],
   93|     ranked: dict[str, Sequence[RankedCandidate]],
   94|     *,
   95|     corpus_path: str,
   96|     overlap: Sequence[int],
   97| ) -> str:
   98|     """Build the standalone confirmation page.
   99| 
  100|     `ranked` maps ranking name -> shortlist. Lists are rendered SEPARATELY and never merged.
  101|     """
  102|     by_index = {bar.index: bar for bar in bars}
  103|     evidence = "".join(f"<li>{html.escape(e)}</li>" for e in BULK_CANDLE_EVIDENCE)
  104|     overlap_set = set(overlap)
  105| 
  106|     sections: list[str] = []
  107|     for ranking, candidates in ranked.items():
  108|         cards: list[str] = []
  109|         for c in candidates:
  110|             bar = by_index[c.parent.index]
  111|             both = " &middot; <b>also in the other list</b>" if c.parent.index in overlap_set else ""
  112|             ts = c.parent.timestamp.isoformat(sep=" ")
  113|             cards.append(
  114|                 f'<div class="card" data-ts="{html.escape(ts)}" data-ranking="{html.escape(ranking)}">'
  115|                 f'<div class="hdr">#{c.rank} &middot; {html.escape(ts)} &middot; '
  116|                 f"{html.escape(ranking)}={c.magnitude:.2f}{both}</div>"
  117|                 f"{_render_candles_svg(_window(bars, c.parent.index), c.parent.index)}"
  118|                 f'<div class="q">{html.escape(FROZEN_QUESTION)}</div>'
  119|                 + "".join(
  120|                     f'<label><input type="radio" name="{html.escape(ranking)}-{c.parent.index}" '
  121|                     f'value="{a}" onchange="mark(this)"> {a}</label>'
  122|                     for a in ANSWERS
  123|                 )
  124|                 + "</div>"
  125|             )
  126|         sections.append(
  127|             f'<h2>{html.escape(ranking)} &mdash; {len(candidates)} candidates</h2>'
  128|             f'<div class="grid">{"".join(cards)}</div>'
  129|         )
  130| 
  131|     return f"""<!doctype html>
  132| <meta charset="utf-8">
  133| <title>SEM-034 bulk-candle candidates</title>
  134| <style>
  135|  body{{font:14px/1.5 system-ui,sans-serif;margin:24px;max-width:900px;color:#222}}
  136|  .warn{{background:#fdf3e7;border-left:4px solid #c9522c;padding:12px 16px;margin:16px 0}}
  137|  .card{{border:1px solid #ddd;border-radius:6px;padding:12px;margin:16px 0}}
  138|  .hdr{{font-family:ui-monospace,monospace;font-size:12px;margin-bottom:6px;color:#555}}
  139|  .q{{margin:8px 0 4px;font-weight:600}}
  140|  label{{margin-right:14px}}
  141|  textarea{{width:100%;height:180px;font-family:ui-monospace,monospace;font-size:12px}}
  142|  h2{{margin-top:36px;border-bottom:1px solid #ddd;padding-bottom:4px}}
  143| </style>
  144| <h1>SEM-034 bulk-candle candidates</h1>
  145| <div class="warn">
  146|  <b>Curation tool, not a measurement instrument.</b> This page is deliberately NOT blinded:
  147|  timestamps are visible because its output is a parents file you author. Nothing here is a
  148|  result, and the candidate count says nothing about the market.<br><br>
  149|  <b>{html.escape(PROXY_ID)} status: {html.escape(PROXY_STATUS)}.</b> These candles were shortlisted
  150|  by a mechanical proxy for a visual concept. The proxy has never been agreement-checked
  151|  against your own reading &mdash; your answers here are what would make that possible.
  152|  <code>UNK-007</code> stays open.<br><br>
  153|  Corpus: <code>{html.escape(corpus_path)}</code>. The two lists below are ranked by
  154|  <b>different quantities and are never merged</b>; {len(overlap_set)} candles appear in both.
  155|  <br><br>Recorded evidence for what a bulk candle is &mdash; your only guidance:
  156|  <ul>{evidence}</ul>
  157| </div>
  158| {"".join(sections)}
  159| <h2>Confirmed parents</h2>
  160| <p>Answer above, then copy this into <code>confirmed_parents.json</code> and run the detector.</p>
  161| <textarea id="out" readonly>{{"timestamps": []}}</textarea>
  162| <script>
  163| const picked = new Map();
  164| function mark(el) {{
  165|   const card = el.closest('.card');
  166|   picked.set(card.dataset.ts + '|' + card.dataset.ranking, el.value);
  167|   const yes = [...new Set([...picked.entries()].filter(e => e[1] === 'yes')
  168|                   .map(e => e[0].split('|')[0]))].sort();
  169|   document.getElementById('out').value = JSON.stringify({{timestamps: yes}}, null, 2);
  170| }}
  171| </script>
  172| """

### research.sujan_manipulation.label_page:_render_candles_svg  (src/research/sujan_manipulation/label_page.py:44-82)
   44| def _render_candles_svg(window: Sequence[Bar], marked_index: int) -> str:
   45|     """Minimal OHLC candlestick SVG. Pure stdlib, no pandas, no external renderer."""
   46|     highs = [b.high for b in window]
   47|     lows = [b.low for b in window]
   48|     p_min, p_max = min(lows), max(highs)
   49|     span = (p_max - p_min) or 1.0
   50|     n = len(window)
   51|     slot_w = (_CHART_W - 2 * _MARGIN) / n
   52|     body_w = max(1.5, slot_w * 0.6)
   53| 
   54|     def y(price: float) -> float:
   55|         return _MARGIN + (p_max - price) / span * (_CHART_H - 2 * _MARGIN)
   56| 
   57|     parts: list[str] = []
   58|     for i, bar in enumerate(window):
   59|         cx = _MARGIN + slot_w * (i + 0.5)
   60|         is_marked = bar.index == marked_index
   61|         up = bar.close >= bar.open
   62|         colour = "#c9522c" if is_marked else ("#3d7f5a" if up else "#8a4a4a")
   63|         width = 2.0 if is_marked else 1.0
   64|         parts.append(
   65|             f'<line x1="{cx:.1f}" y1="{y(bar.high):.1f}" x2="{cx:.1f}" '
   66|             f'y2="{y(bar.low):.1f}" stroke="{colour}" stroke-width="{width}"/>'
   67|         )
   68|         top, bottom = max(bar.open, bar.close), min(bar.open, bar.close)
   69|         h = max(1.0, y(bottom) - y(top))
   70|         parts.append(
   71|             f'<rect x="{cx - body_w / 2:.1f}" y="{y(top):.1f}" width="{body_w:.1f}" '
   72|             f'height="{h:.1f}" fill="{colour}" stroke="{colour}"/>'
   73|         )
   74|         if is_marked:
   75|             parts.append(
   76|                 f'<rect x="{cx - slot_w / 2:.1f}" y="{_MARGIN:.1f}" width="{slot_w:.1f}" '
   77|                 f'height="{_CHART_H - 2 * _MARGIN:.1f}" fill="#c9522c" opacity="0.10"/>'
   78|             )
   79|     return (
   80|         f'<svg viewBox="0 0 {_CHART_W} {_CHART_H}" width="100%" '
   81|         f'xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>'
   82|     )
TRIVIAL (omitted, <= 4 lines): _window, confirmed_parents_template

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


============================== PACKET B-0363 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0363 (tier B) - root research.sujan_manipulation.state:ParentMonitor.step
- Intended behaviour (spec):
  [research.sujan_manipulation.geometry] (authority: src/research/sujan_manipulation/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SUJAN_MANIPULATION_RESEARCH_PHASE_1 primitives (SEM-033). Research only.
  - Phase 1 is DETECTION ONLY. There is no entry, no target, no stop, no outcome, no economic reading anywhere in this package.
  - The frozen definitions (human bridge, 2026-08-28 — drift log Record 5):
  - Parent Range Range High = parent candle HIGH, Range Low = parent candle LOW. Full wick-to-wick extent. Body-only interpretations are REJECTED.
  - Manipulation A LATER candle that (1) purges the parent range high OR the parent range low, AND (2) closes back INSIDE the parent range.
  [research.sujan_manipulation.state] (authority: src/research/sujan_manipulation/state.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - The Phase-1 state machine, implemented literally.
  - IDLE -> BULK_FOUND -> WAIT_FOR_MANIPULATION -> MANIPULATION_DETECTED -> ALERT
  - The specification draws exactly these five states, so they exist as five states rather than being collapsed into a boolean. Every transition is recorded, so "the machine ran" is an observation in the artifact and not a claim in prose.
  - BRIDGE RULINGS ENCODED HERE (drift log Record 5, 2026-08-28) ------------------------------------------------------------ * After ``ALERT`` the monitor returns to ``WAIT_FOR_MANIPULATION``. The parent range remains the reference object and alerts on every later qualifying candle. * There is NO expiry. The specification says "any later candle may qualify" and names no TTL, so none is invented; a parent stays armed to the end of the corpus. * Every supplied parent is monitored independently and in parallel. Monitors never interact and never retire one another.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentMonitor.step -> detect_manipulation -> purged_high_closed_inside -> purged_low_closed_inside
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.state:ParentMonitor.step  (src/research/sujan_manipulation/state.py:87-99)
   87|     def step(self, bar: Bar) -> ManipulationEvent | None:
   88|         """Feed one candle. Returns the alert if this candle qualifies."""
   89|         if self.state is not Phase1State.WAIT_FOR_MANIPULATION:
   90|             raise RuntimeError(f"monitor is not waiting (state={self.state.value})")
   91|         event = detect_manipulation(bar, self.range)
   92|         if event is None:
   93|             return None
   94|         self._to(Phase1State.MANIPULATION_DETECTED, bar)
   95|         self._to(Phase1State.ALERT, bar)
   96|         self.alerts.append(event)
   97|         # Bridge ruling: the parent range remains the reference object.
   98|         self._to(Phase1State.WAIT_FOR_MANIPULATION, bar)
   99|         return event

### research.sujan_manipulation.geometry:detect_manipulation  (src/research/sujan_manipulation/geometry.py:105-138)
  105| def detect_manipulation(bar: Bar, rng: ParentRange) -> ManipulationEvent | None:
  106|     """The frozen Phase-1 predicate. ``None`` when the bar does not qualify.
  107| 
  108|     ``bar`` must be strictly LATER than the parent candle — "a later candle" in the
  109|     specification. The parent can never manipulate its own range, and a bar at or
  110|     before the parent is rejected here rather than silently allowed.
  111|     """
  112|     if bar.index <= rng.parent_index:
  113|         return None
  114| 
  115|     high_purge = purged_high_closed_inside(bar, rng)
  116|     low_purge = purged_low_closed_inside(bar, rng)
  117| 
  118|     if high_purge and low_purge:
  119|         side = ManipulationSide.BOTH
  120|     elif high_purge:
  121|         side = ManipulationSide.HIGH_SWEEP
  122|     elif low_purge:
  123|         side = ManipulationSide.LOW_SWEEP
  124|     else:
  125|         return None
  126| 
  127|     return ManipulationEvent(
  128|         parent_timestamp=rng.parent_timestamp,
  129|         manipulation_timestamp=bar.timestamp,
  130|         side=side,
  131|         parent_index=rng.parent_index,
  132|         manipulation_index=bar.index,
  133|         range_high=rng.high,
  134|         range_low=rng.low,
  135|         bar_high=bar.high,
  136|         bar_low=bar.low,
  137|         bar_close=bar.close,
  138|     )

### research.sujan_manipulation.geometry:purged_high_closed_inside  (src/research/sujan_manipulation/geometry.py:91-97)
   91| def purged_high_closed_inside(bar: Bar, rng: ParentRange) -> bool:
   92|     """Purged the range HIGH and closed fully back inside the range.
   93| 
   94|     ``swept_high`` supplies ``bar.high > rng.high and bar.close < rng.high`` (SP-001,
   95|     strict on both sides). The added conjunct is the literal "inside the parent range".
   96|     """
   97|     return swept_high(bar.high, bar.close, rng.high) and bar.close > rng.low
STUBS (callees outside this flow - signature + first docstring line only)
- research.sujan_manipulation.state:ParentMonitor._to  src/research/sujan_manipulation/state.py:67  `def _to(self, state: Phase1State, bar: Bar | None = None) -> None:`
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
TRIVIAL (omitted, <= 4 lines): purged_low_closed_inside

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


============================== PACKET B-0364 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0364 (tier B) - root research.sujan_manipulation.__main__:_detect
- Intended behaviour (spec):
  [research.sujan_manipulation.driver] (authority: src/research/sujan_manipulation/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SUJAN_MANIPULATION_RESEARCH_PHASE_1 run driver (SEM-033). Research only.
  - Loads a corpus, resolves EXTERNALLY-SUPPLIED parent bulk candles, streams bars through the Phase-1 state machine, and writes the alert stream plus a manifest recording exactly what was measured and what was not.
  - NOT IN THIS FILE, BY SPECIFICATION ---------------------------------- No entry, no stop, no target, no ``forward_walk``, no cost model, no controls, no split, no expectancy, no measurement contract. Phase 1 emits an alert and stops. The alert COUNT is an observation, never a result: nothing here derives a rate, a quality, or an economic reading from it.
  - ``runtime.backtest_v2`` is deliberately not used for loading — the CSV parse is local, matching the isolation idiom every ``src/research/`` program uses.
  [research.sujan_manipulation.parent] (authority: src/research/sujan_manipulation/parent.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - The FOUNDING layer for SEM-033 — still incomplete, now with an approved proxy.
  - BULK_CANDLE_SELECTOR = APPROVED_PROXY_UNVALIDATED ------------------------------------------------- A "parent bulk candle" is, on current evidence, a VISUAL CONCEPT: a visually dominant candle that defines a range. The evidence says it is *often* large-bodied and *may* be wick-dominant, and **no approved percentage threshold exists**.
  - Until 2026-08-29 this package shipped NO selector at all and the constant read ``UNRESOLVED``. The human bridge then approved a **mechanical proxy** (drift log Record 6): top-N over the whole corpus by ``candle_range`` and, separately, by ``body_size``. That proxy is SEM-034 and its status is ``UNVALIDATED`` — it has never been agreement-checked against a hand-labelled set, so it shortlists for confirmation and does not define the concept. **UNK-007 stays OPEN.**
  - The charter permits a proxy only when it is bridge-approved, recorded, and still linked to the original; all three hold. What is still forbidden is a SECOND selector appearing here without its own recorded freeze.
  - Two conforming implementations therefore ship:
  [research.sujan_manipulation.state] (authority: src/research/sujan_manipulation/state.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - The Phase-1 state machine, implemented literally.
  - IDLE -> BULK_FOUND -> WAIT_FOR_MANIPULATION -> MANIPULATION_DETECTED -> ALERT
  - The specification draws exactly these five states, so they exist as five states rather than being collapsed into a boolean. Every transition is recorded, so "the machine ran" is an observation in the artifact and not a claim in prose.
  - BRIDGE RULINGS ENCODED HERE (drift log Record 5, 2026-08-28) ------------------------------------------------------------ * After ``ALERT`` the monitor returns to ``WAIT_FOR_MANIPULATION``. The parent range remains the reference object and alerts on every later qualifying candle. * There is NO expiry. The specification says "any later candle may qualify" and names no TTL, so none is invented; a parent stays armed to the end of the corpus. * Every supplied parent is monitored independently and in parallel. Monitors never interact and never retire one another.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ManipulationRunner.from_parents -> ParentMonitor.__init__ -> parent_range -> ParentMonitor.arm [i] -> ParentMonitor._to -> write_report [i]
- Called from: research.sujan_manipulation.__main__:_detect, research.sujan_manipulation.driver:run, research.sujan_manipulation.state:ParentMonitor.step
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.sujan_manipulation.state:ParentMonitor.__init__  (src/research/sujan_manipulation/state.py:59-64)
   59|     def __init__(self, parent: ParentBulkCandle) -> None:
   60|         self.parent = parent
   61|         self.range = parent_range(parent)
   62|         self.state = Phase1State.IDLE
   63|         self.trace: list[StateTransition] = []
   64|         self.alerts: list[ManipulationEvent] = []

### research.sujan_manipulation.parent:parent_range  (src/research/sujan_manipulation/parent.py:100-107)
  100| def parent_range(parent: ParentBulkCandle) -> ParentRange:
  101|     """Full wick-to-wick range of a supplied bulk candle."""
  102|     return ParentRange(
  103|         high=parent.high,
  104|         low=parent.low,
  105|         parent_index=parent.index,
  106|         parent_timestamp=parent.timestamp,
  107|     )

### research.sujan_manipulation.state:ParentMonitor.arm  (src/research/sujan_manipulation/state.py:80-85)
   80|     def arm(self) -> None:
   81|         """IDLE -> BULK_FOUND -> WAIT_FOR_MANIPULATION."""
   82|         if self.state is not Phase1State.IDLE:
   83|             raise RuntimeError(f"monitor already armed (state={self.state.value})")
   84|         self._to(Phase1State.BULK_FOUND)
   85|         self._to(Phase1State.WAIT_FOR_MANIPULATION)

### research.sujan_manipulation.state:ParentMonitor._to  (src/research/sujan_manipulation/state.py:67-77)
   67|     def _to(self, state: Phase1State, bar: Bar | None = None) -> None:
   68|         self.trace.append(
   69|             StateTransition(
   70|                 parent_timestamp=self.parent.timestamp,
   71|                 from_state=self.state,
   72|                 to_state=state,
   73|                 bar_index=None if bar is None else bar.index,
   74|                 bar_timestamp=None if bar is None else bar.timestamp,
   75|             )
   76|         )
   77|         self.state = state

### research.sujan_manipulation.driver:write_report  (src/research/sujan_manipulation/driver.py:202-217)
  202| def write_report(report: dict[str, Any], out_dir: Path) -> None:
  203|     out_dir = Path(out_dir)
  204|     out_dir.mkdir(parents=True, exist_ok=True)
  205| 
  206|     (out_dir / "alerts.jsonl").write_text(
  207|         "".join(json.dumps(r, sort_keys=True) + "\n" for r in report["alerts"]),
  208|         encoding="utf-8",
  209|     )
  210|     (out_dir / "state_trace.jsonl").write_text(
  211|         "".join(json.dumps(r, sort_keys=True) + "\n" for r in report["state_trace"]),
  212|         encoding="utf-8",
  213|     )
  214|     manifest = {k: v for k, v in report.items() if k not in ("alerts", "state_trace")}
  215|     (out_dir / "run_manifest.json").write_text(
  216|         json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
  217|     )
TRIVIAL (omitted, <= 4 lines): ManipulationRunner.from_parents

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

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

