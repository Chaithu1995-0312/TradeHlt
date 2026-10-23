
============================== PACKET C-0053 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0053 (tier C) - root bitnet.composition:build_synthetic_bitlinear_envelope
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.composition] (authority: src/bitnet/composition.py, adapters.py, backbones.py, encoders.py, heads.py docstrings; bitnet-gate.md (Spec v1.2.1))
  - IBitNetModel composition root: Encoder -> Backbone -> Heads -> Adapter; pure inference after load; does NOT enable CRT use_bitnet. Adapters expose a consumer-facing Prediction only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_synthetic_bitlinear_envelope -> build_default_backbone_envelope -> build_default_bitlinear_stages -> random_linear_head
- Called from: bitnet.composition:load_bitlinear_composition

CODE (only these functions are under review; STUBS are context only)
### bitnet.composition:build_synthetic_bitlinear_envelope  (src/bitnet/composition.py:258-301)
  258| def build_synthetic_bitlinear_envelope(
  259|     *,
  260|     input_dim: int = 38,
  261|     hidden_dim: int = 64,
  262|     latent_dim: int = 32,
  263|     n_residual_blocks: int = 2,
  264|     seed: int = 0,
  265|     multi_head: bool = False,
  266|     feature_names: Optional[list] = None,
  267| ) -> Dict[str, Any]:
  268|     """Test/bootstrap envelope with defaults profile numerics (or custom L2 dims)."""
  269|     bb = build_default_backbone_envelope(
  270|         input_dim=input_dim,
  271|         hidden_dim=hidden_dim,
  272|         latent_dim=latent_dim,
  273|         n_residual_blocks=n_residual_blocks,
  274|         seed=seed,
  275|     )
  276|     heads: Dict[str, Any] = {
  277|         "confidence": random_linear_head(latent_dim, seed=seed + 1),
  278|     }
  279|     if multi_head:
  280|         heads["win_probability"] = random_linear_head(latent_dim, seed=seed + 2)
  281|         heads["expected_rr"] = random_linear_head(latent_dim, seed=seed + 3)
  282|     names = feature_names
  283|     if names is None:
  284|         try:
  285|             from features.feature_schema import CANONICAL_FEATURES
  286| 
  287|             names = list(CANONICAL_FEATURES)
  288|         except Exception:
  289|             names = [f"f{i}" for i in range(input_dim)]
  290|     if len(names) != input_dim:
  291|         names = [f"f{i}" for i in range(input_dim)]
  292|     return {
  293|         "schema_version": "bitnet_cpp_v1",
  294|         "backbone": bb,
  295|         "heads": heads,
  296|         "encoder": {"feature_names": names, "feature_order_hash": ""},
  297|         "metadata": {
  298|             "label_contract_id": "BITNET_LABEL_SYNTHETIC_V0",
  299|             "economic_authority": "DIAGNOSTIC_ONLY",
  300|         },
  301|     }

### bitnet.backbones:build_default_backbone_envelope  (src/bitnet/backbones.py:207-234)
  207| def build_default_backbone_envelope(
  208|     *,
  209|     input_dim: int = DEFAULT_INPUT_DIM,
  210|     hidden_dim: int = DEFAULT_HIDDEN_DIM,
  211|     latent_dim: int = DEFAULT_LATENT_DIM,
  212|     n_residual_blocks: int = DEFAULT_N_RESIDUAL_BLOCKS,
  213|     seed: int = 0,
  214| ) -> Dict[str, Any]:
  215|     return {
  216|         "id": BB_BITLINEAR_RES_ID,
  217|         "defaults_profile": DEFAULTS_PROFILE,
  218|         "input_dim": input_dim,
  219|         "hidden_dim": hidden_dim,
  220|         "latent_dim": latent_dim,
  221|         "n_residual_blocks": n_residual_blocks,
  222|         "activation": "hardtanh_m1_p1",
  223|         "residual": "post_act_add",
  224|         "layernorm": False,
  225|         "quantization": "ternary_per_out_scale",
  226|         "bias": True,
  227|         "stages": build_default_bitlinear_stages(
  228|             input_dim=input_dim,
  229|             hidden_dim=hidden_dim,
  230|             latent_dim=latent_dim,
  231|             n_residual_blocks=n_residual_blocks,
  232|             seed=seed,
  233|         ),
  234|     }

### bitnet.backbones:build_default_bitlinear_stages  (src/bitnet/backbones.py:169-204)
  169| def build_default_bitlinear_stages(
  170|     *,
  171|     input_dim: int = DEFAULT_INPUT_DIM,
  172|     hidden_dim: int = DEFAULT_HIDDEN_DIM,
  173|     latent_dim: int = DEFAULT_LATENT_DIM,
  174|     n_residual_blocks: int = DEFAULT_N_RESIDUAL_BLOCKS,
  175|     seed: int = 0,
  176|     with_bias: bool = True,
  177| ) -> List[Dict[str, Any]]:
  178|     """Deterministic synthetic ternary stages for tests / bootstrap."""
  179|     import random
  180| 
  181|     rng = random.Random(seed)
  182| 
  183|     def _layer(name: str, din: int, dout: int) -> Dict[str, Any]:
  184|         W = [[float(rng.choice((-1, 0, 1))) for _ in range(din)] for _ in range(dout)]
  185|         scale = [0.5 + rng.random() for _ in range(dout)]
  186|         bias = [rng.uniform(-0.1, 0.1) for _ in range(dout)] if with_bias else None
  187|         stage: Dict[str, Any] = {
  188|             "name": name,
  189|             "type": "bitlinear",
  190|             "in": din,
  191|             "out": dout,
  192|             "W_ternary": W,
  193|             "scale": scale,
  194|         }
  195|         if bias is not None:
  196|             stage["bias"] = bias
  197|         return stage
  198| 
  199|     stages: List[Dict[str, Any]] = [_layer("in", input_dim, hidden_dim)]
  200|     for i in range(n_residual_blocks):
  201|         stages.append(_layer(f"res{i}_f0", hidden_dim, hidden_dim))
  202|         stages.append(_layer(f"res{i}_f1", hidden_dim, hidden_dim))
  203|     stages.append(_layer("lat", hidden_dim, latent_dim))
  204|     return stages

