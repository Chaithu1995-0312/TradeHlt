
============================== PACKET B-0165 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0165 (tier B) - root research.cross_family_join:join_families
- Intended behaviour (spec):
  [research.cross_family_join] (authority: src/research/cross_family_join.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Pure cross-family join helpers (layer-trace / interpreter / opportunity).
  - DRAFT support for docs/implementation_plan/cross-family-run-join.md.
  - - Primary key: recorded run_id (exact string match, or via alias_map). - Secondary key: (instrument, bar_ts) with per-family field aliases. - F-101: never invent equality by clock arithmetic; alias_map must be recorded evidence (e.g. layer_trace.preexisting_run_ids values), not recomputed timestamps.
  - No I/O. No economic claims. Does not mutate family trace_id meanings.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): join_families -> join_on_run_id -> index_by_run_id -> normalize_run_id
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.cross_family_join:join_families  (src/research/cross_family_join.py:147-169)
  147| def join_families(
  148|     *,
  149|     layer_trace: Sequence[Mapping[str, Any]],
  150|     interpreters: Sequence[Mapping[str, Any]],
  151|     opportunities: Sequence[Mapping[str, Any]],
  152|     alias_map: Optional[Mapping[str, str]] = None,
  153| ) -> dict[str, list[tuple[Mapping[str, Any], Mapping[str, Any]]]]:
  154|     """Return all three directed pair joins (primary run_id, with bar fallback unused here).
  155| 
  156|     Callers that need fallback should use join_on_instrument_bar when primary is empty
  157|     for a given left row — see tests for the explicit fallback pattern.
  158|     """
  159|     return {
  160|         "layer_trace_to_interpreter": join_on_run_id(
  161|             layer_trace, interpreters, alias_map=alias_map
  162|         ),
  163|         "layer_trace_to_opportunity": join_on_run_id(
  164|             layer_trace, opportunities, alias_map=alias_map
  165|         ),
  166|         "interpreter_to_opportunity": join_on_run_id(
  167|             interpreters, opportunities, alias_map=alias_map
  168|         ),
  169|     }

### research.cross_family_join:join_on_run_id  (src/research/cross_family_join.py:108-125)
  108| def join_on_run_id(
  109|     left: Sequence[Mapping[str, Any]],
  110|     right: Sequence[Mapping[str, Any]],
  111|     *,
  112|     left_run_field: str = "run_id",
  113|     right_run_field: str = "run_id",
  114|     alias_map: Optional[Mapping[str, str]] = None,
  115| ) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
  116|     """Primary join: exact recorded run_id (after alias normalization)."""
  117|     right_idx = index_by_run_id(right, run_id_field=right_run_field, alias_map=alias_map)
  118|     pairs: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
  119|     for lrow in left:
  120|         rid = normalize_run_id(str(lrow.get(left_run_field) or ""), alias_map)
  121|         if not rid:
  122|             continue
  123|         for rrow in right_idx.get(rid, []):
  124|             pairs.append((lrow, rrow))
  125|     return pairs

### research.cross_family_join:index_by_run_id  (src/research/cross_family_join.py:79-91)
   79| def index_by_run_id(
   80|     rows: Iterable[Mapping[str, Any]],
   81|     *,
   82|     run_id_field: str = "run_id",
   83|     alias_map: Optional[Mapping[str, str]] = None,
   84| ) -> dict[str, list[Mapping[str, Any]]]:
   85|     out: dict[str, list[Mapping[str, Any]]] = {}
   86|     for row in rows:
   87|         rid = normalize_run_id(str(row.get(run_id_field) or ""), alias_map)
   88|         if not rid:
   89|             continue
   90|         out.setdefault(rid, []).append(row)
   91|     return out

### research.cross_family_join:normalize_run_id  (src/research/cross_family_join.py:30-48)
   30| def normalize_run_id(run_id: str, alias_map: Optional[Mapping[str, str]] = None) -> str:
   31|     """Map a recorded run_id through an alias table to a canonical key.
   32| 
   33|     alias_map values are the preferred canonical ids; keys are aliases.
   34|     If run_id is a key, return alias_map[run_id]; if it is already a value, return it;
   35|     otherwise return run_id unchanged.
   36|     """
   37|     rid = (run_id or "").strip()
   38|     if not rid:
   39|         return ""
   40|     if not alias_map:
   41|         return rid
   42|     if rid in alias_map:
   43|         return str(alias_map[rid]).strip()
   44|     # also accept being already canonical
   45|     canon = {str(v).strip() for v in alias_map.values()}
   46|     if rid in canon:
   47|         return rid
   48|     return rid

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


