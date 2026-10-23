
============================== PACKET C-0045 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0045 (tier C) - root bitnet.bitnet_inference:bitnet_score
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_inference] (authority: src/bitnet/bitnet_inference.py module docstring; bitnet-gate.md)
  - Supports two JSON schemas: legacy model.json (layer1_w/layer2_w/out_w) and the export envelope; bitnet_score maps a feature dict to a confidence in [0,1]; BitNetModel.predict takes the (24,) vector.
  [bitnet.bitnet_registry] (authority: src/bitnet/bitnet_registry.py module docstring)
  - Version-registry governance: Exists != Selected != Enabled. Catalog models/bitnet/bitnet_registry.json; Exists = entry with a model_file that resolves; Selected = zero or one entry with active true.
  [bitnet.composition] (authority: src/bitnet/composition.py, adapters.py, backbones.py, encoders.py, heads.py docstrings; bitnet-gate.md (Spec v1.2.1))
  - IBitNetModel composition root: Encoder -> Backbone -> Heads -> Adapter; pure inference after load; does NOT enable CRT use_bitnet. Adapters expose a consumer-facing Prediction only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): bitnet_score -> get_default_composition -> _resolve_default_model_path -> resolve_composition_model_path -> BitNetRegistry.__init__ -> BitNetRegistry.resolve_composition_model_path [i] -> BitNetRegistry.selected_entry -> BitNetRegistry.selected_version
- Called from: bitnet.bitnet_registry:BitNetRegistry.assert_serve_allowed, bitnet.bitnet_registry:BitNetRegistry.dual_schema_report, bitnet.bitnet_registry:assert_serve_allowed, config_layer.crt_engine_v2:UltronRiskEngine.approve, config_layer.crt_engine_v2:UltronRiskEngine.approve_with_soft_conf
KNOWN (already recorded - do NOT re-report these):
- F-055: Enabling the EXISTING BitNet gate does NOT improve the CRT spine — book expectancy degrades or is inert; enablement stays unjustified (§6.5)
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_inference:bitnet_score  (src/bitnet/bitnet_inference.py:325-339)
  325| def bitnet_score(features: dict) -> float:
  326|     """
  327|     Input:  CRT features dict (canonical keys only)
  328|     Output: confidence score [0, 1]
  329| 
  330|     CONTRACT-A façade (Spec v1.2.1):
  331|       ≡ BitNetComposition.predict(features).confidence
  332|       recipe: enc_legacy6 + bb_legacy_mlp + conf head + ad_crt_gate
  333| 
  334|     Uses hard key access — CRASH on missing (production behavior).
  335|     Applies CRT serve aliases (FM-027/028 → legacy keys) when present.
  336|     """
  337|     from bitnet.composition import get_default_composition
  338| 
  339|     return float(get_default_composition().predict(features).confidence)

### bitnet.composition:get_default_composition  (src/bitnet/composition.py:329-342)
  329| def get_default_composition(model_path: str = "model.json") -> BitNetComposition:
  330|     """Lazy CRT façade composition.
  331| 
  332|     Path resolution (P1 BitNet registry governance 2026-07-22):
  333|       1. Explicit non-default ``model_path`` argument wins.
  334|       2. Else ``models/bitnet/bitnet_registry.json`` composition_default / selection.
  335|       3. Else historical ``model.json``.
  336|     """
  337|     global _default_composition, _default_composition_path
  338|     resolved = _resolve_default_model_path(model_path)
  339|     if _default_composition is None or _default_composition_path != resolved:
  340|         _default_composition = load_legacy_composition(resolved)
  341|         _default_composition_path = resolved
  342|     return _default_composition

### bitnet.composition:_resolve_default_model_path  (src/bitnet/composition.py:312-326)
  312| def _resolve_default_model_path(explicit: Optional[str] = None) -> str:
  313|     """Prefer explicit path; else BitNet registry composition_default / selection."""
  314|     if explicit is not None and explicit != "model.json":
  315|         return explicit
  316|     try:
  317|         from bitnet.bitnet_registry import resolve_composition_model_path
  318|         return resolve_composition_model_path()
  319|     except Exception as exc:
  320|         # Registry absent or unreadable: keep historical default (model.json)
  321|         logger = __import__("logging").getLogger(__name__)
  322|         logger.debug(
  323|             "get_default_composition: registry resolve failed (%s); using %r",
  324|             exc, explicit or "model.json",
  325|         )
  326|         return explicit or "model.json"

