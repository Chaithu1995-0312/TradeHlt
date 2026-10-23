
============================== PACKET C-0060 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0060 (tier C) - root bitnet.encoders:Canonical38Encoder.encode
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Canonical38Encoder.encode -> _require_finite -> Canonical38Encoder.encode_vector [i] -> Canonical38Encoder.dim
- Called from: bitnet.encoders:Legacy6Encoder.encode

CODE (only these functions are under review; STUBS are context only)
### bitnet.encoders:Canonical38Encoder.encode  (src/bitnet/encoders.py:114-128)
  114|     def encode(self, features: Mapping[str, object]) -> EncodedTensor:
  115|         data: List[float] = []
  116|         for i, name in enumerate(self._names):
  117|             if name not in features:
  118|                 raise KeyError(name)
  119|             v = _require_finite(name, float(features[name]))  # type: ignore[arg-type]
  120|             if self._mean is not None and self._std is not None:
  121|                 s = self._std[i] if self._std[i] != 0.0 else 1.0
  122|                 v = (v - self._mean[i]) / s
  123|             data.append(v)
  124|         return EncodedTensor(
  125|             data=data,
  126|             dim=len(data),
  127|             feature_order_hash=self._hash,
  128|         )

### bitnet.encoders:_require_finite  (src/bitnet/encoders.py:24-29)
   24| def _require_finite(name: str, value: float) -> float:
   25|     if value != value:  # NaN
   26|         raise ValueError(f"encoder: feature {name!r} is NaN")
   27|     if value in (float("inf"), float("-inf")):
   28|         raise ValueError(f"encoder: feature {name!r} is non-finite")
   29|     return float(value)

### bitnet.encoders:Canonical38Encoder.encode_vector  (src/bitnet/encoders.py:130-142)
  130|     def encode_vector(self, vector: Sequence[float]) -> EncodedTensor:
  131|         if len(vector) != self.dim():
  132|             raise ValueError(
  133|                 f"Canonical38Encoder.encode_vector: expected {self.dim()}, got {len(vector)}"
  134|             )
  135|         data = [_require_finite(f"idx{i}", float(v)) for i, v in enumerate(vector)]
  136|         if self._mean is not None and self._std is not None:
  137|             out = []
  138|             for i, v in enumerate(data):
  139|                 s = self._std[i] if self._std[i] != 0.0 else 1.0
  140|                 out.append((v - self._mean[i]) / s)
  141|             data = out
  142|         return EncodedTensor(data=data, dim=len(data), feature_order_hash=self._hash)
TRIVIAL (omitted, <= 4 lines): Canonical38Encoder.dim

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
bitnet.runtime_types.EncodedTensor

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


