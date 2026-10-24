EPIC-86 TIER D batch 93 (wave D3): 12 flows, ~941 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0591 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0591 (tier D) - root scripts.research.xau_1009_pattern_pay_test:trade_r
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): trade_r -> summarize [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_pattern_pay_test:trade_r  (scripts/research/xau_1009_pattern_pay_test.py:40-47)
   40| def trade_r(i, sgn):
   41|     a, e = atr[i], c[i]
   42|     for j in range(i + 1, i + ZS.H + 1):
   43|         if (lo[j] <= e - ZS.STOP * a) if sgn > 0 else (hi[j] >= e + ZS.STOP * a):
   44|             return -1.0
   45|         if (hi[j] >= e + ZS.TGT * a) if sgn > 0 else (lo[j] <= e - ZS.TGT * a):
   46|             return ZS.TGT / ZS.STOP
   47|     return sgn * (c[i + ZS.H] - e) / (ZS.STOP * a)

### scripts.research.xau_1009_pattern_pay_test:summarize  (scripts/research/xau_1009_pattern_pay_test.py:59-72)
   59| def summarize(mask, side):
   60|     m = mask & ~np.isnan(NET[side])
   61|     k = int(m.sum())
   62|     if k == 0:
   63|         return None
   64|     idx = np.where(m)[0]
   65|     net = NET[side][idx]; gross = GROSS[side][idx]
   66|     valid = np.where(~np.isnan(NET[side]))[0]
   67|     draws = [np.nanmean(NET[side][rng.choice(valid, size=k, replace=False)]) for _ in range(2000)]
   68|     p = float((np.sum(np.array(draws) >= net.mean()) + 1) / (len(draws) + 1))      # one-sided: pattern better than luck
   69|     h1 = net[idx < half]; h2 = net[idx >= half]
   70|     return {"n": k, "win": float((gross >= 2.0).mean()), "R": float(net.mean()), "R_gross": float(gross.mean()),
   71|             "p_vs_random": p, "R_h1": float(h1.mean()) if len(h1) else None, "n_h1": int(len(h1)),
   72|             "R_h2": float(h2.mean()) if len(h2) else None, "n_h2": int(len(h2))}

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


============================== PACKET D-0592 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0592 (tier D) - root scripts.research.xau_1009_prereg_feature_direction_decode:label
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): label -> wf [i] -> block_boot_auc [i] -> trade_readout [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_prereg_feature_direction_decode:wf  (scripts/research/xau_1009_prereg_feature_direction_decode.py:116-131)
  116| def wf(make, y_all, horizon=N, pos=None):
  117|     pred = np.full(len(D), np.nan)
  118|     per_block = []
  119|     for mth in test_months:
  120|         te = np.where(month == mth)[0]
  121|         if len(te) == 0:
  122|             continue
  123|         tr = np.where(t < t.iloc[te[0]])[0]
  124|         tr = tr[: max(0, len(tr) - horizon)] if len(tr) else tr           # purge last `horizon` rows
  125|         if len(tr) < 500:
  126|             continue
  127|         mdl = make(); mdl.fit(X[tr], y_all[tr])
  128|         p = mdl.predict_proba(X[te])[:, 1]; pred[te] = p
  129|         if len(set(y_all[te])) == 2:
  130|             per_block.append((str(mth), float(roc_auc_score(y_all[te], p)), len(te)))
  131|     return pred, per_block

### scripts.research.xau_1009_prereg_feature_direction_decode:block_boot_auc  (scripts/research/xau_1009_prereg_feature_direction_decode.py:134-144)
  134| def block_boot_auc(pred, yy, seed=7, draws=2000):
  135|     ok = ~np.isnan(pred)
  136|     wk = t[ok].dt.to_period("W").astype(str).to_numpy(); p, yv = pred[ok], yy[ok]
  137|     weeks = np.unique(wk); idx = {w: np.where(wk == w)[0] for w in weeks}
  138|     rng = np.random.default_rng(seed); vals = []
  139|     for _ in range(draws):
  140|         pick = rng.choice(weeks, size=len(weeks), replace=True)
  141|         ii = np.concatenate([idx[w] for w in pick])
  142|         if len(set(yv[ii])) == 2:
  143|             vals.append(roc_auc_score(yv[ii], p[ii]))
  144|     return float(roc_auc_score(yv, p)), [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))], int(ok.sum())

### scripts.research.xau_1009_prereg_feature_direction_decode:trade_readout  (scripts/research/xau_1009_prereg_feature_direction_decode.py:147-163)
  147| def trade_readout(pred, hi=0.55, lo=0.45, seed=7):
  148|     close = D["close"].to_numpy(float); fut = D["future"].to_numpy(float)
  149|     trades, busy = [], -1
  150|     for i in range(len(D)):
  151|         if i <= busy or np.isnan(pred[i]):
  152|             continue
  153|         side = 1 if pred[i] > hi else (-1 if pred[i] < lo else 0)
  154|         if side == 0:
  155|             continue
  156|         net = side * (fut[i] - close[i]) - COST
  157|         trades.append((i, side, net)); busy = i + N - 1
  158|     if not trades:
  159|         return {"n": 0}
  160|     r = np.array([x[2] for x in trades]); rng = np.random.default_rng(seed)
  161|     boots = rng.choice(r, size=(10000, len(r)), replace=True).mean(axis=1)
  162|     return {"n": len(r), "mean_net_usd_oz": float(r.mean()), "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
  163|             "win_rate": float((r > 0).mean()), "long_share": float(np.mean([x[1] > 0 for x in trades])), "total_net_usd_oz": float(r.sum())}
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): label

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


============================== PACKET D-0593 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0593 (tier D) - root scripts.research.xau_1009_prereg_h1_pdl_sweep_3r:frames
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): frames -> run [i] -> walk -> sweep [i] -> every [i] -> summary [i] -> verdict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_prereg_h1_pdl_sweep_3r:frames  (scripts/research/xau_1009_prereg_h1_pdl_sweep_3r.py:55-74)
   55| def frames(path):
   56|     corp = corpus_load(path, sequence_check=False)
   57|     m = corp.frame(parse_dates=["timestamp"])
   58|     print("corpus", path, "rows", len(m), m.timestamp.iloc[0], "->", m.timestamp.iloc[-1], flush=True)
   59|     cs = [Candle(timestamp=r.timestamp.to_pydatetime(), open=float(r.open), high=float(r.high), low=float(r.low),
   60|                  close=float(r.close), volume=float(r.volume), index=i) for i, r in enumerate(m.itertuples(index=False))]
   61|     cal = corp.calendar
   62|     h1 = resample(cs, "H1", calendar=cal)
   63|     d1 = ParentCandleBuilder("D1", keep=2, calendar=cal)
   64|     pdl = []; j = 0
   65|     for b in h1:                                    # PDL as of the CLOSE of each H1 bar: push every M15 child up to it
   66|         end = pd.Timestamp(b.timestamp) + pd.Timedelta(hours=1)
   67|         while j < len(cs) and pd.Timestamp(cs[j].timestamp) < end:
   68|             d1.push(cs[j]); j += 1
   69|         pc = d1.parent_candle
   70|         pdl.append(pc.low if pc is not None else np.nan)
   71|     df = pd.DataFrame({"t": [pd.Timestamp(b.timestamp) for b in h1], "o": [b.open for b in h1], "h": [b.high for b in h1],
   72|                        "l": [b.low for b in h1], "c": [b.close for b in h1], "pdl": pdl})
   73|     print("  H1 bars", len(df), df.t.iloc[0], "->", df.t.iloc[-1], "| bars with a PDL", int(df.pdl.notna().sum()), flush=True)
   74|     return df

