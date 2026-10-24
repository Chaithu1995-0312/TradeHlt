
============================== PACKET A-0243 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0243 (tier A) - root portfolio.replay:ReplayResult.to_dict
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReplayResult.to_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### portfolio.replay:ReplayResult.to_dict  (src/portfolio/replay.py:67-78)
   67|     def to_dict(self) -> dict:
   68|         return {
   69|             "authority": "SHADOW_REPLAY_NO_AUTHORITY",
   70|             "n_records": self.n_records, "n_allocated": self.n_allocated,
   71|             "n_rejected": self.n_rejected, "reason_histogram": dict(self.reason_histogram),
   72|             "allocated_realized_r": list(self.allocated_realized_r),
   73|             "allocator_pnl": self.allocator_pnl,
   74|             "take_every_base_risk": self.take_every_base_risk,
   75|             "take_every_pnl": self.take_every_pnl,
   76|             "decisions": [dict(d) for d in self.decisions],
   77|             "allocator_config": dict(self.allocator_config),
   78|         }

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


============================== PACKET A-0244 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0244 (tier A) - root portfolio.replay:replay_allocator
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): replay_allocator -> PortfolioAllocator.__init__ -> ExposureTracker.__init__ -> CorrelationEngine.__init__ -> CapitalPolicy.__init__ -> _validate -> _reason_code -> PortfolioAllocator.open_position [i]
- Called from: scripts.portfolio.replay_allocator:main

CODE (only these functions are under review; STUBS are context only)
### portfolio.replay:replay_allocator  (src/portfolio/replay.py:91-165)
   91| def replay_allocator(records: Sequence[Mapping], *,
   92|                      allocator: PortfolioAllocator | None = None) -> ReplayResult:
   93|     """Replay a closed-trade ledger through PortfolioAllocator. Read-only, deterministic.
   94| 
   95|     Args:
   96|         records: chronologically-orderable trade records (see module CONTRACT).
   97|         allocator: optional pre-configured allocator; a fresh default is built when None.
   98|                    A fresh instance is required per run — the tracker carries state.
   99|     """
  100|     alloc = allocator if allocator is not None else PortfolioAllocator()
  101| 
  102|     for i, rec in enumerate(records):
  103|         _validate(rec, i)
  104| 
  105|     # Build the interleaved OPEN/CLOSE event stream. CLOSE sorts before OPEN at the same index so
  106|     # freed capacity is available to a same-index open (deterministic tie-break; kind 0 < 1).
  107|     events = []
  108|     for i, rec in enumerate(records):
  109|         events.append((int(rec["open_index"]), 1, i))    # OPEN  (kind 1)
  110|         events.append((int(rec["close_index"]), 0, i))   # CLOSE (kind 0)
  111|     events.sort()
  112| 
  113|     taken_risk: dict[int, float] = {}                    # record idx -> allocated risk
  114|     decisions: list[dict] = [None] * len(records)        # type: ignore[list-item]
  115|     hist: dict[str, int] = {}
  116| 
  117|     for _idx, kind, i in events:
  118|         rec = records[i]
  119|         if kind == 1:                                    # OPEN
  120|             signal = {"symbol": rec["symbol"], "confidence": float(rec["confidence"])}
  121|             if "rr" in rec:
  122|                 signal["rr"] = rec["rr"]
  123|             if "regime" in rec:
  124|                 signal["regime"] = rec["regime"]
  125|             res = alloc.allocate(signal)
  126|             code = _reason_code(res["action"], res["reason"])
  127|             hist[code] = hist.get(code, 0) + 1
  128|             risk = float(res.get("risk", 0.0))
  129|             allocated = res["action"] == "ALLOCATE" and risk > 0.0
  130|             if allocated:
  131|                 alloc.open_position({"trade_id": rec["trade_id"], "symbol": rec["symbol"],
  132|                                      "risk": risk})
  133|                 taken_risk[i] = risk
  134|             decisions[i] = {
  135|                 "trade_id": rec["trade_id"], "symbol": rec["symbol"],
  136|                 "action": res["action"], "reason_code": code, "reason": res["reason"],
  137|                 "allocated_risk": risk if allocated else 0.0,
  138|                 "realized_r": float(rec["realized_r"]),
  139|                 "pnl_contrib": (risk * float(rec["realized_r"])) if allocated else None,
  140|             }
  141|         else:                                            # CLOSE
  142|             if i in taken_risk:
  143|                 alloc.close_position(rec["trade_id"])
  144| 
  145|     allocated_r = tuple(float(records[i]["realized_r"]) for i in sorted(taken_risk))
  146|     allocator_pnl = sum(taken_risk[i] * float(records[i]["realized_r"]) for i in taken_risk)
  147|     base_risk = float(alloc.policy.base_risk)
  148|     take_every_pnl = base_risk * sum(float(r["realized_r"]) for r in records)
  149| 
  150|     return ReplayResult(
  151|         n_records=len(records),
  152|         n_allocated=len(taken_risk),
  153|         n_rejected=len(records) - len(taken_risk),
  154|         reason_histogram=hist,
  155|         allocated_realized_r=allocated_r,
  156|         allocator_pnl=allocator_pnl,
  157|         take_every_base_risk=base_risk,
  158|         take_every_pnl=take_every_pnl,
  159|         decisions=tuple(decisions),
  160|         allocator_config={
  161|             "max_portfolio_risk": alloc.policy.max_portfolio_risk,
  162|             "max_per_trade": alloc.policy.max_per_trade,
  163|             "base_risk": base_risk,
  164|         },
  165|     )