### bitnet.bitnet_registry:BitNetRegistry.__init__  (src/bitnet/bitnet_registry.py:70-76)
   70|     def __init__(self, registry_path: Path | str | None = None):
   71|         self.registry_path = Path(registry_path or DEFAULT_REGISTRY_PATH)
   72|         if not self.registry_path.is_absolute():
   73|             self.registry_path = (_REPO_ROOT / self.registry_path).resolve()
   74|         self._raw: Dict[str, Any] = {}
   75|         self._entries: Dict[str, BitNetRegistryEntry] = {}
   76|         self._governance: Dict[str, Any] = {}

### bitnet.bitnet_registry:BitNetRegistry.resolve_composition_model_path  (src/bitnet/bitnet_registry.py:170-193)
  170|     def resolve_composition_model_path(self) -> str:
  171|         """Path for bitnet_score / get_default_composition.
  172| 
  173|         Prefer active selection when present; else composition_default.
  174|         """
  175|         selected = self.selected_entry()
  176|         if selected is not None:
  177|             if not selected.exists():
  178|                 raise BitNetRegistryError(
  179|                     f"Selected BitNet version {selected.version!r} artifact missing: "
  180|                     f"{selected.artifact_path}"
  181|                 )
  182|             return str(selected.model_file).replace("\\", "/")
  183| 
  184|         default = self.composition_default_entry()
  185|         if default is None:
  186|             raise BitNetRegistryError(
  187|                 "No BitNet selection and no composition_default_version in registry"
  188|             )
  189|         if not default.exists():
  190|             raise BitNetRegistryError(
  191|                 f"Composition-default BitNet artifact missing: {default.artifact_path}"
  192|             )
  193|         return str(default.model_file).replace("\\", "/")
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.composition:load_legacy_composition  src/bitnet/composition.py:121  `def load_legacy_composition(model_path: str = "model.json") -> BitNetComposition:`  - CONTRACT-A recipe:
- bitnet.bitnet_registry:BitNetRegistry.composition_default_entry  src/bitnet/bitnet_registry.py:160  `def composition_default_entry(self) -> Optional[BitNetRegistryEntry]:`
TRIVIAL (omitted, <= 4 lines): resolve_composition_model_path, BitNetRegistry.selected_entry, BitNetRegistry.selected_version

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


============================== PACKET C-0046 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0046 (tier C) - root bitnet.bitnet_registry:BitNetRegistryEntry.artifact_path
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_registry] (authority: src/bitnet/bitnet_registry.py module docstring)
  - Version-registry governance: Exists != Selected != Enabled. Catalog models/bitnet/bitnet_registry.json; Exists = entry with a model_file that resolves; Selected = zero or one entry with active true.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetRegistryEntry.artifact_path -> BitNetRegistryEntry.exists [i] -> BitNetRegistry.load [i] -> BitNetRegistry.load_default [i] -> BitNetRegistry.governance [i] -> BitNetRegistry.versions [i] -> BitNetRegistry.get [i] -> BitNetRegistry.dual_schema_report [i]