### bitnet.heads:random_linear_head  (src/bitnet/heads.py:140-146)
  140| def random_linear_head(latent_dim: int, out_dim: int = 1, seed: int = 1) -> Dict[str, Any]:
  141|     import random
  142| 
  143|     rng = random.Random(seed)
  144|     w = [[rng.uniform(-0.1, 0.1) for _ in range(latent_dim)] for _ in range(out_dim)]
  145|     b = [0.0 for _ in range(out_dim)]
  146|     return {"weight": w, "bias": b}

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_layer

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


============================== PACKET C-0055 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0055 (tier C) - root bitnet.contract_c_trainer:train_and_export
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.contract_c_trainer] (authority: src/bitnet/contract_c_trainer.py, label_contracts.py, model_bundle.py docstrings; project memory: ATR_RACE_BULL_V1 is DIAGNOSTIC_ONLY)
  - CONTRACT-C trainer for the BitLinear residual family: governed dataset (default ATR-race bullish, DIAGNOSTIC_ONLY), float trunk matching bb_bitlinear_res_v1, PTQ export of a ternary+scale envelope into a self-contained model.bundle. Does NOT enable production use_bitnet.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _xavier -> _forward_net -> _hardtanh -> _sigmoid -> _backward_net [i] -> _hardtanh_grad -> _predict_batch [i] -> _metrics [i]
- Called from: bitnet.contract_c_trainer:_init_net, bitnet.contract_c_trainer:compute_metrics, bitnet.contract_c_trainer:predict_batch, bitnet.contract_c_trainer:train_and_export, bitnet.contract_c_trainer:train_float_net

CODE (only these functions are under review; STUBS are context only)
### bitnet.contract_c_trainer:_forward_net  (src/bitnet/contract_c_trainer.py:321-361)
  321| def _forward_net(net: _FloatNet, x: np.ndarray) -> Tuple[float, Dict[str, Any]]:
  322|     """Single sample x (d,). Returns pred and cache for backward."""
  323|     cache: Dict[str, Any] = {"xs": [], "pre_acts": [], "hs": []}
  324|     h = x
  325|     # projection
  326|     z0 = net.layers_W[0] @ h + net.layers_b[0]
  327|     h0 = _hardtanh(z0)
  328|     cache["xs"].append(h)
  329|     cache["pre_acts"].append(z0)
  330|     cache["hs"].append(h0)
  331|     h = h0
  332|     idx = 1
  333|     for _ in range(net.n_residual_blocks):
  334|         residual = h
  335|         z1 = net.layers_W[idx] @ h + net.layers_b[idx]
  336|         u1 = _hardtanh(z1)
  337|         cache["xs"].append(h)
  338|         cache["pre_acts"].append(z1)
  339|         cache["hs"].append(u1)
  340|         z2 = net.layers_W[idx + 1] @ u1 + net.layers_b[idx + 1]
  341|         u2 = _hardtanh(z2)
  342|         cache["xs"].append(u1)
  343|         cache["pre_acts"].append(z2)
  344|         cache["hs"].append(u2)
  345|         pre_sum = residual + u2
  346|         h = _hardtanh(pre_sum)
  347|         cache["res_in"] = cache.get("res_in", []) + [residual]
  348|         cache["res_pre"] = cache.get("res_pre", []) + [pre_sum]
  349|         cache["res_out"] = cache.get("res_out", []) + [h]
  350|         idx += 2
  351|     zL = net.layers_W[idx] @ h + net.layers_b[idx]
  352|     latent = _hardtanh(zL)
  353|     cache["xs"].append(h)
  354|     cache["pre_acts"].append(zL)
  355|     cache["hs"].append(latent)
  356|     logit = float((net.head_W @ latent + net.head_b)[0])
  357|     pred = float(_sigmoid(np.array([logit]))[0])
  358|     cache["latent"] = latent
  359|     cache["logit"] = logit
  360|     cache["pred"] = pred
  361|     return pred, cache

### bitnet.contract_c_trainer:_backward_net  (src/bitnet/contract_c_trainer.py:364-442)
  364| def _backward_net(
  365|     net: _FloatNet,
  366|     cache: Dict[str, Any],
  367|     y: float,
  368|     lr: float,
  369|     weight_decay: float,
  370| ) -> float:
  371|     """MSE on sigmoid; returns loss. In-place SGD update."""
  372|     pred = cache["pred"]
  373|     loss = (pred - y) ** 2
  374|     # dL/dlogit
  375|     d_pred = 2.0 * (pred - y)
  376|     d_logit = d_pred * pred * (1.0 - pred)
  377| 
  378|     latent = cache["latent"]
  379|     d_latent = net.head_W.T.flatten() * d_logit  # (L,)
  380|     # head update
  381|     net.head_W -= lr * (d_logit * latent[None, :] + weight_decay * net.head_W)
  382|     net.head_b -= lr * np.array([d_logit])
  383| 
  384|     # latent layer
  385|     n_layers = len(net.layers_W)
  386|     # Walk backward through stages
  387|     # Structure: [in] + 2*N_res + [lat] = n_layers
  388|     # We stored xs/pre_acts/hs in order for each linear (not residual add as linear)
  389|     # Residual blocks: two linears each, then hardtanh(residual+u2)
  390| 
  391|     # Start from last linear (latent proj)
  392|     i = n_layers - 1
  393|     zL = cache["pre_acts"][i]
  394|     xL = cache["xs"][i]
  395|     d_z = d_latent * _hardtanh_grad(zL)
  396|     d_W = np.outer(d_z, xL) + weight_decay * net.layers_W[i]
  397|     d_b = d_z
  398|     d_h = net.layers_W[i].T @ d_z
  399|     net.layers_W[i] -= lr * d_W
  400|     net.layers_b[i] -= lr * d_b
  401| 
  402|     # Residual blocks reverse
  403|     res_idx = net.n_residual_blocks - 1
  404|     lin_idx = n_layers - 2  # last linear inside last residual (f1)
  405|     while res_idx >= 0:
  406|         # post residual hardtanh
  407|         pre_sum = cache["res_pre"][res_idx]
  408|         residual_in = cache["res_in"][res_idx]
  409|         d_pre_sum = d_h * _hardtanh_grad(pre_sum)
  410|         d_u2 = d_pre_sum
  411|         d_residual = d_pre_sum
  412| 
  413|         # f1 linear at lin_idx
  414|         z2 = cache["pre_acts"][lin_idx]
  415|         x2 = cache["xs"][lin_idx]
  416|         d_z2 = d_u2 * _hardtanh_grad(z2)
  417|         d_W2 = np.outer(d_z2, x2) + weight_decay * net.layers_W[lin_idx]
  418|         net.layers_W[lin_idx] -= lr * d_W2
  419|         net.layers_b[lin_idx] -= lr * d_z2
  420|         d_u1 = net.layers_W[lin_idx].T @ d_z2
  421| 
  422|         # f0 linear at lin_idx-1
  423|         z1 = cache["pre_acts"][lin_idx - 1]
  424|         x1 = cache["xs"][lin_idx - 1]
  425|         d_z1 = d_u1 * _hardtanh_grad(z1)
  426|         d_W1 = np.outer(d_z1, x1) + weight_decay * net.layers_W[lin_idx - 1]
  427|         net.layers_W[lin_idx - 1] -= lr * d_W1
  428|         net.layers_b[lin_idx - 1] -= lr * d_z1
  429|         d_from_f0 = net.layers_W[lin_idx - 1].T @ d_z1
  430| 
  431|         d_h = d_residual + d_from_f0
  432|         lin_idx -= 2
  433|         res_idx -= 1
  434| 
  435|     # Input projection (layer 0)
  436|     z0 = cache["pre_acts"][0]
  437|     x0 = cache["xs"][0]
  438|     d_z0 = d_h * _hardtanh_grad(z0)
  439|     d_W0 = np.outer(d_z0, x0) + weight_decay * net.layers_W[0]
  440|     net.layers_W[0] -= lr * d_W0
  441|     net.layers_b[0] -= lr * d_z0
  442|     return loss

