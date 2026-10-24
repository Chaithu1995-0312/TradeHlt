EPIC-86 TIER D batch 95 (wave D3): 12 flows, ~777 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0659 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0659 (tier D) - root tools.feature_audit.resolver_ttl_data:StrictTTLResolver._check_expired
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrictTTLResolver._check_expired -> run [i] -> planted [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.resolver_ttl_data:StrictTTLResolver._check_expired  (tools/feature_audit/resolver_ttl_data.py:38-51)
   38|     def _check_expired(self, timestamp=None):
   39|         thresholds = self._config.get("thresholds", {})
   40|         max_candles = thresholds["max_expansion_age_candles"]
   41|         max_hours = thresholds["max_expansion_age_hours"]
   42|         if max_candles > 0:
   43|             if self._memory.candle_index - self._memory.expansion_entry_index > max_candles:
   44|                 return True
   45|         if max_hours > 0 and timestamp is not None and self._memory.expansion_entry_ts is not None:
   46|             try:
   47|                 if (timestamp - self._memory.expansion_entry_ts).total_seconds() / 3600 > max_hours:
   48|                     return True
   49|             except (TypeError, AttributeError):
   50|                 pass
   51|         return False

### tools.feature_audit.resolver_ttl_data:run  (tools/feature_audit/resolver_ttl_data.py:54-72)
   54| def run(cls, enr):
   55|     """Resolve every row of a FeaturePipeline frame with resolver class `cls`."""
   56|     names = [n for n in CANONICAL_FEATURES if n in enr.columns]
   57|     flags = ["retest_flag", "displacement_flag"]
   58|     cols = names + [f for f in flags if f in enr.columns]
   59|     vals = np.nan_to_num(enr[cols].to_numpy(float), nan=0.0)
   60|     tss = list(pd.to_datetime(enr["timestamp"]))
   61|     res = cls(instrument="XAUUSD")
   62|     thr = res._config.get("thresholds", {})
   63|     ob, os_ = float(thr.get("rsi_overbought", 70.0)), float(thr.get("rsi_oversold", 30.0))
   64|     out = []
   65|     for i in range(len(enr)):
   66|         fv = dict(zip(cols, vals[i].tolist()))
   67|         for f in flags:
   68|             fv.setdefault(f, 0.0)
   69|         rsi = fv.get("rsi_14", 50.0)
   70|         fv["rsi_state"] = 1.0 if rsi > ob else (-1.0 if rsi < os_ else 0.0)
   71|         out.append(res.resolve(fv, timestamp=tss[i]))
   72|     return out, thr

### tools.feature_audit.resolver_ttl_data:planted  (tools/feature_audit/resolver_ttl_data.py:93-99)
   93| def planted(cls, k):
   94|     class P(cls):
   95|         def __init__(self, *a, **kw):
   96|             super().__init__(*a, **kw)
   97|             self._config["thresholds"]["max_expansion_age_candles"] = k
   98|             self._config["thresholds"]["max_expansion_age_hours"] = 0
   99|     return P

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], cls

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


============================== PACKET D-0660 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0660 (tier D) - root tools.feature_audit.session_data:classify_dst
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_dst -> inw -> majority [i] -> classify -> feat [i] -> refs
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.session_data:classify_dst  (tools/feature_audit/session_data.py:49-57)
   49| def classify_dst(t):
   50|     tz = pd.Timestamp(t).tz_localize("UTC")
   51|     lon = tz.tz_convert("Europe/London").hour; nyc = tz.tz_convert("America/New_York").hour
   52|     lo, nyy, asia = 8 <= lon < 17, 8 <= nyc < 17, inw(tz.hour, WINS["ASIA"])
   53|     if lo and nyy: return OVERLAP
   54|     if nyy: return NEWYORK
   55|     if lo: return LONDON
   56|     if asia: return ASIA
   57|     return CLOSED

### tools.feature_audit.session_data:classify  (tools/feature_audit/session_data.py:34-40)
   34| def classify(hh):
   35|     lo, ny, asia = inw(hh, WINS["LONDON"]), inw(hh, WINS["NEWYORK"]), inw(hh, WINS["ASIA"])
   36|     if lo and ny: return OVERLAP
   37|     if ny: return NEWYORK
   38|     if lo: return LONDON
   39|     if asia: return ASIA
   40|     return CLOSED

### tools.feature_audit.session_data:feat  (tools/feature_audit/session_data.py:75-81)
   75| def feat(col, fm, plain, registered, mine_full, pipe_full, branches):
   76|     bad = np.where(mine_full != pipe_full)[0]
   77|     return {"group": "session", "fm": fm, "plain": plain, "registered": registered,
   78|             "trunk": {"bars": NE, "mismatch_count": int(len(bad)), "mismatch_first": [{"ts": str(ts_utc.iloc[i]), "mine": float(mine_full[i]), "pipe": float(pipe_full[i])} for i in bad[:25]],
   79|                       "max_abs_diff": float(np.abs(mine_full - pipe_full).max())},
   80|             "window_pipe": [float(x) for x in pipe_full[WIN]], "window_mine": [float(x) for x in mine_full[WIN]],
   81|             "refs": refs(col), "branches": branches}
TRIVIAL (omitted, <= 4 lines): inw, majority, refs

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0661 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0661 (tier D) - root tools.feature_audit.smc_data:last_idx
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): last_idx -> breaker [i] -> mitigation [i] -> eq_cluster [i] -> walk [i] -> refs [i] -> add [i]
- Called from: tools.feature_audit.smc_data:run_all

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.smc_data:last_idx  (tools/feature_audit/smc_data.py:39-44)
   39| def last_idx(piv):
   40|     out = np.full(n, -1); cur = -1
   41|     for x in range(n):
   42|         if piv[x]: cur = x
   43|         out[x] = cur
   44|     return out

### tools.feature_audit.smc_data:breaker  (tools/feature_audit/smc_data.py:83-93)
   83| def breaker(s, i, ev):
   84|     for p, bull in reversed(ev):
   85|         j = origin(s, p, bull)
   86|         if j is None: continue
   87|         q = None
   88|         for t in range(j + 1, i + 1):
   89|             if bull and c[t] < l[j]: q = t; break
   90|             if (not bull) and c[t] > h[j]: q = t; break
   91|         if q is None: continue
   92|         if not overlaps(l[j], h[j], q + 1, i): return (l[j], h[j], not bull)
   93|     return None

### tools.feature_audit.smc_data:mitigation  (tools/feature_audit/smc_data.py:95-103)
   95| def mitigation(s, i, ev):
   96|     for p, bull in reversed(ev):
   97|         j = origin(s, p, bull)
   98|         if j is None: continue
   99|         if not overlaps(l[j], h[j], p + 1, i): continue
  100|         bh, bl = max(o[j], c[j]), min(o[j], c[j])
  101|         if bh <= bl: continue
  102|         if not overlaps(bl, bh, p + 1, i): return (bl, bh, bull)
  103|     return None

