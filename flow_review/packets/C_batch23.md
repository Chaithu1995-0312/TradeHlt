
============================== PACKET C-0215 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0215 (tier C) - root utils.episode_summarizer:EpisodeSummarizer.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EpisodeSummarizer.__init__ -> EpisodeSummarizer.on_state_transition [i] -> EpisodeSummarizer._start_episode -> EpisodeSummarizer.on_trade_opened [i] -> _extract_key_features -> EpisodeSummarizer.on_trade_closed [i] -> EpisodeSummarizer.on_rejected [i] -> EpisodeSummarizer.on_drift [i]
- Called from: runtime.backtest_v2:BacktestRunner.__init__, runtime.backtest_v2:BacktestRunner.run
KNOWN (already recorded - do NOT re-report these):
- F-077: Romeo/Sujan 4H CRT is not the same object as repo H4 ParentCRT or the M15 episode — equivalence is NOT established

CODE (only these functions are under review; STUBS are context only)
### utils.episode_summarizer:EpisodeSummarizer.__init__  (src/utils/episode_summarizer.py:111-137)
  111|     def __init__(self, instrument: str, run_id: str) -> None:
  112|         self._instrument = instrument
  113|         self._run_id     = run_id
  114|         self._episode_n  = 0          # monotonic per-run episode counter
  115| 
  116|         # Episode-local accumulators — reset on each new episode
  117|         self._in_episode        = False
  118|         self._state_path:      list[str]  = []
  119|         self._start_candle_ts: Optional[datetime] = None
  120|         self._end_candle_ts:   Optional[datetime] = None
  121| 
  122|         # Trade fields (populated when TRADE_OPENED inside this episode)
  123|         self._trade_id:        Optional[str]   = None
  124|         self._entry_price:     Optional[float] = None
  125|         self._sl_price:        Optional[float] = None
  126|         self._tp2_price:       Optional[float] = None
  127|         self._direction:       Optional[str]   = None
  128|         self._entry_candle_ts: Optional[datetime] = None
  129|         self._exit_candle_ts:  Optional[datetime] = None
  130|         self._exit_reason:     Optional[str]   = None
  131|         self._pnl_rr_net:      Optional[float] = None
  132|         self._key_features:    dict = {}
  133| 
  134|         # Episode-level signal lists
  135|         self._rejection_reasons: list[str] = []
  136|         self._drift_flags:       list[str] = []
  137|         self._governance_flags:  list[str] = []

### utils.episode_summarizer:EpisodeSummarizer.on_state_transition  (src/utils/episode_summarizer.py:143-170)
  143|     def on_state_transition(
  144|         self,
  145|         from_state:  str,
  146|         to_state:    str,
  147|         candle_ts:   datetime,
  148|         candle_idx:  int,           # noqa: ARG002  (reserved for future use)
  149|         reason:      str = "",      # noqa: ARG002
  150|     ) -> None:
  151|         """Called for every CRT state change.
  152| 
  153|         Leaving RANGE starts an episode; arriving at RANGE closes it.
  154|         """
  155|         transition = f"{from_state}→{to_state}"
  156| 
  157|         # ── Start episode ────────────────────────────────────────────────────
  158|         if from_state == "RANGE" and to_state != "RANGE":
  159|             if not self._in_episode:
  160|                 self._start_episode(candle_ts)
  161| 
  162|         # Accumulate path
  163|         if self._in_episode:
  164|             self._state_path.append(transition)
  165| 
  166|         # ── Close episode on any → RANGE ────────────────────────────────────
  167|         if to_state == "RANGE" and self._in_episode:
  168|             self._end_candle_ts = candle_ts
  169|             self._flush_episode()
  170|             self._reset_episode()

### utils.episode_summarizer:EpisodeSummarizer.on_trade_opened  (src/utils/episode_summarizer.py:172-190)
  172|     def on_trade_opened(
  173|         self,
  174|         trade_id:   str,
  175|         entry_price: float,
  176|         sl_price:    float,
  177|         tp2_price:   float,
  178|         direction:   str,
  179|         candle_ts:   datetime,
  180|         features:    dict,
  181|     ) -> None:
  182|         """Record trade entry details for the current episode."""
  183|         self._trade_id        = trade_id
  184|         self._entry_price     = entry_price
  185|         self._sl_price        = sl_price
  186|         self._tp2_price       = tp2_price
  187|         self._direction       = direction
  188|         self._entry_candle_ts = candle_ts
  189|         # Store a compact subset of features (top-level float values only)
  190|         self._key_features = _extract_key_features(features)