============================== PACKET B-0166 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0166 (tier B) - root research.cross_sectional:Panel.__len__
- Intended behaviour (spec):
  [research.cross_sectional] (authority: src/research/cross_sectional.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cross_sectional.py — Program 5: cross-sectional relative-value (dispersion) measurement.
  - The object under test is **dispersion**, not momentum: at each rebalance bar `t` the N coins are ranked by an interpreter's score, the top-k are bought and the bottom-k sold (equal-weight, market-neutral), held `H` bars, and the long-short spread is measured NET of a flat round-trip cost. Momentum / reversal / inverse-vol are merely candidate *interpreters* of the dispersion.
  - Why a new module and not a `Hypothesis`: the M3 `Hypothesis.detect()` → `forward_walk()` path is single-instrument SL/TP geometry whose statistical unit is a trade `Outcome`. A market-neutral fixed-horizon spread has no per-leg SL/TP — its unit is *one spread return per rebalance*. So this reuses the M4 **statistics** (`permutation_p_value`, `benjamini_hochberg`) and the **cost standard** (`DEFAULT_ROUND_TRIP_BPS`) on a native panel, never the trade geometry.
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: panels iterate symbols/timestamps in sorted order; every RNG is seeded from a stable string; the serialized report carries NO wall-clock — byte-comparable across runs. NO-LOOKAHEAD: a score at bar `t` reads only closes ≤ `t`; the position is entered at `close[t]` and exited at `close[t+H]` (future bars strictly `> t`).
  - Full design: docs/research-readiness/program-5-cross-sectional-preregistration.md.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Panel.__len__ -> load_panel [i] -> _read_perp -> build_panel [i] -> _win_rate [i] -> _finalize [i] -> XSQualConfig.from_dict [i] -> HarvestSpec.kind [i]
- Called from: research.cross_sectional:_evaluate, research.cross_sectional:qualify, research.cross_sectional:qualify_harvest, scripts.research.qualify_carry:main, scripts.research.qualify_cross_sectional:main
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.cross_sectional:load_panel  (src/research/cross_sectional.py:102-163)
  102| def load_panel(csv_map: dict[str, str], perp_dir: str | None = None) -> Panel:
  103|     """Inner-join the given symbols' M15 closes on common timestamps (fail-fast on empties).
  104| 
  105|     Reuses the proven `CandleLoader` (imported lazily so unit tests that construct a `Panel`
  106|     directly never pull the heavy runtime import).
  107| 
  108|     When `perp_dir` is given (Program 6), each symbol's funding (8h) + basis (M15) are loaded and
  109|     aligned to the panel: **basis** is the contemporaneous premium-index at `t`; **funding** is
  110|     FORWARD-FILLED — the last settlement with time <= `t` (no-lookahead). `perp_dir=None` leaves the
  111|     close-only Program-5 path byte-for-byte unchanged.
  112|     """
  113|     from runtime.backtest_v2 import CandleLoader   # reuse the proven loader
  114| 
  115|     by_symbol: dict[str, dict] = {}
  116|     for symbol in sorted(csv_map):
  117|         series: dict = {}
  118|         for c in CandleLoader(csv_map[symbol], symbol).stream():
  119|             series[c.timestamp] = float(c.close)
  120|         if not series:
  121|             raise ValueError(f"load_panel: no candles for {symbol} ({csv_map[symbol]})")
  122|         by_symbol[symbol] = series
  123| 
  124|     if len(by_symbol) < 2:
  125|         raise ValueError("load_panel: cross-sectional requires >= 2 symbols")
  126| 
  127|     common = set.intersection(*(set(s) for s in by_symbol.values()))
  128| 
  129|     perp: dict = {}
  130|     if perp_dir is not None:
  131|         from data_ingestion.ohlcv_schema import parse_ohlcv_timestamp   # same parser as CandleLoader
  132|         for symbol in sorted(by_symbol):
  133|             ftimes, frates, bmap = _read_perp(perp_dir, symbol, parse_ohlcv_timestamp)
  134|             perp[symbol] = (ftimes, frates, bmap)
  135|             common &= set(bmap)                 # require a basis value at every panel ts
  136| 
  137|     if not common:
  138|         raise ValueError("load_panel: symbols share no common timestamps (inner-join empty)")
  139|     ts = tuple(sorted(common))
  140|     closes = {sym: tuple(by_symbol[sym][t] for t in ts) for sym in sorted(by_symbol)}
  141|     for sym, cs in closes.items():
  142|         if any(c <= 0 for c in cs):
  143|             raise ValueError(f"load_panel: non-positive close for {sym}")
  144| 
  145|     funding: dict = {}
  146|     basis: dict = {}
  147|     funding_settle: dict = {}
  148|     if perp_dir is not None:
  149|         for sym in sorted(by_symbol):
  150|             ftimes, frates, bmap = perp[sym]
  151|             settle_map = dict(zip(ftimes, frates))     # settlement time -> rate (8h grid ⊂ M15 grid)
  152|             f_aligned: list[float] = []
  153|             for t in ts:
  154|                 idx = bisect.bisect_right(ftimes, t) - 1   # last settlement with time <= t (ffill)
  155|                 if idx < 0:
  156|                     raise ValueError(f"load_panel: no funding settlement <= {t} for {sym}")
  157|                 f_aligned.append(frates[idx])
  158|             funding[sym] = tuple(f_aligned)
  159|             basis[sym] = tuple(bmap[t] for t in ts)
  160|             # discrete per-bar settlement: the rate IF a settlement lands on this exact bar, else 0
  161|             funding_settle[sym] = tuple(settle_map.get(t, 0.0) for t in ts)
  162| 
  163|     return Panel(tuple(sorted(by_symbol)), ts, closes, funding, basis, funding_settle)

### research.cross_sectional:_read_perp  (src/research/cross_sectional.py:66-99)
   66| def _read_perp(perp_dir, symbol: str, parse_ts):
   67|     """Read a symbol's perp side-channels from `perp_dir` (fail-fast if absent).
   68| 
   69|     Returns (funding_times sorted, funding_rates parallel, basis_map[ts->premium]). Timestamps are
   70|     parsed with the SAME parser CandleLoader uses, so they key-match the close panel exactly.
   71|     """
   72|     import csv
   73|     from pathlib import Path
   74| 
   75|     fpath = Path(perp_dir) / f"{symbol}_FUNDING_8H.csv"
   76|     bpath = Path(perp_dir) / f"{symbol}_BASIS_M15.csv"
   77|     if not fpath.exists() or not bpath.exists():
   78|         raise FileNotFoundError(
   79|             f"load_panel: perp data for {symbol} missing under {perp_dir} "
   80|             f"(need {fpath.name} + {bpath.name}). Run scripts/data/fetch_perp_funding.py."
   81|         )
   82| 
   83|     ftimes: list = []
   84|     frates: list[float] = []
   85|     with open(fpath, newline="", encoding="utf-8") as fh:
   86|         for row in csv.DictReader(fh):
   87|             ftimes.append(parse_ts(row["timestamp"]))
   88|             frates.append(float(row["funding_rate"]))
   89|     order = sorted(range(len(ftimes)), key=lambda i: ftimes[i])   # ascending by settlement time
   90|     ftimes = [ftimes[i] for i in order]
   91|     frates = [frates[i] for i in order]
   92| 
   93|     bmap: dict = {}
   94|     with open(bpath, newline="", encoding="utf-8") as fh:
   95|         for row in csv.DictReader(fh):
   96|             bmap[parse_ts(row["timestamp"])] = float(row["premium_index"])
   97|     if not ftimes or not bmap:
   98|         raise ValueError(f"load_panel: empty perp series for {symbol}")
   99|     return ftimes, frates, bmap

### research.cross_sectional:build_panel  (src/research/cross_sectional.py:166-194)
  166| def build_panel(symbols, timestamps, closes, funding=None, basis=None, funding_settle=None) -> Panel:
  167|     """Construct + validate a Panel from in-memory series (used by tests).
  168| 
  169|     `funding` / `basis` / `funding_settle` are optional; when given they must align to `timestamps`
  170|     like `closes`.
  171|     """
  172|     syms = tuple(sorted(symbols))
  173|     ts = tuple(timestamps)
  174|     n = len(ts)
  175|     out: dict[str, tuple[float, ...]] = {}
  176|     for s in syms:
  177|         cs = tuple(float(x) for x in closes[s])
  178|         if len(cs) != n:
  179|             raise ValueError(f"build_panel: {s} length {len(cs)} != {n} (misaligned)")
  180|         out[s] = cs
  181| 
  182|     def _aux(d, label: str) -> dict:
  183|         if d is None:
  184|             return {}
  185|         r: dict[str, tuple[float, ...]] = {}
  186|         for s in syms:
  187|             vs = tuple(float(x) for x in d[s])
  188|             if len(vs) != n:
  189|                 raise ValueError(f"build_panel: {label} {s} length {len(vs)} != {n} (misaligned)")
  190|             r[s] = vs
  191|         return r
  192| 
  193|     return Panel(syms, ts, out, _aux(funding, "funding"), _aux(basis, "basis"),
  194|                  _aux(funding_settle, "funding_settle"))

### research.cross_sectional:_finalize  (src/research/cross_sectional.py:467-484)
  467| def _finalize(rec: dict, bh_survivors: set, alpha: float) -> dict:
  468|     reasons = list(rec["reject_reasons"])
  469|     if rec["_insufficient"]:
  470|         verdict = INSUFFICIENT
  471|     elif reasons:
  472|         verdict = REJECT
  473|     elif not rec["beats_market"]:
  474|         verdict = REDUNDANT
  475|         reasons.append(f"REDUNDANT_vs_market: E={rec['expectancy']} <= market {rec['market_mean']}")
  476|     elif rec["name"] not in bh_survivors:
  477|         verdict = REJECT
  478|         reasons.append(f"FAILED_gate7_bh: p={rec['p_value']} not significant after BH FDR={alpha}")
  479|     else:
  480|         verdict = PROMOTE
  481|     out = {kk: vv for kk, vv in rec.items() if not kk.startswith("_")}
  482|     out["reject_reasons"] = reasons
  483|     out["verdict"] = verdict
  484|     return out

### research.cross_sectional:XSQualConfig.from_dict  (src/research/cross_sectional.py:360-380)
  360|     def from_dict(cls, d: dict) -> "XSQualConfig":
  361|         from config_layer.strict_config import require_all
  362|         k = require_all(
  363|             d,
  364|             ["k", "min_samples", "expectancy_min", "pf_min", "oos_split",
  365|              "oos_retention_min", "n_permutations", "significance_alpha",
  366|              "round_trip_bps", "warmup"],
  367|             section_name="cross_sectional", consumer="XSQualConfig",
  368|         )
  369|         return cls(
  370|             k=int(k["k"]),
  371|             min_samples=int(k["min_samples"]),
  372|             expectancy_min=float(k["expectancy_min"]),
  373|             pf_min=float(k["pf_min"]),
  374|             oos_split=float(k["oos_split"]),
  375|             oos_retention_min=float(k["oos_retention_min"]),
  376|             n_permutations=int(k["n_permutations"]),
  377|             significance_alpha=float(k["significance_alpha"]),
  378|             round_trip_bps=float(k["round_trip_bps"]),
  379|             warmup=int(k["warmup"]),
  380|         )
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): Panel.__len__, _win_rate, HarvestSpec.kind

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.stream[2], cls, parse_ts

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