============================== PACKET C-0061 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0061 (tier C) - root bitnet.forward_tester:ForwardTester.validate
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ForwardTester.validate -> ForwardTester.split -> ForwardTester.filter_passed [i] -> run_forward_test [i] -> ForwardTester.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.forward_tester:ForwardTester.validate  (src/bitnet/forward_tester.py:86-161)
   86|     def validate(
   87|         self,
   88|         zones,
   89|         X:    List[List[float]],
   90|         y_rr: List[float],
   91|         y_win: List[int],
   92|     ) -> List[dict]:
   93|         """
   94|         Validate each zone on held-out test data and compare to train performance.
   95| 
   96|         Parameters
   97|         ----------
   98|         zones  : list of ZoneResult objects from BitNetSearchEngine.run_search()
   99|         X      : full feature matrix (time-ordered)
  100|         y_rr   : full RR targets
  101|         y_win  : full win labels
  102| 
  103|         Returns
  104|         -------
  105|         List[dict] — one entry per zone with keys:
  106|             zone_id, status, train, test, rr_retention
  107|         """
  108|         from bitnet.zone_cosine_searcher import _evaluate_subset
  109| 
  110|         (X_tr, rr_tr, win_tr), (X_te, rr_te, win_te) = self.split(X, y_rr, y_win)
  111| 
  112|         results     = []
  113|         n_passed    = 0
  114|         n_degraded  = 0
  115|         n_insuff    = 0
  116| 
  117|         for i, zone in enumerate(zones):
  118|             cand = zone.candidate
  119| 
  120|             train_m = _evaluate_subset(X_tr, rr_tr, win_tr, cand)
  121|             test_m  = _evaluate_subset(X_te, rr_te, win_te, cand)
  122| 
  123|             # ── Status determination ────────────────────────────────────
  124|             if test_m["trade_count"] < self.MIN_TEST_TRADES:
  125|                 status = "insufficient_test_data"
  126|                 n_insuff += 1
  127|             elif train_m["avg_rr"] <= 0:
  128|                 status = "train_not_profitable"
  129|             elif test_m["avg_rr"] < train_m["avg_rr"] * self.DEGRADATION_THRESHOLD:
  130|                 status = "degraded"
  131|                 n_degraded += 1
  132|             else:
  133|                 status = "passed"
  134|                 n_passed += 1
  135| 
  136|             rr_retention = (
  137|                 test_m["avg_rr"] / train_m["avg_rr"]
  138|                 if train_m["avg_rr"] > 0 else 0.0
  139|             )
  140| 
  141|             entry = {
  142|                 "zone_id":      f"zone_{i + 1:03d}",
  143|                 "status":       status,
  144|                 "train":        train_m,
  145|                 "test":         test_m,
  146|                 "rr_retention": round(rr_retention, 4),
  147|             }
  148|             results.append(entry)
  149| 
  150|             log.info(
  151|                 f"  Zone {i + 1:03d}: {status:<26} | "
  152|                 f"train_rr={train_m['avg_rr']:+.3f} "
  153|                 f"test_rr={test_m['avg_rr']:+.3f} "
  154|                 f"retention={rr_retention:.2f}"
  155|             )
  156| 
  157|         print(
  158|             f"\n  Forward test: {n_passed} passed | "
  159|             f"{n_degraded} degraded | {n_insuff} insufficient data"
  160|         )
  161|         return results

### bitnet.forward_tester:ForwardTester.split  (src/bitnet/forward_tester.py:59-82)
   59|     def split(
   60|         self,
   61|         X:    List[List[float]],
   62|         y_rr: List[float],
   63|         y_win: List[int],
   64|     ) -> Tuple[tuple, tuple]:
   65|         """
   66|         Temporal train/test split (no shuffle — preserves time order).
   67| 
   68|         Returns
   69|         -------
   70|         (X_train, rr_train, win_train), (X_test, rr_test, win_test)
   71|         """
   72|         n         = len(X)
   73|         split_idx = int(n * self.train_split)
   74| 
   75|         train = (X[:split_idx],  y_rr[:split_idx],  y_win[:split_idx])
   76|         test  = (X[split_idx:],  y_rr[split_idx:],  y_win[split_idx:])
   77| 
   78|         log.info(
   79|             f"Forward split: n={n} | train={split_idx} ({self.train_split:.0%}) "
   80|             f"| test={n - split_idx} ({1 - self.train_split:.0%})"
   81|         )
   82|         return train, test

### bitnet.forward_tester:ForwardTester.filter_passed  (src/bitnet/forward_tester.py:166-186)
  166|     def filter_passed(
  167|         zones,
  168|         fwd_results: List[dict],
  169|     ) -> List:
  170|         """
  171|         Return only zones whose forward test status is 'passed'.
  172| 
  173|         Parameters
  174|         ----------
  175|         zones       : original list of ZoneResult objects
  176|         fwd_results : output of ForwardTester.validate()
  177| 
  178|         Returns
  179|         -------
  180|         Filtered list of ZoneResult objects (same type, same order).
  181|         """
  182|         passed_ids = {r["zone_id"] for r in fwd_results if r["status"] == "passed"}
  183|         return [
  184|             z for i, z in enumerate(zones)
  185|             if f"zone_{i + 1:03d}" in passed_ids
  186|         ]