- Called from: tools.tv_forensic.annotate:font, tools.tv_forensic.annotate_engine_events:load_font, tools.tv_forensic.annotate_shot05:font, tools.tv_forensic.annotate_shot06:font
KNOWN (already recorded - do NOT re-report these):
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_registry:BitNetRegistry.load  (src/bitnet/bitnet_registry.py:78-130)
   78|     def load(self) -> "BitNetRegistry":
   79|         if not self.registry_path.is_file():
   80|             raise BitNetRegistryError(
   81|                 f"BitNet registry not found: {self.registry_path}"
   82|             )
   83|         try:
   84|             data = json.loads(self.registry_path.read_text(encoding="utf-8"))
   85|         except Exception as exc:
   86|             raise BitNetRegistryError(
   87|                 f"BitNet registry unreadable: {self.registry_path}: {exc}"
   88|             ) from exc
   89|         if not isinstance(data, dict):
   90|             raise BitNetRegistryError("BitNet registry must be a JSON object")
   91| 
   92|         self._raw = data
   93|         gov = data.get("_governance")
   94|         self._governance = gov if isinstance(gov, dict) else {}
   95| 
   96|         entries: Dict[str, BitNetRegistryEntry] = {}
   97|         for key, val in data.items():
   98|             if key.startswith("_") or not isinstance(val, dict):
   99|                 continue
  100|             if "model_file" not in val and "version" not in val:
  101|                 continue
  102|             ver = str(val.get("version") or key)
  103|             entries[ver] = BitNetRegistryEntry(
  104|                 version=ver,
  105|                 model_file=str(val.get("model_file") or ""),
  106|                 schema=val.get("schema"),
  107|                 feature_schema_dim=(
  108|                     int(val["feature_schema_dim"])
  109|                     if val.get("feature_schema_dim") is not None
  110|                     else None
  111|                 ),
  112|                 feature_order=(
  113|                     list(val["feature_order"])
  114|                     if isinstance(val.get("feature_order"), list)
  115|                     else None
  116|                 ),
  117|                 active=bool(val.get("active", False)),
  118|                 role=val.get("role"),
  119|                 raw=dict(val),
  120|             )
  121|         self._entries = entries
  122| 
  123|         # Exactly zero or one active
  124|         actives = [e.version for e in entries.values() if e.active]
  125|         if len(actives) > 1:
  126|             raise BitNetRegistryError(
  127|                 f"BitNet registry has multiple active entries {actives}; "
  128|                 f"exactly zero or one allowed (Exists≠Selected≠Enabled)."
  129|             )
  130|         return self

### bitnet.bitnet_registry:BitNetRegistry.dual_schema_report  (src/bitnet/bitnet_registry.py:195-218)
  195|     def dual_schema_report(self) -> Dict[str, Any]:
  196|         dims = {
  197|             e.version: {
  198|                 "schema": e.schema,
  199|                 "feature_schema_dim": e.feature_schema_dim,
  200|                 "role": e.role,
  201|                 "active": e.active,
  202|                 "exists": e.exists(),
  203|             }
  204|             for e in self._entries.values()
  205|         }
  206|         distinct_dims = {
  207|             e.feature_schema_dim
  208|             for e in self._entries.values()
  209|             if e.feature_schema_dim is not None
  210|         }
  211|         return {
  212|             "entries": dims,
  213|             "distinct_feature_schema_dims": sorted(d for d in distinct_dims if d is not None),
  214|             "fork_present": len(distinct_dims) > 1,
  215|             "governance_note": self._governance.get("dual_schema_fork"),
  216|             "selected": self.selected_version(),
  217|             "composition_default": self.composition_default_version(),
  218|         }
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.bitnet_registry:BitNetRegistry.selected_version  src/bitnet/bitnet_registry.py:146  `def selected_version(self) -> Optional[str]:`
- bitnet.bitnet_registry:BitNetRegistry.composition_default_version  src/bitnet/bitnet_registry.py:156  `def composition_default_version(self) -> Optional[str]:`
TRIVIAL (omitted, <= 4 lines): BitNetRegistryEntry.artifact_path, BitNetRegistryEntry.exists, BitNetRegistry.load_default, BitNetRegistry.governance, BitNetRegistry.versions, BitNetRegistry.get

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


============================== PACKET C-0047 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0047 (tier C) - root bitnet.bitnet_inference:bitnet_score
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_registry] (authority: src/bitnet/bitnet_registry.py module docstring)
  - Version-registry governance: Exists != Selected != Enabled. Catalog models/bitnet/bitnet_registry.json; Exists = entry with a model_file that resolves; Selected = zero or one entry with active true.
  [bitnet.composition] (authority: src/bitnet/composition.py, adapters.py, backbones.py, encoders.py, heads.py docstrings; bitnet-gate.md (Spec v1.2.1))
  - IBitNetModel composition root: Encoder -> Backbone -> Heads -> Adapter; pure inference after load; does NOT enable CRT use_bitnet. Adapters expose a consumer-facing Prediction only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetRegistry.composition_default_entry -> BitNetRegistry.composition_default_version -> load_legacy_composition [i] -> Legacy6Encoder.__init__ -> LegacyMLPBackbone.__init__ -> _sha256_file -> BitNetComposition.__init__ -> ConfidenceSigmoidHead.from_legacy_out [i]