### utils.episode_summarizer:_extract_key_features  (src/utils/episode_summarizer.py:362-376)
  362| def _extract_key_features(features: dict) -> dict:
  363|     """Return a compact float-rounded subset of features for the episode record."""
  364|     if not features:
  365|         return {}
  366|     out: dict = {}
  367|     for k, v in features.items():
  368|         if k not in _KEY_FEATURE_NAMES:
  369|             continue
  370|         if v is None:
  371|             continue
  372|         try:
  373|             out[k] = round(float(v), 6)
  374|         except (TypeError, ValueError):
  375|             pass
  376|     return out

### utils.episode_summarizer:EpisodeSummarizer.on_trade_closed  (src/utils/episode_summarizer.py:192-202)
  192|     def on_trade_closed(
  193|         self,
  194|         trade_id:    str,           # noqa: ARG002  (correlation cross-check)
  195|         pnl_rr_net:  float,
  196|         exit_reason: str,
  197|         candle_ts:   datetime,
  198|     ) -> None:
  199|         """Record trade exit for the current episode."""
  200|         self._exit_candle_ts = candle_ts
  201|         self._exit_reason    = exit_reason
  202|         self._pnl_rr_net     = pnl_rr_net
STUBS (callees outside this flow - signature + first docstring line only)
- utils.episode_summarizer:EpisodeSummarizer._flush_episode  src/utils/episode_summarizer.py:237  `def _flush_episode(self) -> None:`  - Determine outcome and write the summary record.
- utils.episode_summarizer:EpisodeSummarizer._reset_episode  src/utils/episode_summarizer.py:316  `def _reset_episode(self) -> None:`  - Reset all episode-local state for the next episode.
TRIVIAL (omitted, <= 4 lines): EpisodeSummarizer._start_episode, EpisodeSummarizer.on_rejected, EpisodeSummarizer.on_drift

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


============================== PACKET C-0216 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0216 (tier C) - root utils.episode_summarizer:EpisodeSummarizer.on_governance_flag
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EpisodeSummarizer.on_governance_flag -> EpisodeSummarizer._reset_episode [i]
- Called from: utils.episode_summarizer:EpisodeSummarizer.flush, utils.episode_summarizer:EpisodeSummarizer.on_state_transition
KNOWN (already recorded - do NOT re-report these):
- F-077: Romeo/Sujan 4H CRT is not the same object as repo H4 ParentCRT or the M15 episode — equivalence is NOT established

CODE (only these functions are under review; STUBS are context only)
### utils.episode_summarizer:EpisodeSummarizer._reset_episode  (src/utils/episode_summarizer.py:316-334)
  316|     def _reset_episode(self) -> None:
  317|         """Reset all episode-local state for the next episode."""
  318|         self._in_episode        = False
  319|         self._state_path        = []
  320|         self._start_candle_ts   = None
  321|         self._end_candle_ts     = None
  322|         self._trade_id          = None
  323|         self._entry_price       = None
  324|         self._sl_price          = None
  325|         self._tp2_price         = None
  326|         self._direction         = None
  327|         self._entry_candle_ts   = None
  328|         self._exit_candle_ts    = None
  329|         self._exit_reason       = None
  330|         self._pnl_rr_net        = None
  331|         self._key_features      = {}
  332|         self._rejection_reasons = []
  333|         self._drift_flags       = []
  334|         self._governance_flags  = []
TRIVIAL (omitted, <= 4 lines): EpisodeSummarizer.on_governance_flag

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


============================== PACKET C-0217 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0217 (tier C) - root utils.episode_summarizer:EpisodeSummarizer.flush
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EpisodeSummarizer.flush -> EpisodeSummarizer._flush_episode -> EpisodeSummarizer._compute_outcome -> _iso -> _r6 -> _r4 -> EpisodeSummarizer._write -> EpisodeSummarizer._emit_enveloped
- Called from: utils.episode_summarizer:EpisodeSummarizer.on_state_transition
KNOWN (already recorded - do NOT re-report these):
- F-077: Romeo/Sujan 4H CRT is not the same object as repo H4 ParentCRT or the M15 episode — equivalence is NOT established

