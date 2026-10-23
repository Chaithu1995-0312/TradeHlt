
============================== PACKET C-0039 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0039 (tier C) - root bitnet.adapters:IdentityAdapter.adapt
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): IdentityAdapter.adapt
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.adapters:IdentityAdapter.adapt  (src/bitnet/adapters.py:123-142)
  123|     def adapt(
  124|         self,
  125|         heads: HeadOutputs,
  126|         context: Optional[Mapping[str, Any]] = None,
  127|     ) -> Prediction:
  128|         pred = self._inner.adapt(heads, context)
  129|         # Rebuild with identity adapter id
  130|         return Prediction(
  131|             confidence=pred.confidence,
  132|             schema_version=pred.schema_version,
  133|             feature_dim=pred.feature_dim,
  134|             feature_order_hash=pred.feature_order_hash,
  135|             encoder_id=pred.encoder_id,
  136|             backbone_id=pred.backbone_id,
  137|             heads_id=pred.heads_id,
  138|             adapter_id=self.id_,
  139|             heads=dict(pred.heads),
  140|             embedding=pred.embedding,
  141|             diagnostics=dict(pred.diagnostics),
  142|         )

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.adapt[4], bitnet.runtime_types.Prediction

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


============================== PACKET C-0040 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0040 (tier C) - root bitnet.backbones:LegacyMLPBackbone.id
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LegacyMLPBackbone.id -> LegacyMLPBackbone.latent_dim [i] -> LegacyMLPBackbone.forward [i] -> BitLinearResBackbone.from_envelope [i] -> BitLinearResBackbone.id [i] -> BitLinearResBackbone.latent_dim [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.backbones:BitLinearResBackbone.from_envelope  (src/bitnet/backbones.py:114-133)
  114|     def from_envelope(cls, backbone: Dict[str, Any]) -> "BitLinearResBackbone":
  115|         bid = backbone.get("id", BB_BITLINEAR_RES_ID)
  116|         if bid != BB_BITLINEAR_RES_ID:
  117|             raise ValueError(f"unexpected backbone id {bid!r}")
  118|         return cls(
  119|             input_dim=int(backbone["input_dim"]),
  120|             hidden_dim=int(backbone["hidden_dim"]),
  121|             latent_dim=int(backbone["latent_dim"]),
  122|             n_residual_blocks=int(backbone["n_residual_blocks"]),
  123|             stages=backbone["stages"],
  124|             defaults_profile=str(
  125|                 backbone.get("defaults_profile", DEFAULTS_PROFILE)
  126|             ),
  127|             layernorm=bool(backbone.get("layernorm", False)),
  128|             residual=str(backbone.get("residual", "post_act_add")),
  129|             activation=str(backbone.get("activation", "hardtanh_m1_p1")),
  130|             quantization=str(
  131|                 backbone.get("quantization", "ternary_per_out_scale")
  132|             ),
  133|         )
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.layers:clip_m1_p1  src/bitnet/layers.py:12  `def clip_m1_p1(xs: Sequence[float]) -> List[float]:`
- bitnet.layers:dense_linear  src/bitnet/layers.py:25  `def dense_linear(`  - weight shape (out, in); x length in.
TRIVIAL (omitted, <= 4 lines): LegacyMLPBackbone.id, LegacyMLPBackbone.latent_dim, LegacyMLPBackbone.forward, BitLinearResBackbone.id, BitLinearResBackbone.latent_dim

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_list[2], bitnet.runtime_types.Latent, cls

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


============================== PACKET C-0041 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0041 (tier C) - root bitnet.backbones:BitLinearResBackbone.__init__
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitLinearResBackbone.__init__ -> parse_bitlinear_layer -> validate_ternary
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.backbones:BitLinearResBackbone.__init__  (src/bitnet/backbones.py:58-111)
   58|     def __init__(
   59|         self,
   60|         *,
   61|         input_dim: int,
   62|         hidden_dim: int,
   63|         latent_dim: int,
   64|         n_residual_blocks: int,
   65|         stages: Sequence[Dict[str, Any]],
   66|         defaults_profile: str = DEFAULTS_PROFILE,
   67|         layernorm: bool = False,
   68|         residual: str = "post_act_add",
   69|         activation: str = "hardtanh_m1_p1",
   70|         quantization: str = "ternary_per_out_scale",
   71|     ):
   72|         if layernorm:
   73|             raise ValueError(
   74|                 "BitLinearResBackbone: layernorm=true is out of family (L1)"
   75|             )
   76|         if residual != "post_act_add":
   77|             raise ValueError(f"unsupported residual={residual!r}")
   78|         if activation != "hardtanh_m1_p1":
   79|             raise ValueError(f"unsupported activation={activation!r}")
   80|         if quantization != "ternary_per_out_scale":
   81|             raise ValueError(f"unsupported quantization={quantization!r}")
   82|         if n_residual_blocks < 0:
   83|             raise ValueError("n_residual_blocks must be >= 0")
   84| 
   85|         expected_stages = 1 + 2 * n_residual_blocks + 1
   86|         if len(stages) != expected_stages:
   87|             raise ValueError(
   88|                 f"stages length {len(stages)} != expected {expected_stages} "
   89|                 f"for N_res={n_residual_blocks}"
   90|             )
   91| 
   92|         self.input_dim = int(input_dim)
   93|         self.hidden_dim = int(hidden_dim)
   94|         self._latent_dim = int(latent_dim)
   95|         self.n_residual_blocks = int(n_residual_blocks)
   96|         self.defaults_profile = defaults_profile
   97|         self._stages = [parse_bitlinear_layer(dict(s)) for s in stages]
   98| 
   99|         # Shape checks against declared dims
  100|         W0, _, _ = self._stages[0]
  101|         if len(W0) != self.hidden_dim or (W0 and len(W0[0]) != self.input_dim):
  102|             raise ValueError(
  103|                 f"stage0 shape {(len(W0), len(W0[0]) if W0 else 0)} "
  104|                 f"!= (H={self.hidden_dim}, Din={self.input_dim})"
  105|             )
  106|         Wl, _, _ = self._stages[-1]
  107|         if len(Wl) != self._latent_dim or (Wl and len(Wl[0]) != self.hidden_dim):
  108|             raise ValueError(
  109|                 f"latent stage shape {(len(Wl), len(Wl[0]) if Wl else 0)} "
  110|                 f"!= (L={self._latent_dim}, H={self.hidden_dim})"
  111|             )

### bitnet.layers:parse_bitlinear_layer  (src/bitnet/layers.py:76-105)
   76| def parse_bitlinear_layer(layer: dict) -> Tuple[List[List[float]], List[float], List[float] | None]:
   77|     """Extract W (out,in), scale (out,), optional bias from envelope stage dict."""
   78|     if "W_ternary" in layer:
   79|         W = layer["W_ternary"]
   80|     elif "weights" in layer:
   81|         # Allow binary {0,1} export style → map to ternary
   82|         raw = layer["weights"]
   83|         W = [[2.0 * float(v) - 1.0 for v in row] for row in raw]
   84|     else:
   85|         raise ValueError("bitlinear layer missing W_ternary/weights")
   86|     scale = [float(s) for s in layer["scale"]]
   87|     bias = None
   88|     if layer.get("bias") is not None:
   89|         bias = [float(b) for b in layer["bias"]]
   90|     out_dim = len(W)
   91|     in_dim = len(W[0]) if W else 0
   92|     if "out" in layer and int(layer["out"]) != out_dim:
   93|         raise ValueError(
   94|             f"layer out={layer['out']} != weight rows {out_dim}"
   95|         )
   96|     if "in" in layer and int(layer["in"]) != in_dim:
   97|         raise ValueError(
   98|             f"layer in={layer['in']} != weight cols {in_dim}"
   99|         )
  100|     if len(scale) != out_dim:
  101|         raise ValueError(f"scale len {len(scale)} != out {out_dim}")
  102|     if bias is not None and len(bias) != out_dim:
  103|         raise ValueError(f"bias len {len(bias)} != out {out_dim}")
  104|     validate_ternary(W, name=str(layer.get("name", "W")))
  105|     return W, scale, bias

### bitnet.layers:validate_ternary  (src/bitnet/layers.py:60-73)
   60| def validate_ternary(w: Sequence[Sequence[float]], *, name: str = "W") -> None:
   61|     allowed = {-1.0, 0.0, 1.0}
   62|     for i, row in enumerate(w):
   63|         for j, v in enumerate(row):
   64|             fv = float(v)
   65|             if fv not in allowed:
   66|                 # tolerate tiny float noise from JSON
   67|                 if abs(fv) < 1e-6:
   68|                     continue
   69|                 if abs(fv - 1.0) < 1e-6 or abs(fv + 1.0) < 1e-6:
   70|                     continue
   71|                 raise ValueError(
   72|                     f"{name}[{i}][{j}]={fv} not ternary {{-1,0,+1}}"
   73|                 )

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


============================== PACKET C-0042 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0042 (tier C) - root bitnet.backbones:BitLinearResBackbone.forward
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitLinearResBackbone.forward -> clip_m1_p1 -> bitlinear -> dense_linear
- Called from: bitnet.backbones:LegacyMLPBackbone.forward, bitnet.heads:ConfidenceSigmoidHead.forward, bitnet.heads:MultiHead.forward

CODE (only these functions are under review; STUBS are context only)
### bitnet.backbones:BitLinearResBackbone.forward  (src/bitnet/backbones.py:141-166)
  141|     def forward(self, encoded: EncodedTensor) -> Latent:
  142|         if encoded.dim != self.input_dim:
  143|             raise ValueError(
  144|                 f"BitLinearResBackbone: expected dim {self.input_dim}, "
  145|                 f"got {encoded.dim}"
  146|             )
  147|         h = encoded.as_list()
  148|         # S0 projection
  149|         W, s, b = self._stages[0]
  150|         h = clip_m1_p1(bitlinear(h, W, s, b))
  151| 
  152|         # Residual blocks
  153|         idx = 1
  154|         for _ in range(self.n_residual_blocks):
  155|             residual_in = h
  156|             W1, s1, b1 = self._stages[idx]
  157|             W2, s2, b2 = self._stages[idx + 1]
  158|             idx += 2
  159|             u = clip_m1_p1(bitlinear(h, W1, s1, b1))
  160|             u = clip_m1_p1(bitlinear(u, W2, s2, b2))
  161|             h = clip_m1_p1([a + b for a, b in zip(residual_in, u)])
  162| 
  163|         # Latent projection
  164|         Wl, sl, bl = self._stages[idx]
  165|         z = clip_m1_p1(bitlinear(h, Wl, sl, bl))
  166|         return Latent(data=z, dim=len(z))

### bitnet.layers:bitlinear  (src/bitnet/layers.py:40-57)
   40| def bitlinear(
   41|     x: Sequence[float],
   42|     w_ternary: Sequence[Sequence[float]],
   43|     scale: Sequence[float],
   44|     bias: Sequence[float] | None,
   45| ) -> List[float]:
   46|     """
   47|     y = (W_ternary @ x) * scale + bias
   48|     W entries should be in {-1, 0, +1} (float-encoded).
   49|     """
   50|     raw = dense_linear(x, w_ternary, bias=None)
   51|     out: List[float] = []
   52|     for i, z in enumerate(raw):
   53|         y = z * float(scale[i])
   54|         if bias is not None:
   55|             y += float(bias[i])
   56|         out.append(y)
   57|     return out

### bitnet.layers:dense_linear  (src/bitnet/layers.py:25-37)
   25| def dense_linear(
   26|     x: Sequence[float],
   27|     weight: Sequence[Sequence[float]],
   28|     bias: Sequence[float] | None,
   29| ) -> List[float]:
   30|     """weight shape (out, in); x length in."""
   31|     out: List[float] = []
   32|     for i, row in enumerate(weight):
   33|         acc = sum(float(xi) * float(wi) for xi, wi in zip(x, row))
   34|         if bias is not None:
   35|             acc += float(bias[i])
   36|         out.append(acc)
   37|     return out
TRIVIAL (omitted, <= 4 lines): clip_m1_p1

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_list[2], bitnet.runtime_types.Latent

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


============================== PACKET C-0043 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0043 (tier C) - root bitnet.bitnet_inference:BitNetModel.predict
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_inference] (authority: src/bitnet/bitnet_inference.py module docstring; bitnet-gate.md)
  - Supports two JSON schemas: legacy model.json (layer1_w/layer2_w/out_w) and the export envelope; bitnet_score maps a feature dict to a confidence in [0,1]; BitNetModel.predict takes the (24,) vector.
  [utils.integrity_events] (authority: src/utils/integrity_events.py module docstring)
  - emit_integrity_event appends a machine-readable JSON record to logs/integrity_events.jsonl to make corruption, schema drift and fail-closed branches visible without breaking runtime.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetModel.predict -> emit_integrity_event -> BitNetModel._forward_export -> BitNetModel.forward -> BitNetModel._activation -> BitNetModel._linear -> BitNetModel._sigmoid
