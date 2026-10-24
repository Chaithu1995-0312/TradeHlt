EPIC-86 TIER D batch 91 (wave D3): 12 flows, ~646 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0451 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0451 (tier D) - root scripts.research.h_rr_threshold_001:_pf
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pf -> _bh [i]
- Called from: scripts.research.h_rr_threshold_001:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.h_rr_threshold_001:_pf  (scripts/research/h_rr_threshold_001.py:105-114)
  105| def _pf(rrs: list[float]) -> float | None:
  106|     if not rrs:
  107|         return None
  108|     gw = sum(r for r in rrs if r > 0)
  109|     gl = -sum(r for r in rrs if r < 0)
  110|     if gl > 0:
  111|         return gw / gl
  112|     if gw > 0:
  113|         return float("inf")
  114|     return 0.0

### scripts.research.h_rr_threshold_001:_bh  (scripts/research/h_rr_threshold_001.py:165-177)
  165| def _bh(pvals: list[tuple[str, float]], fdr: float) -> set[str]:
  166|     """Benjamini-Hochberg: return set of ids that pass FDR control."""
  167|     if not pvals:
  168|         return set()
  169|     m = len(pvals)
  170|     ordered = sorted(pvals, key=lambda x: x[1])
  171|     cutoff_rank = 0
  172|     for rank, (cid, p) in enumerate(ordered, start=1):
  173|         if p <= (rank / m) * fdr:
  174|             cutoff_rank = rank
  175|     if cutoff_rank == 0:
  176|         return set()
  177|     return {cid for cid, _ in ordered[:cutoff_rank]}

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


============================== PACKET D-0453 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0453 (tier D) - root scripts.research.high_acceptance_activity_conditioning:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): study_c -> persistent_scores [i]
- Called from: scripts.research.high_acceptance_activity_conditioning:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_activity_conditioning:study_c  (scripts/research/high_acceptance_activity_conditioning.py:263-290)
  263| def study_c(df: pd.DataFrame, persistent: pd.Series) -> dict:
  264|     d = df.copy()
  265|     d["persistent_score"] = d["candidate_index"].map(persistent).fillna(0).astype(int)
  266|     events = d[d["persistent_score"] >= 1].dropna(subset=["activity_q"])
  267|     population = d.dropna(subset=["activity_q"])
  268| 
  269|     q_labels = [f"Q{i}" for i in range(1, N_QUANTILES + 1)]
  270|     obs = np.array([int((events["activity_q"] == q).sum()) for q in q_labels], dtype=float)
  271|     pop_frac = np.array([float((population["activity_q"] == q).mean()) for q in q_labels])
  272|     exp = pop_frac * obs.sum()
  273| 
  274|     chi = chisquare(obs, f_exp=exp) if obs.sum() > 0 and (exp > 0).all() else None
  275|     return {
  276|         "n_events_total": int((d["persistent_score"] >= 1).sum()),
  277|         "n_events_with_activity_label": int(len(events)),
  278|         "quantile_counts": {q: int(o) for q, o in zip(q_labels, obs)},
  279|         "expected_if_uniform_over_population": {q: round(float(e), 2) for q, e in zip(q_labels, exp)},
  280|         "population_fraction": {q: round(float(f), 4) for q, f in zip(q_labels, pop_frac)},
  281|         "chi_square": (None if chi is None else {"stat": float(chi.statistic), "p": float(chi.pvalue)}),
  282|         "events": events[
  283|             ["candidate_ts", "candidate_index", "persistent_score", "activity_index",
  284|              "activity_pctl", "activity_q", "acceptance_score", "survival_bars"]
  285|         ].assign(candidate_ts=lambda x: x["candidate_ts"].astype(str)).to_dict("records"),
  286|         "caveat": (
  287|             "n=30 total. Descriptive census plus one omnibus test; chi-square is approximate at "
  288|             "these counts and no per-cell claim is made."
  289|         ),
  290|     }
TRIVIAL (omitted, <= 4 lines): persistent_scores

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