### tools.feature_audit.smc_data:eq_cluster  (tools/feature_audit/smc_data.py:118-129)
  118| def eq_cluster(s, i, kind):
  119|     piv, x = (ph, h) if kind == "high" else (pl, l)
  120|     sw = []
  121|     for j in range(i - K, s + K - 1, -1):
  122|         if piv[j]: sw.append(x[j])
  123|         if len(sw) >= EQ_MAX: break
  124|     a = atr_i[i]
  125|     if a <= 0 or len(sw) < 2: return None
  126|     band = EQ_TOL * a
  127|     for u, pu in enumerate(sw):
  128|         if any(abs(pu - q) <= band for q in sw[u + 1:]): return pu
  129|     return None

### tools.feature_audit.smc_data:walk  (tools/feature_audit/smc_data.py:184-189)
  184| def walk(x):
  185|     if isinstance(x, dict):
  186|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-"): REG.setdefault(x["id"], x.get("formula"))
  187|         for v in x.values(): walk(v)
  188|     elif isinstance(x, list):
  189|         for v in x: walk(v)
STUBS (callees outside this flow - signature + first docstring line only)
- tools.feature_audit.smc_data:origin  tools/feature_audit/smc_data.py:70  `def origin(s, p, bullish):`
- tools.feature_audit.smc_data:overlaps  tools/feature_audit/smc_data.py:50  `def overlaps(lo_z, hi_z, a, b):`  - Any bar in [a, b] (inclusive) trading into [lo_z, hi_z].
TRIVIAL (omitted, <= 4 lines): refs, add

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0662 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0662 (tier D) - root tools.feature_audit.smc_data:run_all
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_all -> break_events -> order_block -> origin -> overlaps -> zone_dist -> tanh_dist -> fvg
- Called from: tools.feature_audit.smc_data:breaker, tools.feature_audit.smc_data:mitigation

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.smc_data:run_all  (tools/feature_audit/smc_data.py:150-169)
  150| def run_all(window, first_only=False, full_fill=False, only=None):
  151|     out = {k_: np.zeros(n) for k_ in ("ob_d", "ob_p", "fvg_d", "fvg_p", "brk_d", "brk_p", "mit_d", "mit_p", "eqh_d", "eqh_p", "eql_d", "eql_p")}
  152|     for i in range(n):
  153|         s = max(0, i - window + 1)
  154|         if only is None or "ob" in only or "brk" in only or "mit" in only:
  155|             ev = break_events(s, i, first_only)
  156|         if only is None or "ob" in only:
  157|             z = order_block(s, i, ev); out["ob_p"][i] = z is not None; out["ob_d"][i] = zone_dist(z, i)
  158|         if only is None or "fvg" in only:
  159|             z = fvg(s, i, full_fill); out["fvg_p"][i] = z is not None; out["fvg_d"][i] = zone_dist(z, i)
  160|         if only is None or "brk" in only:
  161|             z = breaker(s, i, ev); out["brk_p"][i] = z is not None; out["brk_d"][i] = zone_dist(z, i)
  162|         if only is None or "mit" in only:
  163|             z = mitigation(s, i, ev); out["mit_p"][i] = z is not None; out["mit_d"][i] = zone_dist(z, i)
  164|         if only is None or "eq" in only:
  165|             eh, el = eq_cluster(s, i, "high"), eq_cluster(s, i, "low")
  166|             out["eqh_p"][i] = eh is not None; out["eql_p"][i] = el is not None
  167|             out["eqh_d"][i] = 0.0 if eh is None else tanh_dist(c[i], eh, atr_i[i], -1)
  168|             out["eql_d"][i] = 0.0 if el is None else tanh_dist(c[i], el, atr_i[i], 1)
  169|     return out

### tools.feature_audit.smc_data:break_events  (tools/feature_audit/smc_data.py:55-68)
   55| def break_events(s, i, first_only=False):
   56|     ev = []
   57|     for p in range(s + 2 * K + 1, i + 1):
   58|         x = p - 1 - K
   59|         hp, lp = LPH[x], LPL[x]
   60|         if hp >= s + K and c[p] > h[hp]: ev.append((p, True))
   61|         elif lp >= s + K and c[p] < l[lp]: ev.append((p, False))
   62|     if first_only:                      # keep only the first bar of each run of same-direction breaks
   63|         keep, prev = [], None
   64|         for p, b in ev:
   65|             if not (prev and prev[0] == p - 1 and prev[1] == b): keep.append((p, b))
   66|             prev = (p, b)
   67|         ev = keep
   68|     return ev

### tools.feature_audit.smc_data:order_block  (tools/feature_audit/smc_data.py:76-81)
   76| def order_block(s, i, ev):
   77|     for p, bull in reversed(ev):
   78|         j = origin(s, p, bull)
   79|         if j is None: continue
   80|         if not overlaps(l[j], h[j], p + 1, i): return (l[j], h[j], bull)
   81|     return None

### tools.feature_audit.smc_data:fvg  (tools/feature_audit/smc_data.py:105-116)
  105| def fvg(s, i, full_fill=False):
  106|     for m in range(i - 1, s, -1):                    # most recent middle candle first
  107|         if h[m - 1] < l[m + 1]: lo_z, hi_z, bull = h[m - 1], l[m + 1], True
  108|         elif l[m - 1] > h[m + 1]: lo_z, hi_z, bull = h[m + 1], l[m - 1], False
  109|         else: continue
  110|         a, b = m + 2, i
  111|         if full_fill:
  112|             filled = a <= b and (np.any(l[a:b + 1] <= lo_z) if bull else np.any(h[a:b + 1] >= hi_z))
  113|         else:
  114|             filled = overlaps(lo_z, hi_z, a, b)
  115|         if not filled: return (lo_z, hi_z, bull)
  116|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- tools.feature_audit.smc_data:breaker  tools/feature_audit/smc_data.py:83  `def breaker(s, i, ev):`
- tools.feature_audit.smc_data:mitigation  tools/feature_audit/smc_data.py:95  `def mitigation(s, i, ev):`
- tools.feature_audit.smc_data:eq_cluster  tools/feature_audit/smc_data.py:118  `def eq_cluster(s, i, kind):`
TRIVIAL (omitted, <= 4 lines): origin, overlaps, zone_dist, tanh_dist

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