- Called from: bitnet.bitnet_inference:BitNetModel.__init__, bitnet.bitnet_runner:BitNetRunner.__init__, bitnet.bitnet_runner:BitNetRunner._load_thresholds, bitnet.bitnet_runner:BitNetRunner.predict, bitnet.model_contract:normalize_loaded
KNOWN (already recorded - do NOT re-report these):
- F-055: Enabling the EXISTING BitNet gate does NOT improve the CRT spine — book expectancy degrades or is inert; enablement stays unjustified (§6.5)

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_inference:BitNetModel.predict  (src/bitnet/bitnet_inference.py:182-234)
  182|     def predict(self, x: np.ndarray) -> float:
  183|         """
  184|         Forward pass for a single 24-length feature vector.
  185| 
  186|         Parameters
  187|         ----------
  188|         x : np.ndarray, shape (24,), dtype float32
  189|             BitNet feature vector produced by FeaturePipeline.
  190| 
  191|         Returns
  192|         -------
  193|         float
  194|             Score in (-1, 1).  Interpretation:
  195|                 score >  0.5  → bullish signal
  196|                 score < -0.5  → bearish signal
  197|                 otherwise     → neutral
  198| 
  199|         Raises
  200|         ------
  201|         ValueError
  202|             If x has wrong shape or contains NaN.
  203|         """
  204|         x = np.asarray(x, dtype=np.float32)
  205| 
  206|         # ── Assertion 1: shape ────────────────────────────────────────
  207|         if x.shape != (self.input_dim,):
  208|             emit_integrity_event(
  209|                 "BITNET_DIM_MISMATCH",
  210|                 "CRITICAL",
  211|                 "bitnet.inference",
  212|                 {
  213|                     "expected_shape":   [self.input_dim],
  214|                     "received_shape":   list(x.shape),
  215|                     "schema_version":   self.schema_version,
  216|                     "feature_order_hash": self.feature_order_hash,
  217|                 },
  218|             )
  219|             raise ValueError(
  220|                 f"BitNetModel.predict: expected shape ({self.input_dim},), got {x.shape}"
  221|             )
  222| 
  223|         # ── Assertion 2: no NaN ───────────────────────────────────────
  224|         if np.isnan(x).any():
  225|             raise ValueError(
  226|                 "BitNetModel.predict: input vector contains NaN — "
  227|                 "ensure FeaturePipeline.finalize() has been called."
  228|             )
  229| 
  230|         if self._export_schema:
  231|             return self._forward_export(x)
  232|         else:
  233|             # Legacy schema fallback — map 24-vector through old API
  234|             return float(self.forward(x.tolist()))