- Called from: bitnet.bitnet_registry:BitNetRegistry.dual_schema_report, bitnet.bitnet_registry:BitNetRegistry.resolve_composition_model_path, bitnet.composition:get_default_composition, bitnet.composition:load_bitlinear_composition
KNOWN (already recorded - do NOT re-report these):
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_registry:BitNetRegistry.composition_default_entry  (src/bitnet/bitnet_registry.py:160-168)
  160|     def composition_default_entry(self) -> Optional[BitNetRegistryEntry]:
  161|         ver = self.composition_default_version()
  162|         if not ver:
  163|             # Fall back: entry with role composition_default
  164|             for e in self._entries.values():
  165|                 if e.role == "composition_default":
  166|                     return e
  167|             return None
  168|         return self._entries.get(ver)

### bitnet.composition:load_legacy_composition  (src/bitnet/composition.py:121-168)
  121| def load_legacy_composition(model_path: str = "model.json") -> BitNetComposition:
  122|     """
  123|     CONTRACT-A recipe:
  124|       enc_legacy6_v1 + bb_legacy_mlp_6_16_8_v1
  125|       + hd_confidence_sigmoid_v1 + ad_crt_gate_v1
  126| 
  127|     Forward math matches BitNetModel.forward (dense float legacy).
  128|     """
  129|     if not os.path.exists(model_path):
  130|         raise FileNotFoundError(
  131|             f"load_legacy_composition: model file not found: {model_path!r}"
  132|         )
  133|     with open(model_path, "r", encoding="utf-8") as f:
  134|         model = json.load(f)
  135| 
  136|     encoder = Legacy6Encoder()
  137|     backbone = LegacyMLPBackbone(model)
  138|     heads = ConfidenceSigmoidHead.from_legacy_out(model)
  139|     adapter = CrtGateAdapter(
  140|         schema_version=str(model.get("schema") or model.get("schema_version") or "legacy_6input"),
  141|         feature_dim=encoder.dim(),
  142|         feature_order_hash="",
  143|         encoder_id=encoder.id(),
  144|         backbone_id=backbone.id(),
  145|         heads_id=heads.id(),
  146|     )
  147|     names = list(model.get("feature_order") or LEGACY6_KEYS)
  148|     meta = ModelMetadata(
  149|         schema_version=str(model.get("schema") or "legacy_6input"),
  150|         feature_dim=len(names),
  151|         feature_names=names,
  152|         feature_order_hash="",
  153|         encoder_id=ENC_LEGACY6_ID,
  154|         backbone_id=BB_LEGACY_MLP_ID,
  155|         heads_id=HD_CONFIDENCE_ID,
  156|         adapter_id=AD_CRT_GATE_ID,
  157|         defaults_profile="",
  158|         artifact_sha256=_sha256_file(model_path),
  159|         raw={"model_path": model_path},
  160|     )
  161|     return BitNetComposition(
  162|         encoder,
  163|         backbone,
  164|         heads,
  165|         adapter,
  166|         metadata=meta,
  167|         apply_crt_aliases=True,
  168|     )

### bitnet.backbones:LegacyMLPBackbone.__init__  (src/bitnet/backbones.py:28-34)
   28|     def __init__(self, model: Dict[str, Any]):
   29|         self._w1 = model["layer1_w"]
   30|         self._b1 = model["layer1_b"]
   31|         self._w2 = model["layer2_w"]
   32|         self._b2 = model["layer2_b"]
   33|         # latent dim = len of layer2 output
   34|         self._latent_dim = len(self._w2)

### bitnet.composition:_sha256_file  (src/bitnet/composition.py:113-118)
  113| def _sha256_file(path: str) -> str:
  114|     h = hashlib.sha256()
  115|     with open(path, "rb") as f:
  116|         for chunk in iter(lambda: f.read(65536), b""):
  117|             h.update(chunk)
  118|     return h.hexdigest()

