EPIC-86 TIER D batch 89 (wave D3): 12 flows, ~1322 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0239#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0239#1/2 (tier D) - root scripts.backtest.manual_backtest:run
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run -> load_csv -> DynamicThreshold.__init__ -> adverse_slip -> atr -> body_ratio -> wick_size -> ema_momentum_kernel_score
- Called from: scripts.backtest.manual_backtest:soft_conf_score

CODE (only these functions are under review; STUBS are context only)
### scripts.backtest.manual_backtest:run  (scripts/backtest/manual_backtest.py:232-617)  [WINDOW 232-581 of a 386-line function: names defined above line 232 are out of view - list them under Need to see, do not guess]
  232| def run(csv_path: str) -> list[dict]:
  233|     candles = load_csv(csv_path)
  234|     instrument = Path(csv_path).stem.replace("_M15_real","").replace("_M15","").upper()
  235|     print(f"Loaded {len(candles):,} candles  |  {candles[0][0].date()} → {candles[-1][0].date()}  |  {instrument}")
  236| 
  237|     # state
  238|     capital         = INITIAL_CAPITAL
  239|     peak_capital    = INITIAL_CAPITAL
  240|     max_dd_r        = 0.0
  241|     cum_r           = 0.0
  242|     peak_cum_r      = 0.0
  243| 
  244|     buf: list       = []    # rolling candle buffer for ATR
  245|     htf_buf: list   = []    # HTF accumulation buffer
  246| 
  247|     # engine state
  248|     state = "RANGE"
  249|     direction       = None
  250|     sweep_price     = None
  251|     sweep_dir       = None
  252|     sweep_idx       = None
  253|     sweep_double    = False
  254|     prev_sweep_dir  = None
  255|     disp_candle     = None     # (o,h,l,c)
  256|     retest_candle   = None
  257|     retest_idx      = None
  258|     h_ref = l_ref   = eq = 0.0
  259|     range_size      = 0.0
  260| 
  261|     # soft conf
  262|     eval_soft_conf  = False
  263|     soft_conf_n     = 0
  264|     ema_fast_v      = 0.0
  265|     ema_slow_v      = 0.0
  266| 
  267|     # trade
  268|     in_trade        = False
  269|     trade_dir       = None
  270|     entry_raw       = 0.0
  271|     entry_fill      = 0.0
  272|     sl_price        = 0.0
  273|     tp1_price       = 0.0
  274|     tp2_price       = 0.0
  275|     tp1_hit         = False
  276|     trade_open_at   = None
  277|     trade_gauss     = 0.0
  278|     trade_regime    = ""
  279|     trade_risk_mult = 1.0
  280|     trade_risk_pct  = RISK_PCT
  281|     position_size   = 0.0
  282|     cached_feat     = None
  283| 
  284|     dyn_thresh      = DynamicThreshold()
  285|     trades          = []
  286|     candle_idx      = 0
  287|     warmup          = ATR_PERIOD * 3 + HTF_CANDLES
  288| 
  289|     prev_close      = None
  290| 
  291|     def update_emas(close: float):
  292|         nonlocal ema_fast_v, ema_slow_v
  293|         if ema_fast_v == 0.0:
  294|             ema_fast_v = ema_slow_v = close
  295|             return
  296|         af = 2.0 / (EMA_FAST + 1)
  297|         as_ = 2.0 / (EMA_SLOW + 1)
  298|         ema_fast_v = close * af + ema_fast_v * (1 - af)
  299|         ema_slow_v = close * as_ + ema_slow_v * (1 - as_)
  300| 
  301|     def reset():
  302|         nonlocal state, direction, sweep_price, sweep_dir, sweep_idx
  303|         nonlocal sweep_double, prev_sweep_dir, disp_candle, retest_candle
  304|         nonlocal retest_idx, h_ref, l_ref, eq, range_size
  305|         nonlocal eval_soft_conf, soft_conf_n, cached_feat
  306|         state = "RANGE"; direction = None; sweep_price = None
  307|         sweep_dir = None; sweep_idx = None; sweep_double = False
  308|         prev_sweep_dir = None; disp_candle = None
  309|         retest_candle = None; retest_idx = None
  310|         h_ref = l_ref = eq = range_size = 0.0
  311|         eval_soft_conf = False; soft_conf_n = 0; cached_feat = None
  312| 
  313|     def close_trade(exit_raw: float, reason: str, candle_dt: datetime, atr_val: float):
  314|         nonlocal in_trade, capital, peak_capital, max_dd_r, cum_r, peak_cum_r
  315|         nonlocal trade_dir, entry_raw, entry_fill, sl_price, tp1_hit, position_size
  316| 
  317|         spread_half = exit_raw * SPREAD_PCT / 2
  318|         x_slip = adverse_slip(atr_val)
  319|         if trade_dir == "LONG":
  320|             exit_fill = exit_raw - x_slip - spread_half
  321|         else:
  322|             exit_fill = exit_raw + x_slip + spread_half
  323| 
  324|         risk_dist = abs(entry_fill - sl_price)
  325|         price_move = (exit_fill - entry_fill) if trade_dir == "LONG" else (entry_fill - exit_fill)
  326|         pnl_pips   = price_move
  327|         pnl_rr     = pnl_pips / risk_dist if risk_dist > 0 else 0.0
  328| 
  329|         pnl_dollar = price_move * position_size
  330|         capital   += pnl_dollar
  331|         peak_capital = max(peak_capital, capital)
  332|         cum_r        += pnl_rr
  333|         peak_cum_r   = max(peak_cum_r, cum_r)
  334|         dd_r         = peak_cum_r - cum_r
  335|         nonlocal max_dd_r
  336|         max_dd_r = max(max_dd_r, dd_r)
  337| 
  338|         trades[-1].update({
  339|             "exit_price_raw": round(exit_raw, 5),
  340|             "exit_fill":      round(exit_fill, 5),
  341|             "exit_reason":    reason,
  342|             "pnl_rr_net":     round(pnl_rr, 4),
  343|             "closed_at":      candle_dt.isoformat(),
  344|             "capital_after":  round(capital, 2),
  345|         })
  346|         dyn_thresh.update(pnl_rr > 0)
  347|         in_trade = False
  348|         reset()
  349| 
  350|     # ── Main loop ──────────────────────────────────────────────────────────────
  351|     for i, (dt, o, h, l, c, v) in enumerate(candles):
  352|         candle_idx += 1
  353|         buf.append((dt, o, h, l, c, v))
  354|         if len(buf) > ATR_PERIOD * 3:
  355|             buf.pop(0)
  356|         htf_buf.append((dt, o, h, l, c, v))
  357| 
  358|         # EMA always updated
  359|         update_emas(c)
  360| 
  361|         # Skip warmup
  362|         if candle_idx < warmup:
  363|             prev_close = c
  364|             continue
  365| 
  366|         # ATR: pass (o,h,l,c) from buf; prev-close is index 3 (c) of preceding bar
  367|         atr_val = atr([(b[1],b[2],b[3],b[4]) for b in buf])
  368| 
  369|         # HTF range refresh (non-destructive in RANGE state, ignored mid-setup)
  370|         if len(htf_buf) > HTF_CANDLES:
  371|             # Exclude current candle — range must be formed from PRIOR candles only
  372|             window = htf_buf[-HTF_CANDLES-1:-1]
  373|             new_h   = max(b[2] for b in window)
  374|             new_l   = min(b[3] for b in window)
  375|             new_eq  = (new_h + new_l) / 2
  376|             new_sz  = new_h - new_l
  377|             if state == "RANGE":
  378|                 h_ref = new_h; l_ref = new_l; eq = new_eq; range_size = new_sz
  379| 
  380|         # ── Active trade management ──────────────────────────────────────────
  381|         if in_trade:
  382|             is_long = trade_dir == "LONG"
  383|             # SL check
  384|             sl_hit = (l <= sl_price) if is_long else (h >= sl_price)
  385|             # TP1 check
  386|             tp1_ok = (h >= tp1_price) if is_long else (l <= tp1_price)
  387|             # TP2 check
  388|             tp2_ok = (h >= tp2_price) if is_long else (l <= tp2_price)
  389| 
  390|             if not tp1_hit and tp1_ok:
  391|                 tp1_hit = True  # trail to breakeven conceptually, keep riding
  392| 
  393|             if tp2_ok:
  394|                 close_trade(tp2_price, "TP2", dt, atr_val)
  395|                 prev_close = c; continue
  396|             elif sl_hit:
  397|                 # cap exit at SL (prevents gap-through blowup)
  398|                 exit_at = sl_price
  399|                 close_trade(exit_at, "STOPPED", dt, atr_val)
  400|                 prev_close = c; continue
  401| 
  402|         # ── State machine ─────────────────────────────────────────────────────
  403|         pc = prev_close if prev_close else c
  404| 
  405|         if state == "RANGE":
  406|             if h_ref == 0.0:
  407|                 prev_close = c; continue
  408| 
  409|             # Detect sweep
  410|             swept_high = h > h_ref and c < h_ref
  411|             swept_low  = l < l_ref and c > l_ref
  412| 
  413|             if swept_high or swept_low:
  414|                 new_dir = "SHORT" if swept_high else "LONG"
  415|                 new_price = h if swept_high else l
  416|                 double = (prev_sweep_dir is not None and prev_sweep_dir != new_dir)
  417|                 prev_sweep_dir = sweep_dir
  418|                 sweep_dir   = new_dir
  419|                 sweep_price = new_price
  420|                 sweep_idx   = candle_idx
  421|                 sweep_double = double
  422|                 state = "SWEEP"
  423| 
  424|         elif state == "SWEEP":
  425|             age = candle_idx - sweep_idx
  426|             if age > SWEEP_MAX_AGE:
  427|                 reset(); prev_close = c; continue
  428| 
  429|             # Displacement check
  430|             br = body_ratio(o, h, l, c)
  431|             ws = wick_size(o, h, l, c)
  432|             move = abs(c - o)
  433| 
  434|             if (move >= DISP_MIN_MOVE_ATR * atr_val and
  435|                 br   >= DISP_BODY_MIN and
  436|                 ws   >= DISP_WICK_MIN_ATR * atr_val):
  437|                 # direction: same as sweep
  438|                 direction  = sweep_dir
  439|                 disp_candle = (o, h, l, c)
  440|                 state = "DISPLACEMENT"
  441| 
  442|         elif state == "DISPLACEMENT":
  443|             is_long = (direction == "LONG")
  444|             disp_c  = disp_candle
  445|             # Expansion: price continues in direction beyond disp_close + guard
  446|             guard = EXPANSION_ATR_MIN * atr_val
  447|             if is_long  and c > disp_c[3] + guard:
  448|                 state = "EXPANSION"
  449|             elif not is_long and c < disp_c[3] - guard:
  450|                 state = "EXPANSION"
  451| 
  452|         elif state == "EXPANSION":
  453|             if range_size == 0.0:
  454|                 prev_close = c; continue
  455|             is_long = (direction == "LONG")
  456| 
  457|             # Adaptive retest ceiling
  458|             static_ceil = RETEST_RANGE_FRAC * range_size
  459|             atr_ceil    = RETEST_ATR_FRAC * atr_val
  460|             ceiling     = min(static_ceil, atr_ceil)
  461| 
  462|             depth_from_bound = (c - l_ref) if is_long else (h_ref - c)
  463| 
  464|             if depth_from_bound <= ceiling:
  465|                 # Depth as fraction of displacement move for Gaussian
  466|                 disp_move = abs(disp_candle[3] - disp_candle[0])
  467|                 if disp_move > 0:
  468|                     retrace = abs(c - disp_candle[3]) / disp_move
  469|                     cached_feat = {
  470|                         "retest_depth": min(max(retrace, 0.0), 1.0),
  471|                         "body_ratio":   disp_candle[0],   # displacement body
  472|                         "disp_str":     wick_size(*disp_candle) / atr_val if atr_val > 0 else 0.0,
  473|                         "retest_idx":   candle_idx,
  474|                     }
  475|                     # Use displacement candle body_ratio properly
  476|                     cached_feat["body_ratio"] = body_ratio(*disp_candle)
  477|                 retest_candle = (o, h, l, c)
  478|                 retest_idx    = candle_idx
  479|                 state = "RETEST"
  480|                 eval_soft_conf = True
  481|                 soft_conf_n    = 0
  482| 
  483|         elif eval_soft_conf:
  484|             soft_conf_n += 1
  485|             if range_size == 0.0 or cached_feat is None:
  486|                 eval_soft_conf = False; reset()
  487|                 prev_close = c; continue
  488| 
  489|             is_long = (direction == "LONG")
  490| 
  491|             # Gaussian score
  492|             candles_since = candle_idx - (cached_feat.get("retest_idx", candle_idx))
  493|             gs = ema_momentum_kernel_score(
  494|                 cached_feat["retest_depth"],
  495|                 cached_feat["body_ratio"],
  496|                 cached_feat["disp_str"],
  497|                 candles_since,
  498|             )
  499| 
  500|             # Regime
  501|             regime = detect_regime(atr_val, c, pc, c)
  502|             rm     = risk_multiplier_for(regime)
  503| 
  504|             # Soft confirmation C
  505|             C = soft_conf_score(
  506|                 (o, h, l, c, v), direction,
  507|                 ema_fast_v, ema_slow_v, atr_val,
  508|                 h_ref, l_ref, range_size,
  509|                 abs(disp_candle[3] - disp_candle[0]) if disp_candle else 0.0,
  510|             )
  511| 
  512|             G = gs["score"]
  513|             S = fusion_score(G, C)
  514| 
  515|             threshold = dyn_thresh.threshold()
  516| 
  517|             if S >= TIER2_THRESH and S >= threshold:
  518|                 # Range position filter
  519|                 entry_p = retest_candle[3] if retest_candle else c  # retest close
  520|                 mid     = (h_ref + l_ref) / 2
  521|                 if (is_long and entry_p > mid) or (not is_long and entry_p < mid):
  522|                     eval_soft_conf = False; reset()
  523|                     prev_close = c; continue
  524| 
  525|                 # Build trade
  526|                 if disp_candle is None:
  527|                     eval_soft_conf = False; reset()
  528|                     prev_close = c; continue
  529| 
  530|                 sl_raw = (disp_candle[2] - SL_BUFFER_ATR * atr_val) if is_long \
  531|                     else (disp_candle[1] + SL_BUFFER_ATR * atr_val)
  532| 
  533|                 # Inverted SL guard
  534|                 if (is_long and sl_raw >= entry_p) or (not is_long and sl_raw <= entry_p):
  535|                     eval_soft_conf = False; reset()
  536|                     prev_close = c; continue
  537| 
  538|                 spread_half = entry_p * SPREAD_PCT / 2
  539|                 e_slip = adverse_slip(atr_val)
  540|                 entry_fill_val = (entry_p + e_slip + spread_half) if is_long \
  541|                     else (entry_p - e_slip - spread_half)
  542| 
  543|                 risk_dist = abs(entry_fill_val - sl_raw)
  544|                 if risk_dist == 0:
  545|                     eval_soft_conf = False; reset()
  546|                     prev_close = c; continue
  547| 
  548|                 # Tiered sizing
  549|                 base_risk = RISK_PCT if S >= TIER1_THRESH else RISK_PCT * 0.5
  550|                 final_risk = base_risk * rm
  551|                 risk_dollar = capital * final_risk
  552|                 pos_sz = risk_dollar / risk_dist
  553| 
  554|                 tp1_p = entry_p + TP1_ATR * atr_val if is_long else entry_p - TP1_ATR * atr_val
  555|                 tp2_p = entry_p + TP2_ATR * atr_val if is_long else entry_p - TP2_ATR * atr_val
  556| 
  557|                 trade_dir       = "LONG" if is_long else "SHORT"
  558|                 entry_raw       = entry_p
  559|                 entry_fill      = entry_fill_val
  560|                 sl_price        = sl_raw
  561|                 tp1_price       = tp1_p
  562|                 tp2_price       = tp2_p
  563|                 tp1_hit         = False
  564|                 trade_gauss     = round(G, 4)
  565|                 trade_regime    = regime
  566|                 trade_risk_mult = rm
  567|                 trade_risk_pct  = final_risk
  568|                 position_size   = pos_sz
  569|                 trade_open_at   = dt
  570|                 in_trade        = True
  571|                 eval_soft_conf  = False
  572| 
  573|                 trades.append({
  574|                     "trade_id":       f"CRT-{len(trades)+1:04d}",
  575|                     "opened_at":      dt.isoformat(),
  576|                     "direction":      trade_dir,
  577|                     "entry_price_raw": round(entry_raw, 5),
  578|                     "entry_fill":     round(entry_fill, 5),
  579|                     "sl":             round(sl_price, 5),
  580|                     "tp1":            round(tp1_price, 5),
  581|                     "tp2":            round(tp2_price, 5),
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.backtest.manual_backtest:detect_regime  scripts/backtest/manual_backtest.py:168  `def detect_regime(atr_val: float, price: float, prev_close: float, close: float) -> str:`
- scripts.backtest.manual_backtest:risk_multiplier_for  scripts/backtest/manual_backtest.py:179  `def risk_multiplier_for(regime: str) -> float:`
- scripts.backtest.manual_backtest:soft_conf_score  scripts/backtest/manual_backtest.py:132  `def soft_conf_score(`
- scripts.backtest.manual_backtest:fusion_score  scripts/backtest/manual_backtest.py:164  `def fusion_score(G: float, C: float) -> float:`
- scripts.backtest.manual_backtest:gaussian  scripts/backtest/manual_backtest.py:96  `def gaussian(x: float, mu: float, s2: float) -> float:`
TRIVIAL (omitted, <= 4 lines): DynamicThreshold.__init__, adverse_slip, body_ratio, wick_size

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.threshold[2]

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


============================== PACKET D-0239#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0239#2/2 (tier D) - root scripts.backtest.manual_backtest:run
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run -> load_csv -> DynamicThreshold.__init__ -> adverse_slip -> atr -> body_ratio -> wick_size -> ema_momentum_kernel_score
- Called from: scripts.backtest.manual_backtest:soft_conf_score

CODE (only these functions are under review; STUBS are context only)
### scripts.backtest.manual_backtest:run  (scripts/backtest/manual_backtest.py:232-617)  [WINDOW 552-617 of a 386-line function: names defined above line 552 are out of view - list them under Need to see, do not guess]
  232| def run(csv_path: str) -> list[dict]:
  233|     candles = load_csv(csv_path)
  234|     instrument = Path(csv_path).stem.replace("_M15_real","").replace("_M15","").upper()
  235|     print(f"Loaded {len(candles):,} candles  |  {candles[0][0].date()} → {candles[-1][0].date()}  |  {instrument}")
  236| 
  237|     # state
  238|     capital         = INITIAL_CAPITAL
  ...
  552|                 pos_sz = risk_dollar / risk_dist
  553| 
  554|                 tp1_p = entry_p + TP1_ATR * atr_val if is_long else entry_p - TP1_ATR * atr_val
  555|                 tp2_p = entry_p + TP2_ATR * atr_val if is_long else entry_p - TP2_ATR * atr_val
  556| 
  557|                 trade_dir       = "LONG" if is_long else "SHORT"
  558|                 entry_raw       = entry_p
  559|                 entry_fill      = entry_fill_val
  560|                 sl_price        = sl_raw
  561|                 tp1_price       = tp1_p
  562|                 tp2_price       = tp2_p
  563|                 tp1_hit         = False
  564|                 trade_gauss     = round(G, 4)
  565|                 trade_regime    = regime
  566|                 trade_risk_mult = rm
  567|                 trade_risk_pct  = final_risk
  568|                 position_size   = pos_sz
  569|                 trade_open_at   = dt
  570|                 in_trade        = True
  571|                 eval_soft_conf  = False
  572| 
  573|                 trades.append({
  574|                     "trade_id":       f"CRT-{len(trades)+1:04d}",
  575|                     "opened_at":      dt.isoformat(),
  576|                     "direction":      trade_dir,
  577|                     "entry_price_raw": round(entry_raw, 5),
  578|                     "entry_fill":     round(entry_fill, 5),
  579|                     "sl":             round(sl_price, 5),
  580|                     "tp1":            round(tp1_price, 5),
  581|                     "tp2":            round(tp2_price, 5),
  582|                     "ema_momentum_kernel_score": trade_gauss,
  583|                     "fusion_score":   round(S, 4),
  584|                     "regime":         regime,
  585|                     "risk_multiplier": rm,
  586|                     "risk_pct":       round(final_risk, 5),
  587|                     "position_size":  round(pos_sz, 4),
  588|                     "capital_before": round(capital, 2),
  589|                     # filled on close:
  590|                     "exit_price_raw": None,
  591|                     "exit_fill":      None,
  592|                     "exit_reason":    None,
  593|                     "pnl_rr_net":     None,
  594|                     "closed_at":      None,
  595|                     "capital_after":  None,
  596|                 })
  597|                 # Do NOT reset here — trade is open, state cleared above
  598| 
  599|             elif soft_conf_n >= SOFT_CONF_WINDOW:
  600|                 eval_soft_conf = False
  601|                 reset()
  602| 
  603|         # Gap/weekend reset (no active trade mid-setup)
  604|         if prev_close is not None and not in_trade:
  605|             gap_min = (dt - candles[i-1][0]).total_seconds() / 60 if i > 0 else 0
  606|             if gap_min > 120:
  607|                 reset()
  608| 
  609|         # Forced close on end-of-data
  610|         prev_close = c
  611| 
  612|     # Force-close if open at end
  613|     if in_trade and trades:
  614|         atr_last = atr([(b[1],b[2],b[3],b[4]) for b in buf])
  615|         close_trade(candles[-1][4], "BACKTEST_END", candles[-1][0], atr_last)
  616| 
  617|     return trades
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.backtest.manual_backtest:detect_regime  scripts/backtest/manual_backtest.py:168  `def detect_regime(atr_val: float, price: float, prev_close: float, close: float) -> str:`
- scripts.backtest.manual_backtest:risk_multiplier_for  scripts/backtest/manual_backtest.py:179  `def risk_multiplier_for(regime: str) -> float:`
- scripts.backtest.manual_backtest:soft_conf_score  scripts/backtest/manual_backtest.py:132  `def soft_conf_score(`
- scripts.backtest.manual_backtest:fusion_score  scripts/backtest/manual_backtest.py:164  `def fusion_score(G: float, C: float) -> float:`
- scripts.backtest.manual_backtest:gaussian  scripts/backtest/manual_backtest.py:96  `def gaussian(x: float, mu: float, s2: float) -> float:`
TRIVIAL (omitted, <= 4 lines): DynamicThreshold.__init__, adverse_slip, body_ratio, wick_size

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.threshold[2]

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


============================== PACKET D-0243 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0243 (tier D) - root scripts.context.discussion:main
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
### scripts.context.discussion:main  (scripts/context/discussion.py:26-51)
   26| def main() -> None:
   27|     ap = argparse.ArgumentParser(description=__doc__)
   28|     g = ap.add_mutually_exclusive_group(required=True)
   29|     g.add_argument("--full", action="store_true", help="whole discussion from start")
   30|     g.add_argument("--rewind", metavar="TURN_ID", help="discussion as it stood up to TURN_ID")
   31|     g.add_argument("--digest", action="store_true", help="compact 'discussion so far'")
   32|     g.add_argument("--verify", action="store_true", help="re-hash stored turns vs the ledger")
   33|     args = ap.parse_args()
   34| 
   35|     if args.verify:
   36|         problems = TurnLedger().verify()
   37|         if problems:
   38|             print("INTEGRITY PROBLEMS:")
   39|             for p in problems:
   40|                 print(f"  - {p}")
   41|             sys.exit(1)
   42|         print("ledger integrity: OK (all verbatim turns match)")
   43|         return
   44| 
   45|     records = D.load_records()
   46|     if args.full:
   47|         print(D.full(records))
   48|     elif args.rewind:
   49|         print(D.rewind(records, args.rewind))
   50|     else:
   51|         print(D.digest(records))
STUBS (callees outside this flow - signature + first docstring line only)
- multi_llm.turn_ledger:TurnLedger.__init__  src/multi_llm/turn_ledger.py:133  `def __init__(self, root: "Path | str" = _DEFAULT_ROOT):`
- multi_llm.discussion:load_records  src/multi_llm/discussion.py:25  `def load_records(root: "Path | str | None" = None) -> list[TurnRecord]:`
- multi_llm.discussion:full  src/multi_llm/discussion.py:74  `def full(records: list[TurnRecord]) -> str:`
- multi_llm.discussion:rewind  src/multi_llm/discussion.py:78  `def rewind(records: list[TurnRecord], turn_id: str) -> str:`  - View-only time-travel: the discussion as it stood up to and including `turn_id`.
- multi_llm.discussion:digest  src/multi_llm/discussion.py:92  `def digest(records: list[TurnRecord], limit: int = 14) -> str:`  - Compact 'discussion so far' — the most recent `limit` turns + accumulated state.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.verify[3]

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


============================== PACKET D-0244 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0244 (tier D) - root scripts.context.log_turn:main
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
### scripts.context.log_turn:main  (scripts/context/log_turn.py:29-60)
   29| def main() -> None:
   30|     ap = argparse.ArgumentParser(description=__doc__)
   31|     ap.add_argument("--actor", required=True, help=f"one of {', '.join(ROLES)} (case-insensitive)")
   32|     ap.add_argument("--in", dest="infile", required=True, help="file with the model's full response")
   33|     ap.add_argument("--story", default="", help="STORY-x.y id this turn is about (optional)")
   34|     ap.add_argument("--cycle", default=None, help="cycle id (default: cycle_YYYYMMDD)")
   35|     ap.add_argument("--parent", default="", help="parent turn_id (the previous turn in the cycle)")
   36|     ap.add_argument("--model-version", default="", help="e.g. gemini-2.5-pro / gpt-5 / claude-opus-4-8")
   37|     ap.add_argument("--prompt", default="", help="optional file with the prompt that was given")
   38|     ap.add_argument("--pack", default="", help="optional pack file handed to the model (records its fingerprint)")
   39|     args = ap.parse_args()
   40| 
   41|     response_text = Path(args.infile).read_text(encoding="utf-8")
   42|     prompt_text = Path(args.prompt).read_text(encoding="utf-8") if args.prompt else ""
   43|     fingerprint = ""
   44|     if args.pack and Path(args.pack).exists():
   45|         fingerprint = hashlib.sha256(Path(args.pack).read_bytes()).hexdigest()[:16]
   46| 
   47|     rec = TurnLedger().append(
   48|         actor=args.actor,
   49|         response_text=response_text,
   50|         story_id=args.story,
   51|         cycle_id=args.cycle,
   52|         parent_turn_id=args.parent,
   53|         model_version=args.model_version,
   54|         context_fingerprint=fingerprint,
   55|         pack_ref=args.pack,
   56|         prompt_text=prompt_text,
   57|     )
   58|     print(f"logged {rec.turn_id} [{rec.actor}] cycle={rec.cycle_id} "
   59|           f"next_actor={rec.next_actor or '?'} story={rec.story_id or '-'}")
   60|     print(f"  verbatim: multi_llm/{rec.response_ref}")
STUBS (callees outside this flow - signature + first docstring line only)
- multi_llm.turn_ledger:TurnLedger.__init__  src/multi_llm/turn_ledger.py:133  `def __init__(self, root: "Path | str" = _DEFAULT_ROOT):`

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


============================== PACKET D-0247 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0247 (tier D) - root scripts.control_plane.run_server:main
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
### scripts.control_plane.run_server:main  (scripts/control_plane/run_server.py:15-20)
   15| def main() -> None:
   16|     parser = argparse.ArgumentParser(description="Run CRT Web Control Plane.")
   17|     parser.add_argument("--host", default="127.0.0.1")
   18|     parser.add_argument("--port", type=int, default=8787)
   19|     args = parser.parse_args()
   20|     run_server(host=args.host, port=args.port)
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.server:run_server  src/control_plane/server.py:2294  `def run_server(host: str = "127.0.0.1", port: int = 8787) -> None:`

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


============================== PACKET D-0272 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0272 (tier D) - root scripts.export.regen_bitnet_35:make_layer
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): make_layer
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.export.regen_bitnet_35:make_layer  (scripts/export/regen_bitnet_35.py:52-59)
   52| def make_layer(in_dim: int, out_dim: int, name: str) -> dict:
   53|     """Generate a single BitNet layer with random binary weights and calibrated scales."""
   54|     weights = [
   55|         [random.randint(0, 1) for _ in range(in_dim)]
   56|         for _ in range(out_dim)
   57|     ]
   58|     scale = [round(random.uniform(0.8, 1.2), 6) for _ in range(out_dim)]
   59|     return {"name": name, "weights": weights, "scale": scale}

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


============================== PACKET D-0358 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0358 (tier D) - root scripts.metrics.extract_metrics:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> parse_metrics -> _parse_values -> _filter_since
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.metrics.extract_metrics:main  (scripts/metrics/extract_metrics.py:90-134)
   90| def main() -> int:
   91|     ap = argparse.ArgumentParser(
   92|         description="Extract optional **Metrics** self-report blocks (read-only, no authority)."
   93|     )
   94|     ap.add_argument("--file", default=str(_DEFAULT_LOG),
   95|                     help="log file to scan (default: repo-root assistant_project.md)")
   96|     ap.add_argument("--since", default=None, metavar="YYYY-MM-DD",
   97|                     help="only records dated on/after this ISO date")
   98|     ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
   99|     args = ap.parse_args()
  100| 
  101|     # Lazy import so the pure parser stays import-light and the test needs no src on path.
  102|     if str(_ROOT) not in sys.path:
  103|         sys.path.insert(0, str(_ROOT))
  104|     from src.utils.console_safe import safe_print
  105| 
  106|     path = Path(args.file)
  107|     if not path.exists():
  108|         safe_print(f"extract_metrics: log not found → {path}", file=sys.stderr)
  109|         return 1
  110| 
  111|     records = parse_metrics(path.read_text(encoding="utf-8"))
  112|     if args.since:
  113|         records = _filter_since(records, args.since)
  114| 
  115|     if args.json:
  116|         safe_print(json.dumps(records, indent=2, ensure_ascii=False))
  117|         return 0
  118| 
  119|     if not records:
  120|         safe_print(
  121|             "extract_metrics: 0 Metrics blocks found. "
  122|             "The **Metrics** convention is PROSPECTIVE — historical entries predate it. "
  123|             "Append a block to a future SESSION LOG entry to start tracking."
  124|         )
  125|         return 0
  126| 
  127|     safe_print(f"extract_metrics: {len(records)} Metrics block(s) in {path.name}")
  128|     for r in records:
  129|         date = r["date"] or "????-??-??"
  130|         fields = " ".join(f"{k}:{v}" for k, v in r["fields"].items())
  131|         safe_print(f"  [{date}] {fields}")
  132|         if r["notes"]:
  133|             safe_print(f"           Notes: {r['notes']}")
  134|     return 0

### scripts.metrics.extract_metrics:parse_metrics  (scripts/metrics/extract_metrics.py:63-82)
   63| def parse_metrics(text: str) -> list[dict]:
   64|     """
   65|     Pure parser: extract every Metrics block from log text.
   66| 
   67|     Returns a list of records: {"fields": {...}, "notes": str|None, "date": "YYYY-MM-DD"|None}.
   68|     Each block is tagged with the nearest preceding ``Date:`` line (the enclosing entry). Empty
   69|     or block-free input yields an empty list (prospective-by-design).
   70|     """
   71|     records: list[dict] = []
   72|     for m in _BLOCK_RE.finditer(text):
   73|         preceding = text[: m.start()]
   74|         dates = _DATE_RE.findall(preceding)
   75|         records.append(
   76|             {
   77|                 "fields": _parse_values(m.group("values")),
   78|                 "notes": (m.group("notes").strip() if m.group("notes") else None),
   79|                 "date": (dates[-1] if dates else None),
   80|             }
   81|         )
   82|     return records

### scripts.metrics.extract_metrics:_parse_values  (scripts/metrics/extract_metrics.py:49-60)
   49| def _parse_values(line: str) -> dict[str, str]:
   50|     """Split a 'GP:1|Act:Redirect|...' value line into an ordered dict (stable FIELDS order)."""
   51|     pairs: dict[str, str] = {}
   52|     for token in line.strip().split("|"):
   53|         if ":" not in token:
   54|             continue
   55|         key, value = token.split(":", 1)
   56|         pairs[key.strip()] = value.strip()
   57|     # Re-key in canonical order; preserve any unexpected keys at the end for visibility.
   58|     ordered = {f: pairs[f] for f in FIELDS if f in pairs}
   59|     ordered.update({k: v for k, v in pairs.items() if k not in FIELDS})
   60|     return ordered
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): _filter_since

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


