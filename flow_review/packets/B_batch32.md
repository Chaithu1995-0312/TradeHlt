
============================== PACKET B-0283 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0283 (tier B) - root research.mother_range.__main__:main
- Intended behaviour (spec):
  [research.mc_kit] (authority: src/research/mc_kit/stats.py module docstring)
  - trade_stats returns {n, gross_mean, net_mean, win_rate, pf} from y_R_gross / y_R_net rows and replaces byte-identical copies in the sujan_crt and mother_range drivers.
  - arm_cells replaces computationally identical agree/disagree cell bodies (same four statistics per side, same null/zero handling), proven equal by a parity floor.
  - sign() is the shared >/</0/None classifier used by the asymmetry, magnitude and mother_range contracts.
  [research.mother_range.__main__] (authority: src/research/mother_range/__main__.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - python -m research.mother_range --out results/mother_range/mc_mrange_xauusd_m15_v1
  [research.mother_range.driver] (authority: src/research/mother_range/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Single-pass mother-range measurement. Bindings = MC-MRANGE-XAUUSD-M15-V1.
  - Geometry is frozen. Do not retune after seeing y.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> load_bars -> _signal -> _walk -> walk_horizon -> exit_kind -> trade_stats
- Called from: research.sujan_crt.driver:_row, research.sujan_crt.driver:_walk, research.sujan_crt.driver:run
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.mother_range.__main__:main  (src/research/mother_range/__main__.py:10-18)
   10| def main() -> int:
   11|     p = argparse.ArgumentParser(description="MC-MRANGE-XAUUSD-M15-V1 single-pass holdout")
   12|     p.add_argument("--corpus", default=str(CORPUS))
   13|     p.add_argument("--out", default="results/mother_range/mc_mrange_xauusd_m15_v1")
   14|     args = p.parse_args()
   15|     report = run(Path(args.corpus))
   16|     write_report(report, Path(args.out))
   17|     print(f"verdict={report['verdict']} holdout_n={report['holdout']['n']}")
   18|     return 0

### research.mother_range.driver:run  (src/research/mother_range/driver.py:63-171)
   63| def run(
   64|     corpus: Path = CORPUS,
   65|     *,
   66|     instrument: str = "XAUUSD",
   67|     holdout_start: datetime = HOLDOUT_START,
   68| ) -> dict[str, Any]:
   69|     admitted = corpus_load(corpus, instrument)   # SSOT: identity + sequence check + bytes
   70|     bars = load_bars(admitted)
   71|     detected = detect_inside_close_entries(bars, calendar=admitted.calendar)
   72|     adverse = AdverseFill(stop_slippage=0.09, model_gaps=True)
   73| 
   74|     ledger: list[dict[str, Any]] = []
   75|     open_until = -1
   76|     suppressed = 0
   77|     for ev in detected:
   78|         if ev.entry_index <= open_until:
   79|             suppressed += 1
   80|             continue
   81|         sig = _signal(ev, instrument)
   82|         out = _walk(sig, bars, adverse)
   83|         if out is None:
   84|             continue
   85|         open_until = ev.entry_index + out.duration_candles
   86|         split = "holdout" if ev.timestamp >= holdout_start else "train"
   87|         net = _XAU_COST.net_rr(
   88|             out.rr_achieved, ev.entry, ev.risk,
   89|             exit_kind=_exit_kind(out.outcome), direction=ev.direction,
   90|         )
   91|         ledger.append({
   92|             "split": split,
   93|             "timestamp": ev.timestamp.isoformat(sep=" "),
   94|             "entry_index": ev.entry_index,
   95|             "direction": ev.direction,
   96|             "entry": ev.entry,
   97|             "sl": ev.sl,
   98|             "tp": ev.tp,
   99|             "risk": ev.risk,
  100|             "inside_score": ev.inside_score,
  101|             "y_R_gross": out.rr_achieved,
  102|             "y_R_net": net,
  103|             "outcome": out.outcome,
  104|             "duration": out.duration_candles,
  105|             "mfe": out.mfe,
  106|             "mae": out.mae,
  107|         })
  108| 
  109|     holdout = [r for r in ledger if r["split"] == "holdout"]
  110|     train = [r for r in ledger if r["split"] == "train"]
  111| 
  112|     long_only_rows = []
  113|     for r in holdout:
  114|         ev_dir = "long"
  115|         risk = float(r["risk"])
  116|         entry = float(r["entry"])
  117|         tp_dist = abs(float(r["tp"]) - entry)
  118|         sig = Signal(
  119|             instrument=instrument,
  120|             timestamp=datetime.fromisoformat(r["timestamp"].replace(" ", "T")[:19]),
  121|             entry_index=int(r["entry_index"]),
  122|             direction=ev_dir,
  123|             entry=entry,
  124|             sl_atr_mult=1.0,
  125|             tp_atr_mult=tp_dist / risk if risk else 1.0,
  126|             atr=risk,
  127|             meta={"control": "long_only"},
  128|         )
  129|         out = _walk(sig, bars, adverse)
  130|         if out is None:
  131|             continue
  132|         long_only_rows.append(out.rr_achieved)
  133| 
  134|     lo_mean = (sum(long_only_rows) / len(long_only_rows)) if long_only_rows else None
  135|     h = _stats(holdout)
  136|     gate = {
  137|         "n_ge_30": h["n"] >= 30,
  138|         "net_mean_gt_0": bool(h["net_mean"] is not None and h["net_mean"] > 0),
  139|         "pf_gt_1": bool(h["pf"] is not None and h["pf"] > 1),
  140|         "beats_long_only": bool(
  141|             h["gross_mean"] is not None and lo_mean is not None and h["gross_mean"] > lo_mean
  142|         ),
  143|     }
  144|     promote = all(gate.values())
  145|     if h["n"] < 30:
  146|         verdict = "INSUFFICIENT"
  147|     elif promote:
  148|         verdict = "DIAGNOSTIC_PASS_NOT_ECONOMIC"
  149|     else:
  150|         verdict = "REJECT"
  151| 
  152|     return {
  153|         "contract_id": CONTRACT_ID,
  154|         "sem_id": SEM_ID,
  155|         "corpus": Path(admitted.path).as_posix(),
  156|         "corpus_sha256": admitted.sha256,
  157|         "dataset_id": admitted.dataset_id,
  158|         "corpus_provenance": admitted.provenance(),
  159|         "holdout_start": holdout_start.isoformat(sep=" "),
  160|         "detected": len(detected),
  161|         "suppressed_one_open": suppressed,
  162|         "ledger_n": len(ledger),
  163|         "train": _stats(train),
  164|         "holdout": h,
  165|         "long_only_holdout_gross_mean": lo_mean,
  166|         "long_only_n": len(long_only_rows),
  167|         "gate": gate,
  168|         "verdict": verdict,
  169|         "economic_claims_allowed": False,
  170|         "ledger": ledger,
  171|     }

### research.mother_range.driver:_signal  (src/research/mother_range/driver.py:39-56)
   39| def _signal(entry: InsideCloseEntry, instrument: str) -> Signal:
   40|     return Signal(
   41|         instrument=instrument,
   42|         timestamp=entry.timestamp,
   43|         entry_index=entry.entry_index,
   44|         direction=entry.direction,
   45|         entry=entry.entry,
   46|         sl_atr_mult=1.0,
   47|         tp_atr_mult=abs(entry.tp - entry.entry) / entry.risk,
   48|         atr=entry.risk,
   49|         meta={
   50|             "inside_score": entry.inside_score,
   51|             "mother_high": entry.mother_high,
   52|             "mother_low": entry.mother_low,
   53|             "sem_id": SEM_ID,
   54|             "contract_id": CONTRACT_ID,
   55|         },
   56|     )

### research.mc_kit.trade:walk_horizon  (src/research/mc_kit/trade.py:23-37)
   23| def walk_horizon(
   24|     sig: Signal,
   25|     bars: Sequence[Any],
   26|     *,
   27|     horizon_bars: int,
   28|     adverse: AdverseFill,
   29|     exit_model: str = "intrabar_fixed",
   30| ) -> Any | None:
   31|     """Forward-walk `sig` over up to `horizon_bars` bars strictly after its entry; `None` if none
   32|     remain (the walk cannot resolve past the end of the corpus)."""
   33|     future = [b for b in bars if b.index > sig.entry_index][:horizon_bars]
   34|     if not future:
   35|         return None
   36|     return forward_walk(sig, future, max_forward=horizon_bars, exit_model=exit_model,
   37|                         adverse_fill=adverse)

### research.mc_kit.trade:exit_kind  (src/research/mc_kit/trade.py:40-48)
   40| def exit_kind(outcome: str) -> str:
   41|     """`Outcome.outcome` ('TP_HIT'|'SL_HIT'|anything else) -> the 3-value exit-kind vocabulary
   42|     `ComponentCostModel.net_rr(exit_kind=...)` expects. Anything not TP_HIT/SL_HIT is TIMEOUT —
   43|     matches every replaced call site exactly (never raises on an unrecognised outcome)."""
   44|     if outcome == "SL_HIT":
   45|         return "SL_HIT"
   46|     if outcome == "TP_HIT":
   47|         return "TP_HIT"
   48|     return "TIMEOUT"

### research.mc_kit.stats:trade_stats  (src/research/mc_kit/stats.py:23-46)
   23| def trade_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
   24|     """{n, gross_mean, net_mean, win_rate, pf} from `y_R_gross`/`y_R_net` on each row.
   25| 
   26|     `pf` (gross profit / gross |loss|) is `inf` when there are wins and no losses, `0.0` when
   27|     there are neither — matches both replaced copies exactly. `{"n": 0, ...: None}` on empty
   28|     input (never a ZeroDivisionError).
   29|     """
   30|     n = len(rows)
   31|     if n == 0:
   32|         return {"n": 0, "gross_mean": None, "net_mean": None, "win_rate": None, "pf": None}
   33|     gross = [float(r["y_R_gross"]) for r in rows]
   34|     net = [float(r["y_R_net"]) for r in rows]
   35|     wins = [g for g in gross if g > 0]
   36|     losses = [g for g in gross if g < 0]
   37|     gp = sum(wins)
   38|     gl = abs(sum(losses))
   39|     pf = (gp / gl) if gl > 0 else (float("inf") if gp > 0 else 0.0)
   40|     return {
   41|         "n": n,
   42|         "gross_mean": sum(gross) / n,
   43|         "net_mean": sum(net) / n,
   44|         "win_rate": sum(1 for g in gross if g > 0) / n,
   45|         "pf": pf,
   46|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.mother_range.driver:write_report  src/research/mother_range/driver.py:174  `def write_report(report: dict[str, Any], out_dir: Path) -> None:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.mother_range.geometry:detect_inside_close_entries  src/research/mother_range/geometry.py:92  `def detect_inside_close_entries(`  - Causal entries. Decision uses only bars at or before C2.
- research.mc_kit.bars:load_bars  src/research/mc_kit/bars.py:39  `def load_bars(`  - Turn the authoritative corpus into `[bar_cls(...), ...]`, index-stamped.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): load_bars, _walk

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], ?.provenance[2], research.contracts.Signal, research.measurement.forward_walk.AdverseFill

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


============================== PACKET B-0284 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0284 (tier B) - root research.mother_range.__main__:main
- Intended behaviour (spec):
  [research.mother_range.driver] (authority: src/research/mother_range/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Single-pass mother-range measurement. Bindings = MC-MRANGE-XAUUSD-M15-V1.
  - Geometry is frozen. Do not retune after seeing y.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_report
- Called from: research.mother_range.__main__:main
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.mother_range.driver:write_report  (src/research/mother_range/driver.py:174-213)
  174| def write_report(report: dict[str, Any], out_dir: Path) -> None:
  175|     out_dir.mkdir(parents=True, exist_ok=True)
  176|     slim = {k: v for k, v in report.items() if k != "ledger"}
  177|     (out_dir / "metrics.json").write_text(json.dumps(slim, indent=2), encoding="utf-8")
  178|     (out_dir / "ledger.jsonl").write_text(
  179|         "\n".join(json.dumps(r) for r in report["ledger"]) + ("\n" if report["ledger"] else ""),
  180|         encoding="utf-8",
  181|     )
  182|     split_manifest = {
  183|         "scheme": "single_holdout_chronologic",
  184|         "holdout_start": report["holdout_start"],
  185|         "embargo_bars": 96,
  186|         "purge_horizon": HORIZON_BARS,
  187|         "f086_stride_holdout_spent": False,
  188|     }
  189|     (out_dir / "split_manifest.json").write_text(
  190|         json.dumps(split_manifest, indent=2), encoding="utf-8",
  191|     )
  192|     md = [
  193|         "# MC-MRANGE-XAUUSD-M15-V1 holdout measurement",
  194|         "",
  195|         f"**Verdict:** {report['verdict']}",
  196|         f"**Economic claims allowed:** {report['economic_claims_allowed']}",
  197|         f"**Holdout start:** `{report['holdout_start']}`",
  198|         "",
  199|         f"- detected (pre one-open): {report['detected']}",
  200|         f"- suppressed one-open: {report['suppressed_one_open']}",
  201|         f"- train n: {report['train']['n']}",
  202|         f"- holdout n: {report['holdout']['n']}",
  203|         f"- holdout gross mean: {report['holdout']['gross_mean']}",
  204|         f"- holdout net mean: {report['holdout']['net_mean']}",
  205|         f"- holdout win rate: {report['holdout']['win_rate']}",
  206|         f"- holdout PF: {report['holdout']['pf']}",
  207|         f"- long_only holdout gross mean: {report['long_only_holdout_gross_mean']}",
  208|         f"- gate: {report['gate']}",
  209|         "",
  210|         "Train expectancy is diagnostic and does not gate. No retune. Not production.",
  211|         "",
  212|     ]
  213|     (out_dir / "report.md").write_text("\n".join(md), encoding="utf-8")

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


============================== PACKET B-0285 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0285 (tier B) - root research.evidence.mother_range_prior:main
- Intended behaviour (spec):
  [research.mc_kit] (authority: src/research/mc_kit/stats.py module docstring)
  - trade_stats returns {n, gross_mean, net_mean, win_rate, pf} from y_R_gross / y_R_net rows and replaces byte-identical copies in the sujan_crt and mother_range drivers.
  - arm_cells replaces computationally identical agree/disagree cell bodies (same four statistics per side, same null/zero handling), proven equal by a parity floor.
  - sign() is the shared >/</0/None classifier used by the asymmetry, magnitude and mother_range contracts.
  [research.evidence.mother_range_prior] (authority: src/research/evidence/mother_range_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-MRPRIOR-XAUUSD-M15-V1 — sparse mother-range inside signal x FM-054 trend prior.
  - Object frozen in docs/research/mother_range_prior_object.md. Do not retune PRIMARY after seeing y. P-EVID-01: the sparse independent SIGNAL is the causal SEM-026 mother inside-close entry set (not every-bar x side, the F-092/F-093 grain that collapsed); the prior is the SEM-028 agree rule. Not SEM-026 trade ledger (no walk, no SL/TP).
  [research.mother_range.geometry] (authority: src/research/mother_range/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - t=0 mother-range inside-close geometry (SEM-026).
  - No CRT engine. No TradeLib. No outcomes. Thresholds are frozen in docs/research/mother_range_trade_object.md / MC-MRANGE-XAUUSD-M15-V1.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): detect_inside_close_entries -> build_calendar_blocks -> _floor_4h -> split_rows [i] -> arm_cells [i] -> _mean -> verdict [i] -> fingerprint [i]
- Called from: research.evidence.mother_range_prior:measure, research.evidence.mother_range_prior:run, research.evidence.mother_range_prior:unit_rows, research.mother_range.driver:run
KNOWN (already recorded - do NOT re-report these):
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-094: Sparse mother-range inside signal plus trend prior (SEM-030) is underpowered on holdout; the honest result is INSUFFICIENT, not a retune

CODE (only these functions are under review; STUBS are context only)
### research.mother_range.geometry:detect_inside_close_entries  (src/research/mother_range/geometry.py:92-147)
   92| def detect_inside_close_entries(
   93|     bars: Sequence[Bar],
   94|     *,
   95|     lookback: int = LOOKBACK,
   96|     atr_mult: float = ATR_MULT,
   97|     calendar=None,
   98| ) -> list[InsideCloseEntry]:
   99|     """Causal entries. Decision uses only bars at or before C2."""
  100|     blocks = build_calendar_blocks(bars, calendar)
  101|     if len(blocks) < lookback + 2:
  102|         return []
  103|     entries: list[InsideCloseEntry] = []
  104|     for i in range(lookback, len(blocks) - 1):
  105|         mother = blocks[i]
  106|         test = blocks[i + 1]
  107|         r1 = mother.high - mother.low
  108|         if r1 <= 0:
  109|             continue
  110|         prior = [blocks[j].high - blocks[j].low for j in range(i - lookback, i)]
  111|         thresh = atr_mult * (sum(prior) / lookback)
  112|         if r1 <= thresh:
  113|             continue
  114|         c2 = test.last_close
  115|         if c2 < mother.low or c2 > mother.high:
  116|             continue
  117|         score = (c2 - mother.low) / r1
  118|         if score == 0.5:
  119|             continue
  120|         if score < 0.5:
  121|             direction = "long"
  122|             sl = mother.low
  123|             tp = mother.high
  124|         else:
  125|             direction = "short"
  126|             sl = mother.high
  127|             tp = mother.low
  128|         risk = abs(c2 - sl)
  129|         if risk <= 0:
  130|             continue
  131|         entries.append(
  132|             InsideCloseEntry(
  133|                 entry_index=test.end_index,
  134|                 timestamp=test.last_ts,
  135|                 direction=direction,
  136|                 entry=c2,
  137|                 sl=sl,
  138|                 tp=tp,
  139|                 risk=risk,
  140|                 inside_score=score,
  141|                 mother_high=mother.high,
  142|                 mother_low=mother.low,
  143|                 mother_range=r1,
  144|                 big_threshold=thresh,
  145|             )
  146|         )
  147|     return entries

### research.mother_range.geometry:build_calendar_blocks  (src/research/mother_range/geometry.py:65-89)
   65| def build_calendar_blocks(bars: Sequence[Bar], calendar=None) -> list[_Block]:
   66|     if not bars:
   67|         return []
   68|     groups: dict[datetime, list[Bar]] = {}
   69|     order: list[datetime] = []
   70|     for b in bars:
   71|         key = _floor_4h(b.timestamp, calendar)
   72|         if key not in groups:
   73|             groups[key] = []
   74|             order.append(key)
   75|         groups[key].append(b)
   76|     out: list[_Block] = []
   77|     for key in order:
   78|         chunk = groups[key]
   79|         out.append(
   80|             _Block(
   81|                 start_index=chunk[0].index,
   82|                 end_index=chunk[-1].index,
   83|                 high=max(x.high for x in chunk),
   84|                 low=min(x.low for x in chunk),
   85|                 last_close=chunk[-1].close,
   86|                 last_ts=chunk[-1].timestamp,
   87|             )
   88|         )
   89|     return out

### research.mother_range.geometry:_floor_4h  (src/research/mother_range/geometry.py:55-62)
   55| def _floor_4h(ts: datetime, calendar=None) -> datetime:
   56|     """4h block start. Bars are canonical UTC; `calendar` (features.market_calendar) cuts the
   57|     block on the instrument's market-day wall time (key stays in the wall frame — blocks are
   58|     only grouped and ordered, never compared to a UTC label). None = UTC grid."""
   59|     if calendar is not None:
   60|         ts = calendar.wall(ts)
   61|     hour = (ts.hour // 4) * 4
   62|     return ts.replace(hour=hour, minute=0, second=0, microsecond=0)

### research.evidence.mother_range_prior:split_rows  (src/research/evidence/mother_range_prior.py:100-119)
  100| def split_rows(rows: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:
  101|     embargo = timedelta(minutes=_BAR_MINUTES * EMBARGO_BARS)
  102|     purge = timedelta(minutes=_BAR_MINUTES * HORIZON_BARS)
  103|     train_last = HOLDOUT_START - max(embargo, purge)
  104|     train = [r for r in rows if r["ts"] <= train_last]
  105|     hold = [r for r in rows if r["ts"] >= HOLDOUT_START]
  106|     dropped = [r for r in rows if train_last < r["ts"] < HOLDOUT_START]
  107|     manifest = {
  108|         "holdout_start": HOLDOUT_START.isoformat(sep=" "),
  109|         "train_last_allowed": train_last.isoformat(sep=" "),
  110|         "embargo_bars": EMBARGO_BARS,
  111|         "purge_horizon_bars": HORIZON_BARS,
  112|         "n_train": len(train),
  113|         "n_holdout": len(hold),
  114|         "n_embargo_dropped": len(dropped),
  115|         "f086_stride_spent": False,
  116|         "sem030_primary_not_retuned": True,
  117|         "sparse_signal_is_sem026_entries": True,
  118|     }
  119|     return train, hold, manifest

### research.mc_kit.stats:arm_cells  (src/research/mc_kit/stats.py:57-95)
   57| def arm_cells(rows: list[dict[str, Any]], y_key: str) -> dict[str, Any]:
   58|     """Split `rows` by their `"agree"` field into agree/disagree cells over `row[y_key]`.
   59| 
   60|     Per cell: n, mean, P(y>0), E[y | y>0]. Rows whose `y_key` is `None` count toward
   61|     `n_null_y` and are dropped from both cells; rows whose `"agree"` is `None` count toward
   62|     `n_trend_zero_or_unknown` and are likewise dropped. `contrast` = agree.mean - disagree.mean,
   63|     `None` if either is undefined.
   64|     """
   65|     agree_xs: list[float] = []
   66|     disag_xs: list[float] = []
   67|     n_zero = 0
   68|     n_null_y = 0
   69|     for r in rows:
   70|         y = r.get(y_key)
   71|         if y is None:
   72|             n_null_y += 1
   73|             continue
   74|         if r.get("agree") is None:
   75|             n_zero += 1
   76|             continue
   77|         (agree_xs if r["agree"] else disag_xs).append(float(y))
   78|     ea, ed = _mean(agree_xs), _mean(disag_xs)
   79|     return {
   80|         "agree": {
   81|             "n": len(agree_xs),
   82|             "mean": ea,
   83|             "p_gt_0": (sum(1 for x in agree_xs if x > 0) / len(agree_xs)) if agree_xs else None,
   84|             "e_given_gt_0": _mean([x for x in agree_xs if x > 0]),
   85|         },
   86|         "disagree": {
   87|             "n": len(disag_xs),
   88|             "mean": ed,
   89|             "p_gt_0": (sum(1 for x in disag_xs if x > 0) / len(disag_xs)) if disag_xs else None,
   90|             "e_given_gt_0": _mean([x for x in disag_xs if x > 0]),
   91|         },
   92|         "contrast": None if ea is None or ed is None else ea - ed,
   93|         "n_trend_zero_or_unknown": n_zero,
   94|         "n_null_y": n_null_y,
   95|     }

### research.mc_kit.stats:_mean  (src/research/mc_kit/stats.py:49-54)
   49| def _mean(xs: list[float]) -> Optional[float]:
   50|     """`statistics.mean` (exact fraction-based summation), matching
   51|     `research.evidence.queries._mean` exactly — NOT naive `sum(xs)/len(xs)`, which can differ in
   52|     the last bit on real data (caught by the Phase-3 end-to-end byte-identity gate on
   53|     `mother_range_prior`, not by a small synthetic unit test — see test_mc_kit.py)."""
   54|     return statistics.mean(xs) if xs else None

### research.evidence.mother_range_prior:verdict  (src/research/evidence/mother_range_prior.py:122-129)
  122| def verdict(train_c: dict, hold_c: dict) -> str:
  123|     if hold_c["agree"]["n"] < 30 or hold_c["disagree"]["n"] < 30:
  124|         return "INSUFFICIENT"
  125|     if _sign(train_c["contrast"]) is None or _sign(hold_c["contrast"]) is None:
  126|         return "INSUFFICIENT"
  127|     if _sign(train_c["contrast"]) == _sign(hold_c["contrast"]):
  128|         return "DIAGNOSTIC_PASS"
  129|     return "DIAGNOSTIC_FAIL"

### research.evidence.mother_range_prior:fingerprint  (src/research/evidence/mother_range_prior.py:132-150)
  132| def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:
  133|     h = hashlib.sha256(corpus_fingerprint_prefix(corpus) + f"{CONTRACT_ID}|".encode())
  134|     for r in rows:
  135|         c = r["y_mfe_r"]
  136|         v = f"{r['instrument']}|{r['decision_ts']}|{r['side']}|" + (
  137|             f"{float(c):.10f}" if c is not None else "None"
  138|         )
  139|         h.update(v.encode())
  140|     return {
  141|         "contract_id": CONTRACT_ID,
  142|         "n": len(rows),
  143|         "sha256": h.hexdigest(),
  144|         "dataset_id": corpus.dataset_id,
  145|         "corpus_sha256": corpus.sha256,
  146|         "population_hash_inputs": [
  147|             "dataset_id", "corpus_sha256", "contract_id",
  148|             "instrument", "entry_ts", "side", "y_mfe_r",
  149|         ],
  150|     }
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.asymmetry_contract:corpus_fingerprint_prefix  src/research/evidence/asymmetry_contract.py:35  `def corpus_fingerprint_prefix(corpus: AdmittedCorpus) -> bytes:`  - The corpus identity every population fingerprint hashes FIRST, so the declared

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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


============================== PACKET B-0286 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0286 (tier B) - root research.mt5_cost_calibration:CostCalibrationConfig.from_dict
- Intended behaviour (spec):
  [research.mt5_cost_calibration] (authority: src/research/mt5_cost_calibration.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mt5_cost_calibration ================================================================================ READ-ONLY MT5 broker cost extraction for XAUUSD (ZONE-X programme, item O-1).
  - ZONE-X (external spec, `ZONE-X-SPEC-v0.8.md`, not part of the Tradelatest governed pipeline) assumed a round-trip trading cost of `c = 0.07 ATR/side` ($0.51/oz/side at the spec's own test-year median ATR) and flagged that number as NEVER VERIFIED and now BLOCKING (spec §8). This module pulls the four real components from a locally running MT5 terminal so `c` stops being an estimate:
  - 1. spread (ask - bid), tick-level, aggregated by hour-of-day (UTC) 2. commission per lot per side, from real historical deal records 3. slippage (requested vs filled price), split by order type -- STOP orders are the metric that matters here, since every ZONE-X barrier is a stop order and the spec measured 29% of bars gapping from the prior close 4. swap/rollover, from the symbol's contract spec
  - Authority: RESEARCH_ONLY. Standalone diagnostic -- does not touch production config, ACTIVE_VERSION, the promotion pipeline, or any governed engine.
  - Never fabricates a number: every quantity carries an explicit `Status` -- MEASURED / INSUFFICIENT_DATA / UNKNOWN. Commission and stop-order slippage need real trade history the account may not have yet; those degrade honestly instead of silently defaulting to 0. See `docs/governance/EPISTEMIC_INTEGRITY.md`'s "write UNKNOWN, never invent" doctrine (this module is outside that governance tree but follows the same discipline by request).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CostCalibrationConfig.from_dict -> MT5CostReader.__init__ [i] -> _require_mt5 -> extract_spread_by_hour [i] -> MT5CostReader.copy_ticks_range_chunked [i] -> MT5CostReader._shift
- Called from: research.mt5_cost_calibration:extract_commission, research.mt5_cost_calibration:extract_slippage, research.mt5_cost_calibration:extract_swap, scripts.research.xauusd_mt5_cost_calibration:main

CODE (only these functions are under review; STUBS are context only)
### research.mt5_cost_calibration:CostCalibrationConfig.from_dict  (src/research/mt5_cost_calibration.py:133-152)
  133|     def from_dict(cls, d: dict) -> "CostCalibrationConfig":
  134|         from config_layer.strict_config import require_all
  135|         k = require_all(
  136|             d,
  137|             ["symbol", "tick_lookback_days", "history_lookback_days", "tick_chunk_days",
  138|              "min_stop_fills_for_confidence", "out_dir", "server_utc_offset_hours"],
  139|             section_name="mt5_cost_calibration", consumer="CostCalibrationConfig",
  140|         )
  141|         return cls(
  142|             symbol=str(k["symbol"]),
  143|             tick_lookback_days=int(k["tick_lookback_days"]),
  144|             history_lookback_days=int(k["history_lookback_days"]),
  145|             tick_chunk_days=int(k["tick_chunk_days"]),
  146|             min_stop_fills_for_confidence=int(k["min_stop_fills_for_confidence"]),
  147|             out_dir=Path(k["out_dir"]),
  148|             server_utc_offset_hours=(
  149|                 None if k["server_utc_offset_hours"] is None
  150|                 else float(k["server_utc_offset_hours"])
  151|             ),
  152|         )

### research.mt5_cost_calibration:extract_spread_by_hour  (src/research/mt5_cost_calibration.py:302-344)
  302| def extract_spread_by_hour(
  303|     reader: MT5CostReader,
  304|     symbol: str,
  305|     date_from: _dt.datetime,
  306|     date_to: _dt.datetime,
  307|     *,
  308|     chunk_days: int = 1,
  309| ) -> SpreadResult:
  310|     """Ask-bid spread grouped by hour-of-day (UTC), median AND p90 per hour --
  311|     the tail matters because that is where stop-order fills happen, not the
  312|     advertised/mean figure. Needs no trade history -- ticks only."""
  313|     _require_mt5()
  314|     window = (date_from.isoformat(), date_to.isoformat())
  315|     ticks = reader.copy_ticks_range_chunked(symbol, date_from, date_to, chunk_days=chunk_days)
  316|     if not ticks:
  317|         return SpreadResult(
  318|             status=Status.INSUFFICIENT_DATA,
  319|             hourly=None,
  320|             overall_median_usd=None,
  321|             overall_p90_usd=None,
  322|             n_ticks_total=0,
  323|             window=window,
  324|             note=f"copy_ticks_range returned 0 valid quote ticks for {symbol} over the requested window.",
  325|         )
  326|     df = pd.DataFrame(ticks)
  327|     df["spread"] = df["ask"] - df["bid"]
  328|     df["hour_utc"] = pd.to_datetime(df["time"], unit="s", utc=True).dt.hour
  329| 
  330|     grouped = df.groupby("hour_utc")["spread"].agg(
  331|         n_ticks="count", median_spread_usd="median", mean_spread_usd="mean",
  332|         p90_spread_usd=lambda s: float(np.percentile(s, 90)),
  333|     )
  334|     hourly = grouped.reindex(range(24)).reset_index().rename(columns={"index": "hour_utc"})
  335|     hourly["n_ticks"] = hourly["n_ticks"].fillna(0).astype(int)
  336| 
  337|     return SpreadResult(
  338|         status=Status.MEASURED,
  339|         hourly=hourly,
  340|         overall_median_usd=float(df["spread"].median()),
  341|         overall_p90_usd=float(np.percentile(df["spread"], 90)),
  342|         n_ticks_total=int(len(df)),
  343|         window=window,
  344|     )

### research.mt5_cost_calibration:MT5CostReader.copy_ticks_range_chunked  (src/research/mt5_cost_calibration.py:180-220)
  180|     def copy_ticks_range_chunked(
  181|         self,
  182|         symbol: str,
  183|         date_from: _dt.datetime,
  184|         date_to: _dt.datetime,
  185|         *,
  186|         chunk_days: int = 1,
  187|     ) -> list[dict]:
  188|         """Tick history for UTC [date_from, date_to), chunked by `chunk_days`
  189|         to bound per-call IPC/memory cost. Keeps only valid quote ticks
  190|         (bid > 0 and ask > 0 and ask >= bid) -- filtering on raw field values
  191|         rather than TICK_FLAG bits, since MT5 always carries the current
  192|         bid/ask pair on every tick even when only one side just changed;
  193|         flag-bit filtering would systematically undercount valid ticks.
  194|         `time` is normalized to true UTC via the adapter's offset. A chunk
  195|         returning None/empty (weekend, market closed) is skipped, not an
  196|         error -- only a fully empty window escalates to INSUFFICIENT_DATA at
  197|         the caller."""
  198|         off = self._mt5a.server_utc_offset
  199|         out: list[dict] = []
  200|         cursor = date_from
  201|         step = _dt.timedelta(days=max(1, chunk_days))
  202|         while cursor < date_to:
  203|             chunk_end = min(cursor + step, date_to)
  204|             raw = mt5.copy_ticks_range(
  205|                 symbol, self._shift(cursor), self._shift(chunk_end), mt5.COPY_TICKS_ALL
  206|             )
  207|             if raw is not None and len(raw):
  208|                 for t in raw:
  209|                     bid = float(t["bid"])
  210|                     ask = float(t["ask"])
  211|                     if bid > 0 and ask > 0 and ask >= bid:
  212|                         out.append(
  213|                             {
  214|                                 "time": int(t["time"]) - off,
  215|                                 "bid": bid,
  216|                                 "ask": ask,
  217|                             }
  218|                         )
  219|             cursor = chunk_end
  220|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): MT5CostReader.__init__, _require_mt5, MT5CostReader._shift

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


============================== PACKET B-0287 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0287 (tier B) - root research.mt5_cost_calibration:extract_commission
- Intended behaviour (spec):
  [research.mt5_cost_calibration] (authority: src/research/mt5_cost_calibration.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mt5_cost_calibration ================================================================================ READ-ONLY MT5 broker cost extraction for XAUUSD (ZONE-X programme, item O-1).
  - ZONE-X (external spec, `ZONE-X-SPEC-v0.8.md`, not part of the Tradelatest governed pipeline) assumed a round-trip trading cost of `c = 0.07 ATR/side` ($0.51/oz/side at the spec's own test-year median ATR) and flagged that number as NEVER VERIFIED and now BLOCKING (spec §8). This module pulls the four real components from a locally running MT5 terminal so `c` stops being an estimate:
  - 1. spread (ask - bid), tick-level, aggregated by hour-of-day (UTC) 2. commission per lot per side, from real historical deal records 3. slippage (requested vs filled price), split by order type -- STOP orders are the metric that matters here, since every ZONE-X barrier is a stop order and the spec measured 29% of bars gapping from the prior close 4. swap/rollover, from the symbol's contract spec
  - Authority: RESEARCH_ONLY. Standalone diagnostic -- does not touch production config, ACTIVE_VERSION, the promotion pipeline, or any governed engine.
  - Never fabricates a number: every quantity carries an explicit `Status` -- MEASURED / INSUFFICIENT_DATA / UNKNOWN. Commission and stop-order slippage need real trade history the account may not have yet; those degrade honestly instead of silently defaulting to 0. See `docs/governance/EPISTEMIC_INTEGRITY.md`'s "write UNKNOWN, never invent" doctrine (this module is outside that governance tree but follows the same discipline by request).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): extract_commission -> _stats -> MT5CostReader.symbol_info [i] -> extract_slippage [i] -> _order_type_classes -> extract_swap [i] -> compute_c_per_side [i] -> _worst
- Called from: inout.mt5_candle_fetcher:MT5CandleFetcher.fetch, inout.mt5_candle_fetcher:MT5CandleFetcher.fetch_recent, scripts.data.mt5_history_probe:symbol_facts, scripts.research.xauusd_mt5_cost_calibration:main, scripts.research.xauusd_mt5_cost_seed_stops:_digits_price

CODE (only these functions are under review; STUBS are context only)
### research.mt5_cost_calibration:extract_commission  (src/research/mt5_cost_calibration.py:347-468)
  347| def extract_commission(
  348|     mt5a: MT5Adapter,
  349|     symbol: str,
  350|     date_from: _dt.datetime,
  351|     date_to: _dt.datetime,
  352| ) -> CommissionResult:
  353|     """Commission per lot per side, from real historical deal records.
  354| 
  355|     Handles both broker forms observed in this repo's history
  356|     (mt5_analytics/MIGRATIONS.md, 2026-06-26): commission folded onto each
  357|     trade leg's own deal ("Case C", e.g. IC Markets Raw) and commission as a
  358|     separate zero-volume deal ("Case B", documented but never yet observed
  359|     live) -- summing `commission` across every deal in a position_id is
  360|     correct under either form.
  361| 
  362|     `status = UNKNOWN` (not INSUFFICIENT_DATA) if the account has zero trade
  363|     history, or every trade deal in the window shows commission == 0.0 --
  364|     that is genuinely ambiguous (a real zero-commission account type, or a
  365|     broker that just doesn't populate the field) and must not be reported as
  366|     a confident $0.00.
  367| 
  368|     If this comes back UNKNOWN/INSUFFICIENT_DATA on a fresh demo: place a
  369|     handful of small trades (any order type) and let them close, then rerun.
  370|     """
  371|     _require_mt5()
  372|     window = (date_from.isoformat(), date_to.isoformat())
  373|     deals = mt5a.history_deals_get(date_from, date_to)
  374|     deals = [d for d in deals if d.get("symbol") == symbol]
  375| 
  376|     if not deals:
  377|         return CommissionResult(
  378|             status=Status.UNKNOWN,
  379|             per_lot_per_side_usd={"n": 0},
  380|             per_oz_usd={"n": 0},
  381|             n_positions=0,
  382|             n_positions_with_commission=0,
  383|             commission_form_observed=None,
  384|             window=window,
  385|             note=f"No historical deals found for {symbol} in the requested window -- "
  386|                  "account has no trade history yet for this symbol.",
  387|         )
  388| 
  389|     by_position: dict[int, list[dict]] = {}
  390|     for d in deals:
  391|         if "position_id" not in d:
  392|             continue
  393|         by_position.setdefault(int(d["position_id"]), []).append(d)
  394| 
  395|     per_side_vals: list[float] = []
  396|     per_lot_side_vals: list[float] = []
  397|     n_with_commission = 0
  398|     saw_case_b = False   # separate zero-volume commission deal
  399|     saw_case_c = False   # commission folded onto a volume>0 leg
  400| 
  401|     for pid, pdeals in by_position.items():
  402|         priced = [d for d in pdeals if "commission" in d and "volume" in d]
  403|         total_commission = sum(float(d["commission"]) for d in priced)
  404|         n_sides = sum(1 for d in priced if float(d["volume"]) > 0)
  405|         entry_volume = sum(
  406|             float(d["volume"])
  407|             for d in priced
  408|             if d.get("entry") == mt5.DEAL_ENTRY_IN
  409|         )
  410|         for d in priced:
  411|             comm = float(d["commission"])
  412|             vol = float(d["volume"])
  413|             if comm != 0.0:
  414|                 if vol == 0.0:
  415|                     saw_case_b = True
  416|                 else:
  417|                     saw_case_c = True
  418|         if total_commission == 0.0:
  419|             continue
  420|         n_with_commission += 1
  421|         if n_sides > 0:
  422|             per_side_vals.append(total_commission / n_sides)
  423|         if entry_volume > 0:
  424|             per_lot_side_vals.append(total_commission / (2.0 * entry_volume))
  425| 
  426|     if n_with_commission == 0:
  427|         return CommissionResult(
  428|             status=Status.UNKNOWN,
  429|             per_lot_per_side_usd={"n": 0},
  430|             per_oz_usd={"n": 0},
  431|             n_positions=len(by_position),
  432|             n_positions_with_commission=0,
  433|             commission_form_observed=None,
  434|             window=window,
  435|             note=f"{len(by_position)} closed position(s) found for {symbol}, but every deal shows "
  436|                  "commission == 0.0. Could be a genuine zero-commission account, or the broker "
  437|                  "simply doesn't populate this field -- treat as UNKNOWN, not $0.00. Cross-check "
  438|                  "against the broker's contract-spec page.",
  439|         )
  440| 
  441|     info = mt5.symbol_info(symbol)
  442|     if info is None or not hasattr(info, "trade_contract_size"):
  443|         raise ConfigKeyMissingError(
  444|             ["trade_contract_size"], section="mt5.symbol_info",
  445|             consumer="extract_commission",
  446|         )
  447|     contract_size = float(info.trade_contract_size)
  448| 
  449|     per_lot_stats = _stats(per_lot_side_vals) if per_lot_side_vals else {"n": 0}
  450|     per_oz_stats = (
  451|         {k: (v / contract_size if k not in ("n",) else v) for k, v in per_lot_stats.items()}
  452|         if per_lot_stats.get("n", 0) > 0
  453|         else {"n": 0}
  454|     )
  455| 
  456|     form = "mixed" if (saw_case_b and saw_case_c) else (
  457|         "case_b_separate" if saw_case_b else ("case_c_folded" if saw_case_c else None)
  458|     )
  459| 
  460|     return CommissionResult(
  461|         status=Status.MEASURED,
  462|         per_lot_per_side_usd=per_lot_stats,
  463|         per_oz_usd=per_oz_stats,
  464|         n_positions=len(by_position),
  465|         n_positions_with_commission=n_with_commission,
  466|         commission_form_observed=form,
  467|         window=window,
  468|     )

### research.mt5_cost_calibration:_stats  (src/research/mt5_cost_calibration.py:283-297)
  283| def _stats(xs: list[float]) -> dict:
  284|     if not _PANDAS_AVAILABLE:
  285|         raise RuntimeError("pandas/numpy required for _stats()")
  286|     a = np.asarray(xs, dtype=float)
  287|     if a.size == 0:
  288|         return {"n": 0}
  289|     return {
  290|         "n": int(a.size),
  291|         "mean": float(a.mean()),
  292|         "p50": float(np.median(a)),
  293|         "p10": float(np.percentile(a, 10)),
  294|         "p90": float(np.percentile(a, 90)),
  295|         "min": float(a.min()),
  296|         "max": float(a.max()),
  297|     }

### research.mt5_cost_calibration:MT5CostReader.symbol_info  (src/research/mt5_cost_calibration.py:222-228)
  222|     def symbol_info(self, symbol: str) -> dict:
  223|         """Contract-spec fields for `symbol` (swap, contract size, point, ...)
  224|         as a plain dict. `{}` if the broker doesn't know the symbol."""
  225|         info = mt5.symbol_info(symbol)
  226|         if info is None:
  227|             return {}
  228|         return dict(info._asdict())

### research.mt5_cost_calibration:extract_slippage  (src/research/mt5_cost_calibration.py:489-588)
  489| def extract_slippage(
  490|     mt5a: MT5Adapter,
  491|     symbol: str,
  492|     date_from: _dt.datetime,
  493|     date_to: _dt.datetime,
  494| ) -> SlippageResult:
  495|     """Requested (order.price_open) vs filled (deal.price) price, split by
  496|     order type. STOP is the metric ZONE-X actually needs: every barrier in
  497|     that design is a stop order, and the spec measured 29% of bars gapping
  498|     from the prior close -- so stops get jumped, not touched, and
  499|     market-order slippage is the WRONG number for that use.
  500| 
  501|     `stop_status` is tracked separately from the overall `status` and goes
  502|     INSUFFICIENT_DATA whenever zero STOP-order fills exist in the window,
  503|     independent of whether market/limit slippage was measurable.
  504| 
  505|     A known unresolved ambiguity: some brokers rewrite a triggered
  506|     STOP_LIMIT order's `type` field to the resulting LIMIT type once
  507|     triggered, which would misclassify it out of the STOP-adjacent bucket.
  508|     Not resolvable in the abstract -- can only be confirmed against this
  509|     account's own triggered stop-limit records if/when any occur.
  510| 
  511|     If stop_status comes back INSUFFICIENT_DATA on a fresh demo: manually
  512|     place ~8-12 small (0.01 lot) STOP orders in the terminal, staggered
  513|     across a few trigger distances (e.g. 0.25x/0.5x/1.0x/2.0x current ATR),
  514|     half BUY_STOP above market and half SELL_STOP below, and let natural
  515|     volatility trigger a subset over a few days. Re-run with --skip-ticks to
  516|     check accumulation cheaply. Caveat: near-market stops trigger faster but
  517|     likely UNDERSTATE true gap-driven slippage relative to ZONE-X's actual
  518|     wide, volatility-triggered barriers.
  519|     """
  520|     _require_mt5()
  521|     window = (date_from.isoformat(), date_to.isoformat())
  522|     orders = mt5a.history_orders_get(date_from, date_to)
  523|     order_map = {int(o["ticket"]): o for o in orders if o.get("symbol") == symbol and "ticket" in o}
  524|     deals = mt5a.history_deals_get(date_from, date_to)
  525|     deals = [d for d in deals if d.get("symbol") == symbol]
  526| 
  527|     classes = _order_type_classes()
  528|     buy_family = {getattr(mt5, n) for n in _BUY_FAMILY_NAMES}
  529|     by_class: dict[str, list[float]] = {k: [] for k in classes}
  530|     n_joined = 0
  531|     n_unmatched = 0
  532| 
  533|     for d in deals:
  534|         if d.get("entry") not in (mt5.DEAL_ENTRY_IN, mt5.DEAL_ENTRY_INOUT):
  535|             continue
  536|         if "order" not in d:
  537|             n_unmatched += 1
  538|             continue
  539|         order_ticket = int(d["order"])
  540|         order = order_map.get(order_ticket)
  541|         if order is None:
  542|             n_unmatched += 1
  543|             continue
  544|         order_type = order.get("type")
  545|         if "price_open" not in order or "price" not in d:
  546|             continue
  547|         price_open = float(order["price_open"])
  548|         deal_price = float(d["price"])
  549|         if price_open <= 0 or deal_price <= 0:
  550|             continue
  551|         adverse = (deal_price - price_open) if order_type in buy_family else (price_open - deal_price)
  552|         n_joined += 1
  553|         for class_name, type_set in classes.items():
  554|             if order_type in type_set:
  555|                 by_class[class_name].append(adverse)
  556|                 break
  557| 
  558|     by_order_type = {}
  559|     for class_name, vals in by_class.items():
  560|         s = _stats(vals) if vals else {"n": 0}
  561|         by_order_type[class_name] = {
  562|             "status": (Status.MEASURED if s.get("n", 0) > 0 else Status.INSUFFICIENT_DATA).value,
  563|             **s,
  564|         }
  565| 
  566|     n_stop = by_order_type["STOP"]["n"]
  567|     stop_status = Status.MEASURED if n_stop > 0 else Status.INSUFFICIENT_DATA
  568|     stop_median = by_order_type["STOP"].get("p50") if stop_status == Status.MEASURED else None
  569| 
  570|     overall_status = Status.MEASURED if n_joined > 0 else Status.INSUFFICIENT_DATA
  571|     note = ""
  572|     if stop_status != Status.MEASURED:
  573|         note = (
  574|             "Zero STOP-order fills in this window -- stop_slippage_median_usd is unavailable. "
  575|             "Market/limit slippage above is NOT a substitute (ZONE-X's barriers are all stops, "
  576|             "which get jumped on the 29% of bars that gap, unlike market fills)."
  577|         )
  578| 
  579|     return SlippageResult(
  580|         status=overall_status,
  581|         by_order_type=by_order_type,
  582|         stop_slippage_median_usd=stop_median,
  583|         stop_status=stop_status,
  584|         n_orders_joined=n_joined,
  585|         n_orders_unmatched=n_unmatched,
  586|         window=window,
  587|         note=note,
  588|     )

### research.mt5_cost_calibration:_order_type_classes  (src/research/mt5_cost_calibration.py:478-486)
  478| def _order_type_classes() -> dict[str, set]:
  479|     """Build the type-classification sets from LIVE mt5.ORDER_TYPE_* constants
  480|     (never hardcoded ints -- exact enum values are broker/build sensitive)."""
  481|     return {
  482|         "MARKET": {getattr(mt5, n) for n in _MARKET_TYPE_NAMES},
  483|         "STOP": {getattr(mt5, n) for n in _STOP_TYPE_NAMES},
  484|         "LIMIT": {getattr(mt5, n) for n in _LIMIT_TYPE_NAMES},
  485|         "STOP_LIMIT": {getattr(mt5, n) for n in _STOP_LIMIT_TYPE_NAMES},
  486|     }

### research.mt5_cost_calibration:extract_swap  (src/research/mt5_cost_calibration.py:591-676)
  591| def extract_swap(reader: MT5CostReader, symbol: str, mt5a: MT5Adapter) -> SwapResult:
  592|     """Swap/rollover per oz per night, long and short separately, from the
  593|     symbol's contract spec (`symbol_info`). Needs no trade history.
  594| 
  595|     `swap_mode` is read live from mt5.SYMBOL_SWAP_MODE_* (never hardcoded --
  596|     exact enum values are broker/build sensitive). POINTS and CURRENCY_SYMBOL
  597|     modes are converted to $/oz/night, assuming the account's profit currency
  598|     is USD (checked transiently via account_info()['currency'], never
  599|     persisted). Percent/interest-based modes, or a non-USD account currency,
  600|     go UNKNOWN with the raw fields dumped for manual conversion.
  601|     """
  602|     _require_mt5()
  603|     info = reader.symbol_info(symbol)
  604|     if not info:
  605|         return SwapResult(
  606|             status=Status.UNKNOWN,
  607|             swap_mode_name="UNKNOWN",
  608|             swap_long_usd_per_oz=None,
  609|             swap_short_usd_per_oz=None,
  610|             contract_size=0.0,
  611|             point=0.0,
  612|             rollover3days_weekday=None,
  613|             raw={},
  614|             note=f"mt5.symbol_info('{symbol}') returned None -- symbol not known to this broker "
  615|                  "(check --symbol; broker gold naming varies, e.g. 'GOLD', 'XAUUSD.a').",
  616|         )
  617| 
  618|     contract_size = float(require(
  619|         info, "trade_contract_size", section_name="mt5.symbol_info", consumer="extract_swap"))
  620|     point = float(require(info, "point", section_name="mt5.symbol_info", consumer="extract_swap"))
  621|     swap_mode = info.get("swap_mode")
  622|     swap_long_raw = float(require(
  623|         info, "swap_long", section_name="mt5.symbol_info", consumer="extract_swap"))
  624|     swap_short_raw = float(require(
  625|         info, "swap_short", section_name="mt5.symbol_info", consumer="extract_swap"))
  626| 
  627|     weekday_names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
  628|     r3d = info.get("swap_rollover3days")
  629|     rollover_name = weekday_names[int(r3d)] if isinstance(r3d, int) and 0 <= r3d <= 6 else None
  630| 
  631|     account = mt5a.account_info()   # transient only -- currency check, never persisted
  632|     account_currency = account.get("currency")
  633|     mode_name = "UNKNOWN"
  634|     for name in (
  635|         "SYMBOL_SWAP_MODE_DISABLED", "SYMBOL_SWAP_MODE_POINTS", "SYMBOL_SWAP_MODE_CURRENCY_SYMBOL",
  636|         "SYMBOL_SWAP_MODE_CURRENCY_MARGIN", "SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT",
  637|         "SYMBOL_SWAP_MODE_INTEREST_CURRENT", "SYMBOL_SWAP_MODE_INTEREST_OPEN",
  638|         "SYMBOL_SWAP_MODE_REOPEN_CURRENT", "SYMBOL_SWAP_MODE_REOPEN_BID",
  639|     ):
  640|         if hasattr(mt5, name) and swap_mode == getattr(mt5, name):
  641|             mode_name = name
  642|             break
  643| 
  644|     usd_ok = account_currency == "USD"
  645|     long_oz = short_oz = None
  646|     status = Status.UNKNOWN
  647|     note = ""
  648| 
  649|     if mode_name == "SYMBOL_SWAP_MODE_POINTS" and usd_ok and point > 0:
  650|         # swap_usd_per_lot_per_day = swap_points * point * contract_size;
  651|         # per-oz divides by contract_size again -> contract_size cancels.
  652|         long_oz = swap_long_raw * point
  653|         short_oz = swap_short_raw * point
  654|         status = Status.MEASURED
  655|     elif mode_name == "SYMBOL_SWAP_MODE_CURRENCY_SYMBOL" and usd_ok and contract_size > 0:
  656|         long_oz = swap_long_raw / contract_size
  657|         short_oz = swap_short_raw / contract_size
  658|         status = Status.MEASURED
  659|     else:
  660|         note = (
  661|             f"swap_mode={mode_name!r} (or account currency {account_currency!r} != USD) is not a "
  662|             "flat $/oz conversion this module handles -- raw fields dumped below for manual "
  663|             "conversion per the broker's contract-spec page."
  664|         )
  665| 
  666|     return SwapResult(
  667|         status=status,
  668|         swap_mode_name=mode_name,
  669|         swap_long_usd_per_oz=long_oz,
  670|         swap_short_usd_per_oz=short_oz,
  671|         contract_size=contract_size,
  672|         point=point,
  673|         rollover3days_weekday=rollover_name,
  674|         raw={"swap_long": swap_long_raw, "swap_short": swap_short_raw, "swap_mode": swap_mode},
  675|         note=note,
  676|     )

### research.mt5_cost_calibration:compute_c_per_side  (src/research/mt5_cost_calibration.py:681-724)
  681| def compute_c_per_side(
  682|     spread: SpreadResult, commission: CommissionResult, slippage: SlippageResult
  683| ) -> dict:
  684|     """c_per_side = spread_median/2 + commission_per_oz(median) + stop_slippage_median.
  685| 
  686|     Status is the WORST of the three inputs -- never silently substitutes 0
  687|     for a missing term. Uses slippage.stop_status (not the overall slippage
  688|     status) since stop-order slippage is the quantity that matters here.
  689|     """
  690|     status = _worst(spread.status, commission.status, slippage.stop_status)
  691|     if status != Status.MEASURED:
  692|         blocked_by = []
  693|         if spread.status != Status.MEASURED:
  694|             blocked_by.append("spread")
  695|         if commission.status != Status.MEASURED:
  696|             blocked_by.append("commission")
  697|         if slippage.stop_status != Status.MEASURED:
  698|             blocked_by.append("stop_slippage")
  699|         return {
  700|             "status": status.value,
  701|             "c_per_side_usd": None,
  702|             "note": f"blocked: {', '.join(blocked_by)}",
  703|         }
  704| 
  705|     # MT5 deal.commission is a signed cashflow (negative = debit/paid). Economic
  706|     # cost per side is the absolute magnitude — never add the signed debit raw
  707|     # or a -$0.04 commission would *reduce* reported c.
  708|     commission_per_oz_median = float(require(
  709|         commission.per_oz_usd, "p50", section_name="commission.per_oz_usd",
  710|         consumer="compose_c_per_side"))
  711|     commission_cost = abs(commission_per_oz_median)
  712|     half_spread = float(spread.overall_median_usd) / 2.0
  713|     stop_slip = float(slippage.stop_slippage_median_usd)
  714|     c = half_spread + commission_cost + stop_slip
  715|     return {
  716|         "status": Status.MEASURED.value,
  717|         "c_per_side_usd": float(c),
  718|         "components": {
  719|             "half_spread_usd": half_spread,
  720|             "commission_per_oz_usd": commission_cost,
  721|             "commission_raw_signed_p50": commission_per_oz_median,
  722|             "stop_slippage_usd": stop_slip,
  723|         },
  724|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.mt5_cost_calibration:_require_mt5  src/research/mt5_cost_calibration.py:92  `def _require_mt5() -> None:`
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _worst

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


============================== PACKET B-0288 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0288 (tier B) - root research.mt5_cost_calibration:write_spread_csv
- Intended behaviour (spec):
  [research.mt5_cost_calibration] (authority: src/research/mt5_cost_calibration.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - mt5_cost_calibration ================================================================================ READ-ONLY MT5 broker cost extraction for XAUUSD (ZONE-X programme, item O-1).
  - ZONE-X (external spec, `ZONE-X-SPEC-v0.8.md`, not part of the Tradelatest governed pipeline) assumed a round-trip trading cost of `c = 0.07 ATR/side` ($0.51/oz/side at the spec's own test-year median ATR) and flagged that number as NEVER VERIFIED and now BLOCKING (spec §8). This module pulls the four real components from a locally running MT5 terminal so `c` stops being an estimate:
  - 1. spread (ask - bid), tick-level, aggregated by hour-of-day (UTC) 2. commission per lot per side, from real historical deal records 3. slippage (requested vs filled price), split by order type -- STOP orders are the metric that matters here, since every ZONE-X barrier is a stop order and the spec measured 29% of bars gapping from the prior close 4. swap/rollover, from the symbol's contract spec
  - Authority: RESEARCH_ONLY. Standalone diagnostic -- does not touch production config, ACTIVE_VERSION, the promotion pipeline, or any governed engine.
  - Never fabricates a number: every quantity carries an explicit `Status` -- MEASURED / INSUFFICIENT_DATA / UNKNOWN. Commission and stop-order slippage need real trade history the account may not have yet; those degrade honestly instead of silently defaulting to 0. See `docs/governance/EPISTEMIC_INTEGRITY.md`'s "write UNKNOWN, never invent" doctrine (this module is outside that governance tree but follows the same discipline by request).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_spread_csv -> write_commission_json [i] -> write_slippage_csv [i] -> write_swap_json [i] -> render_summary_md [i]
- Called from: scripts.research.xauusd_mt5_cost_calibration:main

CODE (only these functions are under review; STUBS are context only)
### research.mt5_cost_calibration:write_spread_csv  (src/research/mt5_cost_calibration.py:742-751)
  742| def write_spread_csv(result: SpreadResult, out_dir: Path, ts: str) -> Optional[Path]:
  743|     if result.hourly is None:
  744|         return None
  745|     out_dir.mkdir(parents=True, exist_ok=True)
  746|     path = out_dir / f"spread_by_hour_{ts}.csv"
  747|     result.hourly.to_csv(path, index=False)
  748|     (out_dir / "spread_by_hour_LATEST.csv").write_text(
  749|         path.read_text(encoding="utf-8"), encoding="utf-8"
  750|     )
  751|     return path

### research.mt5_cost_calibration:write_commission_json  (src/research/mt5_cost_calibration.py:754-772)
  754| def write_commission_json(result: CommissionResult, out_dir: Path, ts: str) -> Path:
  755|     import json
  756|     out_dir.mkdir(parents=True, exist_ok=True)
  757|     payload = {
  758|         "status": result.status.value,
  759|         "per_lot_per_side_usd": result.per_lot_per_side_usd,
  760|         "per_oz_usd": result.per_oz_usd,
  761|         "n_positions": result.n_positions,
  762|         "n_positions_with_commission": result.n_positions_with_commission,
  763|         "commission_form_observed": result.commission_form_observed,
  764|         "window": result.window,
  765|         "note": result.note,
  766|     }
  767|     path = out_dir / f"commission_{ts}.json"
  768|     path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  769|     (out_dir / "commission_LATEST.json").write_text(
  770|         json.dumps(payload, indent=2), encoding="utf-8"
  771|     )
  772|     return path

### research.mt5_cost_calibration:write_slippage_csv  (src/research/mt5_cost_calibration.py:775-792)
  775| def write_slippage_csv(result: SlippageResult, out_dir: Path, ts: str) -> Path:
  776|     out_dir.mkdir(parents=True, exist_ok=True)
  777|     rows = []
  778|     for class_name, stats in result.by_order_type.items():
  779|         rows.append({
  780|             "order_type_class": class_name,
  781|             "n_fills": stats.get("n", 0),
  782|             "median_slippage_usd": stats.get("p50"),
  783|             "p90_slippage_usd": stats.get("p90"),
  784|             "status": stats.get("status"),
  785|         })
  786|     df = pd.DataFrame(rows)
  787|     path = out_dir / f"slippage_by_order_type_{ts}.csv"
  788|     df.to_csv(path, index=False)
  789|     (out_dir / "slippage_by_order_type_LATEST.csv").write_text(
  790|         path.read_text(encoding="utf-8"), encoding="utf-8"
  791|     )
  792|     return path

### research.mt5_cost_calibration:write_swap_json  (src/research/mt5_cost_calibration.py:795-812)
  795| def write_swap_json(result: SwapResult, out_dir: Path, ts: str) -> Path:
  796|     import json
  797|     out_dir.mkdir(parents=True, exist_ok=True)
  798|     payload = {
  799|         "status": result.status.value,
  800|         "swap_mode_name": result.swap_mode_name,
  801|         "swap_long_usd_per_oz": result.swap_long_usd_per_oz,
  802|         "swap_short_usd_per_oz": result.swap_short_usd_per_oz,
  803|         "contract_size": result.contract_size,
  804|         "point": result.point,
  805|         "rollover3days_weekday": result.rollover3days_weekday,
  806|         "raw": result.raw,
  807|         "note": result.note,
  808|     }
  809|     path = out_dir / f"swap_{ts}.json"
  810|     path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  811|     (out_dir / "swap_LATEST.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
  812|     return path

### research.mt5_cost_calibration:render_summary_md  (src/research/mt5_cost_calibration.py:815-939)
  815| def render_summary_md(
  816|     spread: SpreadResult,
  817|     commission: CommissionResult,
  818|     slippage: SlippageResult,
  819|     swap: SwapResult,
  820|     c_per_side: dict,
  821|     cfg: CostCalibrationConfig,
  822|     ts: str,
  823| ) -> str:
  824|     """Human summary mirroring scripts/research/xauusd_price_cost_trace.py's
  825|     PRICE_COST_TRACE.md convention. Never prints a numeric headline for a
  826|     quantity whose status != MEASURED -- prints the status literal instead."""
  827| 
  828|     def _fmt(val: Optional[float], status: Status, unit: str = "") -> str:
  829|         if status != Status.MEASURED or val is None:
  830|             return f"**{status.value}**"
  831|         return f"**{val:.4f}{unit}**"
  832| 
  833|     lines = [
  834|         "# XAUUSD MT5 Cost Calibration -- ZONE-X O-1",
  835|         "",
  836|         f"**Generated:** {ts}",
  837|         f"**Symbol:** {cfg.symbol}",
  838|         "**Authority:** RESEARCH_ONLY -- standalone diagnostic; grants no economic "
  839|         "authority, does not touch production config or the promotion pipeline.",
  840|         "",
  841|         "## Four quantities",
  842|         "",
  843|         "| Quantity | Status | Value |",
  844|         "|---|---|---|",
  845|         f"| Spread (median, $/oz) | {spread.status.value} | "
  846|         f"{_fmt(spread.overall_median_usd, spread.status)} |",
  847|         f"| Spread (p90, $/oz) | {spread.status.value} | "
  848|         f"{_fmt(spread.overall_p90_usd, spread.status)} |",
  849|         f"| Commission ($/oz/side, median cost) | {commission.status.value} | "
  850|         f"{_fmt(abs(commission.per_oz_usd['p50']) if commission.per_oz_usd.get('p50') is not None else None, commission.status)} |",
  851|         f"| Stop-order slippage ($/oz, median) | {slippage.stop_status.value} | "
  852|         f"{_fmt(slippage.stop_slippage_median_usd, slippage.stop_status)} |",
  853|         f"| Swap long ($/oz/night) | {swap.status.value} | "
  854|         f"{_fmt(swap.swap_long_usd_per_oz, swap.status)} |",
  855|         f"| Swap short ($/oz/night) | {swap.status.value} | "
  856|         f"{_fmt(swap.swap_short_usd_per_oz, swap.status)} |",
  857|         "",
  858|         "See `spread_by_hour_LATEST.csv` for the full 24-hour breakdown "
  859|         "(median/p90/mean per UTC hour) and `slippage_by_order_type_LATEST.csv` "
  860|         "for the MARKET/STOP/LIMIT/STOP_LIMIT breakdown.",
  861|         "",
  862|         "## c_per_side",
  863|         "",
  864|         "```",
  865|         "c_per_side = spread_median/2 + commission_per_oz(median) + stop_slippage_median",
  866|         "```",
  867|         "",
  868|     ]
  869| 
  870|     if c_per_side["status"] == Status.MEASURED.value:
  871|         c = c_per_side["c_per_side_usd"]
  872|         atr_median = c / ZONE_X_ATR14_MEDIAN_USD
  873|         atr_p10 = c / ZONE_X_ATR14_P10_USD
  874|         atr_p90 = c / ZONE_X_ATR14_P90_USD
  875|         lines += [
  876|             f"**c_per_side = ${c:.4f}/oz**",
  877|             "",
  878|             f"In ATR units (citing {ZONE_X_SPEC_CITATION}, not recomputed):",
  879|             "",
  880|             f"- at median ATR (${ZONE_X_ATR14_MEDIAN_USD}): **{atr_median:.4f} ATR**",
  881|             f"- at p10 ATR (${ZONE_X_ATR14_P10_USD}, quiet): **{atr_p10:.4f} ATR**",
  882|             f"- at p90 ATR (${ZONE_X_ATR14_P90_USD}, volatile): **{atr_p90:.4f} ATR**",
  883|             "",
  884|             "### vs the repo's own prior",
  885|             "",
  886|             f"`configs/research/xau_metals_protocol_v1.json` pre-registers "
  887|             f"`usd_round_trip = {XAU_PROTOCOL_V1_USD_ROUND_TRIP}` "
  888|             f"(~${XAU_PROTOCOL_V1_USD_ROUND_TRIP / 2:.2f}/side). Measured "
  889|             f"${c:.4f}/side round-trips to **${2 * c:.4f}/oz** -- "
  890|             + (
  891|                 "this validates the 0.40 prior (within a reasonable band)."
  892|                 if abs(2 * c - XAU_PROTOCOL_V1_USD_ROUND_TRIP) < 0.15
  893|                 else (
  894|                     "the 0.40 prior looks TOO CONSERVATIVE (measured cost is higher)."
  895|                     if 2 * c > XAU_PROTOCOL_V1_USD_ROUND_TRIP
  896|                     else "the 0.40 prior looks TOO GENEROUS (measured cost is lower)."
  897|                 )
  898|             ),
  899|             "",
  900|             "### vs ZONE-X §8.1's own thresholds",
  901|             "",
  902|             f"- ZONE-X assumed `c=0.07 ATR/side` = ${ZONE_X_C_007_USD_PER_SIDE}/side at median ATR.",
  903|             f"- The alternative `c=0.03 ATR/side` = ${ZONE_X_C_003_USD_PER_SIDE}/side would cut the "
  904|             "required directional edge fourfold (2.1pp -> 0.5pp).",
  905|             f"- **Measured: ${c:.4f}/side** -- "
  906|             + (
  907|                 f"closer to the c=0.03 case (directional gap ~0.5pp, programme should CONTINUE)."
  908|                 if c <= (ZONE_X_C_003_USD_PER_SIDE + ZONE_X_C_007_USD_PER_SIDE) / 2
  909|                 else f"closer to or above the c=0.07 case (directional gap ~2.1pp+, weak case to CONTINUE)."
  910|             ),
  911|             "",
  912|         ]
  913|     else:
  914|         lines += [
  915|             f"**c_per_side: {c_per_side['status']}** ({c_per_side.get('note', '')})",
  916|             "",
  917|         ]
  918| 
  919|     lines += [
  920|         "## What's still unresolved and why",
  921|         "",
  922|     ]
  923|     for name, res, extra in (
  924|         ("Spread", spread, spread.note),
  925|         ("Commission", commission, commission.note),
  926|         ("Stop-order slippage", slippage, slippage.note),
  927|         ("Swap", swap, swap.note),
  928|     ):
  929|         status_val = res.stop_status.value if name == "Stop-order slippage" else res.status.value
  930|         if status_val != Status.MEASURED.value and extra:
  931|             lines.append(f"- **{name}** ({status_val}): {extra}")
  932|     if all(
  933|         s == Status.MEASURED.value
  934|         for s in (spread.status.value, commission.status.value, slippage.stop_status.value, swap.status.value)
  935|     ):
  936|         lines.append("- Nothing outstanding -- all four quantities MEASURED.")
  937|     lines.append("")
  938| 
  939|     return "\n".join(lines)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_fmt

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