============================== PACKET B-0167 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0167 (tier B) - root research.cross_sectional:qualify
- Intended behaviour (spec):
  [research.cross_sectional] (authority: src/research/cross_sectional.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cross_sectional.py — Program 5: cross-sectional relative-value (dispersion) measurement.
  - The object under test is **dispersion**, not momentum: at each rebalance bar `t` the N coins are ranked by an interpreter's score, the top-k are bought and the bottom-k sold (equal-weight, market-neutral), held `H` bars, and the long-short spread is measured NET of a flat round-trip cost. Momentum / reversal / inverse-vol are merely candidate *interpreters* of the dispersion.
  - Why a new module and not a `Hypothesis`: the M3 `Hypothesis.detect()` → `forward_walk()` path is single-instrument SL/TP geometry whose statistical unit is a trade `Outcome`. A market-neutral fixed-horizon spread has no per-leg SL/TP — its unit is *one spread return per rebalance*. So this reuses the M4 **statistics** (`permutation_p_value`, `benjamini_hochberg`) and the **cost standard** (`DEFAULT_ROUND_TRIP_BPS`) on a native panel, never the trade geometry.
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: panels iterate symbols/timestamps in sorted order; every RNG is seeded from a stable string; the serialized report carries NO wall-clock — byte-comparable across runs. NO-LOOKAHEAD: a score at bar `t` reads only closes ≤ `t`; the position is entered at `close[t]` and exited at `close[t+H]` (future bars strictly `> t`).
  - Full design: docs/research-readiness/program-5-cross-sectional-preregistration.md.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): long_only_weights -> market_weights [i] -> random_ls_weights [i] -> net_series [i] -> _evaluate [i] -> _mean -> _profit_factor -> _split_is_oos