### utils.integrity_events:emit_integrity_event  (src/utils/integrity_events.py:50-96)
   50| def emit_integrity_event(
   51|     event_type: str,
   52|     severity: str,
   53|     source: str,
   54|     payload: dict,
   55| ) -> None:
   56|     """Append one integrity event to logs/integrity_events.jsonl.
   57| 
   58|     Parameters
   59|     ----------
   60|     event_type : str
   61|         Canonical event name (e.g. "REPLAY_MISMATCH", "JSONL_CORRUPTION").
   62|     severity : str
   63|         One of INFO / WARNING / ERROR / CRITICAL. Unknown values are coerced to WARNING.
   64|     source : str
   65|         Short identifier of the emitting module (e.g. "trade_replay_validator").
   66|     payload : dict
   67|         Arbitrary JSON-serializable detail. Non-dicts are wrapped as {"raw": str(...)}.
   68| 
   69|     Notes
   70|     -----
   71|     This function NEVER raises. If JSONL append fails (disk full, permission
   72|     denied, etc.) the failure is debug-logged and falls back to stderr.
   73|     """
   74|     try:
   75|         sev = severity if severity in _VALID_SEVERITIES else Severity.WARNING
   76|         if not isinstance(payload, dict):
   77|             payload = {"raw": str(payload)}
   78|         record = {
   79|             "ts":       time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
   80|             "event":    str(event_type),
   81|             "severity": sev,
   82|             "source":   str(source),
   83|             "payload":  payload,
   84|         }
   85|         _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
   86|         with _LOG_PATH.open("a", encoding="utf-8") as fh:
   87|             fh.write(json.dumps(record, default=str, ensure_ascii=False) + "\n")
   88|     except Exception as exc:  # noqa: BLE001
   89|         try:
   90|             _logger.debug("integrity_events: write failed: %s", exc)
   91|             print(
   92|                 f"[integrity_events:FALLBACK] {event_type} {severity} {source} {payload}",
   93|                 file=sys.stderr,
   94|             )
   95|         except Exception:
   96|             pass