CODE (only these functions are under review; STUBS are context only)
### utils.episode_summarizer:EpisodeSummarizer.flush  (src/utils/episode_summarizer.py:219-227)
  219|     def flush(self) -> None:
  220|         """Force-flush any open episode at backtest end (BACKTEST_END marker).
  221| 
  222|         If the state machine never returned to RANGE on the final bar the
  223|         episode is still open — write it with outcome RESET.
  224|         """
  225|         if self._in_episode:
  226|             self._flush_episode()
  227|             self._reset_episode()

### utils.episode_summarizer:EpisodeSummarizer._flush_episode  (src/utils/episode_summarizer.py:237-268)
  237|     def _flush_episode(self) -> None:
  238|         """Determine outcome and write the summary record."""
  239|         outcome = self._compute_outcome()
  240|         episode_id = f"{self._instrument}_{self._run_id}_ep{self._episode_n:04d}"
  241| 
  242|         record: dict = {
  243|             "episode_id":       episode_id,
  244|             "run_id":           self._run_id,
  245|             "instrument":       self._instrument,
  246|             "episode_n":        self._episode_n,
  247|             "start_candle_ts":  _iso(self._start_candle_ts),
  248|             "end_candle_ts":    _iso(self._end_candle_ts),
  249|             "state_path":       list(self._state_path),
  250|             "trade_id":         self._trade_id,
  251|             "entry_price":      _r6(self._entry_price),
  252|             "sl_price":         _r6(self._sl_price),
  253|             "tp2_price":        _r6(self._tp2_price),
  254|             "direction":        self._direction,
  255|             "entry_candle_ts":  _iso(self._entry_candle_ts),
  256|             "exit_candle_ts":   _iso(self._exit_candle_ts),
  257|             "exit_reason":      self._exit_reason,
  258|             "pnl_rr_net":       _r4(self._pnl_rr_net),
  259|             "win":              (self._pnl_rr_net > 0) if self._pnl_rr_net is not None else None,
  260|             "key_features":     dict(self._key_features),
  261|             "rejection_reasons": list(self._rejection_reasons),
  262|             "drift_flags":       list(self._drift_flags),
  263|             "governance_flags":  list(self._governance_flags),
  264|             "outcome":           outcome,
  265|         }
  266| 
  267|         self._write(record)
  268|         self._episode_n += 1

### utils.episode_summarizer:EpisodeSummarizer._compute_outcome  (src/utils/episode_summarizer.py:270-283)
  270|     def _compute_outcome(self) -> str:
  271|         """Infer episode outcome from accumulated state."""
  272|         if self._pnl_rr_net is not None:
  273|             return _OUTCOME_TRADE_WIN if self._pnl_rr_net > 0 else _OUTCOME_TRADE_LOSS
  274|         if self._rejection_reasons:
  275|             return _OUTCOME_REJECTED
  276|         # Check for EXPIRED in the state path
  277|         if any("EXPIRED" in t for t in self._state_path):
  278|             return _OUTCOME_EXPIRED
  279|         if self._in_episode and self._end_candle_ts is None:
  280|             # flush() called with open episode = BACKTEST_END reset
  281|             return _OUTCOME_RESET
  282|         # Episode that reached RANGE without any of the above
  283|         return _OUTCOME_NO_SIGNAL

### utils.episode_summarizer:EpisodeSummarizer._write  (src/utils/episode_summarizer.py:285-293)
  285|     def _write(self, record: dict) -> None:
  286|         """Append flat record and emit canonical envelope."""
  287|         try:
  288|             LLM_EPISODES_LOG.parent.mkdir(parents=True, exist_ok=True)
  289|             with open(LLM_EPISODES_LOG, "a", encoding="utf-8") as fh:
  290|                 fh.write(json.dumps(record) + "\n")
  291|         except Exception as e:  # noqa: BLE001
  292|             _log.error("EpisodeSummarizer write failed: %s", e)
  293|         self._emit_enveloped(record)