- Called from: research.cross_sectional:_harvest_series, research.cross_sectional:_interpreter_series, research.cross_sectional:qualify, research.cross_sectional:qualify_harvest
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.cross_sectional:long_only_weights  (src/research/cross_sectional.py:249-254)
  249| def long_only_weights(score: dict[str, float], k: int) -> dict[str, float]:
  250|     order = _ranked(score)
  251|     w = {s: 0.0 for s in score}
  252|     for s in order[:k]:
  253|         w[s] = 1.0 / k
  254|     return w

### research.cross_sectional:random_ls_weights  (src/research/cross_sectional.py:270-278)
  270| def random_ls_weights(symbols, k: int, rng: random.Random) -> dict[str, float]:
  271|     syms = sorted(symbols)
  272|     picks = rng.sample(syms, min(2 * k, len(syms)))
  273|     w = {s: 0.0 for s in syms}
  274|     for s in picks[:k]:
  275|         w[s] = 1.0 / k
  276|     for s in picks[k:2 * k]:
  277|         w[s] = -1.0 / k
  278|     return w

### research.cross_sectional:net_series  (src/research/cross_sectional.py:294-304)
  294| def net_series(panel: Panel, grid: list[int], weight_at, H: int,
  295|                round_trip_bps: float = DEFAULT_ROUND_TRIP_BPS) -> list[float]:
  296|     """Per-rebalance NET spread return: Σ wₛ·fwd_returnₛ − (Σ|wₛ|)·bps. `weight_at(t)`→weights."""
  297|     haircut = round_trip_bps / 10_000.0
  298|     out: list[float] = []
  299|     for t in grid:
  300|         w = weight_at(t)
  301|         gross = sum(w[s] * (panel.closes[s][t + H] / panel.closes[s][t] - 1.0) for s in w)
  302|         gross_notional = sum(abs(x) for x in w.values())
  303|         out.append(gross - gross_notional * haircut)
  304|     return out

### research.cross_sectional:_evaluate  (src/research/cross_sectional.py:410-464)
  410| def _evaluate(itp, series: dict, qcfg: XSQualConfig,
  411|               control_names=CONTROL_NAMES, market_key: str = "equal_weight_market") -> dict:
  412|     """Gates 1–6 + the redundancy check for one interpreter (BH/gate-7 applied later).
  413| 
  414|     `control_names`/`market_key` default to the Program-5 set (byte-identical for Programs 5/6);
  415|     Program 6b passes `HARVEST_CONTROL_NAMES` (adds the `cash` zero-series benchmark).
  416|     """
  417|     interp = series["_interp"]
  418|     n = len(interp)
  419|     mean_net = _mean(interp)
  420|     pf = _profit_factor(interp)
  421|     is_s, oos_s = _split_is_oos(interp, qcfg.oos_split)
  422|     is_mean, oos_mean = _mean(is_s), _mean(oos_s)
  423|     retention = (oos_mean / is_mean) if is_mean > 0 else 0.0
  424| 
  425|     control_means = {c: _mean(series[c]) for c in control_names}
  426|     win_name = max(control_means, key=lambda c: control_means[c])
  427|     win_mean = control_means[win_name]
  428|     baseline_delta = mean_net - win_mean
  429|     market_mean = control_means[market_key]
  430|     beats_market = (mean_net - market_mean) > 0
  431|     p_value = permutation_p_value(interp, series[win_name],
  432|                                   qcfg.n_permutations, _seed_for(itp.name))
  433| 
  434|     reasons: list[str] = []
  435|     insufficient = False
  436|     if n < qcfg.min_samples:
  437|         reasons.append(f"FAILED_gate1_sample: n={n} < {qcfg.min_samples}")
  438|         insufficient = True
  439|     elif mean_net < qcfg.expectancy_min:
  440|         reasons.append(f"FAILED_gate2_expectancy: E={mean_net:.6f} < {qcfg.expectancy_min}")
  441|     elif pf < qcfg.pf_min:
  442|         reasons.append(f"FAILED_gate3_profit_factor: PF={pf:.4f} < {qcfg.pf_min}")
  443|     elif baseline_delta <= 0:
  444|         reasons.append(f"FAILED_gate4_beats_control: E={mean_net:.6f} <= {win_name} {win_mean:.6f}")
  445|     elif not (is_mean > 0 and oos_mean > 0 and retention >= qcfg.oos_retention_min):
  446|         reasons.append(f"FAILED_gate5_oos_retention: is={is_mean:.6f} oos={oos_mean:.6f} "
  447|                        f"ret={retention:.4f} < {qcfg.oos_retention_min}")
  448|     elif p_value > qcfg.significance_alpha:
  449|         reasons.append(f"FAILED_gate6_permutation: p={p_value:.4f} > {qcfg.significance_alpha}")
  450| 
  451|     return {
  452|         "name": itp.name, "kind": itp.kind, "L": itp.L, "H": itp.H, "n": n,
  453|         "expectancy": round(mean_net, 8), "profit_factor": round(pf, 4),
  454|         "win_rate": round(_win_rate(interp), 4),
  455|         "is_mean": round(is_mean, 8), "oos_mean": round(oos_mean, 8),
  456|         "oos_retention": round(retention, 4),
  457|         "winning_control": win_name, "winning_control_mean": round(win_mean, 8),
  458|         "baseline_delta": round(baseline_delta, 8),
  459|         "market_mean": round(market_mean, 8), "beats_market": beats_market,
  460|         "control_means": {c: round(control_means[c], 8) for c in control_names},
  461|         "p_value": round(p_value, 6),
  462|         "_passed_1_to_6": not reasons, "_insufficient": insufficient,
  463|         "reject_reasons": reasons,
  464|     }