============================== PACKET D-0455 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0455 (tier D) - root scripts.research.high_acceptance_gap_policy:policy_b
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): policy_b -> policy_a -> policy_c [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_gap_policy:policy_b  (scripts/research/high_acceptance_gap_policy.py:108-118)
  108| def policy_b(df: pd.DataFrame, n: int) -> pd.DataFrame:
  109|     """Exclude any candidate whose forward window crosses a session break."""
  110|     base = policy_a(df, n)
  111|     if base.empty:
  112|         return base
  113|     brk = df["is_break_before"].to_numpy()
  114|     # window [i+1, i+n] crosses a break iff any of brk[i+1 .. i+n] is True
  115|     csum = np.concatenate([[0], np.cumsum(brk)])
  116|     idx = base["candidate_index"].to_numpy()
  117|     crosses = (csum[idx + n + 1] - csum[idx + 1]) > 0
  118|     return base.loc[~crosses].reset_index(drop=True)

### scripts.research.high_acceptance_gap_policy:policy_a  (scripts/research/high_acceptance_gap_policy.py:93-105)
   93| def policy_a(df: pd.DataFrame, n: int) -> pd.DataFrame:
   94|     """Phase-1 behaviour, reproduced here as the baseline arm."""
   95|     high, low = df["high"].to_numpy(), df["low"].to_numpy()
   96|     n_valid = len(df) - n
   97|     if n_valid <= 0:
   98|         return pd.DataFrame()
   99|     win = np.lib.stride_tricks.sliding_window_view(low[1:], n)[:n_valid]
  100|     cand_high = high[:n_valid]
  101|     return pd.DataFrame({
  102|         "candidate_index": np.arange(n_valid),
  103|         "acceptance_score": win.min(axis=1) - cand_high,
  104|         "effective_bars": n,
  105|     })

### scripts.research.high_acceptance_gap_policy:policy_c  (scripts/research/high_acceptance_gap_policy.py:121-141)
  121| def policy_c(df: pd.DataFrame, n: int) -> pd.DataFrame:
  122|     """Terminate the window at the first session break; effective horizon = min(n, bars left)."""
  123|     high, low = df["high"].to_numpy(), df["low"].to_numpy()
  124|     sess = df["session_id"].to_numpy()
  125|     # last index of each session
  126|     last_of_session = pd.Series(np.arange(len(df))).groupby(sess).transform("max").to_numpy()
  127| 
  128|     rows_idx, scores, effs = [], [], []
  129|     for i in range(len(df)):
  130|         end = min(i + n, last_of_session[i])
  131|         if end <= i:                       # next bar is post-break -> empty window
  132|             continue
  133|         w = low[i + 1:end + 1]
  134|         rows_idx.append(i)
  135|         scores.append(w.min() - high[i])
  136|         effs.append(len(w))
  137|     return pd.DataFrame({
  138|         "candidate_index": np.array(rows_idx, dtype=int),
  139|         "acceptance_score": np.array(scores, dtype=float),
  140|         "effective_bars": np.array(effs, dtype=int),
  141|     })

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


============================== PACKET D-0460 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0460 (tier D) - root scripts.research.high_acceptance_regime_stability:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): regime_stratified
- Called from: scripts.research.high_acceptance_regime_stability:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_regime_stability:regime_stratified  (scripts/research/high_acceptance_regime_stability.py:223-246)
  223| def regime_stratified(df: pd.DataFrame, target: str) -> dict:
  224|     """Single chronological split (phase-3 geometry), holdout Spearman within each ATR tercile."""
  225|     cols = FEATURE_COLS + [target]
  226|     d = df.dropna(subset=cols).reset_index(drop=True)
  227|     at = int(len(d) * 0.8)
  228|     ho = d.iloc[at:].reset_index(drop=True)
  229|     tr = d.iloc[: at - EMBARGO_ROWS]
  230|     pred = _fit_predict(tr, ho, target)
  231|     actual = ho[target].to_numpy()
  232| 
  233|     out = {"overall_spearman": _rho(pred, actual), "by_regime": {}}
  234|     for label in ["COMPRESSED", "NORMAL", "EXPANDED"]:
  235|         mask = (ho["regime"] == label).to_numpy()
  236|         out["by_regime"][label] = {
  237|             "n": int(mask.sum()),
  238|             "spearman_r": _rho(pred[mask], actual[mask]),
  239|             "within_block_spearman": (
  240|                 decorrelation_probe(pred[mask], actual[mask])["within_block_spearman_weighted_mean"]
  241|                 if mask.sum() > HORIZON else None
  242|             ),
  243|         }
  244|     n_unlabelled = int(ho["regime"].isna().sum())
  245|     out["n_unlabelled_regime"] = n_unlabelled
  246|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.high_acceptance_regime_stability:_fit_predict  scripts/research/high_acceptance_regime_stability.py:128  `def _fit_predict(tr: pd.DataFrame, ho: pd.DataFrame, target: str) -> np.ndarray:`
- scripts.research.high_acceptance_regime_stability:_rho  scripts/research/high_acceptance_regime_stability.py:134  `def _rho(a, b) -> float | None:`
- scripts.research.high_acceptance_regime_stability:decorrelation_probe  scripts/research/high_acceptance_regime_stability.py:141  `def decorrelation_probe(pred: np.ndarray, actual: np.ndarray, block: int = HORIZON) -> dict:`  - Global vs within-block vs subsampled rank correlation. See module docstring (C).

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


============================== PACKET D-0462 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0462 (tier D) - root scripts.research.high_acceptance_scan:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _longest_runs -> _percentiles [i] -> _top_decile_tables [i]
- Called from: scripts.research.high_acceptance_scan:summarize_horizon

CODE (only these functions are under review; STUBS are context only)
### scripts.research.high_acceptance_scan:_longest_runs  (scripts/research/high_acceptance_scan.py:178-201)
  178| def _longest_runs(flags: np.ndarray, ts: np.ndarray, top_k: int) -> tuple[int, list[dict]]:
  179|     if len(flags) == 0:
  180|         return 0, []
  181|     runs = []
  182|     start = 0
  183|     cur = flags[0]
  184|     for i in range(1, len(flags) + 1):
  185|         if i == len(flags) or flags[i] != cur:
  186|             if cur:
  187|                 runs.append((start, i - 1))
  188|             if i < len(flags):
  189|                 start = i
  190|                 cur = flags[i]
  191|     runs.sort(key=lambda r: r[1] - r[0], reverse=True)
  192|     max_len = (runs[0][1] - runs[0][0] + 1) if runs else 0
  193|     top = [
  194|         {
  195|             "start_ts": str(ts[s]),
  196|             "end_ts": str(ts[e]),
  197|             "length": int(e - s + 1),
  198|         }
  199|         for s, e in runs[:top_k]
  200|     ]
  201|     return max_len, top