### bitnet.forward_tester:run_forward_test  (src/bitnet/forward_tester.py:193-225)
  193| def run_forward_test(
  194|     zones,
  195|     X:            List[List[float]],
  196|     y_rr:         List[float],
  197|     y_win:        List[int],
  198|     train_split:  float = 0.70,
  199|     output_path:  str   = "models/forward_test_results.json",
  200| ) -> List[dict]:
  201|     """
  202|     One-shot forward test + save results to JSON.
  203| 
  204|     Parameters
  205|     ----------
  206|     zones        : ZoneResult list from BitNetSearchEngine.run_search()
  207|     X            : full feature matrix
  208|     y_rr         : full RR targets
  209|     y_win        : full win labels
  210|     train_split  : train fraction (default 0.70)
  211|     output_path  : where to save JSON results
  212| 
  213|     Returns
  214|     -------
  215|     List of per-zone forward test result dicts.
  216|     """
  217|     tester  = ForwardTester(train_split=train_split)
  218|     results = tester.validate(zones, X, y_rr, y_win)
  219| 
  220|     Path(output_path).parent.mkdir(parents=True, exist_ok=True)
  221|     with open(output_path, "w") as f:
  222|         json.dump(results, f, indent=2)
  223| 
  224|     log.info(f"Forward test results saved → {output_path}")
  225|     return results
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.zone_cosine_searcher:_evaluate_subset  src/bitnet/zone_cosine_searcher.py:289  `def _evaluate_subset(`  - Evaluate a ZoneCandidate over a labelled feature subset.
TRIVIAL (omitted, <= 4 lines): ForwardTester.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7]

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