### bitnet.bitnet_inference:BitNetModel._forward_export  (src/bitnet/bitnet_inference.py:240-286)
  240|     def _forward_export(self, x: np.ndarray) -> float:
  241|         """
  242|         Forward pass for model_export_format.json schema.
  243| 
  244|         Per-layer computation:
  245|             W_ternary = 2 * W_binary - 1          # {0,1} → {-1,+1}
  246|             z         = (W_ternary @ h) * scale    # scaled linear
  247|             h         = clamp(z, -1, 1)            # hidden activation
  248| 
  249|         Final layer uses tanh to map scalar output to (-1, 1).
  250| 
  251|         Shape validation is implicit via numpy matmul — wrong dimensions
  252|         raise ValueError immediately (fail-fast, no silent corruption).
  253|         """
  254|         h = x
  255|         layers = self.model["layers"]
  256| 
  257|         for i, layer in enumerate(layers):
  258|             W = np.array(layer["weights"], dtype=np.float32)  # (out_dim, in_dim)
  259|             s = np.array(layer["scale"],   dtype=np.float32)  # (out_dim,)
  260| 
  261|             if W.ndim != 2:
  262|                 raise ValueError(
  263|                     f"BitNetModel: layer '{layer.get('name', i)}' weights must be 2D, "
  264|                     f"got shape {W.shape}"
  265|                 )
  266|             if s.shape[0] != W.shape[0]:
  267|                 raise ValueError(
  268|                     f"BitNetModel: layer '{layer.get('name', i)}' scale length "
  269|                     f"{s.shape[0]} != weight output dim {W.shape[0]}"
  270|                 )
  271| 
  272|             # Binary → ternary quantization
  273|             W_ternary = 2.0 * W - 1.0  # {0,1} → {-1,+1}
  274|             z = (W_ternary @ h) * s
  275| 
  276|             is_last = (i == len(layers) - 1)
  277|             if is_last:
  278|                 # Output scalar: tanh for (-1, 1) range
  279|                 # Clamp to avoid floating-point saturation at exact ±1.0
  280|                 h = float(np.tanh(z[0]))
  281|                 h = max(-1.0 + 1e-7, min(1.0 - 1e-7, h))
  282|             else:
  283|                 # Hidden activation: clamp to [-1, 1]  (BitNet style)
  284|                 h = np.clip(z, -1.0, 1.0)
  285| 
  286|         return float(h)