### scripts.research.high_acceptance_scan:_top_decile_tables  (scripts/research/high_acceptance_scan.py:163-175)
  163| def _top_decile_tables(sub: pd.DataFrame, col: str, top_n: int = 25) -> dict:
  164|     out = {}
  165|     for pct in TOP_DECILE_PCTS:
  166|         k = max(1, int(len(sub) * pct / 100))
  167|         top = sub.nlargest(k, col)
  168|         out[f"top_{pct}pct"] = {
  169|             "n": int(k),
  170|             "threshold": float(top[col].min()) if k else None,
  171|             "sample": top.nlargest(min(top_n, k), col)[
  172|                 ["candidate_ts", "candidate_high", col]
  173|             ].assign(candidate_ts=lambda d: d["candidate_ts"].astype(str)).to_dict("records"),
  174|         }
  175|     return out
TRIVIAL (omitted, <= 4 lines): _percentiles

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


============================== PACKET D-0468 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0468 (tier D) - root scripts.research.ic002_build_trajectories:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> json_dumps_brief
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ic002_build_trajectories:main  (scripts/research/ic002_build_trajectories.py:27-48)
   27| def main(argv: list[str] | None = None) -> int:
   28|     logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s | %(message)s")
   29|     p = argparse.ArgumentParser(prog="ic002_build_trajectories")
   30|     p.add_argument("--out", default=str(DEFAULT_OUT))
   31|     p.add_argument("--N", type=int, default=None, help="single N smoke; default all prereg N_GRID")
   32|     p.add_argument("--entries", default=None)
   33|     p.add_argument("--ohlcv", default=None)
   34|     args = p.parse_args(argv)
   35| 
   36|     n_grid = (args.N,) if args.N is not None else N_GRID
   37|     if args.N is not None and args.N not in N_GRID:
   38|         safe_print(f"WARNING: N={args.N} not in prereg N_GRID={N_GRID} (smoke only)")
   39| 
   40|     manifest = build_all(
   41|         entries_path=Path(args.entries) if args.entries else None,
   42|         ohlcv_path=Path(args.ohlcv) if args.ohlcv else None,
   43|         out_dir=Path(args.out),
   44|         n_grid=n_grid,
   45|     )
   46|     safe_print(json_dumps_brief(manifest))
   47|     safe_print(f"-> {args.out}")
   48|     return 0

### scripts.research.ic002_build_trajectories:json_dumps_brief  (scripts/research/ic002_build_trajectories.py:51-63)
   51| def json_dumps_brief(m: dict) -> str:
   52|     import json
   53| 
   54|     return json.dumps(
   55|         {
   56|             "n_entries_source": m.get("n_entries_source"),
   57|             "ohlcv_sha256": (m.get("ohlcv_sha256") or "")[:16],
   58|             "batches": {
   59|                 k: v.get("n_trajectories") for k, v in (m.get("batches") or {}).items()
   60|             },
   61|         },
   62|         indent=2,
   63|     )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.ic002_entry_evolution.build_trajectories:build_all  src/research/ic002_entry_evolution/build_trajectories.py:164  `def build_all(`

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


============================== PACKET D-0469 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0469 (tier D) - root scripts.research.ic002_evaluate:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ic002_evaluate:main  (scripts/research/ic002_evaluate.py:28-44)
   28| def main(argv: list[str] | None = None) -> int:
   29|     logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s | %(message)s")
   30|     p = argparse.ArgumentParser(prog="ic002_evaluate")
   31|     p.add_argument("--out", default=str(DEFAULT_OUT))
   32|     p.add_argument("--N", type=int, default=None)
   33|     args = p.parse_args(argv)
   34| 
   35|     n_grid = (args.N,) if args.N is not None else N_GRID
   36|     report = evaluate_all(out_dir=Path(args.out), n_grid=n_grid)
   37|     safe_print(str(report.get("program_verdict")))
   38|     for k, c in sorted((report.get("cells") or {}).items(), key=lambda x: int(x[0])):
   39|         safe_print(
   40|             f"N={k} verdict={c.get('verdict')} AUC_path_OOS={c.get('AUC_path_OOS')} "
   41|             f"AUC_static_OOS={c.get('AUC_static_OOS')} dAUC={c.get('delta_AUC_OOS')}"
   42|         )
   43|     safe_print(f"-> {Path(args.out) / 'REPORT.md'}")
   44|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic002_entry_evolution.evaluate_separation:evaluate_all  src/research/ic002_entry_evolution/evaluate_separation.py:259  `def evaluate_all(out_dir: Path | None = None, n_grid: tuple[int, ...] = N_GRID) -> dict[str, Any]:`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.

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