### bitnet.contract_c_trainer:_metrics  (src/bitnet/contract_c_trainer.py:482-508)
  482| def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
  483|     mse = float(np.mean((y_pred - y_true) ** 2))
  484|     # accuracy at 0.5
  485|     acc = float(np.mean((y_pred >= 0.5) == (y_true >= 0.5)))
  486|     # AUC-ish rank (Mann-Whitney) if both classes
  487|     if y_true.min() < y_true.max():
  488|         pos = y_pred[y_true >= 0.5]
  489|         neg = y_pred[y_true < 0.5]
  490|         if len(pos) and len(neg):
  491|             # simple AUC
  492|             correct = 0.0
  493|             for p in pos:
  494|                 correct += np.mean(p > neg) + 0.5 * np.mean(p == neg)
  495|             auc = float(correct / len(pos))
  496|         else:
  497|             auc = float("nan")
  498|     else:
  499|         auc = float("nan")
  500|     brier = mse  # for binary targets
  501|     return {
  502|         "mse": mse,
  503|         "brier": brier,
  504|         "accuracy_0.5": acc,
  505|         "auc_rank": auc,
  506|         "pred_mean": float(y_pred.mean()),
  507|         "label_pos_rate": float(y_true.mean()),
  508|     }
TRIVIAL (omitted, <= 4 lines): _xavier, _hardtanh, _sigmoid, _hardtanh_grad, _predict_batch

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


============================== PACKET C-0056 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0056 (tier C) - root bitnet.r25_kill_test:run_r25_kill_test
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.contract_c_trainer] (authority: src/bitnet/contract_c_trainer.py, label_contracts.py, model_bundle.py docstrings; project memory: ATR_RACE_BULL_V1 is DIAGNOSTIC_ONLY)
  - CONTRACT-C trainer for the BitLinear residual family: governed dataset (default ATR-race bullish, DIAGNOSTIC_ONLY), float trunk matching bb_bitlinear_res_v1, PTQ export of a ternary+scale envelope into a self-contained model.bundle. Does NOT enable production use_bitnet.
  [bitnet.r25_kill_test] (authority: src/bitnet/r25_kill_test.py module docstring; bitnet-gate.md)
  - R2.5 kill-test tries to FALSIFY that the model learns something; thresholds are pre-registered (R25_THRESHOLDS) and must not be tuned after seeing a run. PASS earns R3 only; failure means investigate the pipeline.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_metrics -> expected_calibration_error [i]
- Called from: bitnet.r25_kill_test:_train_eval, bitnet.r25_kill_test:run_r25_kill_test

CODE (only these functions are under review; STUBS are context only)
### bitnet.r25_kill_test:expected_calibration_error  (src/bitnet/r25_kill_test.py:90-112)
   90| def expected_calibration_error(
   91|     y_true: np.ndarray,
   92|     y_pred: np.ndarray,
   93|     n_bins: int = 10,
   94| ) -> float:
   95|     """ECE with equal-width bins on [0,1]."""
   96|     y_true = np.asarray(y_true, dtype=np.float64)
   97|     y_pred = np.clip(np.asarray(y_pred, dtype=np.float64), 1e-7, 1.0 - 1e-7)
   98|     edges = np.linspace(0.0, 1.0, n_bins + 1)
   99|     ece = 0.0
  100|     n = len(y_true)
  101|     for i in range(n_bins):
  102|         lo, hi = edges[i], edges[i + 1]
  103|         if i == n_bins - 1:
  104|             mask = (y_pred >= lo) & (y_pred <= hi)
  105|         else:
  106|             mask = (y_pred >= lo) & (y_pred < hi)
  107|         if not np.any(mask):
  108|             continue
  109|         conf = float(y_pred[mask].mean())
  110|         acc = float(y_true[mask].mean())
  111|         ece += (mask.sum() / n) * abs(acc - conf)
  112|     return float(ece)
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.contract_c_trainer:_metrics  src/bitnet/contract_c_trainer.py:482  `def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:`
TRIVIAL (omitted, <= 4 lines): compute_metrics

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


============================== PACKET C-0057 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0057 (tier C) - root bitnet.contract_c_trainer:train_and_export
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.contract_c_trainer] (authority: src/bitnet/contract_c_trainer.py, label_contracts.py, model_bundle.py docstrings; project memory: ATR_RACE_BULL_V1 is DIAGNOSTIC_ONLY)
  - CONTRACT-C trainer for the BitLinear residual family: governed dataset (default ATR-race bullish, DIAGNOSTIC_ONLY), float trunk matching bb_bitlinear_res_v1, PTQ export of a ternary+scale envelope into a self-contained model.bundle. Does NOT enable production use_bitnet.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): net_to_envelope -> float_to_ternary -> write_model_bundle [i] -> _require_contract_c_fields -> write_json -> _sha256_file -> _feature_schema_doc [i]
