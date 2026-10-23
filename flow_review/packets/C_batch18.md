
============================== PACKET C-0074 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0074 (tier C) - root bitnet.zone_cosine_searcher:ZoneCandidate.to_dict
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ZoneCandidate.to_dict -> ZoneCandidate.from_dict [i] -> ZoneCandidate.__repr__ [i] -> ZoneResult.__init__ [i] -> ZoneResult.to_registry_dict [i] -> ZoneResult.__repr__ [i] -> compute_gaussian_score [i] -> load_zone_registry [i]
- Called from: engines.live_engine:BitNetZoneGate._load_registry, engines.live_engine:BitNetZoneGate.check, engines.scoring_engine:compute_gaussian_score, research.zone_label_audit:runtime_assignment, scripts.analysis.pit_swing_blast_radius:_zone_score_max

CODE (only these functions are under review; STUBS are context only)
### bitnet.zone_cosine_searcher:ZoneCandidate.to_dict  (src/bitnet/zone_cosine_searcher.py:76-84)
   76|     def to_dict(self) -> dict:
   77|         """Serialise to a plain dict (round-trips through from_dict)."""
   78|         return {
   79|             "mu":        self.mu,
   80|             "sigma":     self.sigma,
   81|             "weights":   self.weights,
   82|             "threshold": self.threshold,
   83|             "meta":      self.meta,
   84|         }

### bitnet.zone_cosine_searcher:ZoneCandidate.from_dict  (src/bitnet/zone_cosine_searcher.py:87-95)
   87|     def from_dict(cls, d: dict) -> "ZoneCandidate":
   88|         """Deserialise from a plain dict produced by to_dict()."""
   89|         return cls(
   90|             mu        = d["mu"],
   91|             sigma     = d["sigma"],
   92|             weights   = d["weights"],
   93|             threshold = d.get("threshold", 0.7),
   94|             meta      = d.get("meta", {}),
   95|         )

### bitnet.zone_cosine_searcher:ZoneCandidate.__repr__  (src/bitnet/zone_cosine_searcher.py:97-102)
   97|     def __repr__(self) -> str:  # pragma: no cover
   98|         keys = list(self.mu.keys())
   99|         return (
  100|             f"ZoneCandidate(features={keys}, threshold={self.threshold:.3f}, "
  101|             f"meta={self.meta})"
  102|         )

### bitnet.zone_cosine_searcher:ZoneResult.__init__  (src/bitnet/zone_cosine_searcher.py:122-130)
  122|     def __init__(
  123|         self,
  124|         candidate:      ZoneCandidate,
  125|         metrics:        dict,
  126|         zone_id:        str = "zone_unknown",
  127|     ) -> None:
  128|         self.candidate = candidate
  129|         self.metrics   = dict(metrics)
  130|         self.zone_id   = zone_id

### bitnet.zone_cosine_searcher:ZoneResult.to_registry_dict  (src/bitnet/zone_cosine_searcher.py:133-156)
  133|     def to_registry_dict(self) -> dict:
  134|         """
  135|         Serialise to the zone_registry.json format consumed by BitNetZoneGate.
  136| 
  137|         The live gate (live_engine.BitNetZoneGate) expects each zone entry
  138|         to be a flat dict with list-form mu/sigma/weights so that
  139|         compute_gaussian_score() can operate without key lookups.
  140|         We store the key order in a separate 'feature_keys' field so the
  141|         dict round-trips correctly.
  142|         """
  143|         keys   = list(self.candidate.mu.keys())
  144|         mu_v   = [self.candidate.mu[k]      for k in keys]
  145|         sig_v  = [self.candidate.sigma[k]   for k in keys]
  146|         wgt_v  = [self.candidate.weights[k] for k in keys]
  147|         return {
  148|             "id":           self.zone_id,
  149|             "feature_keys": keys,
  150|             "mu":           mu_v,
  151|             "sigma":        sig_v,
  152|             "weights":      wgt_v,
  153|             "threshold":    self.candidate.threshold,
  154|             "metrics":      self.metrics,
  155|             "meta":         self.candidate.meta,
  156|         }

### bitnet.zone_cosine_searcher:ZoneResult.__repr__  (src/bitnet/zone_cosine_searcher.py:158-165)
  158|     def __repr__(self) -> str:  # pragma: no cover
  159|         m = self.metrics
  160|         return (
  161|             f"ZoneResult(id={self.zone_id!r}, "
  162|             f"n={m.get('trade_count', '?')}, "
  163|             f"avg_rr={m.get('avg_rr', 0):.3f}, "
  164|             f"wr={m.get('winrate', 0):.2f})"
  165|         )