============================== PACKET D-0470 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0470 (tier D) - root scripts.research.ic003_build_shape_library:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ic003_build_shape_library:main  (scripts/research/ic003_build_shape_library.py:24-39)
   24| def main(argv: list[str] | None = None) -> int:
   25|     logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s | %(message)s")
   26|     p = argparse.ArgumentParser(prog="ic003_build_shape_library")
   27|     p.add_argument("--ic002", default=str(DEFAULT_IC002))
   28|     p.add_argument("--out", default=str(DEFAULT_OUT))
   29|     args = p.parse_args(argv)
   30| 
   31|     results = build_all(ic002_dir=Path(args.ic002), out_dir=Path(args.out))
   32|     safe_print(str(results.get("program_verdict")))
   33|     for k, r in sorted((results.get("by_N") or {}).items(), key=lambda x: int(x[0])):
   34|         safe_print(
   35|             f"N={k} role={r.get('role')} k*={r.get('k_star')} verdict={r.get('verdict')} "
   36|             f"sil={r.get('gates', {}).get('G2_silhouette', {}).get('silhouette')}"
   37|         )
   38|     safe_print(f"-> {Path(args.out) / 'REPORT.md'}")
   39|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003_shapes.build_library:build_all  src/research/ic003_shapes/build_library.py:386  `def build_all(`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.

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


============================== PACKET D-0471 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0471 (tier D) - root scripts.research.ic003b_build:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ic003b_build:main  (scripts/research/ic003b_build.py:32-69)
   32| def main(argv: list[str] | None = None) -> int:
   33|     logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s | %(message)s")
   34|     p = argparse.ArgumentParser(prog="ic003b_build")
   35|     p.add_argument("--ic002", default=str(DEFAULT_IC002))
   36|     p.add_argument("--out", default=str(DEFAULT_OUT))
   37|     g = p.add_mutually_exclusive_group()
   38|     g.add_argument(
   39|         "--resume",
   40|         action="store_true",
   41|         default=True,
   42|         help="Skip units with valid on-disk checkpoints (default)",
   43|     )
   44|     g.add_argument(
   45|         "--fresh",
   46|         action="store_true",
   47|         help="Ignore checkpoints and recompute all arms",
   48|     )
   49|     p.add_argument(
   50|         "--mark-paused",
   51|         action="store_true",
   52|         help="Only write PAUSED checkpoint/RUN_STATUS from current disk inventory",
   53|     )
   54|     args = p.parse_args(argv)
   55|     out = Path(args.out)
   56| 
   57|     if args.mark_paused:
   58|         snap = write_paused_checkpoint(out)
   59|         safe_print(str(snap))
   60|         safe_print(f"-> {out / 'checkpoint.json'}")
   61|         safe_print(f"-> {out / 'RUN_STATUS.md'}")
   62|         return 0
   63| 
   64|     resume = not args.fresh
   65|     report = build_all(ic002_dir=Path(args.ic002), out_dir=out, resume=resume)
   66|     pv = report.get("program_verdict") or {}
   67|     safe_print(str(pv))
   68|     safe_print(f"-> {out / 'REPORT.md'}")
   69|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.build_all:write_paused_checkpoint  src/research/ic003b_sequence_geometry/build_all.py:263  `def write_paused_checkpoint(`  - Snapshot disk inventory after a manual pause (no process required).
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.ic003b_sequence_geometry.build_all:build_all  src/research/ic003b_sequence_geometry/build_all.py:309  `def build_all(`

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


============================== PACKET D-0476 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0476 (tier D) - root scripts.research.jse002_engine_state_path_geometry:peak_bucket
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): peak_bucket -> mfe_bucket [i] -> t_mae_dist_bucket [i] -> t_mae_short_bucket [i] -> binary_auc_from_state [i]
- Called from: scripts.research.jse002_engine_state_path_geometry:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse002_engine_state_path_geometry:peak_bucket  (scripts/research/jse002_engine_state_path_geometry.py:96-106)
   96| def peak_bucket(x):
   97|     if pd.isna(x):
   98|         return None
   99|     x = float(x)
  100|     if x <= 2:
  101|         return "<=2"
  102|     if x <= 5:
  103|         return "3-5"
  104|     if x <= 10:
  105|         return "6-10"
  106|     return ">10"

### scripts.research.jse002_engine_state_path_geometry:mfe_bucket  (scripts/research/jse002_engine_state_path_geometry.py:109-119)
  109| def mfe_bucket(x):
  110|     if pd.isna(x):
  111|         return None
  112|     x = float(x)
  113|     if x < 2:
  114|         return "<2"
  115|     if x < 4:
  116|         return "2-4"
  117|     if x < 6:
  118|         return "4-6"
  119|     return "6+"

### scripts.research.jse002_engine_state_path_geometry:t_mae_dist_bucket  (scripts/research/jse002_engine_state_path_geometry.py:122-135)
  122| def t_mae_dist_bucket(x):
  123|     """L-003E distribution-aware T_MAE buckets."""
  124|     if pd.isna(x):
  125|         return None
  126|     x = float(x)
  127|     if x <= 5:
  128|         return "<=5"
  129|     if x <= 20:
  130|         return "6-20"
  131|     if x <= 40:
  132|         return "21-40"
  133|     if x <= 70:
  134|         return "41-70"
  135|     return ">70"

### scripts.research.jse002_engine_state_path_geometry:t_mae_short_bucket  (scripts/research/jse002_engine_state_path_geometry.py:138-149)
  138| def t_mae_short_bucket(x):
  139|     """L-003E user-style short T_MAE buckets."""
  140|     if pd.isna(x):
  141|         return None
  142|     x = float(x)
  143|     if x <= 2:
  144|         return "<=2"
  145|     if x <= 5:
  146|         return "3-5"
  147|     if x <= 10:
  148|         return "6-10"
  149|     return ">10"