### bitnet.bitnet_inference:BitNetModel.forward  (src/bitnet/bitnet_inference.py:302-307)
  302|     def forward(self, x):
  303|         """Legacy 6-input forward pass. Preserved for backward compatibility."""
  304|         l1 = self._activation(self._linear(x, self.model["layer1_w"], self.model["layer1_b"]))
  305|         l2 = self._activation(self._linear(l1, self.model["layer2_w"], self.model["layer2_b"]))
  306|         out = self._linear(l2, self.model["out_w"], self.model["out_b"])[0]
  307|         return self._sigmoid(out)
TRIVIAL (omitted, <= 4 lines): BitNetModel._activation, BitNetModel._linear, BitNetModel._sigmoid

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


============================== PACKET C-0044 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0044 (tier C) - root bitnet.bitnet_inference:_get_bitnet
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_inference] (authority: src/bitnet/bitnet_inference.py module docstring; bitnet-gate.md)
  - Supports two JSON schemas: legacy model.json (layer1_w/layer2_w/out_w) and the export envelope; bitnet_score maps a feature dict to a confidence in [0,1]; BitNetModel.predict takes the (24,) vector.
  [bitnet.model_contract] (authority: src/bitnet/model_contract.py module docstring)
  - Canonical serialization contract schema v3 (bitnet_v3), verified by schema_version + feature_dim + feature_order_hash; bitnet_export_v1 accepted via legacy bridge with a BITNET_LEGACY_LOAD event; legacy_6input also accepted.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _get_bitnet -> BitNetModel.__init__ -> normalize_loaded -> feature_order_hash -> assert_canonical_dim
