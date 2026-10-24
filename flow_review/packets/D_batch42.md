EPIC-86 TIER D batch 42 (wave D1): 3 flows, ~1448 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0418 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0418 (tier D) - root scripts.research.crt_state_confusion_matrix:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _injection_maps_for_mode -> build_resolver_timeline [i] -> compute_enriched_frame -> _resolver_for_timeline -> build_confusion [i] -> _pct -> write_markdown [i] -> write_json_artifact [i]
- Called from: scripts.research.crt_state_confusion_matrix:main, scripts.research.crt_state_confusion_matrix:run_once, scripts.research.visual_state_score:_confusion_shim
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_state_confusion_matrix:_injection_maps_for_mode  (scripts/research/crt_state_confusion_matrix.py:647-656)
  647| def _injection_maps_for_mode(
  648|     mode: str,
  649|     engine_reset_by_idx: dict[int, str],
  650|     engine_state_to_by_idx: dict[int, str],
  651| ) -> tuple[Optional[dict[int, str]], Optional[dict[int, str]]]:
  652|     if mode not in INJECTION_MODES:
  653|         raise ValueError(f"Unknown injection mode {mode!r}; expected one of {INJECTION_MODES}")
  654|     reset_map = engine_reset_by_idx if mode in ("reset", "full") else None
  655|     state_to_map = engine_state_to_by_idx if mode in ("state_to", "full") else None
  656|     return reset_map, state_to_map

### scripts.research.crt_state_confusion_matrix:build_resolver_timeline  (scripts/research/crt_state_confusion_matrix.py:363-593)
  363| def build_resolver_timeline(
  364|     ohlcv_path: Path,
  365|     config_path: Optional[Path] = None,
  366|     *,
  367|     htf_mode: str = "engine",
  368|     instrument: str = "XAUUSD",
  369|     candles_per_htf: Optional[int] = None,
  370|     engine_reset_by_idx: Optional[dict[int, str]] = None,
  371|     engine_state_to_by_idx: Optional[dict[int, str]] = None,
  372|     enriched: Optional[Any] = None,
  373|     fp_cfg: Optional[dict] = None,
  374| ) -> tuple[list[str], list[int], dict[str, Any]]:
  375|     """Run FeaturePipeline + CRTStateResolver; return (states, source_indices, meta).
  376| 
  377|     FeaturePipeline.finalize() drops warmup rows, so returned states are shorter
  378|     than raw OHLCV. ``source_indices`` maps each resolver bar → original candle index.
  379| 
  380|     htf_mode:
  381|       * ``engine`` (default) — phase-lock HTF ids to engine HTFBuilder timeline
  382|         built over the full raw OHLCV length (fixes warmup-drop phase drift).
  383|       * ``internal`` — resolver's own bar counter from the enriched slice only.
  384| 
  385|     engine_reset_by_idx:
  386|       Optional map raw candle_index → RESET reason from a CRT engine
  387|       events.jsonl. When provided, bars that the engine reset are passed as
  388|       ``engine_reset=True`` so active_range rebuilds on the same freeze bars
  389|       (B1b range-rebuild edge parity). Research shadow only.
  390| 
  391|     engine_state_to_by_idx:
  392|       Optional map raw candle_index → STATE_TRANSITION state_to (B1e EXP
  393|       entry/exit inject for residual DISP→EXP + FP over-hold).
  394| 
  395|     enriched:
  396|       Optional pre-computed FeaturePipeline output (must retain ``_src_idx``).
  397|       PARITY SWEEP PERFORMANCE SEAM (F-069 program): the enriched frame is
  398|       invariant across CRTStateResolver-config candidates — only ``config_path``
  399|       changes between sweep iterations, never the feature vector. Passing a
  400|       cached frame skips the FeaturePipeline re-run (~half the per-candidate
  401|       cost). Caller is responsible for invalidating the cache if ``fp_cfg``
  402|       changes (this function does not fingerprint it).
  403| 
  404|     fp_cfg:
  405|       Optional FeaturePipeline config-section overlay (full section copy with
  406|       a delta applied — ``FeaturePipeline._require_fp_cfg`` is strict on all
  407|       37 ``_FP_CFG_KEYS``; a partial dict raises). Ignored when ``enriched``
  408|       is supplied. ``None`` loads the active production section (unchanged
  409|       default behaviour).
  410|     """
  411|     import pandas as pd
  412|     from features.feature_pipeline import FeaturePipeline
  413|     from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
  414|     from features.feature_schema import CANONICAL_FEATURES
  415| 
  416|     import numpy as np
  417| 
  418|     # Raw OHLC is always loaded (cheap: a CSV read, not the FeaturePipeline
  419|     # compute). Needed for the warmup-range HTF seed step below regardless of
  420|     # whether `enriched` is cached, because seeding replays raw bars that
  421|     # FeaturePipeline.finalize() drops (they never appear in `enriched`).
  422|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  423|     df = _corpus_load(ohlcv_path, sequence_check=False).frame()
  424|     rename = {c: c.lower() for c in df.columns if c.lower() in
  425|               {"open", "high", "low", "close", "volume", "timestamp", "time"}}
  426|     df = df.rename(columns=rename)
  427| 
  428|     n_raw = len(df)
  429|     if enriched is not None:
  430|         if "_src_idx" not in enriched.columns:
  431|             raise RuntimeError(
  432|                 "Cached `enriched` frame is missing `_src_idx`; cannot phase-lock "
  433|                 "HTF to engine. Pass the frame returned by an earlier "
  434|                 "compute_enriched_frame() call, not a raw FeaturePipeline().run()."
  435|             )
  436|     else:
  437|         enriched = compute_enriched_frame(ohlcv_path, fp_cfg=fp_cfg, _df=df)
  438|     source_indices = [int(v) for v in enriched["_src_idx"].tolist()]
  439| 
  440|     thr_defaults = {"rsi_overbought": 70.0, "rsi_oversold": 30.0}
  441|     resolver = _resolver_for_timeline(config_path, instrument)
  442|     # CH-resolution-site: turn the (default-OFF, decision-neutral) RC-003 capture on
  443|     # so every bar carries WHICH branch produced its state. F-069 classified the
  444|     # residual by mismatch CELL only, which cannot separate a TTL expiry from a
  445|     # dwell hold from predicate exhaustion. Observation only — the recorder does not
  446|     # influence control flow, and the injection=none parity number must reproduce
  447|     # 88.1560% exactly with it on.
  448|     resolver.record_resolver_evidence = True
  449|     resolver.last_resolver_evidence = {}
  450|     thr = resolver._config.get("thresholds", {})
  451|     rsi_ob = float(thr.get("rsi_overbought", thr_defaults["rsi_overbought"]))
  452|     rsi_os = float(thr.get("rsi_oversold", thr_defaults["rsi_oversold"]))
  453| 
  454|     life = thr.get("lifecycle") or {}
  455|     cph = int(
  456|         candles_per_htf
  457|         if candles_per_htf is not None
  458|         else life.get("htf_candles_per_range", 4)
  459|     )
  460| 
  461|     # Engine-aligned HTF ids over the FULL raw stream (pre-warmup-drop)
  462|     engine_htf_ids: list[str] | None = None
  463|     if htf_mode == "engine":
  464|         engine_htf_ids = build_htf_id_timeline(
  465|             n_raw, candles_per_htf=cph, instrument=instrument
  466|         )
  467| 
  468|     # B1: seed HTF-range memory with raw bars dropped by FeaturePipeline warmup
  469|     # so active_range matches engine initialise_range after BacktestRunner warmup.
  470|     first_src = int(source_indices[0]) if source_indices else 0
  471|     if (
  472|         getattr(resolver, "_sweep_geometry", "pipeline_swing") == "htf_range"
  473|         and first_src > 0
  474|     ):
  475|         raw_o = df["open"].astype(float).tolist()
  476|         raw_h = df["high"].astype(float).tolist()
  477|         raw_l = df["low"].astype(float).tolist()
  478|         raw_c = df["close"].astype(float).tolist()
  479|         for i in range(first_src):
  480|             hid = engine_htf_ids[i] if engine_htf_ids is not None else None
  481|             resolver.seed_ohlc(raw_o[i], raw_h[i], raw_l[i], raw_c[i], htf_id=hid)
  482|         resolver.finalize_seed_range()
  483| 
  484|     # Prefer timestamp column for gap detection; fall back to index-only HTF
  485|     ts_col = None
  486|     for cand in ("timestamp", "time", "datetime"):
  487|         if cand in enriched.columns:
  488|             ts_col = cand
  489|             break
  490|     if ts_col is not None:
  491|         enriched = enriched.copy()
  492|         enriched[ts_col] = pd.to_datetime(enriched[ts_col])
  493| 
  494|     states: list[str] = []
  495|     resolution_sites: list[Optional[str]] = []
  496|     htf_ids_used: list[str] = []
  497|     for row_i, (_, row) in enumerate(enriched.iterrows()):
  498|         fv: dict[str, float] = {}
  499|         for name in CANONICAL_FEATURES:
  500|             if name in enriched.columns:
  501|                 val = row[name]
  502|                 if pd.isna(val):
  503|                     val = 0.0
  504|                 fv[name] = float(val)
  505|         for name in ("retest_flag", "displacement_flag"):
  506|             if name in enriched.columns:
  507|                 val = row[name]
  508|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  509|             else:
  510|                 fv[name] = 0.0
  511|         # rsi_state from rsi_14
  512|         rsi = fv.get("rsi_14", 50.0)
  513|         if rsi > rsi_ob:
  514|             fv["rsi_state"] = 1.0
  515|         elif rsi < rsi_os:
  516|             fv["rsi_state"] = -1.0
  517|         else:
  518|             fv["rsi_state"] = 0.0
  519|         ts = row[ts_col] if ts_col is not None else None
  520|         if ts is not None and pd.isna(ts):
  521|             ts = None
  522| 
  523|         src = source_indices[row_i]
  524|         htf_id = None
  525|         if engine_htf_ids is not None and 0 <= src < len(engine_htf_ids):
  526|             htf_id = engine_htf_ids[src]
  527|             htf_ids_used.append(htf_id)
  528| 
  529|         eng_rsn = None
  530|         eng_rst = False
  531|         if engine_reset_by_idx is not None and src in engine_reset_by_idx:
  532|             eng_rst = True
  533|             eng_rsn = engine_reset_by_idx[src]
  534|         eng_to = None
  535|         if engine_state_to_by_idx is not None:
  536|             eng_to = engine_state_to_by_idx.get(src)
  537| 
  538|         states.append(
  539|             resolver.resolve(
  540|                 fv,
  541|                 timestamp=ts,
  542|                 htf_id=htf_id,
  543|                 engine_reset=eng_rst,
  544|                 reset_reason=eng_rsn,
  545|                 engine_state_to=eng_to,
  546|             )
  547|         )
  548|         # CH-resolution-site: WHICH branch produced that state. Parallel to
  549|         # `states` by construction (appended in the same iteration), so the
  550|         # analysis side never has to re-align them.
  551|         ev = resolver.last_resolver_evidence or {}
  552|         resolution_sites.append(ev.get("resolution_site"))
  553| 
  554|     # Phase-lock diagnostics
  555|     n_htf_changes = 0
  556|     if htf_ids_used:
  557|         prev = htf_ids_used[0]
  558|         for hid in htf_ids_used[1:]:
  559|             if hid != prev:
  560|                 n_htf_changes += 1
  561|                 prev = hid
  562| 
  563|     meta = {
  564|         "n_raw": n_raw,
  565|         "n_resolved": len(states),
  566|         "n_dropped_warmup": n_raw - len(states),
  567|         "resolver_counts": dict(Counter(states)),
  568|         "config": str(resolver._config_path),
  569|         "lifecycle_stats": resolver.lifecycle_stats,
  570|         "lifecycle_cfg": {
  571|             k: (sorted(v) if isinstance(v, set) else v)
  572|             for k, v in resolver._lifecycle.items()
  573|         },
  574|         "htf_mode": htf_mode,
  575|         "htf_instrument": instrument,
  576|         "htf_candles_per_range": cph,
  577|         "htf_unique_ids": len(set(htf_ids_used)) if htf_ids_used else 0,
  578|         "htf_changes_on_resolved_slice": n_htf_changes,
  579|         "htf_first_id": htf_ids_used[0] if htf_ids_used else None,
  580|         "htf_last_id": htf_ids_used[-1] if htf_ids_used else None,
  581|         "engine_reset_injection": (
  582|             len(engine_reset_by_idx) if engine_reset_by_idx is not None else 0
  583|         ),
  584|         "engine_state_to_injection": (
  585|             len(engine_state_to_by_idx) if engine_state_to_by_idx is not None else 0
  586|         ),
  587|         # CH-resolution-site. Carried in meta rather than widening the return tuple,
  588|         # so crt_parity_sweep.py and run_once() keep their existing unpacking.
  589|         "resolution_sites": resolution_sites,
  590|         "site_counts": dict(Counter(s for s in resolution_sites if s is not None)),
  591|         "n_site_unattributed": sum(1 for s in resolution_sites if s is None),
  592|     }
  593|     return states, source_indices, meta