### scripts.research.xau_1009_prereg_h1_pdl_sweep_3r:run  (scripts/research/xau_1009_prereg_h1_pdl_sweep_3r.py:94-111)
   94| def run(df, start_after, mask_fn):
   95|     trades = []
   96|     for i in range(len(df)):
   97|         if start_after is not None and df.t.iloc[i] <= start_after:
   98|             continue
   99|         if not mask_fn(df, i):
  100|             continue
  101|         r = walk(df, i)
  102|         if r is None or r == "open":
  103|             continue
  104|         r.update({"i": i, "t": str(df.t.iloc[i]), "entry": float(df.c.iloc[i]), "stop": float(df.l.iloc[i]),
  105|                   "R_net": r["R_gross"] - COST / r["risk"], "exit_i": i + r["bars"]})
  106|         trades.append(r)
  107|     one, busy = [], -1
  108|     for t in trades:
  109|         if t["i"] > busy:
  110|             one.append(t); busy = t["exit_i"]
  111|     return trades, one

### scripts.research.xau_1009_prereg_h1_pdl_sweep_3r:walk  (scripts/research/xau_1009_prereg_h1_pdl_sweep_3r.py:77-91)
   77| def walk(df, i):
   78|     e, stop = df.c.iloc[i], df.l.iloc[i]; risk = e - stop
   79|     if risk <= 0:
   80|         return None
   81|     tgt = e + TGT * risk; n = len(df)
   82|     for k in range(1, MAX_BARS + 1):
   83|         j = i + k
   84|         if j >= n:
   85|             return "open"
   86|         if df.l.iloc[j] <= stop:
   87|             return {"R_gross": -1.0, "bars": k, "exit": "stop", "risk": risk}
   88|         if df.h.iloc[j] >= tgt:
   89|             return {"R_gross": TGT, "bars": k, "exit": "target", "risk": risk}
   90|     j = i + MAX_BARS
   91|     return {"R_gross": (df.c.iloc[j] - e) / risk, "bars": MAX_BARS, "exit": "time", "risk": risk}

### scripts.research.xau_1009_prereg_h1_pdl_sweep_3r:summary  (scripts/research/xau_1009_prereg_h1_pdl_sweep_3r.py:123-131)
  123| def summary(ts):
  124|     if not ts:
  125|         return {"n": 0}
  126|     r = np.array([t["R_net"] for t in ts]); rng = np.random.default_rng(7)
  127|     boots = rng.choice(r, size=(10000, len(r)), replace=True).mean(axis=1)
  128|     return {"n": len(r), "mean_net_R": float(r.mean()), "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
  129|             "total_net_R": float(r.sum()), "win_rate": float((r > 0).mean()),
  130|             "exits": pd.Series([t["exit"] for t in ts]).value_counts().to_dict(),
  131|             "mean_gross_R": float(np.mean([t["R_gross"] for t in ts])), "risk_med": float(np.median([t["risk"] for t in ts]))}
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
- features.parent_candle:ParentCandleBuilder.__init__  src/features/parent_candle.py:70  `def __init__(self, rule: str, keep: int = 1, calendar=None):`
TRIVIAL (omitted, <= 4 lines): sweep, every, verdict

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.push[6], config_layer.crt_engine_v2.Candle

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


============================== PACKET D-0594 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0594 (tier D) - root scripts.research.xau_1009_prereg_h4_lowerwick_3r:h4_frame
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): h4_frame -> run [i] -> h4_patterns -> summary [i] -> verdict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_prereg_h4_lowerwick_3r:h4_frame  (scripts/research/xau_1009_prereg_h4_lowerwick_3r.py:52-63)
   52| def h4_frame(path):
   53|     corp = corpus_load(path, sequence_check=False)
   54|     m = corp.frame(parse_dates=["timestamp"])
   55|     print("corpus", path, "rows", len(m), m.timestamp.iloc[0], "->", m.timestamp.iloc[-1], flush=True)
   56|     cs = [Candle(timestamp=r.timestamp.to_pydatetime(), open=float(r.open), high=float(r.high), low=float(r.low),
   57|                  close=float(r.close), volume=float(r.volume), index=i) for i, r in enumerate(m.itertuples(index=False))]
   58|     h4 = resample(cs, "H4", calendar=corp.calendar)
   59|     df = pd.DataFrame({"t": [c.timestamp for c in h4], "o": [c.open for c in h4], "h": [c.high for c in h4],
   60|                        "l": [c.low for c in h4], "c": [c.close for c in h4]})
   61|     df["t"] = pd.to_datetime(df["t"]).dt.tz_localize(None) if getattr(pd.to_datetime(df["t"]).dt, "tz", None) else pd.to_datetime(df["t"])
   62|     print("  H4 bars", len(df), df.t.iloc[0], "->", df.t.iloc[-1], flush=True)
   63|     return df

### scripts.research.xau_1009_prereg_h4_lowerwick_3r:run  (scripts/research/xau_1009_prereg_h4_lowerwick_3r.py:76-109)
   76| def run(df, start_after=None):
   77|     o, h, l, c = (df[k].to_numpy(float) for k in ("o", "h", "l", "c"))
   78|     pat, atr = h4_patterns(df)
   79|     sig = (pat["pin_lower"] > 0.5) | (pat["hammer"] > 0.5)
   80|     n = len(c); trades = []
   81|     for i in np.where(sig)[0]:
   82|         if start_after is not None and df.t.iloc[i] <= start_after:
   83|             continue
   84|         e, stop = c[i], l[i]; risk = e - stop
   85|         if risk <= 0:
   86|             continue
   87|         tgt = e + TGT * risk; res = None
   88|         for k in range(1, MAX_BARS + 1):
   89|             j = i + k
   90|             if j >= n:
   91|                 break
   92|             if l[j] <= stop:
   93|                 res = (-1.0, k, "stop"); break
   94|             if h[j] >= tgt:
   95|                 res = (TGT, k, "target"); break
   96|         if res is None:
   97|             if i + MAX_BARS < n:
   98|                 res = ((c[i + MAX_BARS] - e) / risk, MAX_BARS, "time")
   99|             else:
  100|                 trades.append({"i": int(i), "t": str(df.t.iloc[i]), "open": True}); continue
  101|         g, k, why = res
  102|         trades.append({"i": int(i), "t": str(df.t.iloc[i]), "entry": e, "stop": stop, "target": tgt, "risk": risk,
  103|                        "R_gross": g, "R_net": g - COST / risk, "bars": k, "exit": why, "exit_i": int(i + k), "open": False})
  104|     closed = [t for t in trades if not t["open"]]
  105|     one = []; busy_until = -1
  106|     for t in closed:
  107|         if t["i"] > busy_until:
  108|             one.append(t); busy_until = t["exit_i"]
  109|     return closed, one, [t for t in trades if t["open"]]

### scripts.research.xau_1009_prereg_h4_lowerwick_3r:h4_patterns  (scripts/research/xau_1009_prereg_h4_lowerwick_3r.py:66-73)
   66| def h4_patterns(df):
   67|     """Candle-pattern flags computed on the H4 candles themselves (CH-timeframe-ssot-v1: the one place
   68|     this script's H4 patterns come from, so analysis scripts reuse it instead of re-deriving them)."""
   69|     o, h, l, c = (df[k].to_numpy(float) for k in ("o", "h", "l", "c"))
   70|     pc_ = np.r_[np.nan, c[:-1]]
   71|     tr = np.nanmax(np.vstack([h - l, np.abs(h - pc_), np.abs(l - pc_)]), axis=0)
   72|     atr = pd.Series(tr).rolling(PERIOD).mean().to_numpy()
   73|     return CP.compute_all(o, h, l, c, atr, CP.contiguous_mask(df.t.to_numpy()), P), atr