### bitnet.zone_cosine_searcher:compute_gaussian_score  (src/bitnet/zone_cosine_searcher.py:222-281)
  222| def compute_gaussian_score(
  223|     features: List[float],
  224|     zone:     dict,
  225| ) -> float:
  226|     """
  227|     Score a feature vector against a zone dict loaded from zone_registry.json.
  228| 
  229|     This is the API consumed by ``engines.live_engine.BitNetZoneGate``.
  230| 
  231|     Zone dict format (produced by ZoneResult.to_registry_dict()):
  232|         {
  233|             "mu":           [float, …],   # list, parallel to feature_keys
  234|             "sigma":        [float, …],
  235|             "weights":      [float, …],
  236|             "threshold":    float,
  237|             "feature_keys": [str, …],     # optional — positional if absent
  238|         }
  239| 
  240|     Also accepts the legacy format where mu/sigma/weights are dicts
  241|     (keyed by feature name).
  242| 
  243|     Returns
  244|     -------
  245|     float in [0, 1].
  246|     """
  247|     mu_raw      = zone.get("mu",      [])
  248|     sigma_raw   = zone.get("sigma",   [])
  249|     weights_raw = zone.get("weights", [])
  250| 
  251|     # ── Handle dict-form mu/sigma/weights (legacy ZoneCandidate.to_dict()) ──
  252|     if isinstance(mu_raw, dict):
  253|         keys        = list(mu_raw.keys())
  254|         mu_list     = [mu_raw[k]      for k in keys]
  255|         sigma_list  = [max(sigma_raw.get(k, 1e-9), 1e-9) for k in keys]
  256|         weight_list = [weights_raw.get(k, 1.0)            for k in keys]
  257|     else:
  258|         # List form — positional
  259|         mu_list     = [float(v) for v in mu_raw]
  260|         sigma_list  = [max(float(v), 1e-9) for v in sigma_raw]
  261|         weight_list = [float(v) for v in weights_raw]
  262| 
  263|     n = len(mu_list)
  264|     if n == 0:
  265|         return 0.0
  266| 
  267|     # Use only the first n elements of the feature vector
  268|     feat_slice = features[:n]
  269|     if len(feat_slice) < n:
  270|         return 0.0
  271| 
  272|     total_weight = sum(weight_list)
  273|     if total_weight == 0.0:
  274|         return 0.0
  275| 
  276|     weighted_sum = 0.0
  277|     for i in range(n):
  278|         z           = (feat_slice[i] - mu_list[i]) / sigma_list[i]
  279|         weighted_sum += weight_list[i] * math.exp(-0.5 * z * z)
  280| 
  281|     return min(1.0, max(0.0, weighted_sum / total_weight))

### bitnet.zone_cosine_searcher:load_zone_registry  (src/bitnet/zone_cosine_searcher.py:353-384)
  353| def load_zone_registry(path: str) -> List[dict]:
  354|     """
  355|     Load ``zone_registry.json`` and return a list of zone dicts.
  356| 
  357|     Handles both registry formats:
  358|       • ``{"zones": [...]}``  — wrapped object (produced by save_zones)
  359|       • ``[...]``             — bare list (legacy)
  360| 
  361|     Returns an empty list on any I/O or parse error so callers can
  362|     fail-open without an explicit try/except.
  363| 
  364|     Parameters
  365|     ----------
  366|     path : str — path to the JSON registry file
  367| 
  368|     Returns
  369|     -------
  370|     list[dict] — may be empty; never raises
  371|     """
  372|     if not os.path.exists(path):
  373|         return []
  374|     try:
  375|         with open(path, "r", encoding="utf-8") as fh:
  376|             data = json.load(fh)
  377|         if isinstance(data, list):
  378|             return data
  379|         if isinstance(data, dict):
  380|             # Support both "zones" key and bare dict-list format
  381|             return data.get("zones", [])
  382|         return []
  383|     except Exception:
  384|         return []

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