- Called from: bitnet.contract_c_trainer:train_and_export, bitnet.model_bundle:validate_model_bundle

CODE (only these functions are under review; STUBS are context only)
### bitnet.contract_c_trainer:net_to_envelope  (src/bitnet/contract_c_trainer.py:518-581)
  518| def net_to_envelope(
  519|     net: _FloatNet,
  520|     *,
  521|     feature_names: Sequence[str],
  522|     mean: np.ndarray,
  523|     std: np.ndarray,
  524|     feature_order_hash: str,
  525|     cfg: TrainerConfig,
  526|     label_contract: Dict[str, Any],
  527| ) -> Dict[str, Any]:
  528|     stages = []
  529|     # names
  530|     names = ["in"]
  531|     for i in range(net.n_residual_blocks):
  532|         names.append(f"res{i}_f0")
  533|         names.append(f"res{i}_f1")
  534|     names.append("lat")
  535|     for name, W, b in zip(names, net.layers_W, net.layers_b):
  536|         Wt, scale = float_to_ternary(W)
  537|         stages.append({
  538|             "name": name,
  539|             "type": "bitlinear",
  540|             "in": int(W.shape[1]),
  541|             "out": int(W.shape[0]),
  542|             "W_ternary": Wt.tolist(),
  543|             "scale": scale.tolist(),
  544|             "bias": b.tolist(),
  545|         })
  546|     heads = {
  547|         "confidence": {
  548|             "weight": net.head_W.tolist(),
  549|             "bias": net.head_b.tolist(),
  550|         }
  551|     }
  552|     return {
  553|         "schema_version": "bitnet_cpp_v1",
  554|         "backbone": {
  555|             "id": BB_BITLINEAR_RES_ID,
  556|             "defaults_profile": cfg.defaults_profile,
  557|             "input_dim": cfg.input_dim,
  558|             "hidden_dim": cfg.hidden_dim,
  559|             "latent_dim": cfg.latent_dim,
  560|             "n_residual_blocks": cfg.n_residual_blocks,
  561|             "activation": ACTIVATION_ID,
  562|             "residual": RESIDUAL_ID,
  563|             "layernorm": False,
  564|             "quantization": QUANTIZATION_ID,
  565|             "bias": True,
  566|             "stages": stages,
  567|         },
  568|         "heads": heads,
  569|         "encoder": {
  570|             "id": ENC_CANONICAL38_ID,
  571|             "feature_names": list(feature_names),
  572|             "feature_order_hash": feature_order_hash,
  573|             "mean": mean.tolist(),
  574|             "std": std.tolist(),
  575|         },
  576|         "metadata": {
  577|             "label_contract_id": label_contract["label_contract_id"],
  578|             "economic_authority": label_contract["economic_authority"],
  579|             "heads_id": HD_CONFIDENCE_ID,
  580|         },
  581|     }

