EPIC-86 TIER D batch 37 (wave D1): 8 flows, ~1223 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0234 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0234 (tier D) - root scripts.analysis.zone_registry_provenance_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_vectors -> _kmeans_vectorised -> _kmeans_vectorised_chunked
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.zone_registry_provenance_probe:main  (scripts/analysis/zone_registry_provenance_probe.py:151-318)
  151| def main(argv=None) -> int:
  152|     ap = argparse.ArgumentParser(description=__doc__,
  153|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  154|     ap.add_argument("--source", default=DEFAULT_SOURCE)
  155|     ap.add_argument("--registry", default=DEFAULT_REGISTRY)
  156|     ap.add_argument("--out", default=DEFAULT_OUT)
  157|     ap.add_argument("--n-clusters", type=int, default=8)
  158|     ap.add_argument("--seed", type=int, default=1337)
  159|     ap.add_argument("--verify-subsample", type=int, default=3000,
  160|                     help="rows used to prove the vectorised kmeans == dz._kmeans (0 = skip)")
  161|     ap.add_argument("--limit", type=int, default=None,
  162|                     help="cap records (diagnostic only — a capped run cannot be decisive)")
  163|     args = ap.parse_args(argv)
  164| 
  165|     registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
  166|     zones = registry["zones"]
  167|     stored_n = [int(z["weight"]) for z in zones]
  168|     stored_mu = np.array([z["mu"] for z in zones], dtype=np.float64)
  169|     stored_sigma = np.array([z["sigma"] for z in zones], dtype=np.float64)
  170|     stored_weights = np.array([z["weights"] for z in zones], dtype=np.float64)
  171|     zero_idx = sorted(int(i) for i in zones[0]["meta"]["zero_indices"])
  172| 
  173|     report: dict = {
  174|         "probe": "zone-registry-provenance (converter reconstruction)",
  175|         "authority": "research/governance only; no G001 authority (CLAUDE.md 6.5)",
  176|         "source": str(args.source),
  177|         "registry": str(args.registry),
  178|         "hypothesis": {
  179|             "mu": "kmeans centroid (k=8, seed=1337), round 6dp",
  180|             "sigma": f"round(max(GLOBAL per-dim std ddof=0, {SIGMA_FLOOR}), 6) — one vector, all zones",
  181|             "weights": "uniform 1/n_active over non-zero_indices dims",
  182|             "threshold": "constant 0.3",
  183|         },
  184|         "prior_work_reused": "F-041B membership_verification=VERIFIED",
  185|     }
  186| 
  187|     # ── weights hypothesis: pure arithmetic, no corpus needed ────────────────
  188|     n_active = len(CANONICAL_FEATURE_ORDER) - len(zero_idx)
  189|     expected_w = np.zeros(len(CANONICAL_FEATURE_ORDER))
  190|     for i in range(len(CANONICAL_FEATURE_ORDER)):
  191|         if i not in zero_idx:
  192|             expected_w[i] = round(1.0 / n_active, ROUND_DP)
  193|     weights_exact = bool(np.allclose(stored_weights, expected_w[None, :], atol=1e-12))
  194|     report["weights_check"] = {
  195|         "n_active": n_active,
  196|         "expected_uniform_weight": round(1.0 / n_active, ROUND_DP),
  197|         "identical_mask_across_zones": bool(
  198|             len({tuple(z["meta"]["zero_indices"]) for z in zones}) == 1
  199|         ),
  200|         "all_zones_match_hypothesis": weights_exact,
  201|         "zeroed_features": [CANONICAL_FEATURE_ORDER[i] for i in zero_idx],
  202|     }
  203| 
  204|     # ── threshold: constant? ────────────────────────────────────────────────
  205|     thresholds = sorted({float(z["threshold"]) for z in zones})
  206|     report["threshold_check"] = {
  207|         "distinct_values": thresholds,
  208|         "is_constant": len(thresholds) == 1,
  209|         "derivation": "UNKNOWN — not emitted by discover_zones; no source found in repo",
  210|     }
  211| 
  212|     # ── equivalence proof for the vectorised kmeans ─────────────────────────
  213|     if args.verify_subsample:
  214|         sub = _load_vectors(Path(args.source), limit=args.verify_subsample)
  215|         a_ref, _ = dz._kmeans(sub.tolist(), args.n_clusters, seed=args.seed)
  216|         a_vec, _ = _kmeans_vectorised(sub, args.n_clusters, seed=args.seed)
  217|         equiv = bool(np.array_equal(np.asarray(a_ref), a_vec))
  218|         report["kmeans_equivalence"] = {
  219|             "rows": int(sub.shape[0]),
  220|             "identical_assignments": equiv,
  221|         }
  222|         if not equiv:
  223|             report["verdict"] = "INCONCLUSIVE_KMEANS_MIRROR_DIVERGED"
  224|             report["note"] = ("The vectorised mirror does not match dz._kmeans on the "
  225|                               "subsample, so full-corpus results would not be trustworthy.")
  226|             Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
  227|             print(json.dumps(report, indent=2))
  228|             return 1
  229| 
  230|     # ── full corpus ─────────────────────────────────────────────────────────
  231|     pts = _load_vectors(Path(args.source), limit=args.limit)
  232|     report["n_vectors"] = int(pts.shape[0])
  233|     report["n_records_expected"] = sum(stored_n)
  234| 
  235|     assign, centers = _kmeans_vectorised_chunked(pts, args.n_clusters, seed=args.seed)
  236|     counts = [int((assign == c).sum()) for c in range(args.n_clusters)]
  237|     report["membership_check"] = {
  238|         "reconstructed_counts": counts,
  239|         "stored_counts": stored_n,
  240|         "counts_match_exactly": sorted(counts) == sorted(stored_n),
  241|         "identity_order_match": counts == stored_n,
  242|     }
  243| 
  244|     if sorted(counts) != sorted(stored_n):
  245|         report["verdict"] = "INCONCLUSIVE_MEMBERSHIP_MISMATCH"
  246|         report["note"] = ("Cluster sizes do not match the artifact, so mu/sigma cannot be "
  247|                           "attributed. Does not by itself disprove the hypothesis — the "
  248|                           "corpus or record filter may differ from the original run.")
  249|         Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
  250|         print(json.dumps(report, indent=2))
  251|         return 1
  252| 
  253|     # map reconstructed cluster -> stored zone by count (F-041B found identity)
  254|     order = list(range(args.n_clusters))
  255|     if counts != stored_n:
  256|         remaining = list(range(args.n_clusters))
  257|         order = []
  258|         for target in stored_n:
  259|             match = next(c for c in remaining if counts[c] == target)
  260|             remaining.remove(match)
  261|             order.append(match)
  262| 
  263|     tol = 1e-6
  264| 
  265|     # ── mu: per-cluster centroid ────────────────────────────────────────────
  266|     mu_deltas, sigma_percluster_deltas = [], []
  267|     for zi, c in enumerate(order):
  268|         members = pts[assign == c]
  269|         mu_hat = np.round(members.mean(axis=0), ROUND_DP)
  270|         mu_deltas.append(float(np.abs(mu_hat - stored_mu[zi]).max()))
  271|         sig_pc = np.round(members.std(axis=0, ddof=0), ROUND_DP)
  272|         sigma_percluster_deltas.append(float(np.abs(sig_pc - stored_sigma[zi]).max()))
  273|     mu_ok = max(mu_deltas) <= tol
  274|     report["mu_check"] = {
  275|         "max_abs_delta_per_zone": mu_deltas,
  276|         "worst": max(mu_deltas),
  277|         "matches_hypothesis": mu_ok,
  278|     }
  279| 
  280|     # ── sigma: refuted per-cluster, then global, then global+floor ──────────
  281|     sigma_is_global = bool(len({tuple(np.asarray(z["sigma"])) for z in zones}) == 1)
  282|     g_raw = pts.std(axis=0, ddof=0)
  283|     d_global = float(np.abs(np.round(g_raw, ROUND_DP) - stored_sigma[0]).max())
  284|     floored = np.round(np.maximum(g_raw, SIGMA_FLOOR), ROUND_DP)
  285|     d_floor = float(np.abs(floored - stored_sigma[0]).max())
  286|     below_floor = [
  287|         {"index": int(i), "feature": CANONICAL_FEATURE_ORDER[int(i)],
  288|          "raw_std": float(g_raw[int(i)]), "stored": float(stored_sigma[0][int(i)])}
  289|         for i in np.where(g_raw < SIGMA_FLOOR)[0]
  290|     ]
  291|     sigma_ok = d_floor <= tol
  292|     report["sigma_check"] = {
  293|         "identical_across_zones": sigma_is_global,
  294|         "per_cluster_std_max_delta_per_zone": sigma_percluster_deltas,
  295|         "per_cluster_std_matches": bool(max(sigma_percluster_deltas) <= tol),
  296|         "global_std_max_delta": d_global,
  297|         "global_std_matches": bool(d_global <= tol),
  298|         "global_std_floored_max_delta": d_floor,
  299|         "global_std_floored_matches": sigma_ok,
  300|         "floor": SIGMA_FLOOR,
  301|         "dims_below_floor": below_floor,
  302|         "which": ("global_ddof0_floored" if sigma_ok
  303|                   else "global_ddof0" if d_global <= tol else "NEITHER"),
  304|         "note": ("sigma is a single GLOBAL vector replicated on every zone, not a "
  305|                  "per-cluster dispersion — the per-cluster hypothesis is refuted above."),
  306|     }
  307| 
  308|     if mu_ok and sigma_ok and weights_exact:
  309|         report["verdict"] = "RECONSTRUCTED_EXACT"
  310|     elif mu_ok and weights_exact:
  311|         report["verdict"] = "RECONSTRUCTED_PARTIAL_SIGMA_UNEXPLAINED"
  312|     else:
  313|         report["verdict"] = "IRRECOVERABLE"
  314| 
  315|     Path(args.out).parent.mkdir(parents=True, exist_ok=True)
  316|     Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
  317|     print(json.dumps(report, indent=2))
  318|     return 0

### scripts.analysis.zone_registry_provenance_probe:_load_vectors  (scripts/analysis/zone_registry_provenance_probe.py:138-148)
  138| def _load_vectors(source: Path, limit: int | None = None) -> np.ndarray:
  139|     weights = [1.0] * len(CANONICAL_FEATURE_ORDER)   # artifact feature_weights are all 1.0
  140|     out: list[list[float]] = []
  141|     for rec in dz._load_records(source):
  142|         v = dz._vector_from_record(rec, weights)
  143|         if v is None:
  144|             continue
  145|         out.append(v)
  146|         if limit is not None and len(out) >= limit:
  147|             break
  148|     return np.asarray(out, dtype=np.float64)

### scripts.analysis.zone_registry_provenance_probe:_kmeans_vectorised  (scripts/analysis/zone_registry_provenance_probe.py:80-106)
   80| def _kmeans_vectorised(points: np.ndarray, k: int, max_iter: int = 30, seed: int = 1337):
   81|     """numpy mirror of discover_zones._kmeans. Same init draw, same tie-break, same stop."""
   82|     import random as _random
   83| 
   84|     rng = _random.Random(seed)
   85|     n, dim = points.shape
   86|     if n == 0 or k <= 0:
   87|         return np.array([], dtype=int), np.zeros((0, dim))
   88|     # dz: centers = [points[rng.randrange(n)][:] for _ in range(k)] — same draw order.
   89|     centers = np.array([points[rng.randrange(n)] for _ in range(k)], dtype=np.float64)
   90|     assignments = np.zeros(n, dtype=int)
   91| 
   92|     for _ in range(max_iter):
   93|         # squared euclidean; argmin returns FIRST minimum, matching dz's strict `d < best_d`
   94|         d2 = ((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
   95|         new_assign = d2.argmin(axis=1)
   96|         changed = bool((new_assign != assignments).any())
   97|         assignments = new_assign
   98| 
   99|         # recompute centers; empty clusters retain their previous center (as dz does)
  100|         for c in range(k):
  101|             mask = assignments == c
  102|             if mask.any():
  103|                 centers[c] = points[mask].mean(axis=0)
  104|         if not changed:
  105|             break
  106|     return assignments, centers

### scripts.analysis.zone_registry_provenance_probe:_kmeans_vectorised_chunked  (scripts/analysis/zone_registry_provenance_probe.py:109-133)
  109| def _kmeans_vectorised_chunked(points: np.ndarray, k: int, max_iter: int = 30,
  110|                                seed: int = 1337, chunk: int = 20000):
  111|     """Same as above but chunked over rows to bound peak memory on large corpora."""
  112|     import random as _random
  113| 
  114|     rng = _random.Random(seed)
  115|     n, dim = points.shape
  116|     centers = np.array([points[rng.randrange(n)] for _ in range(k)], dtype=np.float64)
  117|     assignments = np.zeros(n, dtype=int)
  118| 
  119|     for _ in range(max_iter):
  120|         new_assign = np.empty(n, dtype=int)
  121|         for s in range(0, n, chunk):
  122|             blk = points[s:s + chunk]
  123|             d2 = ((blk[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
  124|             new_assign[s:s + chunk] = d2.argmin(axis=1)
  125|         changed = bool((new_assign != assignments).any())
  126|         assignments = new_assign
  127|         for c in range(k):
  128|             mask = assignments == c
  129|             if mask.any():
  130|                 centers[c] = points[mask].mean(axis=0)
  131|         if not changed:
  132|             break
  133|     return assignments, centers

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


============================== PACKET D-0236 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0236 (tier D) - root scripts.auto_train_from_opportunities:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _scan_instrument -> _run -> _compress -> _train_instrument -> _merge_logs -> _train_merged -> _maybe_promote
- Called from: scripts.auto_train_from_opportunities:_refresh_zones
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### scripts.auto_train_from_opportunities:main  (scripts/auto_train_from_opportunities.py:184-400)
  184| def main(argv=None) -> int:
  185|     ap = argparse.ArgumentParser(description=__doc__)
  186|     ap.add_argument("--data-dir", type=Path, default=Path("data"))
  187|     ap.add_argument("--instruments", nargs="+",
  188|                     default=["EURUSD", "GBPUSD", "AUDUSD", "USDJPY",
  189|                              "EURCAD", "XAUUSD", "BTCUSDT", "ETHUSDT"])
  190|     ap.add_argument("--output-logs", type=Path, default=Path("logs"))
  191|     ap.add_argument("--results-dir", type=Path, default=Path("results"),
  192|                     help="Base directory for per-instrument calibration reports "
  193|                          "(default: results/). Reports go to results/{instrument}/.")
  194|     ap.add_argument("--model-version", default=None,
  195|                     help="Defaults to v5_auto_<UTC date>")
  196|     ap.add_argument("--max-forward-candles", type=int, default=40)
  197|     ap.add_argument("--warmup-candles", type=int, default=30)
  198|     ap.add_argument("--trail-mult", type=float, default=0.5,
  199|                     help="Trailing stop multiple forwarded to opportunity_scanner.py "
  200|                          "(default=0.5; 0.5R trail populates all 4 Gaussian classes)")
  201|     ap.add_argument("--per-instrument", action=argparse.BooleanOptionalAction,
  202|                     default=True,
  203|                     help="Train a separate model per instrument (default: True). "
  204|                          "--no-per-instrument merges all instruments and trains once "
  205|                          "(legacy behaviour).")
  206|     ap.add_argument("--promote-if-approved", action="store_true",
  207|                     help="Call promote_gaussian() if phase5 returns success")
  208|     ap.add_argument("--no-promote", action="store_true",
  209|                     help="Force promotion off even when --promote-if-approved is set")
  210|     ap.add_argument("--refresh-zones", action="store_true",
  211|                     help="After phase5 succeeds for an instrument, re-cluster its "
  212|                          "opportunities into a fresh zone registry via "
  213|                          "scripts/research/discover_zones.py. Independent of "
  214|                          "Gaussian promotion outcome.")
  215|     ap.add_argument("--zones-extra", nargs="*", default=[],
  216|                     help="Extra args forwarded verbatim to discover_zones.py "
  217|                          "(e.g. --n-clusters 12  --subsample 5)")
  218|     ap.add_argument("--phase5-extra", nargs="*", default=[],
  219|                     help="Extra args forwarded verbatim to phase5_calibration.py "
  220|                          "(e.g. --tradenet  or  --feature-subset retest_depth,...)")
  221|     ap.add_argument("--run-id", default=None,
  222|                     help="Shared run identifier for this pipeline run (UTC if omitted). "
  223|                          "Child of --trace-id. Scopes outputs to {dir}/{instrument}/{run_id}/.")
  224|     ap.add_argument("--trace-id", required=True,
  225|                     help="Campaign TraceID (TR-*). Fail-closed; inherited by scanner.")
  226|     ap.add_argument("--analysis-id", required=True,
  227|                     help="Unique analysis id on the opportunity layer (AN-*). "
  228|                          "Fail-closed; forwarded to scanner (header + every row). "
  229|                          "Nesting: trace_id (campaign) → analysis_id (analysis) → run_id (pass).")
  230|     args = ap.parse_args(argv)
  231| 
  232|     logging.basicConfig(
  233|         level=logging.INFO,
  234|         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
  235|     )
  236| 
  237|     sys.path.insert(0, str(_REPO_ROOT / "src"))
  238| 
  239|     from datetime import datetime, timezone
  240|     now = datetime.now(timezone.utc)
  241|     run_id     = args.run_id or now.strftime("%Y%m%d_%H%M%S")
  242|     trace_id   = (args.trace_id or "").strip()
  243|     if not trace_id:
  244|         raise SystemExit("trace_id is required (fail-closed; campaign TraceID, not run_id)")
  245|     analysis_id = (args.analysis_id or "").strip()
  246|     if not analysis_id:
  247|         raise SystemExit(
  248|             "analysis_id is required (fail-closed; unique analysis id on the opportunity layer, "
  249|             "AN-*; not a run_id and not a campaign trace_id)"
  250|         )
  251|     version    = args.model_version or f"v5_auto_{now.strftime('%Y%m%d')}"
  252|     _LOG.info("Pipeline run_id=%s  trace_id=%s  analysis_id=%s  version=%s", run_id, trace_id, analysis_id, version)
  253|     output_dir = args.output_logs
  254|     output_dir.mkdir(parents=True, exist_ok=True)
  255|     args.results_dir.mkdir(parents=True, exist_ok=True)
  256|     # base_dir: phase5 uses it as root for both models/ and results/
  257|     base_dir = _REPO_ROOT
  258| 
  259|     # ── 1. Scan all instruments ───────────────────────────────────────────────
  260|     scanned: list[tuple[str, Path]] = []   # (instrument, opp_path)
  261|     for instr in args.instruments:
  262|         p = _scan_instrument(
  263|             args.data_dir, instr, output_dir,
  264|             args.max_forward_candles, args.warmup_candles,
  265|             trail_mult=args.trail_mult,
  266|             run_id=run_id,
  267|             trace_id=trace_id,
  268|             analysis_id=analysis_id,
  269|         )
  270|         if p is not None and p.exists():
  271|             scanned.append((instr, p))
  272| 
  273|     if not scanned:
  274|         _LOG.error("No opportunity logs produced — aborting.")
  275|         return 1
  276| 
  277|     instrs_done   = [i for i, _ in scanned]
  278|     per_instr_paths = [p for _, p in scanned]
  279| 
  280|     # ── 2. Per-instrument compress + train (default path) ────────────────────
  281|     results_summary: list[dict] = []
  282| 
  283|     if args.per_instrument:
  284|         for instr, opp_path in scanned:
  285|             # 2a. Compress (per-coin summary) — output auto-resolves from JSONL run_header
  286|             rc_compress = _compress(opp_path, None, instrument=instr)
  287|             if rc_compress != 0:
  288|                 _LOG.warning("Log compression failed for %s — continuing.", instr)
  289| 
  290|             # 2b. Train (per-coin model; report → results/{instr}/{run_id}/)
  291|             rc_train = _train_instrument(
  292|                 opp_path, instr, version, args.results_dir, base_dir,
  293|                 args.phase5_extra or [],
  294|             )
  295|             # Report path mirrors what phase5 writes (run-scoped)
  296|             report = str(args.results_dir / instr / run_id / f"p5_calibration_{version}.json")
  297|             entry = {
  298|                 "instrument":    instr,
  299|                 "run_id":        run_id,
  300|                 "trace_id":      trace_id,
  301|                 "analysis_id":  analysis_id,
  302|                 "opportunities": str(opp_path),
  303|                 "report":        report,
  304|                 "rc":            rc_train,
  305|             }
  306|             results_summary.append(entry)
  307|             if rc_train == 0:
  308|                 _LOG.info("✓ %s: phase5 complete", instr)
  309|                 print(f"OUTPUT:report:{entry['report']}")
  310|             else:
  311|                 _LOG.error("✗ %s: phase5 failed (rc=%d) — continuing other instruments.",
  312|                            instr, rc_train)
  313| 
  314|         # 2c. Merged log (analysis / LLM retrospective only — not used for training)
  315|         merged_path = output_dir / f"opportunities_merged_{version}.jsonl"
  316|         _merge_logs(per_instr_paths, merged_path)
  317|         _LOG.info("All-instrument merged log -> %s", merged_path)
  318| 
  319|     else:
  320|         # ── Legacy: merge all then train once ────────────────────────────────
  321|         merged_path = output_dir / f"opportunities_merged_{version}.jsonl"
  322|         _merge_logs(per_instr_paths, merged_path)
  323|         _LOG.info("Merged %d files -> %s", len(per_instr_paths), merged_path)
  324| 
  325|         summary_path = output_dir / f"compressed_{version}.json"
  326|         if _compress(merged_path, summary_path) != 0:
  327|             _LOG.warning("Log compression failed — continuing without summary.")
  328| 
  329|         rc = _train_merged(merged_path, version, base_dir, args.phase5_extra or [])
  330|         if rc != 0:
  331|             _LOG.error("Phase-5 calibration failed (rc=%d).", rc)
  332|             return rc
  333| 
  334|         results_summary = [{
  335|             "instrument": "MERGED",
  336|             "opportunities": str(merged_path),
  337|             "compressed":    str(summary_path),
  338|             "rc":            rc,
  339|         }]
  340| 
  341|     # ── 3. (LLM hypertuning round-trip wired through scripts/groq_bridge/.
  342|     #        Trigger manually: prepare_retrospective.py + ingest_response.py)
  343| 
  344|     # ── 4. Promote ───────────────────────────────────────────────────────────
  345|     if args.promote_if_approved and not args.no_promote:
  346|         for entry in results_summary:
  347|             if entry["rc"] != 0:
  348|                 continue
  349|             promo_version = version if entry["instrument"] == "MERGED" else version
  350|             # MERGED bundles are tagged as a synthetic instrument key so the active
  351|             # pointer doesn't collide with single-instrument runs.
  352|             promo_instrument = (
  353|                 "MERGED" if entry["instrument"] == "MERGED" else entry["instrument"]
  354|             )
  355|             try:
  356|                 _maybe_promote(promo_version, promo_instrument)
  357|             except Exception as exc:
  358|                 _LOG.error("Promotion for %s raised: %s", entry["instrument"], exc)
  359| 
  360|     # ── 5. Refresh zone registry (per-instrument only — MERGED has no run_id) ─
  361|     if args.refresh_zones:
  362|         for entry in results_summary:
  363|             if entry["rc"] != 0 or entry["instrument"] == "MERGED":
  364|                 continue
  365|             try:
  366|                 rc_zones = _refresh_zones(
  367|                     Path(entry["opportunities"]),
  368|                     entry["instrument"],
  369|                     version,
  370|                     entry["run_id"],
  371|                     args.zones_extra or [],
  372|                 )
  373|             except Exception as exc:
  374|                 _LOG.error("Zone refresh for %s raised: %s", entry["instrument"], exc)
  375|                 continue
  376|             if rc_zones == 0:
  377|                 _LOG.info("✓ %s: zone refresh complete", entry["instrument"])
  378|             else:
  379|                 _LOG.error("✗ %s: zone refresh failed (rc=%d)",
  380|                            entry["instrument"], rc_zones)
  381|                 _emit_integrity(
  382|                     "ZONE_REFRESH_FAILED", "ERROR",
  383|                     {"instrument": entry["instrument"], "version": version,
  384|                      "run_id": entry["run_id"], "rc": rc_zones},
  385|                 )
  386| 
  387|     # ── Final summary ────────────────────────────────────────────────────────
  388|     any_failure = any(e["rc"] != 0 for e in results_summary)
  389|     summary_payload = {
  390|         "run_id":                 run_id,
  391|         "trace_id":               trace_id,
  392|         "analysis_id":            analysis_id,
  393|         "version":                version,
  394|         "per_instrument":         args.per_instrument,
  395|         "instruments_attempted":  args.instruments,
  396|         "instruments_scanned":    instrs_done,
  397|         "per_instrument_results": results_summary,
  398|     }
  399|     print(json.dumps(summary_payload, indent=2))
  400|     return 1 if any_failure else 0

### scripts.auto_train_from_opportunities:_scan_instrument  (scripts/auto_train_from_opportunities.py:42-69)
   42| def _scan_instrument(data_dir: Path, instrument: str, output_dir: Path,
   43|                      max_forward_candles: int, warmup_candles: int,
   44|                      trail_mult: float = 0.5,
   45|                      run_id: str = "",
   46|                      trace_id: str = "",
   47|                      analysis_id: str = "") -> Path | None:
   48|     csv_path = data_dir / f"{instrument}_M15.csv"
   49|     if not csv_path.exists():
   50|         _LOG.warning("Skip %s: %s not found", instrument, csv_path)
   51|         return None
   52|     scanner = _REPO_ROOT / "scripts" / "research" / "opportunity_scanner.py"
   53|     rc = _run([
   54|         sys.executable, str(scanner),
   55|         "--csv", str(csv_path),
   56|         "--instrument", instrument,
   57|         "--max-forward-candles", str(max_forward_candles),
   58|         "--warmup-candles", str(warmup_candles),
   59|         "--output-dir", str(output_dir),
   60|         "--trail-mult", str(trail_mult),
   61|         "--run-id", run_id,
   62|         "--trace-id", trace_id,
   63|         "--analysis-id", analysis_id,
   64|     ])
   65|     if rc != 0:
   66|         _LOG.error("Scanner failed for %s (rc=%d)", instrument, rc)
   67|         return None
   68|     # Run-scoped output path: {output_dir}/{instrument}/{run_id}/opportunities.jsonl
   69|     return output_dir / instrument / run_id / "opportunities.jsonl"

### scripts.auto_train_from_opportunities:_compress  (scripts/auto_train_from_opportunities.py:81-91)
   81| def _compress(opp_path: Path, summary_path: "Path | None", instrument: str = "") -> int:
   82|     compress_script = _REPO_ROOT / "scripts" / "analysis" / "compress_logs_for_llm.py"
   83|     cmd = [
   84|         sys.executable, str(compress_script),
   85|         "--logs", str(opp_path),
   86|     ]
   87|     if summary_path is not None:
   88|         cmd += ["--output", str(summary_path)]
   89|     if instrument:
   90|         cmd += ["--instrument", instrument]
   91|     return _run(cmd)

### scripts.auto_train_from_opportunities:_train_instrument  (scripts/auto_train_from_opportunities.py:94-110)
   94| def _train_instrument(opp_path: Path, instrument: str, version: str,
   95|                       results_dir: Path, base_dir: Path,
   96|                       extra_args: list[str]) -> int:
   97|     """Run phase5_calibration for a single instrument's opportunity log.
   98|     Report goes to results_dir/{instrument}/p5_calibration_{version}.json.
   99|     """
  100|     phase5 = _REPO_ROOT / "scripts" / "training" / "phase5_calibration.py"
  101|     (results_dir / instrument).mkdir(parents=True, exist_ok=True)
  102|     cmd = [
  103|         sys.executable, str(phase5),
  104|         "--opportunities", str(opp_path),
  105|         "--version", version,
  106|         "--instrument", instrument,
  107|         "--base", str(base_dir),
  108|         "--train",
  109|     ] + extra_args
  110|     return _run(cmd)

### scripts.auto_train_from_opportunities:_merge_logs  (scripts/auto_train_from_opportunities.py:72-78)
   72| def _merge_logs(paths: list[Path], merged_path: Path) -> Path:
   73|     merged_path.parent.mkdir(parents=True, exist_ok=True)
   74|     with merged_path.open("w", encoding="utf-8") as out:
   75|         for p in paths:
   76|             with p.open("r", encoding="utf-8") as fh:
   77|                 shutil.copyfileobj(fh, out)
   78|     return merged_path

### scripts.auto_train_from_opportunities:_train_merged  (scripts/auto_train_from_opportunities.py:113-124)
  113| def _train_merged(merged_path: Path, version: str, base_dir: Path,
  114|                   extra_args: list[str]) -> int:
  115|     """Legacy: run phase5_calibration on the merged all-instruments log."""
  116|     phase5 = _REPO_ROOT / "scripts" / "training" / "phase5_calibration.py"
  117|     cmd = [
  118|         sys.executable, str(phase5),
  119|         "--opportunities", str(merged_path),
  120|         "--version", version,
  121|         "--base", str(base_dir),
  122|         "--train",
  123|     ] + extra_args
  124|     return _run(cmd)

### scripts.auto_train_from_opportunities:_maybe_promote  (scripts/auto_train_from_opportunities.py:155-181)
  155| def _maybe_promote(version: str, instrument: str) -> None:
  156|     try:
  157|         from core.model_registry import promote_gaussian  # type: ignore
  158|     except Exception as exc:
  159|         _LOG.error("Promotion import failed for %s: %s", version, exc)
  160|         _emit_integrity(
  161|             "PROMOTION_EXCEPTION", "CRITICAL",
  162|             {"version": version, "instrument": instrument, "stage": "import", "error": str(exc)},
  163|         )
  164|         return
  165|     try:
  166|         ok, reason = promote_gaussian(version, instrument=instrument)
  167|     except Exception as exc:
  168|         _LOG.exception("Promotion crashed for %s", version)
  169|         _emit_integrity(
  170|             "PROMOTION_EXCEPTION", "CRITICAL",
  171|             {"version": version, "instrument": instrument,
  172|              "stage": "promote_gaussian", "error": str(exc)},
  173|         )
  174|         return
  175|     _LOG.info("Promotion attempt for %s (%s): ok=%s reason=%s",
  176|               version, instrument, ok, reason)
  177|     if not ok:
  178|         _emit_integrity(
  179|             "PROMOTION_FAILED", "CRITICAL",
  180|             {"version": version, "instrument": instrument, "reason": reason},
  181|         )
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.auto_train_from_opportunities:_refresh_zones  scripts/auto_train_from_opportunities.py:127  `def _refresh_zones(opp_path: Path, instrument: str, version: str, run_id: str,`  - Re-cluster opportunities into a fresh zone registry and promote via
- scripts.auto_train_from_opportunities:_emit_integrity  scripts/auto_train_from_opportunities.py:143  `def _emit_integrity(event: str, severity: str, payload: dict) -> None:`  - Emit one integrity event; never raises (matches bitnet/* fallback pattern).
- core.model_registry:promote_gaussian  src/core/model_registry.py:1369  `def promote_gaussian(`
TRIVIAL (omitted, <= 4 lines): _run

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


============================== PACKET D-0237 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0237 (tier D) - root scripts.backtest.manual_backtest:find_csv
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): find_csv -> DynamicThreshold.update [i] -> DynamicThreshold.threshold [i] -> analyse [i] -> log_run [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.backtest.manual_backtest:find_csv  (scripts/backtest/manual_backtest.py:30-41)
   30| def find_csv() -> str:
   31|     candidates = [
   32|         "/mnt/user-data/uploads/XAUUSD_M15_real.csv",
   33|         "/mnt/user-data/uploads/BTCUSDT_M15_real.csv",
   34|     ]
   35|     for c in candidates:
   36|         if Path(c).exists():
   37|             return c
   38|     # fallback: first CSV in uploads
   39|     for f in Path("/mnt/user-data/uploads").glob("*.csv"):
   40|         return str(f)
   41|     raise FileNotFoundError("No CSV found in /mnt/user-data/uploads/")

### scripts.backtest.manual_backtest:DynamicThreshold.threshold  (scripts/backtest/manual_backtest.py:192-198)
  192|     def threshold(self) -> float:
  193|         if len(self.history) < DYN_WARMUP:
  194|             return DYN_MID
  195|         wr = sum(self.history) / len(self.history)
  196|         if wr < 0.45:   return DYN_TIGHT
  197|         if wr > 0.60:   return DYN_LOOSE
  198|         return DYN_MID

### scripts.backtest.manual_backtest:analyse  (scripts/backtest/manual_backtest.py:620-668)
  620| def analyse(trades: list[dict]) -> dict:
  621|     closed = [t for t in trades if t.get("pnl_rr_net") is not None]
  622|     if not closed:
  623|         return {}
  624| 
  625|     rrs   = [t["pnl_rr_net"] for t in closed]
  626|     wins  = [r for r in rrs if r > 0]
  627|     losses= [r for r in rrs if r <= 0]
  628|     n     = len(rrs)
  629|     wr    = len(wins) / n
  630|     total = sum(rrs)
  631|     avg   = total / n
  632| 
  633|     gross_w = sum(wins);   gross_l = abs(sum(losses))
  634|     pf = gross_w / gross_l if gross_l > 0 else float("inf")
  635| 
  636|     # Sharpe (per-trade)
  637|     mean = total / n
  638|     if n >= 2:
  639|         var    = sum((r - mean)**2 for r in rrs) / n
  640|         sharpe = mean / math.sqrt(var) if var > 0 else 0.0
  641|     else:
  642|         sharpe = 0.0
  643| 
  644|     # Max drawdown (R-curve)
  645|     eq = pk = dd = 0.0
  646|     for r in rrs:
  647|         eq += r; pk = max(pk, eq); dd = max(dd, pk - eq)
  648| 
  649|     # Pearson corr: ema_momentum_kernel_score vs pnl_rr_net (scored trades only)
  650|     scored = [(t["ema_momentum_kernel_score"], t["pnl_rr_net"])
  651|               for t in closed if t["ema_momentum_kernel_score"] > 0]
  652|     corr = float("nan")
  653|     if len(scored) >= 3:
  654|         gs_v = [s for s,_ in scored]; rr_v = [r for _,r in scored]
  655|         mg, mr = sum(gs_v)/len(gs_v), sum(rr_v)/len(rr_v)
  656|         cov = sum((g-mg)*(r-mr) for g,r in zip(gs_v,rr_v)) / len(gs_v)
  657|         sg  = math.sqrt(sum((g-mg)**2 for g in gs_v) / len(gs_v))
  658|         sr  = math.sqrt(sum((r-mr)**2 for r in rr_v) / len(rr_v))
  659|         corr = cov / (sg * sr) if sg > 0 and sr > 0 else float("nan")
  660| 
  661|     return {
  662|         "total_trades": n, "wins": len(wins), "losses": len(losses),
  663|         "win_rate": round(wr, 4), "avg_rr": round(avg, 4),
  664|         "total_pnl_r": round(total, 4), "max_drawdown_r": round(dd, 4),
  665|         "profit_factor": round(pf, 3) if pf != float("inf") else 999.0,
  666|         "sharpe_per_trade": round(sharpe, 4),
  667|         "gauss_rr_corr": round(corr, 4) if not math.isnan(corr) else "n/a",
  668|     }

### scripts.backtest.manual_backtest:log_run  (scripts/backtest/manual_backtest.py:669-700)
  669| def log_run(stats: dict, instrument: str):
  670|     from pathlib import Path
  671|     import csv
  672|     from datetime import datetime
  673| 
  674|     log_dir = Path("results/tracking")
  675|     log_dir.mkdir(parents=True, exist_ok=True)
  676| 
  677|     file_path = log_dir / "runs.csv"
  678| 
  679|     row = {
  680|         "timestamp": datetime.utcnow().isoformat(),
  681|         "instrument": instrument,
  682|         "trades": stats.get("total_trades", 0),
  683|         "win_rate": stats.get("win_rate", 0),
  684|         "avg_rr": stats.get("avg_rr", 0),
  685|         "total_pnl_r": stats.get("total_pnl_r", 0),
  686|         "max_dd_r": stats.get("max_drawdown_r", 0),
  687|         "profit_factor": stats.get("profit_factor", 0),
  688|         "sharpe": stats.get("sharpe_per_trade", 0),
  689|         "gauss_corr": stats.get("gauss_rr_corr", 0)
  690|         
  691|     }
  692|     
  693| 
  694|     write_header = not file_path.exists()
  695| 
  696|     with open(file_path, "a", newline="") as f:
  697|         writer = csv.DictWriter(f, fieldnames=row.keys())
  698|         if write_header:
  699|             writer.writeheader()
  700|         writer.writerow(row)
TRIVIAL (omitted, <= 4 lines): DynamicThreshold.update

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


============================== PACKET D-0240 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0240 (tier D) - root scripts.build_consolidated_docs:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> write_consolidated -> read_file
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.build_consolidated_docs:main  (scripts/build_consolidated_docs.py:30-136)
   30| def main():
   31|     header_boilerplate = """# Consolidated Document — Full Verbatim Content
   32| 
   33| > **Purpose:** This document contains raw verbatim content from all source files.
   34| > No content has been summarized or modified. Each source file is clearly separated.
   35| > Created: 2026-06-11
   36| 
   37| ---
   38| """
   39| 
   40|     # --- DOC 1: SYSTEM_ARCHITECTURE.md ---
   41|     arch_sources = [
   42|         ("ARCHITECTURE", "docs/ARCHITECTURE.md"),
   43|         ("CONFIG_REFERENCE", "docs/CONFIG_REFERENCE.md"),
   44|         ("SIGNAL_FLOW", "docs/SIGNAL_FLOW.md"),
   45|         ("SCHEMAS", "docs/SCHEMAS.md"),
   46|         ("CODE_MAP", "docs/architecture/code-map.md"),
   47|         ("CODEBASE_STATE_MAP", "docs/architecture/codebase-state-map.md"),
   48|         ("EVENT_TAXONOMY", "docs/architecture/event-taxonomy.md"),
   49|         ("SERVICE_BOUNDARY_MAP", "docs/architecture/service-boundary-map.md"),
   50|         ("ENTRY_EXIT_MAP", "docs/architecture/entry-exit-map.md"),
   51|         ("LLM_GOVERNANCE", "docs/architecture/llm-governance-layer.md"),
   52|         ("GOAL", "docs/architecture/goal.md"),
   53|         ("REPLAY_GOVERNANCE", "docs/architecture/replay-governance.md"),
   54|         ("PIPELINE_LINKAGE", "docs/architecture/pipeline-linkage-spine-as-hypothesis.md"),
   55|         ("CONTROL_PLANE_ARCH", "docs/control_plane/ARCHITECTURE.md"),
   56|         ("CRT_SPINE", "docs/topics/crt-spine.md"),
   57|     ]
   58|     header1 = "# SYSTEM_ARCHITECTURE.md — Full Verbatim Content\n\n" + header_boilerplate
   59|     write_consolidated("SYSTEM_ARCHITECTURE.md", header1, arch_sources)
   60|     
   61|     # --- DOC 2: SYSTEM_OPERATIONS.md ---
   62|     ops_sources = [
   63|         ("CURRENT_STATE", "docs/operations/CURRENT_STATE.md"),
   64|         ("DEPENDENCY_GRAPH", "docs/operations/DEPENDENCY_GRAPH.md"),
   65|         ("KNOWN_ILLUSIONS", "docs/operations/KNOWN_ILLUSIONS.md"),
   66|         ("TRUST_TIER_INDEX", "docs/operations/TRUST_TIER_INDEX.md"),
   67|         ("CONVENTIONS", "docs/CONVENTIONS.md"),
   68|         ("CLI_MATRIX", "docs/CLI_MATRIX.md"),
   69|         ("CURRENT_FINDINGS", "docs/current-findings.md"),
   70|         ("HIDDEN_WIRING_AUDIT", "reports/hidden_wiring_audit.md"),
   71|         ("RUNTIME_CONFIG_REACH", "reports/runtime_config_reachability.md"),
   72|     ]
   73|     header2 = "# SYSTEM_OPERATIONS.md — Full Verbatim Content\n\n" + header_boilerplate
   74|     write_consolidated("SYSTEM_OPERATIONS.md", header2, ops_sources)
   75|     
   76|     # --- DOC 3: EXECUTION_STRATEGIES.md ---
   77|     strategy_sources = [
   78|         ("STRATEGIES", "docs/STRATEGIES.md"),
   79|         ("GOVERNANCE", "docs/GOVERNANCE.md"),
   80|         ("EXECUTION_LOOP", "docs/topics/execution-loop.md"),
   81|         ("FUSION_DECISION", "docs/topics/fusion-decision.md"),
   82|         ("EXECUTION_PLANNING", "docs/topics/execution-planning.md"),
   83|         ("ULTRON_RISK_GATE", "docs/topics/ultron-risk-gate.md"),
   84|         ("LIVE_EXECUTION", "docs/topics/live-execution.md"),
   85|         ("SCORING_ENGINES", "docs/topics/scoring-engines.md"),
   86|         ("REGIME_CLASSIFIER", "docs/topics/regime-classifier.md"),
   87|         ("PORTFOLIO_ALLOCATION", "docs/topics/portfolio-allocation.md"),
   88|         ("PROMOTION_GOVERNANCE", "docs/topics/promotion-governance.md"),
   89|     ]
   90|     header3 = "# EXECUTION_STRATEGIES.md — Full Verbatim Content\n\n" + header_boilerplate
   91|     write_consolidated("EXECUTION_STRATEGIES.md", header3, strategy_sources)
   92|     
   93|     # --- DOC 4: ANALYSIS_AND_FORENSICS.md ---
   94|     analysis_dir = os.path.join(BASE, "docs", "analysis")
   95|     analysis_files = sorted([
   96|         f for f in os.listdir(analysis_dir)
   97|         if f.endswith(".md") and f != "README.md"
   98|     ])
   99|     analysis_sources = []
  100|     for f in analysis_files:
  101|         analysis_sources.append((f.replace(".md","").upper(), f"docs/analysis/{f}"))
  102|     # Add handover and timeline
  103|     analysis_sources.append(("JARVIS_HANDOVER", "docs/handover/JARVIS_CRT_HANDOVER_v3.md"))
  104|     analysis_sources.append(("TIMELINE", "docs/timeline.md"))
  105|     header4 = "# ANALYSIS_AND_FORENSICS.md — Full Verbatim Content\n\n" + header_boilerplate
  106|     write_consolidated("ANALYSIS_AND_FORENSICS.md", header4, analysis_sources)
  107|     
  108|     # --- DOC 5: REFERENCE_AND_GUIDES.md ---
  109|     ref_sources = [
  110|         ("TESTING", "docs/TESTING.md"),
  111|         ("AGENT_REFERENCE", "docs/AGENT_REFERENCE.md"),
  112|         ("CLAUDE", "CLAUDE.md"),
  113|         ("README", "README.md"),
  114|         ("AGENTS", "AGENTS.md"),
  115|         ("ASSISTANT_PROJECT", "assistant_project.md"),
  116|         ("INTENT_ROUTER_PROMPT", "src/agent/prompts/intent_router.md"),
  117|         ("SYSTEM_COPILOT_PROMPT", "src/agent/prompts/system_copilot.md"),
  118|         ("SYSTEM_GOVERNANCE_PROMPT", "src/agent/prompts/system_governance.md"),
  119|         ("SYSTEM_PIPELINE_PROMPT", "src/agent/prompts/system_pipeline.md"),
  120|         ("TOOL_SCHEMA_PROMPT", "src/agent/prompts/tool_schema.md"),
  121|         ("TRAINING_REF", "docs/reference/training.md"),
  122|         ("BASH_CATALOG", "docs/reference/bash-command-catalog.md"),
  123|         ("USER_PROGRESS", "docs/governance/user-progress-registry.md"),
  124|         ("TRAINING_CAL", "docs/topics/training-calibration.md"),
  125|         ("WEIGHT_SEARCH", "docs/topics/weight-search.md"),
  126|         ("FEATURE_SCHEMA", "docs/topics/feature-schema.md"),
  127|     ]
  128|     # Add implementation plans
  129|     impl_dir = os.path.join(BASE, "docs", "implementation_plan")
  130|     if os.path.exists(impl_dir):
  131|         impl_files = sorted([f for f in os.listdir(impl_dir) if f.endswith(".md")])
  132|         for f in impl_files:
  133|             ref_sources.append((f.replace(".md","").upper()[:20], f"docs/implementation_plan/{f}"))
  134|     
  135|     header5 = "# REFERENCE_AND_GUIDES.md — Full Verbatim Content\n\n" + header_boilerplate
  136|     write_consolidated("REFERENCE_AND_GUIDES.md", header5, ref_sources)

### scripts.build_consolidated_docs:write_consolidated  (scripts/build_consolidated_docs.py:17-28)
   17| def write_consolidated(filename, header, source_sections):
   18|     """Write a consolidated doc with header followed by each source section."""
   19|     lines = [header, ""]
   20|     for section_label, source_path in source_sections:
   21|         content = read_file(source_path)
   22|         lines.append(f"---\n## SOURCE FILE: {source_path}\n")
   23|         lines.append(content)
   24|     full = "\n".join(lines)
   25|     outpath = os.path.join(OUT, filename)
   26|     with open(outpath, "w", encoding="utf-8") as f:
   27|         f.write(full)
   28|     print(f"Written {len(full)} bytes to {outpath}")

### scripts.build_consolidated_docs:read_file  (scripts/build_consolidated_docs.py:10-15)
   10| def read_file(path):
   11|     path = os.path.join(BASE, path)
   12|     if not os.path.exists(path):
   13|         return f"\n**ERROR: File not found: {path}**\n"
   14|     with open(path, "r", encoding="utf-8", errors="replace") as f:
   15|         return f.read()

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


============================== PACKET D-0242 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0242 (tier D) - root scripts.context.build_context:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build -> _render_global -> _between -> _read -> _header -> _render_current_state -> _git_branch
- Called from: scripts.context.build_context:_queue_pending, scripts.context.build_context:_recent_session_entries, scripts.context.build_context:_render_dependency_intent, scripts.context.build_context:_render_discussion, scripts.context.build_context:_render_findings

CODE (only these functions are under review; STUBS are context only)
### scripts.context.build_context:main  (scripts/context/build_context.py:276-290)
  276| def main() -> None:
  277|     ap = argparse.ArgumentParser(description=__doc__)
  278|     ap.add_argument("--check", action="store_true", help="print to stdout, write nothing")
  279|     args = ap.parse_args()
  280| 
  281|     files = build()
  282|     if args.check:
  283|         for name, content in files.items():
  284|             print(f"\n===== context/{name} =====\n")
  285|             print(content)
  286|         return
  287|     _OUT_DIR.mkdir(parents=True, exist_ok=True)
  288|     for name, content in files.items():
  289|         (_OUT_DIR / name).write_text(content, encoding="utf-8")
  290|     print(f"wrote {len(files)} files -> {_OUT_DIR.relative_to(_REPO_ROOT).as_posix()}/")

### scripts.context.build_context:build  (scripts/context/build_context.py:264-273)
  264| def build() -> dict[str, str]:
  265|     """Pure: source files -> {filename: content}. No writes, no timestamps (deterministic)."""
  266|     return {
  267|         "01_GLOBAL_CONTEXT.md": _render_global(),
  268|         "02_CURRENT_STATE.md": _render_current_state(),
  269|         "03_FINDINGS.md": _render_findings(),
  270|         "04_DEPENDENCY_AND_INTENT.md": _render_dependency_intent(),
  271|         "05_HANDOFF.md": _render_handoff(),
  272|         "06_DISCUSSION.md": _render_discussion(),
  273|     }

### scripts.context.build_context:_render_global  (scripts/context/build_context.py:147-163)
  147| def _render_global() -> str:
  148|     goal = _between(_read(_GOAL), "## 1. The goal in one paragraph",
  149|                     ("## 2.", "## 1.1", "---")) or "[goal.md §1 not found]"
  150|     summary = _between(_read(_CLAUDE_MD), "## 1. Project Summary",
  151|                        ("## 2.", "---")) or "[CLAUDE.md §1 not found]"
  152|     parts = [_header("01 · Global Context", [_GOAL, _CLAUDE_MD])]
  153|     parts.append("## Goal (plain language)\n\n" + goal)
  154|     parts.append("## What the system is\n\n" + summary)
  155|     parts.append(
  156|         "## Operating doctrines (full text in CLAUDE.md — read there, do not re-derive)\n\n"
  157|         "- §4.0 ORIENT_RUNTIME + Runtime Truth Precedence (branch-scoped, file-driven)\n"
  158|         "- §6.1 Intelligence Compounding (zero intelligence loss; goal-first ROI)\n"
  159|         "- §6.2 Repository Truth Maintenance (zero silent truth divergence)\n"
  160|         "- §6.5 Config-First + Authority Ladder (evidence > doctrine; authority is earned)\n"
  161|         "- §12 Trigger Vocabulary · §13 Multi-LLM Layer\n"
  162|     )
  163|     return "\n\n".join(parts).rstrip() + "\n"

### scripts.context.build_context:_between  (scripts/context/build_context.py:69-84)
   69| def _between(text: str, start_contains: str, stop_prefixes: tuple[str, ...]) -> str:
   70|     """Lines from the one containing `start_contains` up to (excluding) the next line that
   71|     startswith any of `stop_prefixes`. Empty string if the start marker is absent."""
   72|     lines = text.splitlines()
   73|     out: list[str] = []
   74|     capturing = False
   75|     for ln in lines:
   76|         if not capturing:
   77|             if start_contains in ln:
   78|                 capturing = True
   79|                 out.append(ln)
   80|             continue
   81|         if any(ln.startswith(p) for p in stop_prefixes):
   82|             break
   83|         out.append(ln)
   84|     return "\n".join(out).strip()

### scripts.context.build_context:_header  (scripts/context/build_context.py:100-110)
  100| def _header(title: str, sources: list[Path]) -> str:
  101|     src = ", ".join(p.relative_to(_REPO_ROOT).as_posix() for p in sources)
  102|     return (
  103|         f"# {title}\n\n"
  104|         "> **GENERATED — do not edit by hand.** Regenerate with "
  105|         "`python scripts/context/build_context.py` (the `Compile` trigger).\n"
  106|         ">\n"
  107|         "> A *derived view*, not a source of truth (MULTI_LLM_PROTOCOL.md §2: Shared Context is "
  108|         "never authoritative on conflict). Edit the source, then re-Compile.\n"
  109|         f">\n> **Sources:** {src}\n"
  110|     )

### scripts.context.build_context:_render_current_state  (scripts/context/build_context.py:166-197)
  166| def _render_current_state() -> str:
  167|     active = _read(_ACTIVE_VERSION).strip() or "[ACTIVE_VERSION not found]"
  168|     branch = _git_branch()
  169|     parts = [_header("02 · Current State", [_ACTIVE_VERSION, _SESSION_LOG, _QUEUE])]
  170|     parts.append(
  171|         "## Runtime truth (Tier 0)\n\n"
  172|         f"- **ACTIVE_VERSION:** `{active}`  (branch-scoped — see CLAUDE.md §4.0)\n"
  173|         f"- **git branch:** `{branch}`\n"
  174|     )
  175| 
  176|     entries = _recent_session_entries(_SESSION_ENTRIES)
  177|     if entries:
  178|         lines = [f"## Recent SESSION LOG (last {len(entries)})", ""]
  179|         for e in entries:
  180|             lines.append(f"- **{e['date']}** — {e['topic']}")
  181|             if e["next"]:
  182|                 lines.append(f"  - next: {e['next']}")
  183|         parts.append("\n".join(lines))
  184|     else:
  185|         parts.append("## Recent SESSION LOG\n\n[assistant_project.md not found]")
  186| 
  187|     pending = _queue_pending(_NEXT_STEPS)
  188|     if pending:
  189|         lines = [f"## NEXT_10_STEPS (from multi_llm/build_queue.jsonl)", ""]
  190|         for r in pending:
  191|             conf = f" · conf {r['confidence']}%" if r.get("confidence") is not None else ""
  192|             lines.append(f"- `{r['id']}` (Epic {r.get('epic')}) {r.get('title','')}{conf}")
  193|         parts.append("\n".join(lines))
  194|     else:
  195|         parts.append("## NEXT_10_STEPS\n\n[build_queue.jsonl empty — run "
  196|                      "`python scripts/context/seed_build_queue.py`]")
  197|     return "\n\n".join(parts).rstrip() + "\n"

### scripts.context.build_context:_git_branch  (scripts/context/build_context.py:87-97)
   87| def _git_branch() -> str:
   88|     try:
   89|         r = subprocess.run(
   90|             ["git", "rev-parse", "--abbrev-ref", "HEAD"],
   91|             cwd=_REPO_ROOT, capture_output=True, text=True, timeout=5,
   92|         )
   93|         if r.returncode == 0 and r.stdout.strip():
   94|             return r.stdout.strip()
   95|     except (OSError, subprocess.SubprocessError):
   96|         pass
   97|     return "unknown"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.context.build_context:_render_findings  scripts/context/build_context.py:200  `def _render_findings() -> str:`
- scripts.context.build_context:_render_dependency_intent  scripts/context/build_context.py:213  `def _render_dependency_intent() -> str:`
- scripts.context.build_context:_render_handoff  scripts/context/build_context.py:233  `def _render_handoff() -> str:`
- scripts.context.build_context:_render_discussion  scripts/context/build_context.py:254  `def _render_discussion() -> str:`
- scripts.context.build_context:_recent_session_entries  scripts/context/build_context.py:113  `def _recent_session_entries(n: int) -> list[dict]:`
- scripts.context.build_context:_queue_pending  scripts/context/build_context.py:129  `def _queue_pending(n: int) -> list[dict]:`
TRIVIAL (omitted, <= 4 lines): _read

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


============================== PACKET D-0245 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0245 (tier D) - root scripts.context.pack_story:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.context.pack_story:main  (scripts/context/pack_story.py:27-42)
   27| def main() -> None:
   28|     ap = argparse.ArgumentParser(description=__doc__)
   29|     ap.add_argument("--story", required=True, help="STORY-x.y id (from multi_llm/build_queue.jsonl)")
   30|     ap.add_argument("--add", action="append", default=[], help="extra file path to include (repeatable)")
   31|     ap.add_argument("--budget", type=int, default=DEFAULT_BUDGET, help="approx token budget")
   32|     ap.add_argument("--check", action="store_true", help="print to stdout, write nothing")
   33|     args = ap.parse_args()
   34| 
   35|     content = build_pack(args.story, extra_paths=tuple(args.add), budget=args.budget)
   36|     if args.check:
   37|         print(content)
   38|         return
   39|     out = _REPO_ROOT / "context" / "packs" / f"{args.story}.md"
   40|     out.parent.mkdir(parents=True, exist_ok=True)
   41|     out.write_text(content, encoding="utf-8")
   42|     print(f"wrote {out.relative_to(_REPO_ROOT).as_posix()}")
STUBS (callees outside this flow - signature + first docstring line only)
- multi_llm.context_pack:build_pack  src/multi_llm/context_pack.py:50  `def build_pack(story_id: str, *, extra_paths: tuple[str, ...] = (), budget: int = DEFAULT_BUDGET) -> str:`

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


============================== PACKET D-0267 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0267 (tier D) - root scripts.evaluation.gold_remap:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_manifest_files -> _norm -> index_by_basename -> _basename -> _stem -> find_census_replacement -> remap_question
- Called from: scripts.evaluation.gold_remap:pick_living_twin

CODE (only these functions are under review; STUBS are context only)
### scripts.evaluation.gold_remap:main  (scripts/evaluation/gold_remap.py:384-448)
  384| def main() -> None:
  385|     EVAL.mkdir(parents=True, exist_ok=True)
  386|     if not GOLD.exists():
  387|         raise SystemExit(f"missing {GOLD}")
  388| 
  389|     raw = GOLD.read_bytes()
  390|     if not ORIGINAL.exists():
  391|         ORIGINAL.write_bytes(raw)
  392|         print(f"saved original -> {ORIGINAL} ({len(raw)} bytes)")
  393|     else:
  394|         print(f"original already present ({ORIGINAL.stat().st_size} bytes)")
  395| 
  396|     data = json.loads(raw.decode("utf-8"))
  397|     indexed = load_manifest_files()
  398|     by_base = index_by_basename(indexed)
  399|     census_repl = find_census_replacement(indexed, by_base)
  400|     print("census replacement:", census_repl)
  401| 
  402|     per_q = []
  403|     n_changed = 0
  404|     n_unmatched = 0
  405|     for q in data.get("questions") or []:
  406|         entry = remap_question(q, indexed, by_base, census_repl)
  407|         per_q.append(entry)
  408|         if entry["changed"]:
  409|             n_changed += 1
  410|         n_unmatched += len(entry["unmatched"])
  411| 
  412|     meta = data.setdefault("meta", {})
  413|     meta["gold_remapped_at"] = _utc()
  414|     meta["gold_remap"] = {
  415|         "source": "benchmark_100.json",
  416|         "original_preserved": str(ORIGINAL.relative_to(ROOT)).replace("\\", "/"),
  417|         "questions_changed": n_changed,
  418|         "unmatched_refs": n_unmatched,
  419|         "index_files": len(indexed),
  420|         "census_replacement": census_repl,
  421|     }
  422|     notes = meta.setdefault("validation_notes", [])
  423|     note = (
  424|         f"{_utc()}: expected_domains remapped to truth classes; legacy kept in "
  425|         "expected_domains_legacy. Absent census JSON dropped/replaced. Basename "
  426|         "twins added for HISTORICAL/plan refs when CURRENT exists."
  427|     )
  428|     if note not in notes:
  429|         notes.append(note)
  430| 
  431|     REMAPPED.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  432|     # Optionally point default gold at remapped via sidecar pointer (do not overwrite original bytes)
  433|     pointer = EVAL / "benchmark_100.active"
  434|     pointer.write_text("benchmark_100.remapped.json\n", encoding="utf-8")
  435| 
  436|     report = {
  437|         "generated_at": _utc(),
  438|         "index_files": len(indexed),
  439|         "questions_total": len(per_q),
  440|         "questions_changed": n_changed,
  441|         "unmatched_refs": n_unmatched,
  442|         "census_replacement": census_repl,
  443|         "per_question": per_q,
  444|     }
  445|     REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  446|     print(f"wrote {REMAPPED}")
  447|     print(f"wrote {REPORT}")
  448|     print(f"changed={n_changed} unmatched_refs={n_unmatched}")

### scripts.evaluation.gold_remap:load_manifest_files  (scripts/evaluation/gold_remap.py:75-141)
   75| def load_manifest_files() -> set[str]:
   76|     files: set[str] = set()
   77|     for cand in MANIFEST_CANDIDATES:
   78|         if not cand.exists():
   79|             continue
   80|         if cand.suffix == ".jsonl":
   81|             with cand.open(encoding="utf-8") as fh:
   82|                 for line in fh:
   83|                     line = line.strip()
   84|                     if not line:
   85|                         continue
   86|                     row = json.loads(line)
   87|                     fp = row.get("filepath") or row.get("path") or row.get("file")
   88|                     if fp:
   89|                         files.add(_norm(str(fp)))
   90|             print(f"manifest jsonl: {cand} -> {len(files)} files")
   91|             return files
   92|         data = json.loads(cand.read_text(encoding="utf-8"))
   93|         if isinstance(data, list):
   94|             for row in data:
   95|                 if isinstance(row, str):
   96|                     files.add(_norm(row))
   97|                 elif isinstance(row, dict):
   98|                     fp = row.get("filepath") or row.get("path") or row.get("file")
   99|                     if fp:
  100|                         files.add(_norm(str(fp)))
  101|         elif isinstance(data, dict):
  102|             for key in ("files", "filepaths", "entries", "paths"):
  103|                 arr = data.get(key)
  104|                 if isinstance(arr, list):
  105|                     for row in arr:
  106|                         if isinstance(row, str):
  107|                             files.add(_norm(row))
  108|                         elif isinstance(row, dict):
  109|                             fp = row.get("filepath") or row.get("path") or row.get("file")
  110|                             if fp:
  111|                                 files.add(_norm(str(fp)))
  112|             # sometimes keyed by path
  113|             if not files:
  114|                 for k, v in data.items():
  115|                     if isinstance(k, str) and ("/" in k or "\\" in k):
  116|                         files.add(_norm(k))
  117|                     if isinstance(v, dict):
  118|                         fp = v.get("filepath") or v.get("path")
  119|                         if fp:
  120|                             files.add(_norm(str(fp)))
  121|         print(f"manifest: {cand} -> {len(files)} files")
  122|         if files:
  123|             return files
  124|     # Fallback: distinct filepaths from chunks.parquet
  125|     chunks_pq = ROOT / "data" / "rag" / "chunks.parquet"
  126|     if chunks_pq.exists():
  127|         try:
  128|             import duckdb
  129| 
  130|             con = duckdb.connect()
  131|             rows = con.execute(
  132|                 "SELECT DISTINCT filepath FROM read_parquet(?)",
  133|                 [str(chunks_pq).replace("\\", "/")],
  134|             ).fetchall()
  135|             con.close()
  136|             files = {_norm(r[0]) for r in rows if r and r[0]}
  137|             print(f"chunks.parquet distinct filepaths -> {len(files)}")
  138|             return files
  139|         except Exception as exc:
  140|             print("parquet fallback failed:", exc)
  141|     raise SystemExit("No index_manifest / chunks.parquet file list found")

### scripts.evaluation.gold_remap:index_by_basename  (scripts/evaluation/gold_remap.py:144-149)
  144| def index_by_basename(files: set[str]) -> dict[str, list[str]]:
  145|     by: dict[str, list[str]] = defaultdict(list)
  146|     for fp in files:
  147|         by[_basename(fp).lower()].append(fp)
  148|         by[_stem(fp).lower()].append(fp)
  149|     return by

### scripts.evaluation.gold_remap:find_census_replacement  (scripts/evaluation/gold_remap.py:179-196)
  179| def find_census_replacement(indexed: set[str], by_base: dict[str, list[str]]) -> str | None:
  180|     keys = [
  181|         "python_source_static_census",
  182|         "static_census",
  183|         "source_census",
  184|     ]
  185|     for k in keys:
  186|         for fp in by_base.get(k.lower(), []):
  187|             low = fp.lower()
  188|             if low.endswith(".md") or "docs/" in low:
  189|                 return fp
  190|     # broader search
  191|     for fp in sorted(indexed):
  192|         low = fp.lower()
  193|         if "census" in low and (low.endswith(".md") or "docs/" in low):
  194|             if "python_source_static_census" not in low:
  195|                 return fp
  196|     return None

### scripts.evaluation.gold_remap:remap_question  (scripts/evaluation/gold_remap.py:233-381)
  233| def remap_question(
  234|     q: dict[str, Any],
  235|     indexed: set[str],
  236|     by_base: dict[str, list[str]],
  237|     census_repl: str | None,
  238| ) -> dict[str, Any]:
  239|     """Return per-question report entry; mutates q in place."""
  240|     qid = q.get("id")
  241|     old_files = list(q.get("expected_files") or [])
  242|     new_files: list[str] = []
  243|     rules: list[str] = []
  244|     unmatched: list[str] = []
  245| 
  246|     for ef in old_files:
  247|         n = _norm(ef)
  248|         base = _basename(n)
  249| 
  250|         # Rule 1: drop / replace absent census artifacts
  251|         if base in ABSENT_DROP or n.endswith(tuple(ABSENT_DROP)):
  252|             if census_repl:
  253|                 if census_repl not in new_files:
  254|                     new_files.append(census_repl)
  255|                 rules.append(f"R1_replace_absent_census:{n}->{census_repl}")
  256|             else:
  257|                 rules.append(f"R1_drop_absent_census:{n}")
  258|             continue
  259| 
  260|         # Static path aliases
  261|         if n in STATIC_PATH_ALIASES or n.rstrip("/") in STATIC_PATH_ALIASES:
  262|             key = n if n in STATIC_PATH_ALIASES else n.rstrip("/")
  263|             repl = STATIC_PATH_ALIASES[key]
  264|             if repl in indexed or True:
  265|                 if repl not in new_files:
  266|                     new_files.append(repl)
  267|                 rules.append(f"R3_static_alias:{n}->{repl}")
  268|                 continue
  269| 
  270|         if n in indexed:
  271|             if n not in new_files:
  272|                 new_files.append(n)
  273|             # Rule 3: if HISTORICAL/plan and CURRENT twin exists, ADD twin
  274|             if looks_historical_path(n):
  275|                 twin = None
  276|                 # Prefer same basename under src/ or docs/architecture
  277|                 for cand in by_base.get(_basename(n).lower(), []):
  278|                     if cand == n:
  279|                         continue
  280|                     if looks_historical_path(cand):
  281|                         continue
  282|                     twin = cand
  283|                     break
  284|                 if twin and twin not in new_files:
  285|                     new_files.append(twin)
  286|                     rules.append(f"R3_add_current_twin:{n}->{twin}")
  287|             continue
  288| 
  289|         # Basename match in index
  290|         cands = by_base.get(base.lower(), []) or by_base.get(_stem(n).lower(), [])
  291|         if cands:
  292|             # Prefer exact suffix match / shortest living path
  293|             def rank(fp: str) -> tuple[int, int]:
  294|                 pen = 5 if looks_historical_path(fp) else 0
  295|                 return (pen, len(fp))
  296| 
  297|             best = sorted(cands, key=rank)[0]
  298|             if best not in new_files:
  299|                 new_files.append(best)
  300|             rules.append(f"R3_basename_remap:{n}->{best}")
  301|             continue
  302| 
  303|         twin = pick_living_twin(n, by_base, indexed)
  304|         if twin:
  305|             if twin not in new_files:
  306|                 new_files.append(twin)
  307|             rules.append(f"R3_living_twin:{n}->{twin}")
  308|             continue
  309| 
  310|         unmatched.append(n)
  311|         rules.append(f"UNMATCHED:{n}")
  312| 
  313|     # Rule 4: architecture questions naming TRADING_SYSTEM_FRAMEWORK — keep if indexed
  314|     qtext = (q.get("question") or "").lower()
  315|     arch_stem = "docs/architecture/TRADING_SYSTEM_FRAMEWORK.md"
  316|     arch_alts = [
  317|         p for p in indexed if _basename(p).upper().startswith("TRADING_SYSTEM_FRAMEWORK")
  318|     ]
  319|     if "architecture" in qtext or "trading system" in qtext:
  320|         keep = None
  321|         for p in [arch_stem, *arch_alts]:
  322|             if p in indexed:
  323|                 keep = p
  324|                 break
  325|             # case-insensitive
  326|             for ip in indexed:
  327|                 if _norm(ip).lower() == p.lower():
  328|                     keep = ip
  329|                     break
  330|             if keep:
  331|                 break
  332|         if keep and keep not in new_files:
  333|             # only add if question clearly architectural and gold empty or missing framework
  334|             if not any("TRADING_SYSTEM_FRAMEWORK" in f.upper() for f in new_files):
  335|                 if any(
  336|                     k in qtext
  337|                     for k in ("architecture", "overall architecture", "trading system framework")
  338|                 ):
  339|                     new_files.append(keep)
  340|                     rules.append(f"R4_keep_framework:{keep}")
  341| 
  342|         # Optionally add goal.md / README only if they exist AND look like living arch surface
  343|         for extra in ("docs/architecture/goal.md", "docs/architecture/README.md"):
  344|             if extra in indexed or any(_norm(x).lower() == extra.lower() for x in indexed):
  345|                 # verify by reading first lines — caller may skip if not clearly arch
  346|                 real = extra
  347|                 for ip in indexed:
  348|                     if _norm(ip).lower() == extra.lower():
  349|                         real = ip
  350|                         break
  351|                 try:
  352|                     body = (ROOT / real).read_text(encoding="utf-8", errors="replace")[:2000].lower()
  353|                 except Exception:
  354|                     body = ""
  355|                 if body and any(
  356|                     w in body for w in ("architecture", "trading system", "framework", "overview")
  357|                 ):
  358|                     if real not in new_files and "architecture" in qtext:
  359|                         # only add when question asks overall architecture
  360|                         if "overall" in qtext or "architecture of" in qtext:
  361|                             new_files.append(real)
  362|                             rules.append(f"R4_add_arch_surface:{real}")
  363| 
  364|     # Domains
  365|     old_domains = list(q.get("expected_domains") or [])
  366|     if old_domains:
  367|         mapped, legacy = remap_domains(old_domains)
  368|         if mapped != old_domains or "expected_domains_legacy" not in q:
  369|             q["expected_domains_legacy"] = legacy
  370|             q["expected_domains"] = mapped
  371|             rules.append(f"R2_domains:{legacy}->{mapped}")
  372| 
  373|     q["expected_files"] = new_files
  374|     return {
  375|         "id": qid,
  376|         "old_files": old_files,
  377|         "new_files": new_files,
  378|         "rules": rules,
  379|         "unmatched": unmatched,
  380|         "changed": old_files != new_files,
  381|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.evaluation.gold_remap:_utc  scripts/evaluation/gold_remap.py:58  `def _utc() -> str:`
- scripts.evaluation.gold_remap:looks_historical_path  scripts/evaluation/gold_remap.py:219  `def looks_historical_path(p: str) -> bool:`
- scripts.evaluation.gold_remap:pick_living_twin  scripts/evaluation/gold_remap.py:152  `def pick_living_twin(path: str, by_base: dict[str, list[str]], indexed: set[str]) -> str | None:`  - If HISTORICAL/plan path has a CURRENT-looking twin with same basename, return it.
- scripts.evaluation.gold_remap:remap_domains  scripts/evaluation/gold_remap.py:199  `def remap_domains(domains: list[str]) -> tuple[list[str], list[str]]:`
TRIVIAL (omitted, <= 4 lines): _norm, _basename, _stem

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


============================== PACKET D-0270 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0270 (tier D) - root scripts.export.export_bitnet_model:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _build_layer
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.export.export_bitnet_model:main  (scripts/export/export_bitnet_model.py:25-39)
   25| def main() -> None:
   26|     random.seed(42)
   27|     n_in = CANONICAL_FEATURE_DIM   # 38 — canonical feature vector size
   28|     layers = [
   29|         _build_layer("fc1", n_in, 32),
   30|         _build_layer("fc2", 32, 16),
   31|         _build_layer("fc3", 16, 1),
   32|     ]
   33|     envelope = build_envelope(
   34|         layers,
   35|         feature_names=list(CANONICAL_FEATURES),
   36|         metadata={"source": "export_bitnet_model", "seed": 42},
   37|     )
   38|     with open("model.json", "w", encoding="utf-8") as f:
   39|         json.dump(envelope, f, indent=2)
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.model_contract:build_envelope  src/bitnet/model_contract.py:87  `def build_envelope(`  - Wrap layers + metadata in the canonical bitnet_v3 envelope.
TRIVIAL (omitted, <= 4 lines): _build_layer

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