============================== PACKET D-0663 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0663 (tier D) - root tools.feature_audit.structure_data:pivots
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.feature_audit] (authority: SPEC: no repo authority card; F-107, F-112, F-117 for feature names)
  - Reads canonical feature names as declared by the active schema (renames at v6.0: trend_strength_z, candles_since_sweep; F-107). The H4 trunk-vs-branch comparison uses the declared clock identity (F-120).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): pivots -> publish [i] -> lifecycle [i] -> sequence_states [i] -> walk [i] -> refs [i] -> add [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.feature_audit.structure_data:sequence_states  (tools/feature_audit/structure_data.py:34-46)
   34| def sequence_states(sh, sl, last_h, last_l):
   35|     """Registered FM-121..123 text: on a confirmation bar compare the new last-swing price with the
   36|     same series one bar earlier (strict); state persists; 0 until two swings of that side."""
   37|     hl = np.zeros(n, int); lh = np.zeros(n, int); sw = np.zeros(n, int)
   38|     s_hh = s_hl = s_lh = s_ll = False; hk = lk = False
   39|     for i in range(1, n):
   40|         if sl[i] == 1 and np.isfinite(last_l[i]) and np.isfinite(last_l[i - 1]):
   41|             s_hl, s_ll, lk = last_l[i] > last_l[i - 1], last_l[i] < last_l[i - 1], True
   42|         if sh[i] == 1 and np.isfinite(last_h[i]) and np.isfinite(last_h[i - 1]):
   43|             s_hh, s_lh, hk = last_h[i] > last_h[i - 1], last_h[i] < last_h[i - 1], True
   44|         hl[i] = int(lk and s_hl); lh[i] = int(hk and s_lh)
   45|         if hk and lk and not (s_hh and hl[i]) and not (lh[i] and s_ll): sw[i] = 1
   46|     return hl, lh, sw, (lambda: None)

### tools.feature_audit.structure_data:walk  (tools/feature_audit/structure_data.py:78-83)
   78| def walk(x):
   79|     if isinstance(x, dict):
   80|         if isinstance(x.get("id"), str) and x["id"].startswith("FM-"): REG.setdefault(x["id"], x.get("formula"))
   81|         for v in x.values(): walk(v)
   82|     elif isinstance(x, list):
   83|         for v in x: walk(v)
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.integration.select_window:EngineTrade.lifecycle  src/semantics/integration/select_window.py:45  `def lifecycle(self) -> set:`
TRIVIAL (omitted, <= 4 lines): pivots, publish, lifecycle, refs, add

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0664 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0664 (tier D) - root tools.h4_long_holdout.build_data:walk
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): walk -> book [i] -> fmt -> ist
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.h4_long_holdout.build_data:walk  (tools/h4_long_holdout/build_data.py:26-47)
   26| def walk(m, c, mult, N):
   27|     """replica.walk with the fill, funding nights and exit kind kept."""
   28|     d, E, SL, D = 1, c["E"], c["SL"], c["D"]
   29|     TP = E + mult * D + H.SLIP + H.COMM
   30|     O, Hh, L, T = m["open"].to_numpy(), m["high"].to_numpy(), m["low"].to_numpy(), m["timestamp"]
   31|     nights = 0; last_day = T.iloc[c["j"]].normalize()
   32|     for k in range(c["j"], N):
   33|         day = T.iloc[k].normalize()
   34|         if day > last_day:
   35|             for dd in pd.date_range(last_day + pd.Timedelta(days=1), day):
   36|                 nights += 3 if dd.dayofweek == 3 else 1
   37|             last_day = day
   38|         carry = H.CARRY[1] * nights
   39|         if L[k] <= SL:
   40|             gap = k > c["j"] and O[k] <= SL
   41|             fill = (O[k] if gap else SL) - H.SLIP
   42|             return dict(kind="Stop (gap at open)" if gap else "Stop", exit=T.iloc[k], fill=fill, nights=nights, TP=TP,
   43|                         r=((fill - E) - H.COMM + carry) / D, carry=carry)
   44|         if Hh[k] >= TP:
   45|             fill = TP - H.SLIP
   46|             return dict(kind="Target", exit=T.iloc[k], fill=fill, nights=nights, TP=TP, r=((fill - E) - H.COMM + carry) / D, carry=carry)
   47|     return dict(kind="Open at file end", exit=None, fill=None, nights=nights, TP=TP, r=None, carry=None)

### tools.h4_long_holdout.build_data:book  (tools/h4_long_holdout/build_data.py:66-107)
   66| def book(pool, acct):
   67|     cap0 = ACCOUNTS[acct]["capital"]; budget = ACCOUNTS[acct]["budget"]
   68|     busy = None; cap = cap0; trades = []; skipped = []; open_pos = None
   69|     for c in sorted(pool, key=lambda c: c["entry_at"]):
   70|         if busy is not None and c["entry_at"] <= busy:
   71|             skipped.append(dict(signal=fmt(c["signal"]), reason="position already open")); continue
   72|         lots = min(math.floor(budget / (c["D"] * 8400) / 0.01 + 1e-9) * 0.01, 10)
   73|         if lots < 0.01:
   74|             skipped.append(dict(signal=fmt(c["signal"]), reason="below 0.01 lot")); continue
   75|         base = dict(id=f"{acct}-{len(trades) + 1:02d}", signal=fmt(c["signal"]), signal_ist=fmt(ist(c["signal"])),
   76|                     entry_at=fmt(c["entry_at"]), entry_ist=fmt(ist(c["entry_at"])), entry=round(c["E"], 2), stop=round(c["SL"], 2),
   77|                     target=round(c["TP"], 2), risk_usd=round(c["R"], 2), body_ratio=round(c["body_ratio"], 3), atr=round(c["atr"], 2),
   78|                     signal_ohlc=c["sig_ohlc"], lots=round(lots, 2))
   79|         if c["r"] is None:
   80|             open_pos = dict(base, kind=c["kind"]); break
   81|         inr = c["r"] * c["D"] * lots * 8400; cap += inr
   82|         trades.append(dict(base, kind=c["kind"], exit_at=fmt(c["exit"]), exit_ist=fmt(ist(c["exit"])), exit_fill=round(c["fill"], 2),
   83|                            hold_h=round((c["exit"] - c["entry_at"]).total_seconds() / 3600, 2), nights=c["nights"],
   84|                            funding_inr=round(c["carry"] * lots * 100 * 84, 2), r=round(c["r"], 3), inr=round(inr, 2), equity=round(cap, 2)))
   85|         busy = c["exit"]
   86|     # per day: every trading day of the M15 file inside the spans, plus any exit day after a span
   87|     days = sorted(set(ts[(ts >= SPANS[0][0]) & (ts < SPANS[0][1]) | (ts >= SPANS[1][0])].dt.strftime("%Y-%m-%d"))
   88|                   | {t["exit_at"][:10] for t in trades})
   89|     eq = cap0; peak = cap0; rows = []
   90|     for d in days:
   91|         opened = [t["id"] for t in trades if t["entry_at"][:10] == d] + ([open_pos["id"]] if open_pos and open_pos["entry_at"][:10] == d else [])
   92|         closed = [t for t in trades if t["exit_at"][:10] == d]
   93|         pnl = sum(t["inr"] for t in closed); eq += pnl; peak = max(peak, eq)
   94|         holding = any(t["entry_at"][:10] <= d <= t["exit_at"][:10] for t in trades) or bool(open_pos and open_pos["entry_at"][:10] <= d)
   95|         span = "1" if d < "2026-07-06" else ("2" if d >= "2026-08-08" else "between")
   96|         rows.append(dict(date=d, weekday=pd.Timestamp(d).strftime("%a"), span=span, opened=opened, closed=[t["id"] for t in closed],
   97|                          wins=sum(t["inr"] > 0 for t in closed), losses=sum(t["inr"] <= 0 for t in closed), pnl=round(pnl, 2),
   98|                          equity=round(eq, 2), drawdown=round((peak - eq) / peak, 4), in_position=holding))
   99|     v = np.array([t["inr"] for t in trades]); r = np.array([t["r"] for t in trades])
  100|     peak = cap0; dd = 0
  101|     for t in trades: peak = max(peak, t["equity"]); dd = max(dd, (peak - t["equity"]) / peak)
  102|     return dict(capital=cap0, budget=budget, trades=trades, open=open_pos, skipped=skipped, days=rows,
  103|                 summary=dict(trades=len(trades), wins=int((v > 0).sum()), net=round(float(v.sum()), 2), mean_r=round(float(r.mean()), 3),
  104|                              max_dd=round(dd, 4), end=round(cap0 + float(v.sum()), 2), best=round(float(v.max()), 2), worst=round(float(v.min()), 2),
  105|                              funding=round(sum(t["funding_inr"] for t in trades), 2),
  106|                              days_traded=sum(1 for d in rows if d["closed"]), green_days=sum(1 for d in rows if d["pnl"] > 0),
  107|                              red_days=sum(1 for d in rows if d["pnl"] < 0)))