============================== PACKET C-0062 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0062 (tier C) - root bitnet.heads:ConfidenceSigmoidHead.__init__
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfidenceSigmoidHead.__init__ -> ConfidenceSigmoidHead.id [i] -> ConfidenceSigmoidHead.head_names [i] -> MultiHead.__init__ [i] -> MultiHead.from_envelope [i] -> ConfidenceSigmoidHead.from_envelope -> MultiHead.id [i] -> MultiHead.head_names [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.heads:ConfidenceSigmoidHead.__init__  (src/bitnet/heads.py:20-30)
   20|     def __init__(
   21|         self,
   22|         weight: Sequence[Sequence[float]],
   23|         bias: Sequence[float],
   24|     ):
   25|         # weight (1, L)
   26|         if len(weight) != 1:
   27|             raise ValueError("ConfidenceSigmoidHead expects weight shape (1, L)")
   28|         self._w = weight
   29|         self._b = bias
   30|         self._in = len(weight[0]) if weight else 0

### bitnet.heads:MultiHead.__init__  (src/bitnet/heads.py:66-83)
   66|     def __init__(
   67|         self,
   68|         *,
   69|         confidence: ConfidenceSigmoidHead,
   70|         win_weight: Optional[Sequence[Sequence[float]]] = None,
   71|         win_bias: Optional[Sequence[float]] = None,
   72|         rr_weight: Optional[Sequence[Sequence[float]]] = None,
   73|         rr_bias: Optional[Sequence[float]] = None,
   74|         emb_weight: Optional[Sequence[Sequence[float]]] = None,
   75|         emb_bias: Optional[Sequence[float]] = None,
   76|     ):
   77|         self._conf = confidence
   78|         self._win_w = win_weight
   79|         self._win_b = win_bias
   80|         self._rr_w = rr_weight
   81|         self._rr_b = rr_bias
   82|         self._emb_w = emb_weight
   83|         self._emb_b = emb_bias

### bitnet.heads:MultiHead.from_envelope  (src/bitnet/heads.py:86-106)
   86|     def from_envelope(cls, heads: Dict[str, Any], *, latent_dim: int) -> "MultiHead":
   87|         conf = ConfidenceSigmoidHead.from_envelope(heads["confidence"], latent_dim=latent_dim)
   88|         win_w = win_b = rr_w = rr_b = emb_w = emb_b = None
   89|         if "win_probability" in heads:
   90|             win_w = heads["win_probability"]["weight"]
   91|             win_b = heads["win_probability"]["bias"]
   92|         if "expected_rr" in heads:
   93|             rr_w = heads["expected_rr"]["weight"]
   94|             rr_b = heads["expected_rr"]["bias"]
   95|         if "embedding" in heads:
   96|             emb_w = heads["embedding"]["weight"]
   97|             emb_b = heads["embedding"].get("bias")
   98|         return cls(
   99|             confidence=conf,
  100|             win_weight=win_w,
  101|             win_bias=win_b,
  102|             rr_weight=rr_w,
  103|             rr_bias=rr_b,
  104|             emb_weight=emb_w,
  105|             emb_bias=emb_b,
  106|         )

### bitnet.heads:ConfidenceSigmoidHead.from_envelope  (src/bitnet/heads.py:37-44)
   37|     def from_envelope(cls, head: Dict[str, Any], *, latent_dim: int) -> "ConfidenceSigmoidHead":
   38|         w = head["weight"]
   39|         b = head["bias"]
   40|         if len(w[0]) != latent_dim:
   41|             raise ValueError(
   42|                 f"confidence head in_features {len(w[0])} != latent_dim {latent_dim}"
   43|             )
   44|         return cls(w, b)

### bitnet.heads:MultiHead.head_names  (src/bitnet/heads.py:111-119)
  111|     def head_names(self) -> List[str]:
  112|         names = ["confidence"]
  113|         if self._win_w is not None:
  114|             names.append("win_probability")
  115|         if self._rr_w is not None:
  116|             names.append("expected_rr")
  117|         if self._emb_w is not None:
  118|             names.append("embedding")
  119|         return names
TRIVIAL (omitted, <= 4 lines): ConfidenceSigmoidHead.id, ConfidenceSigmoidHead.head_names, MultiHead.id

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


============================== PACKET C-0063 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0063 (tier C) - root bitnet.heads:ConfidenceSigmoidHead.forward
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfidenceSigmoidHead.forward -> sigmoid
- Called from: bitnet.heads:MultiHead.forward

CODE (only these functions are under review; STUBS are context only)
### bitnet.heads:ConfidenceSigmoidHead.forward  (src/bitnet/heads.py:52-58)
   52|     def forward(self, latent: Latent) -> HeadOutputs:
   53|         if latent.dim != self._in:
   54|             raise ValueError(
   55|                 f"ConfidenceSigmoidHead: expected latent {self._in}, got {latent.dim}"
   56|             )
   57|         logit = dense_linear(latent.as_list(), self._w, self._b)[0]
   58|         return HeadOutputs(confidence=sigmoid(logit))

### bitnet.layers:sigmoid  (src/bitnet/layers.py:16-22)
   16| def sigmoid(x: float) -> float:
   17|     # Stable-ish scalar sigmoid
   18|     if x >= 0:
   19|         z = math.exp(-x)
   20|         return 1.0 / (1.0 + z)
   21|     z = math.exp(x)
   22|     return z / (1.0 + z)
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.layers:dense_linear  src/bitnet/layers.py:25  `def dense_linear(`  - weight shape (out, in); x length in.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_list[2], bitnet.runtime_types.HeadOutputs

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


============================== PACKET C-0064 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0064 (tier C) - root bitnet.heads:MultiHead.forward
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiHead.forward
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.heads:MultiHead.forward  (src/bitnet/heads.py:121-137)
  121|     def forward(self, latent: Latent) -> HeadOutputs:
  122|         base = self._conf.forward(latent)
  123|         win = rr = None
  124|         emb = None
  125|         x = latent.as_list()
  126|         if self._win_w is not None:
  127|             win = sigmoid(dense_linear(x, self._win_w, self._win_b)[0])
  128|         if self._rr_w is not None:
  129|             rr = dense_linear(x, self._rr_w, self._rr_b)[0]
  130|         if self._emb_w is not None:
  131|             emb = dense_linear(x, self._emb_w, self._emb_b)
  132|         return HeadOutputs(
  133|             confidence=base.confidence,
  134|             win_probability=win,
  135|             expected_rr=rr,
  136|             embedding=emb,
  137|         )
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.layers:sigmoid  src/bitnet/layers.py:16  `def sigmoid(x: float) -> float:`
- bitnet.layers:dense_linear  src/bitnet/layers.py:25  `def dense_linear(`  - weight shape (out, in); x length in.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_list[2], ?.forward[7], bitnet.runtime_types.HeadOutputs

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


============================== PACKET C-0066 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0066 (tier C) - root bitnet.model_bundle:load_composition_from_bundle
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.composition] (authority: src/bitnet/composition.py, adapters.py, backbones.py, encoders.py, heads.py docstrings; bitnet-gate.md (Spec v1.2.1))
  - IBitNetModel composition root: Encoder -> Backbone -> Heads -> Adapter; pure inference after load; does NOT enable CRT use_bitnet. Adapters expose a consumer-facing Prediction only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_composition_from_bundle -> validate_model_bundle -> load_bitlinear_composition -> Canonical38Encoder.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.model_bundle:load_composition_from_bundle  (src/bitnet/model_bundle.py:149-154)
  149| def load_composition_from_bundle(bundle_dir: Union[str, Path]):
  150|     """Load BitNetComposition from a validated model.bundle."""
  151|     from bitnet.composition import load_bitlinear_composition
  152| 
  153|     envelope = validate_model_bundle(bundle_dir)
  154|     return load_bitlinear_composition(envelope)