### scripts.research.crt_state_confusion_matrix:compute_enriched_frame  (scripts/research/crt_state_confusion_matrix.py:259-304)
  259| def compute_enriched_frame(
  260|     ohlcv_path: Path,
  261|     *,
  262|     fp_cfg: Optional[dict] = None,
  263|     _df: Optional[Any] = None,
  264| ) -> Any:
  265|     """Run FeaturePipeline once; return the enriched frame (with ``_src_idx``).
  266| 
  267|     PARITY SWEEP PERFORMANCE SEAM (F-069 program): FeaturePipeline output is
  268|     invariant across CRTStateResolver-config candidates in a Stage-A sweep —
  269|     only ``config_path`` (market_crt_states.yaml) varies, never the feature
  270|     vector. Call this once per sweep and pass the result to every
  271|     ``build_resolver_timeline(..., enriched=...)`` call.
  272| 
  273|     ``_df`` is an internal reuse seam for callers (``build_resolver_timeline``)
  274|     that already loaded+renamed the raw OHLCV — not part of the public
  275|     contract.
  276|     """
  277|     import numpy as np
  278|     import pandas as pd
  279|     from features.feature_pipeline import FeaturePipeline
  280| 
  281|     if _df is None:
  282|         from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  283|         df = _corpus_load(ohlcv_path, sequence_check=False).frame()
  284|         rename = {c: c.lower() for c in df.columns if c.lower() in
  285|                   {"open", "high", "low", "close", "volume", "timestamp", "time"}}
  286|         df = df.rename(columns=rename)
  287|     else:
  288|         df = _df
  289| 
  290|     n_raw = len(df)
  291|     # Preserve raw OHLCV positions through FeaturePipeline.finalize(), which
  292|     # dropna()+reset_index(drop=True) and would otherwise re-zero the index —
  293|     # breaking engine HTF phase-lock (warmup drop ≈78 bars → full HTF phase slip).
  294|     df_fp = df.copy()
  295|     df_fp["_src_idx"] = np.arange(n_raw, dtype=np.int64)
  296| 
  297|     pipe = FeaturePipeline(df_fp, cfg=fp_cfg)
  298|     enriched, _ = pipe.run()
  299|     if "_src_idx" not in enriched.columns:
  300|         raise RuntimeError(
  301|             "FeaturePipeline dropped _src_idx; cannot phase-lock HTF to engine. "
  302|             "Expected finalize() to retain non-canonical columns."
  303|         )
  304|     return enriched

### scripts.research.crt_state_confusion_matrix:_resolver_for_timeline  (scripts/research/crt_state_confusion_matrix.py:308-360)
  308| def _resolver_for_timeline(config_path, instrument: str):
  309|     """Build a resolver for one sweep candidate.
  310| 
  311|     Shared CRTConfig keys written into a candidate YAML are lifted onto
  312|     crt_config and stripped out of a temp copy. The tracked YAML is not modified.
  313|     Dead keys (rsi_*, retest_atr_depth_fraction) are dropped from that copy and
  314|     are not applied: the resolver never read them.
  315|     """
  316|     import os
  317|     import tempfile
  318|     from dataclasses import replace
  319|     from pathlib import Path
  320| 
  321|     import yaml
  322|     from config_layer.production_config import get_prod_config
  323|     from features.crt_state_resolver import (
  324|         CRTStateResolver,
  325|         SHARED_LIFECYCLE_TO_CRT,
  326|         SHARED_THRESHOLD_TO_CRT,
  327|         _CRT_INT_FIELDS,
  328|     )
  329| 
  330|     if config_path is None:
  331|         return CRTStateResolver(instrument=instrument)
  332|     doc = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
  333|     thr = doc.setdefault("thresholds", {})
  334|     life = thr.setdefault("lifecycle", {})
  335|     overrides = {}
  336|     for yaml_key, field in SHARED_THRESHOLD_TO_CRT.items():
  337|         if yaml_key in thr:
  338|             overrides[field] = thr.pop(yaml_key)
  339|     for yaml_key, field in SHARED_LIFECYCLE_TO_CRT.items():
  340|         if yaml_key in life:
  341|             overrides[field] = life.pop(yaml_key)
  342|     for dead in ("retest_atr_depth_fraction", "rsi_overbought", "rsi_oversold"):
  343|         thr.pop(dead, None)
  344|     if not overrides:
  345|         return CRTStateResolver(config_path=config_path, instrument=instrument)
  346|     clean = {}
  347|     for field, value in overrides.items():
  348|         if field in _CRT_INT_FIELDS:
  349|             clean[field] = int(value)
  350|         elif isinstance(value, bool):
  351|             clean[field] = value
  352|         elif isinstance(value, (int, float)):
  353|             clean[field] = float(value)
  354|         else:
  355|             clean[field] = value
  356|     crt = replace(get_prod_config(instrument), **clean)
  357|     fd, name = tempfile.mkstemp(prefix="wpj83_", suffix=".yaml")
  358|     os.close(fd)
  359|     Path(name).write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
  360|     return CRTStateResolver(config_path=name, crt_config=crt)