### scripts.research.xau_1009_prereg_h4_lowerwick_3r:summary  (scripts/research/xau_1009_prereg_h4_lowerwick_3r.py:112-122)
  112| def summary(ts, seed=7):
  113|     if not ts:
  114|         return {"n": 0}
  115|     r = np.array([t["R_net"] for t in ts]); rng = np.random.default_rng(seed)
  116|     boots = rng.choice(r, size=(10000, len(r)), replace=True).mean(axis=1)
  117|     ex = pd.Series([t["exit"] for t in ts]).value_counts().to_dict()
  118|     eq = np.cumsum(r); dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
  119|     return {"n": len(r), "mean_net_R": float(r.mean()), "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
  120|             "total_net_R": float(r.sum()), "win_rate": float((r > 0).mean()), "exits": ex,
  121|             "mean_gross_R": float(np.mean([t["R_gross"] for t in ts])), "risk_med": float(np.median([t["risk"] for t in ts])),
  122|             "max_drawdown_R": dd}
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
- features.candle_patterns:compute_all  src/features/candle_patterns.py:295  `def compute_all(o, h, l, c, atr_absolute, contiguous, p: CandlePatternParams) -> dict:`  - Vectorized mirror of the scalar identities. Inputs are 1-D arrays of equal length;
- features.candle_patterns:contiguous_mask  src/features/candle_patterns.py:264  `def contiguous_mask(timestamps) -> np.ndarray:`  - True where row i-1 is the immediately preceding bar: timestamp gap == the frame's modal
TRIVIAL (omitted, <= 4 lines): verdict

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], config_layer.crt_engine_v2.Candle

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


============================== PACKET D-0595 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0595 (tier D) - root scripts.research.xau_1009_prereg_range_decode:wf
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): wf
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_prereg_range_decode:wf  (scripts/research/xau_1009_prereg_range_decode.py:76-86)
   76| def wf(cols):
   77|     X = D[cols].to_numpy(float); pred = np.full(len(D), np.nan); const = np.full(len(D), np.nan)
   78|     for mth in test_months:
   79|         te = np.where(month == mth)[0]
   80|         if len(te) == 0:
   81|             continue
   82|         tr = np.where(t < t.iloc[te[0]])[0]; tr = tr[: max(0, len(tr) - N)]
   83|         if len(tr) < 500:
   84|             continue
   85|         m = mk().fit(X[tr], y[tr]); pred[te] = m.predict(X[te]); const[te] = y[tr].mean()
   86|     return pred, const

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