============================== PACKET D-0361 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0361 (tier D) - root scripts.misc.run_parity:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.misc.run_parity:main  (scripts/misc/run_parity.py:37-106)
   37| def main():
   38|     p = argparse.ArgumentParser(description="C++/Python BitNet parity runner")
   39|     p.add_argument(
   40|         "--work-dir", default="results/parity",
   41|         help="Directory for intermediate artefacts (created if missing)",
   42|     )
   43|     p.add_argument(
   44|         "--n-vectors", default=200, type=int,
   45|         help="Number of test vectors to generate",
   46|     )
   47|     args = p.parse_args()
   48| 
   49|     work_dir = Path(args.work_dir)
   50|     work_dir.mkdir(parents=True, exist_ok=True)
   51| 
   52|     # Step 1 — generate test vectors
   53|     _run(
   54|         [sys.executable, str(_GEN_VECTORS)],
   55|         cwd=work_dir,
   56|         label="Step 1/4  generate_vectors.py",
   57|     )
   58| 
   59|     # Step 2 — export model
   60|     _run(
   61|         [sys.executable, str(_EXPORT_MODEL)],
   62|         cwd=work_dir,
   63|         label="Step 2/4  export_model.py",
   64|     )
   65| 
   66|     # Step 3 — Python inference
   67|     _run(
   68|         [sys.executable, str(_PY_RUNNER)],
   69|         cwd=work_dir,
   70|         label="Step 3/4  python_runner.py",
   71|     )
   72| 
   73|     # Step 4 — C++ inference
   74|     if not _CPP_RUNNER.exists():
   75|         print(f"\n[SKIP] cpp_runner.exe not found at {_CPP_RUNNER}. Skipping C++ step.")
   76|         sys.exit(0)
   77| 
   78|     _run(
   79|         [str(_CPP_RUNNER)],
   80|         cwd=work_dir,
   81|         label="Step 4/4  cpp_runner.exe",
   82|     )
   83| 
   84|     # Step 5 — compare
   85|     py_path  = work_dir / "python_outputs.json"
   86|     cpp_path = work_dir / "cpp_outputs.json"
   87| 
   88|     py_out  = json.loads(py_path.read_text())
   89|     cpp_out = json.loads(cpp_path.read_text())
   90| 
   91|     mismatches = []
   92|     for i, (py, cpp) in enumerate(zip(py_out, cpp_out)):
   93|         py_val  = float(py["final"])
   94|         cpp_val = float(cpp["final"])
   95|         if not math.isclose(py_val, cpp_val, abs_tol=1e-5):
   96|             mismatches.append((i, py_val, cpp_val))
   97| 
   98|     print(f"\n{'─'*60}\nParity result: {len(py_out)} vectors compared\n{'─'*60}")
   99|     if mismatches:
  100|         print(f"[FAIL] {len(mismatches)} mismatch(es):")
  101|         for idx, py_val, cpp_val in mismatches:
  102|             print(f"  [{idx}]  Python={py_val:.8f}  C++={cpp_val:.8f}  diff={abs(py_val-cpp_val):.2e}")
  103|         sys.exit(1)
  104|     else:
  105|         print("[PASS] All outputs match within abs_tol=1e-5")
  106|         sys.exit(0)