### research.cross_sectional:_profit_factor  (src/research/cross_sectional.py:314-319)
  314| def _profit_factor(xs: list[float]) -> float:
  315|     gp = sum(x for x in xs if x > 0)
  316|     gl = -sum(x for x in xs if x < 0)
  317|     if gl <= 0:
  318|         return _PF_CAP if gp > 0 else 0.0
  319|     return min(gp / gl, _PF_CAP)
STUBS (callees outside this flow - signature + first docstring line only)
- research.cross_sectional:_ranked  src/research/cross_sectional.py:234  `def _ranked(score: dict[str, float]) -> list[str]:`
- research.qualification:permutation_p_value  src/research/qualification.py:107  `def permutation_p_value(`  - One-sided two-sample permutation test: P(perm mean-diff >= observed) under the
- research.cross_sectional:_seed_for  src/research/cross_sectional.py:331  `def _seed_for(name: str) -> int:`
- research.cross_sectional:_win_rate  src/research/cross_sectional.py:322  `def _win_rate(xs: list[float]) -> float:`
TRIVIAL (omitted, <= 4 lines): market_weights, _mean, _split_is_oos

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


============================== PACKET B-0168 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0168 (tier B) - root research.cross_sectional:qualify
- Intended behaviour (spec):
  [research.cross_sectional] (authority: src/research/cross_sectional.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cross_sectional.py — Program 5: cross-sectional relative-value (dispersion) measurement.
  - The object under test is **dispersion**, not momentum: at each rebalance bar `t` the N coins are ranked by an interpreter's score, the top-k are bought and the bottom-k sold (equal-weight, market-neutral), held `H` bars, and the long-short spread is measured NET of a flat round-trip cost. Momentum / reversal / inverse-vol are merely candidate *interpreters* of the dispersion.
  - Why a new module and not a `Hypothesis`: the M3 `Hypothesis.detect()` → `forward_walk()` path is single-instrument SL/TP geometry whose statistical unit is a trade `Outcome`. A market-neutral fixed-horizon spread has no per-leg SL/TP — its unit is *one spread return per rebalance*. So this reuses the M4 **statistics** (`permutation_p_value`, `benjamini_hochberg`) and the **cost standard** (`DEFAULT_ROUND_TRIP_BPS`) on a native panel, never the trade geometry.
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: panels iterate symbols/timestamps in sorted order; every RNG is seeded from a stable string; the serialized report carries NO wall-clock — byte-comparable across runs. NO-LOOKAHEAD: a score at bar `t` reads only closes ≤ `t`; the position is entered at `close[t]` and exited at `close[t+H]` (future bars strictly `> t`).
  - Full design: docs/research-readiness/program-5-cross-sectional-preregistration.md.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): qualify -> _interpreter_series -> rebalance_grid -> _seed_for -> scores -> long_short_weights -> _ranked -> shuffled_weights
- Called from: research.cross_sectional:_evaluate, research.cross_sectional:_harvest_series, research.cross_sectional:long_only_weights, research.cross_sectional:qualify_harvest, scripts.research.qualify_carry:main
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.cross_sectional:qualify  (src/research/cross_sectional.py:487-509)
  487| def qualify(panel: Panel, interpreters: list[Interpreter], qcfg: XSQualConfig) -> dict:
  488|     """Run the full cohort: gates 1–6 per interpreter, then cohort BH (gate 7), then finalize."""
  489|     pre = {}
  490|     for itp in interpreters:
  491|         _, series = _interpreter_series(panel, itp, qcfg)
  492|         pre[itp.name] = _evaluate(itp, series, qcfg)
  493| 
  494|     bh_inputs = {n: r["p_value"] for n, r in pre.items() if r["_passed_1_to_6"]}
  495|     bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  496| 
  497|     results = {n: _finalize(pre[n], bh_survivors, qcfg.significance_alpha) for n in sorted(pre)}
  498|     return {
  499|         "cross_sectional_version": CROSS_SECTIONAL_VERSION,
  500|         "universe": list(panel.symbols),
  501|         "n_rebalances_total": len(panel),
  502|         "k": qcfg.k,
  503|         "round_trip_bps": qcfg.round_trip_bps,
  504|         "alpha": qcfg.significance_alpha,
  505|         "n_permutations": qcfg.n_permutations,
  506|         "controls": list(CONTROL_NAMES),
  507|         "interpreters": results,
  508|         "promoted": [n for n, r in results.items() if r["verdict"] == PROMOTE],
  509|     }

### research.cross_sectional:_interpreter_series  (src/research/cross_sectional.py:387-407)
  387| def _interpreter_series(panel, itp: Interpreter, qcfg: XSQualConfig):
  388|     """Build the interpreter's net series + each control's net series (paired, same grid/H)."""
  389|     grid = rebalance_grid(itp.L, itp.H, len(panel), qcfg.warmup)
  390|     k = qcfg.k
  391|     rng_shuf = random.Random(_seed_for(itp.name + "::shuffled"))
  392|     rng_rand = random.Random(_seed_for(itp.name + "::random_ls"))
  393| 
  394|     def sc(t):
  395|         return scores(panel, t, itp.kind, itp.L)
  396| 
  397|     weight_fns = {
  398|         "_interp": lambda t: long_short_weights(sc(t), k),
  399|         "reversed": lambda t: long_short_weights({s: -v for s, v in sc(t).items()}, k),
  400|         "shuffled": lambda t: shuffled_weights(sc(t), k, rng_shuf),
  401|         "long_only": lambda t: long_only_weights(sc(t), k),
  402|         "equal_weight_market": lambda t: market_weights(panel.symbols),
  403|         "random_ls": lambda t: random_ls_weights(panel.symbols, k, rng_rand),
  404|     }
  405|     series = {name: net_series(panel, grid, fn, itp.H, qcfg.round_trip_bps)
  406|               for name, fn in weight_fns.items()}
  407|     return grid, series