### bitnet.composition:BitNetComposition.__init__  (src/bitnet/composition.py:71-86)
   71|     def __init__(
   72|         self,
   73|         encoder: SupportsEncode,
   74|         backbone: SupportsBackbone,
   75|         heads: SupportsHeads,
   76|         adapter: SupportsAdapter,
   77|         *,
   78|         metadata: ModelMetadata,
   79|         apply_crt_aliases: bool = False,
   80|     ):
   81|         self._encoder = encoder
   82|         self._backbone = backbone
   83|         self._heads = heads
   84|         self._adapter = adapter
   85|         self._metadata = metadata
   86|         self._apply_crt_aliases = apply_crt_aliases
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.adapters:CrtGateAdapter.__init__  src/bitnet/adapters.py:19  `def __init__(`
TRIVIAL (omitted, <= 4 lines): BitNetRegistry.composition_default_version, Legacy6Encoder.__init__, ConfidenceSigmoidHead.from_legacy_out

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.dim[4], ?.id[15], ?.sha256[2], bitnet.runtime_types.ModelMetadata, cls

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


============================== PACKET C-0048 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0048 (tier C) - root bitnet.bitnet_registry:assert_serve_allowed
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_registry] (authority: src/bitnet/bitnet_registry.py module docstring)
  - Version-registry governance: Exists != Selected != Enabled. Catalog models/bitnet/bitnet_registry.json; Exists = entry with a model_file that resolves; Selected = zero or one entry with active true.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_serve_allowed -> BitNetRegistry.assert_serve_allowed [i]
- Called from: config_layer.crt_engine_v2:UltronRiskEngine.approve_with_soft_conf
KNOWN (already recorded - do NOT re-report these):
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_registry:BitNetRegistry.assert_serve_allowed  (src/bitnet/bitnet_registry.py:220-243)
  220|     def assert_serve_allowed(self, *, use_bitnet: bool) -> None:
  221|         """Fail-closed gate when CRT enables BitNet.
  222| 
  223|         * use_bitnet=false → no-op (inert spine path).
  224|         * use_bitnet=true → requires exactly one active selection whose artifact exists,
  225|           when governance.require_selection_when_enabled is true (default).
  226|         """
  227|         if not use_bitnet:
  228|             return
  229|         require = bool(self._governance.get("require_selection_when_enabled", True))
  230|         selected = self.selected_entry()
  231|         if require and selected is None:
  232|             raise BitNetRegistryError(
  233|                 "crt_engine.use_bitnet=true but no active selection in "
  234|                 f"{self.registry_path}. Set exactly one registry entry "
  235|                 f"'active': true before enabling (Exists≠Selected≠Enabled)."
  236|             )
  237|         if selected is not None and not selected.exists():
  238|             raise BitNetRegistryError(
  239|                 f"Selected BitNet version {selected.version!r} artifact missing: "
  240|                 f"{selected.artifact_path}"
  241|             )
  242|         # Composition path must still resolve
  243|         self.resolve_composition_model_path()
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.bitnet_registry:BitNetRegistry.__init__  src/bitnet/bitnet_registry.py:70  `def __init__(self, registry_path: Path | str | None = None):`
- bitnet.bitnet_registry:BitNetRegistry.selected_entry  src/bitnet/bitnet_registry.py:152  `def selected_entry(self) -> Optional[BitNetRegistryEntry]:`
- bitnet.bitnet_registry:BitNetRegistry.resolve_composition_model_path  src/bitnet/bitnet_registry.py:170  `def resolve_composition_model_path(self) -> str:`  - Path for bitnet_score / get_default_composition.
TRIVIAL (omitted, <= 4 lines): assert_serve_allowed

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


============================== PACKET C-0049 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0049 (tier C) - root bitnet.bitnet_runner:BitNetRunner.__init__
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.bitnet_runner] (authority: src/bitnet/bitnet_runner.py module docstring)
  - Fail-closed contract: NO silent slicing. Runtime feature count must equal model.input_dim, OR the model must be schema legacy_6input whose declared feature_order is a subset of CANONICAL_FEATURES (legacy bridge by NAME).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetRunner.__init__ -> _debug_from -> BitNetRunner._load_thresholds -> BitNetRunner.predict [i] -> BitNetRunner._threshold_for
