
============================== PACKET B-0428 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0428 (tier B) - root semantics.integration.observe:observe_backtest
- Intended behaviour (spec):
  [semantics.integration.observe] (authority: src/semantics/integration/observe.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Observe the REAL backtest on a corpus, bar by bar, without editing the engine.
  - `runtime.backtest_v2.main` is run exactly as the CLI runs it. The only intervention is that the engine it constructs gets an instance-level wrapper around `process_candle` which calls the real method and then copies read-only facts out of `engine.state`; and `BacktestRunner.__init__` is wrapped only to remember the runner, whose own feature frame is read afterwards (`export_features`). Nothing is written back.
  - Faithfulness is not assumed: `replay_gate` compares the observed run's event stream with a plain, unwrapped run of the same command. Any difference is REPLAY_NOT_FAITHFUL and no verdict may be drawn. The gate is a run-identity check, not a meaning oracle (decision O-1).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _num -> read_events [i] -> runner_features [i] -> read_history [i] -> Observation.events_path [i] -> prod_version [i] -> plain_backtest [i]
- Called from: scripts.governance.semantic_os_integration:main, scripts.governance.semantic_os_trade_window:main, semantics.integration.observe:_Recorder.wrap, semantics.integration.observe:_trade, semantics.integration.observe:observe_backtest

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.observe:runner_features  (src/semantics/integration/observe.py:107-113)
  107| def runner_features(runner: Any, wanted: set) -> dict:
  108|     """The run's own canonical vectors (read-only), keyed by timestamp, for the wanted timestamps."""
  109|     from features.feature_schema import CANONICAL_FEATURES
  110| 
  111|     vectors, ts_to_idx = runner.export_features()[:2]
  112|     return {ts: dict(zip(CANONICAL_FEATURES, (float(v) for v in vectors[i])))
  113|             for ts, i in ts_to_idx.items() if ts in wanted}

### semantics.integration.observe:read_history  (src/semantics/integration/observe.py:88-104)
   88| def read_history(csv: Path, instrument: str) -> dict:
   89|     """Full-corpus OHLC as float64, admitted and read the way BacktestRunner does
   90|     (backtest_v2.py:2623, :2671-2681), so causal swings see the same pre-warmup history the
   91|     feature pipeline saw."""
   92|     import pandas as pd
   93| 
   94|     from data_ingestion.corpus_store import load as corpus_load   # CH-corpus-ssot
   95| 
   96|     df = corpus_load(str(csv), instrument, sequence_check=False).frame()
   97|     df.columns = [c.strip().lower() for c in df.columns]
   98|     if "timestamp" not in df.columns:
   99|         df["timestamp"] = (df["date"].astype(str) + " " + df["time"].astype(str)
  100|                            if "time" in df.columns else df["date"])
  101|     out = {"timestamp": list(pd.to_datetime(df["timestamp"]).dt.strftime(TS_FORMAT))}
  102|     for col in ("open", "high", "low", "close"):
  103|         out[col] = df[col].to_numpy(dtype=float)
  104|     return out

### semantics.integration.observe:prod_version  (src/semantics/integration/observe.py:148-164)
  148| def prod_version(version: Optional[str]):
  149|     """Run under a non-active config version (e.g. a shadow), the way crt_overlay /
  150|     crt_occupancy_lib do: patch the module-global PROD_VERSION in BOTH modules that read it,
  151|     restore in `finally`. `None` = the ACTIVE_VERSION, unchanged."""
  152|     if version is None:
  153|         yield
  154|         return
  155|     import config_layer.production_config as _pc
  156|     from runtime import backtest_v2 as _bt
  157| 
  158|     _pc.get_full_config_dict(version)          # fail fast if the version file does not exist
  159|     prev = (_pc.PROD_VERSION, _bt.PROD_VERSION)
  160|     _pc.PROD_VERSION = _bt.PROD_VERSION = version
  161|     try:
  162|         yield
  163|     finally:
  164|         _pc.PROD_VERSION, _bt.PROD_VERSION = prev
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:BacktestRunner.export_features  src/runtime/backtest_v2.py:2998  `def export_features(self) -> tuple:`  - The built feature frame, for reuse by other runners on the SAME csv_path
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- semantics.integration.observe:_run_backtest  src/semantics/integration/observe.py:175  `def _run_backtest(csv: Path, output: Path, instrument: str, recorder: Optional[_Recorder]) -> Path:`
TRIVIAL (omitted, <= 4 lines): _num, read_events, Observation.events_path, plain_backtest

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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


============================== PACKET B-0429 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0429 (tier B) - root semantics.integration.observe:observe_backtest
- Intended behaviour (spec):
  [semantics.integration.observe] (authority: src/semantics/integration/observe.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Observe the REAL backtest on a corpus, bar by bar, without editing the engine.
  - `runtime.backtest_v2.main` is run exactly as the CLI runs it. The only intervention is that the engine it constructs gets an instance-level wrapper around `process_candle` which calls the real method and then copies read-only facts out of `engine.state`; and `BacktestRunner.__init__` is wrapped only to remember the runner, whose own feature frame is read afterwards (`export_features`). Nothing is written back.
  - Faithfulness is not assumed: `replay_gate` compares the observed run's event stream with a plain, unwrapped run of the same command. Any difference is REPLAY_NOT_FAITHFUL and no verdict may be drawn. The gate is a run-identity check, not a meaning oracle (decision O-1).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): observe_backtest -> _Recorder.__init__ -> _run_backtest -> _newest_run_dir -> _Recorder.wrap [i] -> state_facts -> _candle -> _trade
- Called from: scripts.governance.semantic_os_integration:main, semantics.integration.observe:plain_backtest

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.observe:observe_backtest  (src/semantics/integration/observe.py:205-216)
  205| def observe_backtest(csv: Path, output: Path, *, instrument: str = "XAUUSD") -> Observation:
  206|     recorder = _Recorder()
  207|     run_dir = _run_backtest(Path(csv), Path(output) / "observed", instrument, recorder)
  208|     if len(recorder.engines) != 1:
  209|         raise RuntimeError(f"expected one engine, the backtest built {len(recorder.engines)}")
  210|     if len(recorder.runners) != 1:
  211|         raise RuntimeError(f"expected one BacktestRunner, the backtest built {len(recorder.runners)}")
  212|     runner = recorder.runners[0]
  213|     wanted = {ts_key(b["candle"]["timestamp"]) for b in recorder.bars if b.get("candle")}
  214|     return Observation(run_dir, recorder.bars, read_events(run_dir),
  215|                        features=runner_features(runner, wanted),
  216|                        history=read_history(Path(runner.csv_path), instrument))

### semantics.integration.observe:_run_backtest  (src/semantics/integration/observe.py:175-197)
  175| def _run_backtest(csv: Path, output: Path, instrument: str, recorder: Optional[_Recorder]) -> Path:
  176|     from runtime import backtest_v2
  177| 
  178|     output.mkdir(parents=True, exist_ok=True)
  179|     argv = ["backtest_v2", "--csv", str(csv), "--instrument", instrument, "--output", str(output)]
  180|     with mock.patch.object(sys, "argv", argv):
  181|         if recorder is None:
  182|             backtest_v2.main()
  183|         else:
  184|             real_cls = backtest_v2.CRTEngine
  185|             real_init = backtest_v2.BacktestRunner.__init__
  186| 
  187|             def factory(*a, **kw):
  188|                 return recorder.wrap(real_cls(*a, **kw))
  189| 
  190|             def runner_init(self, *a, **kw):   # the real __init__, then remember the instance
  191|                 real_init(self, *a, **kw)
  192|                 recorder.runners.append(self)
  193| 
  194|             with mock.patch.object(backtest_v2, "CRTEngine", factory), \
  195|                     mock.patch.object(backtest_v2.BacktestRunner, "__init__", runner_init):
  196|                 backtest_v2.main()
  197|     return _newest_run_dir(output)

### semantics.integration.observe:_newest_run_dir  (src/semantics/integration/observe.py:167-172)
  167| def _newest_run_dir(output: Path) -> Path:
  168|     runs = sorted((p for p in output.iterdir() if p.is_dir() and p.name.startswith("run_")),
  169|                   key=lambda p: p.stat().st_mtime)
  170|     if not runs:
  171|         raise FileNotFoundError(f"no run_* directory written under {output}")
  172|     return runs[-1]

### semantics.integration.observe:_Recorder.wrap  (src/semantics/integration/observe.py:122-144)
  122|     def wrap(self, engine: Any) -> Any:
  123|         real = engine.process_candle
  124|         recorder = self
  125| 
  126|         def observed(candle, htf_candle_id, *args, **kwargs):
  127|             before = state_facts(engine.state)
  128|             events_before = len(engine.state.event_log)
  129|             result = real(candle, htf_candle_id, *args, **kwargs)
  130|             recorder.bars.append({
  131|                 "bar": int(engine.state.current_candle_index),
  132|                 "candle": _candle(candle),
  133|                 "htf_candle_id": str(htf_candle_id),
  134|                 "before": before,
  135|                 "after": state_facts(engine.state),
  136|                 "action": {k: _num(v) for k, v in (result or {}).items() if isinstance(v, (str, int, float, bool, type(None)))},
  137|                 "events": [e.to_dict() if hasattr(e, "to_dict") else e
  138|                            for e in engine.state.event_log[events_before:]],
  139|             })
  140|             return result
  141| 
  142|         engine.process_candle = observed   # instance attribute; the class is untouched
  143|         self.engines.append(engine)
  144|         return engine

### semantics.integration.observe:state_facts  (src/semantics/integration/observe.py:52-63)
   52| def state_facts(state: Any) -> dict:
   53|     """Read-only copy of the engine facts the comparators need (reuses snapshot_engine_state)."""
   54|     from runtime.crt_baseline_trace import snapshot_engine_state
   55| 
   56|     facts = snapshot_engine_state(state)
   57|     se = getattr(state, "sweep_event", None)
   58|     facts["sweep_candle"] = _candle(getattr(se, "candle", None)) if se is not None else None
   59|     facts["displacement_candle"] = _candle(getattr(state, "displacement_candle", None))
   60|     facts["trade"] = _trade(getattr(state, "active_trade", None))
   61|     ar = getattr(state, "active_range", None)
   62|     facts["range_clock_id"] = getattr(ar, "clock_id", None) if ar is not None else None
   63|     return facts

### semantics.integration.observe:_trade  (src/semantics/integration/observe.py:40-49)
   40| def _trade(t: Any) -> Optional[dict]:
   41|     if t is None:
   42|         return None
   43|     names = ("id", "entry_price", "sl_price", "tp1_price", "tp2_price", "status", "pnl", "partial_pnl",
   44|              "open_candle_index", "displacement_origin", "risk_pct")
   45|     out = {n: _num(getattr(t, n, None)) for n in names}
   46|     out["direction"] = getattr(getattr(t, "direction", None), "value", None)
   47|     out["opened_at"] = str(getattr(t, "opened_at", None))
   48|     out["closed_at"] = str(getattr(t, "closed_at", None))
   49|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.observe:ts_key  src/semantics/integration/observe.py:69  `def ts_key(value: Any) -> str:`
- semantics.integration.observe:read_events  src/semantics/integration/observe.py:200  `def read_events(run_dir: Path) -> list:`
- semantics.integration.observe:runner_features  src/semantics/integration/observe.py:107  `def runner_features(runner: Any, wanted: set) -> dict:`  - The run's own canonical vectors (read-only), keyed by timestamp, for the wanted timestamps.
- semantics.integration.observe:read_history  src/semantics/integration/observe.py:88  `def read_history(csv: Path, instrument: str) -> dict:`  - Full-corpus OHLC as float64, admitted and read the way BacktestRunner does
- runtime.backtest_v2:main  src/runtime/backtest_v2.py:4802  `def main():`
- semantics.integration.observe:_num  src/semantics/integration/observe.py:29  `def _num(value: Any) -> Any:`
- runtime.crt_baseline_trace:snapshot_engine_state  src/runtime/crt_baseline_trace.py:196  `def snapshot_engine_state(state: Any) -> dict:`  - Minimal authoritative CRT state surface for reconstruction.
TRIVIAL (omitted, <= 4 lines): _Recorder.__init__, _candle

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


============================== PACKET B-0430 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0430 (tier B) - root semantics.integration.observe:replay_gate
- Intended behaviour (spec):
  [semantics.integration.observe] (authority: src/semantics/integration/observe.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Observe the REAL backtest on a corpus, bar by bar, without editing the engine.
  - `runtime.backtest_v2.main` is run exactly as the CLI runs it. The only intervention is that the engine it constructs gets an instance-level wrapper around `process_candle` which calls the real method and then copies read-only facts out of `engine.state`; and `BacktestRunner.__init__` is wrapped only to remember the runner, whose own feature frame is read afterwards (`export_features`). Nothing is written back.
  - Faithfulness is not assumed: `replay_gate` compares the observed run's event stream with a plain, unwrapped run of the same command. Any difference is REPLAY_NOT_FAITHFUL and no verdict may be drawn. The gate is a run-identity check, not a meaning oracle (decision O-1).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): replay_gate -> gate_key
- Called from: scripts.governance.semantic_os_integration:main

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.observe:replay_gate  (src/semantics/integration/observe.py:227-235)
  227| def replay_gate(observed_events: list, plain_events: list) -> dict:
  228|     """PASS iff the observed run emitted exactly the plain run's event stream (on _GATE_FIELDS)."""
  229|     a = [gate_key(r) for r in observed_events]
  230|     b = [gate_key(r) for r in plain_events]
  231|     if a == b:
  232|         return {"status": "PASS", "events": len(a)}
  233|     first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
  234|     return {"status": "REPLAY_NOT_FAITHFUL", "observed": len(a), "plain": len(b), "first_difference": first,
  235|             "observed_row": a[first] if first < len(a) else None, "plain_row": b[first] if first < len(b) else None}
TRIVIAL (omitted, <= 4 lines): gate_key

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


============================== PACKET B-0431 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0431 (tier B) - root semantics.integration.report:d_levels
- Intended behaviour (spec):
  [semantics.integration.report] (authority: src/semantics/integration/report.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Integration report: verdict counts per concept, every UNEXPLAINED row, and the D-level table (C8).
  - D-levels (how far Semantic OS can detect a semantic defect for a concept, in THIS run): D1 named only: a concept contract, no representation D2 mapped: representations exist, so registry checks (V-6..V-12) apply D4 run-witnessed: a comparator produced at least one decidable row on the real corpus (D3, a synthetic behaviour comparator, is not enumerated here; a D4 concept has one by construction) No P&L, expectancy or win rate is computed or written.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): d_levels -> write_report [i] -> summarize -> inventory
- Called from: scripts.governance.semantic_os_integration:main

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.report:d_levels  (src/semantics/integration/report.py:23-44)
   23| def d_levels(concepts: dict, shards: dict, rows: Iterable[Row]) -> list[dict]:
   24|     reps: dict = defaultdict(int)
   25|     for shard in shards.values():
   26|         for rep in (shard.get("representations") or {}).values():
   27|             if isinstance(rep, dict) and rep.get("concept_id"):
   28|                 reps[rep["concept_id"]] += 1
   29|     decided: dict = defaultdict(int)
   30|     for row in rows:
   31|         if row.verdict != NOT_CHECKABLE:
   32|             decided[row.concept_id] += 1
   33|     table = []
   34|     for cid, rec in concepts.items():
   35|         if decided.get(cid):
   36|             level, missing = "D4", ""
   37|         elif reps.get(cid):
   38|             level, missing = "D2", "comparator"
   39|         else:
   40|             level, missing = "D1", "mapping (representation)"
   41|         table.append({"concept_id": cid, "name": rec.get("canonical_name"), "layer": rec.get("layer"),
   42|                       "status": rec.get("status"), "level": level, "representations": reps.get(cid, 0),
   43|                       "decided_rows": decided.get(cid, 0), "missing": missing})
   44|     return table

### semantics.integration.report:write_report  (src/semantics/integration/report.py:75-121)
   75| def write_report(out: Path, rows: list[Row], identity: dict, gate: dict, levels: list[dict]) -> dict:
   76|     out.mkdir(parents=True, exist_ok=True)
   77|     with (out / "rows.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
   78|         for row in rows:
   79|             fh.write(json.dumps(row.to_dict(), default=str) + "\n")
   80|     summary = summarize(rows, identity, gate, levels)
   81|     inv = inventory(rows)
   82|     (out / "summary.json").write_text(json.dumps({**summary, "d_level_table": levels, "inventory": inv},
   83|                                                  indent=2, default=str), encoding="utf-8")
   84|     lines = [
   85|         "# Semantic OS integration run", "",
   86|         f"- corpus: `{identity.get('corpus')}` (sha256 `{identity.get('corpus_sha256')}`)",
   87|         f"- config: `{identity.get('config_version')}` hash `{identity.get('config_hash')}`",
   88|         f"- code: `{identity.get('code_sha')}` (dirty: {identity.get('tree_dirty')})",
   89|         f"- replay gate: **{gate.get('status')}** ({gate.get('events', gate.get('observed'))} events)",
   90|         f"- **{summary['verdicts'].get(UNEXPLAINED, 0)} unexplained disagreements among the semantic claims "
   91|         f"exercised by this corpus**; {summary['verdicts'].get(NOT_CHECKABLE, 0)} claims were NOT_CHECKABLE "
   92|         "and say nothing either way",
   93|         f"- verdicts: {summary['verdicts']}", "",
   94|         "Not a performance run: no P&L, expectancy or win rate.", "",
   95|         "## Verdicts per check and concept", "",
   96|         "| check concept | AGREE | EXPECTED_DIVERGENCE | UNEXPLAINED | NOT_CHECKABLE |", "|---|---|---|---|---|",
   97|     ]
   98|     for key, counts in summary["per_check_concept"].items():
   99|         lines.append(f"| {key} | {counts.get(AGREE, 0)} | {counts.get(EXPECTED_DIVERGENCE, 0)} | "
  100|                      f"{counts.get(UNEXPLAINED, 0)} | {counts.get(NOT_CHECKABLE, 0)} |")
  101|     lines += ["", "## Inventory (every disagreement, grouped by mechanism)", "",
  102|               "| verdict | check | concept | slot | mechanism | recorded divergence | count | first bars |",
  103|               "|---|---|---|---|---|---|---|---|"]
  104|     for g in inv:
  105|         lines.append(f"| {g['verdict']} | {g['check']} | {g['concept_id']} | {g['slot'] or ''} | {g['mechanism']} | "
  106|                      f"{g['divergence_ref'] or ''} | {g['count']} | {g['first_bars']} |")
  107|     lines += ["", "## UNEXPLAINED rows (candidate semantic defects)", "",
  108|               "| check | concept | bar | engine | contract | note |", "|---|---|---|---|---|---|"]
  109|     unexplained = [row for row in rows if row.verdict == UNEXPLAINED]
  110|     for row in unexplained[:_MAX_LISTED]:
  111|         lines.append(f"| {row.check} | {row.concept_id} | {row.bar} | `{row.engine}` | `{row.contract}` | {row.note} |")
  112|     if len(unexplained) > _MAX_LISTED:
  113|         lines.append(f"\n{len(unexplained) - _MAX_LISTED} more UNEXPLAINED rows in rows.jsonl (counts in Inventory).")
  114|     lines += ["", "## Detection level per concept (C8)", "",
  115|               f"{summary['d_levels']}", "",
  116|               "| concept | name | layer | status | level | reps | decided rows | missing |", "|---|---|---|---|---|---|---|---|"]
  117|     for item in levels:
  118|         lines.append(f"| {item['concept_id']} | {item['name']} | {item['layer']} | {item['status']} | "
  119|                      f"{item['level']} | {item['representations']} | {item['decided_rows']} | {item['missing']} |")
  120|     (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
  121|     return summary

### semantics.integration.report:summarize  (src/semantics/integration/report.py:61-72)
   61| def summarize(rows: list[Row], identity: dict, gate: dict, levels: list[dict]) -> dict:
   62|     per: dict = defaultdict(Counter)
   63|     for row in rows:
   64|         per[f"{row.check} {row.concept_id}"][row.verdict] += 1
   65|     return {
   66|         "identity": identity,
   67|         "replay_gate": gate,
   68|         "verdicts": dict(Counter(r.verdict for r in rows)),
   69|         "per_check_concept": {k: {v: c[v] for v in VERDICTS if c[v]} for k, c in sorted(per.items())},
   70|         "d_levels": dict(Counter(item["level"] for item in levels)),
   71|         "note": "Integration test of meaning, not a performance run: no P&L, expectancy or win rate.",
   72|     }

### semantics.integration.report:inventory  (src/semantics/integration/report.py:47-58)
   47| def inventory(rows: Iterable[Row]) -> list[dict]:
   48|     """Every disagreement (EXPECTED_DIVERGENCE + UNEXPLAINED) grouped by check, concept, slot,
   49|     mechanism note and recorded divergence: the mismatch inventory a fix program starts from."""
   50|     groups: dict = defaultdict(list)
   51|     for row in rows:
   52|         if row.verdict not in (EXPECTED_DIVERGENCE, UNEXPLAINED):
   53|             continue
   54|         slot = row.engine.get("slot") if isinstance(row.engine, dict) else None
   55|         groups[(row.verdict, row.check, row.concept_id, slot, row.note, row.divergence_ref)].append(row.bar)
   56|     return [{"verdict": v, "check": c, "concept_id": cid, "slot": slot, "mechanism": note,
   57|              "divergence_ref": ref, "count": len(bars), "first_bars": bars[:5]}
   58|             for (v, c, cid, slot, note, ref), bars in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1])))]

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


============================== PACKET B-0432 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0432 (tier B) - root semantics.integration.select_window:EngineTrade.lifecycle
- Intended behaviour (spec):
  [semantics.integration.select_window] (authority: src/semantics/integration/select_window.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - R1-C: deterministic selection of a trade-exercising corpus window (spec §16).
  - Provenance rule: the selection reads ONLY the engine's own output of a plain backtest of the full corpus (the trades CSV and events.jsonl). It never reads a Semantic OS verdict, an UNEXPLAINED row or a contract disagreement, so the chosen window cannot be biased toward or away from a semantic result.
  - Algorithm (deterministic, no randomness): 1. Classify each closed engine trade by lifecycle: LONG/SHORT, stop exit, TP1 reached, TP2 reached. 2. Enumerate every contiguous run of trades (in open order). Its window starts `lead_bars` before the SWEEP that founded its first trade and ends on the bar after its last close. 3. Pick the run that satisfies the most HARD criteria (trade, LONG, SHORT, stop, TP1, TP2), then the PREFERENCE (>= 2 trades), then the fewest bars, then the earliest start. 4. Verify by a plain backtest of the cut slice that the engine reproduces the same trades (opened_at, dir
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EngineTrade.lifecycle -> EngineTrade.key [i] -> Window.bars [i] -> read_trades [i] -> read_timestamps [i] -> founding_sweeps [i]
- Called from: scripts.governance.semantic_os_trade_window:main, tools.feature_audit.structure_data:lifecycle

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.select_window:EngineTrade.lifecycle  (src/semantics/integration/select_window.py:45-53)
   45|     def lifecycle(self) -> set:
   46|         tags = {"trade", self.direction.lower()}
   47|         if self.exit_reason in STOP_EXITS:
   48|             tags.add("stop_exit")
   49|         if self.exit_reason.startswith("TP1") or self.exit_reason in TP2_EXITS:
   50|             tags.add("tp1")
   51|         if self.exit_reason in TP2_EXITS:
   52|             tags.add("tp2")
   53|         return tags

### semantics.integration.select_window:read_trades  (src/semantics/integration/select_window.py:72-81)
   72| def read_trades(path: Path) -> list[EngineTrade]:
   73|     out = []
   74|     with Path(path).open(encoding="utf-8", newline="") as fh:
   75|         for row in csv.DictReader(fh):
   76|             if not row.get("closed_at"):
   77|                 continue
   78|             out.append(EngineTrade(row["trade_id"], row["direction"].upper(), row["exit_reason"],
   79|                                    datetime.fromisoformat(row["opened_at"]),
   80|                                    datetime.fromisoformat(row["closed_at"])))
   81|     return sorted(out, key=lambda t: (t.opened_at, t.trade_id))
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): EngineTrade.key, Window.bars, read_timestamps, founding_sweeps

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7]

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


============================== PACKET B-0433 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0433 (tier B) - root semantics.integration.select_window:choose_window
- Intended behaviour (spec):
  [semantics.integration.select_window] (authority: src/semantics/integration/select_window.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - R1-C: deterministic selection of a trade-exercising corpus window (spec §16).
  - Provenance rule: the selection reads ONLY the engine's own output of a plain backtest of the full corpus (the trades CSV and events.jsonl). It never reads a Semantic OS verdict, an UNEXPLAINED row or a contract disagreement, so the chosen window cannot be biased toward or away from a semantic result.
  - Algorithm (deterministic, no randomness): 1. Classify each closed engine trade by lifecycle: LONG/SHORT, stop exit, TP1 reached, TP2 reached. 2. Enumerate every contiguous run of trades (in open order). Its window starts `lead_bars` before the SWEEP that founded its first trade and ends on the bar after its last close. 3. Pick the run that satisfies the most HARD criteria (trade, LONG, SHORT, stop, TP1, TP2), then the PREFERENCE (>= 2 trades), then the fewest bars, then the earliest start. 4. Verify by a plain backtest of the cut slice that the engine reproduces the same trades (opened_at, dir
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): choose_window -> _row_at_or_before -> satisfied -> unavailable [i] -> write_slice [i] -> window_trades [i]
- Called from: scripts.governance.semantic_os_trade_window:main

CODE (only these functions are under review; STUBS are context only)
### semantics.integration.select_window:choose_window  (src/semantics/integration/select_window.py:114-130)
  114| def choose_window(trades: Sequence[EngineTrade], stamps: Sequence[datetime], sweeps: Sequence[datetime],
  115|                   lead_bars: int, grid: int = 1) -> Optional[Window]:
  116|     best: Optional[Window] = None
  117|     best_key = None
  118|     for i in range(len(trades)):
  119|         sweep_before = [s for s in sweeps if s <= trades[i].opened_at]
  120|         anchor = sweep_before[-1] if sweep_before else trades[i].opened_at
  121|         start = max(0, _row_at_or_before(stamps, anchor) - lead_bars)
  122|         start -= start % max(1, grid)
  123|         for j in range(i, len(trades)):
  124|             end = min(len(stamps) - 1, _row_at_or_before(stamps, trades[j].closed_at) + 1)
  125|             got = satisfied(trades[i:j + 1])
  126|             hard = sum(1 for c in got if c in HARD)
  127|             key = (-hard, -int("multiple_trades" in got), end - start, start)
  128|             if best_key is None or key < best_key:
  129|                 best, best_key = Window(i, j, start, end, got), key
  130|     return best

### semantics.integration.select_window:_row_at_or_before  (src/semantics/integration/select_window.py:95-103)
   95| def _row_at_or_before(stamps: Sequence[datetime], ts: datetime) -> int:
   96|     lo, hi = 0, len(stamps) - 1
   97|     while lo < hi:
   98|         mid = (lo + hi + 1) // 2
   99|         if stamps[mid] <= ts:
  100|             lo = mid
  101|         else:
  102|             hi = mid - 1
  103|     return lo

### semantics.integration.select_window:satisfied  (src/semantics/integration/select_window.py:106-111)
  106| def satisfied(trades: Sequence[EngineTrade]) -> list[str]:
  107|     tags = set().union(*(t.lifecycle for t in trades)) if trades else set()
  108|     found = [c for c in HARD if c in tags]
  109|     if len(trades) >= 2:
  110|         found.append("multiple_trades")
  111|     return found

### semantics.integration.select_window:unavailable  (src/semantics/integration/select_window.py:133-138)
  133| def unavailable(trades: Sequence[EngineTrade], window: Window) -> list[str]:
  134|     """Criteria the chosen window lacks, split by whether ANY run of the corpus could have them."""
  135|     corpus_has = set(satisfied(trades))
  136|     missing = [c for c in HARD + PREFERENCE if c not in window.satisfied]
  137|     return [f"{c} ({'not in the corpus' if c not in corpus_has else 'cannot coexist with the higher-ranked criteria in a smaller window'})"
  138|             for c in missing]

### semantics.integration.select_window:write_slice  (src/semantics/integration/select_window.py:141-161)
  141| def write_slice(corpus: Path, start_row: int, end_row: int, out_dir: Path) -> Path:
  142|     """Copy rows [start_row, end_row] verbatim (header kept). Name XAUUSD_W<start>-to-<end>.csv.
  143| 
  144|     Never overwrites a file with different content (it may carry a clock declaration for its sha):
  145|     a different cut on the same dates gets `-r<start_row>` before the suffix (no extra underscore,
  146|     so the last-underscore symbol parser still reads XAUUSD)."""
  147|     from data_ingestion.corpus_store import load as _corpus_load   # CH-corpus-ssot
  148| 
  149|     lines = _corpus_load(corpus, sequence_check=False).text.splitlines()
  150|     header, rows = lines[0], lines[1 + start_row: 2 + end_row]
  151|     first = rows[0].split(",", 1)[0][:10]
  152|     last = rows[-1].split(",", 1)[0][:10]
  153|     text = "\n".join([header, *rows]) + "\n"
  154|     path = Path(out_dir) / f"XAUUSD_W{first}-to-{last}.csv"
  155|     if path.exists() and path.read_text(encoding="utf-8") != text:
  156|         path = Path(out_dir) / f"XAUUSD_W{first}-to-{last}-r{start_row}.csv"
  157|         if path.exists() and path.read_text(encoding="utf-8") != text:
  158|             raise FileExistsError(f"{path} exists with different content")
  159|     if not path.exists():
  160|         path.write_text(text, encoding="utf-8")
  161|     return path
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): window_trades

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