### research.cross_sectional:rebalance_grid  (src/research/cross_sectional.py:284-291)
  284| def rebalance_grid(L: int, H: int, n: int, warmup: int = 0) -> list[int]:
  285|     """Non-overlapping rebalance points: start = max(L, warmup), step H, need t+H < n."""
  286|     start = max(L, warmup)
  287|     t, grid = start, []
  288|     while t + H < n:
  289|         grid.append(t)
  290|         t += H
  291|     return grid

### research.cross_sectional:scores  (src/research/cross_sectional.py:200-228)
  200| def scores(panel: Panel, t: int, kind: str, L: int) -> dict[str, float]:
  201|     """Per-symbol cross-sectional score at bar `t` using only data in [t-L, t] (no-lookahead).
  202| 
  203|     Program-5 kinds read closes; Program-6 carry/basis kinds read the perp side-channels (trailing
  204|     mean over L, mirroring the `vol` window). Sign convention: `carry`/`basis` score = -mean (long
  205|     the LOW-funding / LOW-basis names — classic carry/convergence); the `_inv` kinds flip the sign
  206|     (long the HIGH names) so both directions are tested as separate interpreters under BH.
  207|     """
  208|     out: dict[str, float] = {}
  209|     for s in panel.symbols:
  210|         c = panel.closes[s]
  211|         if kind == "momentum":
  212|             out[s] = c[t] / c[t - L] - 1.0
  213|         elif kind == "reversal":
  214|             out[s] = -(c[t] / c[t - L] - 1.0)              # long the losers
  215|         elif kind == "vol":
  216|             rets = [c[i] / c[i - 1] - 1.0 for i in range(t - L + 1, t + 1)]
  217|             out[s] = -statistics.pstdev(rets) if len(rets) > 1 else 0.0   # long the calm
  218|         elif kind in ("carry", "carry_inv"):
  219|             f = panel.funding[s]
  220|             m = sum(f[t - L + 1:t + 1]) / L                 # trailing-mean funding (carry regime)
  221|             out[s] = -m if kind == "carry" else m           # carry: long LOW funding
  222|         elif kind in ("basis", "basis_inv"):
  223|             b = panel.basis[s]
  224|             m = sum(b[t - L + 1:t + 1]) / L                 # trailing-mean premium (basis regime)
  225|             out[s] = -m if kind == "basis" else m           # basis: long LOW basis (convergence)
  226|         else:
  227|             raise ValueError(f"scores: unknown kind {kind!r}")
  228|     return out

### research.cross_sectional:long_short_weights  (src/research/cross_sectional.py:238-246)
  238| def long_short_weights(score: dict[str, float], k: int) -> dict[str, float]:
  239|     """Top-k long (+1/k) / bottom-k short (-1/k) — market-neutral (Σw = 0)."""
  240|     order = _ranked(score)
  241|     w = {s: 0.0 for s in score}
  242|     for s in order[:k]:
  243|         w[s] += 1.0 / k
  244|     for s in order[-k:]:
  245|         w[s] += -1.0 / k
  246|     return w

### research.cross_sectional:shuffled_weights  (src/research/cross_sectional.py:262-267)
  262| def shuffled_weights(score: dict[str, float], k: int, rng: random.Random) -> dict[str, float]:
  263|     """L/S after permuting the score VALUES across symbols (destroys the ranking link)."""
  264|     syms = sorted(score)
  265|     vals = [score[s] for s in syms]
  266|     rng.shuffle(vals)
  267|     return long_short_weights(dict(zip(syms, vals)), k)
STUBS (callees outside this flow - signature + first docstring line only)
- research.cross_sectional:_evaluate  src/research/cross_sectional.py:410  `def _evaluate(itp, series: dict, qcfg: XSQualConfig,`  - Gates 1–6 + the redundancy check for one interpreter (BH/gate-7 applied later).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.cross_sectional:_finalize  src/research/cross_sectional.py:467  `def _finalize(rec: dict, bh_survivors: set, alpha: float) -> dict:`
- research.cross_sectional:long_only_weights  src/research/cross_sectional.py:249  `def long_only_weights(score: dict[str, float], k: int) -> dict[str, float]:`
- research.cross_sectional:market_weights  src/research/cross_sectional.py:257  `def market_weights(symbols) -> dict[str, float]:`
- research.cross_sectional:random_ls_weights  src/research/cross_sectional.py:270  `def random_ls_weights(symbols, k: int, rng: random.Random) -> dict[str, float]:`
- research.cross_sectional:net_series  src/research/cross_sectional.py:294  `def net_series(panel: Panel, grid: list[int], weight_at, H: int,`  - Per-rebalance NET spread return: Σ wₛ·fwd_returnₛ − (Σ|wₛ|)·bps. `weight_at(t)`→weights.
TRIVIAL (omitted, <= 4 lines): _seed_for, _ranked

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