### utils.episode_summarizer:EpisodeSummarizer._emit_enveloped  (src/utils/episode_summarizer.py:295-314)
  295|     def _emit_enveloped(self, record: dict) -> None:
  296|         """Optional canonical envelope write.  Fail-open."""
  297|         if not _ENVELOPE_OK:
  298|             return
  299|         try:
  300|             env = make_event_envelope(
  301|                 event_type = EventType.COGNITIVE_TELEMETRY.value,
  302|                 instrument = self._instrument,
  303|                 source     = "EpisodeSummarizer",
  304|                 payload    = record,
  305|             )
  306|             # reuse the same log — envelope written alongside the flat record
  307|             # (flat record IS the payload; this adds routing metadata only)
  308|             # Written to a dedicated enveloped stream to keep it auditable.
  309|             _ep_env_log = LLM_EPISODES_LOG.with_suffix(".enveloped.jsonl")
  310|             _ep_env_log.parent.mkdir(parents=True, exist_ok=True)
  311|             with open(_ep_env_log, "a", encoding="utf-8") as fh:
  312|                 fh.write(json.dumps(env) + "\n")
  313|         except Exception as e:  # noqa: BLE001
  314|             _log.debug("EpisodeSummarizer envelope emit failed: %s", e)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.episode_summarizer:EpisodeSummarizer._reset_episode  src/utils/episode_summarizer.py:316  `def _reset_episode(self) -> None:`  - Reset all episode-local state for the next episode.
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
TRIVIAL (omitted, <= 4 lines): _iso, _r6, _r4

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


============================== PACKET C-0218 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0218 (tier C) - root utils.isolated_config_root:build_config_root
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_config_root -> link_dir -> run_backtest [i]
- Called from: scripts.analysis.crt_declare_all_knobs_parity:main, scripts.maintenance.g2_v4_crt_sot_parity:main, scripts.research.emit_bar_structure_snapshots:main, scripts.research.emit_dual_construction_trace:main, scripts.research.parity_v5:run_window

CODE (only these functions are under review; STUBS are context only)
### utils.isolated_config_root:build_config_root  (src/utils/isolated_config_root.py:75-108)
   75| def build_config_root(
   76|     repo: Path,
   77|     root: Path,
   78|     version: str,
   79|     *,
   80|     mutate_config: Optional[Callable[[dict], None]] = None,
   81| ) -> Path:
   82|     """Create `root` as an isolated run root pinned to `version`.
   83| 
   84|     `mutate_config` may edit the root's OWN copy of the version config in place (for example to
   85|     turn an observation flag on for one arm of an A/B). It cannot affect the committed config —
   86|     the copy is made first and only the copy is written.
   87|     """
   88|     root.mkdir(parents=True, exist_ok=True)
   89|     shutil.copytree(repo / "configs", root / "configs")
   90|     for tree in LINKED_TREES:
   91|         link_dir(repo / tree, root / tree)
   92|     for tree in FRESH_TREES:
   93|         (root / tree).mkdir(exist_ok=True)
   94| 
   95|     cfg_path = root / "configs" / "production" / f"{version}.json"
   96|     if not cfg_path.exists():
   97|         raise FileNotFoundError(f"no such production config: {cfg_path.name}")
   98|     (root / "configs" / "production" / "ACTIVE_VERSION").write_text(
   99|         version + "\n", encoding="utf-8"
  100|     )
  101| 
  102|     if mutate_config is not None:
  103|         cfg: dict[str, Any] = json.loads(cfg_path.read_text(encoding="utf-8"))
  104|         mutate_config(cfg)
  105|         cfg_path.write_text(
  106|             json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
  107|         )
  108|     return root

### utils.isolated_config_root:link_dir  (src/utils/isolated_config_root.py:60-72)
   60| def link_dir(src: Path, dst: Path) -> None:
   61|     """Directory junction (Windows) or symlink (POSIX).
   62| 
   63|     Junctions rather than `os.symlink`: Windows directory symlinks require developer mode or
   64|     elevation, junctions do not, and this must work on an ordinary developer machine.
   65|     """
   66|     if platform.system() == "Windows":
   67|         subprocess.run(
   68|             ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
   69|             check=True, capture_output=True,
   70|         )
   71|     else:
   72|         os.symlink(src, dst, target_is_directory=True)

