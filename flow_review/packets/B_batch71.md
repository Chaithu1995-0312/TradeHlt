
============================== PACKET B-0456 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0456 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.geometry] (authority: src/semantics/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Geometry primitives GP-01..GP-06 (concept_contracts.yaml). Pure bar-vs-price predicates.
  - Equality table (frozen in the contracts, enforced by tests/semantics/test_geometry.py):
  - GP-01 PIERCE high > L (UPPER) low < L (LOWER) GP-02 BEYOND close > L close < L strict GP-03 REACH close >= L close <= L inclusive GP-04 PIERCE_AND_REJECT PIERCE and close < L PIERCE and close > L strict (SP-001) GP-05 OVERLAP bar range intersects [zone_low, zone_high], edges inclusive GP-06 DIRECTIONAL_IMPULSE F-074 contract (SP-002)
  - A close exactly AT L is neither BEYOND nor PIERCE_AND_REJECT — it is "at the level". GP-07 IN_BAND is PROPOSED (SP-003 deferred on OQ7) and deliberately not implemented.
  - GP-04 / GP-05 / GP-06 delegate to the existing authorities whose meaning matches: structure.predicates (SP-001, SP-002) and features.smc._geometry.is_mitigated.
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
  [semantics.market.levels] (authority: src/semantics/market/levels.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MKT-L01 liquidity_level and MKT-L02 derived_level.
  - A LEVEL is a price the market defined. It never carries a role (objective / stop): roles are Trading-layer bindings onto a level (I-10).
  [semantics.trading.roles] (authority: src/semantics/trading/roles.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-02 objective and TRS-03 invalidation.
  - A role names a market level. It never calls Level.with_status and never writes a level's status (I-10). Whether an invalidation closes an open position is slice 3.
  [semantics.trading.thesis] (authority: src/semantics/trading/thesis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-01 thesis. Born on the MKT-E04 bar, or not at all.
  - A sweep with no directional displacement is an episode, not a failed thesis (D2-1). FAILED / SPENT / EXPIRED record the thesis lifecycle. They do not close a position.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): mark_failed -> breach -> retrace_breach -> _empty_pid -> mark_spent [i] -> extension -> extension_reach -> reach
- Called from: semantics.execution.position:_rule_firings, semantics.integration.checks:check_thesis_lifecycle, semantics.market.events:zone_break, semantics.market.events:zone_touch
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit

CODE (only these functions are under review; STUBS are context only)
### semantics.trading.thesis:mark_failed  (src/semantics/trading/thesis.py:87-94)
   87| def mark_failed(thesis: Thesis, bar: Bar) -> Thesis:
   88|     """FAILED on MKT-E10. Sets the thesis status only; it does not close a position (D2-2)."""
   89|     if thesis.status != ACTIVE or thesis.invalidation is None:
   90|         return thesis
   91|     event = breach(thesis.invalidation, bar, thesis.direction)
   92|     if event is None:
   93|         return thesis
   94|     return _terminal(thesis, FAILED, event.bar)

### semantics.market.events:retrace_breach  (src/semantics/market/events.py:158-164)
  158| def retrace_breach(bar: Bar, level: Level, move_bias: Bias) -> Optional[MarketEvent]:
  159|     """MKT-E10. Close beyond a retracement level AGAINST the move (LONG move -> close below)."""
  160|     side = Side.LOWER if move_bias is Bias.LONG else Side.UPPER
  161|     if level.available_at > bar.index or not gp.beyond(bar, level.price, side):
  162|         return None
  163|     return MarketEvent(RETRACE_BREACH, bar.index, bar.index, _empty_pid(RETRACE_BREACH), side, None,
  164|                        level.anchor, level.price)

### semantics.trading.thesis:mark_spent  (src/semantics/trading/thesis.py:97-108)
   97| def mark_spent(thesis: Thesis, bar: Bar) -> Thesis:
   98|     """SPENT on MKT-E11 (GP-03). A spent move is not an invalidation."""
   99|     if thesis.status != ACTIVE:
  100|         return thesis
  101|     level = extension(
  102|         thesis.move_start, thesis.move_end, thesis.extension_fib,
  103|         anchor="displacement", formed_at=thesis.born_at, available_at=thesis.born_at,
  104|     )
  105|     event = extension_reach(bar, level, thesis.direction)
  106|     if event is None:
  107|         return thesis
  108|     return _terminal(thesis, SPENT, event.bar)

### semantics.market.levels:extension  (src/semantics/market/levels.py:166-171)
  166| def extension(origin: float, move_end: float, fib: float, *, anchor: str,
  167|               formed_at: int, available_at: int, timeframe: str = "M15") -> Level:
  168|     """Price at `fib` × (move_end − origin) beyond `origin`, in the move's direction."""
  169|     price = origin + fib * (move_end - origin)
  170|     side = Side.UPPER if move_end >= origin else Side.LOWER
  171|     return _derived(price, side, anchor, "extension", {"fib": float(fib)}, formed_at, available_at, timeframe)

### semantics.market.events:extension_reach  (src/semantics/market/events.py:167-173)
  167| def extension_reach(bar: Bar, level: Level, move_bias: Bias) -> Optional[MarketEvent]:
  168|     """MKT-E11. Close reaches an extension level WITH the move (inclusive)."""
  169|     side = Side.UPPER if move_bias is Bias.LONG else Side.LOWER
  170|     if level.available_at > bar.index or not gp.reach(bar, level.price, side):
  171|         return None
  172|     return MarketEvent(EXTENSION_REACH, bar.index, bar.index, _empty_pid(EXTENSION_REACH), side, None,
  173|                        level.anchor, level.price)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.trading.thesis:_terminal  src/semantics/trading/thesis.py:83  `def _terminal(thesis: Thesis, status: str, bar: int) -> Thesis:`
- semantics.geometry:beyond  src/semantics/geometry.py:33  `def beyond(bar: Bar, level: float, side: Side) -> bool:`  - GP-02 (strict).
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.market.levels:_derived  src/semantics/market/levels.py:150  `def _derived(price: float, side: Optional[Side], anchor: str, kind: str, params: dict,`
TRIVIAL (omitted, <= 4 lines): breach, _empty_pid, reach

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


============================== PACKET B-0129 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0129 (tier B) - root journal.trade_execution_link_v1_0:TradeExecutionLinkV1.__post_init__
- Intended behaviour (spec):
  [journal.trade_execution_link_v1_0] (authority: src/journal/trade_execution_link_v1_0.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - trade_execution_link_v1_0 — transport correlation layer (Tier 0B, disposable).
  - Answers "how did the identity map onto broker reality?" — the ONLY place venue / magic / comment / tickets live. Per ``docs/reference/trade_identity_contract.md`` invariant #5 (**`magic != identity`**): this record is *best-effort*; its loss or mutation must NEVER change a ``TradeIdentityV1``. Swapping MT5 → FIX rewrites THIS schema; identity is untouched.
  - Append model: one correlation row per (trade_id, order attempt). Broker retries share a `trade_id` and emit additional rows (contract: ``1 trade_id : 1..N order attempts``). Optional fields fill in as reality resolves (order → deal → position → reconstructed episode). Frozen value object; field evolution bumps SCHEMA_VERSION + migration.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeExecutionLinkV1.__post_init__ -> _utc_now_iso -> TradeExecutionLinkV1.to_dict [i] -> TradeExecutionLinkV1.from_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### journal.trade_execution_link_v1_0:TradeExecutionLinkV1.__post_init__  (src/journal/trade_execution_link_v1_0.py:41-47)
   41|     def __post_init__(self) -> None:
   42|         if not self.trade_id:
   43|             raise ValueError("TradeExecutionLinkV1.trade_id must be non-empty")
   44|         if not self.venue:
   45|             raise ValueError("TradeExecutionLinkV1.venue must be non-empty")
   46|         if not self.created_at:
   47|             object.__setattr__(self, "created_at", _utc_now_iso())
TRIVIAL (omitted, <= 4 lines): _utc_now_iso, TradeExecutionLinkV1.to_dict, TradeExecutionLinkV1.from_dict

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


============================== PACKET B-0130 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0130 (tier B) - root journal.trade_identity_v1_0:TradeIdentityV1.__post_init__
- Intended behaviour (spec):
  [journal.trade_identity_v1_0] (authority: src/journal/trade_identity_v1_0.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - trade_identity_v1_0 — the sacred minimum trade identity (Tier 0A).
  - `TradeIdentityV1` is the SMALLEST IMMUTABLE TRUTH that links a prediction (alert) to everything that later references a trade. It carries ONLY fields that no future venue / config / model / workflow change can ever touch — `trade_id`, `alert_id`, `created_at`.
  - Deliberately NOT here (each is a separate bounded context keyed by `trade_id`, added in Tier 0B so identity stays permanent while they churn): * symbol / direction → recoverable via `alert_id`; not duplicated here * magic / comment / tickets / episode_id / position_id → transport (TradeExecutionLinkV1) * config_hash / model_version / promotion / strategy_id → governance (TradeProvenanceV1) * approval state machine → human workflow (ExecutionIntentV1)
  - Frozen value object. Field evolution MUST bump SCHEMA_VERSION and add a migration (schema-stable pillar), mirroring ``mt5_analytics/schemas/position_episode_v1_0.py``. Reconciles with the existing ``TradeRecord.trade_id`` (``src/journal/schema.py``) — this is the canonical minter of that id, not a second notion.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeIdentityV1.__post_init__ -> TradeIdentityV1.new [i] -> mint_trade_id -> _utc_now_iso -> TradeIdentityV1.to_dict [i] -> TradeIdentityV1.from_dict [i]
- Called from: runtime.backtest_v2:BacktestRunner.run, tools.tv_forensic.annotate:annotate, tools.tv_forensic.annotate_engine_events:main, tools.tv_forensic.annotate_shot05:main, tools.tv_forensic.annotate_shot06:main

CODE (only these functions are under review; STUBS are context only)
### journal.trade_identity_v1_0:TradeIdentityV1.new  (src/journal/trade_identity_v1_0.py:65-81)
   65|     def new(
   66|         cls,
   67|         alert_id: str,
   68|         *,
   69|         trade_id: "str | None" = None,
   70|         created_at: "str | None" = None,
   71|     ) -> "TradeIdentityV1":
   72|         """Mint a new identity from an `alert_id`.
   73| 
   74|         `trade_id` / `created_at` are injectable so callers (and tests) can supply
   75|         deterministic values; otherwise they are minted / stamped now.
   76|         """
   77|         return cls(
   78|             trade_id=trade_id or mint_trade_id(),
   79|             alert_id=alert_id,
   80|             created_at=created_at or _utc_now_iso(),
   81|         )

### journal.trade_identity_v1_0:mint_trade_id  (src/journal/trade_identity_v1_0.py:37-46)
   37| def mint_trade_id() -> str:
   38|     """Mint a fresh, OPAQUE, unique trade_id for one intent-to-trade.
   39| 
   40|     `trade_id` is the EXECUTION-INTENT identity: minted once at the decision-to-act
   41|     (``ExecutionIntentV1`` PROPOSED), transport/venue-independent, stable forever. It is a
   42|     bare ``uuid4().hex`` and embeds NOTHING — no ``alert_id``, symbol, venue, or timestamp.
   43|     The research lineage (``alert_id``) is carried as a SEPARATE field, never encoded here;
   44|     downstream must NEVER parse a trade_id. Contract: ``docs/reference/trade_identity_contract.md``.
   45|     """
   46|     return _uuid.uuid4().hex
TRIVIAL (omitted, <= 4 lines): TradeIdentityV1.__post_init__, _utc_now_iso, TradeIdentityV1.to_dict, TradeIdentityV1.from_dict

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


============================== PACKET B-0131 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0131 (tier B) - root journal.trade_logger:TradeLogger.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeLogger.from_prod_config -> TradeLogger.__init__ [i] -> TradeLogger.log [i] -> TradeLogger.load_all [i]
- Called from: search.regime_weight_searcher:RegimeWeightSearcher._search_regime

CODE (only these functions are under review; STUBS are context only)
### journal.trade_logger:TradeLogger.from_prod_config  (src/journal/trade_logger.py:46-61)
   46|     def from_prod_config(cls, log_path: Optional[str] = None) -> "TradeLogger":
   47|         """Production constructor — fail-fast. Strict-reads ``trade_journal.max_corruption_ratio``
   48|         (§6.5 A1). The import is lazy so importing this module stays config-dependency-free.
   49| 
   50|         This is the single source of truth for the corruption threshold:
   51|         ``replay.replay_memory_engine`` reads the SAME key rather than keeping its own copy
   52|         (§6.2 rule 5 — one truth, one home)."""
   53|         from config_layer.production_config import get_prod_section
   54|         section = get_prod_section("trade_journal")
   55|         if not isinstance(section, dict) or "max_corruption_ratio" not in section:
   56|             raise KeyError(
   57|                 "Required config key 'max_corruption_ratio' missing from 'trade_journal' "
   58|                 "section. Add it to the production config (config-first doctrine: no silent "
   59|                 "defaults)."
   60|             )
   61|         return cls(log_path=log_path, max_corruption_ratio=float(section["max_corruption_ratio"]))

### journal.trade_logger:TradeLogger.__init__  (src/journal/trade_logger.py:63-71)
   63|     def __init__(
   64|         self,
   65|         log_path: Optional[str] = None,
   66|         # Two-tier: this module-constant default is the TEST / programmatic seam; the live path
   67|         # supplies the value via from_prod_config (fail-fast, no silent config default).
   68|         max_corruption_ratio: float = MAX_CORRUPTION_RATIO,
   69|     ):
   70|         self._path = Path(log_path) if log_path else _DEFAULT_LOG
   71|         self._max_corruption_ratio = float(max_corruption_ratio)

### journal.trade_logger:TradeLogger.log  (src/journal/trade_logger.py:73-99)
   73|     def log(self, record: TradeRecord) -> None:
   74|         # Primary write — outcome-level JSONL (trade_journal.jsonl)
   75|         self._path.parent.mkdir(parents=True, exist_ok=True)
   76|         try:
   77|             with open(self._path, "a", encoding="utf-8") as f:
   78|                 f.write(record.to_json() + "\n")
   79|         except Exception as exc:
   80|             log.warning("TradeLogger: write failed: %s", exc)
   81| 
   82|         # Secondary write — route through Collector for unified audit trail.
   83|         # Maps TradeRecord fields to Collector.log() dict format.
   84|         if _COLLECTOR_AVAILABLE and _collector_mod is not None:
   85|             try:
   86|                 _collector_record = {
   87|                     "features": {"id": record.trade_id, "symbol": record.symbol},
   88|                     "engines": {},
   89|                     "decision": record.engine_action or record.override_action or "UNKNOWN",
   90|                     "pnl": record.pnl,
   91|                     "fusion": {},
   92|                     "kind": "trade_outcome",
   93|                     "result": record.result,
   94|                     "regime": record.regime,
   95|                     "rr": record.rr,
   96|                 }
   97|                 _collector_mod.Collector().log(_collector_record)
   98|             except Exception as exc:
   99|                 log.debug("TradeLogger: Collector routing failed (ignored): %s", exc)

### journal.trade_logger:TradeLogger.load_all  (src/journal/trade_logger.py:101-148)
  101|     def load_all(self) -> list:
  102|         """Load all TradeRecord dicts from the log file.
  103| 
  104|         Malformed lines no longer fail silently — they emit a JSONL_CORRUPTION
  105|         integrity event and (if the file is >10% malformed) a
  106|         JSONL_CORRUPTION_THRESHOLD_EXCEEDED event. The return shape is
  107|         unchanged: a list of dicts for the valid lines.
  108|         """
  109|         if not self._path.exists():
  110|             return []
  111|         records: list = []
  112|         malformed = 0
  113|         valid = 0
  114|         with open(self._path, encoding="utf-8") as f:
  115|             for lineno, line in enumerate(f, 1):
  116|                 line = line.strip()
  117|                 if not line:
  118|                     continue
  119|                 try:
  120|                     records.append(json.loads(line))
  121|                     valid += 1
  122|                 except json.JSONDecodeError as exc:
  123|                     malformed += 1
  124|                     emit_integrity_event(
  125|                         "JSONL_CORRUPTION",
  126|                         "WARNING",
  127|                         "src.journal.trade_logger",
  128|                         {
  129|                             "path":        str(self._path),
  130|                             "line_number": lineno,
  131|                             "raw_preview": line[:160],
  132|                             "error":       str(exc),
  133|                         },
  134|                     )
  135|         total = malformed + valid
  136|         if total and (malformed / total) > self._max_corruption_ratio:
  137|             emit_integrity_event(
  138|                 "JSONL_CORRUPTION_THRESHOLD_EXCEEDED",
  139|                 "ERROR",
  140|                 "src.journal.trade_logger",
  141|                 {
  142|                     "path":             str(self._path),
  143|                     "malformed_lines":  malformed,
  144|                     "valid_lines":      valid,
  145|                     "corruption_ratio": malformed / total,
  146|                 },
  147|             )
  148|         return records
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- core.collector:Collector.__init__  src/core/collector.py:197  `def __init__(self):`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.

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


============================== PACKET B-0457 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0457 (tier B) - root validation_access.ladder:LadderResult.to_dict
- Intended behaviour (spec):
  [validation_access.ladder] (authority: src/validation_access/ladder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - VA-XAUUSD-M15 sequential validation ladder: S → I → F → E.
  - Design freeze: docs/governance/VALIDATION_ACCESS_VA_XAUUSD_M15.md
  - Authority: access/packaging only — no runtime, fusion, sizing, or promotion.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LadderResult.to_dict -> _run_i [i] -> _parse_impl_artifact -> _rel_to_root -> _sha256_file -> _run_f [i] -> _run_e [i]
- Called from: validation_access.ladder:_run_s, validation_access.ladder:run_ladder

CODE (only these functions are under review; STUBS are context only)
### validation_access.ladder:_run_i  (src/validation_access/ladder.py:270-319)
  270| def _run_i(root: Path, *, live_impl: bool) -> RungResult:
  271|     name = "implementation_model_harness"
  272|     if live_impl:
  273|         try:
  274|             # Import harness module by path to avoid package pollution
  275|             mod_path = root / "scripts" / "analysis" / "implementation_model_validation_xauusd.py"
  276|             mod = load_py(mod_path, "implementation_model_validation_xauusd")
  277|             rc = int(mod.main())
  278|             latest = root / IMPL_LATEST_REL
  279|             if latest.is_file():
  280|                 data = json.loads(latest.read_text(encoding="utf-8"))
  281|                 r = _parse_impl_artifact(data, latest, root)
  282|                 r.details["mode"] = "live_harness"
  283|                 r.details["harness_exit"] = rc
  284|                 return r
  285|             return RungResult(
  286|                 code="I", name=name, status="ERROR",
  287|                 summary=f"live harness exit={rc} but LATEST artifact missing",
  288|                 blockers=["missing_latest_after_live"],
  289|                 details={"mode": "live_harness", "harness_exit": rc},
  290|             )
  291|         except Exception as e:
  292|             return RungResult(
  293|                 code="I", name=name, status="ERROR",
  294|                 summary=f"live impl harness failed: {type(e).__name__}: {e}",
  295|                 blockers=["live_impl_error"],
  296|                 details={"error": str(e), "mode": "live_harness"},
  297|             )
  298| 
  299|     for rel in (IMPL_FREEZE_REL, IMPL_LATEST_REL):
  300|         path = root / rel
  301|         if path.is_file():
  302|             try:
  303|                 data = json.loads(path.read_text(encoding="utf-8"))
  304|             except Exception as e:
  305|                 return RungResult(
  306|                     code="I", name=name, status="ERROR",
  307|                     summary=f"impl artifact unreadable: {e}",
  308|                     blockers=["impl_read_error"],
  309|                     evidence_paths=[rel],
  310|                 )
  311|             r = _parse_impl_artifact(data, path, root)
  312|             r.details["mode"] = "freeze_or_latest"
  313|             return r
  314| 
  315|     return RungResult(
  316|         code="I", name=name, status="FAIL",
  317|         summary="no implementation validation artifact found; run harness or --live-impl",
  318|         blockers=["missing_impl_artifact"],
  319|     )

### validation_access.ladder:_parse_impl_artifact  (src/validation_access/ladder.py:227-267)
  227| def _parse_impl_artifact(data: dict[str, Any], path: Path, root: Path) -> RungResult:
  228|     name = "implementation_model_harness"
  229|     meta = data.get("meta") or {}
  230|     acceptance = meta.get("acceptance_checks") or {}
  231|     fail_open = acceptance.get("fail_open_count")
  232|     if fail_open is None:
  233|         fms = acceptance.get("failure_mode_summary") or data.get("failure_mode_summary") or {}
  234|         fail_open = sum(1 for v in fms.values() if v == "FAIL_OPEN")
  235|         if not fms:
  236|             matrix = data.get("execution_matrix") or []
  237|             fail_open = sum(
  238|                 1 for row in matrix
  239|                 if isinstance(row, dict) and row.get("failure_mode") == "FAIL_OPEN"
  240|             )
  241|     fail_open = int(fail_open or 0)
  242|     fms = (
  243|         acceptance.get("failure_mode_summary")
  244|         or data.get("failure_mode_summary")
  245|         or {}
  246|     )
  247|     status = "PASS" if fail_open == 0 else "FAIL"
  248|     rel_s = _rel_to_root(path, root)
  249|     corpus_pin = acceptance.get("corpus_pin_match")
  250|     if corpus_pin is None:
  251|         corpus_pin = (data.get("corpus") or {}).get("pin_match")
  252|     return RungResult(
  253|         code="I", name=name, status=status,
  254|         summary=f"fail_open_count={fail_open}; modes={fms}",
  255|         details={
  256|             "fail_open_count": fail_open,
  257|             "failure_mode_summary": fms,
  258|             "acceptance": meta.get("acceptance"),
  259|             "active_version": meta.get("active_version"),
  260|             "corpus_pin_match": corpus_pin,
  261|             "milestone": meta.get("milestone"),
  262|             "artifact_sha256": _sha256_file(path),
  263|             "source": rel_s,
  264|         },
  265|         blockers=[] if status == "PASS" else ["fail_open_detected"],
  266|         evidence_paths=[rel_s],
  267|     )

### validation_access.ladder:_sha256_file  (src/validation_access/ladder.py:76-83)
   76| def _sha256_file(path: Path) -> Optional[str]:
   77|     if not path.is_file():
   78|         return None
   79|     h = hashlib.sha256()
   80|     with path.open("rb") as f:
   81|         for chunk in iter(lambda: f.read(1 << 20), b""):
   82|             h.update(chunk)
   83|     return h.hexdigest()

### validation_access.ladder:_run_f  (src/validation_access/ladder.py:324-379)
  324| def _run_f(root: Path) -> RungResult:
  325|     name = "feature_cert_ontology_surface"
  326|     try:
  327|         # feature_surface_query is a script module — load via shared choke-point
  328|         mod_path = root / "scripts" / "governance" / "feature_surface_query.py"
  329|         # Drop stale broken module if a prior load left a shell
  330|         if "feature_surface_query" in sys.modules:
  331|             mod = sys.modules["feature_surface_query"]
  332|             if not hasattr(mod, "FeatureSurfaceIndex"):
  333|                 del sys.modules["feature_surface_query"]
  334|         fsq = load_py(mod_path, "feature_surface_query")
  335| 
  336|         idx = fsq.FeatureSurfaceIndex.load(root)
  337|         summary = idx.summary()
  338|     except Exception as e:
  339|         return RungResult(
  340|             code="F", name=name, status="ERROR",
  341|             summary=f"feature surface query failed: {type(e).__name__}: {e}",
  342|             blockers=["feature_surface_error"],
  343|             details={"error": str(e)},
  344|         )
  345| 
  346|     meta = summary.get("meta") or {}
  347|     closure = summary.get("closure_histogram") or {}
  348|     n_vector = int(summary.get("n_vector") or 0)
  349|     closed = int(closure.get("CLOSED") or 0)
  350|     none_n = int(closure.get("None") or closure.get("none") or 0)
  351|     # also count non-closed
  352|     non_closed = sum(int(v) for k, v in closure.items() if str(k).upper() != "CLOSED")
  353|     surface_status = meta.get("surface_status") or meta.get("closure_verdict")
  354|     if n_vector > 0 and closed == n_vector and non_closed == 0:
  355|         status = "PASS"
  356|         summary_s = f"surface CLOSED {closed}/{n_vector}"
  357|     elif closed > 0 and non_closed > 0:
  358|         status = "PARTIAL"
  359|         summary_s = f"surface PARTIAL closed={closed} other={non_closed} vector={n_vector}"
  360|     else:
  361|         status = "FAIL"
  362|         summary_s = f"surface not closed: {closure} vector={n_vector} status={surface_status}"
  363| 
  364|     return RungResult(
  365|         code="F", name=name, status=status,
  366|         summary=summary_s,
  367|         details={
  368|             "n_vector": n_vector,
  369|             "closure_histogram": closure,
  370|             "pit_histogram": summary.get("pit_histogram"),
  371|             "surface_status": surface_status,
  372|             "closure_verdict": meta.get("closure_verdict"),
  373|             "active_version": meta.get("active_version"),
  374|             "stale_artifacts": meta.get("stale_artifacts"),
  375|             "artifact_warnings": meta.get("artifact_warnings"),
  376|         },
  377|         blockers=[] if status == "PASS" else ["feature_surface_not_fully_closed"],
  378|         evidence_paths=["scripts/governance/feature_surface_query.py --summary"],
  379|     )

### validation_access.ladder:_run_e  (src/validation_access/ladder.py:384-457)
  384| def _run_e(root: Path) -> RungResult:
  385|     name = "economic_measurement_contract"
  386|     profiles_dir = root / MC_PROFILES_REL
  387|     charter = root / MC_CHARTER_REL
  388|     profiles: list[dict[str, Any]] = []
  389|     if profiles_dir.is_dir():
  390|         for p in sorted(profiles_dir.glob("*.json")):
  391|             try:
  392|                 data = json.loads(p.read_text(encoding="utf-8"))
  393|             except Exception:
  394|                 profiles.append({"path": str(p.name), "error": "unreadable"})
  395|                 continue
  396|             profiles.append({
  397|                 "path": p.name,
  398|                 "profile_id": data.get("profile_id"),
  399|                 "lifecycle": data.get("lifecycle"),
  400|                 "version": data.get("version"),
  401|                 "asset_class": (data.get("profile") or {}).get("asset_class"),
  402|             })
  403| 
  404|     # Sealed MC-* instances: look under docs/governance and configs for MC-*.json
  405|     sealed: list[str] = []
  406|     draft_mc: list[str] = []
  407|     for base in (root / "docs" / "governance", root / "configs" / "research"):
  408|         if not base.is_dir():
  409|             continue
  410|         for p in base.rglob("MC-*.json"):
  411|             try:
  412|                 data = json.loads(p.read_text(encoding="utf-8"))
  413|             except Exception:
  414|                 continue
  415|             life = str(data.get("lifecycle") or data.get("trust_status") or "").upper()
  416|             rel = str(p.relative_to(root)).replace("\\", "/")
  417|             if "SEAL" in life or life == "SEALED":
  418|                 sealed.append(rel)
  419|             else:
  420|                 draft_mc.append(rel)
  421| 
  422|     n_sealed = len(sealed)
  423|     # Status is OPEN until any sealed MC exists (honest economic access)
  424|     if n_sealed > 0:
  425|         status = "PASS"
  426|         summary_s = f"sealed_MC_count={n_sealed}"
  427|     else:
  428|         status = "OPEN"
  429|         summary_s = (
  430|             f"MEASUREMENT_LAYER OPEN; sealed_MC_count=0; "
  431|             f"profiles={len(profiles)} (DRAFT defaults only)"
  432|         )
  433| 
  434|     metals = next(
  435|         (p for p in profiles if p.get("profile_id") == "MP-METALS-MT5"
  436|          or "metals" in str(p.get("path", "")).lower()),
  437|         None,
  438|     )
  439|     return RungResult(
  440|         code="E", name=name, status=status,
  441|         summary=summary_s,
  442|         details={
  443|             "sealed_mc_count": n_sealed,
  444|             "sealed_paths": sealed,
  445|             "draft_mc_paths": draft_mc[:20],
  446|             "profiles": profiles,
  447|             "metals_profile": metals,
  448|             "charter_present": charter.is_file(),
  449|             "charter": MC_CHARTER_REL,
  450|             "note": (
  451|                 "Profiles are NOT sealed contracts. OPEN means no economic claim "
  452|                 "is admissible under Measurement Contract yet."
  453|             ),
  454|         },
  455|         blockers=[] if status == "PASS" else ["no_sealed_measurement_contract"],
  456|         evidence_paths=[MC_CHARTER_REL, MC_PROFILES_REL],
  457|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): LadderResult.to_dict, _rel_to_root

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], ?.summary[12]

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


============================== PACKET B-0458 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0458 (tier B) - root validation_access.ladder:_run_s
- Intended behaviour (spec):
  [research.synthetic.ontology] (authority: src/research/synthetic/ontology.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ontology.py — loader + six-layer binder for the market-story ontology.
  - Reads configs/research/market_story_ontology.yaml (descriptive-only; §6.5 grants NO runtime or promotion authority) and validates a StorySpec against the real executable substrate:
  - L1 family — family exists & active; phase structure-skeleton ⊆ canonical_state_sequence L2 states — every declared/used market state exists; phase tags are structure-layer states L3 crt_states — phase-derived CRT path == expected AND is a legal walk in VALID_TRANSITIONS L4 features — expected_feature_signature ⊆ CANONICAL_FEATURES ∩ (union of state signatures) L5 engines — produced engine scores map to the declared bands L6 outcome — produced forward_walk outcome == expected (+ rr floor when TP_HIT)
  - CRT-path truth is read from config_layer (the authoritative enum + seed graph) — never duplicated.
  [research.synthetic.story_builder] (authority: src/research/synthetic/story_builder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - story_builder.py — turn a StorySpec into an intended-vs-produced golden trace + six-layer binding.
  - Generalizes scripts/research/erp_synth_4h_trace.py: the warmup pattern, geometry consistency, designed engine feature contract, closed-form intended scores, and the REAL engine callables are reused verbatim. Nothing is written to disk here — `build_story()` returns in-memory artifacts; the driver (scripts/research/story_library_build.py) is the sole writer.
  [research.synthetic.story_registry] (authority: src/research/synthetic/story_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - story_registry.py — the single collection point for every registered StorySpec.
  - Adding a story = adding a StorySpec to its family module under stories/ (geometry in CODE, D-23).
  [validation_access.ladder] (authority: src/validation_access/ladder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - VA-XAUUSD-M15 sequential validation ladder: S → I → F → E.
  - Design freeze: docs/governance/VALIDATION_ACCESS_VA_XAUUSD_M15.md
  - Authority: access/packaging only — no runtime, fusion, sizing, or promotion.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _run_s -> StoryOntology.__init__ -> load_raw -> all_stories -> build_story -> build_bars -> _ohlc -> bars_to_df
- Called from: scripts.research.story_library_build:main

CODE (only these functions are under review; STUBS are context only)
### validation_access.ladder:_run_s  (src/validation_access/ladder.py:108-215)
  108| def _run_s(root: Path, *, live_story: bool) -> RungResult:
  109|     name = "story_six_layer_semantic"
  110|     ontology = root / STORY_ONTOLOGY_REL
  111|     index_path = root / STORY_INDEX_REL
  112|     evidence = [STORY_ONTOLOGY_REL]
  113| 
  114|     if not ontology.is_file():
  115|         return RungResult(
  116|             code="S", name=name, status="FAIL",
  117|             summary=f"missing story ontology: {STORY_ONTOLOGY_REL}",
  118|             blockers=["missing_ontology"],
  119|         )
  120| 
  121|     if live_story:
  122|         try:
  123|             from research.synthetic.ontology import StoryOntology
  124|             from research.synthetic.story_builder import build_story
  125|             from research.synthetic.story_registry import all_stories
  126|         except Exception as e:
  127|             return RungResult(
  128|                 code="S", name=name, status="ERROR",
  129|                 summary=f"story imports failed: {type(e).__name__}: {e}",
  130|                 blockers=["import_error"],
  131|                 details={"error": str(e)},
  132|             )
  133|         onto = StoryOntology()
  134|         stories: list[dict[str, Any]] = []
  135|         all_pass = True
  136|         layer_fails: dict[str, int] = {}
  137|         for spec in all_stories():
  138|             r = build_story(spec, onto)
  139|             binding = r.get("ontology_binding") or {}
  140|             layers = (binding.get("layers") or {})
  141|             story_ok = bool(r.get("all_critical_pass") and binding.get("all_pass"))
  142|             all_pass = all_pass and story_ok
  143|             for lk, lv in layers.items():
  144|                 if isinstance(lv, dict) and not lv.get("pass", True):
  145|                     layer_fails[lk] = layer_fails.get(lk, 0) + 1
  146|             stories.append({
  147|                 "id": r.get("id"),
  148|                 "family": r.get("family"),
  149|                 "all_critical_pass": bool(r.get("all_critical_pass")),
  150|                 "ontology_binding_all_pass": bool(binding.get("all_pass")),
  151|                 "outcome": (r.get("outcome") or {}).get("outcome"),
  152|             })
  153|         evidence.append("live:build_story")
  154|         status = "PASS" if all_pass and stories else "FAIL"
  155|         return RungResult(
  156|             code="S", name=name, status=status,
  157|             summary=(
  158|                 f"live story library n={len(stories)} all_pass={all_pass}"
  159|             ),
  160|             details={
  161|                 "mode": "live",
  162|                 "n_stories": len(stories),
  163|                 "all_pass": all_pass,
  164|                 "stories": stories,
  165|                 "layer_fail_counts": layer_fails,
  166|                 "ontology_path": STORY_ONTOLOGY_REL,
  167|             },
  168|             blockers=[] if status == "PASS" else ["story_binding_or_critical_fail"],
  169|             evidence_paths=evidence,
  170|         )
  171| 
  172|     # Cached INDEX path (default — fast)
  173|     if not index_path.is_file():
  174|         return RungResult(
  175|             code="S", name=name, status="FAIL",
  176|             summary=(
  177|                 f"missing {STORY_INDEX_REL}; run story_library_build.py "
  178|                 "or pass --live-story"
  179|             ),
  180|             blockers=["missing_story_index"],
  181|             evidence_paths=evidence,
  182|         )
  183|     try:
  184|         idx = json.loads(index_path.read_text(encoding="utf-8"))
  185|     except Exception as e:
  186|         return RungResult(
  187|             code="S", name=name, status="ERROR",
  188|             summary=f"INDEX.json unreadable: {e}",
  189|             blockers=["index_read_error"],
  190|             evidence_paths=evidence + [STORY_INDEX_REL],
  191|         )
  192|     stories = list(idx.get("stories") or [])
  193|     all_pass = bool(idx.get("all_pass"))
  194|     # Re-derive from rows if flag missing
  195|     if stories and "all_pass" not in idx:
  196|         all_pass = all(
  197|             bool(s.get("all_critical_pass") and s.get("ontology_binding_all_pass"))
  198|             for s in stories
  199|         )
  200|     evidence.append(STORY_INDEX_REL)
  201|     status = "PASS" if all_pass and stories else "FAIL"
  202|     return RungResult(
  203|         code="S", name=name, status=status,
  204|         summary=f"cached INDEX n={len(stories)} all_pass={all_pass}",
  205|         details={
  206|             "mode": "cached_index",
  207|             "n_stories": len(stories),
  208|             "all_pass": all_pass,
  209|             "stories": stories,
  210|             "ontology_path": STORY_ONTOLOGY_REL,
  211|             "index_sha256": _sha256_file(index_path),
  212|         },
  213|         blockers=[] if status == "PASS" else ["story_index_not_all_pass"],
  214|         evidence_paths=evidence,
  215|     )

### research.synthetic.ontology:StoryOntology.__init__  (src/research/synthetic/ontology.py:78-83)
   78|     def __init__(self, raw: dict | None = None):
   79|         self.raw = raw if raw is not None else load_raw()
   80|         self.states: dict[str, dict] = {s["id"]: s for s in self.raw.get("market_states", [])}
   81|         self.families: dict[str, dict] = {f["id"]: f for f in self.raw.get("families", [])}
   82|         self.layers: dict[str, dict] = {ly["id"]: ly for ly in self.raw.get("layers", [])}
   83|         self.bands: dict[str, Any] = self.raw.get("engine_signature_bands", {})

### research.synthetic.story_builder:build_story  (src/research/synthetic/story_builder.py:158-224)
  158| def build_story(spec: StorySpec, ontology: StoryOntology | None = None) -> dict[str, Any]:
  159|     """Build the full intended-vs-produced trace + six-layer ontology binding for one story."""
  160|     onto = ontology or StoryOntology()
  161|     bars = build_bars(spec)
  162|     df = bars_to_df(bars)
  163|     entry_abs = spec.warmup_bars + spec.signal.entry_rel_index
  164|     entry_bar = bars[entry_abs]
  165| 
  166|     feats = _design_features(spec, entry_bar)
  167|     intended = _intended_scores(spec, feats)
  168|     produced = _produced_scores(spec, feats, entry_bar)
  169| 
  170|     # schema
  171|     try:
  172|         require_ohlcv_columns(df.columns)
  173|         validate_ohlcv_frame(df)
  174|         schema_pass = True
  175|     except Exception:  # noqa: BLE001 — schema failure is a critical check, recorded not raised
  176|         schema_pass = False
  177| 
  178|     # outcome via the governing forward_walk kernel
  179|     sig = Signal(instrument=spec.instrument, timestamp=entry_bar.timestamp, entry_index=entry_abs,
  180|                  direction=spec.signal.direction, entry=float(spec.signal.entry_price),
  181|                  sl_atr_mult=float(spec.signal.sl_atr_mult), tp_atr_mult=float(spec.signal.tp_atr_mult),
  182|                  atr=float(spec.signal.atr), meta={"story": spec.id})
  183|     future = [_FWBar(b.index, b.high, b.low, b.close) for b in bars if b.index > entry_abs]
  184|     outcome = forward_walk(sig, future, max_forward=40, exit_model="intrabar_fixed")
  185| 
  186|     engines_match = {e: math.isclose(produced[e], intended[e], abs_tol=1e-4 if e != "zone" else 1e-5)
  187|                      for e in ("crt", "gaussian", "zone", "rr")}
  188|     row_count_match = len(df) == spec.warmup_bars + len(spec.phases)
  189|     outcome_match = outcome.outcome == spec.expected_outcome
  190|     rr_ok = spec.expected_outcome != "TP_HIT" or (outcome.rr_achieved + _EPS >= spec.expected_rr_min)
  191|     all_critical_pass = bool(schema_pass and row_count_match and outcome_match and rr_ok
  192|                              and all(engines_match.values()))
  193| 
  194|     binding = onto.bind(spec, produced, outcome.outcome, outcome.rr_achieved)
  195| 
  196|     sl_price = spec.signal.entry_price + (
  197|         -1 if spec.signal.direction == "long" else 1) * spec.signal.sl_atr_mult * spec.signal.atr
  198|     tp_price = spec.signal.entry_price + (
  199|         1 if spec.signal.direction == "long" else -1) * spec.signal.tp_atr_mult * spec.signal.atr
  200| 
  201|     return {
  202|         "id": spec.id, "family": spec.family, "instrument": spec.instrument,
  203|         "story": spec.story, "timeframe": spec.timeframe,
  204|         "warmup_bars": spec.warmup_bars, "event_bars": len(spec.phases),
  205|         "entry_index": entry_abs, "direction": spec.signal.direction,
  206|         "geometry": {"entry": spec.signal.entry_price, "atr": spec.signal.atr,
  207|                      "sl_price": round(sl_price, 4), "tp_price": round(tp_price, 4),
  208|                      "sl_atr_mult": spec.signal.sl_atr_mult, "tp_atr_mult": spec.signal.tp_atr_mult},
  209|         "engines_intended": intended,
  210|         "engines_produced": produced,
  211|         "engines_match": engines_match,
  212|         "outcome": {"outcome": outcome.outcome, "rr_achieved": outcome.rr_achieved,
  213|                     "time_to_tp": outcome.time_to_tp, "time_to_failure": outcome.time_to_failure,
  214|                     "duration_candles": outcome.duration_candles,
  215|                     "mfe": outcome.mfe, "mae": outcome.mae},
  216|         "checks": {"schema_pass": schema_pass, "row_count_match": row_count_match,
  217|                    "outcome_match": outcome_match, "rr_ok": rr_ok},
  218|         "all_critical_pass": all_critical_pass,
  219|         "ontology_binding": binding,
  220|         "df": df,
  221|         "bars": [{"index": b.index, "timestamp": b.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  222|                   "open": b.open, "high": b.high, "low": b.low, "close": b.close,
  223|                   "volume": b.volume, "phase": b.phase, "note": b.note} for b in bars],
  224|     }

### research.synthetic.story_builder:build_bars  (src/research/synthetic/story_builder.py:60-77)
   60| def build_bars(spec: StorySpec) -> list[_Bar]:
   61|     """Warmup (deterministic oscillation about base_price — same pattern as erp_synth) + event bars."""
   62|     bars: list[_Bar] = []
   63|     ts = _START
   64|     for i in range(spec.warmup_bars):
   65|         if i % 2 == 0:
   66|             o, c = spec.base_price - 0.05, spec.base_price + 0.05
   67|         else:
   68|             o, c = spec.base_price + 0.05, spec.base_price - 0.05
   69|         o, h, l, c = _ohlc(o, max(o, c) + spec.range_half, min(o, c) - spec.range_half, c)
   70|         bars.append(_Bar(i, ts, o, h, l, c, 1000.0 + i, "warmup", "indicator window"))
   71|         ts += timedelta(minutes=15)
   72|     for j, ph in enumerate(spec.phases):
   73|         o, h, l, c = _ohlc(ph.o, ph.h, ph.low, ph.c)
   74|         bars.append(_Bar(spec.warmup_bars + j, ts, o, h, l, c, float(ph.volume),
   75|                          ph.market_state, ph.note))
   76|         ts += timedelta(minutes=15)
   77|     return bars

### research.synthetic.story_builder:bars_to_df  (src/research/synthetic/story_builder.py:80-88)
   80| def bars_to_df(bars: list[_Bar]) -> pd.DataFrame:
   81|     return pd.DataFrame({
   82|         "timestamp": [b.timestamp.strftime("%Y-%m-%d %H:%M:%S") for b in bars],
   83|         "open": [b.open for b in bars],
   84|         "high": [b.high for b in bars],
   85|         "low": [b.low for b in bars],
   86|         "close": [b.close for b in bars],
   87|         "volume": [b.volume for b in bars],
   88|     })
STUBS (callees outside this flow - signature + first docstring line only)
- validation_access.ladder:_sha256_file  src/validation_access/ladder.py:76  `def _sha256_file(path: Path) -> Optional[str]:`
- research.synthetic.story_builder:_design_features  src/research/synthetic/story_builder.py:91  `def _design_features(spec: StorySpec, entry_bar: _Bar) -> dict[str, Any]:`
- research.synthetic.story_builder:_intended_scores  src/research/synthetic/story_builder.py:107  `def _intended_scores(spec: StorySpec, feats: dict[str, Any]) -> dict[str, float]:`
- research.synthetic.story_builder:_produced_scores  src/research/synthetic/story_builder.py:129  `def _produced_scores(spec: StorySpec, feats: dict[str, Any], entry_bar: _Bar) -> dict[str, float]:`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:validate_ohlcv_frame  src/data_ingestion/ohlcv_schema.py:255  `def validate_ohlcv_frame(df, *, source: str = "Historical dataset") -> None:`  - Full value-integrity gate for a DataFrame. Assumes the six columns have
- research.synthetic.story_builder:_FWBar.__init__  src/research/synthetic/story_builder.py:51  `def __init__(self, index: int, high: float, low: float, close: float):`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
TRIVIAL (omitted, <= 4 lines): load_raw, all_stories, _ohlc

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.bind[2], research.contracts.Signal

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