### scripts.research.jse002_engine_state_path_geometry:binary_auc_from_state  (scripts/research/jse002_engine_state_path_geometry.py:273-288)
  273| def binary_auc_from_state(engine_state: pd.Series, y_binary: np.ndarray, train_idx, test_idx) -> dict:
  274|     enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
  275|     X = enc.fit_transform(engine_state.astype(str).to_frame())
  276|     X_tr, X_te = X[train_idx], X[test_idx]
  277|     y_tr, y_te = y_binary[train_idx], y_binary[test_idx]
  278|     if len(np.unique(y_tr)) < 2 or len(np.unique(y_te)) < 2:
  279|         return {"auc_train": None, "auc_test": None, "note": "degenerate"}
  280|     clf = LogisticRegression(max_iter=1000, solver="lbfgs")
  281|     clf.fit(X_tr, y_tr)
  282|     return {
  283|         "auc_train": float(roc_auc_score(y_tr, clf.predict_proba(X_tr)[:, 1])),
  284|         "auc_test": float(roc_auc_score(y_te, clf.predict_proba(X_te)[:, 1])),
  285|         "n_train": int(len(y_tr)),
  286|         "n_test": int(len(y_te)),
  287|         "base_test": float(y_te.mean()),
  288|     }
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.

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


============================== PACKET D-0478 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0478 (tier D) - root scripts.research.jse003_engine_context_history_path_geometry:peak_bucket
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): peak_bucket -> mfe_bucket [i] -> t_mae_dist_bucket [i] -> _fit_multiclass -> univariate_ranking [i] -> _fit_binary [i] -> spearman_like_rank_auc [i]
- Called from: scripts.research.jse003_engine_context_history_path_geometry:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.jse003_engine_context_history_path_geometry:peak_bucket  (scripts/research/jse003_engine_context_history_path_geometry.py:41-51)
   41| def peak_bucket(x):
   42|     if pd.isna(x):
   43|         return None
   44|     x = float(x)
   45|     if x <= 2:
   46|         return "<=2"
   47|     if x <= 5:
   48|         return "3-5"
   49|     if x <= 10:
   50|         return "6-10"
   51|     return ">10"

### scripts.research.jse003_engine_context_history_path_geometry:mfe_bucket  (scripts/research/jse003_engine_context_history_path_geometry.py:54-64)
   54| def mfe_bucket(x):
   55|     if pd.isna(x):
   56|         return None
   57|     x = float(x)
   58|     if x < 2:
   59|         return "<2"
   60|     if x < 4:
   61|         return "2-4"
   62|     if x < 6:
   63|         return "4-6"
   64|     return "6+"

### scripts.research.jse003_engine_context_history_path_geometry:t_mae_dist_bucket  (scripts/research/jse003_engine_context_history_path_geometry.py:67-79)
   67| def t_mae_dist_bucket(x):
   68|     if pd.isna(x):
   69|         return None
   70|     x = float(x)
   71|     if x <= 5:
   72|         return "<=5"
   73|     if x <= 20:
   74|         return "6-20"
   75|     if x <= 40:
   76|         return "21-40"
   77|     if x <= 70:
   78|         return "41-70"
   79|     return ">70"

### scripts.research.jse003_engine_context_history_path_geometry:_fit_multiclass  (scripts/research/jse003_engine_context_history_path_geometry.py:286-323)
  286| def _fit_multiclass(X_tr, y_tr, X_te, y_te, labels_order):
  287|     present = sorted(set(y_tr) | set(y_te), key=lambda z: labels_order.index(z) if z in labels_order else 999)
  288|     train_labels = set(y_tr)
  289|     present = [p for p in present if p in train_labels]
  290|     if len(present) < 2:
  291|         return {"error": "degenerate label set", "labels": present}
  292|     clf = LogisticRegression(max_iter=2500, solver="lbfgs")
  293|     clf.fit(X_tr, y_tr)
  294|     proba = clf.predict_proba(X_te)
  295|     classes = list(clf.classes_)
  296|     pred = clf.predict(X_te)
  297|     per_class_auc = {}
  298|     for lab in present:
  299|         if lab not in classes:
  300|             per_class_auc[lab] = None
  301|             continue
  302|         j = classes.index(lab)
  303|         y_bin = (y_te == lab).astype(int)
  304|         if y_bin.sum() == 0 or y_bin.sum() == len(y_bin):
  305|             per_class_auc[lab] = None
  306|             continue
  307|         per_class_auc[lab] = float(roc_auc_score(y_bin, proba[:, j]))
  308|     vals = [v for v in per_class_auc.values() if v is not None]
  309|     bal_acc = float(balanced_accuracy_score(y_te, pred))
  310|     maj = Counter(y_tr).most_common(1)[0][0]
  311|     maj_bal = float(balanced_accuracy_score(y_te, np.array([maj] * len(y_te))))
  312|     return {
  313|         "n_train": int(len(y_tr)),
  314|         "n_test": int(len(y_te)),
  315|         "labels": present,
  316|         "classes_fit": [str(c) for c in classes],
  317|         "per_class_auc_test_ovr": per_class_auc,
  318|         "macro_auc_test_ovr": float(np.mean(vals)) if vals else None,
  319|         "balanced_accuracy_test": bal_acc,
  320|         "majority_baseline_balanced_accuracy_test": maj_bal,
  321|         "test_base_rates": {str(k): float(v) for k, v in pd.Series(y_te).value_counts(normalize=True).items()},
  322|         "n_features": int(X_tr.shape[1]),
  323|     }