### bitnet.model_bundle:validate_model_bundle  (src/bitnet/model_bundle.py:114-146)
  114| def validate_model_bundle(bundle_dir: Union[str, Path]) -> Dict[str, Any]:
  115|     """
  116|     Validate bundle layout + sha256 + CONTRACT-C required fields.
  117|     Returns loaded envelope dict on success.
  118|     """
  119|     root = Path(bundle_dir)
  120|     if not root.is_dir():
  121|         raise FileNotFoundError(f"model.bundle not a directory: {root}")
  122| 
  123|     missing = [f for f in REQUIRED_FILES if not (root / f).exists()]
  124|     if missing:
  125|         raise ValueError(f"model.bundle incomplete; missing {missing}")
  126| 
  127|     # Verify hashes
  128|     sha_lines = (root / "sha256.txt").read_text(encoding="utf-8").strip().splitlines()
  129|     expected: Dict[str, str] = {}
  130|     for line in sha_lines:
  131|         parts = line.split()
  132|         if len(parts) >= 2:
  133|             expected[parts[-1]] = parts[0]
  134|     for name, digest in expected.items():
  135|         path = root / name
  136|         if not path.exists():
  137|             raise ValueError(f"sha256 lists missing file {name}")
  138|         got = _sha256_file(path)
  139|         if got != digest:
  140|             raise ValueError(f"sha256 mismatch for {name}: {got} != {digest}")
  141| 
  142|     label = json.loads((root / "label_contract.json").read_text(encoding="utf-8"))
  143|     schema = json.loads((root / "feature_schema.json").read_text(encoding="utf-8"))
  144|     envelope = json.loads((root / "envelope.json").read_text(encoding="utf-8"))
  145|     _require_contract_c_fields(envelope, schema, label)
  146|     return envelope