============================== PACKET D-0597 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0597 (tier D) - root scripts.research.xau_1009_winner_feature_repeat:features_at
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): features_at -> analyse [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xau_1009_winner_feature_repeat:features_at  (scripts/research/xau_1009_winner_feature_repeat.py:48-63)
   48| def features_at(trades, df_h4, csv):
   49|     raw = corpus_load(csv, sequence_check=False).frame(parse_dates=["timestamp"])
   50|     m15, _ = FeaturePipeline(raw.copy(), timeframe="M15").run()
   51|     m15 = m15.set_index("timestamp").sort_index()
   52|     pat, _atr = g["h4_patterns"](df_h4)                         # patterns on the H4 candles themselves
   53|     rows = []
   54|     for t in trades:
   55|         start = pd.Timestamp(df_h4.t.iloc[t["i"]])
   56|         win = m15.loc[start: start + pd.Timedelta(hours=3, minutes=45)]
   57|         if len(win) == 0:
   58|             continue
   59|         r = {"m15_" + k: v for k, v in win.iloc[-1][FEATS].astype(float).to_dict().items()}
   60|         r.update({"h4_" + k: float(pat[k][t["i"]]) for k in H4_FLAGS})
   61|         r.update({"t": str(start), "win": int(t["exit"] == "target"), "exit": t["exit"], "R_net": t["R_net"]})
   62|         rows.append(r)
   63|     return pd.DataFrame(rows)

### scripts.research.xau_1009_winner_feature_repeat:analyse  (scripts/research/xau_1009_winner_feature_repeat.py:74-103)
   74| def analyse(view, cols):
   75|     X = ins[cols].to_numpy(float)
   76|     usable = [j for j in range(len(cols)) if np.nanstd(X[:, j]) > 0]
   77|     rng = np.random.default_rng(7)
   78| 
   79|     def aucs(labels):
   80|         return np.array([roc_auc_score(labels, X[:, j]) for j in usable])
   81| 
   82|     obs = aucs(y); dev = np.abs(obs - 0.5)
   83|     null_max = np.array([np.max(np.abs(aucs(rng.permutation(y)) - 0.5)) for _ in range(1000)])
   84|     order = np.argsort(-dev)
   85|     top = [(cols[usable[k]], float(obs[k])) for k in order[:10]]
   86|     p_max = float((np.sum(null_max >= dev.max()) + 1) / 1001)
   87|     print(f"[{view}] {len(usable)} usable columns; top by |AUC-0.5|:", [(f, round(a, 3)) for f, a in top])
   88|     print(f"[{view}] largest |AUC-0.5| = {dev.max():.3f}; shuffle 95th percentile of the largest = {np.percentile(null_max, 95):.3f}; p = {p_max:.3f}")
   89|     mu, sd = np.nanmean(X[:, usable], axis=0), np.nanstd(X[:, usable], axis=0)
   90|     Z = np.nan_to_num((X[:, usable] - mu) / sd)
   91|     D = np.sqrt(((Z[:, None, :] - Z[None, :, :]) ** 2).sum(-1)); np.fill_diagonal(D, np.inf)
   92|     nn = D.argmin(axis=1)
   93| 
   94|     def nn_share(labels):
   95|         w = np.where(labels == 1)[0]
   96|         return float(labels[nn[w]].mean())
   97| 
   98|     share = nn_share(y); null_nn = np.array([nn_share(rng.permutation(y)) for _ in range(1000)])
   99|     p_nn = float((np.sum(null_nn >= share) + 1) / 1001)
  100|     expect = (y.sum() - 1) / (len(y) - 1)
  101|     print(f"[{view}] winners whose nearest other trade is also a winner: {share:.3f} (chance {expect:.3f}, shuffle mean {null_nn.mean():.3f}), p = {p_nn:.3f}")
  102|     results[view] = {"top_auc": top, "max_dev": float(dev.max()), "null95_max_dev": float(np.percentile(null_max, 95)),
  103|                      "p_max": p_max, "nn_share": share, "nn_expect": float(expect), "p_nn": p_nn}
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


============================== PACKET D-0601 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0601 (tier D) - root scripts.research.xauusd_gaussian_econ_ledger:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_arms -> arm_metrics -> apply_kill_criteria [i]
- Called from: scripts.research.xauusd_gaussian_econ_ledger:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_gaussian_econ_ledger:evaluate_arms  (scripts/research/xauusd_gaussian_econ_ledger.py:311-357)
  311| def evaluate_arms(
  312|     units: list[dict],
  313|     net_by_idx: list[dict],
  314|     arms: dict[str, list[int]],
  315| ) -> dict:
  316|     """Per-arm metrics overall + train + oos."""
  317|     report = {}
  318|     primary_arms = [
  319|         "all_units",
  320|         "nb_top_decile",
  321|         "nb_bottom_decile",
  322|         "random_match_n",
  323|         "long_only",
  324|         "short_only",
  325|     ]
  326|     for arm in primary_arms:
  327|         idxs = arms[arm]
  328|         overall = [net_by_idx[i]["net_rr"] for i in idxs if net_by_idx[i] is not None]
  329|         is_rr = [
  330|             net_by_idx[i]["net_rr"]
  331|             for i in idxs
  332|             if net_by_idx[i] is not None and units[i].get("split") == "train"
  333|         ]
  334|         oos_rr = [
  335|             net_by_idx[i]["net_rr"]
  336|             for i in idxs
  337|             if net_by_idx[i] is not None and units[i].get("split") == "oos"
  338|         ]
  339|         # Prefer split-matched random for IS/OOS comparison fairness
  340|         if arm == "random_match_n":
  341|             is_rr = [
  342|                 net_by_idx[i]["net_rr"]
  343|                 for i in arms["random_match_n_train"]
  344|                 if net_by_idx[i] is not None
  345|             ]
  346|             oos_rr = [
  347|                 net_by_idx[i]["net_rr"]
  348|                 for i in arms["random_match_n_oos"]
  349|                 if net_by_idx[i] is not None
  350|             ]
  351|         report[arm] = {
  352|             "n_members": len(idxs),
  353|             "overall": arm_metrics(overall),
  354|             "is": arm_metrics(is_rr),
  355|             "oos": arm_metrics(oos_rr),
  356|         }
  357|     return report

### scripts.research.xauusd_gaussian_econ_ledger:arm_metrics  (scripts/research/xauusd_gaussian_econ_ledger.py:277-308)
  277| def arm_metrics(net_rrs: list[float]) -> dict:
  278|     if not net_rrs:
  279|         return {
  280|             "n": 0,
  281|             "mean_net_rr": None,
  282|             "pf": None,
  283|             "win_rate": None,
  284|             "sum_net_rr": 0.0,
  285|             "n_pos": 0,
  286|             "n_neg": 0,
  287|             "n_zero": 0,
  288|         }
  289|     a = np.asarray(net_rrs, dtype=float)
  290|     pos = a[a > 0]
  291|     neg = a[a < 0]
  292|     gross_win = float(pos.sum()) if pos.size else 0.0
  293|     gross_loss = float(-neg.sum()) if neg.size else 0.0
  294|     pf = (gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else None)
  295|     return {
  296|         "n": int(a.size),
  297|         "mean_net_rr": float(a.mean()),
  298|         "std_net_rr": float(a.std()),
  299|         "min_net_rr": float(a.min()),
  300|         "max_net_rr": float(a.max()),
  301|         "sum_net_rr": float(a.sum()),
  302|         "pf": pf if pf is None or math.isfinite(pf) else None,
  303|         "pf_raw": pf,
  304|         "win_rate": float((a > 0).mean()),
  305|         "n_pos": int((a > 0).sum()),
  306|         "n_neg": int((a < 0).sum()),
  307|         "n_zero": int((a == 0).sum()),
  308|     }

### scripts.research.xauusd_gaussian_econ_ledger:apply_kill_criteria  (scripts/research/xauusd_gaussian_econ_ledger.py:360-411)
  360| def apply_kill_criteria(arm_report: dict) -> dict:
  361|     """Pre-registered kill: OOS top_decile E ≤ all_units AND ≤ random → NO_SKILL."""
  362|     top = (arm_report.get("nb_top_decile") or {}).get("oos") or {}
  363|     allu = (arm_report.get("all_units") or {}).get("oos") or {}
  364|     rand = (arm_report.get("random_match_n") or {}).get("oos") or {}
  365| 
  366|     e_top = top.get("mean_net_rr")
  367|     e_all = allu.get("mean_net_rr")
  368|     e_rand = rand.get("mean_net_rr")
  369|     n_top = top.get("n") or 0
  370| 
  371|     if e_top is None or e_all is None or e_rand is None:
  372|         return {
  373|             "verdict": "INSUFFICIENT",
  374|             "reason": "missing OOS mean_net_rr for top/all/random",
  375|             "e_top_oos": e_top,
  376|             "e_all_oos": e_all,
  377|             "e_random_oos": e_rand,
  378|             "n_top_oos": n_top,
  379|         }
  380| 
  381|     beats_all = e_top > e_all
  382|     beats_rand = e_top > e_rand
  383|     if (not beats_all) and (not beats_rand):
  384|         verdict = "NO_SKILL_KILL"
  385|         reason = (
  386|             "OOS nb_top_decile E[R] does not beat all_units AND does not beat "
  387|             "random_match_n (pre-registered E1 kill)"
  388|         )
  389|     elif beats_all or beats_rand:
  390|         # skill signal vs at least one control — still NOT economic authority
  391|         verdict = "SKILL_SIGNAL_RESEARCH_ONLY"
  392|         reason = (
  393|             "OOS top-decile beats at least one control; requires E2 M4 before any authority"
  394|         )
  395|     else:
  396|         verdict = "INCONCLUSIVE"
  397|         reason = "unexpected branch"
  398| 
  399|     return {
  400|         "verdict": verdict,
  401|         "reason": reason,
  402|         "e_top_oos": e_top,
  403|         "e_all_oos": e_all,
  404|         "e_random_oos": e_rand,
  405|         "n_top_oos": n_top,
  406|         "beats_all_units_oos": beats_all,
  407|         "beats_random_oos": beats_rand,
  408|         "authority": AUTHORITY,
  409|         "not_m4": True,
  410|         "not_economic_authority": True,
  411|     }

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


============================== PACKET D-0606 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0606 (tier D) - root scripts.research.xauusd_mt5_cost_seed_stops:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _close_position -> _cleanup [i] -> _cancel_pending
- Called from: scripts.research.xauusd_mt5_cost_seed_stops:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_mt5_cost_seed_stops:_close_position  (scripts/research/xauusd_mt5_cost_seed_stops.py:104-127)
  104| def _close_position(pos) -> bool:
  105|     _assert_demo()
  106|     tick = mt5.symbol_info_tick(pos.symbol)
  107|     if tick is None:
  108|         return False
  109|     order_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
  110|     price = tick.bid if order_type == mt5.ORDER_TYPE_SELL else tick.ask
  111|     req = {
  112|         "action": mt5.TRADE_ACTION_DEAL,
  113|         "symbol": pos.symbol,
  114|         "volume": float(pos.volume),
  115|         "type": order_type,
  116|         "position": pos.ticket,
  117|         "price": price,
  118|         "deviation": 40,
  119|         "magic": MAGIC,
  120|         "comment": "zonex_o1_stop_close",
  121|         "type_time": mt5.ORDER_TIME_GTC,
  122|         "type_filling": _filling(pos.symbol),
  123|     }
  124|     res = mt5.order_send(req)
  125|     ok = res is not None and res.retcode == mt5.TRADE_RETCODE_DONE
  126|     _p(f"  close pos={pos.ticket} -> retcode={getattr(res, 'retcode', None)} {'OK' if ok else 'FAIL'}")
  127|     return ok

### scripts.research.xauusd_mt5_cost_seed_stops:_cleanup  (scripts/research/xauusd_mt5_cost_seed_stops.py:144-155)
  144| def _cleanup(symbol: str) -> tuple[int, int]:
  145|     cancelled = _cancel_pending(symbol)
  146|     closed = 0
  147|     for pos in mt5.positions_get(symbol=symbol) or []:
  148|         if int(getattr(pos, "magic", 0)) != MAGIC:
  149|             continue
  150|         if _close_position(pos):
  151|             closed += 1
  152|         time.sleep(0.3)
  153|     remaining_pos = len([p for p in (mt5.positions_get(symbol=symbol) or []) if p.magic == MAGIC])
  154|     remaining_ord = len([o for o in (mt5.orders_get(symbol=symbol) or []) if o.magic == MAGIC])
  155|     return remaining_pos, remaining_ord

### scripts.research.xauusd_mt5_cost_seed_stops:_cancel_pending  (scripts/research/xauusd_mt5_cost_seed_stops.py:130-141)
  130| def _cancel_pending(symbol: str) -> int:
  131|     n = 0
  132|     for o in mt5.orders_get(symbol=symbol) or []:
  133|         if int(getattr(o, "magic", 0)) != MAGIC:
  134|             continue
  135|         _assert_demo()
  136|         res = mt5.order_send({"action": mt5.TRADE_ACTION_REMOVE, "order": o.ticket})
  137|         ok = res is not None and res.retcode == mt5.TRADE_RETCODE_DONE
  138|         _p(f"  cancel pending={o.ticket} -> retcode={getattr(res, 'retcode', None)} {'OK' if ok else 'FAIL'}")
  139|         if ok:
  140|             n += 1
  141|     return n
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.xauusd_mt5_cost_seed_stops:_assert_demo  scripts/research/xauusd_mt5_cost_seed_stops.py:56  `def _assert_demo() -> None:`
- scripts.research.xauusd_mt5_cost_seed_stops:_filling  scripts/research/xauusd_mt5_cost_seed_stops.py:63  `def _filling(symbol: str):`
- scripts.research.xauusd_mt5_cost_seed_stops:_p  scripts/research/xauusd_mt5_cost_seed_stops.py:46  `def _p(*a):`
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`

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


============================== PACKET D-0607 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0607 (tier D) - root scripts.research.xauusd_mt5_cost_seed_stops:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse_args -> _p -> _fingerprint -> _place_stop -> _assert_demo -> _filling -> _digits_price
- Called from: scripts.research.xauusd_mt5_cost_seed_stops:_cancel_pending, scripts.research.xauusd_mt5_cost_seed_stops:_close_position

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_mt5_cost_seed_stops:main  (scripts/research/xauusd_mt5_cost_seed_stops.py:176-268)
  176| def main() -> int:
  177|     args = parse_args()
  178|     if args.lot > LOT_CAP:
  179|         _p(f"REFUSED: lot {args.lot} > {LOT_CAP}")
  180|         return 2
  181|     if args.symbol not in SYMBOL_ALLOWLIST:
  182|         _p(f"REFUSED: symbol {args.symbol} not allowlisted")
  183|         return 2
  184|     if not _MT5:
  185|         _p("SKIP: MetaTrader5 not installed")
  186|         return 0
  187|     if not mt5.initialize():
  188|         _p(f"SKIP: initialize failed: {mt5.last_error()}")
  189|         return 0
  190| 
  191|     try:
  192|         info = mt5.account_info()
  193|         if info is None:
  194|             _p("SKIP: not logged in")
  195|             return 0
  196|         fp = _fingerprint(info)
  197|         if info.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
  198|             _p(f"REFUSED (L1): not DEMO trade_mode={info.trade_mode}")
  199|             return 2
  200|         _margin_name = {0: "netting", 1: "exchange", 2: "hedging"}.get(info.margin_mode, "?")
  201|         _p("=== ZONE-X O-1 STOP seed (DEMO only) ===")
  202|         _p(f"symbol={args.symbol} lot={args.lot} pairs={args.pairs}")
  203|         _p(f"account company={info.company!r} server={info.server!r} DEMO margin={_margin_name}")
  204|         _p(f"account_fingerprint= {fp}")
  205| 
  206|         if not args.confirm:
  207|             _p("DRY-RUN: no orders. Re-run with:")
  208|             _p(f"  --confirm --account-hash {fp} --require-margin {_margin_name}")
  209|             return 0
  210| 
  211|         if args.account_hash != fp:
  212|             _p(f"REFUSED (L2): fingerprint mismatch live={fp} got={args.account_hash}")
  213|             return 2
  214|         want = {
  215|             "hedging": mt5.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
  216|             "netting": mt5.ACCOUNT_MARGIN_MODE_RETAIL_NETTING,
  217|         }
  218|         if args.require_margin and info.margin_mode != want[args.require_margin]:
  219|             _p(f"REFUSED (L2 margin): need {args.require_margin}, got {_margin_name}")
  220|             return 2
  221| 
  222|         if mt5.symbol_info(args.symbol) is None:
  223|             _p(f"REFUSED: unknown symbol {args.symbol}")
  224|             return 2
  225|         mt5.symbol_select(args.symbol, True)
  226| 
  227|         offsets = [float(x) for x in args.offsets_usd.split(",") if x.strip()]
  228|         if not offsets:
  229|             offsets = [0.25]
  230|         # cycle offsets across pairs
  231|         placed = 0
  232|         for i in range(args.pairs):
  233|             off = offsets[i % len(offsets)]
  234|             tick = mt5.symbol_info_tick(args.symbol)
  235|             if tick is None:
  236|                 _p("no tick; abort")
  237|                 break
  238|             mid = (tick.bid + tick.ask) / 2.0
  239|             # BUY_STOP above market, SELL_STOP below — near enough to fill soon on gold
  240|             _place_stop(args.symbol, mt5.ORDER_TYPE_BUY_STOP, mid + off, args.lot)
  241|             _place_stop(args.symbol, mt5.ORDER_TYPE_SELL_STOP, mid - off, args.lot)
  242|             placed += 2
  243|             time.sleep(0.4)
  244| 
  245|         _p(f"placed_pending={placed}; waiting up to {args.wait_seconds}s for triggers...")
  246|         t0 = time.time()
  247|         filled_positions = 0
  248|         while time.time() - t0 < args.wait_seconds:
  249|             pos = [p for p in (mt5.positions_get(symbol=args.symbol) or []) if p.magic == MAGIC]
  250|             pending = [o for o in (mt5.orders_get(symbol=args.symbol) or []) if o.magic == MAGIC]
  251|             filled_positions = len(pos)
  252|             _p(f"  t={time.time()-t0:5.1f}s positions={filled_positions} pending={len(pending)}")
  253|             # close any filled stop positions promptly (we only need the fill record)
  254|             for p_ in pos:
  255|                 _close_position(p_)
  256|             if not pending and not pos:
  257|                 break
  258|             time.sleep(args.poll_seconds)
  259| 
  260|         rem_pos, rem_ord = _cleanup(args.symbol)
  261|         _p(f"cleanup remaining_positions={rem_pos} remaining_pending={rem_ord}")
  262|         if rem_pos or rem_ord:
  263|             _p("FAIL: leftover MAGIC stops/positions")
  264|             return 1
  265|         _p("Done. Re-run cost calibration with --skip-ticks to harvest commission/stop slip.")
  266|         return 0
  267|     finally:
  268|         mt5.shutdown()

### scripts.research.xauusd_mt5_cost_seed_stops:parse_args  (scripts/research/xauusd_mt5_cost_seed_stops.py:158-173)
  158| def parse_args() -> argparse.Namespace:
  159|     p = argparse.ArgumentParser(description=__doc__)
  160|     p.add_argument("--symbol", default="XAUUSD")
  161|     p.add_argument("--lot", type=float, default=0.01)
  162|     p.add_argument("--pairs", type=int, default=4, help="number of BUY_STOP+SELL_STOP pairs")
  163|     p.add_argument(
  164|         "--offsets-usd",
  165|         default="0.15,0.25,0.40,0.80",
  166|         help="comma list of USD distances from mid for stop placement",
  167|     )
  168|     p.add_argument("--wait-seconds", type=float, default=90.0, help="max wait for stops to trigger")
  169|     p.add_argument("--poll-seconds", type=float, default=2.0)
  170|     p.add_argument("--account-hash", default=None)
  171|     p.add_argument("--require-margin", choices=["hedging", "netting"], default="hedging")
  172|     p.add_argument("--confirm", action="store_true")
  173|     return p.parse_args()

### scripts.research.xauusd_mt5_cost_seed_stops:_place_stop  (scripts/research/xauusd_mt5_cost_seed_stops.py:78-101)
   78| def _place_stop(symbol: str, order_type: int, price: float, lot: float, deviation: int = 30):
   79|     _assert_demo()
   80|     fill = _filling(symbol)
   81|     req = {
   82|         "action": mt5.TRADE_ACTION_PENDING,
   83|         "symbol": symbol,
   84|         "volume": float(lot),
   85|         "type": order_type,
   86|         "price": _digits_price(symbol, price),
   87|         "deviation": deviation,
   88|         "magic": MAGIC,
   89|         "comment": "zonex_o1_stop_seed",
   90|         "type_time": mt5.ORDER_TIME_GTC,
   91|         "type_filling": fill,
   92|     }
   93|     res = mt5.order_send(req)
   94|     ok = res is not None and res.retcode == mt5.TRADE_RETCODE_DONE
   95|     side = "BUY_STOP" if order_type == mt5.ORDER_TYPE_BUY_STOP else "SELL_STOP"
   96|     _p(
   97|         f"  {side} {lot} @ {req['price']} -> retcode={getattr(res, 'retcode', None)} "
   98|         f"order={getattr(res, 'order', None)} {'OK' if ok else 'FAIL'} "
   99|         f"comment={getattr(res, 'comment', '')}"
  100|     )
  101|     return res if ok else None

### scripts.research.xauusd_mt5_cost_seed_stops:_filling  (scripts/research/xauusd_mt5_cost_seed_stops.py:63-69)
   63| def _filling(symbol: str):
   64|     fm = getattr(mt5.symbol_info(symbol), "filling_mode", 0)
   65|     if fm & getattr(mt5, "SYMBOL_FILLING_FOK", 1):
   66|         return mt5.ORDER_FILLING_FOK
   67|     if fm & getattr(mt5, "SYMBOL_FILLING_IOC", 2):
   68|         return mt5.ORDER_FILLING_IOC
   69|     return mt5.ORDER_FILLING_RETURN
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.xauusd_mt5_cost_seed_stops:_close_position  scripts/research/xauusd_mt5_cost_seed_stops.py:104  `def _close_position(pos) -> bool:`
- scripts.research.xauusd_mt5_cost_seed_stops:_cleanup  scripts/research/xauusd_mt5_cost_seed_stops.py:144  `def _cleanup(symbol: str) -> tuple[int, int]:`
- research.mt5_cost_calibration:MT5CostReader.symbol_info  src/research/mt5_cost_calibration.py:222  `def symbol_info(self, symbol: str) -> dict:`  - Contract-spec fields for `symbol` (swap, contract size, point, ...)
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
TRIVIAL (omitted, <= 4 lines): _p, _fingerprint, _assert_demo, _digits_price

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


============================== PACKET D-0611 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0611 (tier D) - root scripts.research.zone_x_o4_gap_study:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): first_passage_stop_events -> summarize_events [i] -> pstar_sensitivity [i] -> render_md [i]
- Called from: scripts.research.zone_x_o4_gap_study:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.zone_x_o4_gap_study:first_passage_stop_events  (scripts/research/zone_x_o4_gap_study.py:164-263)
  164| def first_passage_stop_events(
  165|     o: np.ndarray,
  166|     h: np.ndarray,
  167|     l: np.ndarray,
  168|     c: np.ndarray,
  169|     atr: np.ndarray,
  170|     contig: np.ndarray,
  171|     ts: np.ndarray,
  172|     t: int,
  173|     split: str,
  174| ) -> list[StopEvent]:
  175|     """For one admissible anchor index t (window starts at t, anchor at t+L-1)."""
  176|     if not window_admissible(contig, t):
  177|         return []
  178|     a_idx = t + L - 1
  179|     sigma = float(atr[a_idx])
  180|     if not np.isfinite(sigma) or sigma <= 0:
  181|         return []
  182|     A = float(c[a_idx])
  183|     long_stop = A - M_NOM * sigma
  184|     long_tgt = A + K * sigma
  185|     short_stop = A + M_NOM * sigma
  186|     short_tgt = A - K * sigma
  187| 
  188|     events: list[StopEvent] = []
  189|     # walk forward bars [a_idx+1, a_idx+H]
  190|     long_done = False
  191|     short_done = False
  192|     for j in range(1, H + 1):
  193|         i = a_idx + j
  194|         # gap vs prev close
  195|         prev_c = float(c[i - 1])
  196|         op = float(o[i])
  197|         hi = float(h[i])
  198|         lo = float(l[i])
  199|         bar_gaps = abs(op - prev_c) > EPS_GAP_USD
  200| 
  201|         if not long_done:
  202|             # gap-through stop: open already at/through stop
  203|             long_gap_thru = op <= long_stop
  204|             hit_stop = long_gap_thru or (lo <= long_stop)
  205|             hit_tgt = hi >= long_tgt
  206|             # v0.8 §5.3: if both stop and target on same bar, stop first
  207|             if hit_stop:
  208|                 fill = op if long_gap_thru else long_stop
  209|                 realized = (A - fill) / sigma
  210|                 events.append(
  211|                     StopEvent(
  212|                         split=split,
  213|                         side="long",
  214|                         t=t,
  215|                         anchor_ts=str(ts[a_idx]),
  216|                         sigma=sigma,
  217|                         nominal_m=M_NOM,
  218|                         realized_m=float(realized),
  219|                         gap_through=bool(long_gap_thru),
  220|                         gap_on_resolve_bar=bool(bar_gaps),
  221|                         resolve_bar_offset=j,
  222|                         fill_price=float(fill),
  223|                         barrier=float(long_stop),
  224|                         open_resolve=op,
  225|                         prev_close_resolve=prev_c,
  226|                     )
  227|                 )
  228|                 long_done = True
  229|             elif hit_tgt:
  230|                 long_done = True  # win — not a stop event
  231| 
  232|         if not short_done:
  233|             short_gap_thru = op >= short_stop
  234|             hit_stop = short_gap_thru or (hi >= short_stop)
  235|             hit_tgt = lo <= short_tgt
  236|             if hit_stop:
  237|                 fill = op if short_gap_thru else short_stop
  238|                 realized = (fill - A) / sigma
  239|                 events.append(
  240|                     StopEvent(
  241|                         split=split,
  242|                         side="short",
  243|                         t=t,
  244|                         anchor_ts=str(ts[a_idx]),
  245|                         sigma=sigma,
  246|                         nominal_m=M_NOM,
  247|                         realized_m=float(realized),
  248|                         gap_through=bool(short_gap_thru),
  249|                         gap_on_resolve_bar=bool(bar_gaps),
  250|                         resolve_bar_offset=j,
  251|                         fill_price=float(fill),
  252|                         barrier=float(short_stop),
  253|                         open_resolve=op,
  254|                         prev_close_resolve=prev_c,
  255|                     )
  256|                 )
  257|                 short_done = True
  258|             elif hit_tgt:
  259|                 short_done = True
  260| 
  261|         if long_done and short_done:
  262|             break
  263|     return events

### scripts.research.zone_x_o4_gap_study:summarize_events  (scripts/research/zone_x_o4_gap_study.py:266-307)
  266| def summarize_events(events: list[StopEvent], label: str) -> dict[str, Any]:
  267|     if not events:
  268|         return {"label": label, "n_stop_events": 0}
  269|     rm = np.array([e.realized_m for e in events], dtype=float)
  270|     gt = np.array([e.gap_through for e in events], dtype=bool)
  271|     gb = np.array([e.gap_on_resolve_bar for e in events], dtype=bool)
  272|     excess = rm - M_NOM
  273|     ratio = rm / M_NOM
  274| 
  275|     def _sub(mask: np.ndarray, name: str) -> dict[str, Any]:
  276|         if not mask.any():
  277|             return {"name": name, "n": 0}
  278|         return {
  279|             "name": name,
  280|             "n": int(mask.sum()),
  281|             "realized_m": _stats(rm[mask]),
  282|             "realized_m_over_nominal": _stats(ratio[mask]),
  283|             "excess_m": _stats(excess[mask]),
  284|             "frac_worse_than_nominal": float(np.mean(rm[mask] > M_NOM + 1e-12)),
  285|             "frac_gap_through": float(np.mean(gt[mask])),
  286|         }
  287| 
  288|     return {
  289|         "label": label,
  290|         "n_stop_events": len(events),
  291|         "all": _sub(np.ones(len(events), dtype=bool), "all"),
  292|         "gap_through": _sub(gt, "gap_through"),
  293|         "non_gap_through": _sub(~gt, "non_gap_through"),
  294|         "resolve_bar_gaps": _sub(gb, "resolve_bar_gaps"),
  295|         "by_side": {
  296|             "long": _sub(np.array([e.side == "long" for e in events]), "long"),
  297|             "short": _sub(np.array([e.side == "short" for e in events]), "short"),
  298|         },
  299|         "P_gap_affects_stop": float(np.mean(gt)),  # design wording
  300|         "E_realized_m_over_m": float(np.mean(ratio)),
  301|         "p90_realized_m": float(np.percentile(rm, 90)),
  302|         "p99_realized_m": float(np.percentile(rm, 99)),
  303|         "mean_realized_m": float(np.mean(rm)),
  304|         "median_realized_m": float(np.median(rm)),
  305|         "mean_excess_m": float(np.mean(excess)),
  306|         "frac_worse_than_nominal": float(np.mean(rm > M_NOM + 1e-12)),
  307|     }

### scripts.research.zone_x_o4_gap_study:pstar_sensitivity  (scripts/research/zone_x_o4_gap_study.py:351-372)
  351| def pstar_sensitivity(summary: dict[str, Any]) -> dict[str, Any]:
  352|     """
  353|     How much does mean excess stop worsen the directional p* under design c?
  354|     DESCRIPTIVE only — not a new cost model authority.
  355|     If stops that resolve average realized_m = m_eff instead of m,
  356|     a rough first-order replacement in p* = (m_eff + c)/(k + m_eff).
  357|     """
  358|     if summary.get("n_stop_events", 0) == 0:
  359|         return {}
  360|     m_eff = float(summary["mean_realized_m"])
  361|     out = {}
  362|     for name, c in (("c_empirical", C_EMPIRICAL), ("c_design", C_DESIGN), ("c_legacy", C_LEGACY)):
  363|         p_nom = (M_NOM + c) / (K + M_NOM)
  364|         p_eff = (m_eff + c) / (K + m_eff)
  365|         out[name] = {
  366|             "c": c,
  367|             "p_star_nominal_m": p_nom,
  368|             "p_star_mean_realized_m": p_eff,
  369|             "delta_pp": (p_eff - p_nom) * 100.0,
  370|             "m_eff": m_eff,
  371|         }
  372|     return out

### scripts.research.zone_x_o4_gap_study:render_md  (scripts/research/zone_x_o4_gap_study.py:375-496)
  375| def render_md(payload: dict[str, Any]) -> str:
  376|     lines = [
  377|         "# ZONE-X O-4 — Descriptive Gap Penalty Study",
  378|         "",
  379|         f"**Generated:** {payload['generated_utc']}",
  380|         f"**Corpus:** `{payload['csv']}` sha256=`{payload['csv_sha256'][:16]}…`",
  381|         "**Authority:** RESEARCH_ONLY / DESCRIPTIVE — path (a) residual; does not seek X; "
  382|         "does not amend v0.8; does not grant ontology or production authority.",
  383|         "",
  384|         "## Setup (v0.8 cited)",
  385|         "",
  386|         f"- L={L}, h={H}, k={K}, m_nominal={M_NOM}, ATR=Wilder{ATR_PERIOD}",
  387|         f"- Splits: generation [{GEN_START} → {TEST_START}), test [{TEST_START} → {TEST_END}]",
  388|         "- Fill model: stop-first; **gap-through fills at open**, else at barrier",
  389|         "- `gap_through` = open of resolving bar already past stop (the gap *affects* the stop)",
  390|         "",
  391|         "## 1. Bar-level gap census",
  392|         "",
  393|     ]
  394|     for split, g in payload["gap_census"].items():
  395|         lines += [
  396|             f"### {split}",
  397|             "",
  398|             f"| metric | value |",
  399|             f"|---|---|",
  400|             f"| contiguous steps | {g['n_contig_steps']} |",
  401|             f"| gapping bars | {g['n_gap_bars']} |",
  402|             f"| gap rate | {g['gap_rate']:.4f} |" if g.get("gap_rate") is not None else "| gap rate | n/a |",
  403|         ]
  404|         if g.get("gap_atr", {}).get("n", 0):
  405|             ga = g["gap_atr"]
  406|             lines += [
  407|                 f"| \\|gap\\|/ATR mean | {ga['mean']:.4f} |",
  408|                 f"| \\|gap\\|/ATR p50 | {ga['p50']:.4f} |",
  409|                 f"| \\|gap\\|/ATR p90 | {ga['p90']:.4f} |",
  410|                 f"| \\|gap\\|/ATR p99 | {ga['p99']:.4f} |",
  411|             ]
  412|         lines.append("")
  413| 
  414|     lines += ["## 2. Stop-event realized m", ""]
  415|     for split, s in payload["stop_summaries"].items():
  416|         if s.get("n_stop_events", 0) == 0:
  417|             lines += [f"### {split}", "", "No stop events.", ""]
  418|             continue
  419|         lines += [
  420|             f"### {split}",
  421|             "",
  422|             f"| metric | value |",
  423|             f"|---|---|",
  424|             f"| n stop events (long+short) | {s['n_stop_events']} |",
  425|             f"| P(gap_affects_stop) = P(gap_through) | **{s['P_gap_affects_stop']:.4f}** |",
  426|             f"| E[realized_m] | **{s['mean_realized_m']:.4f}** |",
  427|             f"| median realized_m | {s['median_realized_m']:.4f} |",
  428|             f"| p90 realized_m | **{s['p90_realized_m']:.4f}** |",
  429|             f"| p99 realized_m | {s['p99_realized_m']:.4f} |",
  430|             f"| E[realized_m / m] | **{s['E_realized_m_over_m']:.4f}** |",
  431|             f"| mean excess (realized − m) | {s['mean_excess_m']:.4f} |",
  432|             f"| frac realized_m > m | {s['frac_worse_than_nominal']:.4f} |",
  433|             "",
  434|             "#### Gap-through vs touch-fill",
  435|             "",
  436|         ]
  437|         for key in ("gap_through", "non_gap_through"):
  438|             sub = s[key]
  439|             if sub.get("n", 0) == 0:
  440|                 lines += [f"- **{key}**: n=0", ""]
  441|                 continue
  442|             rm = sub["realized_m"]
  443|             lines += [
  444|                 f"- **{key}** (n={sub['n']}): mean realized_m={rm['mean']:.4f}, "
  445|                 f"p50={rm['p50']:.4f}, p90={rm['p90']:.4f}, "
  446|                 f"frac>m={sub['frac_worse_than_nominal']:.4f}",
  447|             ]
  448|         lines.append("")
  449|         lines += ["#### By side", ""]
  450|         for side, sub in s["by_side"].items():
  451|             if sub.get("n", 0) == 0:
  452|                 continue
  453|             rm = sub["realized_m"]
  454|             lines.append(
  455|                 f"- **{side}** n={sub['n']}: mean={rm['mean']:.4f} p50={rm['p50']:.4f} "
  456|                 f"p90={rm['p90']:.4f} gap_through={sub['frac_gap_through']:.4f}"
  457|             )
  458|         lines.append("")
  459| 
  460|         aside = payload.get("economic_aside", {}).get(split, {})
  461|         if aside:
  462|             lines += [
  463|                 "#### First-order p* sensitivity (DESCRIPTIVE)",
  464|                 "",
  465|                 "Replace m with mean realized_m in p*=(m+c)/(k+m); not a new authority.",
  466|                 "",
  467|                 "| c role | c | p* (m=1) | p* (m_eff) | Δ pp |",
  468|                 "|---|---|---|---|---|",
  469|             ]
  470|             for name, row in aside.items():
  471|                 lines.append(
  472|                     f"| {name} | {row['c']:.4f} | {row['p_star_nominal_m']:.4f} | "
  473|                     f"{row['p_star_mean_realized_m']:.4f} | {row['delta_pp']:+.3f} |"
  474|                 )
  475|             lines.append("")
  476| 
  477|     lines += [
  478|         "## 3. Interpretation (bounded)",
  479|         "",
  480|         payload["interpretation"],
  481|         "",
  482|         "## 4. Non-claims",
  483|         "",
  484|         "- Not a feature search; not evidence for/against region class X.",
  485|         "- Not a live broker stop-slip distribution (that is O-1 fill history).",
  486|         "- Gap-through fill-at-open is an ASSUMED model of adverse selection on gaps.",
  487|         "- Does not change D-C1 design c=0.055 or path (a).",
  488|         "",
  489|         "## 5. Reproduce",
  490|         "",
  491|         "```text",
  492|         "python scripts/research/zone_x_o4_gap_study.py --csv data/mt5/XAUUSD_M15.csv",
  493|         "```",
  494|         "",
  495|     ]
  496|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.zone_x_o4_gap_study:window_admissible  scripts/research/zone_x_o4_gap_study.py:136  `def window_admissible(contig: np.ndarray, t: int) -> bool:`  - All L obs + H forward bars mutually contiguous, incl. boundary t+L-1 → t+L.