TRIVIAL (omitted, <= 4 lines): fmt, ist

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


============================== PACKET D-0665 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0665 (tier D) - root tools.h4_long_holdout.range_study:bins_for
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): bins_for -> assign [i] -> best_range [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.h4_long_holdout.range_study:best_range  (tools/h4_long_holdout/range_study.py:48-56)
   48| def best_range(b_idx, r, nb):
   49|     best = None
   50|     for w in (1, 2, 3):
   51|         for s in range(nb - w + 1):
   52|             mask = (b_idx >= s) & (b_idx < s + w)
   53|             if mask.mean() < 0.20: continue
   54|             v = r[mask].mean()
   55|             if best is None or v > best[0]: best = (v, s, w, mask)
   56|     return best
TRIVIAL (omitted, <= 4 lines): bins_for, assign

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


============================== PACKET D-0666 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0666 (tier D) - root tools.h4_long_holdout.render:account_panel
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): account_panel -> inr -> cls -> equity_svg -> regime_section [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.h4_long_holdout.render:account_panel  (tools/h4_long_holdout/render.py:53-97)
   53| def account_panel(acct, a, ctrl):
   54|     s = a["summary"]; cap = a["capital"]
   55|     tiles = [("Net result", inr(s["net"]), cls(s["net"]), f'{s["net"]/cap:+.1%} of {inr(cap, False)}'),
   56|              ("Trades", f'{s["trades"]}', "", f'{s["wins"]} won · {s["trades"]-s["wins"]} lost ({s["wins"]/s["trades"]:.0%})'),
   57|              ("Average trade", f'{s["mean_r"]:+.2f} R', cls(s["mean_r"]), f'risk {inr(a["budget"], False)} per trade'),
   58|              ("Worst drop", f'{s["max_dd"]:.1%}', "neg", "from the highest closing equity"),
   59|              ("Trading days", f'{s["green_days"]} up · {s["red_days"]} down', "", f'{s["days_traded"]} days with a closed trade'),
   60|              ("Funding paid", inr(s["funding"]), cls(s["funding"]), "overnight swap on longs")]
   61|     tiles_html = "".join(f'<div class="tile"><span class="lab">{esc(t)}</span><b class="{c}">{esc(v)}</b><span class="sub">{esc(sub)}</span></div>' for t, v, c, sub in tiles)
   62|     comp = (f'<p class="note">Comparison, long on every H4 candle with the same entry, stop and target: {ctrl["trades"]} trades, '
   63|             f'<span class="{cls(ctrl["net"])}">{inr(ctrl["net"])}</span>, worst drop {ctrl["max_dd"]:.1%}.</p>')
   64|     rows = []
   65|     for d in a["days"]:
   66|         active = bool(d["opened"] or d["closed"])
   67|         link = lambda ids: " ".join(f'<a href="#{i.lower()}">{i}</a>' for i in ids) or '<span class="mut">–</span>'
   68|         wl = f'{d["wins"]}W {d["losses"]}L' if d["closed"] else '<span class="mut">–</span>'
   69|         pnl = f'<span class="{cls(d["pnl"])}">{inr(d["pnl"])}</span>' if d["closed"] else '<span class="mut">–</span>'
   70|         pos = '<span class="chip on">holding</span>' if d["in_position"] else '<span class="chip">flat</span>'
   71|         rows.append(f'<tr class="{"act" if active else "quiet"}"><td class="mono">{d["date"]}</td><td>{d["weekday"]}</td><td>{pos}</td>'
   72|                     f'<td class="mono">{link(d["opened"])}</td><td class="mono">{link(d["closed"])}</td><td>{wl}</td><td class="num">{pnl}</td>'
   73|                     f'<td class="num">{inr(d["equity"], False)}</td><td class="num {"neg" if d["drawdown"] > 0 else "mut"}">{d["drawdown"]:.1%}</td></tr>')
   74|     trows = []
   75|     for t in a["trades"]:
   76|         trows.append(f'<tr id="{t["id"].lower()}"><td class="mono b">{t["id"]}</td>'
   77|                      f'<td class="mono">{t["signal"]}<span class="ist">{t["signal_ist"]} IST</span></td>'
   78|                      f'<td class="mono">{t["entry_at"]}<span class="ist">{t["entry_ist"]} IST</span></td>'
   79|                      f'<td class="num">{t["entry"]:,.2f}</td><td class="num">{t["stop"]:,.2f}</td><td class="num">{t["target"]:,.2f}</td><td class="num">{t["lots"]:.2f}</td>'
   80|                      f'<td class="mono">{t["exit_at"]}<span class="ist">{t["exit_ist"]} IST</span></td>'
   81|                      f'<td><span class="chip {"win" if t["kind"]=="Target" else "loss"}">{esc(t["kind"])}</span></td><td class="num">{t["exit_fill"]:,.2f}</td>'
   82|                      f'<td class="num">{t["hold_h"]:.1f} h</td><td class="num">{t["nights"]}</td><td class="num {cls(t["funding_inr"])}">{inr(t["funding_inr"])}</td>'
   83|                      f'<td class="num {cls(t["r"])}">{t["r"]:+.2f}</td><td class="num {cls(t["inr"])}">{inr(t["inr"])}</td><td class="num">{inr(t["equity"], False)}</td></tr>')
   84|     op = a["open"]
   85|     open_html = (f'<p class="note">Still open when the data ends (2026-10-06 19:45 broker): <b>{op["id"]}</b>, entered {op["entry_at"]} broker '
   86|                  f'({op["entry_ist"]} IST) at {op["entry"]:,.2f}, stop {op["stop"]:,.2f}, target {op["target"]:,.2f}, {op["lots"]:.2f} lots. '
   87|                  f'Not counted in the cash above.</p>') if op else ""
   88|     sk = a["skipped"]; busy = sum(x["reason"] == "position already open" for x in sk); minlot = len(sk) - busy
   89|     skip_html = f'<p class="note">Signals not taken: {busy} because a trade was already open, {minlot} because the position would be below 0.01 lot.</p>'
   90|     return (f'<section class="acct" id="acct-{acct.lower()}" data-acct="{acct}">'
   91|             f'<div class="tiles">{tiles_html}</div>{comp}'
   92|             f'<figure class="chart"><figcaption>Closing equity by day · dots mark days a trade closed (green up, red down)</figcaption>{equity_svg(acct, a)}</figure>'
   93|             f'<h2>Day by day</h2><p class="note">Every trading day in the two test windows, plus any day a trade closed after a window ended. Day P&amp;L is booked when a trade closes.</p>'
   94|             f'<div class="tw"><table class="days"><thead><tr><th>Date (broker)</th><th>Day</th><th>Position</th><th>Opened</th><th>Closed</th><th>W / L</th><th class="num">Day P&amp;L</th><th class="num">Equity</th><th class="num">Drawdown</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
   95|             f'<h2>Every trade</h2><p class="note">Times are the MT5 broker clock, with India time under each. Prices in USD per ounce.</p>'
   96|             f'<div class="tw"><table class="trades"><thead><tr><th>ID</th><th>Signal candle</th><th>Entry</th><th class="num">Entry</th><th class="num">Stop</th><th class="num">Target</th><th class="num">Lots</th><th>Exit</th><th>Result</th><th class="num">Exit fill</th><th class="num">Held</th><th class="num">Nights</th><th class="num">Funding</th><th class="num">R</th><th class="num">P&amp;L</th><th class="num">Equity</th></tr></thead><tbody>{"".join(trows)}</tbody></table></div>'
   97|             f'{open_html}{skip_html}</section>')

### tools.h4_long_holdout.render:inr  (tools/h4_long_holdout/render.py:9-21)
    9| def inr(v, sign=True):
   10|     s = f"{abs(v):,.0f}"
   11|     # Indian digit grouping
   12|     n = f"{abs(round(v)):d}"
   13|     if len(n) > 3:
   14|         head, tail = n[:-3], n[-3:]
   15|         parts = []
   16|         while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
   17|         if head: parts.insert(0, head)
   18|         s = ",".join(parts) + "," + tail
   19|     else:
   20|         s = n
   21|     return ("−" if v < 0 else ("+" if sign and v > 0 else "")) + "₹" + s

### tools.h4_long_holdout.render:equity_svg  (tools/h4_long_holdout/render.py:25-51)
   25| def equity_svg(acct, a):
   26|     days = a["days"]; cap = a["capital"]
   27|     vals = [cap] + [d["equity"] for d in days]
   28|     W, Hh, L, R, T, B = 720, 220, 64, 12, 14, 30
   29|     lo, hi = min(vals), max(vals); pad = (hi - lo) * 0.08 or cap * 0.02; lo -= pad; hi += pad
   30|     x = lambda i: L + (W - L - R) * i / (len(vals) - 1)
   31|     y = lambda v: T + (Hh - T - B) * (hi - v) / (hi - lo)
   32|     # ticks: 5 round levels
   33|     step = (hi - lo) / 4; out = []
   34|     for k in range(5):
   35|         v = lo + step * k
   36|         out.append(f'<line x1="{L}" x2="{W-R}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/><text x="{L-6}" y="{y(v)+4:.1f}" text-anchor="end" class="tick">{esc(inr(v, False))}</text>')
   37|     out.append(f'<line x1="{L}" x2="{W-R}" y1="{y(cap):.1f}" y2="{y(cap):.1f}" class="base"/>')
   38|     # span gap marker
   39|     for i, d in enumerate(days, start=1):
   40|         if d["span"] == "2" and days[i - 2]["span"] != "2":
   41|             out.append(f'<line x1="{x(i)-0.5:.1f}" x2="{x(i)-0.5:.1f}" y1="{T}" y2="{Hh-B}" class="split"/><text x="{x(i)+4:.1f}" y="{T+10}" class="tick">Aug 8</text>')
   42|     pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals))
   43|     area = f"{x(0):.1f},{y(cap):.1f} " + pts + f" {x(len(vals)-1):.1f},{y(cap):.1f}"
   44|     out.append(f'<polygon points="{area}" class="area"/><polyline points="{pts}" class="line"/>')
   45|     for i, d in enumerate(days, start=1):
   46|         if d["closed"]:
   47|             out.append(f'<circle cx="{x(i):.1f}" cy="{y(d["equity"]):.1f}" r="2.6" class="{cls(d["pnl"])}dot"><title>{d["date"]}: {inr(d["pnl"])} → {inr(d["equity"], False)}</title></circle>')
   48|     end = vals[-1]
   49|     out.append(f'<circle cx="{x(len(vals)-1):.1f}" cy="{y(end):.1f}" r="4" class="enddot"/>')
   50|     out.append(f'<text x="{L}" y="{Hh-8}" class="tick">{days[0]["date"]}</text><text x="{W-R}" y="{Hh-8}" text-anchor="end" class="tick">{days[-1]["date"]}</text>')
   51|     return f'<svg viewBox="0 0 {W} {Hh}" role="img" aria-label="Account {acct} closing equity by day">{"".join(out)}</svg>'

