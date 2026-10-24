
============================== PACKET B-0385 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0385 (tier B) - root research.xau_metals_protocol:assert_control_acceptance
- Intended behaviour (spec):
  [research.xau_metals_protocol] (authority: src/research/xau_metals_protocol.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - xau_metals_protocol.py ====================== Loader + pure helpers for **xau_metals_protocol_v1** (pre-registered).
  - Frozen BEFORE re-measurement. Changing economics requires a new protocol_id and a new JSON file — do not mutate v1 constants in place after OOS is seen.
  - Authority: research-only. Does not wire live spine.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_control_acceptance -> primary_usd [i] -> sensitivity_usd_grid [i]
- Called from: scripts.research.rerun_xau_metals_m4:main, scripts.research.run_xau_metals_protocol_v1:_sensitivity_top, scripts.research.run_xau_metals_protocol_v1:apply_costs, scripts.research.run_xau_metals_protocol_v1:assign_arms

CODE (only these functions are under review; STUBS are context only)
### research.xau_metals_protocol:assert_control_acceptance  (src/research/xau_metals_protocol.py:193-208)
  193| def assert_control_acceptance(
  194|     *,
  195|     in_top: Sequence[bool],
  196|     in_random: Sequence[bool],
  197|     splits: Sequence[str],
  198| ) -> None:
  199|     """Pure acceptance check used by tests and runners."""
  200|     if len(in_top) != len(in_random) or len(in_top) != len(splits):
  201|         raise ProtocolError("length mismatch")
  202|     if sum(in_random) != sum(in_top):
  203|         raise ProtocolError("total size-match failed")
  204|     for split in ("train", "oos"):
  205|         t = sum(1 for i, s in enumerate(splits) if s == split and in_top[i])
  206|         r = sum(1 for i, s in enumerate(splits) if s == split and in_random[i])
  207|         if t != r:
  208|             raise ProtocolError(f"split {split} size-match failed t={t} r={r}")

### research.xau_metals_protocol:sensitivity_usd_grid  (src/research/xau_metals_protocol.py:216-223)
  216| def sensitivity_usd_grid(protocol: Optional[dict] = None) -> list[float]:
  217|     proto = protocol or load_protocol()
  218|     return [
  219|         float(x)
  220|         for x in proto["cost_model"]["sensitivity_pre_registered"][
  221|             "usd_round_trip_grid"
  222|         ]
  223|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- research.xau_metals_protocol:load_protocol  src/research/xau_metals_protocol.py:33  `def load_protocol(path: str | None = None) -> dict[str, Any]:`
TRIVIAL (omitted, <= 4 lines): primary_usd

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


============================== PACKET B-0386 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0386 (tier B) - root research.zone_label_audit:honest_outcome
- Intended behaviour (spec):
  [research.zone_label_audit] (authority: src/research/zone_label_audit.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - zone_label_audit.py — F-041B Phase-5 ZoneGate label-provenance audit (MEASURE-ONLY).
  - Answers the deferred F-041 Go/No-Go: are the stored `models/zone_registry.json` zone labels (~98% SL-hit / 6-of-8 negative mean_rr) HONEST intrabar_fixed outcomes, or an artifact inherited from `opportunities.jsonl` (the stream F-022 found only 36.8% self-consistent)? And, on honestly re-derived outcomes, does any zone's geometry separate positive expectancy at all?
  - DISCIPLINE (the #1 methodological risk — isolate contamination from re-partition drift): * Stored labels were computed under the ORIGINAL seeded KMeans membership (discover_zones.py). The honest relabel therefore runs over the SAME reconstructed membership — a delta then means label contamination, never re-clustering. * Membership identity is PROVEN, not assumed, by a tiered gate (`verify_membership`): reproducing the stored per-zone (mean_rr, sl_hit_rate) from the reconstructed members using the ORIGINAL labels rules out a permuted partition without needing a historical member-hash. * Runtime
  - Authority: research/docs + governance-hygiene only (§6.5). The live gate is purely geometric and never reads these labels (F-036 NON_PIVOTAL); this audit grants ZoneGate no production authority.
  - Pure logic module — all file I/O lives in the thin driver `scripts/research/zone_label_audit.py`. Exit truth is the UNCHANGED `research.measurement.forward_walk(exit_model="intrabar_fixed")`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): honest_outcome -> verify_membership [i] -> _label_stats -> assignment_parity [i] -> runtime_assignment -> audit_zones [i] -> net_r -> _bootstrap_ci
- Called from: scripts.analysis.zone_assignment_parity_probe:main, scripts.research.gate0_tn_env_feasibility:main, scripts.research.rr_l3_label_generation:_honest_net_r, scripts.research.zone_label_audit:main
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF

CODE (only these functions are under review; STUBS are context only)
### research.zone_label_audit:honest_outcome  (src/research/zone_label_audit.py:66-96)
   66| def honest_outcome(opp: dict, candles, ts_to_idx) -> object | None:
   67|     """Re-derive one opportunity's HONEST outcome via forward_walk(intrabar_fixed).
   68| 
   69|     Mirrors the proven extraction in scripts/analysis/bnbusdt_trade_anatomy.py:derive_row —
   70|     Signal(sl_atr_mult=1.0, tp_atr_mult=|tp-entry|/risk, atr=risk). Returns None when the
   71|     opportunity has no matching candle or no forward bars (caller counts the skip).
   72|     """
   73|     ts = str(opp["timestamp"]).replace("T", " ").strip()
   74|     idx = ts_to_idx.get(ts)
   75|     if idx is None:
   76|         return None
   77|     direction = str(opp["direction"]).lower()
   78|     if direction not in ("long", "short"):
   79|         return None
   80|     entry = float(opp["entry"])
   81|     sl = float(opp["sl"])
   82|     if "tp" not in opp:
   83|         return None
   84|     tp = float(opp["tp"])
   85|     risk = abs(entry - sl)
   86|     if risk <= 0:
   87|         return None
   88|     future = candles[idx + 1: idx + 1 + MAX_FORWARD]
   89|     if not future:
   90|         return None
   91|     sig = Signal(
   92|         instrument=str(opp.get("instrument", "")), timestamp=candles[idx].timestamp,
   93|         entry_index=idx, direction=direction, entry=entry,
   94|         sl_atr_mult=1.0, tp_atr_mult=abs(tp - entry) / risk, atr=risk,
   95|     )
   96|     return forward_walk(sig, future, max_forward=MAX_FORWARD, exit_model="intrabar_fixed")

### research.zone_label_audit:verify_membership  (src/research/zone_label_audit.py:129-180)
  129| def verify_membership(stored_zones: list[dict],
  130|                       reconstructed: list[list[int]],
  131|                       outcomes: list[str], rrs: list[float]) -> dict:
  132|     """Tiered proof that the reconstructed KMeans partition IS the one that made the stored labels.
  133| 
  134|     reconstructed[c] = list of record-indices in reconstructed cluster c.
  135|     Returns {counts_match, stats_reproduced, hash_available, hash_match, status,
  136|              mapping:{reconstructed_cluster -> stored_zone_index}, detail:[...]}.
  137| 
  138|     status: VERIFIED (counts match AND stored (mean_rr, sl_hit_rate) reproduce from the ORIGINAL
  139|     labels on the reconstructed members) · PARTIALLY_VERIFIED (counts only) · FAILED (count multiset
  140|     mismatch → caller halts, no verdict). Distinct stored sizes give a clean sorted-n bijection; a
  141|     permuted partition reproduces counts but NOT the per-zone stats ⇒ cannot reach VERIFIED.
  142|     """
  143|     stored = [{"zone_id": z.get("id", f"zone_{k}"),
  144|                "n": int(z.get("meta", {}).get("n_samples", 0)),
  145|                "mean_rr": z.get("meta", {}).get("mean_rr"),
  146|                "sl": z.get("meta", {}).get("sl_hit_rate"),
  147|                "idx": k} for k, z in enumerate(stored_zones)]
  148|     recon = [{"members": m, "n": len(m)} for m in reconstructed]
  149|     for r in recon:
  150|         r["n_rr_sl"] = _label_stats(r["members"], outcomes, rrs)
  151| 
  152|     counts_match = sorted(s["n"] for s in stored) == sorted(r["n"] for r in recon)
  153|     # Bijection by sorted-n (stored sizes are distinct); greedy nearest if counts diverge.
  154|     mapping: dict[int, int] = {}
  155|     detail = []
  156|     stats_reproduced = counts_match and len(stored) == len(recon)
  157|     stored_by_n = sorted(stored, key=lambda s: s["n"])
  158|     recon_by_n = sorted(range(len(recon)), key=lambda c: recon[c]["n"])
  159|     for s, c in zip(stored_by_n, recon_by_n):
  160|         mapping[c] = s["idx"]
  161|         rn, rmean, rsl = recon[c]["n_rr_sl"]
  162|         n_ok = (rn == s["n"])
  163|         mean_ok = (s["mean_rr"] is not None and abs(rmean - float(s["mean_rr"])) <= 5e-4)
  164|         sl_ok = (s["sl"] is not None and abs(rsl - float(s["sl"])) <= 5e-4)
  165|         if not (n_ok and mean_ok and sl_ok):
  166|             stats_reproduced = False
  167|         detail.append({"stored_zone": s["zone_id"], "stored_n": s["n"], "recon_n": rn,
  168|                        "stored_mean_rr": s["mean_rr"], "recon_mean_rr": rmean,
  169|                        "stored_sl": s["sl"], "recon_sl": rsl,
  170|                        "n_ok": n_ok, "mean_ok": mean_ok, "sl_ok": sl_ok})
  171| 
  172|     if not counts_match:
  173|         status = "FAILED"
  174|     elif stats_reproduced:
  175|         status = "VERIFIED"
  176|     else:
  177|         status = "PARTIALLY_VERIFIED"
  178|     return {"counts_match": counts_match, "stats_reproduced": stats_reproduced,
  179|             "hash_available": False, "hash_match": None, "status": status,
  180|             "mapping": mapping, "detail": detail}

### research.zone_label_audit:_label_stats  (src/research/zone_label_audit.py:119-126)
  119| def _label_stats(indices: list[int], outcomes: list[str], rrs: list[float]) -> tuple[int, float, float]:
  120|     """(n, mean_rr, sl_hit_rate) computed from the ORIGINAL opportunity labels."""
  121|     n = len(indices)
  122|     if n == 0:
  123|         return (0, 0.0, 0.0)
  124|     mean_rr = sum(rrs[i] for i in indices) / n
  125|     sl = sum(1 for i in indices if outcomes[i] == "SL_HIT") / n
  126|     return (n, round(mean_rr, 4), round(sl, 4))

### research.zone_label_audit:assignment_parity  (src/research/zone_label_audit.py:206-236)
  206| def assignment_parity(vectors: list[list[float]], recon_assign: list[int],
  207|                       zones: list[dict], mapping: dict[int, int]) -> dict:
  208|     """Fraction of members whose reconstructed-KMeans zone == runtime-Gaussian zone.
  209| 
  210|     `mapping` translates a reconstructed cluster index → stored-zone index so the two partitions
  211|     are compared in the same label space.
  212| 
  213|     EXPECTED TO BE LOW — explained 2026-07-22, do not read a low value as a defect. The two
  214|     sides are built on near-disjoint information: KMeans is squared-Euclidean over all 38 RAW
  215|     unnormalised dims, while the Gaussian divides by a global sigma and zero-weights 13 dims.
  216|     Those 13 zeroed dims carry **99.9983%** of the variance driving the KMeans objective
  217|     (`volume` alone 97.58%), so KMeans effectively partitions by volume/price level while the
  218|     runtime scores candle shape. Judge any value against the majority-class baseline (0.3264
  219|     on BNBUSDT), not 1/k. Measured decomposition:
  220|     `docs/analysis/zone-assignment-parity.LATEST.json`.
  221|     """
  222|     n = len(vectors)
  223|     agree = 0
  224|     per_zone_total: dict[int, int] = {}
  225|     per_zone_agree: dict[int, int] = {}
  226|     for k in range(n):
  227|         stored_zone = mapping.get(recon_assign[k], -1)
  228|         rt = runtime_assignment(vectors[k], zones)
  229|         per_zone_total[stored_zone] = per_zone_total.get(stored_zone, 0) + 1
  230|         if rt == stored_zone:
  231|             agree += 1
  232|             per_zone_agree[stored_zone] = per_zone_agree.get(stored_zone, 0) + 1
  233|     overall = agree / n if n else 0.0
  234|     per_zone = {str(z): round(per_zone_agree.get(z, 0) / per_zone_total[z], 4)
  235|                 for z in sorted(per_zone_total)}
  236|     return {"overall": round(overall, 4), "per_zone": per_zone, "n": n}

### research.zone_label_audit:runtime_assignment  (src/research/zone_label_audit.py:184-203)
  184| def runtime_assignment(vec38: list[float], zones: list[dict]) -> int:
  185|     """Argmax weighted-Gaussian zone index (`compute_gaussian_score`).
  186| 
  187|     CORRECTED 2026-07-22 — previously documented as "exactly how the live gate
  188|     partitions". It is not: the live spine consumes only `top_scores` and **never assigns
  189|     a zone at all** (see the note in `engines.live_engine.BitNetZoneGate.check`; the real
  190|     decision is `compute_weighted_cluster_score(top_scores) >= feature_cluster_similarity_cluster_threshold` in
  191|     `engines.zone_cluster_score`). `best_zone_id` is telemetry. This argmax is therefore a
  192|     *hypothetical* partition used for the parity diagnostic below — no decision path acts
  193|     on it, which is why low parity is a governance observation and not a runtime risk.
  194| 
  195|     Note also "38-dim" in the section header is loose: the vector is 38-slot but only ~25
  196|     dims are active (13 carry zero weight in the registry).
  197|     """
  198|     best_i, best_s = -1, -1.0
  199|     for i, z in enumerate(zones):
  200|         s = compute_gaussian_score(vec38, z)
  201|         if s > best_s:
  202|             best_s, best_i = s, i
  203|     return best_i

### research.zone_label_audit:audit_zones  (src/research/zone_label_audit.py:240-268)
  240| def audit_zones(reconstructed: list[list[int]], mapping: dict[int, int],
  241|                 stored_zones: list[dict], honest: list[object | None]) -> list[ZoneAudit]:
  242|     """Per stored-zone: stored vs HONEST sl_hit_rate + net-of-cost expectancy (bootstrap CI)."""
  243|     audits: list[ZoneAudit] = []
  244|     for c, members in enumerate(reconstructed):
  245|         stored_idx = mapping.get(c)
  246|         if stored_idx is None:
  247|             continue
  248|         z = stored_zones[stored_idx]
  249|         meta = z.get("meta", {})
  250|         outs = [honest[i] for i in members if honest[i] is not None]
  251|         n = len(outs)
  252|         honest_sl = sum(1 for o in outs if o.outcome == "SL_HIT") / n if n else 0.0
  253|         stored_sl = meta.get("sl_hit_rate")
  254|         if n >= MIN_N:
  255|             nets = [net_r(o) for o in outs]
  256|             exp = round(_stats.fmean(nets), 6)
  257|             lo, hi = _bootstrap_ci(nets)
  258|             suff = "SUFFICIENT"
  259|         else:
  260|             exp, lo, hi, suff = None, None, None, "INSUFFICIENT"
  261|         audits.append(ZoneAudit(
  262|             zone_id=z.get("id", f"zone_{stored_idx}"), n=n,
  263|             stored_sl_rate=stored_sl, honest_sl_rate=round(honest_sl, 4),
  264|             sl_delta=(round(honest_sl - float(stored_sl), 4) if stored_sl is not None else None),
  265|             stored_mean_rr=meta.get("mean_rr"), honest_expectancy=exp,
  266|             ci_low=lo, ci_high=hi, sufficiency=suff,
  267|         ))
  268|     return audits

### research.zone_label_audit:net_r  (src/research/zone_label_audit.py:58-63)
   58| def net_r(outcome) -> float:
   59|     """Net-of-cost realized R for one honest Outcome (12 bps expressed in R via entry/risk)."""
   60|     sig = outcome.signal
   61|     risk = sig.sl_atr_mult * sig.atr
   62|     cost_r = COST_RT * sig.entry / risk if risk > 0 else 0.0
   63|     return outcome.rr_achieved - cost_r

### research.zone_label_audit:_bootstrap_ci  (src/research/zone_label_audit.py:99-115)
   99| def _bootstrap_ci(values: list[float], *, iters: int = BOOT_ITERS,
  100|                   seed: int = BOOT_SEED, alpha: float = 0.05) -> tuple[float, float]:
  101|     """Percentile bootstrap CI for the MEAN of `values` (heavy-tailed R → no normal approx)."""
  102|     n = len(values)
  103|     if n == 0:
  104|         return (float("nan"), float("nan"))
  105|     rng = random.Random(seed)
  106|     means = []
  107|     for _ in range(iters):
  108|         s = 0.0
  109|         for _ in range(n):
  110|             s += values[rng.randrange(n)]
  111|         means.append(s / n)
  112|     means.sort()
  113|     lo = means[int((alpha / 2) * iters)]
  114|     hi = means[min(iters - 1, int((1 - alpha / 2) * iters))]
  115|     return (round(lo, 6), round(hi, 6))
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- bitnet.zone_cosine_searcher:compute_gaussian_score  src/bitnet/zone_cosine_searcher.py:222  `def compute_gaussian_score(`  - Score a feature vector against a zone dict loaded from zone_registry.json.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0387 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0387 (tier B) - root research.zone_label_audit:classify_verdict
- Intended behaviour (spec):
  [research.zone_label_audit] (authority: src/research/zone_label_audit.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - zone_label_audit.py — F-041B Phase-5 ZoneGate label-provenance audit (MEASURE-ONLY).
  - Answers the deferred F-041 Go/No-Go: are the stored `models/zone_registry.json` zone labels (~98% SL-hit / 6-of-8 negative mean_rr) HONEST intrabar_fixed outcomes, or an artifact inherited from `opportunities.jsonl` (the stream F-022 found only 36.8% self-consistent)? And, on honestly re-derived outcomes, does any zone's geometry separate positive expectancy at all?
  - DISCIPLINE (the #1 methodological risk — isolate contamination from re-partition drift): * Stored labels were computed under the ORIGINAL seeded KMeans membership (discover_zones.py). The honest relabel therefore runs over the SAME reconstructed membership — a delta then means label contamination, never re-clustering. * Membership identity is PROVEN, not assumed, by a tiered gate (`verify_membership`): reproducing the stored per-zone (mean_rr, sl_hit_rate) from the reconstructed members using the ORIGINAL labels rules out a permuted partition without needing a historical member-hash. * Runtime
  - Authority: research/docs + governance-hygiene only (§6.5). The live gate is purely geometric and never reads these labels (F-036 NON_PIVOTAL); this audit grants ZoneGate no production authority.
  - Pure logic module — all file I/O lives in the thin driver `scripts/research/zone_label_audit.py`. Exit truth is the UNCHANGED `research.measurement.forward_walk(exit_model="intrabar_fixed")`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_verdict -> build_report [i]
- Called from: scripts.research.zone_label_audit:main
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF

CODE (only these functions are under review; STUBS are context only)
### research.zone_label_audit:classify_verdict  (src/research/zone_label_audit.py:271-303)
  271| def classify_verdict(audits: list[ZoneAudit], membership_status: str) -> dict:
  272|     """Pre-registered verdict from the per-zone audits (E-001; thresholds frozen above).
  273| 
  274|     CONTAMINATED     — any zone |sl_delta| > 0.10  OR  honest expectancy sign flips vs stored mean_rr
  275|     HONEST_NO_EDGE   — labels survive AND no well-powered zone clears net E>0
  276|     HONEST_EDGE      — a well-powered zone clears net E>0 (→ route to M4, do NOT promote here)
  277|     HONEST_INSUFFICIENT reported per-zone (n<MIN_N) — excluded from the NO_EDGE/EDGE decision.
  278|     """
  279|     powered = [a for a in audits if a.sufficiency == "SUFFICIENT"]
  280|     contaminated = any(a.sl_delta is not None and abs(a.sl_delta) > CONTAM_SL_DELTA for a in powered)
  281|     sign_flip = any(
  282|         a.honest_expectancy is not None and a.stored_mean_rr is not None
  283|         and (a.honest_expectancy > 0) != (float(a.stored_mean_rr) > 0)
  284|         and abs(a.honest_expectancy) > 1e-6 and abs(float(a.stored_mean_rr)) > 1e-6
  285|         for a in powered
  286|     )
  287|     edge_zones = [a.zone_id for a in powered
  288|                   if a.honest_expectancy is not None and a.ci_low is not None and a.ci_low > 0]
  289|     if contaminated or sign_flip:
  290|         verdict = "CONTAMINATED"
  291|     elif edge_zones:
  292|         verdict = "HONEST_EDGE"
  293|     else:
  294|         verdict = "HONEST_NO_EDGE"
  295|     return {
  296|         "verdict": verdict,
  297|         "membership_status": membership_status,
  298|         "contaminated_by_sl_delta": contaminated,
  299|         "contaminated_by_sign_flip": sign_flip,
  300|         "edge_zones": edge_zones,
  301|         "n_powered_zones": len(powered),
  302|         "n_insufficient_zones": len(audits) - len(powered),
  303|     }

### research.zone_label_audit:build_report  (src/research/zone_label_audit.py:306-325)
  306| def build_report(*, instrument: str, source_opportunities: str, registry_path: str,
  307|                  membership: dict, parity: dict, audits: list[ZoneAudit],
  308|                  verdict: dict, skips: dict, n_records: int) -> dict:
  309|     """Assemble the deterministic report dict written by the driver."""
  310|     return {
  311|         "audit": "F-041B ZoneGate label-provenance (Phase-5)",
  312|         "authority": "research/docs + governance-hygiene only (CLAUDE.md §6.5); grants no G001 authority",
  313|         "instrument": instrument,
  314|         "source_opportunities": source_opportunities,
  315|         "registry_path": registry_path,
  316|         "n_records": n_records,
  317|         "skips": skips,
  318|         "exit_model": "intrabar_fixed",
  319|         "cost_round_trip": COST_RT,
  320|         "min_n": MIN_N,
  321|         "membership_verification": membership,
  322|         "assignment_parity": parity,
  323|         "zones": [asdict(a) for a in audits],
  324|         "verdict": verdict,
  325|     }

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


============================== PACKET B-0388 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0388 (tier B) - root research.zone_mapping.boundary_hypothesis_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.boundary_hypothesis_eval] (authority: src/research/zone_mapping/boundary_hypothesis_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Geometry-boundary hypothesis test.
  - H1: DISPLACEMENT is enriched near zone *boundaries* (small best−second margin), not near zone *centers* (large margin / high center similarity).
  - H2: Under CRT-context conditioning (esp. SWEEP), margin explains DISPLACEMENT better than cluster_score — which can invert (high score → lower hit rate).
  - Measures -------- margin = best_zone_score − second_best_score (from top-2 Gaussian similarities) cluster_score = EngineRunner hard-path cluster aggregate
  - - Mean margin / score for DISPLACEMENT bars vs non-DISPLACEMENT - Same for DISPLACEMENT *starts* - Quintile enrichment: P(DISPLACEMENT | margin quintile) vs P(DISPLACEMENT | score quintile) - Conditioned on crt_state ∈ {RANGE, SWEEP, ALL} - Rank-style lift: top-20% lowest margin vs top-20% highest cluster_score
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _bin_index -> _mean [i] -> _top_frac_hit_rate [i] -> boundary_eval_to_markdown [i] -> _fmt
- Called from: research.zone_mapping.boundary_hypothesis_eval:_enrichment_table, research.zone_mapping.boundary_hypothesis_eval:evaluate_boundary_hypothesis, scripts.research.build_boundary_hypothesis_eval:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.boundary_hypothesis_eval:_bin_index  (src/research/zone_mapping/boundary_hypothesis_eval.py:59-64)
   59| def _bin_index(x: float, edges: Sequence[float]) -> int:
   60|     # last bin inclusive on right
   61|     for i in range(len(edges) - 1):
   62|         if edges[i] <= x < edges[i + 1]:
   63|             return i
   64|     return len(edges) - 2

### research.zone_mapping.boundary_hypothesis_eval:_top_frac_hit_rate  (src/research/zone_mapping/boundary_hypothesis_eval.py:155-185)
  155| def _top_frac_hit_rate(
  156|     labels: Sequence[BarJointLabel],
  157|     positive: Sequence[bool],
  158|     *,
  159|     feature: str,
  160|     frac: float = 0.2,
  161|     lowest: bool = True,
  162| ) -> dict[str, Any]:
  163|     """Hit rate in the extreme fraction of the feature distribution."""
  164|     n = len(labels)
  165|     if n == 0:
  166|         return {"n": 0, "hit_rate": None}
  167|     indexed = []
  168|     for i, lab in enumerate(labels):
  169|         v = lab.margin_best_second if feature == "margin_best_second" else lab.cluster_score
  170|         indexed.append((v, bool(positive[i])))
  171|     indexed.sort(key=lambda t: t[0], reverse=not lowest)
  172|     k = max(1, int(round(frac * n)))
  173|     head = indexed[:k]
  174|     hits = sum(1 for _, y in head if y)
  175|     base = sum(1 for y in positive if y) / n
  176|     hr = hits / k
  177|     return {
  178|         "feature": feature,
  179|         "extreme": "lowest" if lowest else "highest",
  180|         "frac": frac,
  181|         "n": k,
  182|         "hit_rate": hr,
  183|         "base_rate": base,
  184|         "lift": (hr / base) if base > 0 else None,
  185|     }

### research.zone_mapping.boundary_hypothesis_eval:boundary_eval_to_markdown  (src/research/zone_mapping/boundary_hypothesis_eval.py:401-513)
  401| def boundary_eval_to_markdown(ev: Mapping[str, Any], *, title: str = "") -> str:
  402|     lines = [
  403|         title or "# Geometry boundary hypothesis vs cluster score",
  404|         "",
  405|         f"**Bars:** {ev.get('n_bars')}",
  406|         "",
  407|         "### Definitions",
  408|         "",
  409|         f"- margin = `{ev.get('definitions', {}).get('margin_best_second')}`",
  410|         f"- boundary = {ev.get('definitions', {}).get('boundary')}",
  411|         f"- cluster_score = {ev.get('definitions', {}).get('cluster_score')}",
  412|         "",
  413|         "## Mean geometry by CRT slice",
  414|         "",
  415|         "| context | n | n_pos | positive def | mean margin (all) | mean margin (pos) | mean margin (neg) | Δmargin | mean score (pos) | mean score (neg) | Δscore |",
  416|         "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|",
  417|     ]
  418|     for ctx, pack in (ev.get("by_context") or {}).items():
  419|         if pack.get("insufficient"):
  420|             lines.append(f"| {ctx} | {pack.get('n')} | — | insufficient |")
  421|             continue
  422|         lines.append(
  423|             "| {c} | {n} | {np} | {pd} | {ma:.4f} | {md:.4f} | {mo:.4f} | {dm} | {sd:.4f} | {so:.4f} | {ds} |".format(
  424|                 c=ctx,
  425|                 n=pack["n"],
  426|                 np=pack.get("n_positive", pack.get("n_displacement_state")),
  427|                 pd=str(pack.get("positive_definition", ""))[:40],
  428|                 ma=float(pack["mean_margin_all"] or 0),
  429|                 md=float(pack.get("mean_margin_positive") or pack.get("mean_margin_DISPLACEMENT_state") or 0),
  430|                 mo=float(pack.get("mean_margin_negative") or pack.get("mean_margin_other_state") or 0),
  431|                 dm=_fmt(pack.get("delta_margin_disp_minus_other")),
  432|                 sd=float(pack.get("mean_cluster_score_positive") or pack.get("mean_cluster_score_DISPLACEMENT_state") or 0),
  433|                 so=float(pack.get("mean_cluster_score_negative") or pack.get("mean_cluster_score_other_state") or 0),
  434|                 ds=_fmt(pack.get("delta_score_disp_minus_other")),
  435|             )
  436|         )
  437| 
  438|     for ctx in ("ALL", "RANGE", "SWEEP"):
  439|         pack = (ev.get("by_context") or {}).get(ctx)
  440|         if not pack or pack.get("insufficient"):
  441|             continue
  442|         lines.extend(
  443|             [
  444|                 f"",
  445|                 f"## Enrichment quintiles — context={ctx}",
  446|                 f"Positive: `{pack.get('positive_definition')}`",
  447|                 "",
  448|             ]
  449|         )
  450|         lines.append("")  # keep structure; next lines still add margin header
  451|         lines.append("### margin (bin0=boundary … bin4=center)")
  452|         lines.append("")
  453|         lines.append("| bin | n | margin range | P(DISP) | lift |")
  454|         lines.append("|---:|---:|---|---:|---:|")
  455|         for row in pack["enrichment_DISPLACEMENT_state"]["margin"]["bins"]:
  456|             lines.append(
  457|                 f"| {row['bin']} | {row['n']} | [{row['feature_lo']:.4f}, {row['feature_hi']:.4f}) | "
  458|                 f"{row['hit_rate']:.4f} | {_fmt(row.get('lift_vs_base'))} |"
  459|             )
  460|         lines.append("")
  461|         lines.append(
  462|             f"bin↔hit_rate corr (margin): "
  463|             f"**{pack['enrichment_DISPLACEMENT_state']['margin']['bin_index_hit_rate_corr']:.3f}** "
  464|             f"(boundary hyp wants **negative**)"
  465|         )
  466|         lines.append("")
  467|         lines.append("### cluster_score (bin0=low … bin4=high)")
  468|         lines.append("")
  469|         lines.append("| bin | n | score range | P(DISP) | lift |")
  470|         lines.append("|---:|---:|---|---:|---:|")
  471|         for row in pack["enrichment_DISPLACEMENT_state"]["cluster_score"]["bins"]:
  472|             lines.append(
  473|                 f"| {row['bin']} | {row['n']} | [{row['feature_lo']:.4f}, {row['feature_hi']:.4f}) | "
  474|                 f"{row['hit_rate']:.4f} | {_fmt(row.get('lift_vs_base'))} |"
  475|             )
  476|         lines.append("")
  477|         lines.append(
  478|             f"bin↔hit_rate corr (score): "
  479|             f"**{pack['enrichment_DISPLACEMENT_state']['cluster_score']['bin_index_hit_rate_corr']:.3f}** "
  480|             f"(center hyp wants **positive**; inverted if negative)"
  481|         )
  482| 
  483|         hs = pack.get("hypothesis_support") or {}
  484|         lines.extend(
  485|             [
  486|                 "",
  487|                 f"### Hypothesis flags ({ctx})",
  488|                 "",
  489|                 f"- margin lower on DISPLACEMENT: **{hs.get('margin_lower_on_DISPLACEMENT')}**",
  490|                 f"- score higher on DISPLACEMENT: **{hs.get('score_higher_on_DISPLACEMENT')}**",
  491|                 f"- boundary pattern (margin): **{hs.get('boundary_hyp_supported_for_state')}**",
  492|                 f"- score center pattern: **{hs.get('score_hyp_supported_for_state')}**",
  493|                 f"- score inverted: **{hs.get('score_inverted_for_state')}**",
  494|                 "",
  495|                 "### Top 20% extremes (DISPLACEMENT *state* hit rate)",
  496|                 "",
  497|             ]
  498|         )
  499|         t20 = pack.get("top20pct") or {}
  500|         for key in (
  501|             "lowest_margin_state",
  502|             "highest_margin_state",
  503|             "lowest_score_state",
  504|             "highest_score_state",
  505|         ):
  506|             r = t20.get(key) or {}
  507|             lines.append(
  508|                 f"- **{key}**: n={r.get('n')} hit_rate={_fmt(r.get('hit_rate'))} "
  509|                 f"lift={_fmt(r.get('lift'))}"
  510|             )
  511| 
  512|     lines.append("")
  513|     return "\n".join(lines)

### research.zone_mapping.boundary_hypothesis_eval:_fmt  (src/research/zone_mapping/boundary_hypothesis_eval.py:516-522)
  516| def _fmt(x: Any) -> str:
  517|     if x is None:
  518|         return "—"
  519|     try:
  520|         return f"{float(x):.4f}"
  521|     except (TypeError, ValueError):
  522|         return str(x)
TRIVIAL (omitted, <= 4 lines): _mean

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


============================== PACKET B-0389 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0389 (tier B) - root research.zone_mapping.boundary_hypothesis_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.boundary_hypothesis_eval] (authority: src/research/zone_mapping/boundary_hypothesis_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Geometry-boundary hypothesis test.
  - H1: DISPLACEMENT is enriched near zone *boundaries* (small best−second margin), not near zone *centers* (large margin / high center similarity).
  - H2: Under CRT-context conditioning (esp. SWEEP), margin explains DISPLACEMENT better than cluster_score — which can invert (high score → lower hit rate).
  - Measures -------- margin = best_zone_score − second_best_score (from top-2 Gaussian similarities) cluster_score = EngineRunner hard-path cluster aggregate
  - - Mean margin / score for DISPLACEMENT bars vs non-DISPLACEMENT - Same for DISPLACEMENT *starts* - Quintile enrichment: P(DISPLACEMENT | margin quintile) vs P(DISPLACEMENT | score quintile) - Conditioned on crt_state ∈ {RANGE, SWEEP, ALL} - Rank-style lift: top-20% lowest margin vs top-20% highest cluster_score
  [research.zone_mapping.collect_trade_opened_features] (authority: src/research/zone_mapping/collect_trade_opened_features.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Collect TRADE_OPENED-shaped feature dicts from a real XAUUSD CRT path.
  - Research-only helper for P1a.5 corpus parity. Does not run EngineRunner. Builds the same feature map shape BacktestRunner builds at TRADE_OPENED (CANONICAL_FEATURES + OHLCV setdefault + direction).
  [research.zone_mapping.crt_zone_crosstab] (authority: src/research/zone_mapping/crt_zone_crosstab.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - CRT State × Zone cross-tabulation — relevance of geometry to CRT structure.
  - Streams Phase-1 (or any) OHLCV through FeaturePipeline + CRTEngine + HistoricalZoneMapper on the same bars, then builds:
  - - count matrix: state × zone - P(zone | state) and P(state | zone) - concentration / lift vs marginal zone occupancy - zone-entry events: CRT state distribution when best_zone_id changes into Z - CRT state-entry events: zone distribution when CRT state changes into S
  - Research-only. No admission authority.
  [research.zone_mapping.historical_zone_mapper] (authority: src/research/zone_mapping/historical_zone_mapper.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - HistoricalZoneMapper — every-bar (or batch) zone cluster assignment.
  - P1a: pure feature-dict mapping. Does NOT import CRT, EngineRunner, Fusion, or DecisionEngine. Reuses engines.zone_cluster_score.score_zone_cluster so scores match the EngineRunner hard zone stage under identical knobs + registry.
  [research.zone_mapping.zone_census] (authority: src/research/zone_mapping/zone_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Zone geometry census — baseline description of market geometry from a bar map.
  - Metrics (per zone id, plus corpus-level summary): - n_bars / occupancy - coverage_pct - mean_cluster_score (confidence) - mean_dwell_length (persistence of consecutive same-zone runs) - transition matrix (dynamics: P[from→to] over consecutive bars)
  - Assignment rule (baseline): each bar is assigned to ``best_zone_id`` from HistoricalZoneMapper (argmax per-zone similarity), independent of pass/fail threshold. Separate ``passed`` stats are reported for threshold occupancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_from_csv -> collect_crt_zone_joint_labels -> HistoricalZoneMapper.__init__ -> _file_sha256 -> _harden_crt_config -> _normalize_session_windows -> _parse_hhmm -> _zone_key
- Called from: research.zone_mapping.build_corpus_zone_map:map_corpus_frame, research.zone_mapping.collect_trade_opened_features:_crt_config_from_prod, research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features, research.zone_mapping.displacement_zone_event_study:run_study_from_csv, research.zone_mapping.gaussian_family_shadow_eval:collect_gaussian_shadow_bars

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.boundary_hypothesis_eval:run_from_csv  (src/research/zone_mapping/boundary_hypothesis_eval.py:525-533)
  525| def run_from_csv(csv_path: str, *, instrument: str = "XAUUSD") -> dict[str, Any]:
  526|     labels = collect_crt_zone_joint_labels(csv_path, instrument=instrument)
  527|     ev = evaluate_boundary_hypothesis(labels)
  528|     ev["meta"] = {
  529|         "csv_path": csv_path,
  530|         "instrument": instrument,
  531|         "n_labels": len(labels),
  532|     }
  533|     return ev

### research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels  (src/research/zone_mapping/crt_zone_crosstab.py:68-191)
   68| def collect_crt_zone_joint_labels(
   69|     csv_path: str,
   70|     *,
   71|     instrument: str = "XAUUSD",
   72|     warmup_candles: int = 50,
   73|     htf_candles_per_range: int = 96,
   74|     zone_config: Optional[ZoneMapConfig] = None,
   75|     progress_every: int = 5000,
   76| ) -> list[BarJointLabel]:
   77|     """
   78|     Align CRT post-candle state with mapper best_zone_id on every post-init bar.
   79|     """
   80|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   81|     raw = _corpus_load(csv_path, sequence_check=False).frame()
   82|     raw.columns = [c.strip().lower() for c in raw.columns]
   83|     if "timestamp" not in raw.columns:
   84|         if "date" in raw.columns and "time" in raw.columns:
   85|             raw["timestamp"] = raw["date"].astype(str) + " " + raw["time"].astype(str)
   86|         elif "date" in raw.columns:
   87|             raw["timestamp"] = raw["date"]
   88|         else:
   89|             raise ValueError(f"No timestamp in {csv_path}")
   90| 
   91|     pipeline = FeaturePipeline(raw)
   92|     enriched, vectors = pipeline.run()
   93| 
   94|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
   95|     _bar_frame = BarFeatureFrame.from_enriched(enriched, vectors)
   96|     ts_series = pd.to_datetime(enriched["timestamp"])
   97|     ts_to_idx = {
   98|         ts_series.iloc[i].strftime("%Y-%m-%d %H:%M:%S"): i
   99|         for i in range(len(ts_series))
  100|     }
  101| 
  102|     candles: list[Candle] = []
  103|     for _, row in raw.iterrows():
  104|         ts = pd.to_datetime(row["timestamp"]).to_pydatetime()
  105|         if getattr(ts, "tzinfo", None) is not None:
  106|             ts = ts.replace(tzinfo=None)
  107|         if not isinstance(ts, datetime):
  108|             ts = datetime.fromisoformat(str(ts))
  109|         candles.append(
  110|             Candle(
  111|                 timestamp=ts,
  112|                 open=float(row["open"]),
  113|                 high=float(row["high"]),
  114|                 low=float(row["low"]),
  115|                 close=float(row["close"]),
  116|                 volume=float(row["volume"]) if "volume" in row and pd.notna(row["volume"]) else 0.0,
  117|             )
  118|         )
  119| 
  120|     cfg = zone_config or ZoneMapConfig.from_prod_engine_runner()
  121|     mapper = HistoricalZoneMapper(cfg)
  122|     crt_cfg = _harden_crt_config(ConfigBuilder.from_production(instrument))
  123|     engine = CRTEngine.from_production(crt_cfg)
  124|     htf = HTFBuilder(htf_candles_per_range, instrument)
  125| 
  126|     labels: list[BarJointLabel] = []
  127|     initialised = False
  128|     candle_idx = 0
  129|     prev_htf = ""
  130|     htf_remaining = htf_candles_per_range
  131|     n_candles = len(candles)
  132| 
  133|     for candle in candles:
  134|         candle_idx += 1
  135|         htf.push(candle)
  136|         if htf.current_htf_id != prev_htf:
  137|             prev_htf = htf.current_htf_id
  138|             htf_remaining = htf_candles_per_range - 1
  139|         else:
  140|             htf_remaining = max(0, htf_remaining - 1)
  141|         engine.state.htf_remaining_candles = htf_remaining
  142|         engine.state.htf_window_candles = htf_candles_per_range   # CH-timeframe-ssot-v2
  143| 
  144|         if candle_idx < warmup_candles:
  145|             continue
  146|         if not initialised:
  147|             seed = htf.seed_candles()
  148|             if seed:
  149|                 engine.initialise_range(seed, htf.current_htf_id, "OFF_SESSION")
  150|                 initialised = True
  151|             continue
  152| 
  153|         result = engine.process_candle(candle, htf.current_htf_id,
  154|                                        bar_features=_bar_frame.for_candle(candle))
  155|         action = str(result.get("action", "NONE"))
  156|         state_name = engine.state.current_state.name
  157| 
  158|         ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
  159|         fv_idx = ts_to_idx.get(ts_key, -1)
  160|         if fv_idx < 0:
  161|             continue
  162| 
  163|         vec = vectors[fv_idx]
  164|         if hasattr(vec, "tolist"):
  165|             vec = vec.tolist()
  166|         feat = {name: float(vec[j]) for j, name in enumerate(CANONICAL_FEATURES)}
  167|         for col in ("open", "high", "low", "close", "volume"):
  168|             if col in enriched.columns:
  169|                 feat[col] = float(enriched.iloc[fv_idx][col])
  170| 
  171|         zrec = mapper.map_row(
  172|             feat, timestamp=ts_key, bar_index=candle_idx, instrument=instrument
  173|         )
  174|         labels.append(
  175|             BarJointLabel(
  176|                 timestamp=ts_key,
  177|                 candle_index=candle_idx,
  178|                 crt_state=str(state_name),
  179|                 zone_id=_zone_key(zrec.get("best_zone_id")),
  180|                 cluster_score=float(zrec.get("cluster_score", 0.0)),
  181|                 passed=bool(zrec.get("passed_cluster_threshold", False)),
  182|                 crt_action=action,
  183|                 best_zone_score=float(zrec.get("best_zone_score") or 0.0),
  184|                 second_best_score=float(zrec.get("second_best_score") or 0.0),
  185|                 margin_best_second=float(zrec.get("margin_best_second") or 0.0),
  186|             )
  187|         )
  188|         if progress_every and candle_idx % progress_every == 0:
  189|             print(f"  joint labels {len(labels)} (candle {candle_idx}/{n_candles})…", flush=True)
  190| 
  191|     return labels

### research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.__init__  (src/research/zone_mapping/historical_zone_mapper.py:86-96)
   86|     def __init__(self, config: ZoneMapConfig):
   87|         self.config = config
   88|         # Explicit instance — avoid get_zone_gate singleton cross-test pollution.
   89|         self._zone_gate = BitNetZoneGate(
   90|             zone_path=config.registry_path,
   91|             config={
   92|                 "feature_cluster_similarity_min_samples": config.feature_cluster_similarity_min_samples,
   93|                 "zone_gate_top_k": config.top_k,
   94|             },
   95|         )
   96|         self._registry_sha256 = _file_sha256(config.registry_path)

### research.zone_mapping.historical_zone_mapper:_file_sha256  (src/research/zone_mapping/historical_zone_mapper.py:173-183)
  173| def _file_sha256(path: str) -> str:
  174|     import hashlib
  175| 
  176|     p = Path(path)
  177|     if not p.is_file():
  178|         return ""
  179|     h = hashlib.sha256()
  180|     with p.open("rb") as fh:
  181|         for chunk in iter(lambda: fh.read(65536), b""):
  182|             h.update(chunk)
  183|     return h.hexdigest()

### research.zone_mapping.collect_trade_opened_features:_harden_crt_config  (src/research/zone_mapping/collect_trade_opened_features.py:61-70)
   61| def _harden_crt_config(cfg):
   62|     """Return CRTConfig with normalized session_windows (and uppercase allowed_sessions)."""
   63|     sw = _normalize_session_windows(dict(cfg.session_windows))
   64|     from config_layer.strict_config import ConfigKeyMissingError
   65|     if cfg.allowed_sessions is None:
   66|         raise ConfigKeyMissingError(
   67|             ["allowed_sessions"], section="crt_engine", consumer="_harden_crt_config",
   68|         )
   69|     allowed = tuple(str(s).upper() for s in cfg.allowed_sessions)
   70|     return replace(cfg, session_windows=sw, allowed_sessions=allowed)

### research.zone_mapping.collect_trade_opened_features:_normalize_session_windows  (src/research/zone_mapping/collect_trade_opened_features.py:44-58)
   44| def _normalize_session_windows(windows: dict) -> dict:
   45|     """
   46|     Ensure session_windows values are (datetime.time, datetime.time).
   47| 
   48|     Prevents CRT score_time / off_session filter crash:
   49|       TypeError: '<=' not supported between instances of 'str' and 'datetime.time'
   50|     when JSON-shaped string bounds leak into CRTConfig.
   51|     """
   52|     out: dict = {}
   53|     for name, bounds in (windows or {}).items():
   54|         if isinstance(bounds, (list, tuple)) and len(bounds) >= 2:
   55|             out[str(name)] = (_parse_hhmm(bounds[0]), _parse_hhmm(bounds[1]))
   56|         else:
   57|             raise ValueError(f"session_windows[{name!r}] must be a (start, end) pair, got {bounds!r}")
   58|     return out

### research.zone_mapping.collect_trade_opened_features:_parse_hhmm  (src/research/zone_mapping/collect_trade_opened_features.py:31-41)
   31| def _parse_hhmm(value: Any) -> dt_time:
   32|     """Coerce 'HH:MM' / 'HH:MM:SS' / datetime.time → datetime.time."""
   33|     if isinstance(value, dt_time):
   34|         return value
   35|     if isinstance(value, str):
   36|         parts = value.strip().split(":")
   37|         h = int(parts[0])
   38|         m = int(parts[1]) if len(parts) > 1 else 0
   39|         s = int(parts[2]) if len(parts) > 2 else 0
   40|         return dt_time(h, m, s)
   41|     raise TypeError(f"session bound must be str or datetime.time, got {type(value)!r}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.boundary_hypothesis_eval:evaluate_boundary_hypothesis  src/research/zone_mapping/boundary_hypothesis_eval.py:202  `def evaluate_boundary_hypothesis(`  - Test DISPLACEMENT enrichment near boundaries vs centers; compare to cluster_score.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- features.bar_feature_frame:BarFeatureFrame.from_enriched  src/features/bar_feature_frame.py:37  `def from_enriched(cls, enriched_df, feature_vectors) -> "BarFeatureFrame":`  - From FeaturePipeline.run()'s (enriched_df, feature_vectors) pair.
- research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_prod_engine_runner  src/research/zone_mapping/historical_zone_mapper.py:58  `def from_prod_engine_runner(cls) -> "ZoneMapConfig":`  - Load knobs from active production engine_runner (fail-closed).
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.map_row  src/research/zone_mapping/historical_zone_mapper.py:98  `def map_row(`  - Score one TRADE_OPENED-shaped (or any-bar) feature dict.
- engines.live_engine:BitNetZoneGate.__init__  src/engines/live_engine.py:100  `def __init__(`  - Parameters
TRIVIAL (omitted, <= 4 lines): _zone_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_production[2], ?.push[6], ?.sha256[2], config_layer.crt_engine_v2.Candle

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


============================== PACKET B-0390 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0390 (tier B) - root research.zone_mapping.build_corpus_zone_map:map_corpus_frame
- Intended behaviour (spec):
  [research.zone_mapping.build_corpus_zone_map] (authority: src/research/zone_mapping/build_corpus_zone_map.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Map every bar of a CSV corpus with HistoricalZoneMapper and compute zone census.
  - Research-only; no CRT / EngineRunner admission path.
  [research.zone_mapping.zone_census] (authority: src/research/zone_mapping/zone_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Zone geometry census — baseline description of market geometry from a bar map.
  - Metrics (per zone id, plus corpus-level summary): - n_bars / occupancy - coverage_pct - mean_cluster_score (confidence) - mean_dwell_length (persistence of consecutive same-zone runs) - transition matrix (dynamics: P[from→to] over consecutive bars)
  - Assignment rule (baseline): each bar is assigned to ``best_zone_id`` from HistoricalZoneMapper (argmax per-zone similarity), independent of pass/fail threshold. Separate ``passed`` stats are reported for threshold occupancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): map_corpus_frame -> _registry_zone_ids -> labels_from_map_records -> compute_zone_census -> _dwell_lengths -> _file_sha256
- Called from: scripts.research.build_crt_zone_crosstab:main, scripts.research.build_zone_census:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.build_corpus_zone_map:map_corpus_frame  (src/research/zone_mapping/build_corpus_zone_map.py:45-109)
   45| def map_corpus_frame(
   46|     csv_path: str,
   47|     *,
   48|     instrument: str = "XAUUSD",
   49|     zone_config: Optional[ZoneMapConfig] = None,
   50|     progress_every: int = 5000,
   51| ) -> tuple[list[dict], dict[str, Any]]:
   52|     """
   53|     FeaturePipeline → map every finalized bar → census.
   54| 
   55|     Returns (map_records, census_dict).
   56|     """
   57|     cfg = zone_config or ZoneMapConfig.from_prod_engine_runner()
   58|     mapper = HistoricalZoneMapper(cfg)
   59| 
   60|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   61|     raw = _corpus_load(csv_path, sequence_check=False).frame()
   62|     raw.columns = [c.strip().lower() for c in raw.columns]
   63|     if "timestamp" not in raw.columns:
   64|         if "date" in raw.columns and "time" in raw.columns:
   65|             raw["timestamp"] = raw["date"].astype(str) + " " + raw["time"].astype(str)
   66|         elif "date" in raw.columns:
   67|             raw["timestamp"] = raw["date"]
   68|         else:
   69|             raise ValueError(f"No timestamp column in {csv_path}")
   70| 
   71|     pipeline = FeaturePipeline(raw)
   72|     enriched, vectors = pipeline.run()
   73|     ts_series = pd.to_datetime(enriched["timestamp"])
   74|     n = len(vectors)
   75|     records: list[dict] = []
   76|     for i in range(n):
   77|         vec = vectors[i]
   78|         if hasattr(vec, "tolist"):
   79|             vec = vec.tolist()
   80|         feat = {name: float(vec[j]) for j, name in enumerate(CANONICAL_FEATURES)}
   81|         # OHLCV from enriched when present
   82|         for col in ("open", "high", "low", "close", "volume"):
   83|             if col in enriched.columns:
   84|                 feat[col] = float(enriched.iloc[i][col])
   85|         ts = ts_series.iloc[i].strftime("%Y-%m-%d %H:%M:%S")
   86|         rec = mapper.map_row(
   87|             feat, timestamp=ts, bar_index=i, instrument=instrument
   88|         )
   89|         records.append(rec)
   90|         if progress_every and (i + 1) % progress_every == 0:
   91|             print(f"  mapped {i + 1}/{n} bars…", flush=True)
   92| 
   93|     zone_ids = _registry_zone_ids(cfg.registry_path)
   94|     labels = labels_from_map_records(records)
   95|     census = compute_zone_census(labels, registry_zone_ids=zone_ids)
   96|     census["meta"] = {
   97|         "instrument": instrument,
   98|         "csv_path": str(csv_path),
   99|         "csv_sha256": _file_sha256(csv_path) if Path(csv_path).is_file() else "",
  100|         "registry_path": cfg.registry_path,
  101|         "registry_sha256": mapper._registry_sha256,
  102|         "feature_cluster_similarity_cluster_threshold": cfg.feature_cluster_similarity_cluster_threshold,
  103|         "top_k": cfg.top_k,
  104|         "cluster_min_n": cfg.cluster_min_n,
  105|         "cluster_spread_max": cfg.cluster_spread_max,
  106|         "n_map_records": len(records),
  107|         "feature_rows_after_finalize": n,
  108|     }
  109|     return records, census

### research.zone_mapping.build_corpus_zone_map:_registry_zone_ids  (src/research/zone_mapping/build_corpus_zone_map.py:28-34)
   28| def _registry_zone_ids(registry_path: str) -> list[str]:
   29|     p = Path(registry_path)
   30|     if not p.is_file():
   31|         return []
   32|     raw = json.loads(p.read_text(encoding="utf-8"))
   33|     zones = raw.get("zones") or []
   34|     return [str(z.get("id", f"zone_{i}")) for i, z in enumerate(zones)]

### research.zone_mapping.zone_census:labels_from_map_records  (src/research/zone_mapping/zone_census.py:40-51)
   40| def labels_from_map_records(records: Sequence[Mapping[str, Any]]) -> list[BarZoneLabel]:
   41|     out: list[BarZoneLabel] = []
   42|     for r in records:
   43|         out.append(
   44|             BarZoneLabel(
   45|                 timestamp=str(r.get("timestamp", "")),
   46|                 best_zone_id=_zone_key(r.get("best_zone_id")),
   47|                 cluster_score=float(r.get("cluster_score", 0.0)),
   48|                 passed=bool(r.get("passed_cluster_threshold", False)),
   49|             )
   50|         )
   51|     return out

### research.zone_mapping.zone_census:compute_zone_census  (src/research/zone_mapping/zone_census.py:72-182)
   72| def compute_zone_census(
   73|     labels: Sequence[BarZoneLabel],
   74|     *,
   75|     registry_zone_ids: Optional[Sequence[str]] = None,
   76| ) -> dict[str, Any]:
   77|     """
   78|     Compute occupancy / coverage / confidence / dwell / transition matrix.
   79| 
   80|     Parameters
   81|     ----------
   82|     labels
   83|         Chronological bar labels (must be time-ordered).
   84|     registry_zone_ids
   85|         Optional ordered list of known zone ids so empty zones still appear.
   86|     """
   87|     n = len(labels)
   88|     zone_ids = list(registry_zone_ids or [])
   89|     seen = {_zone_key(z) for z in zone_ids}
   90|     for lab in labels:
   91|         if lab.best_zone_id not in seen:
   92|             zone_ids.append(lab.best_zone_id)
   93|             seen.add(lab.best_zone_id)
   94|     if OUTSIDE in seen and OUTSIDE not in zone_ids:
   95|         zone_ids.append(OUTSIDE)
   96| 
   97|     # Occupancy + score sums
   98|     occ = Counter(lab.best_zone_id for lab in labels)
   99|     score_sum: dict[str, float] = defaultdict(float)
  100|     score_n: dict[str, int] = defaultdict(int)
  101|     passed_occ = Counter()
  102|     for lab in labels:
  103|         score_sum[lab.best_zone_id] += lab.cluster_score
  104|         score_n[lab.best_zone_id] += 1
  105|         if lab.passed:
  106|             passed_occ[lab.best_zone_id] += 1
  107| 
  108|     zone_seq = [lab.best_zone_id for lab in labels]
  109|     dwells = _dwell_lengths(zone_seq)
  110| 
  111|     # Transition counts: from[i] -> to[i+1]
  112|     trans_counts: dict[str, Counter] = {z: Counter() for z in zone_ids}
  113|     for a, b in zip(zone_seq, zone_seq[1:]):
  114|         if a not in trans_counts:
  115|             trans_counts[a] = Counter()
  116|         trans_counts[a][b] += 1
  117|         if b not in zone_ids:
  118|             zone_ids.append(b)
  119| 
  120|     per_zone: dict[str, Any] = {}
  121|     for z in zone_ids:
  122|         n_bars = int(occ.get(z, 0))
  123|         mean_score = (
  124|             float(score_sum[z] / score_n[z]) if score_n.get(z, 0) > 0 else None
  125|         )
  126|         dlist = dwells.get(z, [])
  127|         mean_dwell = float(sum(dlist) / len(dlist)) if dlist else None
  128|         row_counts = trans_counts.get(z, Counter())
  129|         row_total = sum(row_counts.values())
  130|         trans_prob = {
  131|             t: (float(c) / row_total if row_total > 0 else 0.0)
  132|             for t, c in sorted(row_counts.items())
  133|         }
  134|         # Full matrix row over all zone_ids (zeros for missing)
  135|         trans_row_full = {
  136|             t: float(row_counts.get(t, 0)) / row_total if row_total > 0 else 0.0
  137|             for t in zone_ids
  138|         }
  139|         per_zone[z] = {
  140|             "n_bars": n_bars,
  141|             "coverage_pct": (100.0 * n_bars / n) if n > 0 else 0.0,
  142|             "mean_cluster_score": mean_score,
  143|             "mean_dwell_length": mean_dwell,
  144|             "n_dwells": len(dlist),
  145|             "max_dwell_length": max(dlist) if dlist else 0,
  146|             "n_bars_passed_threshold": int(passed_occ.get(z, 0)),
  147|             "passed_coverage_pct": (
  148|                 100.0 * int(passed_occ.get(z, 0)) / n if n > 0 else 0.0
  149|             ),
  150|             "self_transition_prob": trans_row_full.get(z, 0.0),
  151|             "transition_probs": trans_prob,
  152|             "transition_row": trans_row_full,
  153|         }
  154| 
  155|     # Matrix as nested lists (ordered zone_ids)
  156|     matrix_counts = [
  157|         [int(trans_counts.get(a, Counter()).get(b, 0)) for b in zone_ids]
  158|         for a in zone_ids
  159|     ]
  160|     matrix_probs = []
  161|     for a in zone_ids:
  162|         row = trans_counts.get(a, Counter())
  163|         tot = sum(row.values())
  164|         matrix_probs.append(
  165|             [float(row.get(b, 0)) / tot if tot > 0 else 0.0 for b in zone_ids]
  166|         )
  167| 
  168|     n_passed = sum(1 for lab in labels if lab.passed)
  169|     return {
  170|         "schema_version": "zone_census_v1",
  171|         "n_bars": n,
  172|         "n_bars_passed_threshold": n_passed,
  173|         "passed_threshold_pct": (100.0 * n_passed / n) if n > 0 else 0.0,
  174|         "zone_ids": zone_ids,
  175|         "assignment_rule": "best_zone_id (argmax similarity); threshold stats separate",
  176|         "per_zone": per_zone,
  177|         "transition_matrix": {
  178|             "order": zone_ids,
  179|             "counts": matrix_counts,
  180|             "probabilities": matrix_probs,
  181|         },
  182|     }

### research.zone_mapping.zone_census:_dwell_lengths  (src/research/zone_mapping/zone_census.py:54-69)
   54| def _dwell_lengths(zone_seq: Sequence[str]) -> dict[str, list[int]]:
   55|     """Run-length encode consecutive identical zone labels."""
   56|     dwells: dict[str, list[int]] = defaultdict(list)
   57|     if not zone_seq:
   58|         return dwells
   59|     cur = zone_seq[0]
   60|     run = 1
   61|     for z in zone_seq[1:]:
   62|         if z == cur:
   63|             run += 1
   64|         else:
   65|             dwells[cur].append(run)
   66|             cur = z
   67|             run = 1
   68|     dwells[cur].append(run)
   69|     return dwells

### research.zone_mapping.build_corpus_zone_map:_file_sha256  (src/research/zone_mapping/build_corpus_zone_map.py:37-42)
   37| def _file_sha256(path: str | Path) -> str:
   38|     h = hashlib.sha256()
   39|     with open(path, "rb") as fh:
   40|         for chunk in iter(lambda: fh.read(1 << 20), b""):
   41|             h.update(chunk)
   42|     return h.hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.__init__  src/research/zone_mapping/historical_zone_mapper.py:86  `def __init__(self, config: ZoneMapConfig):`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_prod_engine_runner  src/research/zone_mapping/historical_zone_mapper.py:58  `def from_prod_engine_runner(cls) -> "ZoneMapConfig":`  - Load knobs from active production engine_runner (fail-closed).
- research.zone_mapping.historical_zone_mapper:HistoricalZoneMapper.map_row  src/research/zone_mapping/historical_zone_mapper.py:98  `def map_row(`  - Score one TRADE_OPENED-shaped (or any-bar) feature dict.
- research.zone_mapping.zone_census:_zone_key  src/research/zone_mapping/zone_census.py:34  `def _zone_key(zid: Any) -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.sha256[2]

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