### utils.isolated_config_root:run_backtest  (src/utils/isolated_config_root.py:111-152)
  111| def run_backtest(
  112|     repo: Path,
  113|     root: Path,
  114|     corpus_rel: str,
  115|     instrument: str,
  116|     *,
  117|     python: Optional[str] = None,
  118| ) -> Path:
  119|     """Run `runtime.backtest_v2` inside `root`; return its result directory.
  120| 
  121|     `corpus_rel` is RELATIVE to the root and resolves through the junctioned `data/` tree.
  122|     That is a requirement, not a convenience: `dataset_integrity` refuses a corpus outside a
  123|     canonical `data/` root, misnamed, or without a reviewed clock record (F-039's L3 gate,
  124|     F-066's clock provenance). Copying a corpus into scratch to shorten it is REJECTED —
  125|     correctly — so there is no truncation option here.
  126|     """
  127|     import sys
  128| 
  129|     env = dict(os.environ)
  130|     env["PYTHONPATH"] = str(repo / "src")
  131|     env["PYTHONIOENCODING"] = "utf-8"
  132|     proc = subprocess.run(
  133|         [python or sys.executable, "-m", "runtime.backtest_v2",
  134|          "--csv", corpus_rel, "--instrument", instrument,
  135|          "--output", str(root / "results")],
  136|         cwd=str(root), env=env, capture_output=True, text=True,
  137|     )
  138|     if proc.returncode != 0:
  139|         raise RuntimeError(
  140|             f"backtest failed in {root.name} (exit {proc.returncode})\n"
  141|             f"{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}"
  142|         )
  143|     # Run folders are `run_<ts>_<INSTR>` (legacy) or, since CH-run-identity-range-folder-manifest,
  144|     # `run_<ts>_<INSTR>__<start>..<end>_<config>` (backtest_v2 `_folder_stem`). Match both.
  145|     runs = sorted(
  146|         p for p in (root / "results").glob(f"run_*_{instrument}*")
  147|         if p.is_dir() and (p.name.endswith(f"_{instrument}") or f"_{instrument}__" in p.name
  148|                            or f"_{instrument}_" in p.name)
  149|     )
  150|     if not runs:
  151|         raise RuntimeError(f"no result directory produced in {root.name}")
  152|     return runs[-1]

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


============================== PACKET C-0219 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0219 (tier C) - root utils.llm_logger:LLMStructuredLogger.log_signal_from_result
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LLMStructuredLogger.log_signal_from_result -> LLMStructuredLogger.log_simulation_dict [i] -> LLMStructuredLogger.log_alert_dict [i] -> LLMStructuredLogger.log_scorecard_dict [i] -> LLMStructuredLogger.log_kill_switch_dict [i] -> LLMStructuredLogger.log_edge_case_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### utils.llm_logger:LLMStructuredLogger.log_signal_from_result  (src/utils/llm_logger.py:252-271)
  252|     def log_signal_from_result(self, result: Any, outcome: Optional[str] = None) -> None:
  253|         """Convenience: pass a StrategyResult object directly."""
  254|         self.log_signal(
  255|             signal_data={
  256|                 "ts":           getattr(result, "ts", ""),
  257|                 "signal":       result.signal,
  258|                 "strategies":   [result.strategy_id],
  259|                 "confidence":   result.confidence,
  260|                 "regime":       result.regime,
  261|                 "entry":        result.entry,
  262|                 "sl":           result.sl,
  263|                 "tp":           result.tp,
  264|                 "sl_inr":       result.sl_inr,
  265|                 "tp_inr":       result.tp_inr,
  266|                 "roi_min":      result.roi_min,
  267|                 "roi_max":      result.roi_max,
  268|                 "fusion_score": result.score,
  269|             },
  270|             outcome=outcome,
  271|         )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.llm_logger:LLMStructuredLogger.log_signal  src/utils/llm_logger.py:222  `def log_signal(`  - Append one signal record (Area 1).
- utils.llm_logger:LLMStructuredLogger.log_simulation  src/utils/llm_logger.py:275  `def log_simulation(self, sim: SimulationRecord) -> None:`  - Append one point-in-time simulation result (Area 2).
- utils.llm_logger:LLMStructuredLogger.log_alert  src/utils/llm_logger.py:286  `def log_alert(self, alert: AlertRecord) -> None:`  - Append one Telegram alert record (Area 3).
- utils.llm_logger:LLMStructuredLogger.log_scorecard  src/utils/llm_logger.py:302  `def log_scorecard(self, card: ScorecardRecord) -> None:`  - Append one strategy scorecard (Area 4).
- utils.llm_logger:LLMStructuredLogger.log_kill_switch  src/utils/llm_logger.py:347  `def log_kill_switch(self, event: KillSwitchEvent) -> None:`  - Append a kill switch trigger event (Area 6).
- utils.llm_logger:LLMStructuredLogger.log_edge_case  src/utils/llm_logger.py:358  `def log_edge_case(self, case: EdgeCaseRecord) -> None:`  - Append one edge case test result (Area 7).
TRIVIAL (omitted, <= 4 lines): LLMStructuredLogger.log_simulation_dict, LLMStructuredLogger.log_alert_dict, LLMStructuredLogger.log_scorecard_dict, LLMStructuredLogger.log_kill_switch_dict, LLMStructuredLogger.log_edge_case_dict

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