### tools.h4_long_holdout.render:regime_section  (tools/h4_long_holdout/render.py:102-119)
  102| def regime_section():
  103|     acct_by_span = {}
  104|     for t in A["trades"]:
  105|         k = "1" if t["entry_at"] < "2026-07-06" else "2"
  106|         acct_by_span.setdefault(k, []).append(t["inr"])
  107|     res = {"1": acct_by_span.get("1", []), "2": acct_by_span.get("2", [])}
  108|     cards = []
  109|     for r in WR["regimes"]:
  110|         k = "1" if "window 1" in r["window"] else ("2" if "window 2" in r["window"] else None)
  111|         a_line = (f'<p class="res">Account A here: {len(res[k])} trades, <span class="{cls(sum(res[k]))}">{inr(sum(res[k]))}</span></p>' if k else
  112|                   '<p class="res">Not tested: the rule was built on this stretch.</p>')
  113|         cards.append(f'<article class="reg"><span class="lab">{esc(r["window"])}</span><h3>{esc(r["label"])}</h3>'
  114|                      f'<dl class="facts"><dt>Websites say</dt><dd>{esc(r["web"])}</dd><dt>MT5 file shows</dt><dd>{esc(r["mt5"])}</dd>'
  115|                      f'<dt>Agree?</dt><dd>{esc(r["agrees"])}</dd></dl>{a_line}</article>')
  116|     src = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener" target="_blank">{esc(s["name"])}</a></li>' for s in WR["sources"])
  117|     return (f'<section class="regime"><h2>Market regime: web check</h2><p class="note">Gold\'s backdrop in each window, from public web pages scraped on {WR["scraped_on"]}, '
  118|             f'set beside the MT5 data this test used. {esc(WR["note"])}</p><div class="regs">{"".join(cards)}</div>'
  119|             f'<details><summary>Sources</summary><ul class="src">{src}</ul></details></section>')
TRIVIAL (omitted, <= 4 lines): cls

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