### scripts.research.jse003_engine_context_history_path_geometry:univariate_ranking  (scripts/research/jse003_engine_context_history_path_geometry.py:390-459)
  390| def univariate_ranking(df: pd.DataFrame, y: pd.Series, train_idx, test_idx, labels_order, top_n=20):
  391|     """Strong univariate ranking: each history feature -> OVR macro AUC on test."""
  392|     candidates = []
  393|     # numeric
  394|     for col in [
  395|         "dwell_bars_in_current_state",
  396|         "n_transitions_lookback_4",
  397|         "n_transitions_lookback_16",
  398|         "n_transitions_lookback_64",
  399|         "frac_time_in_RANGE_W64",
  400|         "frac_time_in_SWEEP_W64",
  401|         "frac_time_in_EXPANSION_W64",
  402|         "frac_time_in_DISPLACEMENT_W64",
  403|         "frac_time_in_EXECUTION_W64",
  404|         "bars_since_last_sweep",
  405|         "last_3_states_hash",
  406|         "bars_to_peak_within_trade",  # not a predictor; skip below
  407|     ]:
  408|         if col == "bars_to_peak_within_trade":
  409|             continue
  410|         if col not in df.columns:
  411|             continue
  412|         candidates.append(("numeric", col))
  413|     for col in ["engine_state", "last_1_state", "last_2_state", "last_3_state"]:
  414|         candidates.append(("categorical", col))
  415| 
  416|     mask = y.notna()
  417|     tr = np.array([i for i in train_idx if bool(mask.iloc[i])])
  418|     te = np.array([i for i in test_idx if bool(mask.iloc[i])])
  419|     y_tr = y.iloc[tr].astype(str).to_numpy()
  420|     y_te = y.iloc[te].astype(str).to_numpy()
  421| 
  422|     rows = []
  423|     for kind, col in candidates:
  424|         try:
  425|             if kind == "numeric":
  426|                 x = df[col].astype(np.float64).to_numpy()
  427|                 # impute
  428|                 med = float(np.nanmedian(x[tr]))
  429|                 if not np.isfinite(med):
  430|                     med = 0.0
  431|                 x = np.where(np.isfinite(x), x, med).reshape(-1, 1)
  432|                 # standardize using train
  433|                 mu, sd = float(x[tr].mean()), float(x[tr].std())
  434|                 if sd < 1e-12:
  435|                     sd = 1.0
  436|                 x = (x - mu) / sd
  437|                 feat_names = [col]
  438|             else:
  439|                 enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
  440|                 enc.fit(df.iloc[tr][[col]].astype(str))
  441|                 x = enc.transform(df[[col]].astype(str))
  442|                 feat_names = [f"{col}={c}" for c in enc.categories_[0]]
  443|             res = _fit_multiclass(x[tr], y_tr, x[te], y_te, labels_order)
  444|             # also binary extremes if applicable later
  445|             rows.append(
  446|                 {
  447|                     "feature": col,
  448|                     "kind": kind,
  449|                     "macro_auc_test_ovr": res.get("macro_auc_test_ovr"),
  450|                     "balanced_accuracy_test": res.get("balanced_accuracy_test"),
  451|                     "n_features_expanded": int(x.shape[1]),
  452|                     "per_class_auc_test_ovr": res.get("per_class_auc_test_ovr"),
  453|                 }
  454|             )
  455|         except Exception as e:
  456|             rows.append({"feature": col, "kind": kind, "error": str(e)})
  457|     rows = [r for r in rows if r.get("macro_auc_test_ovr") is not None]
  458|     rows.sort(key=lambda r: -(r["macro_auc_test_ovr"] or 0))
  459|     return rows[:top_n], rows

### scripts.research.jse003_engine_context_history_path_geometry:_fit_binary  (scripts/research/jse003_engine_context_history_path_geometry.py:326-338)
  326| def _fit_binary(X_tr, y_tr, X_te, y_te):
  327|     if len(np.unique(y_tr)) < 2 or len(np.unique(y_te)) < 2:
  328|         return {"auc_train": None, "auc_test": None, "note": "degenerate"}
  329|     clf = LogisticRegression(max_iter=2000, solver="lbfgs")
  330|     clf.fit(X_tr, y_tr)
  331|     return {
  332|         "auc_train": float(roc_auc_score(y_tr, clf.predict_proba(X_tr)[:, 1])),
  333|         "auc_test": float(roc_auc_score(y_te, clf.predict_proba(X_te)[:, 1])),
  334|         "n_train": int(len(y_tr)),
  335|         "n_test": int(len(y_te)),
  336|         "base_test": float(np.mean(y_te)),
  337|         "n_features": int(X_tr.shape[1]),
  338|     }