- scripts.research.zone_x_o4_gap_study:_stats  scripts/research/zone_x_o4_gap_study.py:72  `def _stats(xs: np.ndarray) -> dict[str, Any]:`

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


============================== PACKET D-0613 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0613 (tier D) - root scripts.tmp_cert_worktrees:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> apply_gauss -> patch_crt_engine -> inject_active_models
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.tmp_cert_worktrees:main  (scripts/tmp_cert_worktrees.py:99-115)
   99| def main() -> None:
  100|     apply_gauss(PRE)
  101|     apply_gauss(POST)
  102|     for rel in [
  103|         "src/config_layer/state_contract.py",
  104|         "src/config_layer/state_contract_loader.py",
  105|         "tests/test_state_contracts.py",
  106|         "tests/test_crt_gaussian_scorer_direction_compat.py",
  107|     ]:
  108|         src = MAIN / rel
  109|         dst = POST / rel
  110|         dst.parent.mkdir(parents=True, exist_ok=True)
  111|         shutil.copy2(src, dst)
  112|         print("copied", rel)
  113|     patch_crt_engine(POST)
  114|     inject_active_models(POST)
  115|     print("done")

### scripts.tmp_cert_worktrees:apply_gauss  (scripts/tmp_cert_worktrees.py:30-39)
   30| def apply_gauss(root: Path) -> None:
   31|     p = root / "src" / "runtime" / "backtest_v2.py"
   32|     t = p.read_text(encoding="utf-8")
   33|     if GAUSS_OLD not in t:
   34|         if 'direction: str = "long"' in t and "class CRTGaussianScorer" in t:
   35|             print(f"{root.name}: gauss already fixed")
   36|             return
   37|         raise SystemExit(f"gauss_old not found in {root}")
   38|     p.write_text(t.replace(GAUSS_OLD, GAUSS_NEW), encoding="utf-8")
   39|     print(f"{root.name}: gauss fix applied")