============================== PACKET D-0667 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0667 (tier D) - root tools.h4_long_holdout.replica:load
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load -> parents [i] -> candidates [i] -> walk [i] -> mfe [i] -> book [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.h4_long_holdout.replica:parents  (tools/h4_long_holdout/replica.py:29-51)
   29| def parents(m):
   30|     b4 = m["timestamp"].dt.floor("4h")
   31|     g = m.groupby(b4)
   32|     h4 = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
   33|                        "close": g["close"].last(), "n": g.size()})
   34|     h4 = h4[h4["n"] == 16]
   35|     if TF == "H4":
   36|         pc = h4["close"].shift(1)
   37|         tr = np.maximum(h4["high"] - h4["low"], np.maximum((h4["high"] - pc).abs(), (h4["low"] - pc).abs()))
   38|         h4["atr"] = tr.rolling(14).mean()
   39|         return h4
   40|     rows = []
   41|     for t in h4.index:
   42|         if t.hour not in (0, 8, 16): continue
   43|         t2 = t + pd.Timedelta(hours=4)
   44|         if t2 not in h4.index: continue
   45|         a, b = h4.loc[t], h4.loc[t2]
   46|         rows.append(dict(t=t, open=a.open, high=max(a.high, b.high), low=min(a.low, b.low), close=b.close))
   47|     h8 = pd.DataFrame(rows).set_index("t")
   48|     pc = h8["close"].shift(1)
   49|     tr = np.maximum(h8["high"] - h8["low"], np.maximum((h8["high"] - pc).abs(), (h8["low"] - pc).abs()))
   50|     h8["atr"] = tr.rolling(14).mean()          # trailing complete parents incl. this one (TR of 14 parents, 15 needed)
   51|     return h8

### tools.h4_long_holdout.replica:candidates  (tools/h4_long_holdout/replica.py:53-81)
   53| def candidates(m, h8, score_from=None, score_to=None):
   54|     ts = m["timestamp"]; idx = pd.Series(np.arange(len(m)), index=ts)
   55|     out = []
   56|     for t, p in h8.iterrows():
   57|         if np.isnan(p.atr): continue
   58|         if score_from is not None and t < score_from: continue
   59|         if score_to is not None and t >= score_to: continue
   60|         close_at = t + pd.Timedelta(hours=8 if TF == "H8" else 4)
   61|         j = ts.searchsorted(close_at)
   62|         if j >= len(m) or ts.iloc[j] > close_at + pd.Timedelta(minutes=120): continue
   63|         rng = p.high - p.low
   64|         if rng <= 0: continue
   65|         body = abs(p.close - p.open); lw = min(p.open, p.close) - p.low
   66|         sides = []
   67|         if TF == "H8":
   68|             if lw / rng >= 0.2: sides.append(1)
   69|             if body / rng <= 0.33: sides.append(-1)
   70|         else:   # H4 frozen cuts: LONG body_ratio >= 0.66; SHORT body_strength = clip(body/ATR, 0, 3) <= 0.5
   71|             if body / rng >= 0.66: sides.append(1)
   72|             if min(max(body / p.atr, 0.0), 3.0) <= 0.5: sides.append(-1)
   73|         for d in sides:
   74|             o = m["open"].iloc[j]
   75|             E = o + SPREAD + SLIP if d == 1 else o - SLIP
   76|             SL = p.low - 0.2 * p.atr if d == 1 else p.high + 0.2 * p.atr + SPREAD
   77|             R = d * (E - SL)
   78|             if R <= 0: continue
   79|             out.append(dict(signal=t, entry_at=ts.iloc[j], j=int(j), d=d, E=E, SL=SL, R=R, D=R + SLIP + COMM,
   80|                             conflict=len(sides) > 1))
   81|     return out

### tools.h4_long_holdout.replica:walk  (tools/h4_long_holdout/replica.py:83-109)
   83| def walk(m, c, m_rr, end_j):
   84|     """Return (status, exit_at, net_R) for one target multiple; SL first on a shared bar."""
   85|     d, E, SL, D = c["d"], c["E"], c["SL"], c["D"]
   86|     TP = E + d * (m_rr * D + SLIP + COMM)
   87|     H, L, T = m["high"].to_numpy(), m["low"].to_numpy(), m["timestamp"]
   88|     nights = 0; last_day = T.iloc[c["j"]].normalize()
   89|     for k in range(c["j"], end_j):
   90|         day = T.iloc[k].normalize()
   91|         if day > last_day:
   92|             for dd in pd.date_range(last_day + pd.Timedelta(days=1), day):
   93|                 nights += 3 if dd.dayofweek == 3 else 1      # Wed->Thu rollover counted triple
   94|             last_day = day
   95|         # bid H/L; ask = bid + spread
   96|         stop = (L[k] <= SL) if d == 1 else (H[k] + SPREAD >= SL)
   97|         tgt = (H[k] >= TP) if d == 1 else (L[k] + SPREAD <= TP)
   98|         carry = CARRY[d] * nights
   99|         if stop:
  100|             O = m["open"].iat[k]
  101|             if k > c["j"] and (O <= SL if d == 1 else O + SPREAD >= SL):     # gapped through the stop: fill at the open
  102|                 fill = O - SLIP if d == 1 else O + SPREAD + SLIP
  103|             else:
  104|                 fill = SL - SLIP if d == 1 else SL + SLIP
  105|             return "SL", T.iloc[k], (d * (fill - E) - COMM + carry) / D, k
  106|         if tgt:
  107|             fill = TP - SLIP if d == 1 else TP + SLIP
  108|             return "TP", T.iloc[k], (d * (fill - E) - COMM + carry) / D, k
  109|     return "OPEN", None, None, end_j

### tools.h4_long_holdout.replica:mfe  (tools/h4_long_holdout/replica.py:111-118)
  111| def mfe(m, c, end_j):
  112|     d, E, SL, R = c["d"], c["E"], c["SL"], c["R"]
  113|     H, L = m["high"].to_numpy(), m["low"].to_numpy(); best = 0.0
  114|     for k in range(c["j"], end_j):
  115|         if (L[k] <= SL) if d == 1 else (H[k] + SPREAD >= SL): break
  116|         fav = (H[k] - E) if d == 1 else (E - (L[k] + SPREAD))
  117|         best = max(best, fav / c["D"])
  118|     return best

### tools.h4_long_holdout.replica:book  (tools/h4_long_holdout/replica.py:120-132)
  120| def book(cands, results, m_rr):
  121|     """One position at a time, conflict signals skipped (Codex book rule). Net in ordinary R."""
  122|     busy = None; trades = []; skipped = 0; conflicts = 0
  123|     by_at = {}
  124|     for c in cands: by_at.setdefault(c["entry_at"], []).append(c)
  125|     for at in sorted(by_at):
  126|         if busy is not None and at <= busy: skipped += 1; continue
  127|         items = by_at[at]
  128|         if len(items) > 1: conflicts += 1; continue
  129|         c = items[0]; st, ex, r, _ = results[(c["signal"], c["d"], m_rr)]
  130|         if st == "OPEN": trades.append(dict(c=c, st=st, r=None)); break
  131|         trades.append(dict(c=c, st=st, r=r, exit=ex)); busy = ex
  132|     return trades, skipped, conflicts
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.events:EventSet.first  src/research/episodes/events.py:70  `def first(self, kind: str, **match: Any) -> EpisodeEvent | None:`  - First event of `kind` whose payload matches every `match` item.
- config_layer.m15_structural_range:M15StructuralLiquidityRange.size  src/config_layer/m15_structural_range.py:58  `def size(self) -> float:`
TRIVIAL (omitted, <= 4 lines): load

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


