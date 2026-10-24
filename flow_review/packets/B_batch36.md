
============================== PACKET B-0322 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0322 (tier B) - root research.probes.phase1_replay:make_scoreboard_row
- Intended behaviour (spec):
  [research.probes.phase1_replay] (authority: src/research/probes/phase1_replay.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Phase-1 resolver replay helpers shared by evidence + sample_acquisition CLIs.
  [research.probes.scoreboard] (authority: src/research/probes/scoreboard.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Generic probe scoreboard rows (n / coverage / expectancy / PF / win rate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): make_scoreboard_row -> scoreboard_row -> profit_factor
- Called from: scripts.analysis.phase1_resolver_replay_evidence:_profit_factor, scripts.analysis.phase1_resolver_replay_evidence:_scoreboard_row

CODE (only these functions are under review; STUBS are context only)
### research.probes.scoreboard:scoreboard_row  (src/research/probes/scoreboard.py:15-49)
   15| def scoreboard_row(
   16|     name: str,
   17|     net_rs: list[float],
   18|     *,
   19|     n_universe: int,
   20|     n_eligible: int,
   21|     min_n_label: int = 30,
   22|     pf_cap: float = 9999.0,
   23| ) -> dict:
   24|     n = len(net_rs)
   25|     coverage = (100.0 * n / n_universe) if n_universe else 0.0
   26|     if n == 0:
   27|         return {
   28|             "arm": name,
   29|             "n": 0,
   30|             "n_universe": n_universe,
   31|             "n_eligible_direction": n_eligible,
   32|             "coverage_pct": round(coverage, 4),
   33|             "expectancy": None,
   34|             "PF": None,
   35|             "win_rate": None,
   36|             "power": "EMPTY",
   37|         }
   38|     wins = sum(1 for x in net_rs if x > 0)
   39|     return {
   40|         "arm": name,
   41|         "n": n,
   42|         "n_universe": n_universe,
   43|         "n_eligible_direction": n_eligible,
   44|         "coverage_pct": round(coverage, 4),
   45|         "expectancy": round(st.mean(net_rs), 6),
   46|         "PF": round(profit_factor(net_rs, pf_cap=pf_cap), 4),
   47|         "win_rate": round(wins / n, 6),
   48|         "power": "INSUFFICIENT" if n < min_n_label else "WEAK",
   49|     }

### research.probes.scoreboard:profit_factor  (src/research/probes/scoreboard.py:7-12)
    7| def profit_factor(xs: list[float], pf_cap: float = 9999.0) -> float:
    8|     gp = sum(x for x in xs if x > 0)
    9|     gl = -sum(x for x in xs if x < 0)
   10|     if gl <= 0:
   11|         return pf_cap if gp > 0 else 0.0
   12|     return min(gp / gl, pf_cap)
TRIVIAL (omitted, <= 4 lines): make_scoreboard_row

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


============================== PACKET B-0323 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0323 (tier B) - root research.process_characterization:characterize
- Intended behaviour (spec):
  [research.process_characterization] (authority: src/research/process_characterization.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - process_characterization.py — statistical fingerprint of a raw OHLCV series.
  - MEASURE-ONLY research module, fully decoupled from the live spine (no config, no governance, no decision path). Tests the thesis "volatility has memory; direction mostly does not" by characterising the *process* itself rather than any entry/exit edge — which is why it does not implement the research-layer `Hypothesis` protocol.
  - Three measurements, all whole-series statistics computed offline (no lookahead leaks into any live feature because nothing here feeds the spine):
  - A. Autocorrelation (ACF) of log-returns, |log-returns| and the ATR series. B. Rescaled-Range (R/S) Hurst exponent + Lo-MacKinlay variance ratio, per series. C. 6-state Markov transition matrix over {Compression/Normal/Expansion}x{Up/Down}, volatility axis split at data-driven terciles of ATR.
  - Pure & deterministic: numpy + stdlib only (no scipy), sorted/rounded outputs, no wall-clock — mirroring the determinism discipline of `research.runner` / `research.provenance`. The thin CLI in `scripts/analysis/process_characterizer.py` owns all I/O; this module owns only the math.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): transition_matrix -> _row_entropy [i] -> ProcessManifest.to_dict [i]
- Called from: research.process_characterization:characterize

CODE (only these functions are under review; STUBS are context only)
### research.process_characterization:transition_matrix  (src/research/process_characterization.py:164-180)
  164| def transition_matrix(
  165|     states: Sequence[str], labels: Sequence[str] = STATE_LABELS
  166| ) -> tuple[list[list[float]], list[list[int]], list[str]]:
  167|     """Row-normalised P_ij and raw counts N_ij over consecutive states. Rows with no
  168|     occurrences are all-zero. Returns (matrix, counts, labels)."""
  169|     labels = list(labels)
  170|     idx = {lab: i for i, lab in enumerate(labels)}
  171|     k = len(labels)
  172|     counts = [[0] * k for _ in range(k)]
  173|     for a, b in zip(states[:-1], states[1:]):
  174|         if a in idx and b in idx:
  175|             counts[idx[a]][idx[b]] += 1
  176|     matrix: list[list[float]] = []
  177|     for row in counts:
  178|         total = sum(row)
  179|         matrix.append([c / total for c in row] if total else [0.0] * k)
  180|     return matrix, counts, labels

### research.process_characterization:_row_entropy  (src/research/process_characterization.py:183-190)
  183| def _row_entropy(row: Sequence[float], k: int) -> float:
  184|     """Normalised Shannon entropy of a probability row in [0,1]. 1.0 == uniform
  185|     ('coin-flip' exit); 0.0 == deterministic. Empty/zero rows -> NaN."""
  186|     probs = [p for p in row if p > 0.0]
  187|     if not probs or k < 2:
  188|         return float("nan")
  189|     h = -sum(p * math.log(p) for p in probs)
  190|     return h / math.log(k)
TRIVIAL (omitted, <= 4 lines): ProcessManifest.to_dict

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


============================== PACKET B-0324 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0324 (tier B) - root research.process_characterization:characterize
- Intended behaviour (spec):
  [research.process_characterization] (authority: src/research/process_characterization.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - process_characterization.py — statistical fingerprint of a raw OHLCV series.
  - MEASURE-ONLY research module, fully decoupled from the live spine (no config, no governance, no decision path). Tests the thesis "volatility has memory; direction mostly does not" by characterising the *process* itself rather than any entry/exit edge — which is why it does not implement the research-layer `Hypothesis` protocol.
  - Three measurements, all whole-series statistics computed offline (no lookahead leaks into any live feature because nothing here feeds the spine):
  - A. Autocorrelation (ACF) of log-returns, |log-returns| and the ATR series. B. Rescaled-Range (R/S) Hurst exponent + Lo-MacKinlay variance ratio, per series. C. 6-state Markov transition matrix over {Compression/Normal/Expansion}x{Up/Down}, volatility axis split at data-driven terciles of ATR.
  - Pure & deterministic: numpy + stdlib only (no scipy), sorted/rounded outputs, no wall-clock — mirroring the determinism discipline of `research.runner` / `research.provenance`. The thin CLI in `scripts/analysis/process_characterizer.py` owns all I/O; this module owns only the math.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): characterize -> log_returns -> atr_series -> autocorrelation -> hurst_rs -> _round -> variance_ratio -> digitize_states
- Called from: research.process_diagnostics:_round_lb, research.process_diagnostics:ljung_box, research.process_diagnostics:run_diagnostics, scripts.analysis.process_characterizer:main, scripts.research.qualify_regime_conditioning:_calibration

CODE (only these functions are under review; STUBS are context only)
### research.process_characterization:characterize  (src/research/process_characterization.py:238-310)
  238| def characterize(
  239|     candles: Sequence,
  240|     *,
  241|     instrument: str = "UNKNOWN",
  242|     atr_period: int = 14,
  243|     max_lag: int = 50,
  244|     vr_qs: Sequence[int] = (2, 4, 8, 16),
  245|     round_to: int = 6,
  246| ) -> ProcessManifest:
  247|     """Run measurements A/B/C over an ordered candle sequence and assemble a
  248|     deterministic ProcessManifest."""
  249|     bars = list(candles)
  250|     n = len(bars)
  251|     closes = [b.close for b in bars]
  252|     rets = log_returns(closes)
  253|     abs_rets = np.abs(rets)
  254|     atrs = atr_series(bars, atr_period)
  255| 
  256|     acf_lags = list(range(1, min(max_lag, max(rets.size - 1, 0)) + 1))
  257|     acf_r = autocorrelation(rets, max_lag)
  258|     acf_ar = autocorrelation(abs_rets, max_lag)
  259|     acf_at = autocorrelation(atrs, max_lag)
  260| 
  261|     h_r = hurst_rs(rets)
  262|     h_ar = hurst_rs(abs_rets)
  263|     h_at = hurst_rs(atrs)
  264| 
  265|     vr = {str(q): _round(variance_ratio(rets, q), round_to) for q in vr_qs}
  266| 
  267|     states, lo, hi = digitize_states(rets, atrs)
  268|     matrix, counts, labels = transition_matrix(states)
  269|     state_counts = {lab: states.count(lab) for lab in labels}
  270|     k = len(labels)
  271|     entropy = {labels[i]: _round(_row_entropy(matrix[i], k), round_to) for i in range(k)}
  272|     valid_ent = [v for v in entropy.values() if isinstance(v, float) and not math.isnan(v)]
  273|     mean_ent = float(np.mean(valid_ent)) if valid_ent else float("nan")
  274| 
  275|     # Advisory thesis flags — conservative, derived from the raw stats above.
  276|     flags = {
  277|         "returns_near_random_walk": bool(not math.isnan(h_r) and abs(h_r - 0.5) < 0.05),
  278|         "volatility_persistent": bool(not math.isnan(h_at) and h_at > 0.55),
  279|         "volatility_memory_exceeds_direction": bool(
  280|             not math.isnan(h_at) and not math.isnan(h_r) and (h_at - h_r) > 0.10
  281|         ),
  282|         "direction_near_coinflip": bool(not math.isnan(mean_ent) and mean_ent > 0.95),
  283|     }
  284| 
  285|     return ProcessManifest(
  286|         instrument=instrument,
  287|         n_candles=n,
  288|         n_returns=int(rets.size),
  289|         atr_period=atr_period,
  290|         max_lag=max_lag,
  291|         vr_qs=list(vr_qs),
  292|         rounding=round_to,
  293|         acf_lags=acf_lags,
  294|         acf_returns=[_round(v, round_to) for v in acf_r],
  295|         acf_abs_returns=[_round(v, round_to) for v in acf_ar],
  296|         acf_atr=[_round(v, round_to) for v in acf_at],
  297|         hurst_returns=_round(h_r, round_to),
  298|         hurst_abs_returns=_round(h_ar, round_to),
  299|         hurst_atr=_round(h_at, round_to),
  300|         variance_ratio_returns=vr,
  301|         state_labels=labels,
  302|         vol_cut_low=_round(lo, round_to),
  303|         vol_cut_high=_round(hi, round_to),
  304|         state_counts=state_counts,
  305|         transition_counts=counts,
  306|         transition_matrix=[[_round(p, round_to) for p in row] for row in matrix],
  307|         row_entropy=entropy,
  308|         mean_exit_entropy=_round(mean_ent, round_to),
  309|         thesis_flags=flags,
  310|     )

### research.process_characterization:log_returns  (src/research/process_characterization.py:45-50)
   45| def log_returns(closes: Sequence[float]) -> np.ndarray:
   46|     """r_t = ln(close_t / close_{t-1}); length len(closes)-1. Empty if <2 closes."""
   47|     c = np.asarray(closes, dtype=float)
   48|     if c.size < 2:
   49|         return np.empty(0, dtype=float)
   50|     return np.log(c[1:] / c[:-1])

### research.process_characterization:atr_series  (src/research/process_characterization.py:53-66)
   53| def atr_series(candles: Sequence, period: int = 14) -> np.ndarray:
   54|     """Trailing ATR at each bar i (i>=1), aligned 1:1 with `log_returns`.
   55| 
   56|     Reuses `research.indicators.atr` on a capped trailing window so the true-range
   57|     definition is byte-identical to what hypotheses/controls already use.
   58|     """
   59|     bars = list(candles)
   60|     n = len(bars)
   61|     if n < 2:
   62|         return np.empty(0, dtype=float)
   63|     return np.asarray(
   64|         [atr(bars[max(0, i - period): i + 1], period) for i in range(1, n)],
   65|         dtype=float,
   66|     )

### research.process_characterization:autocorrelation  (src/research/process_characterization.py:73-84)
   73| def autocorrelation(series: Sequence[float], max_lag: int) -> list[float]:
   74|     """Biased sample ACF rho_k for k in [1, max_lag] (clamped to len-1)."""
   75|     x = np.asarray(series, dtype=float)
   76|     n = x.size
   77|     if n < 2 or max_lag < 1:
   78|         return []
   79|     max_lag = min(max_lag, n - 1)
   80|     x = x - x.mean()
   81|     denom = float(np.dot(x, x))
   82|     if denom == 0.0:
   83|         return [0.0] * max_lag
   84|     return [float(np.dot(x[:-k], x[k:]) / denom) for k in range(1, max_lag + 1)]

### research.process_characterization:hurst_rs  (src/research/process_characterization.py:87-119)
   87| def hurst_rs(series: Sequence[float], min_window: int = 8) -> float:
   88|     """Rescaled-Range (R/S) Hurst exponent. ~0.5 random walk, >0.5 persistent,
   89|     <0.5 anti-persistent. NaN if the series is too short to fit a slope."""
   90|     x = np.asarray(series, dtype=float)
   91|     n = x.size
   92|     if n < min_window * 2:
   93|         return float("nan")
   94|     max_window = n // 2
   95|     # log-spaced integer window sizes (deterministic, unique, ascending)
   96|     raw = np.logspace(math.log10(min_window), math.log10(max_window), num=12)
   97|     windows = sorted({int(round(w)) for w in raw if min_window <= w <= max_window})
   98|     logs_n: list[float] = []
   99|     logs_rs: list[float] = []
  100|     for w in windows:
  101|         chunks = n // w
  102|         if chunks < 1:
  103|             continue
  104|         rs_vals: list[float] = []
  105|         for j in range(chunks):
  106|             chunk = x[j * w:(j + 1) * w]
  107|             dev = chunk - chunk.mean()
  108|             cum = np.cumsum(dev)
  109|             rng = float(cum.max() - cum.min())
  110|             std = float(chunk.std())  # population std
  111|             if std > 0.0 and rng > 0.0:
  112|                 rs_vals.append(rng / std)
  113|         if rs_vals:
  114|             logs_n.append(math.log(w))
  115|             logs_rs.append(math.log(float(np.mean(rs_vals))))
  116|     if len(logs_n) < 2:
  117|         return float("nan")
  118|     slope = float(np.polyfit(logs_n, logs_rs, 1)[0])
  119|     return slope

### research.process_characterization:variance_ratio  (src/research/process_characterization.py:122-137)
  122| def variance_ratio(returns: Sequence[float], q: int) -> float:
  123|     """Lo-MacKinlay variance ratio VR(q) on a returns series (overlapping q-sums).
  124|     VR == 1 under a random walk; >1 trending, <1 mean-reverting. NaN if too short."""
  125|     r = np.asarray(returns, dtype=float)
  126|     T = r.size
  127|     if q < 2 or T < q + 1:
  128|         return float("nan")
  129|     mu = r.mean()
  130|     var1 = float(np.sum((r - mu) ** 2) / (T - 1))
  131|     if var1 == 0.0:
  132|         return float("nan")
  133|     cs = np.cumsum(r)
  134|     q_sums = cs[q - 1:] - np.concatenate(([0.0], cs[:-q]))  # overlapping, len T-q+1
  135|     m = q_sums.size
  136|     varq = float(np.sum((q_sums - q * mu) ** 2) / (m - 1))
  137|     return (varq / q) / var1

### research.process_characterization:digitize_states  (src/research/process_characterization.py:144-161)
  144| def digitize_states(
  145|     returns: Sequence[float], atr_vals: Sequence[float]
  146| ) -> tuple[list[str], float, float]:
  147|     """Map each aligned (return, atr) pair to a 6-state label. Volatility axis is
  148|     split at the data's own 33.3rd/66.7th ATR percentiles (reported). Returns
  149|     (states, vol_cut_low, vol_cut_high)."""
  150|     r = np.asarray(returns, dtype=float)
  151|     a = np.asarray(atr_vals, dtype=float)
  152|     if r.size == 0 or r.size != a.size:
  153|         return [], float("nan"), float("nan")
  154|     lo = float(np.percentile(a, _LOW_PCT))
  155|     hi = float(np.percentile(a, _HIGH_PCT))
  156|     states: list[str] = []
  157|     for ret, av in zip(r, a):
  158|         vol = "C" if av <= lo else ("N" if av <= hi else "E")
  159|         direction = "U" if ret >= 0.0 else "D"
  160|         states.append(vol + direction)
  161|     return states, lo, hi
STUBS (callees outside this flow - signature + first docstring line only)
- research.process_characterization:transition_matrix  src/research/process_characterization.py:164  `def transition_matrix(`  - Row-normalised P_ij and raw counts N_ij over consecutive states. Rows with no
- research.process_characterization:_row_entropy  src/research/process_characterization.py:183  `def _row_entropy(row: Sequence[float], k: int) -> float:`  - Normalised Shannon entropy of a probability row in [0,1]. 1.0 == uniform
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): _round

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


============================== PACKET B-0325 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0325 (tier B) - root research.process_diagnostics:run_diagnostics
- Intended behaviour (spec):
  [research.process_diagnostics] (authority: src/research/process_diagnostics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - process_diagnostics.py — significance tests over the Phase-1 process fingerprint.
  - MEASURE-ONLY, BNBUSDT-scoped research (decoupled from the live spine: no config, no governance, no decision path). Phase 1 (`process_characterization.py`) described the series; this module turns each "it looks like X" into a statistic with a verdict, and answers the real open question: *after volatility state is known, is there any (even nonlinear) information left in direction?* ACF/Hurst catch only linear structure — mutual information + conditional entropy catch what they miss.
  - Four diagnostics: 1. Ljung-Box Q — is the linear autocorrelation jointly zero? (returns / e^2 / ATR) 2. ARCH-LM — is there volatility clustering? (LM = T*R^2 on lagged e^2) 3. Mutual information — nonlinear dependence ACF cannot see (3 pairs, vs shuffled surrogate) 4. Direction entropy — H(sign r_{t+1} | sign r_t) within the same vol band (coin-flip test)
  - Pure & deterministic: numpy + stdlib only (no scipy — chi^2 verdicts use a hardcoded critical-value table; OLS via numpy.linalg.lstsq; MI via contingency counts). Composes the Phase-1 series builders rather than recomputing them. The thin CLI (`scripts/analysis/process_diagnostics.py`) owns all I/O.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): direction_conditional_entropy -> _round_lb [i] -> ProcessDiagnostics.to_dict [i]
- Called from: research.process_diagnostics:run_diagnostics

CODE (only these functions are under review; STUBS are context only)
### research.process_diagnostics:direction_conditional_entropy  (src/research/process_diagnostics.py:194-213)
  194| def direction_conditional_entropy(
  195|     states: Sequence[str],
  196| ) -> tuple[dict[str, float], float, dict[str, int]]:
  197|     """H(sign r_{t+1} | sign r_t) restricted to consecutive pairs that stay in the same
  198|     vol band. Returns (per_band_entropy, global_entropy, per_band_counts)."""
  199|     bands = ["C", "N", "E"]
  200|     dir_idx = {"U": 0, "D": 1}
  201|     tables = {b: np.zeros((2, 2), dtype=float) for b in bands}
  202|     for a, b in zip(states[:-1], states[1:]):
  203|         if a[0] == b[0] and a[0] in tables:  # stay-within-band
  204|             tables[a[0]][dir_idx[a[1]], dir_idx[b[1]]] += 1.0
  205|     per_band = {b: _conditional_entropy_bits(tables[b]) for b in bands}
  206|     counts = {b: int(tables[b].sum()) for b in bands}
  207|     total = sum(counts.values())
  208|     if total > 0:
  209|         glob = sum(per_band[b] * counts[b] for b in bands
  210|                    if not math.isnan(per_band[b])) / total
  211|     else:
  212|         glob = float("nan")
  213|     return per_band, glob, counts
STUBS (callees outside this flow - signature + first docstring line only)
- research.process_diagnostics:_conditional_entropy_bits  src/research/process_diagnostics.py:176  `def _conditional_entropy_bits(contingency: np.ndarray) -> float:`  - H(Y|X) over a 2x2 (dir_t, dir_{t+1}) count matrix, normalized by log(2) -> [0,1].
- research.process_characterization:_round  src/research/process_characterization.py:234  `def _round(x: float, nd: int) -> float:`
TRIVIAL (omitted, <= 4 lines): _round_lb, ProcessDiagnostics.to_dict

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


============================== PACKET B-0326 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0326 (tier B) - root research.process_diagnostics:run_diagnostics
- Intended behaviour (spec):
  [research.process_diagnostics] (authority: src/research/process_diagnostics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - process_diagnostics.py — significance tests over the Phase-1 process fingerprint.
  - MEASURE-ONLY, BNBUSDT-scoped research (decoupled from the live spine: no config, no governance, no decision path). Phase 1 (`process_characterization.py`) described the series; this module turns each "it looks like X" into a statistic with a verdict, and answers the real open question: *after volatility state is known, is there any (even nonlinear) information left in direction?* ACF/Hurst catch only linear structure — mutual information + conditional entropy catch what they miss.
  - Four diagnostics: 1. Ljung-Box Q — is the linear autocorrelation jointly zero? (returns / e^2 / ATR) 2. ARCH-LM — is there volatility clustering? (LM = T*R^2 on lagged e^2) 3. Mutual information — nonlinear dependence ACF cannot see (3 pairs, vs shuffled surrogate) 4. Direction entropy — H(sign r_{t+1} | sign r_t) within the same vol band (coin-flip test)
  - Pure & deterministic: numpy + stdlib only (no scipy — chi^2 verdicts use a hardcoded critical-value table; OLS via numpy.linalg.lstsq; MI via contingency counts). Composes the Phase-1 series builders rather than recomputing them. The thin CLI (`scripts/analysis/process_diagnostics.py`) owns all I/O.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_diagnostics -> ljung_box -> arch_lm -> _equal_freq_codes -> mutual_information -> _mi_nats -> _contingency -> _make_seed
- Called from: scripts.analysis.process_diagnostics:main

CODE (only these functions are under review; STUBS are context only)
### research.process_diagnostics:run_diagnostics  (src/research/process_diagnostics.py:254-339)
  254| def run_diagnostics(
  255|     candles: Sequence,
  256|     *,
  257|     instrument: str = "UNKNOWN",
  258|     atr_period: int = 14,
  259|     ljung_box_lags: Sequence[int] = (10, 20),
  260|     arch_q: int = 12,
  261|     mi_bins: int = 20,
  262|     mi_surrogates: int = 200,
  263|     round_to: int = 6,
  264| ) -> ProcessDiagnostics:
  265|     """Run the four diagnostics over an ordered candle sequence."""
  266|     bars = list(candles)
  267|     n = len(bars)
  268|     closes = [b.close for b in bars]
  269|     rets = log_returns(closes)
  270|     e = rets - rets.mean() if rets.size else rets
  271|     sq = e ** 2
  272|     atrs = atr_series(bars, atr_period)
  273|     states, _lo, _hi = digitize_states(rets, atrs)
  274| 
  275|     lags = list(ljung_box_lags)
  276|     lb = {
  277|         "returns": ljung_box(rets, lags),
  278|         "squared_returns": ljung_box(sq, lags),
  279|         "atr": ljung_box(atrs, lags),
  280|     }
  281|     al = arch_lm(rets, arch_q)
  282| 
  283|     # MI pairs. Codes: sign 1->U(0)/0->D... use 1 for r>=0 to match digitize ('U').
  284|     sign = (rets >= 0.0).astype(int)  # 1 = up, 0 = down
  285|     band_code = np.array([{"C": 0, "N": 1, "E": 2}[s[0]] for s in states], dtype=int) \
  286|         if states else np.empty(0, dtype=int)
  287|     atr_code = _equal_freq_codes(atrs, mi_bins) if atrs.size else np.empty(0, dtype=int)
  288| 
  289|     mi: dict[str, dict] = {}
  290|     if sign.size > 2:
  291|         mi["sign_t__sign_next"] = mutual_information(
  292|             sign[:-1], sign[1:], 2, 2,
  293|             name=f"process_diagnostics:mi:sign_t__sign_next:{instrument}",
  294|             n_surrogates=mi_surrogates)
  295|         mi["atr_t__sign_next"] = mutual_information(
  296|             atr_code[:-1], sign[1:], mi_bins, 2,
  297|             name=f"process_diagnostics:mi:atr_t__sign_next:{instrument}",
  298|             n_surrogates=mi_surrogates)
  299|         mi["vol_state_t__sign_next"] = mutual_information(
  300|             band_code[:-1], sign[1:], 3, 2,
  301|             name=f"process_diagnostics:mi:vol_state_t__sign_next:{instrument}",
  302|             n_surrogates=mi_surrogates)
  303| 
  304|     per_band, glob, counts = direction_conditional_entropy(states)
  305| 
  306|     # Advisory thesis flags.
  307|     lb_ret_20 = lb["returns"].get("20", {})
  308|     flags = {
  309|         "returns_linearly_uncorrelated": bool(not lb_ret_20.get("reject_at_5pct", True)),
  310|         "arch_effects_present": bool(al.get("reject_at_1pct", False)),
  311|         "direction_coinflip_given_vol": bool(
  312|             not math.isnan(glob) and glob > 0.98),
  313|         "nonlinear_direction_info": bool(
  314|             mi.get("sign_t__sign_next", {}).get("significant", False)
  315|             or mi.get("vol_state_t__sign_next", {}).get("significant", False)),
  316|     }
  317| 
  318|     def _rmi(d: dict) -> dict:
  319|         return {k: {kk: (_round(vv, round_to) if isinstance(vv, float) else vv)
  320|                     for kk, vv in v.items()} for k, v in d.items()}
  321| 
  322|     return ProcessDiagnostics(
  323|         instrument=instrument,
  324|         n_candles=n,
  325|         n_returns=int(rets.size),
  326|         rounding=round_to,
  327|         ljung_box_lags=lags,
  328|         ljung_box={s: _round_lb(v, round_to) for s, v in lb.items()},
  329|         arch_lm_q=arch_q,
  330|         arch_lm={k: (_round(v, round_to) if isinstance(v, float) else v)
  331|                  for k, v in al.items()},
  332|         mi_bins=mi_bins,
  333|         mi_n_surrogates=mi_surrogates,
  334|         mutual_information=_rmi(mi),
  335|         direction_entropy_per_band={b: _round(per_band[b], round_to) for b in per_band},
  336|         direction_entropy_global=_round(glob, round_to),
  337|         direction_entropy_counts=counts,
  338|         thesis_flags=flags,
  339|     )

### research.process_diagnostics:ljung_box  (src/research/process_diagnostics.py:67-87)
   67| def ljung_box(series: Sequence[float], lags: Sequence[int]) -> dict[str, dict]:
   68|     """Ljung-Box Q = n(n+2)·Σ_{k=1..h} ρ_k²/(n−k) at each h in `lags`. df = h; verdict via
   69|     the hardcoded chi^2 table. Returns {str(h): {Q, df, reject_at_5pct, reject_at_1pct}}."""
   70|     x = np.asarray(series, dtype=float)
   71|     n = x.size
   72|     out: dict[str, dict] = {}
   73|     max_h = max(lags) if lags else 0
   74|     acf = autocorrelation(x, max_h)  # ρ_1..ρ_{max_h}
   75|     for h in lags:
   76|         if h < 1 or h > len(acf) or h not in _CHI2_CRIT or n <= h:
   77|             out[str(h)] = {"Q": float("nan"), "df": h,
   78|                            "reject_at_5pct": False, "reject_at_1pct": False}
   79|             continue
   80|         q = n * (n + 2) * sum((acf[k - 1] ** 2) / (n - k) for k in range(1, h + 1))
   81|         c05, c01 = _CHI2_CRIT[h]
   82|         out[str(h)] = {
   83|             "Q": q, "df": h,
   84|             "reject_at_5pct": bool(q > c05),
   85|             "reject_at_1pct": bool(q > c01),
   86|         }
   87|     return out

### research.process_diagnostics:arch_lm  (src/research/process_diagnostics.py:94-118)
   94| def arch_lm(returns: Sequence[float], q: int = 12) -> dict:
   95|     """Engle ARCH-LM test: OLS e_t² on its own q lags, LM = T·R² ~ χ²(q). e = demeaned
   96|     returns. Returns {LM, df, r2, reject_at_5pct, reject_at_1pct}."""
   97|     r = np.asarray(returns, dtype=float)
   98|     n = r.size
   99|     nan = {"LM": float("nan"), "df": q, "r2": float("nan"),
  100|            "reject_at_5pct": False, "reject_at_1pct": False}
  101|     if q < 1 or q not in _CHI2_CRIT or n <= q + 1:
  102|         return nan
  103|     e2 = (r - r.mean()) ** 2
  104|     T = n - q
  105|     Y = e2[q:]
  106|     cols = [np.ones(T)] + [e2[q - i: n - i] for i in range(1, q + 1)]
  107|     X = np.column_stack(cols)
  108|     beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
  109|     resid = Y - X @ beta
  110|     ss_res = float(np.sum(resid ** 2))
  111|     ss_tot = float(np.sum((Y - Y.mean()) ** 2))
  112|     if ss_tot == 0.0:
  113|         return nan
  114|     r2 = 1.0 - ss_res / ss_tot
  115|     lm = T * r2
  116|     c05, c01 = _CHI2_CRIT[q]
  117|     return {"LM": lm, "df": q, "r2": r2,
  118|             "reject_at_5pct": bool(lm > c05), "reject_at_1pct": bool(lm > c01)}

### research.process_diagnostics:mutual_information  (src/research/process_diagnostics.py:151-169)
  151| def mutual_information(
  152|     xc: np.ndarray, yc: np.ndarray, nx: int, ny: int,
  153|     *, name: str, n_surrogates: int = 200,
  154| ) -> dict:
  155|     """Observed MI (nats) + shuffled-surrogate baseline. Surrogate RNG seeded
  156|     deterministically from `name`. p = permutation tail (fraction of surrogates ≥ obs)."""
  157|     obs = _mi_nats(_contingency(xc, yc, nx, ny))
  158|     rng = np.random.default_rng(_make_seed(name))
  159|     surr = np.empty(n_surrogates, dtype=float)
  160|     for i in range(n_surrogates):
  161|         surr[i] = _mi_nats(_contingency(xc, rng.permutation(yc), nx, ny))
  162|     p = (float(np.sum(surr >= obs)) + 1.0) / (n_surrogates + 1.0)
  163|     return {
  164|         "mi_nats": obs,
  165|         "surrogate_mean": float(surr.mean()),
  166|         "surrogate_std": float(surr.std()),
  167|         "p_value": p,
  168|         "significant": bool(p < 0.05),
  169|     }

### research.process_diagnostics:_mi_nats  (src/research/process_diagnostics.py:131-141)
  131| def _mi_nats(m: np.ndarray) -> float:
  132|     """Mutual information (nats) from a contingency count matrix."""
  133|     total = m.sum()
  134|     if total <= 0:
  135|         return 0.0
  136|     pxy = m / total
  137|     px = pxy.sum(axis=1, keepdims=True)
  138|     py = pxy.sum(axis=0, keepdims=True)
  139|     outer = px * py  # (nx,ny) via broadcasting
  140|     nz = pxy > 0
  141|     return float(np.sum(pxy[nz] * np.log(pxy[nz] / outer[nz])))
STUBS (callees outside this flow - signature + first docstring line only)
- research.process_characterization:log_returns  src/research/process_characterization.py:45  `def log_returns(closes: Sequence[float]) -> np.ndarray:`  - r_t = ln(close_t / close_{t-1}); length len(closes)-1. Empty if <2 closes.
- research.process_characterization:atr_series  src/research/process_characterization.py:53  `def atr_series(candles: Sequence, period: int = 14) -> np.ndarray:`  - Trailing ATR at each bar i (i>=1), aligned 1:1 with `log_returns`.
- research.process_characterization:digitize_states  src/research/process_characterization.py:144  `def digitize_states(`  - Map each aligned (return, atr) pair to a 6-state label. Volatility axis is
- research.process_diagnostics:direction_conditional_entropy  src/research/process_diagnostics.py:194  `def direction_conditional_entropy(`  - H(sign r_{t+1} | sign r_t) restricted to consecutive pairs that stay in the same
- research.process_characterization:_round  src/research/process_characterization.py:234  `def _round(x: float, nd: int) -> float:`
- research.process_diagnostics:_round_lb  src/research/process_diagnostics.py:249  `def _round_lb(lb: dict[str, dict], nd: int) -> dict[str, dict]:`
- research.process_characterization:autocorrelation  src/research/process_characterization.py:73  `def autocorrelation(series: Sequence[float], max_lag: int) -> list[float]:`  - Biased sample ACF rho_k for k in [1, max_lag] (clamped to len-1).
TRIVIAL (omitted, <= 4 lines): _equal_freq_codes, _contingency, _make_seed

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


============================== PACKET B-0327 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0327 (tier B) - root research.cli:cmd_qualify
- Intended behaviour (spec):
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
  [research.provenance] (authority: src/research/provenance.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance.py — versioned realism/method stamps for research artifacts.
  - Every `edge_report.json` carries these so a stored verdict is permanently interpretable: the assumed execution reality, the cost model, and (at M4) the qualification method. The research↔spine realism difference is therefore self-documenting and greppable — it can never drift unnoticed. Bump a version whenever the thing it names changes.
  - target-strategy-architecture.md §14.D also asks for "config hash, feature schema hash" on every experiment record — `production_config_block()` below closes that: it stamps which PRODUCTION config (ACTIVE_VERSION + its hash) and which canonical feature schema were live when the research ran, so a finding can be tied back to the spine truth it was measured against. This is DISTINCT from `cfg.sha256()` (the research config's own hash, stamped separately at each call site) — one says "which research recipe", this says "which spine truth". `strategy_id` is deliberately NOT stamped here: no researc
  [research.qualification] (authority: src/research/qualification.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - qualification.py — M4 QualificationGate for the Edge Discovery Program.
  - The rejection gate. A hypothesis is PROMOTE only if it clears **seven ordered gates**:
  - 1. sample size — n >= min_samples (else INSUFFICIENT) 2. expectancy (NET) — E[R] >= expectancy_min 3. profit factor (NET) — PF >= pf_min 4. beats control — E[R] > the WINNING control's E[R] (baseline_delta > 0) 5. OOS retention — IS & OOS both E[R] > 0 AND oos/is >= oos_retention_min 6. permutation sig. — one-sided two-sample permutation p (vs winning control) <= alpha 7. Benjamini-Hochberg — survives FDR correction across all hypotheses in the cohort
  - Gates 1–6 are per-hypothesis and short-circuit (the first failure is `reject_reasons[0]`, i.e. the nearest failure gate). Gate 7 is a cohort-level multiple-comparison correction — **the single most important defense against a broad search becoming a false-discovery engine.** Everything is NET of costs (EdgeAggregator already nets).
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: the permutation RNG is seeded from the hypothesis name, so verdicts are byte-reproducible.
  [research.registry] (authority: src/research/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - registry.py — hypothesis plugin registry (mirrors src/agent/tool_registry.py).
  - A new market-behavior hypothesis (or control) becomes available by registering one instance — no core edits, no control-flow branch on what *kind* of behavior it is. The registry stores instances (not classes) so parametrized variants — e.g. random_baseline uniform 50/50 vs biased 70/30 — coexist under distinct names.
  - The registry is intentionally behavior-blind: it never inspects `.family`. Anything that implements the Hypothesis protocol (name, family, economic_rationale, detect()) is treated identically.
  [research.runner] (authority: src/research/runner.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - runner.py — HypothesisRunner: stream CSVs → detect → forward_walk → EdgeReport.
  - The M3 deliverable. Its single most important property is **determinism**: the same candles + the same config + the same hypothesis source ⇒ byte-identical `edge_report`. That matters more than profit factor — reproducible evidence is the foundation the qualification gate (M4) and the ledger (M5) stand on.
  - Determinism is achieved by: * loading candles deterministically via the existing `CandleLoader`, * iterating instruments in sorted order, * controls/hypotheses being pure + seeded, * the serialized `edge_report` carrying NO wall-clock (run_id / timestamp / git live only in the separate `run_manifest`), * numeric fields pre-rounded in `EdgeAggregator`.
  - Provenance: `config_sha256` and `hypothesis_sha256` ARE deterministic, so they live in `edge_report` itself — making M5 ledger integrity trivial.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): production_config_block -> QualConfig.from_research_config [i] -> HypothesisRunner.collect [i] -> get_hypothesis -> HypothesisRunner.run_instrument -> HypothesisRunner._load_candles -> _pattern_timeframe -> read
- Called from: research.cli:cmd_qualify, research.evidence.run_close_out:finalize_run, research.forensics:collect_records, research.provenance:provenance_block, research.runner:HypothesisRunner.run
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-042: The weekly liquidity-sweep ontology (ICT/CRT Mon+Tue accumulation -> Wed-Fri sweep -> reversal) does NOT clear the M4 gate on FX majors — Pr
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### research.provenance:production_config_block  (src/research/provenance.py:107-133)
  107| def production_config_block() -> dict:
  108|     """Which PRODUCTION config + canonical feature schema were live for this research run.
  109| 
  110|     Fail-open by design (see module docstring) — never raises.
  111|     """
  112|     config_version = None
  113|     config_hash = None
  114|     try:
  115|         from config_layer.production_config import get_prod_metadata
  116|         meta = get_prod_metadata()
  117|         config_version = meta.get("version")
  118|         config_hash = meta.get("config_hash")
  119|     except Exception:
  120|         pass
  121| 
  122|     feature_schema_hash = None
  123|     try:
  124|         from features.feature_schema import FEATURE_ORDER_HASH
  125|         feature_schema_hash = FEATURE_ORDER_HASH
  126|     except Exception:
  127|         pass
  128| 
  129|     return {
  130|         "config_version": config_version,
  131|         "config_hash": config_hash,
  132|         "feature_schema_hash": feature_schema_hash,
  133|     }

### research.qualification:QualConfig.from_research_config  (src/research/qualification.py:56-65)
   56|     def from_research_config(cls, rc) -> "QualConfig":
   57|         return cls(
   58|             min_samples=rc.q_min_samples,
   59|             expectancy_min=rc.q_expectancy_min,
   60|             pf_min=rc.q_pf_min,
   61|             oos_split=rc.q_oos_split,
   62|             oos_retention_min=rc.q_oos_retention_min,
   63|             n_permutations=rc.q_n_permutations,
   64|             significance_alpha=rc.q_significance_alpha,
   65|         )

### research.runner:HypothesisRunner.collect  (src/research/runner.py:233-242)
  233|     def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:
  234|         """Per-instrument ordered Outcomes (chronological within each instrument).
  235|         Used by the M4 QualificationGate for the IS/OOS split and permutation test —
  236|         kept separate from `run` so the deterministic edge_report path is untouched."""
  237|         hyp = get_hypothesis(hypothesis)
  238|         out: dict[str, list[Outcome]] = {}
  239|         for instrument in sorted(csv_map):
  240|             _, outs = self.run_instrument(hyp, csv_map[instrument], instrument)
  241|             out[instrument] = outs
  242|         return out

### research.runner:HypothesisRunner.run_instrument  (src/research/runner.py:180-230)
  180|     def run_instrument(self, hyp, csv_path: str, instrument: str) -> tuple[EdgeReport, list[Outcome]]:
  181|         cfg = self.config
  182|         candles, in_window = self._load_candles(csv_path, instrument)
  183|         ctx = {"instrument": instrument}
  184|         outcomes: list[Outcome] = []
  185|         n = len(candles)
  186| 
  187|         # No window declared: unchanged range(cfg.warmup, n), byte-identical to before this
  188|         # existed. A window declared: detect ONLY on in-window bars (lead-in and tail bars
  189|         # are loaded so the detect-window and forward-walk have real history/future to use,
  190|         # but are never themselves signal-detection candidates — extending the measured range
  191|         # by tail_bars would defeat the point of measuring exactly the requested window).
  192|         # `in_window` is contiguous (False*, True*, False*) by corpus_store's own construction
  193|         # (never interleaved), so its first/last True index bound a single detection range.
  194|         if in_window is None:
  195|             i_lo, i_hi = cfg.warmup, n
  196|         else:
  197|             true_idxs = [i for i, f in enumerate(in_window) if f]
  198|             i_lo = max(true_idxs[0], cfg.warmup) if true_idxs else n
  199|             i_hi = (true_idxs[-1] + 1) if true_idxs else n
  200| 
  201|         for i in range(i_lo, i_hi):
  202|             lo = max(0, i - cfg.window_size + 1)
  203|             window = candles[lo:i + 1]
  204|             for s in hyp.detect(window, {}, ctx):
  205|                 if cfg.apply_signal_defaults:
  206|                     s = dataclasses.replace(s, sl_atr_mult=cfg.sl_atr_mult, tp_atr_mult=cfg.tp_atr_mult)
  207|                 if s.direction == "oco":
  208|                     # Program-9 both-sided straddle: routed per-SIGNAL so every
  209|                     # long/short hypothesis takes the pre-existing path verbatim.
  210|                     if cfg.entry_ttl is None:
  211|                         raise ValueError(
  212|                             "HypothesisRunner: 'oco' signal requires forward_walk.entry_ttl in the research config")
  213|                     future = candles[i + 1:i + 1 + cfg.max_forward + cfg.entry_ttl]
  214|                     if future:
  215|                         oc = forward_walk_oco(
  216|                             s, future, max_forward=cfg.max_forward, entry_ttl=cfg.entry_ttl,
  217|                             trail_mult=cfg.trail_mult, exit_model=cfg.exit_model)
  218|                         if oc is not None:
  219|                             outcomes.append(oc)
  220|                     continue
  221|                 future = candles[i + 1:i + 1 + cfg.max_forward]
  222|                 if future:
  223|                     outcomes.append(forward_walk(
  224|                         s, future, max_forward=cfg.max_forward,
  225|                         trail_mult=cfg.trail_mult, exit_model=cfg.exit_model))
  226| 
  227|         report = self.agg.aggregate(hyp.name, [instrument], outcomes, cost_model=self.cost_model)
  228|         log.info("research.runner: %s/%s n=%d PF=%.3f E=%.4f",
  229|                  hyp.name, instrument, report.n, report.profit_factor, report.expectancy_rr)
  230|         return report, outcomes

### research.runner:HypothesisRunner._load_candles  (src/research/runner.py:145-177)
  145|     def _load_candles(self, csv_path: str, instrument: str) -> "tuple[list, list[bool] | None]":
  146|         """Returns (candles, in_window). `in_window` is None for the default whole-corpus
  147|         `CandleLoader` path — byte-identical to every call before `config.window` existed.
  148|         When `config.window` is declared, routes through the gated `corpus_store` instead
  149|         and `csv_path` is IGNORED: `corpus_store.read` resolves its own admitted path by
  150|         instrument/timeframe, so silently honoring a caller-supplied path here could serve
  151|         different bytes than what the window's provenance claims to have read."""
  152|         if self.config.window is not None:
  153|             from data_ingestion import corpus_store
  154|             w = self.config.window
  155|             tf = _pattern_timeframe(self.config.pattern)
  156|             r = corpus_store.read(
  157|                 instrument, tf,
  158|                 start=datetime.fromisoformat(w["start"]),
  159|                 end=datetime.fromisoformat(w["end"]),
  160|                 warmup_bars=w["lead_in_bars"], tail_bars=w["tail_bars"],
  161|             )
  162|             self.corpus_provenance[instrument] = {
  163|                 "dataset_id": r.dataset_id,
  164|                 "csv_path": r.csv_path,
  165|                 "csv_sha256": r.csv_sha256,
  166|                 "requested": [str(r.requested[0]), str(r.requested[1])],
  167|                 "resolved": [str(r.resolved[0]), str(r.resolved[1])],
  168|                 "lead_in_bars": r.lead_in_bars,
  169|                 "tail_bars": r.tail_bars,
  170|             }
  171|             return r.candles, r.in_window
  172| 
  173|         from runtime.backtest_v2 import CandleLoader   # reuse the proven loader
  174|         candles = list(CandleLoader(csv_path, instrument).stream())
  175|         for i, c in enumerate(candles):
  176|             c.index = i                                 # absolute index = stream position
  177|         return candles, None

### research.runner:_pattern_timeframe  (src/research/runner.py:49-66)
   49| def _pattern_timeframe(pattern: str) -> str:
   50|     """Extract the timeframe token from a `universe.pattern` glob (e.g. "*_M15.csv" -> "M15").
   51| 
   52|     Only called when `config.window` is declared — `corpus_store.read` needs an EXPLICIT
   53|     timeframe to resolve the right admitted corpus file, and guessing wrong would silently
   54|     read a different instrument/timeframe pair than the one the config's universe glob
   55|     actually matches. Raises rather than defaulting to "M15" on a pattern this can't parse
   56|     (e.g. the literal template `*_{TF}.csv`), because a wrong silent default here is a wrong
   57|     corpus, not a cosmetic error.
   58|     """
   59|     for tf in _TF_TOKENS:
   60|         if re.search(rf"(?:^|[_.]){tf}(?:[_.]|$)", pattern):
   61|             return tf
   62|     raise ValueError(
   63|         f"HypothesisRunner: cannot resolve a timeframe token from universe.pattern={pattern!r} "
   64|         "(expected one of M1/M5/M15/M30/H1/H4/D1) — required when config.window is declared, "
   65|         "since corpus_store.read needs an explicit timeframe to resolve the admitted corpus."
   66|     )

### data_ingestion.corpus_store:read  (src/data_ingestion/corpus_store.py:323-455)
  323| def read(
  324|     instrument: str,
  325|     timeframe: str = "M15",
  326|     *,
  327|     csv_path: Optional[str] = None,
  328|     start: Optional[datetime] = None,
  329|     end: Optional[datetime] = None,
  330|     warmup_bars: int = 0,
  331|     tail_bars: int = 0,
  332|     strict: bool = True,
  333| ) -> CorpusRead:
  334|     """Serve candles from the Parquet cache. Fails closed on ABSENT/STALE/UNAVAILABLE —
  335|     never silently rebuilds and never silently serves data that no longer matches the
  336|     admitted CSV's fingerprint. Caller decides when to call `build()` again.
  337| 
  338|     `warmup_bars`/`tail_bars` extend the returned slice OUTWARD from [start, end) so a
  339|     consumer that needs history before the window (e.g. a rolling detect window) or future
  340|     bars after it (e.g. a forward-walk) doesn't get a value silently truncated or empty right
  341|     at the boundary. Lead-in/tail candles are included in `candles` but flagged `False` in
  342|     `in_window`; the window itself failing to contain even one bar is always an error,
  343|     independent of how much lead-in/tail is available."""
  344|     if not _PARQUET_AVAILABLE:
  345|         raise CorpusStoreError(
  346|             f"pyarrow required to read a corpus Parquet cache: {_PARQUET_IMPORT_ERROR}"
  347|         )
  348|     from config_layer.crt_engine_v2 import Candle  # local import: avoid a hard top-level
  349|                                                      # dependency on the CRT engine package
  350|                                                      # for a module that only builds/reads data
  351| 
  352|     csv = Path(csv_path or _default_csv_path(instrument, timeframe))
  353|     ppath, mpath = _parquet_path(csv), _manifest_path(csv)
  354|     if not mpath.exists() or not ppath.exists():
  355|         raise CorpusStoreError(
  356|             f"no Parquet cache for {instrument} {timeframe} — call corpus_store.build() first "
  357|             f"(expected {ppath})"
  358|         )
  359|     if not csv.exists():
  360|         raise CorpusStoreError(f"admitted source CSV missing: {csv} — cache cannot be trusted")
  361| 
  362|     manifest = json.loads(mpath.read_text(encoding="utf-8"))
  363|     if manifest.get("manifest_version") != MANIFEST_VERSION:
  364|         raise CorpusStoreError(
  365|             f"corpus cache {ppath} has manifest_version {manifest.get('manifest_version')!r} != "
  366|             f"{MANIFEST_VERSION!r}: it holds SOURCE-clock timestamps; rebuild it with build().")
  367|     recorded = manifest.get("source", {})
  368|     current = _fingerprint(csv, with_hash=strict)
  369|     if recorded.get("size") != current["size"] or recorded.get("mtime_ns") != current["mtime_ns"]:
  370|         raise CorpusStoreError(
  371|             f"STALE: {csv} changed size/mtime since the cache was built — "
  372|             "run corpus_store.build() again before reading"
  373|         )
  374|     if strict and recorded.get("sha256") != current.get("sha256"):
  375|         raise CorpusStoreError(
  376|             f"STALE: {csv} content hash no longer matches the cache manifest "
  377|             f"(recorded {recorded.get('sha256')!r} != current {current.get('sha256')!r}) — "
  378|             "run corpus_store.build() again before reading"
  379|         )
  380| 
  381|     table = pq.read_table(ppath)
  382|     ts_col = table.column("timestamp").to_pylist()
  383|     o_col = table.column("open").to_pylist()
  384|     h_col = table.column("high").to_pylist()
  385|     l_col = table.column("low").to_pylist()
  386|     c_col = table.column("close").to_pylist()
  387|     v_col = table.column("volume").to_pylist()
  388|     n = len(ts_col)
  389| 
  390|     # `first_in_window` = index of the first bar with ts >= start (or 0 if start is None).
  391|     # `hi_window` = index one past the last bar with ts <= end (or n if end is None) — the
  392|     # boundary of the WINDOW ITSELF, before any tail extension. `lo`/`hi` then step OUTWARD
  393|     # from [first_in_window, hi_window) by warmup_bars/tail_bars for lead-in/tail buffers.
  394|     # `window_start_idx` (relative to `lo`) is exactly how many lead-in bars actually made
  395|     # it in, which is what a caller needs to know `warmup_complete` truthfully rather than
  396|     # assuming the full buffer was available.
  397|     first_in_window = 0 if start is None else next(
  398|         (i for i, t in enumerate(ts_col) if t >= start), n
  399|     )
  400|     hi_window = n if end is None else next((i for i, t in enumerate(ts_col) if t > end), n)
  401|     # The window itself must be non-empty regardless of how much lead-in/tail is available —
  402|     # checking `lo >= hi` (the outward-stepped bounds) would let an EMPTY window through
  403|     # silently whenever a tail buffer happens to reach past it. This checks the window's own
  404|     # boundary, not the buffered one.
  405|     if first_in_window >= hi_window:
  406|         raise CorpusStoreError(
  407|             f"requested window [{start}, {end}] yields zero bars in {instrument} {timeframe} "
  408|             f"(cache spans {ts_col[0] if n else None} .. {ts_col[-1] if n else None})"
  409|         )
  410|     lo = max(0, first_in_window - warmup_bars)
  411|     hi = min(n, hi_window + tail_bars)
  412|     window_start_idx = first_in_window - lo
  413| 
  414|     if start is not None and window_start_idx < warmup_bars and lo == 0:
  415|         logger.warning(
  416|             "[corpus_store] requested warmup_bars=%d but only %d bars available before "
  417|             "the window start (corpus boundary) — proceeding with the short lead-in, "
  418|             "never silently padding it",
  419|             warmup_bars, window_start_idx,
  420|         )
  421|     tail_available = hi - hi_window
  422|     if end is not None and tail_available < tail_bars and hi == n:
  423|         logger.warning(
  424|             "[corpus_store] requested tail_bars=%d but only %d bars available after "
  425|             "the window end (corpus boundary) — proceeding with the short tail, "
  426|             "never silently padding it",
  427|             tail_bars, tail_available,
  428|         )
  429| 
  430|     candles = []
  431|     in_window = []
  432|     for idx, i in enumerate(range(lo, hi)):
  433|         candles.append(Candle(
  434|             timestamp=ts_col[i], open=o_col[i], high=h_col[i], low=l_col[i],
  435|             close=c_col[i], volume=v_col[i], index=idx,
  436|         ))
  437|         ts = ts_col[i]
  438|         in_window.append((start is None or ts >= start) and (end is None or ts <= end))
  439| 
  440|     return CorpusRead(
  441|         candles=candles,
  442|         in_window=in_window,
  443|         window_start_idx=window_start_idx,
  444|         lead_in_bars=window_start_idx,
  445|         tail_bars=tail_available,
  446|         requested=(start, end),
  447|         resolved=(candles[0].timestamp if candles else None,
  448|                   candles[-1].timestamp if candles else None),
  449|         instrument=instrument.upper(),
  450|         timeframe=timeframe,
  451|         csv_path=str(csv),
  452|         csv_sha256=recorded.get("sha256", ""),
  453|         dataset_id=manifest.get("dataset_id"),
  454|         parquet_path=str(ppath),
  455|     )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- research.measurement.forward_walk:forward_walk_oco  src/research/measurement/forward_walk.py:241  `def forward_walk_oco(`  - Both-sided stop-entry straddle (OCO) walk — Program 9's non-directional consumer.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- data_ingestion.corpus_store:_default_csv_path  src/data_ingestion/corpus_store.py:135  `def _default_csv_path(instrument: str, timeframe: str) -> str:`
- data_ingestion.corpus_store:_parquet_path  src/data_ingestion/corpus_store.py:139  `def _parquet_path(csv_path: Path) -> Path:`
- data_ingestion.corpus_store:_manifest_path  src/data_ingestion/corpus_store.py:143  `def _manifest_path(csv_path: Path) -> Path:`
- data_ingestion.corpus_store:_fingerprint  src/data_ingestion/corpus_store.py:158  `def _fingerprint(path: Path, *, with_hash: bool) -> dict:`
TRIVIAL (omitted, <= 4 lines): get_hypothesis

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.detect[13], ?.search[4], ?.stream[2], cls, config_layer.crt_engine_v2.Candle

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