### bitnet.contract_c_trainer:float_to_ternary  (src/bitnet/contract_c_trainer.py:134-148)
  134| def float_to_ternary(W: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
  135|     """PTQ: per-row threshold → ternary + scale so W ≈ scale[:,None] * Wt."""
  136|     abs_mean = np.mean(np.abs(W), axis=1, keepdims=True) + 1e-8
  137|     thr = 0.5 * abs_mean
  138|     Wt = np.zeros_like(W)
  139|     Wt[W > thr] = 1.0
  140|     Wt[W < -thr] = -1.0
  141|     scale = np.ones(W.shape[0], dtype=np.float64)
  142|     for i in range(W.shape[0]):
  143|         mask = Wt[i] != 0
  144|         if np.any(mask):
  145|             scale[i] = float(np.mean(W[i, mask] / Wt[i, mask]))
  146|         else:
  147|             scale[i] = float(abs_mean[i, 0])
  148|     return Wt.astype(np.float64), scale

### bitnet.model_bundle:write_model_bundle  (src/bitnet/model_bundle.py:42-91)
   42| def write_model_bundle(
   43|     bundle_dir: Union[str, Path],
   44|     *,
   45|     envelope: Mapping[str, Any],
   46|     metadata: Mapping[str, Any],
   47|     feature_schema: Mapping[str, Any],
   48|     label_contract: Mapping[str, Any],
   49|     metrics: Mapping[str, Any],
   50|     training_manifest: Mapping[str, Any],
   51|     evaluation_report: Mapping[str, Any],
   52|     weights_bin: Optional[bytes] = None,
   53| ) -> Path:
   54|     """
   55|     Create a complete model.bundle directory and return its path.
   56| 
   57|     Raises ValueError if required CONTRACT-C identity fields are missing.
   58|     """
   59|     _require_contract_c_fields(envelope, feature_schema, label_contract)
   60| 
   61|     root = Path(bundle_dir)
   62|     root.mkdir(parents=True, exist_ok=True)
   63| 
   64|     files: Dict[str, Path] = {
   65|         "envelope.json": root / "envelope.json",
   66|         "metadata.json": root / "metadata.json",
   67|         "feature_schema.json": root / "feature_schema.json",
   68|         "label_contract.json": root / "label_contract.json",
   69|         "metrics.json": root / "metrics.json",
   70|         "training_manifest.json": root / "training_manifest.json",
   71|         "evaluation_report.json": root / "evaluation_report.json",
   72|     }
   73|     write_json(files["envelope.json"], dict(envelope))
   74|     write_json(files["metadata.json"], dict(metadata))
   75|     write_json(files["feature_schema.json"], dict(feature_schema))
   76|     write_json(files["label_contract.json"], dict(label_contract))
   77|     write_json(files["metrics.json"], dict(metrics))
   78|     write_json(files["training_manifest.json"], dict(training_manifest))
   79|     write_json(files["evaluation_report.json"], dict(evaluation_report))
   80| 
   81|     hashed_names: List[str] = list(files.keys())
   82|     if weights_bin is not None:
   83|         wpath = root / "weights.bin"
   84|         wpath.write_bytes(weights_bin)
   85|         hashed_names.append("weights.bin")
   86| 
   87|     lines = []
   88|     for name in sorted(hashed_names):
   89|         lines.append(f"{_sha256_file(root / name)}  {name}")
   90|     (root / "sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
   91|     return root

### bitnet.model_bundle:_require_contract_c_fields  (src/bitnet/model_bundle.py:94-111)
   94| def _require_contract_c_fields(
   95|     envelope: Mapping[str, Any],
   96|     feature_schema: Mapping[str, Any],
   97|     label_contract: Mapping[str, Any],
   98| ) -> None:
   99|     if not label_contract.get("label_contract_id"):
  100|         raise ValueError("label_contract.json missing label_contract_id")
  101|     if not label_contract.get("economic_authority"):
  102|         raise ValueError("label_contract.json missing economic_authority")
  103|     ids = feature_schema.get("train_feature_identities")
  104|     if not ids:
  105|         raise ValueError("feature_schema.json missing train_feature_identities")
  106|     bb = envelope.get("backbone") or {}
  107|     for k in ("id", "input_dim", "hidden_dim", "latent_dim", "n_residual_blocks", "stages"):
  108|         if k not in bb:
  109|             raise ValueError(f"envelope.backbone missing {k}")
  110|     if "heads" not in envelope:
  111|         raise ValueError("envelope missing heads")

### bitnet.model_bundle:_sha256_file  (src/bitnet/model_bundle.py:30-35)
   30| def _sha256_file(path: Path) -> str:
   31|     h = hashlib.sha256()
   32|     with path.open("rb") as f:
   33|         for chunk in iter(lambda: f.read(65536), b""):
   34|             h.update(chunk)
   35|     return h.hexdigest()

### bitnet.contract_c_trainer:_feature_schema_doc  (src/bitnet/contract_c_trainer.py:584-598)
  584| def _feature_schema_doc(feature_names: Sequence[str], feature_order_hash: str) -> Dict[str, Any]:
  585|     identities = []
  586|     for name in feature_names:
  587|         identities.append({
  588|             "name": name,
  589|             "fm_id": _KNOWN_FM.get(name, ""),
  590|             "formula_id": "",
  591|         })
  592|     return {
  593|         "feature_dim": len(feature_names),
  594|         "feature_names": list(feature_names),
  595|         "feature_order_hash": feature_order_hash,
  596|         "train_feature_identities": identities,
  597|         "encoder_id": ENC_CANONICAL38_ID,
  598|     }
TRIVIAL (omitted, <= 4 lines): write_json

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


============================== PACKET C-0058 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0058 (tier C) - root bitnet.contract_c_trainer:train_and_export
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.contract_c_trainer] (authority: src/bitnet/contract_c_trainer.py, label_contracts.py, model_bundle.py docstrings; project memory: ATR_RACE_BULL_V1 is DIAGNOSTIC_ONLY)
  - CONTRACT-C trainer for the BitLinear residual family: governed dataset (default ATR-race bullish, DIAGNOSTIC_ONLY), float trunk matching bb_bitlinear_res_v1, PTQ export of a ternary+scale envelope into a self-contained model.bundle. Does NOT enable production use_bitnet.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): train_and_export -> running_trainer_config -> get_label_contract -> build_synthetic_dataset -> build_dataset_from_csv -> _extract_row_vector -> train_float_net -> _init_net
- Called from: bitnet.population_label_audit:audit_csv, bitnet.r25_kill_test:_train_eval, bitnet.r25_kill_test:load_dataset, bitnet.r25_kill_test:running_r25_config, scripts.training.train_bitnet_contract_c:main