### scripts.research.crt_state_confusion_matrix:build_confusion  (scripts/research/crt_state_confusion_matrix.py:688-819)
  688| def build_confusion(
  689|     engine_states: list[str],
  690|     resolver_states: list[str],
  691|     source_indices: list[int],
  692|     *,
  693|     engine_mode: str,
  694|     reference: dict[str, int],
  695|     engine_events: list[dict[str, Any]],
  696|     max_edge_samples: int = 40,
  697|     max_episodes: int = 30,
  698|     resolution_sites: Optional[list[Optional[str]]] = None,
  699| ) -> ConfusionReport:
  700|     """Align resolver bars to engine via source_indices; build matrix.
  701| 
  702|     ``resolution_sites`` (optional, parallel to ``resolver_states``) adds the
  703|     CH-resolution-site cross-tab. Omitted → the report's site fields stay empty
  704|     and every pre-existing field is unchanged, so old callers are unaffected.
  705|     """
  706|     # Map: only bars that exist in both
  707|     eng_aligned: list[str] = []
  708|     res_aligned: list[str] = []
  709|     idx_aligned: list[int] = []
  710|     site_aligned: list[Optional[str]] = []
  711|     for res_i, src_i in enumerate(source_indices):
  712|         if 0 <= src_i < len(engine_states):
  713|             eng_aligned.append(engine_states[src_i])
  714|             res_aligned.append(resolver_states[res_i])
  715|             idx_aligned.append(src_i)
  716|             if resolution_sites is not None and res_i < len(resolution_sites):
  717|                 site_aligned.append(resolution_sites[res_i])
  718|             else:
  719|                 site_aligned.append(None)
  720| 
  721|     matrix: Counter = Counter()
  722|     for e, r in zip(eng_aligned, res_aligned):
  723|         matrix[(e, r)] += 1
  724| 
  725|     # ── CH-resolution-site: cross-tab over MISMATCHED bars only ──────────────
  726|     # The question is "which branch produced the residual", so agreeing bars are
  727|     # deliberately excluded — including them would let the ~88% agreement swamp
  728|     # the 11.84% the measurement is about.
  729|     site_matrix: Counter = Counter()
  730|     residual_site_counts: Counter = Counter()
  731|     residual_pre = residual_post = residual_unattributed = 0
  732|     if resolution_sites is not None:
  733|         from features.crt_state_resolver import _PRE_PREDICATE_SITES  # noqa: PLC0415
  734| 
  735|         for e, r, s in zip(eng_aligned, res_aligned, site_aligned):
  736|             if e == r:
  737|                 continue
  738|             if s is None:
  739|                 residual_unattributed += 1
  740|                 continue
  741|             site_matrix[(e, r, s)] += 1
  742|             residual_site_counts[s] += 1
  743|             if s in _PRE_PREDICATE_SITES:
  744|                 residual_pre += 1
  745|             else:
  746|                 residual_post += 1
  747| 
  748|     agreement = sum(1 for e, r in zip(eng_aligned, res_aligned) if e == r)
  749|     total = len(eng_aligned)
  750| 
  751|     # Off-diagonal ranked
  752|     off = [(a, b, c) for (a, b), c in matrix.items() if a != b]
  753|     off.sort(key=lambda t: -t[2])
  754| 
  755|     # Divergence episodes (contiguous runs of mismatch)
  756|     episodes: list[dict[str, Any]] = []
  757|     i = 0
  758|     while i < total and len(episodes) < max_episodes:
  759|         if eng_aligned[i] != res_aligned[i]:
  760|             j = i
  761|             pair_counts: Counter = Counter()
  762|             while j < total and eng_aligned[j] != res_aligned[j]:
  763|                 pair_counts[(eng_aligned[j], res_aligned[j])] += 1
  764|                 j += 1
  765|             top_pair = pair_counts.most_common(1)[0]
  766|             episodes.append({
  767|                 "start_idx": idx_aligned[i],
  768|                 "end_idx": idx_aligned[j - 1],
  769|                 "length": j - i,
  770|                 "dominant_engine": top_pair[0][0],
  771|                 "dominant_resolver": top_pair[0][1],
  772|                 "dominant_n": top_pair[1],
  773|             })
  774|             i = j
  775|         else:
  776|             i += 1
  777| 
  778|     # Engine transition edges: at STATE_TRANSITION candle, did resolver match state_to?
  779|     edge_mismatches: list[dict[str, Any]] = []
  780|     res_by_src = {src: res_aligned[k] for k, src in enumerate(idx_aligned)}
  781|     for e in engine_events:
  782|         if e.get("event") != "STATE_TRANSITION":
  783|             continue
  784|         ci = int(e["candle_index"])
  785|         if ci not in res_by_src:
  786|             continue
  787|         eng_to = e.get("state_to")
  788|         res = res_by_src[ci]
  789|         if eng_to != res:
  790|             edge_mismatches.append({
  791|                 "candle_index": ci,
  792|                 "timestamp": e.get("timestamp"),
  793|                 "engine_from": e.get("state_from"),
  794|                 "engine_to": eng_to,
  795|                 "resolver": res,
  796|                 "reason": (e.get("reason") or "")[:120],
  797|             })
  798|             if len(edge_mismatches) >= max_edge_samples * 20:
  799|                 # collect more for stats, truncate display later
  800|                 pass
  801| 
  802|     return ConfusionReport(
  803|         engine_mode=engine_mode,
  804|         engine_counts=Counter(eng_aligned),
  805|         resolver_counts=Counter(res_aligned),
  806|         reference_counts=reference,
  807|         matrix=dict(matrix),
  808|         agreement=agreement,
  809|         total=total,
  810|         edge_mismatches=edge_mismatches,
  811|         top_confusions=off[:25],
  812|         divergence_episodes=episodes,
  813|         n_aligned_bars=total,
  814|         site_matrix=dict(site_matrix),
  815|         residual_site_counts=dict(residual_site_counts),
  816|         residual_pre_predicate=residual_pre,
  817|         residual_predicate_derived=residual_post,
  818|         residual_site_unattributed=residual_unattributed,
  819|     )