============================== PACKET B-0169 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0169 (tier B) - root research.cross_sectional:qualify_harvest
- Intended behaviour (spec):
  [research.cross_sectional] (authority: src/research/cross_sectional.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cross_sectional.py — Program 5: cross-sectional relative-value (dispersion) measurement.
  - The object under test is **dispersion**, not momentum: at each rebalance bar `t` the N coins are ranked by an interpreter's score, the top-k are bought and the bottom-k sold (equal-weight, market-neutral), held `H` bars, and the long-short spread is measured NET of a flat round-trip cost. Momentum / reversal / inverse-vol are merely candidate *interpreters* of the dispersion.
  - Why a new module and not a `Hypothesis`: the M3 `Hypothesis.detect()` → `forward_walk()` path is single-instrument SL/TP geometry whose statistical unit is a trade `Outcome`. A market-neutral fixed-horizon spread has no per-leg SL/TP — its unit is *one spread return per rebalance*. So this reuses the M4 **statistics** (`permutation_p_value`, `benjamini_hochberg`) and the **cost standard** (`DEFAULT_ROUND_TRIP_BPS`) on a native panel, never the trade geometry.
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: panels iterate symbols/timestamps in sorted order; every RNG is seeded from a stable string; the serialized report carries NO wall-clock — byte-comparable across runs. NO-LOOKAHEAD: a score at bar `t` reads only closes ≤ `t`; the position is entered at `close[t]` and exited at `close[t+H]` (future bars strictly `> t`).
  - Full design: docs/research-readiness/program-5-cross-sectional-preregistration.md.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): qualify_harvest -> _harvest_series -> harvest_net_series -> _harvest_income_series -> _finalize_diagnostic
- Called from: scripts.research.qualify_harvest:main
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.cross_sectional:qualify_harvest  (src/research/cross_sectional.py:607-645)
  607| def qualify_harvest(panel: Panel, specs: list[HarvestSpec], qcfg: XSQualConfig) -> dict:
  608|     """Program 6b cohort. Tradeable `harvest_full` specs run the full ladder + BH and feed `promoted`;
  609|     funding-only specs are DIAGNOSTIC-only (no BH, no PROMOTE) and live in a separate `diagnostics`
  610|     appendix so they never leak authority into the ranking."""
  611|     pre: dict = {}
  612|     income: dict = {}
  613|     for spec in specs:
  614|         grid, series = _harvest_series(panel, spec, qcfg)
  615|         pre[spec.name] = _evaluate(spec, series, qcfg, HARVEST_CONTROL_NAMES, "equal_weight_market")
  616|         income[spec.name] = round(_mean(_harvest_income_series(
  617|             panel, grid, lambda t, L=spec.L: long_short_weights(scores(panel, t, "carry", L), qcfg.k),
  618|             spec.H)), 8)
  619| 
  620|     tradeable = [s.name for s in specs if s.include_price]
  621|     diagnostic = [s.name for s in specs if not s.include_price]
  622| 
  623|     bh_inputs = {n: pre[n]["p_value"] for n in tradeable if pre[n]["_passed_1_to_6"]}
  624|     bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  625| 
  626|     interpreters: dict = {}
  627|     for n in sorted(tradeable):
  628|         rec = _finalize(pre[n], bh_survivors, qcfg.significance_alpha)
  629|         rec["funding_income"] = income[n]
  630|         interpreters[n] = rec
  631|     diagnostics = {n: _finalize_diagnostic(pre[n], income[n]) for n in sorted(diagnostic)}
  632| 
  633|     return {
  634|         "cross_sectional_version": CROSS_SECTIONAL_VERSION,
  635|         "universe": list(panel.symbols),
  636|         "n_rebalances_total": len(panel),
  637|         "k": qcfg.k,
  638|         "round_trip_bps": qcfg.round_trip_bps,
  639|         "alpha": qcfg.significance_alpha,
  640|         "n_permutations": qcfg.n_permutations,
  641|         "controls": list(HARVEST_CONTROL_NAMES),
  642|         "interpreters": interpreters,      # tradeable only — the promotion surface
  643|         "diagnostics": diagnostics,        # funding-only appendix — never promotable
  644|         "promoted": [n for n, r in interpreters.items() if r["verdict"] == PROMOTE],
  645|     }

### research.cross_sectional:_harvest_series  (src/research/cross_sectional.py:575-596)
  575| def _harvest_series(panel: Panel, spec: HarvestSpec, qcfg: XSQualConfig):
  576|     """Build the spec's net harvest series + each control's (incl. the `cash` zero series)."""
  577|     grid = rebalance_grid(spec.L, spec.H, len(panel), qcfg.warmup)
  578|     k = qcfg.k
  579|     rng_shuf = random.Random(_seed_for(spec.name + "::shuffled"))
  580|     rng_rand = random.Random(_seed_for(spec.name + "::random_ls"))
  581| 
  582|     def sc(t):
  583|         return scores(panel, t, "carry", spec.L)   # carry = −mean(funding) ⇒ long LOW funding
  584| 
  585|     weight_fns = {
  586|         "_interp": lambda t: long_short_weights(sc(t), k),
  587|         "reversed": lambda t: long_short_weights({s: -v for s, v in sc(t).items()}, k),
  588|         "shuffled": lambda t: shuffled_weights(sc(t), k, rng_shuf),
  589|         "long_only": lambda t: long_only_weights(sc(t), k),
  590|         "equal_weight_market": lambda t: market_weights(panel.symbols),
  591|         "random_ls": lambda t: random_ls_weights(panel.symbols, k, rng_rand),
  592|     }
  593|     series = {name: harvest_net_series(panel, grid, fn, spec.H, qcfg.round_trip_bps, spec.include_price)
  594|               for name, fn in weight_fns.items()}
  595|     series["cash"] = [0.0] * len(grid)               # beat doing nothing
  596|     return grid, series