============================== PACKET D-0668 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0668 (tier D) - root tools.tv_forensic._probe_custom_range:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> dump_dialog
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic._probe_custom_range:main  (tools/tv_forensic/_probe_custom_range.py:43-98)
   43| def main() -> None:
   44|     with sync_playwright() as p:
   45|         browser = p.chromium.launch(headless=True)
   46|         page = browser.new_context(
   47|             viewport={"width": 1920, "height": 1080},
   48|             locale="en-US",
   49|             timezone_id="UTC",
   50|         ).new_page()
   51|         page.goto(
   52|             "https://www.tradingview.com/chart/?symbol=OANDA:XAUUSD&interval=15",
   53|             wait_until="domcontentloaded",
   54|             timeout=60000,
   55|         )
   56|         page.wait_for_timeout(7000)
   57| 
   58|         # Hide watchlist
   59|         try:
   60|             page.locator('[data-name="base"]').first.click(timeout=3000)
   61|             page.wait_for_timeout(800)
   62|             page.screenshot(path=str(OUT / "watchlist_toggled.png"))
   63|             print("toggled watchlist")
   64|         except Exception as exc:
   65|             print("watchlist toggle failed", exc)
   66| 
   67|         # Interval via header 15m button that has visible text
   68|         try:
   69|             page.locator('#header-toolbar-intervals, button[aria-label="15 minutes"]').last.click(
   70|                 timeout=4000
   71|             )
   72|             page.wait_for_timeout(800)
   73|             page.screenshot(path=str(OUT / "interval_open.png"))
   74|             items = page.evaluate(
   75|                 """() => [...document.querySelectorAll('[role="menuitem"], [role="option"], button')]
   76|                 .map(el => ({
   77|                   aria: el.getAttribute('aria-label') || '',
   78|                   name: el.getAttribute('data-name') || '',
   79|                   text: (el.innerText || '').trim().slice(0, 60),
   80|                 }))
   81|                 .filter(x => /hour|minute|4H|240|15|interval|day/i.test(x.aria + x.text + x.name))
   82|                 """
   83|             )
   84|             (OUT / "interval_items.json").write_text(json.dumps(items, indent=2), encoding="utf-8")
   85|             print("interval items", items[:40])
   86|             page.keyboard.press("Escape")
   87|         except Exception as exc:
   88|             print("interval failed", exc)
   89| 
   90|         # Custom range
   91|         page.locator('[data-name="go-to-date"]').first.click(timeout=5000)
   92|         page.wait_for_timeout(800)
   93|         dump_dialog(page, "goto_date_tab")
   94|         page.locator("#CustomRange").click(timeout=4000)
   95|         page.wait_for_timeout(800)
   96|         dump_dialog(page, "goto_custom_tab")
   97| 
   98|         browser.close()

### tools.tv_forensic._probe_custom_range:dump_dialog  (tools/tv_forensic/_probe_custom_range.py:12-40)
   12| def dump_dialog(page, tag: str) -> None:
   13|     page.screenshot(path=str(OUT / f"{tag}.png"))
   14|     info = page.evaluate(
   15|         """() => {
   16|         const root = document.querySelector('[data-name="go-to-date-dialog"]') || document.body;
   17|         const els = [...root.querySelectorAll('button, input, [role="tab"], [data-name], label, span')]
   18|           .slice(0, 250)
   19|           .map(el => ({
   20|             tag: el.tagName,
   21|             id: el.id || '',
   22|             name: el.getAttribute('data-name') || '',
   23|             aria: el.getAttribute('aria-label') || '',
   24|             ph: el.getAttribute('placeholder') || '',
   25|             type: el.getAttribute('type') || '',
   26|             value: el.value || '',
   27|             text: (el.innerText || '').trim().slice(0, 80),
   28|           }));
   29|         const html = root.innerHTML.slice(0, 15000);
   30|         return { els, html };
   31|         }"""
   32|     )
   33|     (OUT / f"{tag}.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
   34|     print(f"\n=== {tag} ===")
   35|     for e in info["els"]:
   36|         if e["tag"] in {"INPUT", "BUTTON"} or e["name"] or e["ph"] or e["aria"]:
   37|             print(
   38|                 f"  {e['tag']} id={e['id']!r} name={e['name']!r} aria={e['aria']!r} "
   39|                 f"ph={e['ph']!r} val={e['value']!r} text={e['text']!r}"
   40|             )

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10]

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


============================== PACKET D-0669 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0669 (tier D) - root tools.tv_forensic._probe_dialogs:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> dump
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic._probe_dialogs:main  (tools/tv_forensic/_probe_dialogs.py:66-139)
   66| def main() -> None:
   67|     with sync_playwright() as p:
   68|         browser = p.chromium.launch(headless=True)
   69|         page = browser.new_context(
   70|             viewport={"width": 1920, "height": 1080},
   71|             locale="en-US",
   72|             timezone_id="UTC",
   73|         ).new_page()
   74|         page.set_default_timeout(25000)
   75|         page.goto(
   76|             "https://www.tradingview.com/chart/?symbol=OANDA:XAUUSD&interval=15",
   77|             wait_until="domcontentloaded",
   78|             timeout=60000,
   79|         )
   80|         page.wait_for_timeout(7000)
   81|         try:
   82|             page.locator("#onetrust-accept-btn-handler").click(timeout=1500)
   83|         except Exception:
   84|             pass
   85| 
   86|         # Close cookie/login toasts if any
   87|         for sel in [
   88|             'button:has-text("Accept all")',
   89|             'button[aria-label="Close"]',
   90|             '[data-name="close"]',
   91|         ]:
   92|             try:
   93|                 loc = page.locator(sel).first
   94|                 if loc.is_visible(timeout=600):
   95|                     loc.click(timeout=600)
   96|             except Exception:
   97|                 pass
   98| 
   99|         dump(page, "base")
  100| 
  101|         # Interval menu
  102|         try:
  103|             page.locator('button[aria-label="15 minutes"]').first.click(timeout=4000)
  104|             page.wait_for_timeout(800)
  105|             dump(page, "interval_menu")
  106|             page.keyboard.press("Escape")
  107|             page.wait_for_timeout(400)
  108|         except Exception as exc:
  109|             print("interval menu failed", exc)
  110| 
  111|         # Go to date via data-name
  112|         try:
  113|             page.locator('[data-name="go-to-date"]').first.click(timeout=4000)
  114|             page.wait_for_timeout(1000)
  115|             dump(page, "goto_click")
  116|             page.keyboard.press("Escape")
  117|             page.wait_for_timeout(400)
  118|         except Exception as exc:
  119|             print("goto click failed", exc)
  120| 
  121|         # Go to date via Alt+G
  122|         try:
  123|             page.keyboard.press("Alt+KeyG")
  124|             page.wait_for_timeout(1000)
  125|             dump(page, "goto_altg")
  126|         except Exception as exc:
  127|             print("altg failed", exc)
  128| 
  129|         # Date ranges menu
  130|         try:
  131|             page.keyboard.press("Escape")
  132|             page.wait_for_timeout(300)
  133|             page.locator('[data-name="date-ranges-menu"]').first.click(timeout=4000)
  134|             page.wait_for_timeout(800)
  135|             dump(page, "date_ranges")
  136|         except Exception as exc:
  137|             print("date ranges failed", exc)
  138| 
  139|         browser.close()