### scripts.misc.run_parity:_run  (scripts/misc/run_parity.py:29-34)
   29| def _run(cmd, cwd, label):
   30|     print(f"\n{'─'*60}\n{label}\n{'─'*60}")
   31|     result = subprocess.run(cmd, cwd=str(cwd), capture_output=False)
   32|     if result.returncode != 0:
   33|         print(f"[FAIL] {label} exited with code {result.returncode}")
   34|         sys.exit(result.returncode)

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


============================== PACKET D-0366 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0366 (tier D) - root scripts.rag_index:cmd_query
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cmd_query -> cmd_metrics [i] -> cmd_status [i] -> cmd_discover [i] -> cmd_verify [i] -> main [i] -> cmd_index
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.rag_index:cmd_query  (scripts/rag_index.py:46-75)
   46| def cmd_query(args: list[str]) -> None:
   47|     if not args or args[0].startswith("--"):
   48|         print("Usage: python scripts/rag_index.py query <query_text> [--explain] [--top-k N]")
   49|         return
   50|     query = args[0]
   51|     top_k = 10
   52|     explain = "--explain" in args
   53|     domain_filter = None
   54|     i = 1
   55|     while i < len(args):
   56|         if args[i] == "--domain" and i + 1 < len(args):
   57|             domain_filter = args[i + 1]
   58|             i += 2
   59|         elif args[i] == "--top-k" and i + 1 < len(args):
   60|             top_k = int(args[i + 1])
   61|             i += 2
   62|         else:
   63|             i += 1
   64| 
   65|     pipe = RetrievalPipeline()
   66|     ctx = pipe.retrieve_assembly(query, top_k=top_k, domain_filter=domain_filter)
   67|     print(pipe.retriever.format_for_claude(ctx) if explain else format_context(ctx))
   68|     print("\n--- Metrics ---")
   69|     print(f"Retrieval time: {ctx.retrieval_time_ms}ms")
   70|     print(f"Truth classes: {', '.join(sorted(ctx.domains_covered))}")
   71|     print(f"Spans: {ctx.total_chunks}  ·  flags: {len(ctx.divergence_flags)}")
   72|     if explain and ctx.divergence_flags:
   73|         print("--- Divergence ---")
   74|         for fl in ctx.divergence_flags:
   75|             print(f"  [{fl.kind}] {fl.detail}")