### scripts.tmp_cert_worktrees:patch_crt_engine  (scripts/tmp_cert_worktrees.py:42-79)
   42| def patch_crt_engine(root: Path) -> None:
   43|     ce = root / "src" / "config_layer" / "crt_engine_v2.py"
   44|     t = ce.read_text(encoding="utf-8")
   45|     if "load_and_validate_state_contracts" in t:
   46|         print(f"{root.name}: crt already has contracts")
   47|         return
   48|     needle = """        self.detector  = RangeDetector(self.config)
   49|         self.telemetry = TelemetryCollector()"""
   50|     insert = """        # Phase-1 state contracts: load + validate once at construction (WHO declarations).
   51|         # Non-mutating — does NOT change gates, formulas, transitions, or model dispatch.
   52|         from config_layer.state_contract_loader import load_and_validate_state_contracts
   53|         self.state_contracts = load_and_validate_state_contracts()
   54|         self.detector  = RangeDetector(self.config)
   55|         self.telemetry = TelemetryCollector()"""
   56|     if needle not in t:
   57|         raise SystemExit("crt inject point missing")
   58|     t = t.replace(needle, insert, 1)
   59|     needle2 = """    # ── Public API ────────────────────────────────────────────
   60| 
   61|     @staticmethod
   62|     def _intrabar_trigger_price(trade: Trade, candle: Candle) -> float:"""
   63|     insert2 = """    # ── Public API ────────────────────────────────────────────
   64| 
   65|     def get_state_contract(self, state_id: Optional[str] = None):
   66|         \"\"\"Return the Phase-1 StateContract for ``state_id`` or the current SM state.
   67| 
   68|         Inspection only — does not resolve features or dispatch models.
   69|         \"\"\"
   70|         sid = state_id or self.state.current_state.name
   71|         return self.state_contracts.get(sid)
   72| 
   73|     @staticmethod
   74|     def _intrabar_trigger_price(trade: Trade, candle: Candle) -> float:"""
   75|     if needle2 not in t:
   76|         raise SystemExit("crt public api inject missing")
   77|     t = t.replace(needle2, insert2, 1)
   78|     ce.write_text(t, encoding="utf-8")
   79|     print(f"{root.name}: crt_engine_v2 patched")