CODE (only these functions are under review; STUBS are context only)
### bitnet.contract_c_trainer:train_and_export  (src/bitnet/contract_c_trainer.py:601-771)
  601| def train_and_export(
  602|     *,
  603|     csv_paths: Optional[Sequence[str]] = None,
  604|     out_dir: str | Path = "results/bitnet/bundles",
  605|     cfg: Optional[TrainerConfig] = None,
  606|     synthetic: bool = False,
  607|     synthetic_n: int = 256,
  608|     bundle_name: Optional[str] = None,
  609| ) -> TrainResult:
  610|     """
  611|     Full R1 path: dataset → train → model.bundle.
  612| 
  613|     synthetic=True builds fake data (tests only).
  614|     """
  615|     if cfg is None:
  616|         cfg = running_trainer_config()
  617|     label = get_label_contract(cfg.label_contract_id)
  618| 
  619|     try:
  620|         from features.feature_schema import CANONICAL_FEATURES, FEATURE_ORDER_HASH
  621|         feature_names = list(CANONICAL_FEATURES)
  622|         foh = FEATURE_ORDER_HASH
  623|     except Exception:
  624|         feature_names = [f"f{i}" for i in range(cfg.input_dim)]
  625|         foh = ""
  626| 
  627|     if len(feature_names) != cfg.input_dim:
  628|         # Allow any L2 custom dim in synthetic mode via synthetic short feature names.
  629|         # PREVIOUSLY gated on `cfg.input_dim != 38` -- a stale literal from when
  630|         # CANONICAL_FEATURES was 38-dim (schema v3.0). This branch only executes when
  631|         # len(feature_names) != cfg.input_dim, so at write time (feature_names always 38-long)
  632|         # the `!= 38` clause was tautologically true and silently redundant; it broke into a
  633|         # false-negative the moment schema v4.0 grew CANONICAL_FEATURES to 39 (cfg.input_dim
  634|         # defaults to 38, the FROZEN enc_canonical38_v1 architecture dim from bitnet/defaults.py,
  635|         # which is intentionally decoupled from the live canonical vector length -- see that
  636|         # module's own docstring: "NOT architectural laws. Artifacts must self-describe actual
  637|         # dims."). Dropped rather than re-literalized to "39", which would just reintroduce the
  638|         # same fragility at the next schema migration.
  639|         if synthetic:
  640|             feature_names = [f"f{i}" for i in range(cfg.input_dim)]
  641|             foh = ""
  642|         else:
  643|             raise ValueError(
  644|                 f"feature_names len {len(feature_names)} != input_dim {cfg.input_dim}"
  645|             )
  646| 
  647|     if synthetic:
  648|         X, y, ds_meta = build_synthetic_dataset(
  649|             synthetic_n, feature_names=feature_names, seed=cfg.seed
  650|         )
  651|     else:
  652|         if not csv_paths:
  653|             raise ValueError("csv_paths required when synthetic=False")
  654|         X, y, ds_meta = build_dataset_from_csv(
  655|             csv_paths,
  656|             feature_names=feature_names,
  657|             label_contract=label,
  658|             warmup=cfg.warmup,
  659|             bar_filter_min_retest_depth=cfg.bar_filter_min_retest_depth,
  660|             max_samples=cfg.max_samples,
  661|         )
  662| 
  663|     # Time-ordered split (no shuffle across time for CSV; synthetic ok sequential)
  664|     n = len(y)
  665|     n_hold = max(1, int(n * cfg.holdout_fraction)) if n > 5 else 0
  666|     n_train = n - n_hold
  667|     X_tr, y_tr = X[:n_train], y[:n_train]
  668|     X_ho, y_ho = X[n_train:], y[n_train:]
  669| 
  670|     # Normalize on train only
  671|     mean = X_tr.mean(axis=0)
  672|     std = X_tr.std(axis=0)
  673|     std = np.where(std < 1e-8, 1.0, std)
  674|     X_tr_n = (X_tr - mean) / std
  675|     X_ho_n = (X_ho - mean) / std if n_hold else X_ho
  676| 
  677|     net, train_info = train_float_net(X_tr_n, y_tr, cfg)
  678|     pred_tr = _predict_batch(net, X_tr_n)
  679|     metrics_tr = _metrics(y_tr, pred_tr)
  680|     if n_hold:
  681|         pred_ho = _predict_batch(net, X_ho_n)
  682|         metrics_ho = _metrics(y_ho, pred_ho)
  683|     else:
  684|         metrics_ho = {}
  685| 
  686|     envelope = net_to_envelope(
  687|         net,
  688|         feature_names=feature_names,
  689|         mean=mean,
  690|         std=std,
  691|         feature_order_hash=foh,
  692|         cfg=cfg,
  693|         label_contract=label,
  694|     )
  695| 
  696|     ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  697|     name = bundle_name or f"bitnet_c_{cfg.defaults_profile}_{ts}"
  698|     bundle_path = Path(out_dir) / name
  699| 
  700|     metrics_doc = {
  701|         "stage": "R2_partial",
  702|         "train": metrics_tr,
  703|         "holdout": metrics_ho,
  704|         "history": train_info["history"],
  705|         "note": "ML metrics only — NOT ΔG001; economic_authority remains DIAGNOSTIC_ONLY",
  706|     }
  707|     training_manifest = {
  708|         "label_contract_id": label["label_contract_id"],
  709|         "economic_authority": label["economic_authority"],
  710|         "dataset": ds_meta,
  711|         "bar_filter_id": cfg.bar_filter_id,
  712|         "bar_filter_min_retest_depth": cfg.bar_filter_min_retest_depth,
  713|         "warmup": cfg.warmup,
  714|         "holdout_fraction": cfg.holdout_fraction,
  715|         "n_train": int(n_train),
  716|         "n_holdout": int(n_hold),
  717|         "split": "time_ordered_prefix_train",
  718|         "optimizer": "sgd",
  719|         "lr": cfg.lr,
  720|         "epochs": cfg.epochs,
  721|         "batch_size": cfg.batch_size,
  722|         "seed": cfg.seed,
  723|         "weight_decay": cfg.weight_decay,
  724|         "quantization_export": "PTQ_float_to_ternary_per_row",
  725|         "defaults_profile": cfg.defaults_profile,
  726|         "backbone_id": BB_BITLINEAR_RES_ID,
  727|         "software": {
  728|             "python": sys.version.split()[0],
  729|             "platform": platform.platform(),
  730|             "numpy": np.__version__,
  731|         },
  732|         "normalization": "train_mean_std",
  733|     }
  734|     evaluation_report = {
  735|         "stage": "R1",
  736|         "status": "TRAIN_COMPLETE",
  737|         "protocol_id": "CONTRACT_C_R1_BUNDLE_EMIT",
  738|         "pass": True,
  739|         "criteria": "bundle CONTRACT-C complete; reproducible train under declared label contract",
  740|         "metrics_ref": "metrics.json",
  741|         "baselines_compared": [],
  742|         "note": "R3/R4 evaluation_report fields filled only after offline/shadow stages",
  743|     }
  744|     metadata = {
  745|         "created_at": datetime.now(timezone.utc).isoformat(),
  746|         "instrument_scope": "multi" if (ds_meta.get("sources") and len(ds_meta["sources"]) > 1) else (
  747|             ds_meta.get("sources", ["unknown"])[0]
  748|         ),
  749|         "defaults_profile": cfg.defaults_profile,
  750|         "schema_version": "bitnet_cpp_v1",
  751|         "label_contract_id": label["label_contract_id"],
  752|         "economic_authority": label["economic_authority"],
  753|     }
  754| 
  755|     write_model_bundle(
  756|         bundle_path,
  757|         envelope=envelope,
  758|         metadata=metadata,
  759|         feature_schema=_feature_schema_doc(feature_names, foh),
  760|         label_contract=label,
  761|         metrics=metrics_doc,
  762|         training_manifest=training_manifest,
  763|         evaluation_report=evaluation_report,
  764|     )
  765|     log.info("Wrote model.bundle → %s", bundle_path)
  766|     return TrainResult(
  767|         bundle_path=bundle_path,
  768|         metrics=metrics_doc,
  769|         n_train=n_train,
  770|         n_holdout=n_hold,
  771|     )

### bitnet.contract_c_trainer:running_trainer_config  (src/bitnet/contract_c_trainer.py:84-103)
   84| def running_trainer_config() -> TrainerConfig:
   85|     """The TrainerConfig that ``train_and_export(cfg=None)`` used to build."""
   86|     return TrainerConfig(
   87|         label_contract_id="BITNET_LABEL_ATR_RACE_BULL_V1",
   88|         input_dim=DEFAULT_INPUT_DIM,
   89|         hidden_dim=DEFAULT_HIDDEN_DIM,
   90|         latent_dim=DEFAULT_LATENT_DIM,
   91|         n_residual_blocks=DEFAULT_N_RESIDUAL_BLOCKS,
   92|         defaults_profile=DEFAULTS_PROFILE,
   93|         warmup=60,
   94|         bar_filter_min_retest_depth=0.05,
   95|         bar_filter_id="retest_depth_gt_0.05_FM021",
   96|         holdout_fraction=0.2,
   97|         epochs=30,
   98|         lr=1e-3,
   99|         batch_size=64,
  100|         seed=42,
  101|         weight_decay=1e-4,
  102|         max_samples=None,
  103|     )