### tools.tv_forensic._probe_dialogs:dump  (tools/tv_forensic/_probe_dialogs.py:13-63)
   13| def dump(page, tag: str) -> None:
   14|     page.screenshot(path=str(OUT / f"{tag}.png"))
   15|     info = page.evaluate(
   16|         """() => {
   17|         const els = [...document.querySelectorAll(
   18|           'button, [role="button"], input, [role="dialog"], [data-name], [aria-label]'
   19|         )].slice(0, 400).map(el => ({
   20|           tag: el.tagName,
   21|           id: el.id || '',
   22|           name: el.getAttribute('data-name') || '',
   23|           role: el.getAttribute('role') || '',
   24|           aria: el.getAttribute('aria-label') || '',
   25|           placeholder: el.getAttribute('placeholder') || '',
   26|           type: el.getAttribute('type') || '',
   27|           text: (el.innerText || '').trim().slice(0, 120),
   28|         }));
   29|         return { title: document.title, url: location.href, els };
   30|         }"""
   31|     )
   32|     (OUT / f"{tag}.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
   33|     print(f"\n=== {tag} ===")
   34|     for e in info["els"]:
   35|         blob = " ".join(
   36|             [e["id"], e["name"], e["aria"], e["placeholder"], e["text"], e["role"]]
   37|         ).lower()
   38|         if any(
   39|             k in blob
   40|             for k in (
   41|                 "go to",
   42|                 "goto",
   43|                 "date",
   44|                 "time",
   45|                 "range",
   46|                 "4h",
   47|                 "4 hour",
   48|                 "240",
   49|                 "15",
   50|                 "interval",
   51|                 "watchlist",
   52|                 "close",
   53|                 "custom",
   54|                 "from",
   55|                 "to",
   56|                 "july",
   57|                 "calendar",
   58|             )
   59|         ):
   60|             print(
   61|                 f"  [{e['tag']} id={e['id']!r} name={e['name']!r} aria={e['aria']!r} "
   62|                 f"ph={e['placeholder']!r}] {e['text']!r}"
   63|             )

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10]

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


============================== PACKET D-0670 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0670 (tier D) - root tools.tv_forensic._probe_tv:main
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
  [tools.tv_forensic] (authority: F-079, F-080)
  - H4 TradingView OHLC reconciliation must fail closed: a skipped measurement is a status, not an absent key (F-079).
  - Engine vs TradingView OHLC differ only at the daily-open slot (broker 00:00 H4 / 01:00 M15); that is a cross-feed session-boundary artifact, not an engine defect (F-080). The H4 grid phase is MEASURED (phase 0), not assumed, failing closed to H4_GRID_UNRESOLVED; tolerance was pre-registered and is not widened.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> dismiss_overlays -> dump_page
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools.tv_forensic._probe_tv:main  (tools/tv_forensic/_probe_tv.py:109-133)
  109| def main() -> None:
  110|     with sync_playwright() as p:
  111|         browser = p.chromium.launch(headless=True)
  112|         context = browser.new_context(
  113|             viewport={"width": 1920, "height": 1080},
  114|             locale="en-US",
  115|             timezone_id="UTC",
  116|         )
  117|         page = context.new_page()
  118|         page.set_default_timeout(20000)
  119|         for tag, url in URLS:
  120|             print(f"\nOpening {url}")
  121|             try:
  122|                 page.goto(url, wait_until="domcontentloaded", timeout=60000)
  123|                 page.wait_for_timeout(6000)
  124|                 dismiss_overlays(page)
  125|                 page.wait_for_timeout(2500)
  126|                 dump_page(page, tag)
  127|             except Exception as exc:
  128|                 print(f"FAILED {tag}: {exc}")
  129|                 try:
  130|                     page.screenshot(path=str(OUT / f"{tag}_fail.png"))
  131|                 except Exception:
  132|                     pass
  133|         browser.close()

### tools.tv_forensic._probe_tv:dismiss_overlays  (tools/tv_forensic/_probe_tv.py:17-36)
   17| def dismiss_overlays(page) -> None:
   18|     candidates = [
   19|         "#onetrust-accept-btn-handler",
   20|         'button:has-text("Accept all")',
   21|         'button:has-text("Accept All")',
   22|         'button:has-text("I agree")',
   23|         'button:has-text("Got it")',
   24|         'button:has-text("Maybe later")',
   25|         'button:has-text("Not now")',
   26|         '[data-name="close"]',
   27|         'button[aria-label="Close"]',
   28|         '[data-overflow-tooltip-text="Close"]',
   29|     ]
   30|     for sel in candidates:
   31|         try:
   32|             loc = page.locator(sel).first
   33|             if loc.is_visible(timeout=800):
   34|                 loc.click(timeout=800)
   35|         except Exception:
   36|             pass

### tools.tv_forensic._probe_tv:dump_page  (tools/tv_forensic/_probe_tv.py:39-106)
   39| def dump_page(page, tag: str) -> None:
   40|     page.screenshot(path=str(OUT / f"{tag}.png"), full_page=True)
   41|     (OUT / f"{tag}.html").write_text(page.content(), encoding="utf-8")
   42|     info = page.evaluate(
   43|         """() => {
   44|         const buttons = [...document.querySelectorAll('button, [role="button"], a')]
   45|           .slice(0, 250)
   46|           .map(el => ({
   47|             tag: el.tagName,
   48|             id: el.id || '',
   49|             name: el.getAttribute('data-name') || '',
   50|             aria: el.getAttribute('aria-label') || '',
   51|             title: el.getAttribute('title') || '',
   52|             text: (el.innerText || '').trim().slice(0, 80),
   53|             cls: (el.className || '').toString().slice(0, 80),
   54|           }));
   55|         const inputs = [...document.querySelectorAll('input')]
   56|           .slice(0, 80)
   57|           .map(el => ({
   58|             id: el.id || '',
   59|             name: el.name || '',
   60|             type: el.type || '',
   61|             placeholder: el.placeholder || '',
   62|             aria: el.getAttribute('aria-label') || '',
   63|           }));
   64|         return {
   65|           title: document.title,
   66|           url: location.href,
   67|           buttons,
   68|           inputs,
   69|         };
   70|         }"""
   71|     )
   72|     import json
   73| 
   74|     (OUT / f"{tag}.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
   75|     print(f"=== {tag} ===")
   76|     print("title:", info["title"])
   77|     print("url:", info["url"])
   78|     print("buttons:", len(info["buttons"]))
   79|     interesting = [
   80|         b
   81|         for b in info["buttons"]
   82|         if any(
   83|             k in (b["text"] + b["aria"] + b["name"] + b["id"] + b["title"]).lower()
   84|             for k in (
   85|                 "xau",
   86|                 "gold",
   87|                 "15",
   88|                 "4h",
   89|                 "240",
   90|                 "interval",
   91|                 "go to",
   92|                 "goto",
   93|                 "date",
   94|                 "indicator",
   95|                 "volume",
   96|                 "symbol",
   97|                 "accept",
   98|                 "login",
   99|                 "chart",
  100|             )
  101|         )
  102|     ]
  103|     for b in interesting[:60]:
  104|         print(
  105|             f"  [{b['id']}|{b['name']}|{b['aria']}|{b['title']}] {b['text']!r}"
  106|         )

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10]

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