### scripts.rag_index:cmd_metrics  (scripts/rag_index.py:78-87)
   78| def cmd_metrics(_args: list[str]) -> None:
   79|     pipe = RetrievalPipeline()
   80|     metrics = pipe.metrics()
   81|     print("=== RAG Pipeline Metrics ===")
   82|     print(f"Total docs indexed:     {metrics.total_docs_indexed}")
   83|     print(f"Total chunks indexed:   {metrics.total_chunks_indexed}")
   84|     print(f"Total queries:          {metrics.total_queries}")
   85|     print(f"Avg query latency:      {metrics.avg_query_latency_ms:.1f}ms")
   86|     print(f"Recall@K:               {metrics.recall_at_k:.3f}")
   87|     print(f"MRR:                    {metrics.mrr:.3f}")

### scripts.rag_index:cmd_discover  (scripts/rag_index.py:95-109)
   95| def cmd_discover(_args: list[str]) -> None:
   96|     config = build_default_config()
   97|     discoverer = CorpusDiscoverer(config)
   98|     docs = discoverer.discover()
   99|     by_class: dict[str, list[str]] = {}
  100|     for doc in docs:
  101|         rel = doc.metadata.get("filepath", str(doc.path))
  102|         by_class.setdefault(doc.truth_class, []).append(rel)
  103|     print(f"Discovered {len(docs)} documents:")
  104|     for tc, paths in sorted(by_class.items()):
  105|         print(f"\n  {tc} ({len(paths)} files):")
  106|         for p in paths[:10]:
  107|             print(f"    - {p}")
  108|         if len(paths) > 10:
  109|             print(f"    ... and {len(paths) - 10} more")