============================== PACKET C-0220 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0220 (tier C) - root utils.llm_logger:_main
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _main -> LLMStructuredLogger.print_for_llm [i] -> LLMStructuredLogger.export -> LLMStructuredLogger.auto_detect_anomalies -> LLMStructuredLogger._approx_sl_pips -> LLMStructuredLogger.build_summary -> LLMStructuredLogger._collect_data
- Called from: scripts.analysis.reachability_validation_report:build_evidence

CODE (only these functions are under review; STUBS are context only)
### utils.llm_logger:_main  (src/utils/llm_logger.py:585-615)
  585| def _main(argv: List[str]) -> int:
  586|     import argparse
  587| 
  588|     parser = argparse.ArgumentParser(
  589|         description="LLMStructuredLogger — export UAT session payload."
  590|     )
  591|     parser.add_argument("--area",     type=int, required=True,     help="UAT area 1–7")
  592|     parser.add_argument("--phase",    type=str, default="UAT",     help="Phase label")
  593|     parser.add_argument("--pair",     type=str, default="ALL")
  594|     parser.add_argument("--timeframe",type=str, default="ALL")
  595|     parser.add_argument("--export",   type=str, default=None,      help="Output JSON path")
  596|     parser.add_argument("--print",    action="store_true",          help="Print compact payload")
  597|     args = parser.parse_args(argv)
  598| 
  599|     llm_logger = LLMStructuredLogger(
  600|         uat_area  = args.area,
  601|         phase     = args.phase,
  602|         pair      = args.pair,
  603|         timeframe = args.timeframe,
  604|     )
  605| 
  606|     payload = llm_logger.export(path=args.export)
  607| 
  608|     if args.print:
  609|         llm_logger.print_for_llm()
  610|     elif args.export:
  611|         print(f"Exported to {args.export}")
  612|     else:
  613|         print(json.dumps(payload, indent=2, default=str))
  614| 
  615|     return 0

### utils.llm_logger:LLMStructuredLogger.print_for_llm  (src/utils/llm_logger.py:516-548)
  516|     def print_for_llm(self) -> None:
  517|         """
  518|         Print a compact version of the payload.
  519| 
  520|         Large arrays are summarised to keep output under ~2000 tokens:
  521|           - signals[50] → signals[0:5] + signal_stats{}
  522|           - equity_curve[1000] → sampled every 50 points
  523|         """
  524|         payload = self.export()
  525|         compact = dict(payload)
  526| 
  527|         # Compress signals array
  528|         if "signals" in compact.get("data", {}):
  529|             sigs = compact["data"]["signals"]
  530|             if len(sigs) > _MAX_SIGNALS_INLINE:
  531|                 compact["data"]["signals_sample"] = sigs[:_MAX_SIGNALS_INLINE]
  532|                 compact["data"]["signals_omitted"] = (
  533|                     f"... {len(sigs) - _MAX_SIGNALS_INLINE} more "
  534|                     f"(see exported file for full list)"
  535|                 )
  536|                 del compact["data"]["signals"]
  537| 
  538|         # Compress equity curves
  539|         for mc in compact.get("data", {}).get("mc_results", []):
  540|             for band in ("p5", "p50", "p95"):
  541|                 curve = mc.get("equity_curve_points", {}).get(band, [])
  542|                 if len(curve) > _MAX_SIGNALS_INLINE * 2:
  543|                     mc["equity_curve_points"][band] = (
  544|                         curve[::_EQUITY_SAMPLE_STEP]
  545|                         + ([curve[-1]] if curve else [])
  546|                     )
  547| 
  548|         print(json.dumps(compact, indent=2, default=str))