### portfolio.allocator:PortfolioAllocator.__init__  (src/portfolio/allocator.py:37-45)
   37|     def __init__(
   38|         self,
   39|         exposure_tracker: ExposureTracker = None,
   40|         correlation_engine: CorrelationEngine = None,
   41|         capital_policy: CapitalPolicy = None,
   42|     ):
   43|         self.tracker = exposure_tracker or ExposureTracker()
   44|         self.corr = correlation_engine or CorrelationEngine()
   45|         self.policy = capital_policy or CapitalPolicy()

### portfolio.correlation_engine:CorrelationEngine.__init__  (src/portfolio/correlation_engine.py:59-105)
   59|     def __init__(
   60|         self,
   61|         config: Optional[dict] = None,
   62|         fetcher=None,
   63|     ):
   64|         if config is None:
   65|             from src.config_layer.production_config import get_prod_section
   66|             try:
   67|                 config = get_prod_section("portfolio")
   68|             except Exception as exc:
   69|                 raise ConfigKeyMissingError(
   70|                     ["portfolio"], section="<root>", consumer="CorrelationEngine",
   71|                 ) from exc
   72|         self._config = config
   73| 
   74|         if fetcher is None:
   75|             try:
   76|                 from src.data_ingestion.historical_fetcher import HistoricalFetcher
   77|                 fetcher = HistoricalFetcher()
   78|             except Exception as exc:
   79|                 emit_integrity_event(
   80|                     "CORRELATION_FETCHER_UNAVAILABLE", "WARNING", _SOURCE,
   81|                     {"error": str(exc)},
   82|                 )
   83|                 fetcher = None
   84|         self._fetcher = fetcher
   85| 
   86|         corr_cfg = require_section(config, "correlation", consumer="CorrelationEngine")
   87|         self._lookback_days = int(require(
   88|             corr_cfg, "lookback_days",
   89|             section_name="portfolio.correlation", consumer="CorrelationEngine",
   90|         ))
   91|         self._cache_ttl = float(require(
   92|             corr_cfg, "cache_ttl_secs",
   93|             section_name="portfolio.correlation", consumer="CorrelationEngine",
   94|         ))
   95|         self._min_obs = int(require(
   96|             corr_cfg, "min_observations",
   97|             section_name="portfolio.correlation", consumer="CorrelationEngine",
   98|         ))
   99|         self._max_stale_days = int(require(
  100|             corr_cfg, "max_staleness_days",
  101|             section_name="portfolio.correlation", consumer="CorrelationEngine",
  102|         ))
  103| 
  104|         self._cache: Optional[_CorrMatrix] = None
  105|         self._default_correlation = 0.0

### portfolio.capital_policy:CapitalPolicy.__init__  (src/portfolio/capital_policy.py:38-58)
   38|     def __init__(
   39|         self,
   40|         max_portfolio_risk: float = 0.02,
   41|         max_per_trade: float = 0.01,
   42|         base_risk: float = 0.005,
   43|         high_exposure_threshold: float = 0.015,
   44|         high_exposure_factor: float = 0.5,
   45|         high_correlation_threshold: float = 0.7,
   46|         high_correlation_factor: float = 0.6,
   47|         confidence_boost_threshold: float = 0.75,
   48|         confidence_boost_factor: float = 1.3,
   49|     ):
   50|         self.max_portfolio_risk = max_portfolio_risk
   51|         self.max_per_trade = max_per_trade
   52|         self.base_risk = base_risk
   53|         self.high_exposure_threshold = high_exposure_threshold
   54|         self.high_exposure_factor = high_exposure_factor
   55|         self.high_correlation_threshold = high_correlation_threshold
   56|         self.high_correlation_factor = high_correlation_factor
   57|         self.confidence_boost_threshold = confidence_boost_threshold
   58|         self.confidence_boost_factor = confidence_boost_factor

### portfolio.replay:_validate  (src/portfolio/replay.py:81-88)
   81| def _validate(rec: Mapping, i: int) -> None:
   82|     missing = [k for k in _REQUIRED if k not in rec]
   83|     if missing:
   84|         raise ValueError(f"record[{i}] missing required field(s): {missing}")
   85|     if int(rec["close_index"]) < int(rec["open_index"]):
   86|         raise ValueError(
   87|             f"record[{i}] close_index {rec['close_index']} < open_index {rec['open_index']}"
   88|         )

### portfolio.replay:_reason_code  (src/portfolio/replay.py:43-50)
   43| def _reason_code(action: str, reason: str) -> str:
   44|     if action == "ALLOCATE":
   45|         return _CODE_ALLOCATE
   46|     if "at max risk capacity" in reason:
   47|         return _CODE_REJECT_CAPACITY
   48|     if "trimmed risk is zero" in reason:
   49|         return _CODE_REJECT_TRIMMED_ZERO
   50|     return _CODE_REJECT_OTHER
STUBS (callees outside this flow - signature + first docstring line only)
- portfolio.allocator:PortfolioAllocator.allocate  src/portfolio/allocator.py:49  `def allocate(self, signal: dict) -> dict:`  - Decide whether to allocate capital to this signal and how much.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- data_ingestion.historical_fetcher:HistoricalFetcher.__init__  src/data_ingestion/historical_fetcher.py:223  `def __init__(self, config: Optional[dict] = None) -> None:`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- portfolio.exposure_tracker:ExposureTracker.add_position  src/portfolio/exposure_tracker.py:30  `def add_position(self, position: dict) -> None:`  - Add or update a position by trade_id.
TRIVIAL (omitted, <= 4 lines): ExposureTracker.__init__, PortfolioAllocator.open_position

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.close_position[2]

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