- Called from: bitnet.bitnet_runner:BitNetRunner.__init__, bitnet.model_contract:build_envelope, runtime.backtest_v2:run_backtest, scripts.analysis.implementation_model_validation_xauusd:validate_bitnet
KNOWN (already recorded - do NOT re-report these):
- F-055: Enabling the EXISTING BitNet gate does NOT improve the CRT spine — book expectancy degrades or is inert; enablement stays unjustified (§6.5)

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_inference:BitNetModel.__init__  (src/bitnet/bitnet_inference.py:89-176)
   89|     def __init__(self, model_path: str = "model.json"):
   90|         if not os.path.exists(model_path):
   91|             raise FileNotFoundError(
   92|                 f"BitNetModel: model file not found: '{model_path}'"
   93|             )
   94|         with open(model_path, "r") as f:
   95|             self.model = json.load(f)
   96| 
   97|         # Canonicalize via model_contract. Raises on ambiguous models (e.g.
   98|         # new-shape layers with no schema_version) and emits BITNET_LEGACY_LOAD
   99|         # for legacy formats. Never silently reinterprets dimensions.
  100|         meta = normalize_loaded(self.model)
  101|         self.schema_version: str    = meta["schema_version"]
  102|         self.feature_dim: int       = meta["feature_dim"]
  103|         self.feature_order_hash: str = meta["feature_order_hash"]
  104|         self.feature_names: list    = meta["feature_names"]
  105| 
  106|         # Existing schema branching for the forward pass — preserved.
  107|         self.is_v4 = self.schema_version == "bitnet_export_v1"
  108|         is_canonical_v3 = self.schema_version == CANONICAL_MODEL_SCHEMA_VERSION
  109|         self._export_schema = (
  110|             self.is_v4
  111|             or is_canonical_v3
  112|             or ("layers" in self.model and "layer1_w" not in self.model)
  113|         )
  114| 
  115|         # input_dim equals the contract-derived feature_dim. Preserved as an
  116|         # attribute for backward compatibility with callers (BitNetRunner).
  117|         self.input_dim = self.feature_dim
  118| 
  119|         # SCHEMA-V4 (2026-07-22): a canonical v3 envelope cannot be served under a different
  120|         # canonical dimension. Fails closed HERE — at model load — rather than at module import,
  121|         # which used to take the whole spine down (see model_contract.assert_canonical_dim).
  122|         if is_canonical_v3 and self.feature_dim == BITNET_V3_FEATURE_DIM:
  123|             assert_canonical_dim()
  124| 
  125|         # Phase 6 — runtime feature_order_hash verification for canonical v3
  126|         # models that declare the full canonical dimension.
  127|         if (
  128|             is_canonical_v3
  129|             and self.feature_dim == CANONICAL_FEATURE_DIM
  130|             and _CANONICAL_FOH
  131|             and self.feature_order_hash
  132|             and self.feature_order_hash != _CANONICAL_FOH
  133|         ):
  134|             emit_integrity_event(
  135|                 "BITNET_FEATURE_ORDER_HASH_MISMATCH",
  136|                 "CRITICAL",
  137|                 "bitnet.inference",
  138|                 {
  139|                     "model_path":              model_path,
  140|                     "model_feature_order_hash": self.feature_order_hash,
  141|                     "runtime_feature_order_hash": _CANONICAL_FOH,
  142|                     "feature_dim":             self.feature_dim,
  143|                 },
  144|             )
  145|             raise RuntimeError(
  146|                 "BitNet feature_order_hash mismatch: model and runtime feature "
  147|                 "orderings differ. Refusing to run inference on semantically "
  148|                 "corrupted features. Re-export the model against the current "
  149|                 "CANONICAL_FEATURES."
  150|             )
  151| 
  152|         # Verify inferred layer shape matches declared feature_dim.
  153|         # For new-shape layers, the first layer's input dim must equal
  154|         # self.feature_dim (which came from model_contract).
  155|         if self._export_schema and "layers" in self.model and self.model["layers"]:
  156|             first = self.model["layers"][0]
  157|             if "in" in first:
  158|                 layer_in = int(first["in"])
  159|             else:
  160|                 weights = first.get("weights") or []
  161|                 layer_in = len(weights[0]) if weights and weights[0] else self.feature_dim
  162|             if layer_in != self.feature_dim:
  163|                 emit_integrity_event(
  164|                     "BITNET_LAYER_DIM_MISMATCH",
  165|                     "CRITICAL",
  166|                     "bitnet.inference",
  167|                     {
  168|                         "model_path":         model_path,
  169|                         "declared_feature_dim": self.feature_dim,
  170|                         "first_layer_in":     layer_in,
  171|                     },
  172|                 )
  173|                 raise RuntimeError(
  174|                     f"BitNet feature dimension mismatch: declared feature_dim="
  175|                     f"{self.feature_dim} but first layer expects {layer_in}."
  176|                 )

