
============================== PACKET B-0214 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0214 (tier B) - root research.evidence.visual_crt_prior:main
- Intended behaviour (spec):
  [research.evidence.visual_crt_prior] (authority: src/research/evidence/visual_crt_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-VCRTPRIOR-XAUUSD-M15-V1 — sparse Visual CRT entries x FM-054 trend prior.
  - Object frozen in docs/research/visual_crt_prior_object.md. Do not retune PRIMARY after seeing y. Sparse independent SIGNAL = SEM-012 Arm A and Arm B entries (visual_crt.driver.run_arm). Prior = SEM-028 agree rule. Not F-081 walk R. Not SEM-030 mother-range.
  [research.visual_crt.driver] (authority: src/research/visual_crt/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - driver.py — Visual CRT ledger driver. Default bindings = MC-VCRT-XAUUSD-M15-V1.
  - Walks a corpus bar-by-bar, emits SEM-012 v2 entries for BOTH pre-registered arms, and resolves each through ``forward_walk(exit_model="intrabar_fixed")``.
  - CONTRACT BINDINGS. The frozen GEOMETRY below is never changed here — change the contract, with a new MC id. The COST and EXIT models are injected per run (``cost_model`` / ``adverse_fill``) precisely so a new contract can rebind them without editing this module; both default to V1's bindings, so calling ``run_arm`` without them reproduces V1 byte-for-byte (verified against the committed V1 ledgers before MC-VCRT-XAUUSD-M15-V2 was built). * corpus : measurement population only; the visual-audit corpus is a separate run * L3 pre-flight : ``dataset_integrity.validate_dataset`` is BINDING, not the
  - ISOLATION: no runtime import of the live spine from this package (AST-enforced). Note the one measured transitive touch: ``features.parent_candle._aggregate`` lazily imports ``crt_engine_v2.Candle`` when a parent period closes, so the spine's *Candle dataclass* is loaded as an OHLC container. No spine geometry, state machine, config, or decision is imported or called. ``runtime.backtest_v2.CandleLoader`` is deliberately NOT used — it lives behind a forbidden module — so this driver parses the CSV itself.
  - Outputs go only under ``results/visual_crt/``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> load_bars -> measure -> unit_rows -> _label_lookup -> _ts -> run_arm
- Called from: research.visual_crt.measure:run_contract
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 
- F-096: Sparse Visual CRT entries plus trend prior (SEM-032) does not transfer F-092’s magnitude prior; Arm A time-to-MFE keeps sign; Arm B is under

CODE (only these functions are under review; STUBS are context only)
### research.evidence.visual_crt_prior:main  (src/research/evidence/visual_crt_prior.py:270-282)
  270| def main() -> int:
  271|     import argparse
  272|     p = argparse.ArgumentParser(description="MC-VCRTPRIOR-XAUUSD-M15-V1 single-pass holdout")
  273|     p.add_argument("--out", default=str(OUT_DEFAULT))
  274|     args = p.parse_args()
  275|     report = run(Path(args.out))
  276|     va = report["visual_arms"]
  277|     print(
  278|         f"A_s={va['A']['arm_s']['verdict']} A_t={va['A']['arm_t']['verdict']} "
  279|         f"B_s={va['B']['arm_s']['verdict']} B_t={va['B']['arm_t']['verdict']} "
  280|         f"n_entries={report['n_entries']}"
  281|     )
  282|     return 0

### research.evidence.visual_crt_prior:run  (src/research/evidence/visual_crt_prior.py:247-267)
  247| def run(out_dir: Path | None = None) -> dict[str, Any]:
  248|     out_dir = out_dir or OUT_DEFAULT
  249|     corpus = contract_corpus()   # CH-corpus-ssot: the SSOT corpus
  250|     cols = _load_cols(SURFACES["clean_labels"], None)
  251|     bars = load_bars(corpus)
  252|     report = measure(cols, bars)
  253|     rows = unit_rows(cols, bars)
  254|     out_dir.mkdir(parents=True, exist_ok=True)
  255|     fp = fingerprint(rows, corpus)
  256|     (out_dir / "population_fingerprint.json").write_text(
  257|         json.dumps(fp, indent=2), encoding="utf-8"
  258|     )
  259|     (out_dir / "split_manifest.json").write_text(
  260|         json.dumps(report["split"], indent=2), encoding="utf-8"
  261|     )
  262|     (out_dir / "metrics.json").write_text(
  263|         json.dumps(report, indent=2, default=str), encoding="utf-8"
  264|     )
  265|     report["provenance"] = finalize_run(CONTRACT_ID, out_dir)
  266|     report["fingerprint_sha256"] = fp["sha256"]
  267|     return report

### research.visual_crt.driver:load_bars  (src/research/visual_crt/driver.py:112-138)
  112| def load_bars(source: "AdmittedCorpus | str | Path") -> list[Bar]:
  113|     """Parse the authoritative corpus into local Bars. Chronological order is asserted.
  114| 
  115|     CH-corpus-ssot (2026-10-08): rows come from `data_ingestion.corpus_store.load` (the corpus
  116|     SSOT) — an AdmittedCorpus passes through, a path resolves through the same SSOT. No
  117|     independent CSV open."""
  118|     from research.mc_kit.bars import as_corpus
  119| 
  120|     rows: list[Bar] = []
  121|     if True:
  122|         for i, rec in enumerate(as_corpus(source).records()):
  123|             ts_raw = rec.get("timestamp") or rec.get("time") or rec.get("date")
  124|             rows.append(
  125|                 Bar(
  126|                     timestamp=datetime.fromisoformat(str(ts_raw).strip()),
  127|                     open=float(rec["open"]),
  128|                     high=float(rec["high"]),
  129|                     low=float(rec["low"]),
  130|                     close=float(rec["close"]),
  131|                     volume=float(rec.get("volume") or 0.0),
  132|                     index=i,
  133|                 )
  134|             )
  135|     for prev, cur in zip(rows[:-1], rows[1:]):
  136|         if cur.timestamp < prev.timestamp:
  137|             raise ValueError(f"load_bars: non-chronological at index {cur.index}")
  138|     return rows

### research.evidence.visual_crt_prior:measure  (src/research/evidence/visual_crt_prior.py:205-244)
  205| def measure(cols: dict[str, list], bars: list[Any]) -> dict[str, Any]:
  206|     rows = unit_rows(cols, bars)
  207|     by_arm = {arm: [r for r in rows if r["visual_arm"] == arm] for arm in VISUAL_ARMS}
  208|     split_all = split_rows(rows)
  209|     report_arms: dict[str, Any] = {}
  210|     for arm in VISUAL_ARMS:
  211|         train, hold, split = split_rows(by_arm[arm])
  212|         report_arms[arm] = {
  213|             "n_entries": len(by_arm[arm]),
  214|             "split": split,
  215|             "arm_s": _gate(train, hold, "y_mfe_r"),
  216|             "arm_t": _gate(train, hold, "y_time_to_mfe"),
  217|         }
  218|     return {
  219|         "contract_id": CONTRACT_ID,
  220|         "sem_id": SEM_ID,
  221|         "authority": "RESEARCH_ONLY",
  222|         "economic_claims_allowed": False,
  223|         "p_goal_04_opened": False,
  224|         "side_picker": False,
  225|         "sem028_primary_not_retuned": True,
  226|         "sem030_not_retuned": True,
  227|         "f081_y_not_used": True,
  228|         "visual_arms": report_arms,
  229|         "n_entries": len(rows),
  230|         "split": split_all[2],
  231|         "not": [
  232|             "trade PnL",
  233|             "G001",
  234|             "P-GOAL-04",
  235|             "F-081 walk R",
  236|             "SEM-030 mother-range",
  237|             "SEM-029 y_R_net overlay",
  238|             "SEM-028 every-bar agree",
  239|             "side picker",
  240|             "F-086 stride holdout",
  241|             "F-081 entry-fraction OOS",
  242|             "session/hour PRIMARY",
  243|         ],
  244|     }

### research.evidence.visual_crt_prior:unit_rows  (src/research/evidence/visual_crt_prior.py:66-101)
   66| def unit_rows(cols: dict[str, list], bars: list[Any]) -> list[dict[str, Any]]:
   67|     if not bars:
   68|         return []
   69|     lookup = _label_lookup(cols)
   70|     if not lookup:
   71|         return []
   72|     rows: list[dict[str, Any]] = []
   73|     corpus = contract_corpus()   # CH-corpus-ssot: same cached SSOT object run() consumed
   74|     for arm in VISUAL_ARMS:
   75|         detected = run_arm(
   76|             bars, arm,
   77|             instrument="XAUUSD",
   78|             corpus_path=Path(corpus.path).as_posix(),
   79|             corpus_sha256=corpus.sha256,
   80|             calendar=corpus.calendar,
   81|         )
   82|         for ev in detected:
   83|             key = (_ts(ev.entry_ts), str(ev.direction).lower())
   84|             row = lookup.get(key)
   85|             if row is None:
   86|                 continue
   87|             agree = _agree(str(ev.direction).lower(), row["trend_bias"])
   88|             rows.append({
   89|                 "decision_ts": key[0],
   90|                 "ts": _parse_ts(ev.entry_ts),
   91|                 "entry_index": ev.entry_index,
   92|                 "instrument": row["instrument"],
   93|                 "side": str(ev.direction).lower(),
   94|                 "visual_arm": arm,
   95|                 "trend_bias": row["trend_bias"],
   96|                 "agree": agree,
   97|                 "y_mfe_r": row["y_mfe_r"],
   98|                 "y_time_to_mfe": row["y_time_to_mfe"],
   99|             })
  100|     rows.sort(key=lambda r: (r["ts"], r["visual_arm"], r["side"]))
  101|     return rows

### research.evidence.visual_crt_prior:_label_lookup  (src/research/evidence/visual_crt_prior.py:45-63)
   45| def _label_lookup(cols: dict[str, list]) -> dict[tuple[str, str], dict[str, Any]]:
   46|     ts_col = _col(cols, "decision_ts", "timestamp") or []
   47|     side_col = [str(s or "").lower() for s in (_col(cols, "side", "direction") or [])]
   48|     mfe = _as_float_y(_col(cols, "y_mfe_r", "path_mfe_r") or [])
   49|     ttm = _as_float_y(_col(cols, "y_time_to_mfe") or [])
   50|     tb_raw = _col(cols, "features.trend_bias") or []
   51|     inst = _col(cols, "instrument") or []
   52|     lookup: dict[tuple[str, str], dict[str, Any]] = {}
   53|     for i, raw_ts in enumerate(ts_col):
   54|         side = side_col[i] if i < len(side_col) else ""
   55|         if side == "":
   56|             continue
   57|         lookup[(_ts(raw_ts), side)] = {
   58|             "y_mfe_r": mfe[i] if i < len(mfe) else None,
   59|             "y_time_to_mfe": ttm[i] if i < len(ttm) else None,
   60|             "trend_bias": _tb_sign(tb_raw[i] if i < len(tb_raw) else None),
   61|             "instrument": str(inst[i] if i < len(inst) else "XAUUSD"),
   62|         }
   63|     return lookup

### research.evidence.visual_crt_prior:_ts  (src/research/evidence/visual_crt_prior.py:37-42)
   37| def _ts(ts: Any) -> str:
   38|     if isinstance(ts, str):
   39|         return _parse_ts(ts).strftime("%Y-%m-%d %H:%M:%S")
   40|     if isinstance(ts, datetime):
   41|         return ts.strftime("%Y-%m-%d %H:%M:%S")
   42|     return str(ts)

### research.visual_crt.driver:run_arm  (src/research/visual_crt/driver.py:187-358)
  187| def run_arm(
  188|     bars: Sequence[Bar],
  189|     arm: str,
  190|     *,
  191|     instrument: str,
  192|     corpus_path: str,
  193|     corpus_sha256: str,
  194|     cost_model=None,
  195|     adverse_fill: "AdverseFill | None" = None,
  196|     contract_id: str = CONTRACT_ID,
  197|     calendar=None,
  198| ) -> list[LedgerRow]:
  199|     """Walk the corpus once for one arm. Pure w.r.t. the filesystem.
  200| 
  201|     `cost_model` / `adverse_fill` / `contract_id` are the per-contract bindings. Their defaults
  202|     are MC-VCRT-XAUUSD-M15-V1's, so an unparameterised call reproduces V1 byte-for-byte. The
  203|     frozen geometry (pool vocabulary, sweep/displacement/retest predicates, thresholds, horizon,
  204|     duplicate rule) is NOT injectable — changing it requires a new contract AND new code.
  205|     """
  206|     if arm not in ARMS:
  207|         raise ValueError(f"run_arm: unknown arm {arm!r} (expected one of {ARMS})")
  208| 
  209|     # CH-corpus-clock-contract-v1: bars are canonical UTC; `calendar` = the corpus's market calendar
  210|     h4 = ParentCandleBuilder(rule="H4", keep=max(2, N_PRIOR_H4 + 1), calendar=calendar)
  211|     d1 = ParentCandleBuilder(rule="D1", keep=2, calendar=calendar)
  212| 
  213|     rows: list[LedgerRow] = []
  214|     fired: set[tuple] = set()          # one-shot per (pool identity, direction)
  215|     open_until_index = -1              # one open trade at a time
  216|     pending_sweeps: list = []          # sweeps awaiting a displacement
  217|     pending_displacements: list = []   # arm B only: displacements awaiting a retest
  218| 
  219|     for i, bar in enumerate(bars):
  220|         h4.push(bar)
  221|         d1.push(bar)
  222| 
  223|         window = bars[max(0, i - (ATR_PERIOD + 1)): i + 1]
  224|         atr_abs = research_atr(window, ATR_PERIOD)
  225|         if atr_abs <= 0:
  226|             continue
  227| 
  228|         pools = visible_pools(h4.parent_history, d1.parent_history, n_prior_h4=N_PRIOR_H4)
  229| 
  230|         # ── expire stale candidates ────────────────────────────────────────
  231|         pending_sweeps = [
  232|             s for s in pending_sweeps if i - s.bar_index <= MAX_SWEEP_AGE_CANDLES
  233|         ]
  234|         pending_displacements = [
  235|             d for d in pending_displacements if i - d.bar_index <= HORIZON_BARS
  236|         ]
  237| 
  238|         entry_event = None
  239|         entry_disp = None
  240| 
  241|         # ── arm B: a pending displacement may retest on this bar ───────────
  242|         if arm == "B":
  243|             for disp in list(pending_displacements):
  244|                 ev = detect_pool_retest(
  245|                     bar, disp, atr_abs,
  246|                     retest_depth_max=RETEST_DEPTH_MAX,
  247|                     retest_atr_depth_fraction=RETEST_ATR_DEPTH_FRACTION,
  248|                     retest_min_depth_atr_fraction=RETEST_MIN_DEPTH_ATR_FRACTION,
  249|                 )
  250|                 if ev is not None:
  251|                     entry_event, entry_disp = ev, disp
  252|                     pending_displacements.remove(disp)
  253|                     break
  254| 
  255|         # ── displacement on this bar, for any live sweep ───────────────────
  256|         if entry_event is None:
  257|             for sweep in list(pending_sweeps):
  258|                 disp = detect_directional_displacement(
  259|                     bar, sweep, atr_abs,
  260|                     body_ratio_min=BODY_RATIO_MIN,
  261|                     atr_min_displacement=ATR_MIN_DISPLACEMENT,
  262|                     atr_multiplier_min=ATR_MULTIPLIER_MIN,
  263|                     max_sweep_age_candles=MAX_SWEEP_AGE_CANDLES,
  264|                 )
  265|                 if disp is None:
  266|                     continue
  267|                 pending_sweeps.remove(sweep)
  268|                 if arm == "A":
  269|                     entry_event, entry_disp = disp, disp
  270|                 else:
  271|                     pending_displacements.append(disp)
  272|                 break
  273| 
  274|         # ── a new sweep may also start on this bar ─────────────────────────
  275|         sweep_now = detect_pool_sweep(bar, pools)
  276|         if sweep_now is not None:
  277|             key = (_pool_key(sweep_now.pool), sweep_now.direction)
  278|             if key not in fired:
  279|                 pending_sweeps.append(sweep_now)
  280| 
  281|         if entry_event is None or entry_disp is None:
  282|             continue
  283| 
  284|         # ── duplicate rule ─────────────────────────────────────────────────
  285|         sweep = entry_disp.sweep
  286|         key = (_pool_key(sweep.pool), sweep.direction)
  287|         if key in fired:
  288|             continue
  289|         if i <= open_until_index:
  290|             continue  # a trade is already open — drop, never queue
  291| 
  292|         # ── build the signal ───────────────────────────────────────────────
  293|         entry_px = float(bar.close)
  294|         direction = entry_disp.direction
  295|         if direction == "long":
  296|             stop = sweep.sweep_price - SL_ATR_BUFFER * atr_abs
  297|             risk_distance = entry_px - stop
  298|         else:
  299|             stop = sweep.sweep_price + SL_ATR_BUFFER * atr_abs
  300|             risk_distance = stop - entry_px
  301|         if risk_distance <= 0:
  302|             continue  # degenerate geometry (entry already beyond the stop)
  303| 
  304|         sig = Signal(
  305|             instrument=instrument,
  306|             timestamp=bar.timestamp,
  307|             entry_index=i,
  308|             direction=direction,
  309|             entry=entry_px,
  310|             sl_atr_mult=risk_distance / atr_abs,
  311|             tp_atr_mult=TP_ATR_MULT,
  312|             atr=atr_abs,
  313|             meta={"arm": arm, "pool_kind": sweep.pool.kind},
  314|         )
  315|         future = bars[i + 1: i + 1 + HORIZON_BARS]
  316|         if not future:
  317|             continue
  318|         out = forward_walk(
  319|             sig, future, max_forward=HORIZON_BARS, exit_model="intrabar_fixed",
  320|             adverse_fill=adverse_fill,
  321|         )
  322| 
  323|         fired.add(key)
  324|         open_until_index = i + out.duration_candles
  325| 
  326|         rows.append(
  327|             LedgerRow(
  328|                 arm=arm,
  329|                 instrument=instrument,
  330|                 entry_ts=bar.timestamp.isoformat(),
  331|                 entry_index=i,
  332|                 direction=direction,
  333|                 entry=entry_px,
  334|                 sl_atr_mult=sig.sl_atr_mult,
  335|                 tp_atr_mult=TP_ATR_MULT,
  336|                 atr_abs=atr_abs,
  337|                 pool_kind=sweep.pool.kind,
  338|                 pool_price=sweep.pool.price,
  339|                 sweep_bar_index=sweep.bar_index,
  340|                 sweep_price=sweep.sweep_price,
  341|                 displacement_bar_index=entry_disp.bar_index,
  342|                 outcome=out.outcome,
  343|                 rr_gross=out.rr_achieved,
  344|                 rr_net=_net_r(
  345|                     out.rr_achieved, entry_px, risk_distance,
  346|                     exit_kind=out.outcome, direction=direction, cost_model=cost_model,
  347|                 ),
  348|                 mfe=out.mfe,
  349|                 mae=out.mae,
  350|                 duration_candles=out.duration_candles,
  351|                 corpus_path=corpus_path,
  352|                 corpus_sha256=corpus_sha256,
  353|                 contract_id=contract_id,
  354|                 sem_012_version=SEM_VERSION,
  355|             )
  356|         )
  357| 
  358|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.asymmetry_contract:contract_corpus  src/research/evidence/asymmetry_contract.py:28  `def contract_corpus() -> AdmittedCorpus:`  - The contract's corpus, from the SSOT (CH-corpus-ssot 2026-10-08). Replaces the former
- research.evidence.driver:_load_cols  src/research/evidence/driver.py:78  `def _load_cols(surf: Surface, max_rows: int | None) -> dict[str, list]:`
- research.evidence.visual_crt_prior:fingerprint  src/research/evidence/visual_crt_prior.py:183  `def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:`
- research.evidence.run_close_out:finalize_run  src/research/evidence/run_close_out.py:77  `def finalize_run(contract_id: str, out_dir: Path, *,`  - Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
- research.mc_kit.bars:as_corpus  src/research/mc_kit/bars.py:21  `def as_corpus(source: "AdmittedCorpus | Path | str", instrument: str = "") -> AdmittedCorpus:`  - The SSOT corpus for `source`: an AdmittedCorpus passes through; a path resolves via
- research.evidence.visual_crt_prior:split_rows  src/research/evidence/visual_crt_prior.py:104  `def split_rows(rows: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:`
- research.evidence.visual_crt_prior:_gate  src/research/evidence/visual_crt_prior.py:171  `def _gate(train: list[dict], hold: list[dict], y_key: str) -> dict[str, Any]:`
- research.evidence.magnitude_prior:_agree  src/research/evidence/magnitude_prior.py:46  `def _agree(side: str, tb: int) -> bool | None:`
- research.evidence.asymmetry_contract:_parse_ts  src/research/evidence/asymmetry_contract.py:44  `def _parse_ts(raw: Any) -> datetime:`
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.magnitude_prior:_tb_sign  src/research/evidence/magnitude_prior.py:34  `def _tb_sign(raw: Any) -> int | None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.push[6], ?.records[7], research.contracts.Signal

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


============================== PACKET B-0215 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0215 (tier B) - root research.exit_grid:sweep_instrument
- Intended behaviour (spec):
  [research.exit_grid] (authority: src/research/exit_grid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - exit_grid.py — Phase D pure core: SL/TP exit-geometry grid + the recoverable-value ceilings.
  - MEASURE-ONLY, deterministic. Holds entries FIXED and sweeps (sl_atr_mult × tp_atr_mult) under the governing intrabar_fixed exit model + 12bps cost, reusing the audited `forward_walk` + `CostModel`. Reports per-cell IS/OOS expectancy / PF / win-rate / MaxDD(R), the `max_recoverable_E` vs the incumbent cell, and the strict-bar lead test.
  - The ceilings (computed in D1, BEFORE any grid ranking) gate interpretation: * structural_upper_bound = E_gross − min_achievable_cost (realistically attainable) * perfect_information_upper_bound = E[MFE_r] − min_achievable_cost (unattainable foresight) * reality_gap = perfect − structural (value locked behind information) * ceiling_utilization = structural / perfect (fraction exits can reach) If structural_upper_bound ≤ 0 the run is the ENGINEERING regime: grid cells are cost/risk shaping, never alpha; only E>0 AND OOS counts as success.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sweep_instrument -> net_rr -> cell_metrics -> _max_dd_r -> pool_cells [i] -> _cell_key -> verdict [i]
- Called from: research.path.ambiguity_census:census_instrument, research.path.ambiguity_census:overlap_census, research.path.ambiguity_census:pool_census, scripts.research.h_rr_threshold_001:_metrics, scripts.research.h_rr_threshold_001:main

CODE (only these functions are under review; STUBS are context only)
### research.exit_grid:sweep_instrument  (src/research/exit_grid.py:85-105)
   85| def sweep_instrument(entries: Sequence[Entry], candles: Sequence, *,
   86|                      sl_grid: Sequence[float], tp_grid: Sequence[float],
   87|                      max_forward: int, cost: CostModel, oos_split: float) -> dict:
   88|     """Per-(sl,tp) cell metrics for one instrument, split IS/OOS chronologically by entry_index.
   89|     Returns {"<sl>x<tp>": {"all":metrics, "is":metrics, "oos":metrics}}."""
   90|     ents = sorted(entries, key=lambda e: e.entry_index)
   91|     cut = int(round(len(ents) * (1.0 - oos_split)))
   92|     out: dict[str, dict] = {}
   93|     for sl_m in sl_grid:
   94|         for tp_m in tp_grid:
   95|             rrs_all, rrs_is, rrs_oos = [], [], []
   96|             for k, e in enumerate(ents):
   97|                 v = net_rr(e, candles, sl_m, tp_m, max_forward=max_forward, cost=cost)
   98|                 if v is None:
   99|                     continue
  100|                 rrs_all.append(v)
  101|                 (rrs_is if k < cut else rrs_oos).append(v)
  102|             out[_cell_key(sl_m, tp_m)] = {
  103|                 "all": cell_metrics(rrs_all), "is": cell_metrics(rrs_is), "oos": cell_metrics(rrs_oos),
  104|             }
  105|     return out

### research.exit_grid:net_rr  (src/research/exit_grid.py:41-54)
   41| def net_rr(entry: Entry, candles: Sequence, sl_m: float, tp_m: float, *,
   42|            max_forward: int, cost: CostModel, exit_model: str = "intrabar_fixed") -> float | None:
   43|     """Forward-walk one fixed entry under (sl_m, tp_m); return net-RR or None if unmeasurable."""
   44|     i = entry.entry_index
   45|     if entry.atr <= 0.0:
   46|         return None
   47|     future = candles[i + 1: i + 1 + max_forward]
   48|     if not future:
   49|         return None
   50|     sig = Signal(instrument="_", timestamp=candles[i].timestamp, entry_index=i,
   51|                  direction=entry.direction, entry=entry.entry,
   52|                  sl_atr_mult=sl_m, tp_atr_mult=tp_m, atr=entry.atr)
   53|     o = forward_walk(sig, future, max_forward=max_forward, exit_model=exit_model)
   54|     return cost.net_rr(o.rr_achieved, entry.entry, sl_m * entry.atr)

### research.exit_grid:cell_metrics  (src/research/exit_grid.py:69-82)
   69| def cell_metrics(rrs: Sequence[float]) -> dict:
   70|     n = len(rrs)
   71|     if n == 0:
   72|         return {"n": 0, "expectancy": None, "pf": None, "win_rate": None, "max_dd_r": None}
   73|     gw = sum(r for r in rrs if r > 0)
   74|     gl = -sum(r for r in rrs if r < 0)
   75|     pf = (gw / gl) if gl > 0 else (float("inf") if gw > 0 else 0.0)
   76|     return {
   77|         "n": n,
   78|         "expectancy": round(statistics.mean(rrs), 6),
   79|         "pf": round(pf, 4) if pf != float("inf") else None,
   80|         "win_rate": round(sum(1 for r in rrs if r > 0) / n, 4),
   81|         "max_dd_r": round(_max_dd_r(rrs), 4),
   82|     }

### research.exit_grid:_max_dd_r  (src/research/exit_grid.py:57-66)
   57| def _max_dd_r(rrs: Sequence[float]) -> float:
   58|     """Max peak-to-trough drawdown of the cumulative-R curve (>= 0)."""
   59|     peak = 0.0
   60|     cum = 0.0
   61|     mdd = 0.0
   62|     for r in rrs:
   63|         cum += r
   64|         peak = max(peak, cum)
   65|         mdd = max(mdd, peak - cum)
   66|     return mdd

### research.exit_grid:pool_cells  (src/research/exit_grid.py:113-143)
  113| def pool_cells(per_instrument: dict, sl_grid, tp_grid) -> dict:
  114|     """per_instrument = {inst: sweep_instrument(...)}. For each cell, pool IS/OOS expectancy as the
  115|     mean of per-instrument cell expectancies, with sign-consistency (k/n instruments E_oos>0)."""
  116|     pooled: dict[str, dict] = {}
  117|     for sl_m in sl_grid:
  118|         for tp_m in tp_grid:
  119|             key = _cell_key(sl_m, tp_m)
  120|             is_es, oos_es, dd_rs = [], [], []
  121|             pos = 0
  122|             tot = 0
  123|             for inst in sorted(per_instrument):
  124|                 c = per_instrument[inst].get(key)
  125|                 if not c:
  126|                     continue
  127|                 if c["is"]["expectancy"] is not None:
  128|                     is_es.append(c["is"]["expectancy"])
  129|                 if c["oos"]["expectancy"] is not None:
  130|                     oos_es.append(c["oos"]["expectancy"])
  131|                     tot += 1
  132|                     if c["oos"]["expectancy"] > 0:
  133|                         pos += 1
  134|                 if c["all"]["max_dd_r"] is not None:
  135|                     dd_rs.append(c["all"]["max_dd_r"])
  136|             pooled[key] = {
  137|                 "sl": sl_m, "tp": tp_m,
  138|                 "expectancy_is": round(statistics.mean(is_es), 6) if is_es else None,
  139|                 "expectancy_oos": round(statistics.mean(oos_es), 6) if oos_es else None,
  140|                 "mean_max_dd_r": round(statistics.mean(dd_rs), 4) if dd_rs else None,
  141|                 "oos_sign_consistency": f"{pos}/{tot}",
  142|             }
  143|     return pooled

### research.exit_grid:verdict  (src/research/exit_grid.py:146-171)
  146| def verdict(pooled: dict) -> dict:
  147|     """Strict bar: a lead requires E_IS>0 AND E_OOS>0 AND sign-consistent (>= majority).
  148|     max_recoverable_E = best pooled E_oos − incumbent pooled E_oos."""
  149|     inc = pooled.get(_cell_key(*INCUMBENT), {})
  150|     inc_oos = inc.get("expectancy_oos")
  151|     leads = []
  152|     best_key, best_oos = None, float("-inf")
  153|     for key, c in pooled.items():
  154|         eo, ei = c["expectancy_oos"], c["expectancy_is"]
  155|         if eo is not None and eo > best_oos:
  156|             best_key, best_oos = key, eo
  157|         if ei is not None and eo is not None and ei > 0 and eo > 0:
  158|             pos, tot = (int(x) for x in c["oos_sign_consistency"].split("/"))
  159|             if tot > 0 and pos / tot >= 0.5:
  160|                 leads.append(key)
  161|     max_recoverable = (round(best_oos - inc_oos, 6)
  162|                        if (best_oos != float("-inf") and inc_oos is not None) else None)
  163|     return {
  164|         "incumbent_cell": _cell_key(*INCUMBENT),
  165|         "incumbent_expectancy_oos": inc_oos,
  166|         "best_cell": best_key,
  167|         "best_expectancy_oos": None if best_oos == float("-inf") else round(best_oos, 6),
  168|         "max_recoverable_E": max_recoverable,
  169|         "leads": leads,
  170|         "has_lead": bool(leads),
  171|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): _cell_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], research.contracts.Signal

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


============================== PACKET B-0216 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0216 (tier B) - root research.exit_grid:ceilings
- Intended behaviour (spec):
  [research.exit_grid] (authority: src/research/exit_grid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - exit_grid.py — Phase D pure core: SL/TP exit-geometry grid + the recoverable-value ceilings.
  - MEASURE-ONLY, deterministic. Holds entries FIXED and sweeps (sl_atr_mult × tp_atr_mult) under the governing intrabar_fixed exit model + 12bps cost, reusing the audited `forward_walk` + `CostModel`. Reports per-cell IS/OOS expectancy / PF / win-rate / MaxDD(R), the `max_recoverable_E` vs the incumbent cell, and the strict-bar lead test.
  - The ceilings (computed in D1, BEFORE any grid ranking) gate interpretation: * structural_upper_bound = E_gross − min_achievable_cost (realistically attainable) * perfect_information_upper_bound = E[MFE_r] − min_achievable_cost (unattainable foresight) * reality_gap = perfect − structural (value locked behind information) * ceiling_utilization = structural / perfect (fraction exits can reach) If structural_upper_bound ≤ 0 the run is the ENGINEERING regime: grid cells are cost/risk shaping, never alpha; only E>0 AND OOS counts as success.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ceilings -> min_achievable_cost
- Called from: scripts.research.phase_d_exit_grid:_run_population

CODE (only these functions are under review; STUBS are context only)
### research.exit_grid:ceilings  (src/research/exit_grid.py:182-204)
  182| def ceilings(records: Sequence[dict], decomposition: dict, *, widest_sl: float, bps: float) -> dict:
  183|     """The four recoverable-value quantities + regime classification. `records` are forensics
  184|     per-trade dicts (carry rr_gross_intrabar, max_favorable_excursion_r, entry, atr)."""
  185|     e_gross = decomposition.get("expectancy_gross")
  186|     min_cost = min_achievable_cost(records, widest_sl, bps)
  187|     mfes = [r["max_favorable_excursion_r"] for r in records
  188|             if r.get("max_favorable_excursion_r") is not None]
  189|     mfe_capture = statistics.mean(mfes) if mfes else float("nan")
  190|     structural = (e_gross - min_cost) if (e_gross is not None and min_cost == min_cost) else None
  191|     perfect = (mfe_capture - min_cost) if (mfe_capture == mfe_capture and min_cost == min_cost) else None
  192|     gap = (perfect - structural) if (perfect is not None and structural is not None) else None
  193|     util = (structural / perfect) if (perfect not in (None, 0) and structural is not None) else None
  194|     regime = "ALPHA" if (structural is not None and structural > 0) else "ENGINEERING"
  195|     return {
  196|         "expectancy_gross": e_gross,
  197|         "min_achievable_cost": round(min_cost, 6) if min_cost == min_cost else None,
  198|         "mfe_capture": round(mfe_capture, 6) if mfe_capture == mfe_capture else None,
  199|         "structural_upper_bound": round(structural, 6) if structural is not None else None,
  200|         "perfect_information_upper_bound": round(perfect, 6) if perfect is not None else None,
  201|         "reality_gap": round(gap, 6) if gap is not None else None,
  202|         "ceiling_utilization": round(util, 4) if util is not None else None,
  203|         "regime": regime,
  204|     }
TRIVIAL (omitted, <= 4 lines): min_achievable_cost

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


============================== PACKET B-0217 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0217 (tier B) - root research.experiment_spec:CorpusSpec.canonical
- Intended behaviour (spec):
  [research.experiment_spec] (authority: src/research/experiment_spec.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - experiment_spec.py — the immutable execution specification for the research platform.
  - WHY THIS EXISTS (Research Runtime Step 1c, before Step 2). Every one of the 194 existing drivers re-implements the same five things in Python: which corpus, which instrument, which models, how to measure, where to write. That duplication is what makes each new question a new script. `ExperimentSpec` names those five things ONCE, as data, so implementation validation / benchmarking / explainability / comparison / ablation all consume the same contract instead of forking a driver.
  - DESIGN RULES (each one closes a specific failure this repo has already had):
  - * **References, never redefines.** Measurement policy is a POINTER to a research config (`ResearchConfig`, already frozen + SHA-hashed); production behavior is a POINTER to a production config version. A spec that inlined engine params would become a second config system - the exact risk flagged in the architecture review. * **Corpus pins live in the spec, not in Python.** A SHA hardcoded in a driver forces a fork per instrument; that is the mechanism that produced the 194. * **Compared against the bundle, not the registry.** `model_selection.mode` resolves through `ProductionBundle` so "the s
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CorpusSpec.canonical -> ModelSelectionSpec.canonical [i] -> OutputSpec.canonical [i] -> ExperimentSpec.__post_init__ [i] -> ExperimentSpec.sha256 [i] -> ExperimentSpec.canonical -> ExperimentSpec.from_file [i] -> ExperimentSpec.from_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.experiment_spec:CorpusSpec.canonical  (src/research/experiment_spec.py:73-79)
   73|     def canonical(self) -> dict:
   74|         return {
   75|             "path": self.path.replace("\\", "/"),
   76|             "instrument": self.instrument,
   77|             "sha256": self.sha256,
   78|             "rows": self.rows,
   79|         }

### research.experiment_spec:ModelSelectionSpec.canonical  (src/research/experiment_spec.py:92-99)
   92|     def canonical(self) -> dict:
   93|         return {
   94|             "mode": self.mode,
   95|             "families": list(self.families),
   96|             "versions": {k: list(v) for k, v in sorted(self.versions.items())},
   97|             "include_missing_artifacts": self.include_missing_artifacts,
   98|             "hypotheses": list(self.hypotheses),
   99|         }

### research.experiment_spec:OutputSpec.canonical  (src/research/experiment_spec.py:110-115)
  110|     def canonical(self) -> dict:
  111|         return {
  112|             "out_dir": self.out_dir.replace("\\", "/"),
  113|             "artifact_name": self.artifact_name,
  114|             "write_latest": self.write_latest,
  115|         }

### research.experiment_spec:ExperimentSpec.__post_init__  (src/research/experiment_spec.py:133-149)
  133|     def __post_init__(self) -> None:
  134|         if self.authority != "NONE":
  135|             raise ExperimentSpecError(
  136|                 f"authority is frozen at 'NONE' for research specs, got {self.authority!r}"
  137|             )
  138|         if self.kind not in KINDS:
  139|             raise ExperimentSpecError(f"unknown kind {self.kind!r}; expected one of {sorted(KINDS)}")
  140|         if self.model_selection.mode not in _MODES:
  141|             raise ExperimentSpecError(
  142|                 f"unknown selection mode {self.model_selection.mode!r}; expected {sorted(_MODES)}"
  143|             )
  144|         if self.model_selection.mode == MODE_EXPLICIT and not self.model_selection.versions:
  145|             raise ExperimentSpecError("mode='explicit' requires model_selection.versions")
  146|         if not self.corpus:
  147|             raise ExperimentSpecError("at least one CorpusSpec is required")
  148|         if not self.experiment_id.strip():
  149|             raise ExperimentSpecError("experiment_id must be non-empty")

### research.experiment_spec:ExperimentSpec.canonical  (src/research/experiment_spec.py:152-164)
  152|     def canonical(self) -> dict:
  153|         return {
  154|             "experiment_id": self.experiment_id,
  155|             "kind": self.kind,
  156|             "corpus": [c.canonical() for c in self.corpus],
  157|             "model_selection": self.model_selection.canonical(),
  158|             "output": self.output.canonical(),
  159|             "measurement_config": (
  160|                 self.measurement_config.replace("\\", "/") if self.measurement_config else None
  161|             ),
  162|             "production_config_ref": self.production_config_ref,
  163|             "authority": self.authority,
  164|         }

### research.experiment_spec:ExperimentSpec.from_dict  (src/research/experiment_spec.py:172-225)
  172|     def from_dict(cls, d: Mapping[str, Any]) -> "ExperimentSpec":
  173|         try:
  174|             corpus = tuple(
  175|                 CorpusSpec(
  176|                     path=str(c["path"]),
  177|                     instrument=str(c["instrument"]),
  178|                     sha256=(str(c["sha256"]) if c.get("sha256") else None),
  179|                     rows=(int(c["rows"]) if c.get("rows") is not None else None),
  180|                 )
  181|                 for c in d["corpus"]
  182|             )
  183|         except (KeyError, TypeError) as exc:
  184|             raise ExperimentSpecError(f"invalid corpus block: {exc}") from exc
  185| 
  186|         ms = require_section(d, "model_selection", consumer="ExperimentSpec")
  187|         require_all(
  188|             ms,
  189|             ["mode", "families", "versions", "include_missing_artifacts", "hypotheses"],
  190|             section_name="model_selection",
  191|             consumer="ExperimentSpec",
  192|         )
  193|         selection = ModelSelectionSpec(
  194|             mode=str(ms["mode"]),
  195|             families=tuple(ms["families"]),
  196|             versions={k: tuple(v) for k, v in ms["versions"].items()},
  197|             include_missing_artifacts=bool(ms["include_missing_artifacts"]),
  198|             hypotheses=tuple(ms["hypotheses"]),
  199|         )
  200| 
  201|         out = require_section(d, "output", consumer="ExperimentSpec")
  202|         require_all(
  203|             out, ["out_dir", "artifact_name", "write_latest"],
  204|             section_name="output", consumer="ExperimentSpec",
  205|         )
  206|         output = OutputSpec(
  207|             out_dir=str(out["out_dir"]),
  208|             artifact_name=str(out["artifact_name"]),
  209|             write_latest=bool(out["write_latest"]),
  210|         )
  211| 
  212|         return cls(
  213|             experiment_id=str(d["experiment_id"]),
  214|             kind=str(d["kind"]),
  215|             corpus=corpus,
  216|             model_selection=selection,
  217|             output=output,
  218|             measurement_config=(str(d["measurement_config"]) if d.get("measurement_config") else None),
  219|             production_config_ref=(
  220|                 str(d["production_config_ref"]) if d.get("production_config_ref") else None
  221|             ),
  222|             notes=str(require(d, "notes", section_name="experiment", consumer="ExperimentSpec")),
  223|             authority=str(require(d, "authority", section_name="experiment",
  224|                                   consumer="ExperimentSpec")),
  225|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): ExperimentSpec.sha256, ExperimentSpec.from_file

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.canonical[4], ?.sha256[2], cls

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


============================== PACKET B-0218 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0218 (tier B) - root research.forensics:collect_records
- Intended behaviour (spec):
  [research.forensics] (authority: src/research/forensics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - forensics.py — Layer-6 root-cause analysis: WHY a behavior loses under intrabar truth.
  - Single-instrument, single-behavior forensic replay. For each detected signal it forward-walks the SAME future bars under both the governing `intrabar_fixed` model and the measure-only `close_only` optimistic bound, then attributes WHERE expectancy is destroyed (loss-mechanism ranking, intrabar-damage conversion matrix, clustering, concentration cuts).
  - EXPLANATION ONLY — no optimization, no new hypotheses, no promotion. `close_only` is a counterfactual instrument; the governing model remains `intrabar_fixed`. Isolated from the live spine (reuses CandleLoader + research primitives only).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): collect_records -> _record -> _classify -> _attach_sequence_state
- Called from: scripts.research.bnbusdt_forensics:main, scripts.research.phase_d_exit_grid:_records_from_entries
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.forensics:collect_records  (src/research/forensics.py:34-64)
   34| def collect_records(behavior: str, csv_path: str, instrument: str,
   35|                     cfg: ResearchConfig) -> list[dict]:
   36|     """Detect signals and dual-model forward-walk each → ordered per-trade records."""
   37|     from runtime.backtest_v2 import CandleLoader   # proven loader (allowed primitive)
   38| 
   39|     hyp = get_hypothesis(behavior)
   40|     cost = CostModel(cfg.round_trip_bps)
   41|     candles = list(CandleLoader(csv_path, instrument).stream())
   42|     for i, c in enumerate(candles):
   43|         c.index = i
   44|     n = len(candles)
   45|     records: list[dict] = []
   46| 
   47|     for i in range(cfg.warmup, n):
   48|         lo = max(0, i - cfg.window_size + 1)
   49|         window = candles[lo:i + 1]
   50|         for s in hyp.detect(window, {}, {"instrument": instrument}):
   51|             if cfg.apply_signal_defaults:
   52|                 s = dataclasses.replace(s, sl_atr_mult=cfg.sl_atr_mult, tp_atr_mult=cfg.tp_atr_mult)
   53|             future = candles[i + 1:i + 1 + cfg.max_forward]
   54|             if not future:
   55|                 continue
   56|             ib = forward_walk(s, future, max_forward=cfg.max_forward,
   57|                               trail_mult=cfg.trail_mult, exit_model="intrabar_fixed")
   58|             co = forward_walk(s, future, max_forward=cfg.max_forward,
   59|                               trail_mult=cfg.trail_mult, exit_model="close_only")
   60|             exc = horizon_excursion(s, future, max_forward=cfg.max_forward)
   61|             records.append(_record(behavior, instrument, s, ib, co, cost, window, exc))
   62| 
   63|     _attach_sequence_state(records)
   64|     return records

### research.forensics:_record  (src/research/forensics.py:67-93)
   67| def _record(behavior, instrument, s, ib, co, cost: CostModel, window, exc: dict) -> dict:
   68|     risk = s.sl_atr_mult * s.atr
   69|     rr_net_ib = cost.net_rr(ib.rr_achieved, s.entry, risk)
   70|     rr_net_co = cost.net_rr(co.rr_achieved, s.entry, risk)
   71|     ts = s.timestamp
   72|     trend = ((sma(window, _TREND_FAST) - sma(window, _TREND_SLOW)) / s.atr) if s.atr else 0.0
   73|     return {
   74|         "trade_id": f"{instrument}-{behavior}-{s.entry_index}",
   75|         "behavior": behavior,
   76|         "timestamp": ts.isoformat(),
   77|         "hour": ts.hour, "dow": ts.weekday(), "month": ts.strftime("%Y-%m"),
   78|         "direction": s.direction, "entry": s.entry, "atr": s.atr,
   79|         "outcome_intrabar": ib.outcome, "outcome_close_only": co.outcome,
   80|         "rr_gross_intrabar": ib.rr_achieved, "rr_net_intrabar": round(rr_net_ib, 6),
   81|         "rr_gross_close_only": co.rr_achieved, "rr_net_close_only": round(rr_net_co, 6),
   82|         "mfe": ib.mfe, "mae": ib.mae, "duration": ib.duration_candles,
   83|         "reached_1r": ib.reached_1r,
   84|         "damage_rr": round(rr_net_ib - rr_net_co, 6),
   85|         "damage_source": _classify(ib, co, rr_net_ib),
   86|         "trend_proxy": round(trend, 4),
   87|         # ── exit-agnostic opportunity (Layer 2) ──
   88|         "max_favorable_excursion_r": exc["mfe_r"], "max_adverse_excursion_r": exc["mae_r"],
   89|         "reached_0_5r": exc["reached_0_5r"], "reached_1r_horizon": exc["reached_1r"],
   90|         "reached_1_5r": exc["reached_1_5r"], "reached_2r": exc["reached_2r"],
   91|         "reached_3r": exc["reached_3r"], "favorable_first": exc["favorable_first"],
   92|         "bars_to_first_1r": exc["bars_to_first_1r"],
   93|     }

### research.forensics:_classify  (src/research/forensics.py:96-118)
   96| def _classify(ib, co, rr_net_ib: float) -> str:
   97|     """Primary loss mechanism (mutually exclusive, priority order). Winners → 'winner'."""
   98|     if rr_net_ib > 0:
   99|         return "winner"
  100|     if ib.rr_achieved > 0:                                   # gross-positive flipped by cost
  101|         return "cost_drag"
  102|     if co.outcome == "TP_HIT" and ib.outcome == "SL_HIT":    # wick reversed a winner
  103|         # NAMING CAVEAT (2026-07-19, Program 10): despite the name this is NOT the same-bar
  104|         # SL/TP collision population (forward_walk.py:127). It is "intrabar reversed a
  105|         # close_only winner" over an ARBITRARY horizon. Neither set contains the other:
  106|         #   * not sufficient — a bar wicking BOTH levels that closes back inside lands in
  107|         #     `plain_stop_loss` here, because close_only never crosses TP on the close;
  108|         #   * not necessary  — a bar may wick SL while closing high, after which close_only
  109|         #     walks on and closes above TP many bars later (no collision at all).
  110|         # The measured contingency lives in
  111|         # results/research/path/ambiguity_census.json -> overlap_vs_f025_same_bar_conflict.
  112|         # Kept under this name because F-025's registered results reference it (§6.2 rule 4).
  113|         return "same_bar_conflict"
  114|     if ib.outcome == "TIMEOUT":
  115|         return "timeout"
  116|     if ib.outcome == "SL_HIT":
  117|         return "plain_stop_loss"
  118|     return "other"

### research.forensics:_attach_sequence_state  (src/research/forensics.py:121-132)
  121| def _attach_sequence_state(records: list[dict]) -> None:
  122|     prev = None
  123|     win_streak = loss_streak = 0
  124|     for pos, r in enumerate(records):
  125|         r["sequence_position"] = pos
  126|         r["prev_trade_result"] = prev
  127|         r["loss_streak_before"] = loss_streak
  128|         r["win_streak_before"] = win_streak
  129|         if r["rr_net_intrabar"] > 0:
  130|             win_streak += 1; loss_streak = 0; prev = "win"
  131|         else:
  132|             loss_streak += 1; win_streak = 0; prev = "loss"
STUBS (callees outside this flow - signature + first docstring line only)
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.measurement.forward_walk:horizon_excursion  src/research/measurement/forward_walk.py:362  `def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:`  - [forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
- research.indicators:sma  src/research/indicators.py:31  `def sma(window: Sequence, period: int, field: str = "close") -> float:`  - Simple moving average of `field` over the last `period` bars. 0.0 if empty.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.net_rr[3], ?.stream[2], research.costs.CostModel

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


============================== PACKET B-0219 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0219 (tier B) - root research.forensics:build_report
- Intended behaviour (spec):
  [research.forensics] (authority: src/research/forensics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - forensics.py — Layer-6 root-cause analysis: WHY a behavior loses under intrabar truth.
  - Single-instrument, single-behavior forensic replay. For each detected signal it forward-walks the SAME future bars under both the governing `intrabar_fixed` model and the measure-only `close_only` optimistic bound, then attributes WHERE expectancy is destroyed (loss-mechanism ranking, intrabar-damage conversion matrix, clustering, concentration cuts).
  - EXPLANATION ONLY — no optimization, no new hypotheses, no promotion. `close_only` is a counterfactual instrument; the governing model remains `intrabar_fixed`. Isolated from the live spine (reuses CandleLoader + research primitives only).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _opp_bundle -> _pctl -> _clusters [i] -> _bucket_stats [i] -> _damage_by [i]
- Called from: research.forensics:_opportunity_profile, research.forensics:aggregate
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.forensics:_opp_bundle  (src/research/forensics.py:256-285)
  256| def _opp_bundle(records) -> dict:
  257|     """Exit-agnostic opportunity metrics for a subset (the reusable Layer-2 leaf)."""
  258|     n = len(records)
  259|     if n == 0:
  260|         return {"n": 0}
  261|     mfes = [r["max_favorable_excursion_r"] for r in records]
  262|     maes = [r["max_adverse_excursion_r"] for r in records]
  263| 
  264|     def pct(flag):
  265|         return round(100 * sum(1 for r in records if r[flag]) / n, 2)
  266| 
  267|     reached_1r = [r for r in records if r["reached_1r_horizon"]]
  268|     caps = [r["rr_net_intrabar"] / r["max_favorable_excursion_r"]
  269|             for r in records if r["max_favorable_excursion_r"] > _EPS]
  270|     btf = [r["bars_to_first_1r"] for r in reached_1r if r["bars_to_first_1r"] is not None]
  271|     return {
  272|         "n": n,
  273|         "pct_reached_0_5r": pct("reached_0_5r"), "pct_reached_1r": pct("reached_1r_horizon"),
  274|         "pct_reached_1_5r": pct("reached_1_5r"), "pct_reached_2r": pct("reached_2r"),
  275|         "pct_reached_3r": pct("reached_3r"),
  276|         "mfe_r_p50": _pctl(mfes, 50), "mfe_r_p90": _pctl(mfes, 90), "mfe_r_p95": _pctl(mfes, 95),
  277|         "mae_r_p50": _pctl(maes, 50),
  278|         "capture_ratio_p50": _pctl(caps, 50), "capture_ratio_p90": _pctl(caps, 90),
  279|         "n_with_opportunity": len(caps),
  280|         "pct_favorable_first": (round(100 * sum(1 for r in reached_1r if r["favorable_first"])
  281|                                       / len(reached_1r), 2) if reached_1r else 0.0),
  282|         "n_reached_1r": len(reached_1r),
  283|         "bars_to_first_1r_p50": _pctl(btf, 50), "bars_to_first_1r_p90": _pctl(btf, 90),
  284|         "bars_to_first_1r_p95": _pctl(btf, 95),
  285|     }

### research.forensics:_pctl  (src/research/forensics.py:243-253)
  243| def _pctl(xs: list[float], p: float):
  244|     """Nearest-rank percentile (p in [0,100]); None on empty."""
  245|     if not xs:
  246|         return None
  247|     s = sorted(xs)
  248|     if len(s) == 1:
  249|         return round(s[0], 4)
  250|     k = (len(s) - 1) * (p / 100.0)
  251|     lo = int(k)
  252|     hi = min(lo + 1, len(s) - 1)
  253|     return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 4)

### research.forensics:_clusters  (src/research/forensics.py:224-240)
  224| def _clusters(records, win: bool) -> dict:
  225|     lengths = Counter()
  226|     run = 0
  227|     longest = 0
  228|     for r in records:
  229|         is_win = r["rr_net_intrabar"] > 0
  230|         if is_win == win:
  231|             run += 1
  232|         else:
  233|             if run:
  234|                 lengths["4+" if run >= 4 else str(run)] += 1
  235|             longest = max(longest, run)
  236|             run = 0
  237|     if run:
  238|         lengths["4+" if run >= 4 else str(run)] += 1
  239|         longest = max(longest, run)
  240|     return {"max_consecutive": longest, "cluster_lengths": dict(sorted(lengths.items()))}

### research.forensics:_bucket_stats  (src/research/forensics.py:308-313)
  308| def _bucket_stats(records, key_fn) -> dict:
  309|     groups = defaultdict(list)
  310|     for r in records:
  311|         groups[key_fn(r)].append(r["rr_net_intrabar"])
  312|     return {str(k): {"n": len(v), "expectancy": round(statistics.mean(v), 6), "pf": _pf(v)}
  313|             for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}

### research.forensics:_damage_by  (src/research/forensics.py:316-321)
  316| def _damage_by(records, key_fn) -> dict:
  317|     groups = defaultdict(list)
  318|     for r in records:
  319|         groups[key_fn(r)].append(r["damage_rr"])
  320|     return {str(k): round(statistics.mean(v), 6)
  321|             for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}
STUBS (callees outside this flow - signature + first docstring line only)
- research.forensics:_pf  src/research/forensics.py:136  `def _pf(rrs: list[float]) -> float:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
pct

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