### bitnet.composition:load_bitlinear_composition  (src/bitnet/composition.py:171-255)
  171| def load_bitlinear_composition(envelope: Dict[str, Any]) -> BitNetComposition:
  172|     """
  173|     CONTRACT-B family recipe from a self-describing envelope.
  174| 
  175|     Expected keys:
  176|       backbone: { id, input_dim, hidden_dim, latent_dim, n_residual_blocks, stages, ... }
  177|       heads: { confidence: {weight, bias}, optional win/rr/embedding }
  178|       optional encoder: { feature_names, mean, std, feature_order_hash }
  179|       schema_version, metadata...
  180|     """
  181|     bb_sec = envelope["backbone"]
  182|     backbone = BitLinearResBackbone.from_envelope(bb_sec)
  183|     latent_dim = backbone.latent_dim()
  184| 
  185|     heads_sec = envelope.get("heads") or {
  186|         "confidence": random_linear_head(latent_dim, seed=0),
  187|     }
  188|     if "win_probability" in heads_sec or "expected_rr" in heads_sec or "embedding" in heads_sec:
  189|         heads: Any = MultiHead.from_envelope(heads_sec, latent_dim=latent_dim)
  190|         heads_id = HD_MULTI_ID
  191|         adapter_cls = ResearchAdapter
  192|     else:
  193|         heads = ConfidenceSigmoidHead.from_envelope(
  194|             heads_sec["confidence"], latent_dim=latent_dim
  195|         )
  196|         heads_id = HD_CONFIDENCE_ID
  197|         adapter_cls = CrtGateAdapter
  198| 
  199|     enc_sec = require(
  200|         envelope, "encoder", section_name="bitnet.envelope",
  201|         consumer="load_bitlinear_composition",
  202|     )
  203|     feature_names = enc_sec.get("feature_names")
  204|     encoder = Canonical38Encoder(
  205|         feature_names=feature_names,
  206|         mean=enc_sec.get("mean"),
  207|         std=enc_sec.get("std"),
  208|         feature_order_hash=str(require(
  209|             enc_sec, "feature_order_hash",
  210|             section_name="bitnet.encoder", consumer="load_bitlinear_composition",
  211|         )),
  212|     )
  213|     if encoder.dim() != backbone.input_dim:
  214|         raise ValueError(
  215|             f"encoder dim {encoder.dim()} != backbone input_dim {backbone.input_dim}"
  216|         )
  217| 
  218|     schema = str(envelope.get("schema_version") or "bitnet_cpp_v1")
  219|     adapter = adapter_cls(
  220|         schema_version=schema,
  221|         feature_dim=encoder.dim(),
  222|         feature_order_hash=encoder.feature_order_hash(),
  223|         encoder_id=encoder.id(),
  224|         backbone_id=backbone.id(),
  225|         heads_id=heads.id(),
  226|     )
  227|     meta = ModelMetadata(
  228|         schema_version=schema,
  229|         feature_dim=encoder.dim(),
  230|         feature_names=[fi.name for fi in encoder.identities()],
  231|         feature_order_hash=encoder.feature_order_hash(),
  232|         encoder_id=ENC_CANONICAL38_ID,
  233|         backbone_id=BB_BITLINEAR_RES_ID,
  234|         heads_id=heads_id,
  235|         adapter_id=adapter.id(),
  236|         defaults_profile=str(require(
  237|             bb_sec, "defaults_profile",
  238|             section_name="bitnet.backbone", consumer="load_bitlinear_composition",
  239|         )),
  240|         label_contract_id=str(
  241|             (envelope.get("metadata") or {}).get("label_contract_id") or ""
  242|         ),
  243|         economic_authority=str(
  244|             (envelope.get("metadata") or {}).get("economic_authority") or ""
  245|         ),
  246|         raw=envelope,
  247|     )
  248|     return BitNetComposition(
  249|         encoder,
  250|         backbone,
  251|         heads,
  252|         adapter,
  253|         metadata=meta,
  254|         apply_crt_aliases=False,
  255|     )

### bitnet.encoders:Canonical38Encoder.__init__  (src/bitnet/encoders.py:82-100)
   82|     def __init__(
   83|         self,
   84|         feature_names: Optional[Sequence[str]] = None,
   85|         *,
   86|         mean: Optional[Sequence[float]] = None,
   87|         std: Optional[Sequence[float]] = None,
   88|         feature_order_hash: str = "",
   89|     ):
   90|         names = list(feature_names) if feature_names is not None else list(CANONICAL_FEATURES)
   91|         if not names:
   92|             raise ValueError("Canonical38Encoder: empty feature_names")
   93|         self._names = names
   94|         self._hash = feature_order_hash or FEATURE_ORDER_HASH
   95|         self._mean = [float(x) for x in mean] if mean is not None else None
   96|         self._std = [float(x) for x in std] if std is not None else None
   97|         if self._mean is not None and len(self._mean) != len(self._names):
   98|             raise ValueError("Canonical38Encoder: mean length mismatch")
   99|         if self._std is not None and len(self._std) != len(self._names):
  100|             raise ValueError("Canonical38Encoder: std length mismatch")
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.model_bundle:_sha256_file  src/bitnet/model_bundle.py:30  `def _sha256_file(path: Path) -> str:`
- bitnet.model_bundle:_require_contract_c_fields  src/bitnet/model_bundle.py:94  `def _require_contract_c_fields(`
- bitnet.heads:random_linear_head  src/bitnet/heads.py:140  `def random_linear_head(latent_dim: int, out_dim: int = 1, seed: int = 1) -> Dict[str, Any]:`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- bitnet.composition:BitNetComposition.__init__  src/bitnet/composition.py:71  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.dim[4], ?.feature_order_hash[3], ?.from_envelope[3], ?.id[15], ?.identities[2], ?.latent_dim[3], bitnet.runtime_types.ModelMetadata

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