- Called from: runtime.backtest_bitnet:run_backtest

CODE (only these functions are under review; STUBS are context only)
### bitnet.bitnet_runner:BitNetRunner.__init__  (src/bitnet/bitnet_runner.py:49-115)
   49|     def __init__(
   50|         self,
   51|         model_path: str = "model_export_format.json",
   52|         *,
   53|         instrument: str = "UNKNOWN",
   54|         config: dict | None = None,
   55|     ):
   56|         self.model = BitNetModel(model_path)
   57|         self.expected_input_dim = self.model.input_dim
   58| 
   59|         # Adaptive threshold context — kw-only so existing callers
   60|         # (BitNetRunner(model_path)) keep working unchanged.
   61|         self._instrument = instrument
   62|         if config is None:
   63|             from config_layer.production_config import get_prod_section
   64|             try:
   65|                 config = get_prod_section("bitnet")
   66|             except Exception as exc:
   67|                 raise ConfigKeyMissingError(
   68|                     ["bitnet"], section="<root>", consumer="BitNetRunner",
   69|                 ) from exc
   70|         self._config = config
   71|         self._debug = _debug_from(self._config)
   72|         self._thresholds = self._load_thresholds()
   73| 
   74|         # Legacy bridge: legacy_6input models declare their own feature_order
   75|         # (a strict 6-name subset of CANONICAL_FEATURES). We pluck by NAME — never
   76|         # by prefix slice — so feature reordering can never silently corrupt input.
   77|         self._legacy_feature_subset: list = []
   78|         if self.model.schema_version == "legacy_6input":
   79|             decl = list(self.model.feature_names or [])
   80|             canonical_set = set(CANONICAL_FEATURES)
   81|             unknown = [n for n in decl if n not in canonical_set]
   82|             if not decl or unknown:
   83|                 emit_integrity_event(
   84|                     "BITNET_LEGACY_FEATURE_SUBSET_INVALID",
   85|                     "CRITICAL",
   86|                     "bitnet.runner",
   87|                     {
   88|                         "model_path":         model_path,
   89|                         "declared":           decl,
   90|                         "unknown_features":   unknown,
   91|                     },
   92|                 )
   93|                 raise RuntimeError(
   94|                     "BitNet legacy_6input model declares features not present in "
   95|                     f"CANONICAL_FEATURES: {unknown!r}. Refusing to load."
   96|                 )
   97|             self._legacy_feature_subset = decl
   98|             emit_integrity_event(
   99|                 "BITNET_LEGACY_FEATURE_SUBSET",
  100|                 "WARNING",
  101|                 "bitnet.runner",
  102|                 {
  103|                     "model_path":      model_path,
  104|                     "feature_order":   decl,
  105|                     "schema":          self.model.schema_version,
  106|                 },
  107|             )
  108| 
  109|         logger.info(
  110|             "BitNetRunner initialized: schema=%s feature_dim=%d hash=%s instrument=%s",
  111|             self.model.schema_version,
  112|             self.expected_input_dim,
  113|             self.model.feature_order_hash or "<none>",
  114|             self._instrument,
  115|         )

### bitnet.bitnet_runner:BitNetRunner._load_thresholds  (src/bitnet/bitnet_runner.py:117-139)
  117|     def _load_thresholds(self) -> dict:
  118|         """Load per-instrument per-regime thresholds from bitnet_thresholds.json.
  119|         Falls back to hardcoded 0.5 per instrument if file absent or parse fails."""
  120|         path = Path(require(
  121|             self._config, "bitnet_thresholds_path",
  122|             section_name="bitnet", consumer="BitNetRunner",
  123|         ))
  124|         if not path.exists():
  125|             return {}
  126|         try:
  127|             return json.loads(path.read_text(encoding="utf-8"))
  128|         except Exception as exc:
  129|             emit_integrity_event(
  130|                 "BITNET_THRESHOLD_LOAD_FAILED",
  131|                 "WARNING",
  132|                 "bitnet.runner",
  133|                 {
  134|                     "path":     str(path),
  135|                     "error":    str(exc),
  136|                     "fallback": "hardcoded 0.5 for all instruments",
  137|                 },
  138|             )
  139|             return {}