### scripts.research.jse003_engine_context_history_path_geometry:spearman_like_rank_auc  (scripts/research/jse003_engine_context_history_path_geometry.py:462-478)
  462| def spearman_like_rank_auc(df, col, y_cont, train_idx, test_idx):
  463|     """Binary? Use continuous target via rank: actually report Spearman corr on test + optional.
  464|     For bars_to_peak continuous: use logistic on discretized? Brief asks continuous rank.
  465|     Report |Spearman| on test between feature and continuous target.
  466|     """
  467|     from scipy.stats import spearmanr
  468| 
  469|     mask = y_cont.notna() & df[col].notna()
  470|     te = np.array([i for i in test_idx if bool(mask.iloc[i])])
  471|     if len(te) < 50:
  472|         return None
  473|     a = df[col].iloc[te].astype(float).to_numpy()
  474|     b = y_cont.iloc[te].astype(float).to_numpy()
  475|     if np.nanstd(a) < 1e-12 or np.nanstd(b) < 1e-12:
  476|         return {"spearman": 0.0, "n": int(len(te))}
  477|     r, p = spearmanr(a, b)
  478|     return {"spearman": float(r), "pvalue": float(p), "n": int(len(te))}
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.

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


============================== PACKET D-0490 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0490 (tier D) - root scripts.research.mc_cpr_l0_residual_harness:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _build_39dim -> _chrono_split [i] -> _ols_residualize [i] -> _ols_predict [i] -> _r2 [i] -> _spearman_ic [i] -> _mi_regression [i] -> _auc [i]
- Called from: scripts.research.mc_cpr_l0_residual_harness:run