### bitnet.model_contract:normalize_loaded  (src/bitnet/model_contract.py:118-268)
  118| def normalize_loaded(model: Dict[str, Any]) -> Dict[str, Any]:
  119|     """Return a normalized canonical view of a loaded model dict.
  120| 
  121|     Returns a dict with keys:
  122|         schema_version    : str
  123|         feature_dim       : int
  124|         feature_order_hash: str  (may be "" for legacy without stored hash)
  125|         feature_names     : list[str] (may be empty for legacy without feature_order)
  126|         layers            : list (raw, opaque)
  127|         raw               : original loaded dict (untouched)
  128| 
  129|     Behavior
  130|     --------
  131|     * bitnet_v3 model → returned as-is (validated).
  132|     * Legacy schema (legacy_6input / bitnet_export_v1) → emits BITNET_LEGACY_LOAD
  133|       integrity event, returns normalized view inferred from layer shapes.
  134|     * Unrecognized → RuntimeError. Never silently reinterprets feature_dim.
  135|     """
  136|     # Lazy import keeps integrity_events optional at module-import time.
  137|     try:
  138|         from src.utils.integrity_events import emit_integrity_event
  139|     except Exception:  # noqa: BLE001
  140|         def emit_integrity_event(*_a, **_kw):  # type: ignore[no-redef]
  141|             return None
  142| 
  143|     # Canonical models are identified by schema_version=="bitnet_v3". Legacy
  144|     # models use the older "schema" field (e.g. "legacy_6input",
  145|     # "bitnet_export_v1") and may carry an unrelated schema_version like "v5".
  146|     declared_schema_version = model.get("schema_version")
  147|     declared_schema = model.get("schema")
  148|     is_canonical_v3 = declared_schema_version == CANONICAL_MODEL_SCHEMA_VERSION
  149|     schema = declared_schema or declared_schema_version or "unknown"
  150| 
  151|     # ── Canonical bitnet_v3 path ──────────────────────────────────────────
  152|     if is_canonical_v3:
  153|         schema = CANONICAL_MODEL_SCHEMA_VERSION
  154|         try:
  155|             dim = int(model["feature_dim"])
  156|         except (KeyError, TypeError, ValueError) as exc:
  157|             raise RuntimeError(
  158|                 f"BitNet model_contract: bitnet_v3 model missing valid feature_dim: {exc}"
  159|             )
  160|         names = list(model.get("feature_names", []))
  161|         return {
  162|             "schema_version":     schema,
  163|             "feature_dim":        dim,
  164|             "feature_order_hash": str(model.get("feature_order_hash", "")),
  165|             "feature_names":      names,
  166|             "layers":             model.get("layers", []),
  167|             "raw":                model,
  168|         }
  169| 
  170|     # ── Classify shape ────────────────────────────────────────────────────
  171|     is_legacy_schema = schema in LEGACY_SCHEMAS
  172|     has_legacy_6input_shape = "layer1_w" in model
  173|     has_new_shape_layers = "layers" in model and not has_legacy_6input_shape
  174| 
  175|     # A model with new-shape "layers" but no schema_version at all is the
  176|     # historical bitnet_export_v1 default. We preserve backward compat by
  177|     # routing it through the legacy bridge, but emit a separate WARNING so
  178|     # operators can spot un-versioned models and re-export them.
  179|     if (
  180|         schema == "unknown"
  181|         and has_new_shape_layers
  182|         and not is_legacy_schema
  183|     ):
  184|         emit_integrity_event(
  185|             "BITNET_MISSING_SCHEMA_VERSION",
  186|             "WARNING",
  187|             "bitnet.model_contract",
  188|             {
  189|                 "feature_dim_inferred": int(
  190|                     model["layers"][0].get(
  191|                         "in",
  192|                         len(model["layers"][0].get("weights", [[None]])[0]),
  193|                     )
  194|                 ) if model.get("layers") else None,
  195|                 "note": (
  196|                     "model has new-shape layers but no schema_version; "
  197|                     "loading via bitnet_export_v1 legacy bridge — re-export "
  198|                     f"with schema_version='{CANONICAL_MODEL_SCHEMA_VERSION}'."
  199|                 ),
  200|             },
  201|         )
  202|         schema = "bitnet_export_v1"
  203|         is_legacy_schema = True
  204| 
  205|     # ── Legacy bridge ─────────────────────────────────────────────────────
  206|     has_legacy_shape = has_legacy_6input_shape or has_new_shape_layers
  207|     if is_legacy_schema or has_legacy_shape:
  208|         # Infer feature_dim from declared or layer shapes.
  209|         if "input_dim" in model:
  210|             try:
  211|                 dim = int(model["input_dim"])
  212|             except (TypeError, ValueError) as exc:
  213|                 raise RuntimeError(
  214|                     f"BitNet model_contract: legacy input_dim not int-castable: {exc}"
  215|                 )
  216|         elif "layer1_w" in model:
  217|             dim = 6  # legacy_6input is the only schema using layer1_w shape.
  218|         elif "layers" in model and model["layers"]:
  219|             first = model["layers"][0]
  220|             if "in" in first:
  221|                 try:
  222|                     dim = int(first["in"])
  223|                 except (TypeError, ValueError) as exc:
  224|                     raise RuntimeError(
  225|                         f"BitNet model_contract: legacy layers[0]['in'] not int-castable: {exc}"
  226|                     )
  227|             else:
  228|                 # Infer from weight matrix shape: weights is [out_dim][in_dim].
  229|                 weights = first.get("weights")
  230|                 if not weights or not weights[0]:
  231|                     raise RuntimeError(
  232|                         "BitNet model_contract: legacy layers[0] has no shape information."
  233|                     )
  234|                 dim = len(weights[0])
  235|         else:
  236|             raise RuntimeError(
  237|                 f"BitNet model_contract: cannot infer feature_dim from schema={schema!r}"
  238|             )
  239| 
  240|         names = list(model.get("feature_order", []))
  241|         h = feature_order_hash(names) if names else ""
  242| 
  243|         emit_integrity_event(
  244|             "BITNET_LEGACY_LOAD",
  245|             "WARNING",
  246|             "bitnet.model_contract",
  247|             {
  248|                 "schema":             schema,
  249|                 "feature_dim":        dim,
  250|                 "feature_order_hash": h,
  251|                 "note":               "loaded under legacy bridge; upgrade to bitnet_v3",
  252|             },
  253|         )
  254|         return {
  255|             "schema_version":     schema,
  256|             "feature_dim":        dim,
  257|             "feature_order_hash": h,
  258|             "feature_names":      names,
  259|             "layers":             model.get("layers", []),
  260|             "raw":                model,
  261|         }
  262| 
  263|     # ── Unrecognized → fail loud ──────────────────────────────────────────
  264|     raise RuntimeError(
  265|         f"BitNet model_contract: unrecognized schema={schema!r}. "
  266|         f"Expected '{CANONICAL_MODEL_SCHEMA_VERSION}' or a legacy schema "
  267|         f"in {sorted(LEGACY_SCHEMAS)}."
  268|     )