### bitnet.bitnet_runner:BitNetRunner.predict  (src/bitnet/bitnet_runner.py:163-240)
  163|     def predict(self, features: dict) -> dict:
  164|         """
  165|         Run BitNet prediction on canonical feature dict.
  166| 
  167|         Parameters
  168|         ----------
  169|         features : dict
  170|             Full canonical feature dict (all CANONICAL_FEATURES present).
  171| 
  172|         Returns
  173|         -------
  174|         dict
  175|             { score: float, decision: str, error: Optional[str] }
  176|         """
  177|         try:
  178|             # ── 1. Build input vector (fail-closed: never silent-slice). ──
  179|             if self._legacy_feature_subset:
  180|                 # Legacy bridge: pluck the declared 6 feature names by key.
  181|                 ordered_values = [features[k] for k in self._legacy_feature_subset]
  182|             else:
  183|                 ordered_values = [features[k] for k in CANONICAL_FEATURES]
  184| 
  185|             # ── 2. Dimension enforcement (NEVER silent). ──
  186|             if len(ordered_values) != self.expected_input_dim:
  187|                 emit_integrity_event(
  188|                     "BITNET_DIM_MISMATCH",
  189|                     "CRITICAL",
  190|                     "bitnet.runner",
  191|                     {
  192|                         "runtime_features":        len(ordered_values),
  193|                         "model_input_dim":         self.expected_input_dim,
  194|                         "model_schema_version":    self.model.schema_version,
  195|                         "model_feature_order_hash": self.model.feature_order_hash,
  196|                     },
  197|                 )
  198|                 raise RuntimeError(
  199|                     f"BitNet feature dimension mismatch: runtime={len(ordered_values)} "
  200|                     f"model={self.expected_input_dim} — refusing to truncate. "
  201|                     f"Re-export model with schema_version="
  202|                     f"{CANONICAL_MODEL_SCHEMA_VERSION}."
  203|                 )
  204| 
  205|             input_vector = np.array(ordered_values, dtype=np.float32)
  206| 
  207|             # ── 3. Inference. ──
  208|             score = self.model.predict(input_vector)
  209| 
  210|             # ── 4. Per-instrument per-regime threshold (adaptive). ──
  211|             # `_regime` is metadata (underscore-prefixed) and is stripped before
  212|             # the feature vector is assembled — it is never in CANONICAL_FEATURES.
  213|             regime    = features.get("_regime", "UNKNOWN")
  214|             threshold = self._threshold_for(regime)
  215|             decision  = "ACCEPT" if score > threshold else "REJECT"
  216| 
  217|             return {
  218|                 "score":    float(score),
  219|                 "decision": decision,
  220|                 "error":    None,
  221|             }
  222| 
  223|         except Exception as e:
  224|             error_msg = str(e)
  225|             logger.error("BitNet prediction failed: %s", error_msg)
  226| 
  227|             if self._debug:
  228|                 # Debug mode: accept on failure to test pipeline
  229|                 return {
  230|                     "score":    0.5,
  231|                     "decision": "ACCEPT",
  232|                     "error":    error_msg,
  233|                 }
  234|             else:
  235|                 # Production mode: safe default reject
  236|                 return {
  237|                     "score":    0.0,
  238|                     "decision": "REJECT",
  239|                     "error":    error_msg,
  240|                 }

### bitnet.bitnet_runner:BitNetRunner._threshold_for  (src/bitnet/bitnet_runner.py:141-161)
  141|     def _threshold_for(self, regime: str = "UNKNOWN") -> float:
  142|         """Per-instrument per-regime threshold with fallback chain:
  143|         instrument+regime → instrument+DEFAULT → __default__ → 0.5."""
  144|         inst_block = (
  145|             self._thresholds[self._instrument]
  146|             if self._instrument in self._thresholds else {}
  147|         )
  148|         if isinstance(inst_block, dict):
  149|             val = inst_block.get((regime or "UNKNOWN").upper())
  150|             if val is not None:
  151|                 return float(val)
  152|             val = inst_block.get("DEFAULT")
  153|             if val is not None:
  154|                 return float(val)
  155|         val = self._thresholds.get("__default__")
  156|         if val is not None:
  157|             return float(val)
  158|         return float(require(
  159|             self._config, "default_threshold",
  160|             section_name="bitnet", consumer="BitNetRunner",
  161|         ))
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.bitnet_inference:BitNetModel.__init__  src/bitnet/bitnet_inference.py:89  `def __init__(self, model_path: str = "model.json"):`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _debug_from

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