CODE (only these functions are under review; STUBS are context only)
### scripts.research.mc_cpr_l0_residual_harness:_build_39dim  (scripts/research/mc_cpr_l0_residual_harness.py:194-223)
  194| def _build_39dim(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
  195|     """FeaturePipeline on broker timestamps for parity with production frame; map by UTC key."""
  196|     pipe_df = pd.DataFrame(
  197|         {
  198|             "timestamp": df["timestamp"],
  199|             "open": df["open"],
  200|             "high": df["high"],
  201|             "low": df["low"],
  202|             "close": df["close"],
  203|             "volume": df["volume"],
  204|         }
  205|     )
  206|     pipe = FeaturePipeline(pipe_df)
  207|     enriched, vectors = pipe.run()
  208|     arr = np.asarray(vectors, dtype=np.float64)
  209|     # align via original timestamp (broker label) after finalize drop
  210|     enr = enriched.copy()
  211|     if "timestamp" not in enr.columns:
  212|         raise RuntimeError("FeaturePipeline output missing timestamp")
  213|     enr["timestamp"] = pd.to_datetime(enr["timestamp"])
  214|     # join key: broker timestamp string
  215|     enr["_key"] = enr["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
  216|     df_keys = df["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
  217|     key_to_idx = {k: i for i, k in enumerate(enr["_key"].tolist())}
  218|     F = np.full((len(df), len(CANONICAL_FEATURES)), np.nan, dtype=np.float64)
  219|     for i, k in enumerate(df_keys):
  220|         j = key_to_idx.get(k)
  221|         if j is not None and j < len(arr):
  222|             F[i, :] = arr[j, : len(CANONICAL_FEATURES)]
  223|     return enr, F

### scripts.research.mc_cpr_l0_residual_harness:_chrono_split  (scripts/research/mc_cpr_l0_residual_harness.py:338-346)
  338| def _chrono_split(n: int, oos_frac: float, embargo: int) -> tuple[np.ndarray, np.ndarray]:
  339|     n_test = max(1, int(n * oos_frac))
  340|     test_start = n - n_test
  341|     train_end = max(0, test_start - embargo)
  342|     train = np.zeros(n, dtype=bool)
  343|     test = np.zeros(n, dtype=bool)
  344|     train[:train_end] = True
  345|     test[test_start:] = True
  346|     return train, test

### scripts.research.mc_cpr_l0_residual_harness:_ols_residualize  (scripts/research/mc_cpr_l0_residual_harness.py:226-257)
  226| def _ols_residualize(
  227|     y: np.ndarray,
  228|     X: np.ndarray,
  229|     train_mask: np.ndarray,
  230| ) -> tuple[np.ndarray, dict[str, float]]:
  231|     """Fit OLS on train; return residuals for all finite rows; report train R2 of fit."""
  232|     eta = np.full(len(y), np.nan, dtype=np.float64)
  233|     tr = train_mask & np.isfinite(y) & np.all(np.isfinite(X), axis=1)
  234|     if tr.sum() < X.shape[1] + 5:
  235|         return eta, {"train_r2": float("nan"), "n_train": int(tr.sum())}
  236|     Xtr = X[tr]
  237|     ytr = y[tr]
  238|     # add intercept
  239|     Xtr_d = np.column_stack([np.ones(len(Xtr)), Xtr])
  240|     # ridge-light for stability
  241|     lam = 1e-6
  242|     xtx = Xtr_d.T @ Xtr_d + lam * np.eye(Xtr_d.shape[1])
  243|     xty = Xtr_d.T @ ytr
  244|     try:
  245|         beta = np.linalg.solve(xtx, xty)
  246|     except np.linalg.LinAlgError:
  247|         beta = np.linalg.lstsq(Xtr_d, ytr, rcond=None)[0]
  248|     yhat_tr = Xtr_d @ beta
  249|     ss_res = float(np.sum((ytr - yhat_tr) ** 2))
  250|     ss_tot = float(np.sum((ytr - ytr.mean()) ** 2)) + EPS
  251|     train_r2 = 1.0 - ss_res / ss_tot
  252|     # residuals everywhere finite
  253|     ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
  254|     Xd = np.column_stack([np.ones(ok.sum()), X[ok]])
  255|     yhat = Xd @ beta
  256|     eta[ok] = y[ok] - yhat
  257|     return eta, {"train_r2": train_r2, "n_train": int(tr.sum())}

### scripts.research.mc_cpr_l0_residual_harness:_ols_predict  (scripts/research/mc_cpr_l0_residual_harness.py:150-163)
  150| def _ols_predict(y: np.ndarray, X: np.ndarray, train_mask: np.ndarray) -> np.ndarray:
  151|     """Fit on train, predict on all finite rows."""
  152|     yhat = np.full(len(y), np.nan, dtype=np.float64)
  153|     tr = train_mask & np.isfinite(y) & np.all(np.isfinite(X), axis=1)
  154|     if tr.sum() < X.shape[1] + 5:
  155|         return yhat
  156|     Xtr = np.column_stack([np.ones(tr.sum()), X[tr]])
  157|     ytr = y[tr]
  158|     lam = 1e-6
  159|     beta = np.linalg.solve(Xtr.T @ Xtr + lam * np.eye(Xtr.shape[1]), Xtr.T @ ytr)
  160|     ok = np.all(np.isfinite(X), axis=1)
  161|     Xd = np.column_stack([np.ones(ok.sum()), X[ok]])
  162|     yhat[ok] = Xd @ beta
  163|     return yhat

### scripts.research.mc_cpr_l0_residual_harness:_r2  (scripts/research/mc_cpr_l0_residual_harness.py:139-147)
  139| def _r2(y: np.ndarray, yhat: np.ndarray) -> float:
  140|     m = np.isfinite(y) & np.isfinite(yhat)
  141|     if m.sum() < 10:
  142|         return float("nan")
  143|     yt = y[m]
  144|     yh = yhat[m]
  145|     ss_res = float(np.sum((yt - yh) ** 2))
  146|     ss_tot = float(np.sum((yt - yt.mean()) ** 2)) + EPS
  147|     return 1.0 - ss_res / ss_tot

### scripts.research.mc_cpr_l0_residual_harness:_spearman_ic  (scripts/research/mc_cpr_l0_residual_harness.py:260-267)
  260| def _spearman_ic(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
  261|     from scipy.stats import spearmanr
  262| 
  263|     m = np.isfinite(x) & np.isfinite(y)
  264|     if m.sum() < 30:
  265|         return float("nan"), float("nan")
  266|     r = spearmanr(x[m], y[m])
  267|     return float(r.correlation), float(r.pvalue)

### scripts.research.mc_cpr_l0_residual_harness:_mi_regression  (scripts/research/mc_cpr_l0_residual_harness.py:297-315)
  297| def _mi_regression(x: np.ndarray, y: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
  298|     """sklearn MI + permutation null p-value (200 perms for speed)."""
  299|     from sklearn.feature_selection import mutual_info_regression
  300| 
  301|     m = np.isfinite(x) & np.isfinite(y)
  302|     if m.sum() < 50:
  303|         return float("nan"), float("nan")
  304|     xx = x[m].reshape(-1, 1)
  305|     yy = y[m]
  306|     mi = float(
  307|         mutual_info_regression(xx, yy, random_state=int(SEED), n_neighbors=5)[0]
  308|     )
  309|     n_perm = 200
  310|     null = np.empty(n_perm)
  311|     for i in range(n_perm):
  312|         yp = rng.permutation(yy)
  313|         null[i] = mutual_info_regression(xx, yp, random_state=int(SEED + i), n_neighbors=5)[0]
  314|     p = float((1 + np.sum(null >= mi)) / (1 + n_perm))
  315|     return mi, p

### scripts.research.mc_cpr_l0_residual_harness:_auc  (scripts/research/mc_cpr_l0_residual_harness.py:270-294)
  270| def _auc(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
  271|     from sklearn.metrics import roc_auc_score
  272| 
  273|     m = np.isfinite(x) & np.isfinite(y)
  274|     if m.sum() < 30:
  275|         return float("nan"), float("nan")
  276|     yy = y[m].astype(int)
  277|     if len(np.unique(yy)) < 2:
  278|         return float("nan"), float("nan")
  279|     xx = x[m].reshape(-1, 1)
  280|     # Mann-Whitney via roc_auc on scores=x
  281|     try:
  282|         auc = float(roc_auc_score(yy, x[m]))
  283|     except ValueError:
  284|         return float("nan"), float("nan")
  285|     # crude p via logistic null: not ideal; use permutation later for BH family
  286|     # Use Mann-Whitney U p-value
  287|     from scipy.stats import mannwhitneyu
  288| 
  289|     a = x[m][yy == 1]
  290|     b = x[m][yy == 0]
  291|     if len(a) < 5 or len(b) < 5:
  292|         return auc, float("nan")
  293|     u = mannwhitneyu(a, b, alternative="two-sided")
  294|     return auc, float(u.pvalue)
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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