### utils.llm_logger:LLMStructuredLogger.export  (src/utils/llm_logger.py:496-514)
  496|     def export(self, path: Optional[str] = None) -> Dict[str, Any]:
  497|         """
  498|         Finalise and return the full JSON payload.
  499|         Optionally writes to disk.
  500| 
  501|         Returns the payload dict — paste into this chat for analysis.
  502|         """
  503|         self.auto_detect_anomalies()
  504|         self.build_summary()
  505|         self._payload.data = self._collect_data()
  506| 
  507|         payload = asdict(self._payload)
  508| 
  509|         if path:
  510|             out = Path(path)
  511|             out.parent.mkdir(parents=True, exist_ok=True)
  512|             out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
  513| 
  514|         return payload

### utils.llm_logger:LLMStructuredLogger.auto_detect_anomalies  (src/utils/llm_logger.py:381-411)
  381|     def auto_detect_anomalies(self) -> None:
  382|         """
  383|         Run built-in anomaly rules against all logged data.
  384|         Called automatically inside export().
  385|         """
  386|         for sig in self._signals:
  387|             if sig.confidence > _OVERFIT_CONFIDENCE:
  388|                 self.flag_anomaly(
  389|                     f"Signal #{sig.id}: confidence={sig.confidence:.2f} "
  390|                     f"> {_OVERFIT_CONFIDENCE} — check overfitting",
  391|                     oi_ref="OI-02",
  392|                 )
  393|             sl_pips = self._approx_sl_pips(sig.entry, sig.sl, sig.ts)
  394|             if 0 < sl_pips < _MIN_SL_PIPS:
  395|                 self.flag_anomaly(
  396|                     f"Signal #{sig.id}: SL distance ~{sl_pips:.1f} pips "
  397|                     f"< {_MIN_SL_PIPS} pip minimum — likely misconfiguration"
  398|                 )
  399|             if sig.sl_inr > _MAX_SL_INR:
  400|                 self.flag_anomaly(
  401|                     f"Signal #{sig.id}: sl_inr=INR {sig.sl_inr:.0f} "
  402|                     f"exceeds INR {_MAX_SL_INR:.0f} cap"
  403|                 )
  404| 
  405|         for mc in self._mc_results:
  406|             if not mc.p_ruin_pass:
  407|                 self.flag_anomaly(
  408|                     f"MC {mc.strategy}: P(ruin)={mc.p_ruin:.1%} — "
  409|                     "already flagged above",
  410|                     oi_ref="OI-08",
  411|                 )

### utils.llm_logger:LLMStructuredLogger._approx_sl_pips  (src/utils/llm_logger.py:571-578)
  571|     def _approx_sl_pips(entry: float, sl: float, ts: str) -> float:
  572|         """Heuristic: determine pip multiplier from price magnitude."""
  573|         if entry <= 0:
  574|             return 0.0
  575|         diff = abs(entry - sl)
  576|         # JPY pairs trade ~100–160; all others ~0.6–2.0
  577|         multiplier = 100.0 if entry > 10.0 else 10_000.0
  578|         return round(diff * multiplier, 2)