### scripts.research.crt_state_confusion_matrix:write_markdown  (scripts/research/crt_state_confusion_matrix.py:828-1035)
  828| def write_markdown(
  829|     path: Path,
  830|     timeline: EngineTimeline,
  831|     res_meta: dict[str, Any],
  832|     report: ConfusionReport,
  833|     reference: dict[str, int],
  834|     *,
  835|     ohlcv_path: str,
  836|     events_path: str,
  837| ) -> None:
  838|     lines: list[str] = []
  839|     a = lines.append
  840| 
  841|     a("# CRT State Resolver — Bar-Aligned Confusion Matrix")
  842|     a("")
  843|     a(f"> Generated: {__import__('datetime').datetime.now().isoformat()}")
  844|     a(">")
  845|     a("> **Authority:** research / documentation only. `crt_state.enabled` stays false.")
  846|     a("> Milestone: **transition parity** (not dwell tuning).")
  847|     a("")
  848|     a("## Purpose")
  849|     a("")
  850|     a("Feature completeness is closed. Remaining divergence is **lifecycle** and")
  851|     a("**detector semantics**. This report localizes *where* the resolver first")
  852|     a("disagrees with the engine on a per-bar basis, so HTF-reset and detector")
  853|     a("work can target concrete mismatch cells instead of aggregate dwell totals.")
  854|     a("")
  855|     a("## Inputs")
  856|     a("")
  857|     a(f"| Input | Path |")
  858|     a(f"|-------|------|")
  859|     a(f"| OHLCV | `{ohlcv_path}` |")
  860|     a(f"| Engine events | `{events_path}` |")
  861|     a(f"| Resolver config | `{res_meta.get('config')}` |")
  862|     a(f"| Engine mode | `{report.engine_mode}` (enter = prev_state / state_distribution basis) |")
  863|     a("")
  864|     a("## Engine timeline reconstruction")
  865|     a("")
  866|     a(f"- Bars: **{timeline.n_bars:,}**")
  867|     a(f"- STATE_TRANSITION events: **{timeline.n_transitions:,}**")
  868|     a(f"- RESET events: **{timeline.n_resets:,}** "
  869|       f"(HTF={timeline.htf_resets:,}, gap={timeline.gap_resets:,}, other={timeline.other_resets:,})")
  870|     a(f"- Reset-from histogram: `{dict(timeline.reset_from_counts)}`")
  871|     a("")
  872|     a("### Engine transition pairs (top)")
  873|     a("")
  874|     a("| From | To | N |")
  875|     a("|------|----|---|")
  876|     for (frm, to), n in timeline.transition_pairs.most_common(20):
  877|         a(f"| {frm} | {to} | {n:,} |")
  878|     a("")
  879|     if timeline.reconstruction_notes:
  880|         a("### Reconstruction notes")
  881|         a("")
  882|         for note in timeline.reconstruction_notes:
  883|             a(f"- {note}")
  884|         a("")
  885| 
  886|     a("### Dwell: reconstructed enter-state vs summary reference")
  887|     a("")
  888|     a("| State | Reconstructed (enter) | Summary reference | Δ |")
  889|     a("|-------|----------------------|-------------------|---|")
  890|     enter_c = Counter(timeline.enter_states)
  891|     for s in ALL_STATES:
  892|         e = enter_c.get(s, 0)
  893|         r = reference.get(s, 0)
  894|         if e == 0 and r == 0:
  895|             continue
  896|         a(f"| {s} | {e:,} | {r:,} | {e - r:+,} |")
  897|     a("")
  898|     a("> **Note (root-caused 2026-07-25):** the events stream is COMPLETE and consistent")
  899|     a("> (STATE_TRANSITION count == sum of non-RANGE entry counts; RESET count == RANGE entries).")
  900|     a("> The earlier EXPANSION under-count (reconstructed 3,060 vs `state_distribution` 4,605) was")
  901|     a("> a RECONSTRUCTION bug, not lossy telemetry: the replay applied RESET events without honoring")
  902|     a("> the engine's authoritative `state_from` (reset_to_range emits state_from=current_state,")
  903|     a("> crt_engine_v2.py:1712). A reset issued from RANGE/SWEEP was truncating a still-active")
  904|     a("> reconstructed EXPANSION. The state_from guard above reconciles the timeline with")
  905|     a("> `state_distribution` (EXPANSION 4,604 ≈ 4,605). `expansion_dwell_stats` (≈6,105) is a")
  906|     a("> separate metric — the candidate-lifetime INDEX SPAN, not continuous per-bar occupancy.")
  907|     a("")
  908| 
  909|     a("## Resolver run")
  910|     a("")
  911|     a(f"- Raw OHLCV bars: **{res_meta['n_raw']:,}**")
  912|     a(f"- Resolved bars (post-warmup): **{res_meta['n_resolved']:,}** "
  913|       f"(dropped {res_meta['n_dropped_warmup']})")
  914|     a(f"- Aligned bars (resolver ∩ engine): **{report.n_aligned_bars:,}**")
  915|     life = res_meta.get("lifecycle_stats") or {}
  916|     if life:
  917|         a(f"- Resolver lifecycle resets: HTF=**{life.get('htf_reset_count', 0):,}** "
  918|           f"gap=**{life.get('gap_reset_count', 0):,}** "
  919|           f"forced=**{life.get('forced_reset_count', 0):,}**")
  920|     a(f"- **HTF mode:** `{res_meta.get('htf_mode', 'n/a')}` "
  921|       f"(instrument=`{res_meta.get('htf_instrument')}`, "
  922|       f"window={res_meta.get('htf_candles_per_range')})")
  923|     if res_meta.get("htf_mode") == "engine":
  924|         a(f"- HTF phase-lock: unique ids=**{res_meta.get('htf_unique_ids', 0):,}**, "
  925|           f"changes on resolved slice=**{res_meta.get('htf_changes_on_resolved_slice', 0):,}**, "
  926|           f"range `{res_meta.get('htf_first_id')}` → `{res_meta.get('htf_last_id')}`")
  927|     a("")
  928|     a("| State | Resolver | Engine (aligned) | Reference |")
  929|     a("|-------|----------|------------------|-----------|")
  930|     for s in ALL_STATES:
  931|         rc = report.resolver_counts.get(s, 0)
  932|         ec = report.engine_counts.get(s, 0)
  933|         ref = reference.get(s, 0)
  934|         if rc == 0 and ec == 0 and ref == 0:
  935|             continue
  936|         a(f"| {s} | {rc:,} | {ec:,} | {ref:,} |")
  937|     a("")
  938| 
  939|     a("## Agreement")
  940|     a("")
  941|     a(f"- **Exact bar match:** {report.agreement:,} / {report.total:,} "
  942|       f"(**{_pct(report.agreement, report.total)}**)")
  943|     a(f"- **Mismatch bars:** {report.total - report.agreement:,} "
  944|       f"({_pct(report.total - report.agreement, report.total)})")
  945|     a("")
  946| 
  947|     a("## Confusion matrix")
  948|     a("")
  949|     a("Rows = **engine** state; columns = **resolver** state.")
  950|     a("")
  951|     # Column header: only states that appear
  952|     used = sorted(
  953|         {s for (e, r) in report.matrix for s in (e, r)},
  954|         key=lambda s: ALL_STATES.index(s) if s in ALL_STATES else 99,
  955|     )
  956|     a("| eng\\res | " + " | ".join(used) + " | row sum |")
  957|     a("|---------|" + "|".join(["------"] * len(used)) + "|---------|")
  958|     for eng in used:
  959|         row = [report.matrix.get((eng, res), 0) for res in used]
  960|         cells = " | ".join(f"**{v}**" if used[i] == eng else f"{v}" for i, v in enumerate(row))
  961|         a(f"| **{eng}** | {cells} | {sum(row):,} |")
  962|     a("")
  963| 
  964|     a("### Top off-diagonal confusions (engine → resolver mislabel)")
  965|     a("")
  966|     a("| Engine | Resolver | N | % of mismatches |")
  967|     a("|--------|----------|---|-----------------|")
  968|     n_mis = report.total - report.agreement
  969|     for eng, res, n in report.top_confusions:
  970|         a(f"| {eng} | {res} | {n:,} | {_pct(n, n_mis)} |")
  971|     a("")
  972| 
  973|     a("## Divergence episodes (contiguous mismatch runs)")
  974|     a("")
  975|     a("First episodes by timeline order (capped).")
  976|     a("")
  977|     a("| Start idx | End idx | Len | Dominant engine | Dominant resolver | Dom N |")
  978|     a("|-----------|---------|-----|-----------------|-------------------|-------|")
  979|     for ep in report.divergence_episodes:
  980|         a(
  981|             f"| {ep['start_idx']} | {ep['end_idx']} | {ep['length']} | "
  982|             f"{ep['dominant_engine']} | {ep['dominant_resolver']} | {ep['dominant_n']} |"
  983|         )
  984|     a("")
  985| 
  986|     a("## Engine transition edges where resolver disagreed")
  987|     a("")
  988|     a("At each `STATE_TRANSITION` candle_index, compare engine `state_to` vs resolver state.")
  989|     a("")
  990|     # Summarize edge mismatch types
  991|     edge_types = Counter(
  992|         (m["engine_from"], m["engine_to"], m["resolver"])
  993|         for m in report.edge_mismatches
  994|     )
  995|     a(f"- Total disagreeing transition edges: **{len(report.edge_mismatches):,}**")
  996|     a("")
  997|     a("| Engine from | Engine to | Resolver at bar | N |")
  998|     a("|-------------|-----------|-----------------|---|")
  999|     for (frm, to, res), n in edge_types.most_common(25):
 1000|         a(f"| {frm} | {to} | {res} | {n:,} |")
 1001|     a("")
 1002|     a("### Sample mismatches (first 40)")
 1003|     a("")
 1004|     a("| Idx | Time | Engine | Resolver | Reason |")
 1005|     a("|-----|------|--------|----------|--------|")
 1006|     for m in report.edge_mismatches[:40]:
 1007|         eng = f"{m['engine_from']}→{m['engine_to']}"
 1008|         a(
 1009|             f"| {m['candle_index']} | {m['timestamp']} | {eng} | "
 1010|             f"{m['resolver']} | {m['reason']} |"
 1011|         )
 1012|     a("")
 1013| 
 1014|     a("## Interpretation guide (for next milestones)")
 1015|     a("")
 1016|     a("| Pattern | Likely cause | Next lever |")
 1017|     a("|---------|--------------|------------|")
 1018|     a("| Engine RANGE, resolver SWEEP/EXPANSION | Sticky lifecycle / no HTF terminate | HTF reset memory |")
 1019|     a("| Engine SWEEP, resolver RANGE | Missed sweep detection or funnel order | Sweep detector / funnel |")
 1020|     a("| Engine DISPLACEMENT, resolver SWEEP/RANGE | Detector threshold / body gate | Engine-grade displacement |")
 1021|     a("| Engine EXPANSION, resolver RETEST | Permissive retest_flag | Engine-grade retest |")
 1022|     a("| Engine RETEST, resolver EXPANSION | Retest under-fire | Retest detector |")
 1023|     a("| Engine RESET edges invisible to resolver | HTF/gap lifecycle | Wire RESET→RANGE in resolver |")
 1024|     a("")
 1025|     a("## Production stance")
 1026|     a("")
 1027|     a("- `market_reality.crt_state.enabled = false` — **unchanged**")
 1028|     a("- CRT engine remains execution authority")
 1029|     a("- This matrix is the gate for HTF-reset and detector PRs: each change should")
 1030|     a("  **shrink a named off-diagonal cell** without collapsing SWEEP agreement")
 1031|     a("")
 1032| 
 1033|     path.parent.mkdir(parents=True, exist_ok=True)
 1034|     path.write_text("\n".join(lines) + "\n", encoding="utf-8")
 1035|     print(f"Report written to {path}")

### scripts.research.crt_state_confusion_matrix:write_json_artifact  (scripts/research/crt_state_confusion_matrix.py:1038-1087)
 1038| def write_json_artifact(
 1039|     path: Path,
 1040|     report: ConfusionReport,
 1041|     timeline: EngineTimeline,
 1042|     res_meta: dict[str, Any],
 1043| ) -> None:
 1044|     """Machine-readable companion for later regression pins."""
 1045|     payload = {
 1046|         "authority": "research_only",
 1047|         "engine_mode": report.engine_mode,
 1048|         "agreement": report.agreement,
 1049|         "total": report.total,
 1050|         "agreement_rate": report.agreement / report.total if report.total else 0.0,
 1051|         "engine_counts": dict(report.engine_counts),
 1052|         "resolver_counts": dict(report.resolver_counts),
 1053|         "reference_counts": report.reference_counts,
 1054|         "matrix": {f"{e}|{r}": n for (e, r), n in report.matrix.items()},
 1055|         "top_confusions": [
 1056|             {"engine": a, "resolver": b, "n": n} for a, b, n in report.top_confusions
 1057|         ],
 1058|         "edge_mismatch_n": len(report.edge_mismatches),
 1059|         "timeline": {
 1060|             "n_bars": timeline.n_bars,
 1061|             "n_transitions": timeline.n_transitions,
 1062|             "n_resets": timeline.n_resets,
 1063|             "htf_resets": timeline.htf_resets,
 1064|             "gap_resets": timeline.gap_resets,
 1065|             "reset_from_counts": dict(timeline.reset_from_counts),
 1066|         },
 1067|         "resolver_meta": res_meta,
 1068|         # CH-resolution-site: decision provenance over the residual.
 1069|         "resolution_site": {
 1070|             "site_matrix": {
 1071|                 f"{e}|{r}|{s}": n for (e, r, s), n in report.site_matrix.items()
 1072|             },
 1073|             "residual_site_counts": report.residual_site_counts,
 1074|             "residual_pre_predicate": report.residual_pre_predicate,
 1075|             "residual_predicate_derived": report.residual_predicate_derived,
 1076|             "residual_site_unattributed": report.residual_site_unattributed,
 1077|         },
 1078|     }
 1079|     # The per-bar site list is large and already summarised above; keep it out of
 1080|     # the artifact so the JSON stays diffable.
 1081|     if isinstance(payload.get("resolver_meta"), dict):
 1082|         payload["resolver_meta"] = {
 1083|             k: v for k, v in payload["resolver_meta"].items() if k != "resolution_sites"
 1084|         }
 1085|     path.parent.mkdir(parents=True, exist_ok=True)
 1086|     path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
 1087|     print(f"JSON artifact written to {path}")
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.seed_ohlc  src/features/crt_state_resolver.py:611  `def seed_ohlc(`  - Push one pre-resolution OHLC bar into HTF-range memory (no state emit).
- features.crt_state_resolver:CRTStateResolver.finalize_seed_range  src/features/crt_state_resolver.py:652  `def finalize_seed_range(self) -> None:`  - After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- config_layer.production_config:get_prod_config  src/config_layer/production_config.py:272  `def get_prod_config(instrument: str) -> CRTConfig:`  - Build the production CRTConfig for the given instrument.
TRIVIAL (omitted, <= 4 lines): _pct

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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