### scripts.rag_index:cmd_verify  (scripts/rag_index.py:112-119)
  112| def cmd_verify(args: list[str]) -> None:
  113|     if len(args) < 1:
  114|         print("Usage: python scripts/rag_index.py verify <query_or_claim> [--ground]")
  115|         return
  116|     query = args[0]
  117|     gate = GroundingGate()
  118|     result = gate.verify(query, ground="--ground" in args)
  119|     print(json.dumps(result, indent=2, default=str))

### scripts.rag_index:main  (scripts/rag_index.py:122-146)
  122| def main() -> None:
  123|     argv = sys.argv[1:]
  124|     if not argv:
  125|         print(__doc__)
  126|         return
  127|     # Allow: python scripts/rag_index.py --rebuild
  128|     if argv[0] in ("--rebuild", "--incremental"):
  129|         cmd_index(argv)
  130|         return
  131|     command = argv[0]
  132|     args = argv[1:]
  133|     commands = {
  134|         "index": cmd_index,
  135|         "incremental": lambda a: cmd_index(["--rebuild"] + a),
  136|         "query": cmd_query,
  137|         "metrics": cmd_metrics,
  138|         "discover": cmd_discover,
  139|         "verify": cmd_verify,
  140|         "status": cmd_status,
  141|     }
  142|     if command in commands:
  143|         commands[command](args)
  144|     else:
  145|         print(f"Unknown command: {command}")
  146|         print(__doc__)

### scripts.rag_index:cmd_index  (scripts/rag_index.py:32-43)
   32| def cmd_index(args: list[str]) -> None:
   33|     rebuild = "--rebuild" in args or "index" == (args[0] if args else "")
   34|     # also accept bare: rag_index.py --rebuild
   35|     rebuild = "--rebuild" in args
   36|     pipe = RetrievalPipeline()
   37|     t0 = time.time()
   38|     total = pipe.index(rebuild=rebuild or True)
   39|     elapsed = time.time() - t0
   40|     print(f"Indexed {total} chunks in {elapsed:.2f}s")
   41|     print(f"Index dir: {pipe.config.index_dir}")
   42|     st = pipe.index_store.status()
   43|     print(json.dumps({k: st[k] for k in st if k != "manifest"}, indent=2))
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval:RetrievalPipeline.__init__  src/retrieval/__init__.py:74  `def __init__(self, config: RetrievalConfig | None = None) -> None:`
- retrieval.claude_integration:format_context  src/retrieval/claude_integration.py:52  `def format_context(ctx: ContextAssembly, compact: bool = False) -> str:`
- retrieval:RetrievalPipeline.retrieve_assembly  src/retrieval/__init__.py:110  `def retrieve_assembly(`
- retrieval.retriever:Retriever.format_for_claude  src/retrieval/retriever.py:167  `def format_for_claude(self, ctx: ContextAssembly) -> str:`  - Tier-partitioned prompt block — never a blended paragraph.
- retrieval:RetrievalPipeline.metrics  src/retrieval/__init__.py:127  `def metrics(self) -> MetricsSnapshot:`
- retrieval.index_store:IndexStore.status  src/retrieval/index_store.py:171  `def status(self) -> dict[str, Any]:`  - Return index presence + counts without opening DuckDB.
- retrieval.config:build_default_config  src/retrieval/config.py:154  `def build_default_config() -> RetrievalConfig:`  - Build a RetrievalConfig from the literals that ran when fields had defaults.
- retrieval.corpus:CorpusDiscoverer.__init__  src/retrieval/corpus.py:72  `def __init__(self, config: RetrievalConfig) -> None:`
- retrieval.corpus:CorpusDiscoverer.discover  src/retrieval/corpus.py:77  `def discover(self) -> list[Document]:`  - Walk the repository and return all indexable documents.
- retrieval.claude_integration:GroundingGate.__init__  src/retrieval/claude_integration.py:132  `def __init__(self, pipeline: RetrievalPipeline | None = None) -> None:`
TRIVIAL (omitted, <= 4 lines): cmd_status

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.verify[3]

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