### scripts.tmp_cert_worktrees:inject_active_models  (scripts/tmp_cert_worktrees.py:82-96)
   82| def inject_active_models(root: Path) -> None:
   83|     main_am = yaml.safe_load((MAIN / "active_models.yaml").read_text(encoding="utf-8"))
   84|     post_am_path = root / "active_models.yaml"
   85|     post_am = yaml.safe_load(post_am_path.read_text(encoding="utf-8"))
   86|     rt = post_am["crt"]["runtime"]
   87|     mrt = main_am["crt"]["runtime"]
   88|     rt["state_contract_schema_version"] = mrt["state_contract_schema_version"]
   89|     rt["state_contracts"] = mrt["state_contracts"]
   90|     if "cached_features_at_retest" in mrt:
   91|         rt["cached_features_at_retest"] = mrt["cached_features_at_retest"]
   92|     post_am_path.write_text(
   93|         yaml.dump(post_am, default_flow_style=False, sort_keys=False, allow_unicode=True),
   94|         encoding="utf-8",
   95|     )
   96|     print(f"{root.name}: active_models state_contracts injected")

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


============================== PACKET D-0645 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0645 (tier D) - root tools._tmp_cost_audit_replay:find
- Intended behaviour (spec):
  [tools] (authority: CLAUDE.md 3.1 step 1 (never put production logic in scripts/), 6.5; F-079)
  - tools/ holds operator/inspection utilities. No tools/ spec beyond the generic scripts card exists unless a more specific card below names an authority.
  - A tool that reads a measurement or capture must fail closed, not report a skipped measurement as absent (F-079).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): find
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### tools._tmp_cost_audit_replay:find  (tools/_tmp_cost_audit_replay.py:17-22)
   17| def find(d, key, path=""):
   18|     if isinstance(d, dict):
   19|         if key in d:
   20|             yield (path + "." + key if path else key), d[key]
   21|         for k, v in d.items():
   22|             yield from find(v, key, path + "." + k if path else k)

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