============================== PACKET C-0075 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0075 (tier C) - root bitnet.zone_cosine_searcher:BitNetSearchEngine.__init__
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetSearchEngine.__init__ -> BitNetSearchEngine._load_index -> BitNetSearchEngine.search [i] -> cosine_similarity -> BitNetSearchEngine.search_by_vector [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.zone_cosine_searcher:BitNetSearchEngine._load_index  (src/bitnet/zone_cosine_searcher.py:402-429)
  402|     def _load_index(self) -> list:
  403|         if not os.path.exists(self.index_path):
  404|             raise FileNotFoundError(f"[BitNetSearchEngine] Index not found: {self.index_path}")
  405|         with open(self.index_path, "r") as f:
  406|             data = json.load(f)
  407|         if not isinstance(data, list):
  408|             raise ValueError("[BitNetSearchEngine] Index must be a list of entries")
  409| 
  410|         # Validate every stored vector dimension on load — fail fast on corrupt index.
  411|         for i, entry in enumerate(data):
  412|             stored_vec = entry.get("features")
  413|             if stored_vec is None:
  414|                 raise ValueError(
  415|                     f"[BitNetSearchEngine] Index entry {i} is missing 'features' key."
  416|                 )
  417|             if not isinstance(stored_vec, list):
  418|                 raise TypeError(
  419|                     f"[BitNetSearchEngine] Index entry {i} 'features' must be a list, "
  420|                     f"got {type(stored_vec).__name__}."
  421|                 )
  422|             if len(stored_vec) != CANONICAL_FEATURE_DIM:
  423|                 raise ValueError(
  424|                     f"[BitNetSearchEngine] Index entry {i} has {len(stored_vec)} features "
  425|                     f"but CANONICAL_FEATURE_DIM is {CANONICAL_FEATURE_DIM}. "
  426|                     "Index was built with a different feature schema."
  427|                 )
  428| 
  429|         return data

### bitnet.zone_cosine_searcher:BitNetSearchEngine.search  (src/bitnet/zone_cosine_searcher.py:431-470)
  431|     def search(self, features: dict, top_k: int = 5) -> list:
  432|         """
  433|         Search for top-k matching zones.
  434| 
  435|         Args:
  436|             features: Raw feature dict — will be processed by extract_feature_vector.
  437|             top_k: Number of results to return.
  438| 
  439|         Returns:
  440|             List of dicts with keys: similarity, label, meta.
  441| 
  442|         Raises:
  443|             ValueError: If features are invalid or vector dimension mismatches.
  444|             AssertionError: If extracted query vector dimension != CANONICAL_FEATURE_DIM.
  445|         """
  446|         query_vec = extract_feature_vector(features)
  447| 
  448|         # Hard assertion — schema drift between query and extraction function is a bug.
  449|         assert len(query_vec) == CANONICAL_FEATURE_DIM, (
  450|             f"[BitNetSearchEngine] Query vector has {len(query_vec)} dims "
  451|             f"but CANONICAL_FEATURE_DIM is {CANONICAL_FEATURE_DIM}."
  452|         )
  453| 
  454|         results = []
  455|         for entry in self.index:
  456|             stored_vec = entry.get("features")
  457|             # Stored vectors already validated in _load_index, so len check is a safety net.
  458|             if len(stored_vec) != CANONICAL_FEATURE_DIM:
  459|                 raise ValueError(
  460|                     f"[BitNetSearchEngine] Stored vector has {len(stored_vec)} dims "
  461|                     f"but CANONICAL_FEATURE_DIM is {CANONICAL_FEATURE_DIM}."
  462|                 )
  463|             sim = cosine_similarity(query_vec, stored_vec)
  464|             results.append({
  465|                 "similarity": sim,
  466|                 "label": entry.get("label"),
  467|                 "meta": entry.get("meta"),
  468|             })
  469|         results.sort(key=lambda x: x["similarity"], reverse=True)
  470|         return results[:top_k]

### bitnet.zone_cosine_searcher:cosine_similarity  (src/bitnet/zone_cosine_searcher.py:387-394)
  387| def cosine_similarity(vec_a: list, vec_b: list) -> float:
  388|     """Compute cosine similarity between two vectors."""
  389|     dot = sum(a * b for a, b in zip(vec_a, vec_b))
  390|     mag_a = math.sqrt(sum(a ** 2 for a in vec_a))
  391|     mag_b = math.sqrt(sum(b ** 2 for b in vec_b))
  392|     if mag_a == 0 or mag_b == 0:
  393|         return 0.0
  394|     return dot / (mag_a * mag_b)

### bitnet.zone_cosine_searcher:BitNetSearchEngine.search_by_vector  (src/bitnet/zone_cosine_searcher.py:472-499)
  472|     def search_by_vector(self, query_vec: list, top_k: int = 5) -> list:
  473|         """
  474|         Search using a precomputed vector.
  475| 
  476|         Args:
  477|             query_vec: Pre-extracted float vector of length CANONICAL_FEATURE_DIM.
  478|             top_k: Number of results to return.
  479| 
  480|         Raises:
  481|             ValueError: If query_vec dimension does not match CANONICAL_FEATURE_DIM.
  482|         """
  483|         if len(query_vec) != CANONICAL_FEATURE_DIM:
  484|             raise ValueError(
  485|                 f"[BitNetSearchEngine] query_vec has {len(query_vec)} dims "
  486|                 f"but CANONICAL_FEATURE_DIM is {CANONICAL_FEATURE_DIM}."
  487|             )
  488| 
  489|         results = []
  490|         for entry in self.index:
  491|             stored_vec = entry.get("features")
  492|             sim = cosine_similarity(query_vec, stored_vec)
  493|             results.append({
  494|                 "similarity": sim,
  495|                 "label": entry.get("label"),
  496|                 "meta": entry.get("meta"),
  497|             })
  498|         results.sort(key=lambda x: x["similarity"], reverse=True)
  499|         return results[:top_k]
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.
TRIVIAL (omitted, <= 4 lines): BitNetSearchEngine.__init__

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


============================== PACKET C-0076 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0076 (tier C) - root bitnet.zone_validator:ZoneValidator.is_valid
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.zone_validator] (authority: src/bitnet/zone_validator.py, forward_tester.py, stability_checker.py, zone_cosine_searcher.py docstrings)
  - ZoneValidator rejects zones that are too small, unprofitable (avg_rr too low), high-drawdown or below minimum winrate - the primary guard against weak zones entering the registry.
  - forward_tester: temporal (never random) train/test split to detect overfit zones. stability_checker: split into N temporal chunks; a zone working in only one period is overfit.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ZoneValidator.is_valid -> ZoneValidator.check -> ZoneValidator.with_thresholds [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.zone_validator:ZoneValidator.check  (src/bitnet/zone_validator.py:42-71)
   42|     def check(cls, metrics: dict) -> Tuple[bool, str]:
   43|         """
   44|         Check if zone metrics meet acceptance criteria.
   45| 
   46|         Parameters
   47|         ----------
   48|         metrics : dict with keys: trade_count, avg_rr, max_drawdown, winrate
   49| 
   50|         Returns
   51|         -------
   52|         (accepted: bool, reason: str)
   53|         """
   54|         n       = metrics.get("trade_count", 0)
   55|         avg_rr  = metrics.get("avg_rr",      0.0)
   56|         max_dd  = metrics.get("max_drawdown", 1.0)
   57|         winrate = metrics.get("winrate",      0.0)
   58| 
   59|         if n < cls.MIN_TRADES:
   60|             return False, f"insufficient_trades ({n} < {cls.MIN_TRADES})"
   61| 
   62|         if avg_rr <= cls.MIN_AVG_RR:
   63|             return False, f"low_avg_rr ({avg_rr:.4f} <= {cls.MIN_AVG_RR})"
   64| 
   65|         if max_dd > cls.MAX_DRAWDOWN:
   66|             return False, f"high_drawdown ({max_dd:.4f} > {cls.MAX_DRAWDOWN})"
   67| 
   68|         if winrate < cls.MIN_WINRATE:
   69|             return False, f"low_winrate ({winrate:.4f} < {cls.MIN_WINRATE})"
   70| 
   71|         return True, "accepted"

### bitnet.zone_validator:ZoneValidator.with_thresholds  (src/bitnet/zone_validator.py:80-104)
   80|     def with_thresholds(
   81|         cls,
   82|         min_trades:   int   = 100,
   83|         min_avg_rr:   float = 0.30,
   84|         max_drawdown: float = 0.25,
   85|         min_winrate:  float = 0.40,
   86|     ) -> "type[ZoneValidator]":
   87|         """
   88|         Factory: create a ZoneValidator subclass with custom thresholds.
   89| 
   90|         Example
   91|         -------
   92|             StrictValidator = ZoneValidator.with_thresholds(min_trades=200, min_avg_rr=0.50)
   93|             ok, reason = StrictValidator.check(metrics)
   94|         """
   95|         return type(
   96|             "CustomZoneValidator",
   97|             (cls,),
   98|             {
   99|                 "MIN_TRADES":   min_trades,
  100|                 "MIN_AVG_RR":   min_avg_rr,
  101|                 "MAX_DRAWDOWN": max_drawdown,
  102|                 "MIN_WINRATE":  min_winrate,
  103|             },
  104|         )
TRIVIAL (omitted, <= 4 lines): ZoneValidator.is_valid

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


============================== PACKET C-0152 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0152 (tier C) - root retrieval:RetrievalPipeline.index
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RetrievalPipeline.index -> Monitor.record_index [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### retrieval:RetrievalPipeline.index  (src/retrieval/__init__.py:91-96)
   91|     def index(self, *, rebuild: bool = False) -> int:
   92|         report = self.index_store.build(rebuild=rebuild)
   93|         self.monitor.record_index(report.docs, report.chunks)
   94|         # Force reload on next query
   95|         self.lexical._loaded = False
   96|         return report.chunks

### retrieval.monitor:Monitor.record_index  (src/retrieval/monitor.py:59-69)
   59|     def record_index(self, num_docs: int, num_chunks: int) -> None:
   60|         """Record an indexing event."""
   61|         event = {
   62|             "event": "index",
   63|             "timestamp": time.time(),
   64|             "num_docs": num_docs,
   65|             "num_chunks": num_chunks,
   66|             "commit_hash": self._get_current_commit(),
   67|         }
   68|         self._index_events.append(event)
   69|         self._append_log(event)
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.monitor:Monitor._get_current_commit  src/retrieval/monitor.py:192  `def _get_current_commit(self) -> str:`  - Get the current git commit hash.
- retrieval.monitor:Monitor._append_log  src/retrieval/monitor.py:204  `def _append_log(self, event: dict) -> None:`  - Append a JSON event to the metrics log file.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9]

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


============================== PACKET C-0153 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0153 (tier C) - root retrieval:RetrievalPipeline.retrieve
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RetrievalPipeline.retrieve -> RetrievalPipeline.metrics [i]
- Called from: scripts.rag_index:cmd_metrics
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### retrieval:RetrievalPipeline.retrieve  (src/retrieval/__init__.py:98-108)
   98|     def retrieve(
   99|         self,
  100|         query: str,
  101|         top_k: int = 10,
  102|         domain_filter: str | None = None,
  103|     ) -> list[HybridResult]:
  104|         ctx = self.retriever.retrieve(
  105|             query, top_k=top_k, domain_filter=domain_filter
  106|         )
  107|         self.monitor.record_query(query, len(ctx.chunks))
  108|         return ctx.chunks
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.monitor:Monitor.record_query  src/retrieval/monitor.py:71  `def record_query(self, query: str, num_results: int) -> None:`  - Record a query event (call from RetrievalPipeline.retrieve).
TRIVIAL (omitted, <= 4 lines): RetrievalPipeline.metrics

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.retrieve[2], ?.snapshot[3]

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


============================== PACKET C-0154 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0154 (tier C) - root retrieval.chunking:Chunk.__len__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Chunk.__len__ -> Chunker._split_oversized [i]
- Called from: retrieval.chunking:Chunker.chunk

CODE (only these functions are under review; STUBS are context only)
### retrieval.chunking:Chunker._split_oversized  (src/retrieval/chunking.py:338-378)
  338|     def _split_oversized(self, chunk: Chunk) -> list[Chunk]:
  339|         """Split an oversized chunk at paragraph boundaries."""
  340|         sub_chunks: list[Chunk] = []
  341|         paragraphs = re.split(r'\n\s*\n', chunk.text)
  342|         current: list[str] = []
  343|         current_len = 0
  344|         sub_idx = 0
  345| 
  346|         for para in paragraphs:
  347|             para_len = len(para) + 2
  348|             if current_len + para_len > self.config.chunk_max_chars and current:
  349|                 text = "\n\n".join(current)
  350|                 sub_chunks.append(Chunk(
  351|                     doc_path=chunk.doc_path,
  352|                     domain=chunk.domain,
  353|                     chunk_id=f"{chunk.chunk_id}_sub{sub_idx}",
  354|                     text=text,
  355|                     start_line=chunk.start_line,
  356|                     end_line=chunk.end_line,
  357|                     heading=chunk.heading,
  358|                     metadata={**chunk.metadata},
  359|                 ))
  360|                 current = []
  361|                 current_len = 0
  362|                 sub_idx += 1
  363|             current.append(para)
  364|             current_len += para_len
  365| 
  366|         if current:
  367|             text = "\n\n".join(current)
  368|             sub_chunks.append(Chunk(
  369|                 doc_path=chunk.doc_path,
  370|                 domain=chunk.domain,
  371|                 chunk_id=f"{chunk.chunk_id}_sub{sub_idx}",
  372|                 text=text,
  373|                 start_line=chunk.start_line,
  374|                 end_line=chunk.end_line,
  375|                 heading=chunk.heading,
  376|                 metadata={**chunk.metadata},
  377|             ))
  378|         return sub_chunks
TRIVIAL (omitted, <= 4 lines): Chunk.__len__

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