### bitnet.model_contract:feature_order_hash  (src/bitnet/model_contract.py:75-82)
   75| def feature_order_hash(feature_names: List[str]) -> str:
   76|     """Stable SHA-256[:16] of an ordered feature-name list.
   77| 
   78|     Matches the algorithm in features.feature_schema._feature_order_hash so
   79|     canonical envelopes verify against FEATURE_ORDER_HASH for 38-d models.
   80|     """
   81|     payload = json.dumps(list(feature_names), sort_keys=False).encode()
   82|     return hashlib.sha256(payload).hexdigest()[:16]

### bitnet.model_contract:assert_canonical_dim  (src/bitnet/model_contract.py:56-67)
   56| def assert_canonical_dim() -> None:
   57|     """Fail closed when a `bitnet_v3` CANONICAL envelope is served under a different schema dim.
   58| 
   59|     Call this at model-load / scoring time, never at import time.
   60|     """
   61|     if not CANONICAL_ENVELOPE_SUPPORTED:
   62|         raise RuntimeError(
   63|             f"BitNet v3 CANONICAL envelopes are aligned to a {BITNET_V3_FEATURE_DIM}-feature "
   64|             f"schema, but the live canonical schema is {CANONICAL_FEATURE_DIM}-dim. The artifact "
   65|             f"must be retrained or remapped before it can score. (Legacy 6-input models are "
   66|             f"unaffected — they map by name, not position.)"
   67|         )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): _get_bitnet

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