============================== PACKET D-0371 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0371 (tier D) - root scripts.research._fix_eval_auc:load_corpus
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_corpus -> compute_auc [i] -> has_engines -> compute_ic [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research._fix_eval_auc:compute_auc  (scripts/research/_fix_eval_auc.py:22-30)
   22| def compute_auc(traces, engine_key):
   23|     pairs = [(t[engine_key], 1 if t["outcome"] == "TP_HIT" else 0)
   24|              for t in traces if has_engines(t) and t[engine_key] is not None]
   25|     if len(pairs) < 10:
   26|         return 0.0
   27|     try:
   28|         return float(roc_auc_score([p[1] for p in pairs], [p[0] for p in pairs]))
   29|     except Exception:
   30|         return 0.0

### scripts.research._fix_eval_auc:compute_ic  (scripts/research/_fix_eval_auc.py:32-38)
   32| def compute_ic(traces, engine_key):
   33|     pairs = [(t[engine_key], 1 if t["outcome"] == "TP_HIT" else 0)
   34|              for t in traces if has_engines(t) and t[engine_key] is not None]
   35|     if len(pairs) < 10:
   36|         return 0.0
   37|     r, _ = spearmanr([p[0] for p in pairs], [p[1] for p in pairs])
   38|     return float(r) if not np.isnan(r) else 0.0
TRIVIAL (omitted, <= 4 lines): load_corpus, has_engines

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


============================== PACKET D-0372 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0372 (tier D) - root scripts.research._watch_h_rr:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> hrr_pids
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research._watch_h_rr:main  (scripts/research/_watch_h_rr.py:41-70)
   41| def main() -> int:
   42|     t0 = time.time()
   43|     last = ""
   44|     while True:
   45|         pids = hrr_pids()
   46|         has_report = REPORT.exists()
   47|         n_ent = 0
   48|         if ENTRIES.exists():
   49|             with open(ENTRIES, encoding="utf-8") as f:
   50|                 for n_ent, _ in enumerate(f, 1):
   51|                     pass
   52|         msg = f"t={time.time()-t0:.0f}s pids={pids} entries={n_ent} report={has_report}"
   53|         if msg != last:
   54|             print(msg, flush=True)
   55|             last = msg
   56|         if has_report:
   57|             print("DONE", REPORT, flush=True)
   58|             if (OUT / "report.json").exists():
   59|                 rep = json.loads((OUT / "report.json").read_text(encoding="utf-8"))
   60|                 print("program_verdict:", rep.get("program_verdict"), flush=True)
   61|             return 0
   62|         if not pids and not has_report:
   63|             # give a short grace in case of write race
   64|             time.sleep(5)
   65|             if REPORT.exists():
   66|                 continue
   67|             print("STOPPED_NO_REPORT", flush=True)
   68|             print("artifacts:", list(OUT.iterdir()) if OUT.exists() else None, flush=True)
   69|             return 2
   70|         time.sleep(30)

### scripts.research._watch_h_rr:hrr_pids  (scripts/research/_watch_h_rr.py:14-38)
   14| def hrr_pids() -> list[int]:
   15|     try:
   16|         import subprocess
   17| 
   18|         r = subprocess.run(
   19|             [
   20|                 "powershell",
   21|                 "-NoProfile",
   22|                 "-Command",
   23|                 "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
   24|                 "Where-Object { $_.CommandLine -match 'h_rr_threshold' } | "
   25|                 "Select-Object -ExpandProperty ProcessId",
   26|             ],
   27|             capture_output=True,
   28|             text=True,
   29|             timeout=30,
   30|         )
   31|         pids = []
   32|         for line in (r.stdout or "").splitlines():
   33|             line = line.strip()
   34|             if line.isdigit():
   35|                 pids.append(int(line))
   36|         return pids
   37|     except Exception:
   38|         return []
STUBS (callees outside this flow - signature + first docstring line only)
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


============================== PACKET D-0376 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0376 (tier D) - root scripts.research.analyze_clean_labels_tn_env:_pearson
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pearson
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.analyze_clean_labels_tn_env:_pearson  (scripts/research/analyze_clean_labels_tn_env.py:124-134)
  124| def _pearson(a: np.ndarray, b: np.ndarray) -> float:
  125|     m = np.isfinite(a) & np.isfinite(b)
  126|     if m.sum() < 30:
  127|         return float("nan")
  128|     aa, bb = a[m], b[m]
  129|     aa = aa - aa.mean()
  130|     bb = bb - bb.mean()
  131|     den = np.sqrt((aa ** 2).sum() * (bb ** 2).sum())
  132|     if den <= 0:
  133|         return float("nan")
  134|     return float((aa * bb).sum() / den)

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


============================== PACKET D-0377 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0377 (tier D) - root scripts.research.analyze_clean_labels_tn_env:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): stage3 -> stage4 [i] -> stage5 [i] -> render_report [i] -> _ascii_hist
- Called from: scripts.research.analyze_clean_labels_tn_env:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.analyze_clean_labels_tn_env:stage3  (scripts/research/analyze_clean_labels_tn_env.py:450-492)
  450| def stage3() -> dict[str, Any]:
  451|     """Architectural grouping (static + informed by catalog)."""
  452|     domains = defaultdict(list)
  453|     for spec in LABEL_CATALOG:
  454|         domains[spec["domain"]].append({
  455|             "name": spec["name"],
  456|             "kind": spec["kind"],
  457|             "question": spec["question"],
  458|         })
  459|     return {
  460|         "domains": dict(domains),
  461|         "proposed_model_families": [
  462|             {
  463|                 "id": "outcome_path",
  464|                 "name": "TradeNet (path milestones)",
  465|                 "owns": ["y_tp1", "y_tp2", "y_survives_be"],
  466|                 "diagnostic": ["y_R_net", "y_expired_timeout"],
  467|             },
  468|             {
  469|                 "id": "excursion_envelope",
  470|                 "name": "Excursion intelligence",
  471|                 "owns": ["y_mfe_r", "path_mfe_r", "y_reached_0_5r", "y_reached_1r_horizon", "y_reached_2r_horizon"],
  472|                 "diagnostic": [],
  473|             },
  474|             {
  475|                 "id": "risk_envelope",
  476|                 "name": "Risk / heat intelligence",
  477|                 "owns": ["y_mae_r_heat", "path_mae_r_heat"],
  478|                 "context_not_target": ["risk_distance"],
  479|             },
  480|             {
  481|                 "id": "timing_envelope",
  482|                 "name": "Time intelligence",
  483|                 "owns": ["y_holding_bars", "y_time_to_mfe", "y_time_to_1r"],
  484|                 "diagnostic": ["path_time_to_tp", "path_time_to_failure", "y_expired_timeout"],
  485|             },
  486|         ],
  487|         "single_vs_multi_hypothesis": (
  488|             "If Stage-2 shows MFE/MAE/holding weakly coupled AND Stage-4 shows "
  489|             "learnability in more than one domain, multi-head EnvelopeNet is justified; "
  490|             "if only one domain is learnable, collapse or demote the others to diagnostic."
  491|         ),
  492|     }

### scripts.research.analyze_clean_labels_tn_env:stage4  (scripts/research/analyze_clean_labels_tn_env.py:495-602)
  495| def stage4(cols: dict) -> dict[str, Any]:
  496|     """Predictability probes — association + stability, not full ML authority."""
  497|     probe_feats: list[str] = cols.get("_probe_feats", [])  # type: ignore
  498|     n = int(cols["_n"][0])
  499|     # temporal split by entry_index median
  500|     ei = cols["entry_index"]
  501|     mid = float(np.nanmedian(ei))
  502|     early = ei <= mid
  503|     late = ei > mid
  504| 
  505|     targets = [
  506|         "y_tp1", "y_tp2", "y_survives_be", "y_mfe_r", "y_mae_r_heat",
  507|         "y_holding_bars", "y_time_to_mfe", "y_R_net", "y_expired_timeout",
  508|     ]
  509|     per_target = {}
  510|     for t in targets:
  511|         y = cols[t]
  512|         # top feature |spearman|
  513|         feat_scores = []
  514|         for f in probe_feats:
  515|             rho = _spearman(cols[f"f_{f}"], y)
  516|             if not math.isnan(rho):
  517|                 feat_scores.append({"feature": f, "spearman": round(rho, 4)})
  518|         feat_scores.sort(key=lambda d: abs(d["spearman"]), reverse=True)
  519| 
  520|         # best single-feature |rho|
  521|         best = feat_scores[0] if feat_scores else None
  522|         max_abs = abs(best["spearman"]) if best else 0.0
  523| 
  524|         # temporal base rate / mean stability
  525|         if t.startswith("y_") and t in (
  526|             "y_tp1", "y_tp2", "y_survives_be", "y_expired_timeout"
  527|         ):
  528|             early_m = float(np.nanmean(y[early]))
  529|             late_m = float(np.nanmean(y[late]))
  530|             stability = {
  531|                 "early_rate": round(early_m, 6),
  532|                 "late_rate": round(late_m, 6),
  533|                 "abs_delta": round(abs(early_m - late_m), 6),
  534|                 "relative_delta": round(
  535|                     abs(early_m - late_m) / max(early_m, 1e-6), 4
  536|                 ),
  537|             }
  538|         else:
  539|             early_m = float(np.nanmean(y[early]))
  540|             late_m = float(np.nanmean(y[late]))
  541|             stability = {
  542|                 "early_mean": round(early_m, 6),
  543|                 "late_mean": round(late_m, 6),
  544|                 "abs_delta": round(abs(early_m - late_m), 6),
  545|             }
  546| 
  547|         # side
  548|         long_m = float(np.nanmean(y[cols["side_long"] == 1]))
  549|         short_m = float(np.nanmean(y[cols["side_long"] == 0]))
  550| 
  551|         # vol regime via volatility_ratio terciles if available
  552|         vol_key = "f_volatility_ratio"
  553|         vol_slice = {}
  554|         if vol_key in cols:
  555|             v = cols[vol_key]
  556|             vok = np.isfinite(v) & np.isfinite(y)
  557|             if vok.sum() > 300:
  558|                 v1, v2 = np.nanpercentile(v[vok], [33.3, 66.7])
  559|                 vol_slice = {
  560|                     "low_vol_mean": round(float(np.nanmean(y[vok & (v <= v1)])), 6),
  561|                     "mid_vol_mean": round(float(np.nanmean(y[vok & (v > v1) & (v <= v2)])), 6),
  562|                     "high_vol_mean": round(float(np.nanmean(y[vok & (v > v2)])), 6),
  563|                 }
  564| 
  565|         # learnability heuristic
  566|         if max_abs >= 0.15:
  567|             learn_tag = "CANDIDATE_LEARNABLE"
  568|         elif max_abs >= 0.08:
  569|             learn_tag = "WEAK_SIGNAL"
  570|         else:
  571|             learn_tag = "NOISY_OR_UNINFORMATIVE_LINEAR"
  572| 
  573|         # temporal instability flag
  574|         if "abs_delta" in stability and "early_rate" in stability:
  575|             unstable = stability["abs_delta"] > 0.08
  576|         else:
  577|             unstable = stability.get("abs_delta", 0) > max(0.5, 0.25 * abs(early_m))
  578| 
  579|         per_target[t] = {
  580|             "best_feature_spearman": best,
  581|             "top5_features": feat_scores[:5],
  582|             "max_abs_feature_spearman": round(max_abs, 4),
  583|             "learnability_tag": learn_tag,
  584|             "temporal_stability": stability,
  585|             "temporal_unstable_flag": unstable,
  586|             "by_side": {"long_mean": round(long_m, 6), "short_mean": round(short_m, 6),
  587|                         "abs_delta": round(abs(long_m - short_m), 6)},
  588|             "by_vol_tercile": vol_slice,
  589|             "label_std": round(float(np.nanstd(y)), 6),
  590|             "note": (
  591|                 "Spearman vs stored features is a lower bound on learnability; "
  592|                 "nonlinear models may do better. Tag is NOT GATE-O authority."
  593|             ),
  594|         }
  595| 
  596|     return {
  597|         "n": n,
  598|         "probe_features": probe_feats,
  599|         "temporal_split": {"entry_index_median": mid},
  600|         "per_target": per_target,
  601|         "instrument_scope": "BNBUSDT_only — instrument-specificity OPEN until multi-inst",
  602|     }