### bitnet.label_contracts:get_label_contract  (src/bitnet/label_contracts.py:34-40)
   34| def get_label_contract(label_contract_id: str) -> Dict[str, Any]:
   35|     if label_contract_id not in LABEL_CONTRACTS:
   36|         raise KeyError(
   37|             f"Unknown label_contract_id={label_contract_id!r}. "
   38|             f"Known: {sorted(LABEL_CONTRACTS)}"
   39|         )
   40|     return dict(LABEL_CONTRACTS[label_contract_id])

### bitnet.contract_c_trainer:build_synthetic_dataset  (src/bitnet/contract_c_trainer.py:261-282)
  261| def build_synthetic_dataset(
  262|     n: int = 256,
  263|     *,
  264|     feature_names: Sequence[str],
  265|     seed: int = 0,
  266| ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
  267|     """Deterministic synthetic data for unit tests (not economic)."""
  268|     rng = np.random.RandomState(seed)
  269|     d = len(feature_names)
  270|     X = rng.randn(n, d).astype(np.float64) * 0.1
  271|     # Make label weakly dependent on mean of first 3 dims
  272|     logit = X[:, :3].sum(axis=1)
  273|     y = (logit > 0).astype(np.float64)
  274|     meta = {
  275|         "n_samples": n,
  276|         "pos_rate": float(y.mean()),
  277|         "csv_sha256": {},
  278|         "sources": ["synthetic"],
  279|         "feature_dim": d,
  280|         "synthetic": True,
  281|     }
  282|     return X, y, meta

### bitnet.contract_c_trainer:build_dataset_from_csv  (src/bitnet/contract_c_trainer.py:167-258)
  167| def build_dataset_from_csv(
  168|     csv_paths: Sequence[str],
  169|     *,
  170|     feature_names: Sequence[str],
  171|     label_contract: Mapping[str, Any],
  172|     warmup: int = 60,
  173|     bar_filter_min_retest_depth: float = 0.05,
  174|     max_samples: Optional[int] = None,
  175| ) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
  176|     """
  177|     FeaturePipeline → 38-vector + ATR-race labels.
  178|     Returns X (n,d), y (n,), meta dict with fingerprints.
  179|     """
  180|     import pandas as pd
  181|     from features.feature_pipeline import FeaturePipeline
  182| 
  183|     tp_m = float(label_contract["tp_atr_mult"])
  184|     sl_m = float(label_contract["sl_atr_mult"])
  185|     max_fwd = int(label_contract["max_fwd"])
  186| 
  187|     Xs: List[np.ndarray] = []
  188|     ys: List[float] = []
  189|     sources: List[str] = []
  190|     file_hashes: Dict[str, str] = {}
  191| 
  192|     for csv_path in csv_paths:
  193|         p = Path(csv_path)
  194|         if not p.exists():
  195|             log.warning("SKIP missing csv %s", csv_path)
  196|             continue
  197|         raw = p.read_bytes()
  198|         file_hashes[str(p)] = hashlib.sha256(raw).hexdigest()
  199|         df = pd.read_csv(p, parse_dates=["timestamp"])
  200|         if len(df) < warmup + max_fwd + 20:
  201|             log.warning("SKIP short csv %s n=%d", csv_path, len(df))
  202|             continue
  203|         try:
  204|             pipe = FeaturePipeline(df)
  205|             feat_df, _ = pipe.run()
  206|         except Exception as exc:
  207|             log.warning("SKIP FeaturePipeline failed %s: %s", csv_path, exc)
  208|             continue
  209| 
  210|         highs = feat_df["high"].to_numpy(dtype=np.float64)
  211|         lows = feat_df["low"].to_numpy(dtype=np.float64)
  212|         closes = feat_df["close"].to_numpy(dtype=np.float64)
  213|         n = len(feat_df)
  214| 
  215|         for i in range(warmup, n - max_fwd):
  216|             row = feat_df.iloc[i]
  217|             atr = float(row.get("atr", 0.0) or 0.0)
  218|             if atr <= 0:
  219|                 continue
  220|             retest = float(row.get("retest_depth", 0.0) or 0.0)
  221|             if retest <= bar_filter_min_retest_depth:
  222|                 continue
  223| 
  224|             close = closes[i]
  225|             tp = close + atr * tp_m
  226|             sl = close - atr * sl_m
  227|             label = None
  228|             for j in range(i + 1, min(i + max_fwd + 1, n)):
  229|                 if highs[j] >= tp:
  230|                     label = 1.0
  231|                     break
  232|                 if lows[j] <= sl:
  233|                     label = 0.0
  234|                     break
  235|             if label is None:
  236|                 continue
  237| 
  238|             Xs.append(_extract_row_vector(row, feature_names))
  239|             ys.append(label)
  240|             sources.append(str(p))
  241|             if max_samples is not None and len(Xs) >= max_samples:
  242|                 break
  243|         if max_samples is not None and len(Xs) >= max_samples:
  244|             break
  245| 
  246|     if not Xs:
  247|         raise ValueError("Empty dataset — no CONTRACT-C samples found.")
  248| 
  249|     X = np.stack(Xs, axis=0)
  250|     y = np.asarray(ys, dtype=np.float64)
  251|     meta = {
  252|         "n_samples": int(len(y)),
  253|         "pos_rate": float(y.mean()),
  254|         "csv_sha256": file_hashes,
  255|         "sources": sorted(set(sources)),
  256|         "feature_dim": int(X.shape[1]),
  257|     }
  258|     return X, y, meta

### bitnet.contract_c_trainer:_extract_row_vector  (src/bitnet/contract_c_trainer.py:153-164)
  153| def _extract_row_vector(row, feature_names: Sequence[str]) -> np.ndarray:
  154|     vec = np.zeros(len(feature_names), dtype=np.float64)
  155|     for i, name in enumerate(feature_names):
  156|         v = row.get(name, 0.0) if hasattr(row, "get") else row[name] if name in row else 0.0
  157|         try:
  158|             fv = float(v)
  159|         except (TypeError, ValueError):
  160|             fv = 0.0
  161|         if fv != fv or fv in (float("inf"), float("-inf")):
  162|             fv = 0.0
  163|         vec[i] = fv
  164|     return vec

### bitnet.contract_c_trainer:train_float_net  (src/bitnet/contract_c_trainer.py:445-467)
  445| def train_float_net(
  446|     X: np.ndarray,
  447|     y: np.ndarray,
  448|     cfg: TrainerConfig,
  449| ) -> Tuple[_FloatNet, Dict[str, Any]]:
  450|     rng = np.random.RandomState(cfg.seed)
  451|     net = _init_net(cfg, rng)
  452|     n = len(y)
  453|     idx = np.arange(n)
  454|     history = []
  455|     for epoch in range(1, cfg.epochs + 1):
  456|         rng.shuffle(idx)
  457|         total = 0.0
  458|         for start in range(0, n, cfg.batch_size):
  459|             batch = idx[start : start + cfg.batch_size]
  460|             for j in batch:
  461|                 pred, cache = _forward_net(net, X[j])
  462|                 total += _backward_net(net, cache, float(y[j]), cfg.lr, cfg.weight_decay)
  463|         mean_loss = total / max(n, 1)
  464|         history.append({"epoch": epoch, "train_mse": mean_loss})
  465|         if epoch == 1 or epoch == cfg.epochs or epoch % max(1, cfg.epochs // 5) == 0:
  466|             log.info("epoch %d train_mse=%.6f", epoch, mean_loss)
  467|     return net, {"history": history}

### bitnet.contract_c_trainer:_init_net  (src/bitnet/contract_c_trainer.py:298-318)
  298| def _init_net(cfg: TrainerConfig, rng: np.random.RandomState) -> _FloatNet:
  299|     stages: List[Tuple[int, int]] = [(cfg.input_dim, cfg.hidden_dim)]
  300|     for _ in range(cfg.n_residual_blocks):
  301|         stages.append((cfg.hidden_dim, cfg.hidden_dim))
  302|         stages.append((cfg.hidden_dim, cfg.hidden_dim))
  303|     stages.append((cfg.hidden_dim, cfg.latent_dim))
  304|     Ws, bs = [], []
  305|     for din, dout in stages:
  306|         Ws.append(_xavier(rng, din, dout))
  307|         bs.append(np.zeros(dout, dtype=np.float64))
  308|     head_W = _xavier(rng, cfg.latent_dim, 1)
  309|     head_b = np.zeros(1, dtype=np.float64)
  310|     return _FloatNet(
  311|         layers_W=Ws,
  312|         layers_b=bs,
  313|         head_W=head_W,
  314|         head_b=head_b,
  315|         n_residual_blocks=cfg.n_residual_blocks,
  316|         hidden_dim=cfg.hidden_dim,
  317|         latent_dim=cfg.latent_dim,
  318|     )
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.contract_c_trainer:_predict_batch  src/bitnet/contract_c_trainer.py:470  `def _predict_batch(net: _FloatNet, X: np.ndarray) -> np.ndarray:`
- bitnet.contract_c_trainer:_metrics  src/bitnet/contract_c_trainer.py:482  `def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:`
- bitnet.contract_c_trainer:net_to_envelope  src/bitnet/contract_c_trainer.py:518  `def net_to_envelope(`
- bitnet.model_bundle:write_model_bundle  src/bitnet/model_bundle.py:42  `def write_model_bundle(`  - Create a complete model.bundle directory and return its path.
- bitnet.contract_c_trainer:_feature_schema_doc  src/bitnet/contract_c_trainer.py:584  `def _feature_schema_doc(feature_names: Sequence[str], feature_order_hash: str) -> Dict[str, Any]:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- bitnet.contract_c_trainer:_forward_net  src/bitnet/contract_c_trainer.py:321  `def _forward_net(net: _FloatNet, x: np.ndarray) -> Tuple[float, Dict[str, Any]]:`  - Single sample x (d,). Returns pred and cache for backward.
- bitnet.contract_c_trainer:_backward_net  src/bitnet/contract_c_trainer.py:364  `def _backward_net(`  - MSE on sigmoid; returns loss. In-place SGD update.
- bitnet.contract_c_trainer:_xavier  src/bitnet/contract_c_trainer.py:129  `def _xavier(rng: np.random.RandomState, fan_in: int, fan_out: int) -> np.ndarray:`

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


============================== PACKET C-0059 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0059 (tier C) - root bitnet.encoders:Legacy6Encoder.id
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Legacy6Encoder.id -> Legacy6Encoder.identities [i] -> Legacy6Encoder.dim [i] -> Legacy6Encoder.feature_order_hash [i] -> Legacy6Encoder.encode [i] -> Canonical38Encoder.id [i] -> Canonical38Encoder.identities [i] -> Canonical38Encoder.feature_order_hash [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.encoders:Legacy6Encoder.encode  (src/bitnet/encoders.py:52-62)
   52|     def encode(self, features: Mapping[str, object]) -> EncodedTensor:
   53|         data: List[float] = []
   54|         for k in self._keys:
   55|             if k not in features:
   56|                 raise KeyError(k)
   57|             raw = features[k]
   58|             if k == "double_sweep":
   59|                 data.append(_require_finite(k, float(raw)))
   60|             else:
   61|                 data.append(_require_finite(k, float(raw)))  # type: ignore[arg-type]
   62|         return EncodedTensor(data=data, dim=len(data), feature_order_hash="")
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.encoders:_require_finite  src/bitnet/encoders.py:24  `def _require_finite(name: str, value: float) -> float:`
TRIVIAL (omitted, <= 4 lines): Legacy6Encoder.id, Legacy6Encoder.identities, Legacy6Encoder.dim, Legacy6Encoder.feature_order_hash, Canonical38Encoder.id, Canonical38Encoder.identities, Canonical38Encoder.feature_order_hash

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
bitnet.runtime_types.EncodedTensor, bitnet.runtime_types.FeatureIdentity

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