============================== PACKET D-0419 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0419 (tier D) - root scripts.research.crt_state_confusion_matrix:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> prepare_engine_context -> load_events -> remap_event_indices_to_ohlcv -> reconstruct_engine_timeline -> build_engine_reset_map -> build_engine_state_to_map -> run_once
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_state_confusion_matrix:main  (scripts/research/crt_state_confusion_matrix.py:1206-1361)
 1206| def main() -> None:
 1207|     parser = argparse.ArgumentParser(
 1208|         description="Bar-aligned CRT resolver vs engine confusion matrix"
 1209|     )
 1210|     parser.add_argument(
 1211|         "--ohlcv",
 1212|         default="data/mt5/XAUUSD_M15.csv",
 1213|         help="OHLCV CSV used for FeaturePipeline + resolver",
 1214|     )
 1215|     parser.add_argument(
 1216|         "--events",
 1217|         default="results/run_20260724_104845_XAUUSD/XAUUSD_events.jsonl",
 1218|         help="CRT engine events.jsonl from a matching backtest run",
 1219|     )
 1220|     parser.add_argument(
 1221|         "--reference-summary",
 1222|         default="results/run_20260724_104845_XAUUSD/XAUUSD_summary.json",
 1223|         help="Engine summary.json for state_distribution reference",
 1224|     )
 1225|     parser.add_argument(
 1226|         "--config",
 1227|         default=None,
 1228|         help="Optional market_crt_states.yaml override",
 1229|     )
 1230|     parser.add_argument(
 1231|         "--engine-mode",
 1232|         choices=("enter", "exit"),
 1233|         default="exit",
 1234|         help="Compare against engine enter-state (prev) or exit-state (curr). "
 1235|              "Default EXIT matches resolver post-process semantics (B1c sticky). "
 1236|              "Use enter only for state_distribution occupancy comparison.",
 1237|     )
 1238|     parser.add_argument(
 1239|         "--htf-mode",
 1240|         choices=("engine", "internal"),
 1241|         default="engine",
 1242|         help="HTF phase source: 'engine' phase-locks to HTFBuilder timeline over "
 1243|              "full OHLCV (default); 'internal' uses resolver bar counter only.",
 1244|     )
 1245|     parser.add_argument(
 1246|         "--instrument",
 1247|         default="XAUUSD",
 1248|         help="Instrument prefix for engine HTF ids (default XAUUSD)",
 1249|     )
 1250|     parser.add_argument(
 1251|         "--htf-candles-per-range",
 1252|         type=int,
 1253|         default=None,
 1254|         help="Override HTF window size (default: config lifecycle / 4)",
 1255|     )
 1256|     parser.add_argument(
 1257|         "--output",
 1258|         default="reports/crt_state_confusion_matrix.md",
 1259|         help="Markdown report path",
 1260|     )
 1261|     parser.add_argument(
 1262|         "--json-out",
 1263|         default="reports/crt_state_confusion_matrix.json",
 1264|         help="Machine-readable artifact path",
 1265|     )
 1266|     parser.add_argument(
 1267|         "--injection",
 1268|         choices=INJECTION_MODES,
 1269|         default="full",
 1270|         help="Engine-oracle assistance fed into the resolver via resolve()'s "
 1271|              "engine_reset/engine_state_to params (F-069 program). 'full' "
 1272|              "(default) preserves this script's historical unconditional-"
 1273|              "injection behaviour byte-for-byte. 'none' is config-only — the "
 1274|              "only mode that measures 'can the resolver reproduce the engine "
 1275|              "from configuration alone' (CRT Semantic Parity primary metric). "
 1276|              "'reset'/'state_to' isolate each oracle channel individually.",
 1277|     )
 1278|     args = parser.parse_args()
 1279| 
 1280|     logging.basicConfig(
 1281|         level=logging.INFO,
 1282|         format="%(asctime)s [%(levelname)s] %(name)s | %(message)s",
 1283|     )
 1284| 
 1285|     ohlcv_path = Path(args.ohlcv)
 1286|     events_path = Path(args.events)
 1287|     if not ohlcv_path.exists():
 1288|         print(f"ERROR: OHLCV not found: {ohlcv_path}")
 1289|         sys.exit(1)
 1290|     if not events_path.exists():
 1291|         print(f"ERROR: events not found: {events_path}")
 1292|         sys.exit(1)
 1293| 
 1294|     reference_summary_path = Path(args.reference_summary) if args.reference_summary else None
 1295|     if reference_summary_path and reference_summary_path.exists():
 1296|         summary = json.loads(reference_summary_path.read_text(encoding="utf-8"))
 1297|         ref_preview = {k: v for k, v in (summary.get("state_distribution") or {}).items() if v}
 1298|         print(f"Reference state_distribution: {ref_preview}")
 1299| 
 1300|     print(f"Loading events from {events_path}...")
 1301|     print(f"Reconstructing engine timeline + injection maps (injection={args.injection})...")
 1302|     engine_ctx = prepare_engine_context(
 1303|         ohlcv_path, events_path, reference_summary_path=reference_summary_path,
 1304|     )
 1305|     timeline = engine_ctx.timeline
 1306|     print(
 1307|         f"  transitions={timeline.n_transitions} resets={timeline.n_resets} "
 1308|         f"(HTF={timeline.htf_resets} gap={timeline.gap_resets} other={timeline.other_resets})"
 1309|     )
 1310|     print(f"  enter dwell: {dict(Counter(timeline.enter_states))}")
 1311|     print(
 1312|         f"  engine RESET injection map: {len(engine_ctx.engine_reset_by_idx):,} raw bars "
 1313|         f"(after timestamp remap + state_from guard)"
 1314|     )
 1315|     print(
 1316|         f"  engine STATE_TRANSITION inject map: "
 1317|         f"{len(engine_ctx.engine_state_to_by_idx):,} raw bars"
 1318|     )
 1319| 
 1320|     print(f"Running resolver on {ohlcv_path} (htf_mode={args.htf_mode})...")
 1321|     cfg = Path(args.config) if args.config else None
 1322|     report, res_meta = run_once(
 1323|         engine_ctx,
 1324|         config_path=cfg,
 1325|         engine_mode=args.engine_mode,
 1326|         injection=args.injection,
 1327|         htf_mode=args.htf_mode,
 1328|         instrument=args.instrument,
 1329|         candles_per_htf=args.htf_candles_per_range,
 1330|     )
 1331|     print(f"  resolved={res_meta['n_resolved']} warmup_drop={res_meta['n_dropped_warmup']}")
 1332|     print(f"  resolver counts: {res_meta['resolver_counts']}")
 1333|     print(
 1334|         f"  HTF mode={res_meta.get('htf_mode')} "
 1335|         f"unique_ids={res_meta.get('htf_unique_ids')} "
 1336|         f"changes={res_meta.get('htf_changes_on_resolved_slice')} "
 1337|         f"first={res_meta.get('htf_first_id')} last={res_meta.get('htf_last_id')}"
 1338|     )
 1339|     life = res_meta.get("lifecycle_stats") or {}
 1340|     print(
 1341|         f"  lifecycle resets: HTF={life.get('htf_reset_count', 0)} "
 1342|         f"gap={life.get('gap_reset_count', 0)}"
 1343|     )
 1344|     print(
 1345|         f"  agreement={report.agreement}/{report.total} "
 1346|         f"({_pct(report.agreement, report.total)})"
 1347|     )
 1348|     print("  top confusions:")
 1349|     for eng, res, n in report.top_confusions[:8]:
 1350|         print(f"    engine={eng:<16} resolver={res:<16} n={n}")
 1351| 
 1352|     write_markdown(
 1353|         Path(args.output),
 1354|         timeline,
 1355|         res_meta,
 1356|         report,
 1357|         engine_ctx.reference,
 1358|         ohlcv_path=str(ohlcv_path),
 1359|         events_path=str(events_path),
 1360|     )
 1361|     write_json_artifact(Path(args.json_out), report, timeline, res_meta)

### scripts.research.crt_state_confusion_matrix:prepare_engine_context  (scripts/research/crt_state_confusion_matrix.py:1109-1143)
 1109| def prepare_engine_context(
 1110|     ohlcv_path: Path,
 1111|     events_path: Path,
 1112|     *,
 1113|     reference_summary_path: Optional[Path] = None,
 1114| ) -> PreparedEngineContext:
 1115|     """Load events + reconstruct the engine timeline ONCE. Reuse the returned
 1116|     context across every Stage-A candidate via ``run_once(engine_ctx=...)``.
 1117|     """
 1118|     import pandas as pd
 1119| 
 1120|     reference: dict[str, int] = {s: 0 for s in ALL_STATES}
 1121|     if reference_summary_path and reference_summary_path.exists():
 1122|         summary = json.loads(reference_summary_path.read_text(encoding="utf-8"))
 1123|         for k, v in (summary.get("state_distribution") or {}).items():
 1124|             reference[k] = int(v)
 1125| 
 1126|     events = load_events(events_path)
 1127|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
 1128|     n_bars = len(_corpus_load(ohlcv_path, sequence_check=False).frame())
 1129|     events, _remap_meta = remap_event_indices_to_ohlcv(events, ohlcv_path)
 1130|     timeline = reconstruct_engine_timeline(events, n_bars)
 1131|     engine_reset_by_idx = build_engine_reset_map(events, n_bars)
 1132|     engine_state_to_by_idx = build_engine_state_to_map(events)
 1133| 
 1134|     return PreparedEngineContext(
 1135|         ohlcv_path=ohlcv_path,
 1136|         events_path=events_path,
 1137|         n_bars=n_bars,
 1138|         events=events,
 1139|         timeline=timeline,
 1140|         reference=reference,
 1141|         engine_reset_by_idx=engine_reset_by_idx,
 1142|         engine_state_to_by_idx=engine_state_to_by_idx,
 1143|     )