### scripts.research.analyze_clean_labels_tn_env:stage5  (scripts/research/analyze_clean_labels_tn_env.py:605-725)
  605| def stage5(s1: dict, s2: dict, s3: dict, s4: dict) -> dict[str, Any]:
  606|     """Architecture implications driven by evidence."""
  607|     # summarize learnable envelope labels
  608|     env_targets = ["y_mfe_r", "y_mae_r_heat", "y_holding_bars", "y_time_to_mfe"]
  609|     tags = {t: s4["per_target"][t]["learnability_tag"] for t in env_targets if t in s4["per_target"]}
  610|     n_learnable = sum(1 for t in tags.values() if t == "CANDIDATE_LEARNABLE")
  611|     n_weak = sum(1 for t in tags.values() if t == "WEAK_SIGNAL")
  612| 
  613|     if n_learnable >= 2:
  614|         envelope_structure = "MULTI_HEAD_ENVELOPE_JUSTIFIED"
  615|         rationale = (
  616|             f"{n_learnable} envelope targets show candidate linear association; "
  617|             "keep multi-head EnvelopeNet (excursion + risk + timing) rather than collapse."
  618|         )
  619|     elif n_learnable == 1 and n_weak >= 1:
  620|         envelope_structure = "MULTI_HEAD_WITH_DIAGNOSTIC_SECONDARIES"
  621|         rationale = (
  622|             "One strong domain + weak secondaries: train multi-head but Fusion should "
  623|             "only consume the strong head until GATE-O proves others."
  624|         )
  625|     elif n_learnable == 1:
  626|         envelope_structure = "SINGLE_DOMAIN_ENVELOPE"
  627|         rationale = "Only one envelope domain looks learnable at linear probe; specialize."
  628|     else:
  629|         envelope_structure = "ENVELOPE_PREDICTABILITY_WEAK"
  630|         rationale = (
  631|             "No envelope target clears CANDIDATE_LEARNABLE on linear probe — "
  632|             "do not add model capacity yet; GATE-O must confirm or RETIRE interest."
  633|         )
  634| 
  635|     # fusion consumption proposal
  636|     fusion = {
  637|         "direct_candidates": [],
  638|         "diagnostic_only": [],
  639|         "planner_candidates": [],
  640|     }
  641|     for t, tag in s4["per_target"].items():
  642|         lt = tag["learnability_tag"]
  643|         if t in ("y_tp1", "y_tp2", "y_survives_be"):
  644|             fusion["direct_candidates"].append({
  645|                 "label": t, "consumer": "TradeNet → Fusion neural (after GATE-O/S/P)",
  646|                 "probe": lt,
  647|             })
  648|         elif t in ("y_mfe_r", "y_mae_r_heat") and lt == "CANDIDATE_LEARNABLE":
  649|             fusion["direct_candidates"].append({
  650|                 "label": t, "consumer": "Envelope coherence / risk_mult (ENV soft channels)",
  651|                 "probe": lt,
  652|             })
  653|             fusion["planner_candidates"].append({
  654|                 "label": t, "consumer": "TP band / SL heat room",
  655|             })
  656|         elif t in ("y_holding_bars", "y_time_to_mfe") and lt in (
  657|             "CANDIDATE_LEARNABLE", "WEAK_SIGNAL"
  658|         ):
  659|             fusion["planner_candidates"].append({
  660|                 "label": t, "consumer": "TTL / time management",
  661|             })
  662|             if lt != "CANDIDATE_LEARNABLE":
  663|                 fusion["diagnostic_only"].append({"label": t, "reason": lt})
  664|         elif t in env_targets:
  665|             fusion["diagnostic_only"].append({"label": t, "reason": lt})
  666|         elif t in ("y_R_net", "y_expired_timeout"):
  667|             fusion["diagnostic_only"].append({"label": t, "reason": "diagnostic by design"})
  668| 
  669|     ownership = [
  670|         {"label": "y_tp1", "market_question": "Will the first target be reached before SL?",
  671|          "existing_model": "TradeNet", "candidate_owner": "TradeNet",
  672|          "overlap_risk": "low", "evidence_note": "Bernoulli path milestone"},
  673|         {"label": "y_tp2", "market_question": "Will +2R be reached before SL?",
  674|          "existing_model": "TradeNet (surrogate policy)", "candidate_owner": "TradeNet",
  675|          "overlap_risk": "medium with y_reached_2r_horizon",
  676|          "evidence_note": f"agree_horizon={s2['conditional'].get('agree_y_tp2_vs_reached_2r_horizon')}"},
  677|         {"label": "y_survives_be", "market_question": "Does path achieve ≥1R MFE (BE room)?",
  678|          "existing_model": "TradeNet", "candidate_owner": "TradeNet",
  679|          "overlap_risk": "medium with y_reached_1r_horizon",
  680|          "evidence_note": f"agree_horizon={s2['conditional'].get('agree_y_survives_be_vs_reached_1r_horizon')}"},
  681|         {"label": "y_R_net", "market_question": "What net R is realized under walk+cost?",
  682|          "existing_model": "RR-B intent (payoff); unused", "candidate_owner": "Diagnostic / GATE-O",
  683|          "overlap_risk": "do not train as TradeNet head", "evidence_note": "continuous economic diagnostic"},
  684|         {"label": "y_mfe_r", "market_question": "How far can price realistically run (horizon)?",
  685|          "existing_model": "No", "candidate_owner": "EnvelopeNet (excursion)",
  686|          "overlap_risk": "related to TP heads but continuous support",
  687|          "evidence_note": f"rho(tp1)={s2['conditional'].get('spearman_mfe_tp1')}"},
  688|         {"label": "y_mae_r_heat", "market_question": "How much adverse heat is likely?",
  689|          "existing_model": "No", "candidate_owner": "EnvelopeNet (risk)",
  690|          "overlap_risk": "not the same as survives_be",
  691|          "evidence_note": f"rho(survives_be)={s2['conditional'].get('spearman_mae_survives_be')}"},
  692|         {"label": "y_holding_bars", "market_question": "How long until hard exit?",
  693|          "existing_model": "Planner TTL (policy, not learned)", "candidate_owner": "EnvelopeNet (timing)",
  694|          "overlap_risk": "low with outcome heads", "evidence_note": "ordinal time"},
  695|         {"label": "y_time_to_mfe", "market_question": "When does maximum opportunity occur?",
  696|          "existing_model": "No", "candidate_owner": "EnvelopeNet (timing)",
  697|          "overlap_risk": "low–medium with holding", "evidence_note": f"rho(tp2)={s2['conditional'].get('spearman_ttm_tp2')}"},
  698|         {"label": "y_time_to_1r", "market_question": "When is +1R first seen?",
  699|          "existing_model": "No", "candidate_owner": "EnvelopeNet (timing) or diagnostic",
  700|          "overlap_risk": "linked to survives_be timing", "evidence_note": "nullable censored"},
  701|         {"label": "y_expired_timeout", "market_question": "Does opportunity expire without TP/SL?",
  702|          "existing_model": "No", "candidate_owner": "Diagnostic (rare event)",
  703|          "overlap_risk": "low", "evidence_note": "check imbalance in Stage 1"},
  704|         {"label": "path_mfe_r / path_mae_r_heat", "market_question": "Walk-bounded excursions under SL/TP",
  705|          "existing_model": "No", "candidate_owner": "Diagnostic twin of horizon envelope",
  706|          "overlap_risk": "high with horizon if path rarely times out",
  707|          "evidence_note": f"rho_mfe={s2['conditional'].get('spearman_path_mfe_vs_horizon_mfe')}"},
  708|         {"label": "risk_distance", "market_question": "What SL distance was set?",
  709|          "existing_model": "CRT / Planner geometry", "candidate_owner": "Context feature — NOT a label",
  710|          "overlap_risk": "n/a", "evidence_note": "input geometry, not prediction target"},
  711|     ]
  712| 
  713|     return {
  714|         "envelope_structure_recommendation": envelope_structure,
  715|         "rationale": rationale,
  716|         "learnability_tags": tags,
  717|         "fusion_consumption": fusion,
  718|         "ownership_matrix": ownership,
  719|         "do_not_train_yet": [
  720|             "Any head with learnability_tag NOISY_OR_UNINFORMATIVE_LINEAR until nonlinear GATE-O",
  721|             "y_expired_timeout if severe class imbalance",
  722|             "path_* as primary heads if highly redundant with horizon y_*",
  723|         ],
  724|         "authority": "ANALYSIS_ONLY — no train/wire; informs ENV_ARCH_V1 refinement",
  725|     }