============================== PACKET C-0052 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0052 (tier C) - root bitnet.composition:BitNetComposition.predict
- Intended behaviour (spec):
  [bitnet] (authority: docs/topics/bitnet-gate.md; docs/governance/bitnet_lineage_audit.md (AUDITED); CLAUDE.md F-004, F-055)
  - BitNet is a small neural scorer; when use_bitnet is true it is a hard-reject gate (score < bitnet_main_threshold, default 0.55 -> LOW_SCORE). On active config use_bitnet is false, so the gate is INERT. It is not a fusion engine and not TradeNet.
  - Enabling the existing gate does not improve the spine (F-055); it is a state-machine-perturbing veto. No authority without measured delta-G001 (CLAUDE.md 6.5).
  [bitnet.composition] (authority: src/bitnet/composition.py, adapters.py, backbones.py, encoders.py, heads.py docstrings; bitnet-gate.md (Spec v1.2.1))
  - IBitNetModel composition root: Encoder -> Backbone -> Heads -> Adapter; pure inference after load; does NOT enable CRT use_bitnet. Adapters expose a consumer-facing Prediction only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetComposition.predict -> apply_crt_serve_aliases
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### bitnet.composition:BitNetComposition.predict  (src/bitnet/composition.py:103-110)
  103|     def predict(self, features: Mapping[str, object]) -> Prediction:
  104|         feats: Mapping[str, object] = features
  105|         if self._apply_crt_aliases:
  106|             feats = apply_crt_serve_aliases(features)
  107|         encoded = self._encoder.encode(feats)
  108|         latent = self._backbone.forward(encoded)
  109|         head_out = self._heads.forward(latent)
  110|         return self._adapter.adapt(head_out, context=dict(feats))

### bitnet.encoders:apply_crt_serve_aliases  (src/bitnet/encoders.py:145-169)
  145| def apply_crt_serve_aliases(features: Mapping[str, object]) -> Dict[str, object]:
  146|     """Map CRT cache FM-027/028/070 (+ atr_abs) into legacy bitnet_score keys.
  147| 
  148|     Pure dict transform for Adapter / CRT call-site documentation.
  149|     Does not invent missing keys; only renames when source present.
  150| 
  151|     The fourth rename (FM-070) was missing until 2026-09-23: the CRT call site
  152|     (``crt_engine_v2.py``) emits the bars-since-sweep quantity under the key
  153|     ``candles_since_retest_state``, but ``LEGACY6_KEYS`` (defaults.py) requires
  154|     ``candles_since_sweep`` — the same name the live 48-dim canonical vector uses
  155|     for this slot since the v6.0 rename (F-107). Without this line, every
  156|     ``use_bitnet=true`` serve call raised ``KeyError: 'candles_since_sweep'`` in
  157|     ``Legacy6Encoder.encode`` (dormant defect — the active config carries
  158|     ``use_bitnet: false``, so this path is never exercised in production today).
  159|     """
  160|     out: Dict[str, object] = dict(features)
  161|     if "displacement_retrace" in features and "retest_depth" not in out:
  162|         out["retest_depth"] = features["displacement_retrace"]
  163|     if "displacement_atr_ratio" in features and "disp_strength" not in out:
  164|         out["disp_strength"] = features["displacement_atr_ratio"]
  165|     if "atr_abs" in features and "atr" not in out:
  166|         out["atr"] = features["atr_abs"]
  167|     if "candles_since_retest_state" in features and "candles_since_sweep" not in out:
  168|         out["candles_since_sweep"] = features["candles_since_retest_state"]
  169|     return out

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.adapt[4], ?.forward[7]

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