### utils.llm_logger:LLMStructuredLogger.build_summary  (src/utils/llm_logger.py:415-492)
  415|     def build_summary(self) -> None:
  416|         """Compute summary stats from all logged data. Called inside export()."""
  417|         area = self._payload.uat_area
  418| 
  419|         if area == 1 and self._signals:
  420|             confs = [s.confidence for s in self._signals]
  421|             strategies_used: set = set()
  422|             for s in self._signals:
  423|                 strategies_used.update(s.strategies)
  424|             tp_hits = sum(1 for s in self._signals if s.outcome == "TP_HIT")
  425|             sl_hits = sum(1 for s in self._signals if s.outcome == "SL_HIT")
  426|             self._payload.summary = {
  427|                 "total_signals":      len(self._signals),
  428|                 "buy_count":          sum(1 for s in self._signals if s.signal == "BUY"),
  429|                 "sell_count":         sum(1 for s in self._signals if s.signal == "SELL"),
  430|                 "no_trade_count":     sum(1 for s in self._signals if s.signal == "NO_TRADE"),
  431|                 "avg_confidence":     round(mean(confs), 3) if confs else 0.0,
  432|                 "strategies_fired":   sorted(strategies_used),
  433|                 "tp_hits":            tp_hits,
  434|                 "sl_hits":            sl_hits,
  435|                 "sim_win_rate":       round(tp_hits / max(tp_hits + sl_hits, 1), 3),
  436|             }
  437| 
  438|         elif area == 2 and self._simulations:
  439|             correct = sum(1 for s in self._simulations if s.correct)
  440|             self._payload.summary = {
  441|                 "candles_tested":   len(self._simulations),
  442|                 "correct_outcome":  correct,
  443|                 "incorrect_outcome": len(self._simulations) - correct,
  444|                 "accuracy_pct":     round(correct / len(self._simulations) * 100, 1),
  445|             }
  446| 
  447|         elif area == 3 and self._alerts:
  448|             latencies = [a.latency_ms for a in self._alerts]
  449|             self._payload.summary = {
  450|                 "alerts_triggered":  len(self._alerts),
  451|                 "alerts_received":   len(self._alerts),
  452|                 "avg_latency_ms":    round(mean(latencies), 0) if latencies else 0,
  453|                 "max_latency_ms":    max(latencies) if latencies else 0,
  454|                 "sla_breaches":      sum(1 for a in self._alerts if not a.sla_pass),
  455|             }
  456| 
  457|         elif area == 4 and self._scorecards:
  458|             passed = sum(1 for c in self._scorecards if c.status == "APPROVED")
  459|             self._payload.summary = {
  460|                 "strategies_tested":  len(self._scorecards),
  461|                 "strategies_passed":  passed,
  462|                 "strategies_failed":  len(self._scorecards) - passed,
  463|                 "total_trades":       sum(
  464|                     c.aggregate.get("total_trades", 0) for c in self._scorecards
  465|                 ),
  466|             }
  467| 
  468|         elif area == 5 and self._mc_results:
  469|             all_passed = all(m.p_ruin_pass for m in self._mc_results)
  470|             self._payload.summary = {
  471|                 "strategies_tested":   len(self._mc_results),
  472|                 "runs_per_strategy":   1000,
  473|                 "all_passed":          all_passed,
  474|             }
  475| 
  476|         elif area == 6 and self._kill_events:
  477|             ev = self._kill_events[-1]
  478|             self._payload.summary = {
  479|                 "kill_switch_triggered": True,
  480|                 "trigger_threshold_inr": ev.threshold_inr,
  481|                 "actual_loss_inr":       ev.cumulative_loss_inr,
  482|                 "telegram_alert_fired":  ev.telegram_sent,
  483|                 "latency_ms":            ev.latency_ms,
  484|             }
  485| 
  486|         elif area == 7 and self._edge_cases:
  487|             passed = sum(1 for e in self._edge_cases if e.passed)
  488|             self._payload.summary = {
  489|                 "edge_cases_tested": len(self._edge_cases),
  490|                 "passed":            passed,
  491|                 "failed":            len(self._edge_cases) - passed,
  492|             }

### utils.llm_logger:LLMStructuredLogger._collect_data  (src/utils/llm_logger.py:552-568)
  552|     def _collect_data(self) -> Dict[str, Any]:
  553|         area = self._payload.uat_area
  554|         if area == 1:
  555|             return {"signals": [asdict(s) for s in self._signals]}
  556|         if area == 2:
  557|             return {"simulations": [asdict(s) for s in self._simulations]}
  558|         if area == 3:
  559|             return {"alerts": [asdict(a) for a in self._alerts]}
  560|         if area == 4:
  561|             return {"scorecards": [asdict(c) for c in self._scorecards]}
  562|         if area == 5:
  563|             return {"mc_results": [asdict(m) for m in self._mc_results]}
  564|         if area == 6:
  565|             return {"kill_events": [asdict(e) for e in self._kill_events]}
  566|         if area == 7:
  567|             return {"edge_cases": [asdict(e) for e in self._edge_cases]}
  568|         return {}
STUBS (callees outside this flow - signature + first docstring line only)
- utils.llm_logger:LLMStructuredLogger.__init__  src/utils/llm_logger.py:191  `def __init__(`
- utils.llm_logger:LLMStructuredLogger.flag_anomaly  src/utils/llm_logger.py:373  `def flag_anomaly(self, message: str, oi_ref: Optional[str] = None) -> None:`  - Manually flag an anomaly. Also adds OI reference if provided.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.export[2], mean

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