### scripts.research.analyze_clean_labels_tn_env:render_report  (scripts/research/analyze_clean_labels_tn_env.py:739-935)
  739| def render_report(
  740|     s1: dict, s2: dict, s3: dict, s4: dict, s5: dict, meta: dict
  741| ) -> str:
  742|     lines = [
  743|         "# Clean-Label Intelligence Analysis — TN_ENV_CLEAN_L1",
  744|         "",
  745|         f"| Field | Value |",
  746|         f"|-------|--------|",
  747|         f"| created_utc | {meta['created_utc']} |",
  748|         f"| dataset | `{meta['dataset']}` |",
  749|         f"| n_rows | {s1['n_rows']} |",
  750|         f"| protocol | TN_ENV_CLEAN_L1 |",
  751|         f"| instrument | BNBUSDT |",
  752|         f"| authority | ANALYSIS_ONLY — no train/wire |",
  753|         "",
  754|         "---",
  755|         "",
  756|         "## Stage 1 — Validate the dataset",
  757|         "",
  758|         "### Label inventory",
  759|         "",
  760|         "| Label | Domain | Kind | Missing% | Key stats |",
  761|         "|-------|--------|------|----------|-----------|",
  762|     ]
  763|     for inv in s1["inventory"]:
  764|         if inv["kind"] == "binary":
  765|             stats = (
  766|                 f"pos={inv.get('positive_rate')} ({inv.get('class_balance')})"
  767|             )
  768|         else:
  769|             q = inv.get("quantiles") or {}
  770|             stats = (
  771|                 f"mean={inv.get('mean')} std={inv.get('std')} "
  772|                 f"q50={q.get('q50')} q80={q.get('q80')}"
  773|             )
  774|         lines.append(
  775|             f"| `{inv['name']}` | {inv['domain']} | {inv['kind']} | "
  776|             f"{round(100*(inv.get('missing_rate') or 0), 2)}% | {stats} |"
  777|         )
  778| 
  779|     lines += [
  780|         "",
  781|         "### High correlations (|Spearman| ≥ 0.7)",
  782|         "",
  783|     ]
  784|     high = s1["correlation"]["high_pairs_abs_ge_0.7"]
  785|     if not high:
  786|         lines.append("_None at |ρ|≥0.7._")
  787|     else:
  788|         lines.append("| A | B | Spearman |")
  789|         lines.append("|---|---|---------|")
  790|         for h in high:
  791|             lines.append(f"| `{h['a']}` | `{h['b']}` | {h['spearman']} |")
  792| 
  793|     lines += [
  794|         "",
  795|         f"Stream vs clean y_tp1 agreement: **{s1.get('stream_vs_clean_tp1_agree')}** (F-022 diagnostic).",
  796|         "",
  797|         "### Distribution sketches (1–99% clipped histograms)",
  798|         "",
  799|     ]
  800|     for inv in s1["inventory"]:
  801|         if inv["kind"] != "binary" and inv.get("histogram"):
  802|             lines.append(f"**`{inv['name']}`** clip=[{inv['histogram'].get('clip_lo')}, {inv['histogram'].get('clip_hi')}]")
  803|             lines.append("```")
  804|             lines.append(_ascii_hist(inv["histogram"]["counts"]))
  805|             lines.append("```")
  806|             lines.append("")
  807| 
  808|     lines += [
  809|         "---",
  810|         "",
  811|         "## Stage 2 — Semantic redundancy",
  812|         "",
  813|         "### Key conditionals",
  814|         "",
  815|         "```json",
  816|         json.dumps(s2["conditional"], indent=2)[:8000],
  817|         "```",
  818|         "",
  819|         "### Classification",
  820|         "",
  821|         f"- **Redundant:** {len(s2['classification']['redundant'])}",
  822|         f"- **Related:** {len(s2['classification']['related'])}",
  823|         f"- **Independent (probed pairs):** {len(s2['classification']['independent'])}",
  824|         "",
  825|         "#### Redundant",
  826|         "",
  827|     ]
  828|     for item in s2["classification"]["redundant"]:
  829|         lines.append(f"- `{item.get('pair')}` — {item}")
  830|     lines += ["", "#### Related", ""]
  831|     for item in s2["classification"]["related"]:
  832|         lines.append(f"- `{item.get('pair')}` — {item}")
  833|     lines += ["", "#### Independent", ""]
  834|     for item in s2["classification"]["independent"]:
  835|         lines.append(f"- `{item.get('pair')}` — {item}")
  836| 
  837|     lines += [
  838|         "",
  839|         "### Dependency graph (edges)",
  840|         "",
  841|         "```mermaid",
  842|         "graph LR",
  843|     ]
  844|     for e in s2["dependency_edges"]:
  845|         style = {"redundant": "-->", "related": "-.->", "independent": "---"}[e["type"]]
  846|         lines.append(f"  {e['from']} {style}|{e['type']}| {e['to']}")
  847|     lines += ["```", ""]
  848| 
  849|     lines += [
  850|         "---",
  851|         "",
  852|         "## Stage 3 — Architectural grouping",
  853|         "",
  854|     ]
  855|     for fam in s3["proposed_model_families"]:
  856|         lines.append(f"### {fam['name']} (`{fam['id']}`)")
  857|         lines.append(f"- Owns: {', '.join(f'`{x}`' for x in fam.get('owns', []))}")
  858|         if fam.get("diagnostic"):
  859|             lines.append(f"- Diagnostic: {', '.join(f'`{x}`' for x in fam['diagnostic'])}")
  860|         if fam.get("context_not_target"):
  861|             lines.append(f"- Context (not target): {', '.join(f'`{x}`' for x in fam['context_not_target'])}")
  862|         lines.append("")
  863|     lines.append(f"> {s3['single_vs_multi_hypothesis']}")
  864|     lines.append("")
  865| 
  866|     lines += [
  867|         "---",
  868|         "",
  869|         "## Stage 4 — Predictability (probe, not GATE-O)",
  870|         "",
  871|         f"Temporal split: entry_index median = {s4['temporal_split']['entry_index_median']}",
  872|         f"Instrument scope: {s4['instrument_scope']}",
  873|         "",
  874|         "| Label | Learnability | Best feature ρ | Temporal unstable? | Side Δ |",
  875|         "|-------|--------------|----------------|--------------------|--------|",
  876|     ]
  877|     for t, info in s4["per_target"].items():
  878|         bf = info["best_feature_spearman"]
  879|         bf_s = f"{bf['feature']}={bf['spearman']}" if bf else "—"
  880|         lines.append(
  881|             f"| `{t}` | {info['learnability_tag']} | {bf_s} | "
  882|             f"{info['temporal_unstable_flag']} | {info['by_side']['abs_delta']} |"
  883|         )
  884|     lines += [
  885|         "",
  886|         "Per-target detail (top features, vol slices) is in `stage4_predictability.json`.",
  887|         "",
  888|         "---",
  889|         "",
  890|         "## Stage 5 — Architecture implications",
  891|         "",
  892|         f"**Envelope structure recommendation:** `{s5['envelope_structure_recommendation']}`",
  893|         "",
  894|         s5["rationale"],
  895|         "",
  896|         "### Fusion / Planner consumption",
  897|         "",
  898|         "```json",
  899|         json.dumps(s5["fusion_consumption"], indent=2),
  900|         "```",
  901|         "",
  902|         "### Ownership matrix (labels → market questions → owners)",
  903|         "",
  904|         "| Label | Market question | Existing model? | Candidate owner | Overlap |",
  905|         "|-------|-----------------|-----------------|-----------------|---------|",
  906|     ]
  907|     for row in s5["ownership_matrix"]:
  908|         lines.append(
  909|             f"| `{row['label']}` | {row['market_question']} | {row['existing_model']} | "
  910|             f"**{row['candidate_owner']}** | {row['overlap_risk']} |"
  911|         )
  912|     lines += [
  913|         "",
  914|         "### Do not train yet",
  915|         "",
  916|     ]
  917|     for d in s5["do_not_train_yet"]:
  918|         lines.append(f"- {d}")
  919|     lines += [
  920|         "",
  921|         "---",
  922|         "",
  923|         "## Bottom line",
  924|         "",
  925|         "1. Clean labels are **complete enough** for research (Stage 1).",
  926|         "2. Outcome heads and envelope continuous targets are **related but not identical** — "
  927|         "envelope still answers *bounds*, TradeNet answers *milestones* (Stage 2).",
  928|         "3. Group into **Outcome / Excursion / Risk / Timing** domains (Stage 3).",
  929|         "4. Learnability is **probe-level only** — GATE-O required before any train authority (Stage 4).",
  930|         "5. Architecture choice (`single` vs `multi-head` envelope) follows Stage 4 tags (Stage 5).",
  931|         "",
  932|         f"**Authority:** {s5['authority']}",
  933|         "",
  934|     ]
  935|     return "\n".join(lines)

### scripts.research.analyze_clean_labels_tn_env:_ascii_hist  (scripts/research/analyze_clean_labels_tn_env.py:728-736)
  728| def _ascii_hist(counts: list[int], width: int = 40) -> str:
  729|     if not counts:
  730|         return "(empty)"
  731|     m = max(counts) or 1
  732|     lines = []
  733|     for c in counts:
  734|         bar = "#" * int(round(width * c / m))
  735|         lines.append(f"  {bar} {c}")
  736|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.analyze_clean_labels_tn_env:_spearman  scripts/research/analyze_clean_labels_tn_env.py:108  `def _spearman(a: np.ndarray, b: np.ndarray) -> float:`  - Spearman rho on finite pairs; returns nan if <30 pairs.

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