### scripts.research.crt_state_confusion_matrix:load_events  (scripts/research/crt_state_confusion_matrix.py:83-93)
   83| def load_events(events_path: Path) -> list[dict[str, Any]]:
   84|     events: list[dict[str, Any]] = []
   85|     with events_path.open("r", encoding="utf-8") as fh:
   86|         for i, line in enumerate(fh):
   87|             line = line.strip()
   88|             if not line:
   89|                 continue
   90|             rec = json.loads(line)
   91|             rec["_ord"] = i
   92|             events.append(rec)
   93|     return events

### scripts.research.crt_state_confusion_matrix:remap_event_indices_to_ohlcv  (scripts/research/crt_state_confusion_matrix.py:96-139)
   96| def remap_event_indices_to_ohlcv(
   97|     events: list[dict[str, Any]],
   98|     ohlcv_path: Path,
   99| ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
  100|     """Map engine ``candle_index`` → raw OHLCV row via timestamp join.
  101| 
  102|     Backtest events stamp ``candle_index`` from ``process_candle``'s internal
  103|     counter, which is **not** the raw CSV row (XAUUSD M15 MT5 run measures a
  104|     constant +74 offset). Resolver FeaturePipeline paths use raw rows via
  105|     ``_src_idx``. Without this remap, confusion matrices compare misaligned bars.
  106|     """
  107|     import pandas as pd
  108| 
  109|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  110|     df = _corpus_load(ohlcv_path, sequence_check=False).frame()
  111|     df.columns = [c.lower() for c in df.columns]
  112|     ts_col = "timestamp" if "timestamp" in df.columns else "time"
  113|     df[ts_col] = pd.to_datetime(df[ts_col])
  114|     ts_to_raw = {pd.Timestamp(t): i for i, t in enumerate(df[ts_col])}
  115| 
  116|     remapped: list[dict[str, Any]] = []
  117|     deltas: Counter = Counter()
  118|     miss = 0
  119|     for e in events:
  120|         e2 = dict(e)
  121|         ts = e.get("timestamp")
  122|         eng_i = e.get("candle_index")
  123|         if ts is not None and eng_i is not None:
  124|             raw = ts_to_raw.get(pd.Timestamp(ts))
  125|             if raw is not None:
  126|                 deltas[int(raw) - int(eng_i)] += 1
  127|                 e2["candle_index"] = int(raw)
  128|                 e2["_engine_candle_index"] = int(eng_i)
  129|             else:
  130|                 miss += 1
  131|         remapped.append(e2)
  132| 
  133|     meta = {
  134|         "n_events": len(events),
  135|         "n_miss_timestamp": miss,
  136|         "delta_mode": deltas.most_common(1)[0] if deltas else None,
  137|         "delta_histogram_top": deltas.most_common(5),
  138|     }
  139|     return remapped, meta

### scripts.research.crt_state_confusion_matrix:reconstruct_engine_timeline  (scripts/research/crt_state_confusion_matrix.py:142-254)
  142| def reconstruct_engine_timeline(
  143|     events: list[dict[str, Any]],
  144|     n_bars: int,
  145| ) -> EngineTimeline:
  146|     """Replay STATE_TRANSITION + RESET into enter/exit state arrays.
  147| 
  148|     Alignment with backtest_v2.py:1916-2109:
  149|       prev_state = engine.state.current_state  # enter
  150|       process_candle(...)
  151|       curr_state = engine.state.current_state  # exit
  152|       state_counts[prev_state] += 1
  153| 
  154|     So ``enter_states`` is what the engine summary's state_distribution counts.
  155|     """
  156|     state_events = [
  157|         e for e in events
  158|         if e.get("event") in ("STATE_TRANSITION", "RESET") and e.get("state_to")
  159|     ]
  160|     # Sort by candle_index, stable on file order for same-index multi-events
  161|     state_events.sort(key=lambda e: (int(e["candle_index"]), e["_ord"]))
  162| 
  163|     by_idx: dict[int, list[dict]] = defaultdict(list)
  164|     for e in state_events:
  165|         by_idx[int(e["candle_index"])].append(e)
  166| 
  167|     n_transitions = sum(1 for e in state_events if e["event"] == "STATE_TRANSITION")
  168|     n_resets = sum(1 for e in state_events if e["event"] == "RESET")
  169|     htf = gap = other = 0
  170|     reset_from: Counter = Counter()
  171|     pairs: Counter = Counter()
  172| 
  173|     for e in state_events:
  174|         if e["event"] == "STATE_TRANSITION":
  175|             pairs[(e.get("state_from"), e.get("state_to"))] += 1
  176|         elif e["event"] == "RESET":
  177|             reset_from[e.get("state_from") or "?"] += 1
  178|             reason = str(e.get("reason") or "")
  179|             if "HTF changed" in reason:
  180|                 htf += 1
  181|             elif "gap" in reason.lower() or "Session gap" in reason:
  182|                 gap += 1
  183|             else:
  184|                 other += 1
  185| 
  186|     cur = "RANGE"
  187|     enter: list[str] = []
  188|     exit_: list[str] = []
  189|     notes: list[str] = []
  190| 
  191|     max_event_idx = max(by_idx.keys()) if by_idx else -1
  192|     if max_event_idx >= n_bars:
  193|         notes.append(
  194|             f"WARNING: event candle_index max={max_event_idx} >= n_bars={n_bars}; "
  195|             "extra events ignored for bars beyond OHLCV length."
  196|         )
  197| 
  198|     skipped_stale_resets = 0
  199|     for i in range(n_bars):
  200|         enter.append(cur)
  201|         if i in by_idx:
  202|             for e in by_idx[i]:
  203|                 new_state = e["state_to"]
  204|                 # Honor the engine's AUTHORITATIVE state_from. reset_to_range emits
  205|                 # state_from = current_state.name (crt_engine_v2.py:1712), so a RESET whose
  206|                 # state_from disagrees with our running state is a reset the engine issued from a
  207|                 # DIFFERENT state than the one we are tracking — applying it would truncate a
  208|                 # still-active state. This is the EXPANSION drift root cause: an unguarded replay
  209|                 # lets a reset issued from RANGE/SWEEP cut a live EXPANSION, giving 3,060 vs the
  210|                 # authoritative state_distribution's 4,605. Guarding on state_from reproduces the
  211|                 # summary (EXPANSION 4,604). STATE_TRANSITION events are always applied (their
  212|                 # state_from is the pre-transition state by construction).
  213|                 if (
  214|                     e.get("event") == "RESET"
  215|                     and e.get("state_from") is not None
  216|                     and e.get("state_from") != cur
  217|                 ):
  218|                     skipped_stale_resets += 1
  219|                     continue
  220|                 # Defensive: only accept known state names
  221|                 if new_state not in ALL_STATES and new_state != "RANGE":
  222|                     notes.append(
  223|                         f"Unknown state_to={new_state!r} at candle_index={i}; applying anyway."
  224|                     )
  225|                 cur = str(new_state)
  226|         exit_.append(cur)
  227| 
  228|     if skipped_stale_resets:
  229|         notes.append(
  230|             f"Skipped {skipped_stale_resets} RESET event(s) whose state_from disagreed with the "
  231|             "reconstructed state (engine state_from is authoritative; these resets applied to a "
  232|             "state the engine was not in at that bar). This is what reconciles reconstructed "
  233|             "EXPANSION dwell with state_distribution."
  234|         )
  235| 
  236|     # If we never saw RESOLUTION in events as exit, note it
  237|     if "RESOLUTION" not in Counter(exit_) and any(
  238|         e.get("state_to") == "RESOLUTION" for e in state_events
  239|     ):
  240|         notes.append("RESOLUTION appeared in events but not in exit timeline (check ordering).")
  241| 
  242|     return EngineTimeline(
  243|         enter_states=enter,
  244|         exit_states=exit_,
  245|         n_bars=n_bars,
  246|         n_transitions=n_transitions,
  247|         n_resets=n_resets,
  248|         htf_resets=htf,
  249|         gap_resets=gap,
  250|         other_resets=other,
  251|         transition_pairs=pairs,
  252|         reset_from_counts=reset_from,
  253|         reconstruction_notes=notes,
  254|     )

### scripts.research.crt_state_confusion_matrix:build_engine_reset_map  (scripts/research/crt_state_confusion_matrix.py:598-622)
  598| def build_engine_reset_map(events: list[dict[str, Any]], n_bars: int) -> dict[int, str]:
  599|     """Raw candle_index → RESET reason, honoring the state_from guard.
  600| 
  601|     A RESET whose ``state_from`` disagrees with the running reconstructed
  602|     state is skipped (mirrors ``reconstruct_engine_timeline``'s guard) so the
  603|     injection map cannot desync from the engine timeline it's paired with.
  604|     """
  605|     engine_reset_by_idx: dict[int, str] = {}
  606|     cur = "RANGE"
  607|     by_idx: dict[int, list] = defaultdict(list)
  608|     for e in events:
  609|         if e.get("event") in ("STATE_TRANSITION", "RESET") and e.get("state_to"):
  610|             by_idx[int(e["candle_index"])].append(e)
  611|     for i in range(n_bars):
  612|         for e in by_idx.get(i, []):
  613|             if (
  614|                 e.get("event") == "RESET"
  615|                 and e.get("state_from") is not None
  616|                 and e.get("state_from") != cur
  617|             ):
  618|                 continue
  619|             if e.get("event") == "RESET":
  620|                 engine_reset_by_idx[i] = str(e.get("reason") or "engine_reset")
  621|             cur = str(e["state_to"])
  622|     return engine_reset_by_idx

### scripts.research.crt_state_confusion_matrix:build_engine_state_to_map  (scripts/research/crt_state_confusion_matrix.py:625-638)
  625| def build_engine_state_to_map(events: list[dict[str, Any]]) -> dict[int, str]:
  626|     """Raw candle_index → STATE_TRANSITION "FROM>TO" (last transition on bar wins).
  627| 
  628|     FROM is required so SWEEP→EXP inject cannot fire on a bare TO=EXPANSION.
  629|     """
  630|     engine_state_to_by_idx: dict[int, str] = {}
  631|     for e in events:
  632|         if e.get("event") != "STATE_TRANSITION" or not e.get("state_to"):
  633|             continue
  634|         ci = int(e["candle_index"])
  635|         fr = str(e.get("state_from") or "")
  636|         to = str(e["state_to"])
  637|         engine_state_to_by_idx[ci] = f"{fr}>{to}" if fr else to
  638|     return engine_state_to_by_idx

### scripts.research.crt_state_confusion_matrix:run_once  (scripts/research/crt_state_confusion_matrix.py:1146-1201)
 1146| def run_once(
 1147|     engine_ctx: PreparedEngineContext,
 1148|     *,
 1149|     config_path: Optional[Path] = None,
 1150|     engine_mode: str = "exit",
 1151|     injection: str = "none",
 1152|     htf_mode: str = "engine",
 1153|     instrument: str = "XAUUSD",
 1154|     candles_per_htf: Optional[int] = None,
 1155|     enriched: Optional[Any] = None,
 1156|     fp_cfg: Optional[dict] = None,
 1157|     max_episodes: int = 30,
 1158| ) -> tuple[ConfusionReport, dict[str, Any]]:
 1159|     """One resolver-config candidate against a fixed, pre-computed engine
 1160|     timeline. The reusable core behind both the CLI and the sweep driver.
 1161| 
 1162|     injection: one of INJECTION_MODES. ``"none"`` is config-only (the F-069
 1163|     program's primary metric); ``"full"`` matches the CLI's historical
 1164|     unconditional-injection default and is a diagnostic upper bound only.
 1165| 
 1166|     max_episodes: forwarded to ``build_confusion``. The CLI's historical
 1167|     default (30) is preserved unless the caller raises it — the sweep driver
 1168|     passes a high value so ``len(divergence_episodes)`` is a TRUE total, not
 1169|     a value silently capped by this default.
 1170|     """
 1171|     reset_map, state_to_map = _injection_maps_for_mode(
 1172|         injection, engine_ctx.engine_reset_by_idx, engine_ctx.engine_state_to_by_idx
 1173|     )
 1174|     res_states, source_indices, res_meta = build_resolver_timeline(
 1175|         engine_ctx.ohlcv_path,
 1176|         config_path,
 1177|         htf_mode=htf_mode,
 1178|         instrument=instrument,
 1179|         candles_per_htf=candles_per_htf,
 1180|         engine_reset_by_idx=reset_map,
 1181|         engine_state_to_by_idx=state_to_map,
 1182|         enriched=enriched,
 1183|         fp_cfg=fp_cfg,
 1184|     )
 1185|     res_meta["injection"] = injection
 1186| 
 1187|     engine_states = (
 1188|         engine_ctx.timeline.enter_states if engine_mode == "enter"
 1189|         else engine_ctx.timeline.exit_states
 1190|     )
 1191|     report = build_confusion(
 1192|         engine_states,
 1193|         res_states,
 1194|         source_indices,
 1195|         engine_mode=engine_mode,
 1196|         reference=engine_ctx.reference,
 1197|         engine_events=engine_ctx.events,
 1198|         max_episodes=max_episodes,
 1199|         resolution_sites=res_meta.get("resolution_sites"),
 1200|     )
 1201|     return report, res_meta
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.crt_state_confusion_matrix:_pct  scripts/research/crt_state_confusion_matrix.py:824  `def _pct(n: int, d: int) -> str:`
- scripts.research.crt_state_confusion_matrix:write_markdown  scripts/research/crt_state_confusion_matrix.py:828  `def write_markdown(`
- scripts.research.crt_state_confusion_matrix:write_json_artifact  scripts/research/crt_state_confusion_matrix.py:1038  `def write_json_artifact(`  - Machine-readable companion for later regression pins.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- scripts.research.crt_state_confusion_matrix:_injection_maps_for_mode  scripts/research/crt_state_confusion_matrix.py:647  `def _injection_maps_for_mode(`
- scripts.research.crt_state_confusion_matrix:build_resolver_timeline  scripts/research/crt_state_confusion_matrix.py:363  `def build_resolver_timeline(`  - Run FeaturePipeline + CRTStateResolver; return (states, source_indices, meta).
- scripts.research.crt_state_confusion_matrix:build_confusion  scripts/research/crt_state_confusion_matrix.py:688  `def build_confusion(`  - Align resolver bars to engine via source_indices; build matrix.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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


============================== PACKET D-0421 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0421 (tier D) - root scripts.research.crt_state_window_trace:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> trace_windows -> _engine_to_raw_offsets -> _frame_definition -> _parse_windows
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_state_window_trace:main  (scripts/research/crt_state_window_trace.py:295-337)
  295| def main() -> int:
  296|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  297|     ap.add_argument("--ohlcv", required=True, type=Path)
  298|     ap.add_argument("--events", required=True, type=Path)
  299|     ap.add_argument("--windows", required=True,
  300|                     help="comma-separated LO:HI raw candle-index ranges, e.g. 18007:18031,10782:10793")
  301|     ap.add_argument("--config", type=Path, default=None)
  302|     ap.add_argument("--injection", default="none", choices=_CM.INJECTION_MODES)
  303|     ap.add_argument("--engine-mode", default="exit", choices=("enter", "exit"))
  304|     ap.add_argument("--htf-mode", default="engine")
  305|     ap.add_argument("--instrument", default="XAUUSD")
  306|     ap.add_argument("--window-space", default="raw", choices=("raw", "engine"),
  307|                     help="index space of --windows. events.jsonl candle_index is ENGINE space; "
  308|                          "the resolver/FeaturePipeline index RAW rows. Not interchangeable.")
  309|     ap.add_argument("--json-out", type=Path, default=None)
  310|     args = ap.parse_args()
  311| 
  312|     for p in (args.ohlcv, args.events):
  313|         if not p.exists():
  314|             print(f"[FATAL] missing {p}")
  315|             return 2
  316| 
  317|     payload = trace_windows(
  318|         args.ohlcv, args.events, _parse_windows(args.windows),
  319|         config_path=args.config, injection=args.injection,
  320|         engine_mode=args.engine_mode, htf_mode=args.htf_mode,
  321|         instrument=args.instrument, window_space=args.window_space,
  322|     )
  323| 
  324|     for w in payload["windows"]:
  325|         print(f"\n  window {w['window_raw']}  bars={w['bars_in_window']} "
  326|               f"agree={w['bars_agree']} divergent={w['bars_divergent']}  codes={w['codes']}")
  327|         for r in w["rows"]:
  328|             flag = "  " if r["agree"] else "!="
  329|             code = r.get("divergence_code", "")
  330|             print(f"    {flag} idx={r['candle_index']:6d}  engine={r['engine_state']:16s}"
  331|                   f"resolver={r['resolver_state']:16s}{code}")
  332| 
  333|     if args.json_out:
  334|         args.json_out.parent.mkdir(parents=True, exist_ok=True)
  335|         args.json_out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  336|         print(f"\nwritten: {args.json_out}")
  337|     return 0

### scripts.research.crt_state_window_trace:trace_windows  (scripts/research/crt_state_window_trace.py:148-292)
  148| def trace_windows(
  149|     ohlcv_path: Path,
  150|     events_path: Path,
  151|     windows: list[tuple[int, int]],
  152|     *,
  153|     config_path: Path | None = None,
  154|     injection: str = "none",
  155|     engine_mode: str = "exit",
  156|     htf_mode: str = "engine",
  157|     instrument: str = "XAUUSD",
  158|     window_space: str = "raw",
  159| ) -> dict[str, Any]:
  160|     eng_to_raw = _engine_to_raw_offsets(events_path, ohlcv_path)
  161|     if window_space == "engine":
  162|         translated = []
  163|         for lo, hi in windows:
  164|             r_lo, r_hi = eng_to_raw.get(lo), eng_to_raw.get(hi)
  165|             if r_lo is None or r_hi is None:
  166|                 raise ValueError(
  167|                     f"engine-space window {lo}:{hi} has no timestamp join to a raw row "
  168|                     f"(lo->{r_lo}, hi->{r_hi}); quote it in raw space instead"
  169|                 )
  170|             translated.append((r_lo, r_hi))
  171|         windows_raw = translated
  172|     else:
  173|         windows_raw = list(windows)
  174| 
  175|     ctx = _CM.prepare_engine_context(ohlcv_path, events_path)
  176|     reset_map, state_to_map = _CM._injection_maps_for_mode(
  177|         injection, ctx.engine_reset_by_idx, ctx.engine_state_to_by_idx
  178|     )
  179|     res_states, source_indices, res_meta = _CM.build_resolver_timeline(
  180|         ohlcv_path,
  181|         config_path,
  182|         htf_mode=htf_mode,
  183|         instrument=instrument,
  184|         engine_reset_by_idx=reset_map,
  185|         engine_state_to_by_idx=state_to_map,
  186|     )
  187|     engine_states = (
  188|         ctx.timeline.enter_states if engine_mode == "enter" else ctx.timeline.exit_states
  189|     )
  190| 
  191|     # Alignment — mirrors crt_state_confusion_matrix.build_confusion:616-620 exactly.
  192|     pair_by_idx: dict[int, tuple[str, str]] = {}
  193|     for res_i, src_i in enumerate(source_indices):
  194|         if 0 <= src_i < len(engine_states):
  195|             pair_by_idx[src_i] = (engine_states[src_i], res_states[res_i])
  196| 
  197|     # State marginals over the WHOLE aligned corpus, not the windows. The power gate in
  198|     # classify_mismatch asks "how often does the engine reach this state at all", which
  199|     # is a corpus property; computing it per-window would make every cell look starved.
  200|     marginals: dict[str, tuple[int, int, int]] = {}
  201|     for eng, res in pair_by_idx.values():
  202|         e_n, r_n, tp = marginals.get(eng, (0, 0, 0))
  203|         marginals[eng] = (e_n + 1, r_n, tp + (1 if eng == res else 0))
  204|     for eng, res in pair_by_idx.values():
  205|         e_n, r_n, tp = marginals.get(res, (0, 0, 0))
  206|         marginals[res] = (e_n, r_n + 1, tp)
  207| 
  208|     # The classifier's A-/C- branches are DECLARED allowlists, not inference: C-GEOMETRY
  209|     # fires only for pairs in `known_geometry_divergent_pairs`, B-NO-COUNTERPART only for
  210|     # names in `engine_only_threshold_names`. Running with an empty context therefore
  211|     # collapses almost everything to D-UNKNOWN and would look like a taxonomy gap when it
  212|     # is really an under-configured run -- which is exactly what the first execution of
  213|     # this script produced. Reuse crt_parity_report's canonical sets; do not re-author them.
  214|     mm_ctx = _CL.MismatchContext(
  215|         state_marginals=marginals,
  216|         engine_only_threshold_names=_CR.ENGINE_ONLY_THRESHOLD_NAMES,
  217|         known_geometry_divergent_pairs=_CR.KNOWN_GEOMETRY_DIVERGENT_PAIRS,
  218|     )
  219| 
  220|     reason_by_idx: dict[int, str] = {}
  221|     for ev in ctx.events:
  222|         if ev.get("event") == "STATE_TRANSITION" and ev.get("reason"):
  223|             reason_by_idx[int(ev["candle_index"])] = str(ev["reason"])
  224| 
  225|     out_windows = []
  226|     for lo, hi in windows_raw:
  227|         rows = []
  228|         for idx in range(lo, hi + 1):
  229|             if idx not in pair_by_idx:
  230|                 continue
  231|             eng, res = pair_by_idx[idx]
  232|             agree = eng == res
  233|             row: dict[str, Any] = {
  234|                 "candle_index": idx,
  235|                 "engine_state": eng,
  236|                 "resolver_state": res,
  237|                 "agree": agree,
  238|             }
  239|             if (reason := reason_by_idx.get(idx)) is not None:
  240|                 row["engine_transition_reason"] = reason
  241|             if not agree:
  242|                 cl = _CL.classify_mismatch(
  243|                     eng, res,
  244|                     {"engine_transition_reason": reason_by_idx.get(idx)},
  245|                     mm_ctx,
  246|                 )
  247|                 row["divergence_code"] = cl.code
  248|                 row["divergence_category"] = cl.category
  249|                 row["divergence_summary"] = cl.summary
  250|             rows.append(row)
  251|         n_div = sum(1 for r in rows if not r["agree"])
  252|         out_windows.append({
  253|             "window_raw": f"{lo}:{hi}",
  254|             "bars_in_window": len(rows),
  255|             "bars_agree": len(rows) - n_div,
  256|             "bars_divergent": n_div,
  257|             "codes": sorted({r["divergence_code"] for r in rows if not r["agree"]}),
  258|             "rows": rows,
  259|         })
  260| 
  261|     return {
  262|         "authority": "observation_only",
  263|         "economic_claims_allowed": False,
  264|         "engine_run": str(events_path.parent).replace("\\", "/"),
  265|         "engine_mode": engine_mode,
  266|         "injection": injection,
  267|         "frame": _frame_definition(ohlcv_path, source_indices),
  268|         "aligned_bars_total": len(pair_by_idx),
  269|         "window_space_requested": window_space,
  270|         "engine_to_raw_offset_measured": (
  271|             sorted({r - e for e, r in eng_to_raw.items()})
  272|         ),
  273|         "taxonomy_members": list(_CL.CATEGORY_PRECEDENCE),
  274|         "classifier_context_source": (
  275|             "crt_parity_report.ENGINE_ONLY_THRESHOLD_NAMES + "
  276|             "KNOWN_GEOMETRY_DIVERGENT_PAIRS (canonical, not re-authored here)"
  277|         ),
  278|         "retest_cascade_note": _CR.RETEST_CASCADE_NOTE,
  279|         "d_unknown_caveat": (
  280|             "D-UNKNOWN is the classifier's explicit fallthrough (\"investigated, never "
  281|             "left silently unlabeled\"), NOT proof the taxonomy lacks a member. RETEST in "
  282|             "particular is a DELIBERATE exclusion from the geometry set -- see "
  283|             "retest_cascade_note -- so a RETEST D-UNKNOWN is a recorded choice, not a gap."
  284|         ),
  285|         "resolver_meta": res_meta,
  286|         "windows": out_windows,
  287|         "scope_caveat": (
  288|             "engine_state and resolver_state are DIFFERENT CONSTRUCTIONS, not two "
  289|             "measurements of one thing (F-069: 88.16% agreement, EXPANSION recall "
  290|             "10.77%). Divergence is expected and is the subject, not an error."
  291|         ),
  292|     }

### scripts.research.crt_state_window_trace:_engine_to_raw_offsets  (scripts/research/crt_state_window_trace.py:113-145)
  113| def _engine_to_raw_offsets(events_path: Path, ohlcv_path: Path) -> dict[int, int]:
  114|     """engine `candle_index` -> raw OHLCV row, by timestamp join.
  115| 
  116|     TWO INDEX SPACES EXIST AND THEY ARE NOT INTERCHANGEABLE. An events.jsonl
  117|     `candle_index` comes from `process_candle`'s internal counter; the resolver and
  118|     FeaturePipeline index raw CSV rows. `crt_state_confusion_matrix.remap_event_indices_
  119|     to_ohlcv` already handles this internally, so its OUTPUT is raw-space -- which means a
  120|     window quoted from a raw reading of events.jsonl is in the WRONG space for slicing it.
  121|     That is a live footgun (it produced a silently wrong first run of this tool), so the
  122|     space is an explicit argument here rather than an assumption.
  123| 
  124|     NOTE the offset is measured per run, never assumed: `remap_event_indices_to_ohlcv`'s
  125|     docstring states "a constant +74 offset" for XAUUSD M15 MT5, but the 2026-08-15
  126|     g001_baseline_f074on run measures **+62** (6,991 events; 121 further events at +0).
  127|     The docstring figure is stale; this function reads the actual join.
  128|     """
  129|     import pandas as pd
  130| 
  131|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  132|     df = _corpus_load(ohlcv_path, sequence_check=False).frame()
  133|     df.columns = [c.lower() for c in df.columns]
  134|     ts_col = "timestamp" if "timestamp" in df.columns else "time"
  135|     df[ts_col] = pd.to_datetime(df[ts_col])
  136|     ts_to_raw = {pd.Timestamp(t): i for i, t in enumerate(df[ts_col])}
  137|     out: dict[int, int] = {}
  138|     for line in events_path.read_text(encoding="utf-8").splitlines():
  139|         if not line.strip():
  140|             continue
  141|         e = json.loads(line)
  142|         raw = ts_to_raw.get(pd.Timestamp(e["timestamp"]))
  143|         if raw is not None and e.get("candle_index") is not None:
  144|             out[int(e["candle_index"])] = int(raw)
  145|     return out

### scripts.research.crt_state_window_trace:_frame_definition  (scripts/research/crt_state_window_trace.py:84-110)
   84| def _frame_definition(ohlcv_path: Path, source_indices: list[int]) -> dict[str, Any]:
   85|     """Record WHICH denominator every count in this file belongs to.
   86| 
   87|     Four different bar counts circulate for XAUUSD M15 and they are all correct for
   88|     their own frame; leaving that implicit is how a holdout gets cut against the wrong
   89|     one. Written explicitly so it cannot be misread.
   90|     """
   91|     import pandas as pd
   92| 
   93|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   94|     raw_n = len(_corpus_load(ohlcv_path, sequence_check=False).frame(usecols=[0]))
   95|     first_pos = source_indices[0] if source_indices else None
   96|     return {
   97|         "raw_corpus_bars": raw_n,
   98|         "raw_corpus_path": str(ohlcv_path).replace("\\", "/"),
   99|         "warmup_dropped": first_pos,
  100|         "resolver_frame_bars": len(source_indices),
  101|         "note": (
  102|             "raw_corpus_bars is the only bar count for the FILE. The resolver frame is "
  103|             "shorter because FeaturePipeline.finalize() drops a warmup head. A third "
  104|             "figure (the oracle scan frame) subtracts a further forward-label horizon "
  105|             "and is NOT used here. SEPARATELY from bar COUNTS there are two bar INDEX "
  106|             "SPACES: an events.jsonl `candle_index` is the engine's own process_candle "
  107|             "counter, NOT a raw CSV row -- see engine_to_raw_offset_measured. Conflating "
  108|             "the two silently slices the wrong bars."
  109|         ),
  110|     }

### scripts.research.crt_state_window_trace:_parse_windows  (scripts/research/crt_state_window_trace.py:66-81)
   66| def _parse_windows(spec: str) -> list[tuple[int, int]]:
   67|     out: list[tuple[int, int]] = []
   68|     for chunk in spec.split(","):
   69|         chunk = chunk.strip()
   70|         if not chunk:
   71|             continue
   72|         lo, _, hi = chunk.partition(":")
   73|         if not hi:
   74|             raise ValueError(f"window {chunk!r} must be LO:HI")
   75|         a, b = int(lo), int(hi)
   76|         if b < a:
   77|             raise ValueError(f"window {chunk!r} has HI < LO")
   78|         out.append((a, b))
   79|     if not out:
   80|         raise ValueError("no windows parsed")
   81|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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