### research.cross_sectional:harvest_net_series  (src/research/cross_sectional.py:533-558)
  533| def harvest_net_series(panel: Panel, grid: list[int], weight_at, H: int,
  534|                        round_trip_bps: float, include_price: bool) -> list[float]:
  535|     """Per-rebalance NET harvest return for a long-low/short-high funding perp basket.
  536| 
  537|     For hold (t, t+H]: funding accrued = Σ_{i=t+1..t+H} funding_settle (a LONG perp PAYS when rate>0
  538|     ⇒ the −w sign). When `include_price`, add the perp price move ≈ spot return + basis change
  539|     (perp ≈ spot·(1+premium), so the basis-convergence PnL falls out of the premium-index change).
  540|     """
  541|     haircut = round_trip_bps / 10_000.0
  542|     out: list[float] = []
  543|     for t in grid:
  544|         w = weight_at(t)
  545|         gross_notional = sum(abs(x) for x in w.values())
  546|         total = 0.0
  547|         for s, wt in w.items():
  548|             if wt == 0.0:
  549|                 continue
  550|             fa = sum(panel.funding_settle[s][i] for i in range(t + 1, t + H + 1))  # (t, t+H]
  551|             r = -wt * fa
  552|             if include_price:
  553|                 spot_ret = panel.closes[s][t + H] / panel.closes[s][t] - 1.0
  554|                 basis_chg = panel.basis[s][t + H] - panel.basis[s][t]
  555|                 r += wt * (spot_ret + basis_chg)
  556|             total += r
  557|         out.append(total - gross_notional * haircut)
  558|     return out

### research.cross_sectional:_harvest_income_series  (src/research/cross_sectional.py:561-572)
  561| def _harvest_income_series(panel: Panel, grid: list[int], weight_at, H: int) -> list[float]:
  562|     """Pre-cost funding income per rebalance (= −Σ w·funding_accrued); reported as a diagnostic."""
  563|     out: list[float] = []
  564|     for t in grid:
  565|         w = weight_at(t)
  566|         inc = 0.0
  567|         for s, wt in w.items():
  568|             if wt == 0.0:
  569|                 continue
  570|             inc += -wt * sum(panel.funding_settle[s][i] for i in range(t + 1, t + H + 1))
  571|         out.append(inc)
  572|     return out

### research.cross_sectional:_finalize_diagnostic  (src/research/cross_sectional.py:599-604)
  599| def _finalize_diagnostic(rec: dict, funding_income: float) -> dict:
  600|     """Funding-only twin: strip private keys, assign a DIAGNOSTIC verdict (never PROMOTE)."""
  601|     out = {kk: vv for kk, vv in rec.items() if not kk.startswith("_")}
  602|     out["verdict"] = DIAGNOSTIC_POSITIVE if rec["expectancy"] > 0 else DIAGNOSTIC_NEGATIVE
  603|     out["funding_income"] = funding_income
  604|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.cross_sectional:_evaluate  src/research/cross_sectional.py:410  `def _evaluate(itp, series: dict, qcfg: XSQualConfig,`  - Gates 1–6 + the redundancy check for one interpreter (BH/gate-7 applied later).
- research.cross_sectional:_mean  src/research/cross_sectional.py:310  `def _mean(xs: list[float]) -> float:`
- research.cross_sectional:long_short_weights  src/research/cross_sectional.py:238  `def long_short_weights(score: dict[str, float], k: int) -> dict[str, float]:`  - Top-k long (+1/k) / bottom-k short (-1/k) — market-neutral (Σw = 0).
- research.cross_sectional:scores  src/research/cross_sectional.py:200  `def scores(panel: Panel, t: int, kind: str, L: int) -> dict[str, float]:`  - Per-symbol cross-sectional score at bar `t` using only data in [t-L, t] (no-lookahead).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.cross_sectional:_finalize  src/research/cross_sectional.py:467  `def _finalize(rec: dict, bh_survivors: set, alpha: float) -> dict:`
- research.cross_sectional:rebalance_grid  src/research/cross_sectional.py:284  `def rebalance_grid(L: int, H: int, n: int, warmup: int = 0) -> list[int]:`  - Non-overlapping rebalance points: start = max(L, warmup), step H, need t+H < n.
- research.cross_sectional:_seed_for  src/research/cross_sectional.py:331  `def _seed_for(name: str) -> int:`
- research.cross_sectional:shuffled_weights  src/research/cross_sectional.py:262  `def shuffled_weights(score: dict[str, float], k: int, rng: random.Random) -> dict[str, float]:`  - L/S after permuting the score VALUES across symbols (destroys the ranking link).
- research.cross_sectional:long_only_weights  src/research/cross_sectional.py:249  `def long_only_weights(score: dict[str, float], k: int) -> dict[str, float]:`
- research.cross_sectional:market_weights  src/research/cross_sectional.py:257  `def market_weights(symbols) -> dict[str, float]:`
- research.cross_sectional:random_ls_weights  src/research/cross_sectional.py:270  `def random_ls_weights(symbols, k: int, rng: random.Random) -> dict[str, float]:`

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


============================== PACKET B-0170 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0170 (tier B) - root research.envelope_offline.shadow:ShadowConfig.from_dict
- Intended behaviour (spec):
  [research.envelope_offline.shadow] (authority: src/research/envelope_offline/shadow.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Envelope shadow weight-0 logging — ENV_SHADOW_W0_V1.
  - Batch observe-only. Never imported by EngineRunner / Fusion / Planner. Every emitted line hard-codes decision_weight=0.0.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ShadowConfig.from_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.envelope_offline.shadow:ShadowConfig.from_dict  (src/research/envelope_offline/shadow.py:36-49)
   36|     def from_dict(cls, d: dict) -> "ShadowConfig":
   37|         from config_layer.strict_config import require_all
   38|         k = require_all(
   39|             d,
   40|             ["bundle_dir", "dataset_path", "out_dir", "instrument", "max_rows"],
   41|             section_name="envelope_offline.shadow", consumer="ShadowConfig",
   42|         )
   43|         return cls(
   44|             bundle_dir=str(k["bundle_dir"]),
   45|             dataset_path=str(k["dataset_path"]),
   46|             out_dir=str(k["out_dir"]),
   47|             instrument=str(k["instrument"]),
   48|             max_rows=None if k["max_rows"] is None else int(k["max_rows"]),
   49|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.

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

