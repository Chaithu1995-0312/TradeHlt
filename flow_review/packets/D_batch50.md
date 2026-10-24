EPIC-86 TIER D batch 50 (wave D1): 5 flows, ~1412 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0484 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0484 (tier D) - root scripts.research.live_alert_resolver:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_costume_alerts -> _iter_events -> systemic_alerts
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.live_alert_resolver:main  (scripts/research/live_alert_resolver.py:291-373)
  291| def main() -> None:
  292|     ap = argparse.ArgumentParser()
  293|     ap.add_argument("--events", type=Path, required=True)
  294|     ap.add_argument("--out-dir", type=Path, required=True)
  295|     ap.add_argument("--instrument", default="XAUUSD")
  296|     ap.add_argument("--api-run-id", required=True)
  297|     ap.add_argument("--content-run-id", default=None)
  298|     ap.add_argument("--expansion-min", type=int, default=PLAYBOOK_EXPANSION_MIN)
  299|     ap.add_argument("--chart-bound", action="store_true")
  300|     ap.add_argument("--live-rail-bound", action="store_true")
  301|     ap.add_argument("--stamp-trust", default=None)
  302|     ap.add_argument("--cost-model-id", default=None)
  303|     ap.add_argument("--monitor-alerts", type=Path, default=ROOT / "ui_kits/live_monitor/alerts.json")
  304|     args = ap.parse_args()
  305| 
  306|     args.out_dir.mkdir(parents=True, exist_ok=True)
  307|     costume = resolve_costume_alerts(
  308|         args.events,
  309|         instrument=args.instrument,
  310|         api_run_id=args.api_run_id,
  311|         content_run_id=args.content_run_id,
  312|         expansion_min=args.expansion_min,
  313|     )
  314|     systemic = systemic_alerts(
  315|         instrument=args.instrument,
  316|         api_run_id=args.api_run_id,
  317|         content_run_id=args.content_run_id,
  318|         chart_bound=args.chart_bound,
  319|         live_rail_bound=args.live_rail_bound,
  320|         stamp_trust=args.stamp_trust,
  321|         cost_model_id=args.cost_model_id,
  322|     )
  323|     all_alerts = systemic + costume
  324| 
  325|     jsonl = args.out_dir / "alerts.jsonl"
  326|     with jsonl.open("w", encoding="utf-8") as f:
  327|         for a in all_alerts:
  328|             f.write(json.dumps(asdict(a), default=str) + "\n")
  329| 
  330|     # Summarize
  331|     from collections import Counter
  332| 
  333|     kinds = Counter(a.kind for a in all_alerts)
  334|     action = [a for a in all_alerts if a.severity == "action"]
  335|     watch = [a for a in all_alerts if a.severity == "watch"]
  336|     blockers = [a for a in all_alerts if a.severity == "blocker"]
  337| 
  338|     snapshot = {
  339|         "schema_id": "live_alert_v1",
  340|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  341|         "api_run_id": args.api_run_id,
  342|         "content_run_id": args.content_run_id,
  343|         "instrument": args.instrument,
  344|         "n_alerts": len(all_alerts),
  345|         "kinds": dict(kinds),
  346|         "n_action": len(action),
  347|         "n_watch": len(watch),
  348|         "n_blocker": len(blockers),
  349|         "open_blockers": [asdict(a) for a in blockers],
  350|         "last_action": [asdict(a) for a in action[-10:]],
  351|         "last_watch": [asdict(a) for a in watch[-10:]],
  352|         "alerts_path": str(jsonl),
  353|     }
  354|     (args.out_dir / "alerts_snapshot.json").write_text(
  355|         json.dumps(snapshot, indent=2) + "\n", encoding="utf-8"
  356|     )
  357|     args.monitor_alerts.parent.mkdir(parents=True, exist_ok=True)
  358|     args.monitor_alerts.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
  359| 
  360|     # Patch live_monitor state.json
  361|     state_path = ROOT / "ui_kits/live_monitor/state.json"
  362|     if state_path.exists():
  363|         state = json.loads(state_path.read_text(encoding="utf-8"))
  364|         state["alert_schema_id"] = "live_alert_v1"
  365|         state["alerts_open"] = len(blockers) + len(action)
  366|         state["alerts_n"] = len(all_alerts)
  367|         state["alerts_kinds"] = dict(kinds)
  368|         state["alerts_last"] = [asdict(a) for a in (action[-3:] + watch[-2:] + blockers[:3])]
  369|         state["alerts_snapshot_path"] = "ui_kits/live_monitor/alerts.json"
  370|         state["ts"] = datetime.now(timezone.utc).isoformat()
  371|         state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
  372| 
  373|     print(json.dumps({"n": len(all_alerts), "kinds": dict(kinds), "out": str(jsonl)}, indent=2))

### scripts.research.live_alert_resolver:resolve_costume_alerts  (scripts/research/live_alert_resolver.py:48-210)
   48| def resolve_costume_alerts(
   49|     events_path: Path,
   50|     *,
   51|     instrument: str,
   52|     api_run_id: str,
   53|     content_run_id: str | None,
   54|     expansion_min: int = PLAYBOOK_EXPANSION_MIN,
   55| ) -> list[Alert]:
   56|     """Walk STATE_TRANSITION stream; emit A_SETUP / orange-death / EXECUTION alerts."""
   57|     alerts: list[Alert] = []
   58|     # Track open costume: after SWEEP seen, then D, then E dwell, then R
   59|     phase = "idle"  # idle|S|D|E
   60|     exp_bars = 0
   61|     exp_start_ts = None
   62|     exp_start_idx = None
   63|     last_direction = None
   64|     sweep_ts = None
   65| 
   66|     def mint(kind: str, severity: str, ev: dict, message: str, **evidence: Any) -> Alert:
   67|         return Alert(
   68|             kind=kind,
   69|             severity=severity,
   70|             instrument=instrument,
   71|             api_run_id=api_run_id,
   72|             content_run_id=content_run_id or ev.get("run_id"),
   73|             bar_ts=ev.get("timestamp"),
   74|             candle_index=ev.get("candle_index"),
   75|             direction=evidence.get("direction") or ev.get("direction") or last_direction,
   76|             message=message,
   77|             evidence=evidence,
   78|             ts_utc=datetime.now(timezone.utc).isoformat(),
   79|         )
   80| 
   81|     for ev in _iter_events(events_path):
   82|         et = ev.get("event")
   83|         if et == "SWEEP":
   84|             phase = "S"
   85|             sweep_ts = ev.get("timestamp")
   86|             last_direction = ev.get("direction") or last_direction
   87|             exp_bars = 0
   88|             continue
   89|         if et != "STATE_TRANSITION":
   90|             # REM-ALERT-01: any RESET breaks the costume. During E => orange death
   91|             # with dwell from candle_index delta (not transition count).
   92|             if et == "RESET":
   93|                 if phase == "E":
   94|                     if exp_start_idx is not None and ev.get("candle_index") is not None:
   95|                         exp_bars = max(1, int(ev["candle_index"]) - int(exp_start_idx))
   96|                     alerts.append(
   97|                         mint(
   98|                             "EXPANSION_ORANGE_DEATH",
   99|                             "watch",
  100|                             ev,
  101|                             f"Expansion died via RESET after {exp_bars} bars (before RETEST)",
  102|                             expansion_bars=exp_bars,
  103|                             expansion_start=exp_start_ts,
  104|                             reason=ev.get("reason"),
  105|                             direction=last_direction,
  106|                             continuous=False,
  107|                         )
  108|                     )
  109|                 # S/D or post-death: hard idle (HTF/session kill)
  110|                 phase = "idle"
  111|                 exp_bars = 0
  112|                 exp_start_idx = None
  113|                 exp_start_ts = None
  114|                 sweep_ts = None
  115|             continue
  116| 
  117|         frm, to = ev.get("state_from"), ev.get("state_to")
  118|         if to == "SWEEP" or (frm and to == "SWEEP"):
  119|             phase = "S"
  120|             sweep_ts = ev.get("timestamp")
  121|             last_direction = ev.get("direction") or last_direction
  122|             exp_bars = 0
  123|         elif to == "DISPLACEMENT" and phase in ("S", "idle"):
  124|             phase = "D"
  125|             last_direction = ev.get("direction") or last_direction
  126|         elif to == "EXPANSION" and phase in ("D", "S", "E"):
  127|             if phase != "E":
  128|                 exp_start_ts = ev.get("timestamp")
  129|                 exp_start_idx = ev.get("candle_index")
  130|             phase = "E"
  131|             last_direction = ev.get("direction") or last_direction
  132|             # dwell estimated at exit via candle_index delta (transitions != bars)
  133|             if exp_start_idx is not None and ev.get("candle_index") is not None:
  134|                 exp_bars = max(1, int(ev["candle_index"]) - int(exp_start_idx) + 1)
  135|         elif to == "RETEST" and phase == "E":
  136|             if exp_start_idx is not None and ev.get("candle_index") is not None:
  137|                 exp_bars = max(1, int(ev["candle_index"]) - int(exp_start_idx))
  138|             if exp_bars > 200:
  139|                 alerts.append(
  140|                     mint(
  141|                         "A_SETUP_CANDIDATE",
  142|                         "info",
  143|                         ev,
  144|                         f"Retest after non-continuous expansion span ({exp_bars} bars) — discarded",
  145|                         expansion_bars=exp_bars,
  146|                         expansion_start=exp_start_ts,
  147|                         direction=last_direction,
  148|                         near_miss=True,
  149|                         noncontinuous=True,
  150|                     )
  151|                 )
  152|             elif exp_bars >= expansion_min:
  153|                 alerts.append(
  154|                     mint(
  155|                         "A_SETUP_CANDIDATE",
  156|                         "action",
  157|                         ev,
  158|                         f"PLAYBOOK costume S→D→E({exp_bars}≥{expansion_min})→R",
  159|                         expansion_bars=exp_bars,
  160|                         expansion_start=exp_start_ts,
  161|                         sweep_ts=sweep_ts,
  162|                         direction=last_direction,
  163|                         playbook="S→D→E≥8→R",
  164|                     )
  165|                 )
  166|             else:
  167|                 alerts.append(
  168|                     mint(
  169|                         "A_SETUP_CANDIDATE",
  170|                         "info",
  171|                         ev,
  172|                         f"Retest after short expansion ({exp_bars}<{expansion_min}) — near-miss",
  173|                         expansion_bars=exp_bars,
  174|                         expansion_start=exp_start_ts,
  175|                         direction=last_direction,
  176|                         near_miss=True,
  177|                     )
  178|                 )
  179|             phase = "idle"
  180|             exp_bars = 0
  181|         elif to == "EXECUTION":
  182|             alerts.append(
  183|                 mint(
  184|                     "EXECUTION_RARE",
  185|                     "watch",
  186|                     ev,
  187|                     "EXECUTION hit — trail inside expansion; do not wait for X to manage risk",
  188|                     direction=ev.get("direction") or last_direction,
  189|                 )
  190|             )
  191|         elif phase == "E" and to in ("RANGE", "SHADOW_PENDING", "EXPIRED") and frm == "EXPANSION":
  192|             alerts.append(
  193|                 mint(
  194|                     "EXPANSION_ORANGE_DEATH",
  195|                     "watch",
  196|                     ev,
  197|                     f"Orange death {frm}→{to} after {exp_bars} bars",
  198|                     expansion_bars=exp_bars,
  199|                     expansion_start=exp_start_ts,
  200|                     direction=last_direction,
  201|                 )
  202|             )
  203|             phase = "idle"
  204|             exp_bars = 0
  205| 
  206|         # dwell: consecutive EXPANSION self-transitions are rare; also count by candle gaps
  207|         # If we stay in E and see another transition from EXPANSION to EXPANSION — handled above.
  208|         # Approximate dwell: each STATE_TRANSITION while in E from EXPANSION increments once already.
  209| 
  210|     return alerts

### scripts.research.live_alert_resolver:_iter_events  (scripts/research/live_alert_resolver.py:39-45)
   39| def _iter_events(path: Path) -> Iterator[dict]:
   40|     with path.open(encoding="utf-8") as f:
   41|         for line in f:
   42|             line = line.strip()
   43|             if not line:
   44|                 continue
   45|             yield json.loads(line)

### scripts.research.live_alert_resolver:systemic_alerts  (scripts/research/live_alert_resolver.py:213-288)
  213| def systemic_alerts(
  214|     *,
  215|     instrument: str,
  216|     api_run_id: str,
  217|     content_run_id: str | None,
  218|     chart_bound: bool,
  219|     live_rail_bound: bool,
  220|     stamp_trust: str | None,
  221|     cost_model_id: str | None,
  222| ) -> list[Alert]:
  223|     now = datetime.now(timezone.utc).isoformat()
  224|     out: list[Alert] = []
  225|     base = dict(
  226|         instrument=instrument,
  227|         api_run_id=api_run_id,
  228|         content_run_id=content_run_id,
  229|         ts_utc=now,
  230|         constructor_id="engine",
  231|     )
  232|     if not chart_bound:
  233|         out.append(
  234|             Alert(
  235|                 kind="CHART_UNBOUND",
  236|                 severity="blocker",
  237|                 message="Desk chart unbound — no engine occupancy for bind",
  238|                 remediation_id="REM-CRT-01",
  239|                 **base,
  240|             )
  241|         )
  242|     if not live_rail_bound:
  243|         out.append(
  244|             Alert(
  245|                 kind="CHART_UNBOUND",
  246|                 severity="blocker",
  247|                 message="Live rail chart unbound (rail_skips_process_candle)",
  248|                 evidence={"reason": "rail_skips_process_candle"},
  249|                 remediation_id="REM-CRT-02",
  250|                 **base,
  251|             )
  252|         )
  253|     if stamp_trust == "FRESH_EMIT_VERIFIED" and cost_model_id:
  254|         out.append(
  255|             Alert(
  256|                 kind="STAMP_TRUST_OK",
  257|                 severity="info",
  258|                 message=f"Cost stamp trusted: {cost_model_id}",
  259|                 evidence={"stamp_trust": stamp_trust, "cost_model_id": cost_model_id},
  260|                 remediation_id="REM-COST-01",
  261|                 **base,
  262|             )
  263|         )
  264|     elif not cost_model_id or cost_model_id == "UNSTAMPED":
  265|         out.append(
  266|             Alert(
  267|                 kind="COST_UNSTAMPED",
  268|                 severity="blocker",
  269|                 message="Cost identity unstamped on active artifact",
  270|                 remediation_id="REM-COST-01",
  271|                 **base,
  272|             )
  273|         )
  274|     # Standing open remediations worth surfacing
  275|     for rid, msg in [
  276|         ("REM-SOFT-01", "Ultron gates gross RR; ledger nets G1+G2"),
  277|         ("REM-CRT-02", "Paper side-car exists; streaming/orchestrator density still research-open"),
  278|     ]:
  279|         out.append(
  280|             Alert(
  281|                 kind="BLOCKER_OPEN",
  282|                 severity="blocker",
  283|                 message=msg,
  284|                 remediation_id=rid,
  285|                 **base,
  286|             )
  287|         )
  288|     return out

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


============================== PACKET D-0485 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0485 (tier D) - root scripts.research.live_alert_telegram_bridge:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> select_alerts -> fingerprint -> iter_alerts -> build_bridge -> _load_dotenv_telegram -> _env_creds -> format_live_alert_v1
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.live_alert_telegram_bridge:main  (scripts/research/live_alert_telegram_bridge.py:187-291)
  187| def main() -> None:
  188|     ap = argparse.ArgumentParser(description="REM-TG-01 live_alert_v1 -> Telegram bridge")
  189|     ap.add_argument("--alerts-jsonl", type=Path, required=True)
  190|     ap.add_argument("--out-dir", type=Path, required=True)
  191|     ap.add_argument("--force-dry-run", action="store_true", default=True)
  192|     ap.add_argument(
  193|         "--allow-live-send",
  194|         action="store_true",
  195|         help="DANGEROUS: real HTTP via TELEGRAM_* env (not research default)",
  196|     )
  197|     ap.add_argument("--from-prod-config", action="store_true")
  198|     ap.add_argument("--include-execution", action="store_true", default=True)
  199|     ap.add_argument("--limit", type=int, default=5, help="Max messages this run")
  200|     ap.add_argument("--seen-path", type=Path, default=None, help="Fingerprint store for REM-TG-04")
  201|     args = ap.parse_args()
  202| 
  203|     force_dry = not args.allow_live_send
  204|     args.out_dir.mkdir(parents=True, exist_ok=True)
  205|     seen_path = args.seen_path or (args.out_dir / "telegram_seen_fingerprints.json")
  206|     seen: set[str] = set()
  207|     if seen_path.exists():
  208|         seen = set(json.loads(seen_path.read_text(encoding="utf-8")).get("fingerprints", []))
  209| 
  210|     selected = select_alerts(
  211|         iter_alerts(args.alerts_jsonl),
  212|         severities=set(DEFAULT_SEVERITIES),
  213|         include_execution=args.include_execution,
  214|         seen=seen,
  215|     )
  216|     selected = selected[: max(0, args.limit)]
  217| 
  218|     tg, cred_source = build_bridge(force_dry_run=force_dry, from_prod=args.from_prod_config)
  219|     results = []
  220|     dry_log_path = args.out_dir / "telegram_dry_run.log"
  221|     with dry_log_path.open("a", encoding="utf-8") as logf:
  222|         for a in selected:
  223|             text = format_live_alert_v1(a)
  224|             ok = tg.send_research_alert(text)
  225|             rec = {
  226|                 "ts_utc": datetime.now(timezone.utc).isoformat(),
  227|                 "ok": bool(ok),
  228|                 "dry_run": force_dry,
  229|                 "fingerprint": a["_fingerprint"],
  230|                 "kind": a.get("kind"),
  231|                 "severity": a.get("severity"),
  232|                 "bar_ts": a.get("bar_ts"),
  233|                 "api_run_id": a.get("api_run_id"),
  234|                 "text": text,
  235|             }
  236|             results.append(rec)
  237|             logf.write(json.dumps(rec, ensure_ascii=False) + "\n")
  238| 
  239|     seen_path.write_text(
  240|         json.dumps(
  241|             {
  242|                 "fingerprints": sorted(seen),
  243|                 "updated_utc": datetime.now(timezone.utc).isoformat(),
  244|                 "remediation": "REM-TG-04",
  245|             },
  246|             indent=2,
  247|         )
  248|         + "\n",
  249|         encoding="utf-8",
  250|     )
  251| 
  252|     summary = {
  253|         "remediation": "REM-TG-01",
  254|         "format": "REM-TG-02",
  255|         "dedupe": "REM-TG-04",
  256|         "authority": "RESEARCH_ONLY",
  257|         "force_dry_run": force_dry,
  258|         "credential_source": cred_source,
  259|         "env_token_set": bool(os.environ.get("TELEGRAM_BOT_TOKEN")),
  260|         "env_chat_set": bool(os.environ.get("TELEGRAM_CHAT_ID")),
  261|         "n_selected": len(selected),
  262|         "n_sent_ok": sum(1 for r in results if r["ok"]),
  263|         "alerts_jsonl": str(args.alerts_jsonl),
  264|         "dry_log": str(dry_log_path),
  265|         "results": results,
  266|         "note": (
  267|             "No BUY/SELL signal ontology; CRT live_alert_v1 text only. "
  268|             "Creds from TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID. "
  269|             "HTTP suppressed when force_dry_run."
  270|         ),
  271|     }
  272|     (args.out_dir / "REM_TG_01_VERIFY.json").write_text(
  273|         json.dumps(summary, indent=2) + "\n", encoding="utf-8"
  274|     )
  275|     print(
  276|         json.dumps(
  277|             {
  278|                 k: summary[k]
  279|                 for k in (
  280|                     "n_selected",
  281|                     "n_sent_ok",
  282|                     "force_dry_run",
  283|                     "credential_source",
  284|                     "env_token_set",
  285|                     "env_chat_set",
  286|                     "dry_log",
  287|                 )
  288|             },
  289|             indent=2,
  290|         )
  291|     )

### scripts.research.live_alert_telegram_bridge:select_alerts  (scripts/research/live_alert_telegram_bridge.py:71-98)
   71| def select_alerts(
   72|     alerts: Iterable[dict[str, Any]],
   73|     *,
   74|     severities: set[str],
   75|     include_execution: bool,
   76|     seen: set[str],
   77| ) -> list[dict[str, Any]]:
   78|     out: list[dict[str, Any]] = []
   79|     for a in alerts:
   80|         kind = a.get("kind")
   81|         sev = a.get("severity")
   82|         ok = sev in severities
   83|         if include_execution and kind == "EXECUTION_RARE":
   84|             ok = True
   85|         if kind == "A_SETUP_CANDIDATE" and sev == "action":
   86|             ok = True
   87|         if not ok:
   88|             continue
   89|         if kind == "A_SETUP_CANDIDATE" and (a.get("evidence") or {}).get("near_miss"):
   90|             continue
   91|         fp = fingerprint(a)
   92|         if fp in seen:
   93|             continue
   94|         seen.add(fp)
   95|         a = dict(a)
   96|         a["_fingerprint"] = fp
   97|         out.append(a)
   98|     return out

### scripts.research.live_alert_telegram_bridge:fingerprint  (scripts/research/live_alert_telegram_bridge.py:50-59)
   50| def fingerprint(alert: dict[str, Any]) -> str:
   51|     raw = "|".join(
   52|         [
   53|             str(alert.get("kind")),
   54|             str(alert.get("bar_ts")),
   55|             str(alert.get("api_run_id")),
   56|             str(alert.get("candle_index")),
   57|         ]
   58|     )
   59|     return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

### scripts.research.live_alert_telegram_bridge:iter_alerts  (scripts/research/live_alert_telegram_bridge.py:62-68)
   62| def iter_alerts(path: Path) -> Iterable[dict[str, Any]]:
   63|     with path.open(encoding="utf-8") as f:
   64|         for line in f:
   65|             line = line.strip()
   66|             if not line:
   67|                 continue
   68|             yield json.loads(line)

### scripts.research.live_alert_telegram_bridge:build_bridge  (scripts/research/live_alert_telegram_bridge.py:131-184)
  131| def build_bridge(*, force_dry_run: bool, from_prod: bool) -> tuple[TelegramBridge, str]:
  132|     """Prefer TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID. Never log secret values.
  133| 
  134|     Returns (bridge, credential_source) where credential_source is
  135|     env | prod | placeholder.
  136|     """
  137|     _load_dotenv_telegram(ROOT)
  138|     token, chat = _env_creds()
  139| 
  140|     if not force_dry_run:
  141|         if not token or not chat:
  142|             raise SystemExit(
  143|                 "REM-TG-01: --allow-live-send requires TELEGRAM_BOT_TOKEN and "
  144|                 "TELEGRAM_CHAT_ID in the environment (or ROOT/.env)."
  145|             )
  146|         return (
  147|             TelegramBridge(
  148|                 bot_token=token,
  149|                 chat_id=chat,
  150|                 enabled=True,
  151|                 dry_run=False,
  152|             ),
  153|             "env",
  154|         )
  155| 
  156|     # dry-run path
  157|     if token and chat:
  158|         tg = TelegramBridge(
  159|             bot_token=token,
  160|             chat_id=chat,
  161|             enabled=True,
  162|             dry_run=True,
  163|         )
  164|         source = "env"
  165|     elif from_prod:
  166|         tg = TelegramBridge.from_prod_config()
  167|         tg._dry_run = True  # noqa: SLF001
  168|         source = "prod"
  169|         if not tg._token or not tg._chat_id:  # noqa: SLF001
  170|             tg._token = "DRY_RUN_PLACEHOLDER"  # noqa: SLF001
  171|             tg._chat_id = "DRY_RUN_PLACEHOLDER"  # noqa: SLF001
  172|             tg._enabled = True  # noqa: SLF001
  173|             source = "placeholder"
  174|     else:
  175|         tg = TelegramBridge(
  176|             bot_token="DRY_RUN_PLACEHOLDER",
  177|             chat_id="DRY_RUN_PLACEHOLDER",
  178|             enabled=True,
  179|             dry_run=True,
  180|         )
  181|         source = "placeholder"
  182| 
  183|     tg._dry_run = True  # noqa: SLF001 - REM-TG-01 safety latch
  184|     return tg, source

### scripts.research.live_alert_telegram_bridge:_load_dotenv_telegram  (scripts/research/live_alert_telegram_bridge.py:101-121)
  101| def _load_dotenv_telegram(root: Path) -> None:
  102|     """Best-effort load of TELEGRAM_* from ROOT/.env without printing values."""
  103|     env_path = root / ".env"
  104|     if not env_path.is_file():
  105|         return
  106|     try:
  107|         for raw in env_path.read_text(encoding="utf-8").splitlines():
  108|             line = raw.strip()
  109|             if not line or line.startswith("#") or "=" not in line:
  110|                 continue
  111|             k, _, v = line.partition("=")
  112|             k = k.strip()
  113|             if k not in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
  114|                 continue
  115|             if os.environ.get(k):
  116|                 continue
  117|             v = v.strip().strip('"').strip("'")
  118|             if v:
  119|                 os.environ[k] = v
  120|     except OSError:
  121|         return

### scripts.research.live_alert_telegram_bridge:format_live_alert_v1  (scripts/research/live_alert_telegram_bridge.py:27-47)
   27| def format_live_alert_v1(alert: dict[str, Any]) -> str:
   28|     """REM-TG-02 format contract - not a SIGNAL BUY/SELL blurb."""
   29|     kind = alert.get("kind", "UNKNOWN")
   30|     instrument = alert.get("instrument", "?")
   31|     ev = alert.get("evidence") or {}
   32|     lines = [
   33|         f"LIVE_ALERT_V1 | {kind} | {instrument}",
   34|         f"severity:    {alert.get('severity')}",
   35|         f"constructor: {alert.get('constructor_id', 'engine')}",
   36|         f"bar_ts:      {alert.get('bar_ts')}",
   37|         f"api_run_id:  {alert.get('api_run_id')}",
   38|         f"message:     {alert.get('message')}",
   39|     ]
   40|     if ev.get("expansion_bars") is not None:
   41|         lines.append(f"expansion_bars: {ev.get('expansion_bars')}")
   42|     if alert.get("direction"):
   43|         lines.append(f"direction:  {alert.get('direction')}")
   44|     if alert.get("remediation_id"):
   45|         lines.append(f"remediation: {alert.get('remediation_id')}")
   46|     lines.append("authority: RESEARCH_ONLY - not an order / not economic claim")
   47|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- live.telegram_bridge:TelegramBridge.send_research_alert  src/live/telegram_bridge.py:220  `def send_research_alert(self, text: str) -> bool:`  - Send a free-form research / live_alert_v1 message (not a BUY/SELL signal).
- live.telegram_bridge:TelegramBridge.__init__  src/live/telegram_bridge.py:86  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _env_creds

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.sha256[2]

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


============================== PACKET D-0488 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0488 (tier D) - root scripts.research.live_path_replay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_backtest -> _load_trades -> _f -> _r_metrics -> _dollar_metrics -> _size_dist -> _replay
- Called from: scripts.research.live_path_replay:_backtest_book, scripts.research.live_path_replay:_disp_sweep, scripts.research.live_path_replay:_disp_sweep_full, scripts.research.live_path_replay:_features_from_row, scripts.research.live_path_replay:_pref
KNOWN (already recorded - do NOT re-report these):
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### scripts.research.live_path_replay:main  (scripts/research/live_path_replay.py:606-818)
  606| def main(argv=None) -> int:
  607|     ap = argparse.ArgumentParser(description=__doc__)
  608|     ap.add_argument("--instrument", default="BNBUSDT")
  609|     ap.add_argument("--csv", default=None, help="default data/<INSTR>_M15.csv")
  610|     ap.add_argument("--output-dir", default="results/live_path_replay")
  611|     ap.add_argument("--regime", default="trend",
  612|                     choices=["trend", "range", "neutral", "uncertain"],
  613|                     help="wrapper regime factor (regime not recorded per trade) — see ASSUMPTION")
  614|     ap.add_argument("--disp-sweep", action="store_true",
  615|                     help="run the BREAKOUT disp_strength sensitivity sweep (gate-admission, CRT reused)")
  616|     ap.add_argument("--disp-sweep-full", action="store_true",
  617|                     help="full-backtest disp sweep: re-run backtest per threshold (captures TP1->exit)")
  618|     ap.add_argument("--trades-csv", default=None,
  619|                     help="reuse an existing run's <INSTR>_trades.csv instead of re-running the backtest")
  620|     ap.add_argument("--feature-source", default="canonical", choices=["canonical", "runtime"],
  621|                     help="canonical = what the Engine rail feeder passes (default); runtime = CRT-engine copies")
  622|     ap.add_argument("--vol-atr-basis", default=None, choices=["legacy_relative", "absolute"],
  623|                     help="override gate_intelligence.gate_vol_atr_basis for this run (F-109 A/B)")
  624|     ap.add_argument("--start", default=None, help="keep trades opened_at >= this (YYYY-MM-DD); time-range subset")
  625|     ap.add_argument("--end", default=None, help="keep trades opened_at < this (YYYY-MM-DD)")
  626|     args = ap.parse_args(argv)
  627|     global _FEATURE_SOURCE
  628|     _FEATURE_SOURCE = args.feature_source
  629| 
  630|     instrument = args.instrument
  631|     csv = args.csv or f"data/{instrument}_M15.csv"
  632|     out = Path(args.output_dir)
  633|     out.mkdir(parents=True, exist_ok=True)
  634|     # Redirect kill-switch persistence under the output dir (measure-only side-effect isolation).
  635|     _urg._KS_STATE_PATH = out / "_ks_state.json"
  636| 
  637|     # EPIC-84: the live hook's own assembler (execution_planner ∪ gate_intelligence ∪
  638|     # CRT-resolved breakout threshold), fail closed -- no silent skip of a missing section.
  639|     from config_layer.execution_planner import planner_config_from_production
  640|     from config_layer.production_config import get_full_config_dict
  641|     planner_cfg = planner_config_from_production(get_full_config_dict(), instrument)
  642|     if args.vol_atr_basis:
  643|         planner_cfg["gate_vol_atr_basis"] = args.vol_atr_basis
  644|     ultron_cfg = dict(get_prod_section("ultron_risk_gate"))
  645|     crt_cfg = dict(get_prod_section("crt_engine"))  # tp1/tp2 multipliers for the planned-RR mirror
  646| 
  647|     # 1) faithful backtest on ACTIVE config
  648|     if args.trades_csv:
  649|         trades_csv, metrics = Path(args.trades_csv), None
  650|     else:
  651|         trades_csv, metrics = _run_backtest(instrument, csv, out / "_run")
  652|     rows = _load_trades(trades_csv)
  653|     if args.start:
  654|         rows = [r for r in rows if str(r.get("opened_at", "")) >= args.start]
  655|     if args.end:
  656|         rows = [r for r in rows if str(r.get("opened_at", "")) < args.end]
  657|     if not rows:
  658|         raise SystemExit("no executed trades in backtest — cannot measure live path")
  659|     print(f"## trades_csv={trades_csv} rows={len(rows)} window=[{args.start},{args.end}) "
  660|           f"feature_source={args.feature_source} "
  661|           f"gate_vol_atr_basis={planner_cfg.get('gate_vol_atr_basis', '<absent>')}")
  662| 
  663|     initial_balance = _f(rows[0], "capital_before", 100000.0)
  664|     bt_rr = [_f(r, "pnl_rr_net") for r in rows]
  665|     bt_equity = [_f(r, "capital_after") for r in rows]
  666|     backtest = {**_r_metrics(bt_rr), **_dollar_metrics(bt_equity, initial_balance),
  667|                 "position_size_dist": _size_dist([_f(r, "position_size") for r in rows])}
  668| 
  669|     # 2) TRUST GATE
  670|     approved = int(getattr(metrics, "approved_trades", len(rows)))
  671|     control = _replay(rows, planner_cfg, ultron_cfg, crt_cfg, args.regime, initial_balance, control=True)
  672|     count_ok = (backtest["trades"] == approved == len(rows))
  673|     pf_ok = (control["pf"] == backtest["pf"] and control["trades"] == backtest["trades"])
  674|     trust_ok = count_ok and pf_ok
  675| 
  676|     # 3) LIVE PATH
  677|     live = _replay(rows, planner_cfg, ultron_cfg, crt_cfg, args.regime, initial_balance, control=False)
  678| 
  679|     # 3b) RAIL-BRIDGE ARM — CRT decisions through the shared risk stage only (no planner gate)
  680|     ultron_only = _replay(rows, planner_cfg, ultron_cfg, crt_cfg, args.regime, initial_balance,
  681|                           ultron_only=True)
  682|     print(f"## ultron_only arm: trades={ultron_only['trades']}/{len(rows)} pf={ultron_only['pf']} "
  683|           f"avg_r={ultron_only['avg_r']} return_pct={ultron_only['total_return_pct']} "
  684|           f"rejects={json.dumps(ultron_only['rejects'])}")
  685| 
  686|     # 4) PLANNER REJECTION ATTRIBUTION (measure-only) — accepted vs rejected expectancy by reason
  687|     attribution = _attribution(live.get("rr_by_reason", {}))
  688|     # 5) UNKNOWN_INTENT ROOT-CAUSE ATTRIBUTION (measure-only) — why each UNKNOWN trade fell through
  689|     unknown_attr = _unknown_attribution(live.get("unknown_rows", []))
  690|     # 6) disp_strength SENSITIVITY SWEEP (measure-only) — only when requested
  691|     disp_sweep = _disp_sweep(rows, planner_cfg, ultron_cfg, crt_cfg, args.regime,
  692|                              initial_balance) if args.disp_sweep else None
  693|     # 7) FULL-BACKTEST disp sweep (measure-only) — re-runs the real backtest per threshold
  694|     disp_sweep_full = _disp_sweep_full(instrument, csv, out, planner_cfg, ultron_cfg, crt_cfg,
  695|                                        args.regime, initial_balance) if args.disp_sweep_full else None
  696| 
  697|     rejected_total = sum(live["rejects"].values())
  698|     payload = {
  699|         "prod_version": PROD_VERSION,
  700|         "instrument": instrument,
  701|         "regime_assumption": args.regime,
  702|         "initial_balance": initial_balance,
  703|         "trust_gate": {
  704|             "backtest_trades_eq_engine_approved": count_ok,
  705|             "control_pf_reproduces_backtest": pf_ok,
  706|             "trustworthy": trust_ok,
  707|         },
  708|         "backtest": backtest,
  709|         "live_path": live,
  710|         "ultron_only_arm": ultron_only,
  711|         "planner_attribution": attribution,
  712|         "unknown_intent_attribution": unknown_attr,
  713|         "disp_sweep": disp_sweep,
  714|         "disp_sweep_full": disp_sweep_full,
  715|         "gap": {
  716|             "trades_delta": live["trades"] - backtest["trades"],
  717|             "rejected_by_live_path": rejected_total,
  718|             "pf_backtest": backtest["pf"],
  719|             "pf_live_path": live["pf"],
  720|             "return_pct_backtest": backtest["total_return_pct"],
  721|             "return_pct_live_path": live["total_return_pct"],
  722|             "max_dd_pct_backtest": backtest["max_dd_pct"],
  723|             "max_dd_pct_live_path": live["max_dd_pct"],
  724|         },
  725|     }
  726|     (out / f"{instrument.lower()}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
  727| 
  728|     # ── Acceptance-Contract table ────────────────────────────────────────────
  729|     def g(d, k):
  730|         return d.get(k)
  731|     print(f"=== Live-Path Replay — {instrument} ({PROD_VERSION}) — regime={args.regime} ===")
  732|     print(f"  TRUST GATE: count_ok={count_ok} pf_ok={pf_ok} -> {'OK' if trust_ok else 'FAIL'}")
  733|     print(f"  {'Metric':<26}{'Backtest':>14}{'Live Replay':>14}")
  734|     rsel = live["rejects"]
  735|     def rc(*keys):
  736|         return sum(rsel.get(k, 0) for k in keys)
  737|     rows_out = [
  738|         ("Trades", backtest["trades"], live["trades"]),
  739|         ("Win Rate", backtest["win_rate"], live["win_rate"]),
  740|         ("PF", backtest["pf"], live["pf"]),
  741|         ("Avg R", backtest["avg_r"], live["avg_r"]),
  742|         ("Max DD (R)", backtest["max_dd_r"], live["max_dd_r"]),
  743|         ("Total Return %", backtest["total_return_pct"], live["total_return_pct"]),
  744|         ("Max DD %", backtest["max_dd_pct"], live["max_dd_pct"]),
  745|         ("Pos Size (median)", backtest["position_size_dist"]["median"], live["position_size_dist"]["median"]),
  746|         ("Planner Rejects", 0, sum(v for k, v in rsel.items() if k.startswith("planner_"))),
  747|         ("Ultron Rejects", 0, sum(v for k, v in rsel.items() if k.startswith("ultron_"))),
  748|         ("TTL Expiry Count", 0, rc("ultron_expired_signal", "ultron_malformed_expires_at")),
  749|         ("Daily Limit Rejects", 0, rc("ultron_daily_limit")),
  750|         ("Exposure Cap Rejects", 0, rc("ultron_over_exposure")),
  751|         ("Kill-switch Rejects", 0, rc("ultron_kill_switch", "ultron_kill_switch_active")),
  752|         ("RR-floor Rejects", 0, rc("ultron_rr_too_low_after_costs")),
  753|     ]
  754|     for name, b, l in rows_out:
  755|         print(f"  {name:<26}{str(b):>14}{str(l):>14}")
  756|     if rsel:
  757|         print(f"  reject breakdown: {json.dumps(rsel)}")
  758| 
  759|     # ── Planner Rejection Attribution ────────────────────────────────────────
  760|     print("\n  --- PLANNER REJECTION ATTRIBUTION (realized backtest R per decision) ---")
  761|     print(f"  {'Bucket':<16}{'N':>4}{'MeanR':>8}{'MedR':>8}{'%Pos':>7}{'MaxR':>8}{'SumR':>8}"
  762|           f"{'avg+':>7}{'avg-':>7}  Verdict")
  763|     order = ["ACCEPTED", "UNKNOWN_INTENT", "GATE_REJECT", "ULTRON_RR"]
  764|     bks = attribution["buckets"]
  765|     for lbl in order + [k for k in bks if k not in order]:
  766|         if lbl not in bks:
  767|             continue
  768|         b = bks[lbl]
  769|         print(f"  {lbl:<16}{b['count']:>4}{b['mean_r']:>8.3f}{b['median_r']:>8.3f}"
  770|               f"{b['pct_positive']*100:>6.0f}%{b['max_r']:>8.3f}{b['sum_r']:>8.3f}"
  771|               f"{b['avg_positive']:>7.2f}{b['avg_negative']:>7.2f}  {b['verdict']}")
  772|     print("  opportunity-cost ranking (reject buckets, by total forgone R):")
  773|     for o in attribution["opportunity_cost_ranking"]:
  774|         print(f"    {o['bucket']:<16} N={o['count']:<3} sumR={o['sum_r']:+.3f} "
  775|               f"(alpha_forgone={o['alpha_forgone']:+.3f} / losses_avoided={o['losses_avoided']:+.3f})"
  776|               f" -> {o['verdict']}")
  777|     print("  SAMPLE-SIZE CAVEAT: 35 trades total -> buckets are tiny; single-digit verdicts are "
  778|           "DIRECTIONAL, not conclusive.")
  779| 
  780|     # ── UNKNOWN_INTENT root-cause attribution ────────────────────────────────
  781|     print("\n  --- UNKNOWN_INTENT ROOT-CAUSE ATTRIBUTION (why each fell through _derive_intent) ---")
  782|     print(f"  {'ts':<17}{'R':>7}{'nearest':>11}{'body':>6}{'disp':>6}{'depth':>7}{'csr':>5}"
  783|           f"{'mom':>7}{'ema':>10}{'dir':>4}  cause")
  784|     for r in unknown_attr["per_trade"]:
  785|         print(f"  {r['ts']:<17}{r['rr']:>7.3f}{r['nearest']:>11}{r['body']:>6.2f}{r['disp']:>6.2f}"
  786|               f"{r['depth']:>7.2f}{r['csr']:>5}{r['mom']:>7.2f}{r['ema']:>10}{r['dir']:>4}  {r['cause']}")
  787|     print("  by cause (rank by Sum R, not count):")
  788|     for cause, a in sorted(unknown_attr["by_cause"].items(), key=lambda kv: kv[1]["sum_r"], reverse=True):
  789|         print(f"    {cause:<16} count={a['count']:<3} sumR={a['sum_r']:+.3f}")
  790| 
  791|     # ── disp_strength sensitivity sweep ──────────────────────────────────────
  792|     if disp_sweep is not None:
  793|         print("\n  --- disp_strength SENSITIVITY SWEEP (gate-admission; CRT SL/TP/R held fixed) ---")
  794|         print(f"  {'disp>':>6}{'trades':>8}{'new':>5}{'sumR_new':>10}{'R/added':>9}"
  795|               f"{'unk_rej':>9}{'PF':>7}{'ret%':>8}{'maxDD%':>8}{'avgR':>7}")
  796|         for r in disp_sweep["rows"]:
  797|             print(f"  {r['disp_thresh']:>6.2f}{r['trades']:>8}{r['new_admitted']:>5}"
  798|                   f"{r['sum_r_new']:>+10.3f}{r['r_per_added']:>+9.3f}{r['unknown_rejects']:>9}"
  799|                   f"{(r['pf'] if r['pf'] is not None else 0):>7.3f}{r['return_pct']:>8.3f}"
  800|                   f"{r['max_dd_pct']:>8.3f}{r['avg_r']:>7.3f}")
  801|         print("  NOTE: gate-admission scope (CRT levels reused); disp is the REJECTING feature - flat "
  802|               "R/added across X => acting as a gate, not a predictive signal. N=13, directional.")
  803| 
  804|     # ── full-backtest disp sweep (CRT intent -> TP1 mult -> exits rebuilt) ────
  805|     if disp_sweep_full is not None:
  806|         print("\n  --- FULL-BACKTEST disp_strength SWEEP (CRT intent->TP1->exits rebuilt per X) ---")
  807|         print(f"  {'disp>':>6} | BACKTEST: {'tr':>3}{'PF':>7}{'ret%':>8}{'DD%':>7}{'avgR':>7}  exits"
  808|               f"   || LIVE: {'tr':>3}{'PF':>7}{'ret%':>8}{'DD%':>7}")
  809|         for r in disp_sweep_full["rows"]:
  810|             b, l = r["backtest"], r["live"]
  811|             bpf = b["pf"] if b["pf"] is not None else 0.0
  812|             lpf = l["pf"] if l["pf"] is not None else 0.0
  813|             print(f"  {r['disp_thresh']:>6.2f} | {b['trades']:>13}{bpf:>7.3f}{b['total_return_pct']:>8.3f}"
  814|                   f"{b['max_dd_pct']:>7.3f}{b['avg_r']:>7.3f}  {b['exit_dist']}"
  815|                   f"   || {l['trades']:>9}{lpf:>7.3f}{l['return_pct']:>8.3f}{l['max_dd_pct']:>7.3f}")
  816|         print("  Self-consistency: X=1.5 BACKTEST should be 35/+20.59/PF2.54; LIVE should be 12/+4.87/PF3.35.")
  817|     print(f"  wrote {out / (instrument.lower() + '.json')}")
  818|     return 0 if trust_ok else 2

### scripts.research.live_path_replay:_run_backtest  (scripts/research/live_path_replay.py:84-97)
   84| def _run_backtest(instrument: str, csv: str, out_dir: Path):
   85|     base = load_prod_config_from_registry(PROD_VERSION, instrument)
   86|     crt = ConfigBuilder.from_existing(instrument, base)
   87|     cfg = BacktestConfig.from_prod_config(instrument=instrument, crt_config=crt, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   88|     loader = CandleLoader(csv, instrument)
   89|     runner = BacktestRunner(cfg, csv_path=csv)
   90|     m = runner.run(loader.stream(), loader.count(), str(out_dir))
   91|     trd = sorted(
   92|         glob.glob(str(out_dir / "**" / f"{instrument}*trades.csv"), recursive=True),
   93|         key=os.path.getmtime, reverse=True,
   94|     )
   95|     if not trd:
   96|         raise SystemExit(f"no trades.csv produced under {out_dir}")
   97|     return Path(trd[0]), m

### scripts.research.live_path_replay:_r_metrics  (scripts/research/live_path_replay.py:180-200)
  180| def _r_metrics(rr: list[float]) -> dict:
  181|     n = len(rr)
  182|     if n == 0:
  183|         return {"trades": 0, "win_rate": 0.0, "pf": 0.0, "avg_r": 0.0, "max_dd_r": 0.0}
  184|     wins = [x for x in rr if x > 0]
  185|     gross_win = sum(wins)
  186|     gross_loss = abs(sum(x for x in rr if x < 0))
  187|     pf = (gross_win / gross_loss) if gross_loss > 0 else float("inf")
  188|     # R-space max drawdown on the cumulative-R curve.
  189|     eq, peak, max_dd = 0.0, 0.0, 0.0
  190|     for x in rr:
  191|         eq += x
  192|         peak = max(peak, eq)
  193|         max_dd = max(max_dd, peak - eq)
  194|     return {
  195|         "trades": n,
  196|         "win_rate": round(len(wins) / n, 4),
  197|         "pf": round(pf, 4) if math.isfinite(pf) else None,
  198|         "avg_r": round(sum(rr) / n, 4),
  199|         "max_dd_r": round(max_dd, 4),
  200|     }

### scripts.research.live_path_replay:_dollar_metrics  (scripts/research/live_path_replay.py:203-215)
  203| def _dollar_metrics(equity: list[float], initial: float) -> dict:
  204|     if not equity:
  205|         return {"total_return_pct": 0.0, "max_dd_pct": 0.0, "final_balance": round(initial, 2)}
  206|     peak, max_dd_pct = equity[0], 0.0
  207|     for v in equity:
  208|         peak = max(peak, v)
  209|         if peak > 0:
  210|             max_dd_pct = max(max_dd_pct, (peak - v) / peak * 100.0)
  211|     return {
  212|         "total_return_pct": round((equity[-1] / initial - 1.0) * 100.0, 4),
  213|         "max_dd_pct": round(max_dd_pct, 4),
  214|         "final_balance": round(equity[-1], 2),
  215|     }

### scripts.research.live_path_replay:_size_dist  (scripts/research/live_path_replay.py:218-226)
  218| def _size_dist(sizes: list[float]) -> dict:
  219|     if not sizes:
  220|         return {"min": 0.0, "median": 0.0, "mean": 0.0, "max": 0.0}
  221|     return {
  222|         "min": round(min(sizes), 4),
  223|         "median": round(statistics.median(sizes), 4),
  224|         "mean": round(statistics.mean(sizes), 4),
  225|         "max": round(max(sizes), 4),
  226|     }

### scripts.research.live_path_replay:_replay  (scripts/research/live_path_replay.py:486-603)
  486| def _replay(rows, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance, *, control=False,
  487|             ultron_only=False):
  488|     """Run every backtest trade through the real plan()+evaluate() path, threading portfolio state.
  489| 
  490|     control=True → pass-through (Ultron disabled, planner filtering ignored): used by the trust gate
  491|     to confirm survivors == all backtest trades and PF == backtest PF.
  492|     """
  493|     gate = UltronRiskGate({**ultron_cfg, "disabled": True} if control else ultron_cfg)
  494|     gate.reset_kill_switch()  # clean run (state file already redirected under output dir)
  495|     wrapper = UltronRiskGateWrapper(gate, regime_factors=ultron_cfg.get("regime_factors"))
  496|     planner = ExecutionPlannerV1_2(planner_cfg)
  497|     risk_percent = float(planner_cfg["risk_percent"])
  498| 
  499|     balance = initial_balance
  500|     equity = []
  501|     survivor_rr, sizes, survivor_ts = [], [], []
  502|     rejects: dict[str, int] = {}
  503|     rr_by_reason: dict[str, list[float]] = {}   # reason -> realized pnl_rr_net (planner attribution)
  504|     unknown_rows: list[dict] = []               # UNKNOWN_INTENT trades for root-cause attribution
  505|     cur_day, trades_today, day_start_balance, day_loss = None, 0, balance, 0.0
  506| 
  507|     def bump(reason: str, rr: float):
  508|         rejects[reason] = rejects.get(reason, 0) + 1
  509|         rr_by_reason.setdefault(reason, []).append(rr)
  510| 
  511|     for row in rows:
  512|         day = str(row.get("opened_at", ""))[:10]
  513|         if day != cur_day:                       # daily reset (mirrors _daily_reset_tracker)
  514|             cur_day, trades_today, day_start_balance, day_loss = day, 0, balance, 0.0
  515| 
  516|         feats = _features_from_row(row)
  517|         direction = _direction(row)
  518|         engine_result = {
  519|             "decision": "execute",
  520|             "selected_direction": direction,  # canonical typed field (core/types.py); planner KeyErrors without it
  521|             "direction": direction,
  522|             "confidence": _f(row, "risk_score"),
  523|             "regime": regime,
  524|         }
  525|         context = {
  526|             "symbol": str(row.get("instrument", "UNKNOWN")),
  527|             "signal": direction,
  528|             "score": _f(row, "risk_score"),
  529|             "account_balance": balance,
  530|         }
  531| 
  532|         if ultron_only and not control:
  533|             # Rail-bridge arm (2026-09-25): the CRT rail's decision skips the Engine rail's planner
  534|             # gate (GateIntelligence is part of the Engine decider, S3/S4) and meets only the shared
  535|             # risk stage (S6). Planned RR = the trade's own geometry measured from the FILL.
  536|             plan = {"decision": "execute", "execution_id": row.get("trade_id", "X"),
  537|                     "trade_intent": "CRT", "direction": direction,
  538|                     "entry_price": _f(row, "entry_fill"), "symbol": context["symbol"]}
  539|         elif not control:
  540|             plan = planner.plan(engine_result, feats, context)
  541|             if plan.get("decision") != "execute":
  542|                 bump("planner_" + str(plan.get("decision")), _f(row, "pnl_rr_net"))
  543|                 if plan.get("decision") == "reject_unknown_intent":
  544|                     unknown_rows.append({"ts": str(row.get("opened_at", "")),
  545|                                          "rr": _f(row, "pnl_rr_net"),
  546|                                          "feats": feats, "direction": direction})
  547|                 continue
  548|         else:
  549|             plan = {"decision": "execute", "execution_id": row.get("trade_id", "X"),
  550|                     "trade_intent": "UNKNOWN", "direction": direction,
  551|                     "entry_price": _f(row, "entry_fill"), "symbol": context["symbol"]}
  552| 
  553|         entry = _f(row, "entry_fill")
  554|         sl = _f(row, "sl")
  555|         risk_dist = abs(entry - sl)
  556|         plan["entry_price"] = entry
  557|         plan["stop_loss"] = sl
  558|         plan["take_profit_1"] = _f(row, "tp1")
  559|         plan["take_profit_2"] = _f(row, "tp2")
  560|         if ultron_only and not control:
  561|             plan["rr_ratio"] = abs(_f(row, "tp2") - entry) / risk_dist if risk_dist > 0 else 0.0
  562|         else:
  563|             plan["rr_ratio"] = _planned_rr(plan.get("trade_intent"), crt_cfg, planner_cfg)  # mirrors live hook :799
  564|         plan["risk_percent"] = risk_percent
  565|         plan["symbol"] = context["symbol"]
  566|         plan["position_size_hint"] = (
  567|             (balance * risk_percent / 100.0) / risk_dist if risk_dist > 0 else None
  568|         )
  569| 
  570|         portfolio_state = {
  571|             "account_balance": balance,
  572|             "total_open_risk_pct": 0.0,           # backtest is sequential → flat at each entry
  573|             "trades_today": trades_today,
  574|             "daily_loss_pct": day_loss,
  575|             "open_positions": 0,
  576|             "positions": {},
  577|         }
  578|         res = wrapper.evaluate(plan, portfolio_state, regime=regime)
  579|         if res.get("decision") != "approve":
  580|             bump("ultron_" + str(res.get("risk_reason")), _f(row, "pnl_rr_net"))
  581|             continue
  582| 
  583|         # survivor — reuse the recorded (exact) R outcome; size via Ultron.
  584|         rr = _f(row, "pnl_rr_net")
  585|         allowed = float(res.get("allowed_risk_pct", risk_percent))
  586|         risk_usd = balance * (allowed / 100.0)
  587|         pnl = rr * risk_usd
  588|         balance += pnl
  589|         trades_today += 1
  590|         if pnl < 0 and day_start_balance > 0:
  591|             day_loss += (-pnl / day_start_balance) * 100.0
  592|         survivor_rr.append(rr)
  593|         rr_by_reason.setdefault("accepted", []).append(rr)
  594|         sizes.append(float(res.get("final_position_size", 0.0)))
  595|         survivor_ts.append(str(row.get("opened_at", "")))
  596|         equity.append(balance)
  597| 
  598|     gate.reset_kill_switch()
  599|     out = {**_r_metrics(survivor_rr), **_dollar_metrics(equity, initial_balance),
  600|            "position_size_dist": _size_dist(sizes), "rejects": rejects,
  601|            "rr_by_reason": rr_by_reason, "unknown_rows": unknown_rows,
  602|            "survivor_ts": survivor_ts}
  603|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.production_config:get_full_config_dict  src/config_layer/production_config.py:533  `def get_full_config_dict(version: Optional[str] = None) -> dict:`  - Return the entire production registry JSON for the given version.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- scripts.research.live_path_replay:_attribution  scripts/research/live_path_replay.py:274  `def _attribution(rr_by_reason: dict) -> dict:`  - Build the per-bucket attribution + opportunity-cost ranking from raw reason→rr lists.
- scripts.research.live_path_replay:_unknown_attribution  scripts/research/live_path_replay.py:356  `def _unknown_attribution(unknown_rows: list) -> dict:`
- scripts.research.live_path_replay:_disp_sweep  scripts/research/live_path_replay.py:390  `def _disp_sweep(rows, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance,`  - Per disp threshold X, monkeypatch the gate's intent classifier and re-run the full live replay.
- scripts.research.live_path_replay:_disp_sweep_full  scripts/research/live_path_replay.py:441  `def _disp_sweep_full(instrument, csv, out, planner_cfg, ultron_cfg, crt_cfg, regime, initial_balance,`  - Per X: monkeypatch BOTH intent classifiers to breakout disp>X, re-run a FRESH backtest (rebuilds
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.config_builder:ConfigBuilder.from_existing  src/config_layer/config_builder.py:129  `def from_existing(`  - Build a config starting from the router base, then layering in all
- core.ultron_risk_gate:UltronRiskGate.__init__  src/core/ultron_risk_gate.py:128  `def __init__(`  - Parameters
TRIVIAL (omitted, <= 4 lines): _load_trades, _f

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10], ?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0493 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0493 (tier D) - root scripts.research.model_shadow_protocol:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> diagnose -> _stats -> _rr -> _stats_to_edge_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.model_shadow_protocol:main  (scripts/research/model_shadow_protocol.py:137-211)
  137| def main(argv=None) -> int:
  138|     ap = argparse.ArgumentParser(
  139|         description="Generalized model-slot shadow A/B (off-config vs on-config). "
  140|                      "NEVER writes an enable flag — prints the ΔG001 decision and exits."
  141|     )
  142|     ap.add_argument("--label", required=True,
  143|                      help="name of the slot under test, e.g. bitnet_gate (report/print only)")
  144|     ap.add_argument("--off-config", required=True)
  145|     ap.add_argument("--on-config", required=True)
  146|     ap.add_argument("--instruments", nargs="+", required=True)
  147|     ap.add_argument("--months", type=float, default=None,
  148|                      help="optional observation window (months) for the trades_per_month "
  149|                           "G001 criterion; omitted = that criterion SKIPs (no guess)")
  150|     ap.add_argument("--out", default=None,
  151|                      help="default: results/model_shadow/<label>_shadow_diagnostic.json")
  152|     args = ap.parse_args(argv)
  153| 
  154|     out_path = Path(args.out) if args.out else Path(f"results/model_shadow/{args.label}_shadow_diagnostic.json")
  155| 
  156|     results = []
  157|     pooled_off: list[SpineEntry] = []
  158|     pooled_on: list[SpineEntry] = []
  159|     for inst in args.instruments:
  160|         print(f"[RUN] {args.label} | {inst}: OFF vs ON ...", flush=True)
  161|         r = diagnose(args.off_config, args.on_config, inst)
  162|         results.append(r)
  163|         print(
  164|             f"  {inst}: n_off={r['n_off']} n_on={r['n_on']} removed={r['n_removed']} "
  165|             f"added={r['n_added']} | E_off={r['off_book']['expectancy_rr']} "
  166|             f"E_on={r['on_book']['expectancy_rr']} delta={r['book_delta_expectancy']} "
  167|             f"| {r['verdict']}", flush=True,
  168|         )
  169|         pooled_off.extend(ProductionSpineSource(config_path=args.off_config).entries(inst).values())
  170|         pooled_on.extend(ProductionSpineSource(config_path=args.on_config).entries(inst).values())
  171| 
  172|     s_pool_off, s_pool_on = _stats(pooled_off), _stats(pooled_on)
  173|     pool_delta = None
  174|     if s_pool_off["expectancy_rr"] is not None and s_pool_on["expectancy_rr"] is not None:
  175|         pool_delta = round(s_pool_on["expectancy_rr"] - s_pool_off["expectancy_rr"], 4)
  176| 
  177|     off_edge = _stats_to_edge_report(f"{args.label}_off", s_pool_off)
  178|     on_edge = _stats_to_edge_report(f"{args.label}_on", s_pool_on)
  179|     goal_reports = {
  180|         "off": goal_report_for_edge(off_edge, args.months) if off_edge else None,
  181|         "on":  goal_report_for_edge(on_edge, args.months) if on_edge else None,
  182|     }
  183| 
  184|     report = {
  185|         "kind": "model_shadow_protocol",
  186|         "label": args.label,
  187|         "off_config": args.off_config, "on_config": args.on_config,
  188|         "scope": "research-authority-only (CLAUDE.md sec6.5) — this script NEVER writes an "
  189|                  "enable flag to any production config; enabling a slot is a separate, "
  190|                  "human governance act",
  191|         "note": "Entry sets are NOT nested: an on-path reject resets the CRT state machine, "
  192|                 "so ON is a divergent trajectory (removed != added). Compare at BOOK level.",
  193|         "per_instrument": results,
  194|         "pooled": {"off_book": s_pool_off, "on_book": s_pool_on, "book_delta_expectancy": pool_delta},
  195|         "goal_report": goal_reports,
  196|     }
  197|     out_path.parent.mkdir(parents=True, exist_ok=True)
  198|     out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
  199| 
  200|     print(f"\n===== POOLED ({args.label}) =====")
  201|     print(f"  E_off={s_pool_off['expectancy_rr']}  E_on={s_pool_on['expectancy_rr']}  delta={pool_delta}")
  202|     if goal_reports["off"] is not None:
  203|         print(f"  G001 gap OFF: {goal_reports['off']['decision']}  "
  204|               f"failed={[c['name'] for c in goal_reports['off']['criteria'] if c['status']=='FAIL']}")
  205|     if goal_reports["on"] is not None:
  206|         print(f"  G001 gap ON:  {goal_reports['on']['decision']}  "
  207|               f"failed={[c['name'] for c in goal_reports['on']['criteria'] if c['status']=='FAIL']}")
  208|     print(f"\n[OK] wrote {out_path}")
  209|     print("[SCOPE] No enable flag written. Enabling this slot on ACTIVE requires separate, "
  210|           "human-approved promotion.")
  211|     return 0

### scripts.research.model_shadow_protocol:diagnose  (scripts/research/model_shadow_protocol.py:92-134)
   92| def diagnose(off_config: str, on_config: str, instrument: str) -> dict:
   93|     off_src = ProductionSpineSource(config_path=off_config)
   94|     on_src = ProductionSpineSource(config_path=on_config)
   95| 
   96|     off = off_src.entries(instrument)
   97|     on = on_src.entries(instrument)
   98| 
   99|     off_keys, on_keys = set(off), set(on)
  100|     removed_keys = off_keys - on_keys
  101|     added_keys = on_keys - off_keys
  102| 
  103|     off_book = [off[k] for k in sorted(off_keys)]
  104|     on_book = [on[k] for k in sorted(on_keys)]
  105|     removed = [off[k] for k in sorted(removed_keys)]
  106|     added = [on[k] for k in sorted(added_keys)]
  107| 
  108|     s_off, s_on = _stats(off_book), _stats(on_book)
  109|     s_removed, s_added = _stats(removed), _stats(added)
  110| 
  111|     book_delta = None
  112|     if s_off["expectancy_rr"] is not None and s_on["expectancy_rr"] is not None:
  113|         book_delta = round(s_on["expectancy_rr"] - s_off["expectancy_rr"], 4)
  114| 
  115|     if not removed_keys and not added_keys:
  116|         verdict = "INERT"
  117|     elif book_delta is None:
  118|         verdict = "UNDETERMINED"
  119|     elif book_delta > 1e-9:
  120|         verdict = "HELPFUL"
  121|     elif book_delta < -1e-9:
  122|         verdict = "HARMFUL"
  123|     else:
  124|         verdict = "NEUTRAL"
  125| 
  126|     return {
  127|         "instrument": instrument,
  128|         "n_off": len(off), "n_on": len(on),
  129|         "n_removed": len(removed_keys), "n_added": len(added_keys),
  130|         "off_book": s_off, "on_book": s_on,
  131|         "removed": s_removed, "added": s_added,
  132|         "book_delta_expectancy": book_delta,
  133|         "verdict": verdict,
  134|     }

### scripts.research.model_shadow_protocol:_stats  (scripts/research/model_shadow_protocol.py:56-72)
   56| def _stats(entries: list[SpineEntry]) -> dict:
   57|     n = len(entries)
   58|     if n == 0:
   59|         return {"n": 0, "expectancy_rr": None, "win_rate": None, "profit_factor": None}
   60|     rrs = [_rr(e) for e in entries]
   61|     wins = [r for r in rrs if r > 0]
   62|     losses = [r for r in rrs if r < 0]
   63|     gross_win = sum(wins)
   64|     gross_loss = abs(sum(losses))
   65|     pf = (gross_win / gross_loss) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
   66|     return {
   67|         "n": n,
   68|         "expectancy_rr": round(sum(rrs) / n, 4),
   69|         "win_rate": round(len(wins) / n, 4),
   70|         "profit_factor": (round(pf, 4) if pf != float("inf") else "inf"),
   71|         "sum_rr": round(sum(rrs), 4),
   72|     }

### scripts.research.model_shadow_protocol:_stats_to_edge_report  (scripts/research/model_shadow_protocol.py:75-89)
   75| def _stats_to_edge_report(label: str, stats: dict) -> EdgeReport | None:
   76|     """Best-effort EdgeReport shim so this diagnostic's book stats can reuse
   77|     goal_report_for_edge — this diagnostic only measures n/win_rate/expectancy_rr,
   78|     so every other EdgeReport field is an unused 0.0 placeholder (goal_alignment
   79|     only reads win_rate/expectancy_rr/n)."""
   80|     if stats["n"] == 0 or stats["win_rate"] is None:
   81|         return None
   82|     return EdgeReport(
   83|         hypothesis=label, instruments=[], n=stats["n"], wins=0, losses=0,
   84|         win_rate=stats["win_rate"],
   85|         profit_factor=(stats["profit_factor"] if isinstance(stats["profit_factor"], (int, float)) else 0.0),
   86|         expectancy_rr=stats["expectancy_rr"],
   87|         mfe_p50=0.0, mfe_p90=0.0, mae_p50=0.0, mae_p90=0.0,
   88|         median_time_to_failure=0.0, continuation_prob=0.0, max_drawdown_rr=0.0,
   89|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.adapters.spine_signal_source:ProductionSpineSource.__init__  src/research/adapters/spine_signal_source.py:109  `def __init__(self, config_path: str | None = None, *,`
- research.goal_alignment:goal_report_for_edge  src/research/goal_alignment.py:80  `def goal_report_for_edge(`  - The G001 gap block for one EdgeReport — same shape as the backtest side's
TRIVIAL (omitted, <= 4 lines): _rr

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.entries[4], research.contracts.EdgeReport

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


============================== PACKET D-0497 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0497 (tier D) - root scripts.research.opportunity_scanner:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> _load_csv -> _simulate
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-022: opportunities.jsonl is a DETECTION STREAM, not a trade ledger (its outcome/rr are internally inconsistent)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.opportunity_scanner:main  (scripts/research/opportunity_scanner.py:296-352)
  296| def main(argv=None) -> int:
  297|     ap = argparse.ArgumentParser(description=__doc__)
  298|     ap.add_argument("--csv", required=True, type=Path,
  299|                     help="Path to M15 OHLCV CSV (lowercased headers)")
  300|     ap.add_argument("--instrument", required=True,
  301|                     help="Instrument label embedded in records and filename")
  302|     ap.add_argument("--tp-atr-mult", type=float, default=2.0)
  303|     ap.add_argument("--sl-atr-mult", type=float, default=1.0)
  304|     ap.add_argument("--max-forward-candles", type=int, default=40)
  305|     ap.add_argument("--warmup-candles", type=int, default=30)
  306|     ap.add_argument("--output-dir", type=Path, default=Path("logs"))
  307|     ap.add_argument("--trail-mult", type=float, default=0.5,
  308|                     help="Trailing stop distance as multiple of risk_distance "
  309|                          "(default=0.5; 0.5R trail populates Gaussian classes 1+2)")
  310|     ap.add_argument("--run-id", default=None,
  311|                     help="Run identifier for output scoping (UTC YYYYMMDD_HHMMSS if omitted). "
  312|                          "Child of --trace-id. "
  313|                          "Output: {output-dir}/{instrument}/{run-id}/opportunities.jsonl")
  314|     ap.add_argument("--trace-id", required=True,
  315|                     help="Campaign TraceID (TR-*). Fail-closed; not a run_id.")
  316|     ap.add_argument("--analysis-id", required=True,
  317|                     help="Unique analysis id on the opportunity layer (AN-*). "
  318|                          "Fail-closed; not a run_id and not a campaign trace_id. "
  319|                          "Stamped on run_header and every opportunity row. "
  320|                          "Nesting: trace_id (campaign) → analysis_id (analysis) → run_id (pass).")
  321|     args = ap.parse_args(argv)
  322| 
  323|     logging.basicConfig(
  324|         level=logging.INFO,
  325|         format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
  326|     )
  327|     from datetime import datetime, timezone
  328|     run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
  329|     out_path = scan(
  330|         args.csv, args.instrument,
  331|         tp_atr_mult=args.tp_atr_mult,
  332|         sl_atr_mult=args.sl_atr_mult,
  333|         max_forward_candles=args.max_forward_candles,
  334|         warmup_candles=args.warmup_candles,
  335|         output_dir=args.output_dir,
  336|         trail_mult=args.trail_mult,
  337|         run_id=run_id,
  338|         trace_id=args.trace_id,
  339|         analysis_id=args.analysis_id,
  340|     )
  341|     print(f"OUTPUT:run_id:{run_id}")
  342|     print(f"OUTPUT:trace_id:{args.trace_id}")
  343|     print(f"OUTPUT:analysis_id:{args.analysis_id}")
  344|     print(f"OUTPUT:opportunities:{out_path.resolve()}")
  345|     try:
  346|         from utils.run_id_last_ran import get_run_last_ran
  347|         _lr = get_run_last_ran(run_id) or {}
  348|         if _lr.get("last_ran_at"):
  349|             print(f"OUTPUT:last_ran_at:{_lr['last_ran_at']}")
  350|     except Exception:
  351|         pass
  352|     return 0

### scripts.research.opportunity_scanner:scan  (scripts/research/opportunity_scanner.py:159-293)
  159| def scan(csv_path: Path, instrument: str, *, tp_atr_mult: float = 2.0,
  160|          sl_atr_mult: float = 1.0, max_forward_candles: int = 40,
  161|          warmup_candles: int = 30, output_dir: Path = Path("logs"),
  162|          trail_mult: float = 0.5, run_id: str = "",
  163|          trace_id: str = "", analysis_id: str = "") -> Path:
  164|     """Scan csv_path and write opportunities JSONL.
  165| 
  166|     Output is run-scoped: {output_dir}/{instrument}/{run_id}/opportunities.jsonl
  167|     The first line of the JSONL is a run_header record for downstream inheritance.
  168|     run_id defaults to UTC YYYYMMDD_HHMMSS if not provided.
  169|     trace_id is required (campaign TR-*, fail-closed). It is not a run_id.
  170|     analysis_id is required (unique analysis on the opportunity layer, AN-*, fail-closed).
  171|     """
  172|     from datetime import datetime, timezone
  173|     now = datetime.now(timezone.utc)
  174|     _run_id = run_id or now.strftime("%Y%m%d_%H%M%S")
  175|     _trace_id = (trace_id or "").strip()
  176|     if not _trace_id:
  177|         raise SystemExit("trace_id is required (fail-closed; campaign TraceID, not run_id)")
  178|     _analysis_id = (analysis_id or "").strip()
  179|     if not _analysis_id:
  180|         raise SystemExit(
  181|             "analysis_id is required (fail-closed; unique analysis id on the opportunity layer, "
  182|             "AN-*; not a run_id and not a campaign trace_id)"
  183|         )
  184| 
  185|     if instrument.upper() == "XAUUSD":
  186|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
  187|         csv_path = Path(guard_xauusd_csv_path(csv_path, instrument))
  188| 
  189|     df = _load_csv(csv_path)
  190|     pipeline = FeaturePipeline(df)
  191|     enriched_df, _ = pipeline.run()
  192| 
  193|     if "atr_14_raw" not in enriched_df.columns:
  194|         raise RuntimeError(
  195|             "FeaturePipeline did not produce atr_14_raw; SL/TP cannot be sized."
  196|         )
  197| 
  198|     run_dir = output_dir / instrument / _run_id
  199|     run_dir.mkdir(parents=True, exist_ok=True)
  200|     out_path = run_dir / "opportunities.jsonl"
  201|     counts = {"long": 0, "short": 0, "TP_HIT": 0, "SL_HIT": 0, "TIMEOUT": 0}
  202| 
  203|     n = len(enriched_df)
  204|     start = max(int(warmup_candles), 0)
  205| 
  206|     with out_path.open("w", encoding="utf-8") as fout:
  207|         # First line: run_header — inherited by phase5 and compress_logs
  208|         run_header = {
  209|             "type":        "run_header",
  210|             "run_id":      _run_id,
  211|             "trace_id":    _trace_id,
  212|             "analysis_id": _analysis_id,
  213|             "instrument":  instrument,
  214|             "csv_path":    str(csv_path),
  215|             "started_at":  now.strftime("%Y-%m-%dT%H:%M:%SZ"),
  216|         }
  217|         fout.write(json.dumps(run_header) + "\n")
  218|         for idx in range(start, n - 1):
  219|             row = enriched_df.iloc[idx]
  220|             atr_raw = float(row.get("atr_14_raw", 0.0) or 0.0)
  221|             if atr_raw <= 0 or pd.isna(atr_raw):
  222|                 continue
  223|             entry = float(row["close"])
  224|             risk_distance = sl_atr_mult * atr_raw
  225|             reward_distance = tp_atr_mult * atr_raw
  226|             ts = str(row["timestamp"])
  227| 
  228|             forward_end = min(idx + 1 + int(max_forward_candles), n)
  229|             forward_bars = enriched_df.iloc[idx + 1:forward_end]
  230|             if forward_bars.empty:
  231|                 continue
  232| 
  233|             features = {col: float(row[col]) for col in CANONICAL_FEATURES}
  234| 
  235|             directions = (
  236|                 ("long", entry - risk_distance, entry + reward_distance),
  237|                 ("short", entry + risk_distance, entry - reward_distance),
  238|             )
  239|             for direction, sl, tp in directions:
  240|                 result = _simulate(direction, entry, sl, tp, forward_bars, risk_distance,
  241|                                    trail_mult=trail_mult)
  242|                 record = {
  243|                     "timestamp": ts,
  244|                     "instrument": instrument,
  245|                     "trace_id": _trace_id,
  246|                     "analysis_id": _analysis_id,
  247|                     "direction": direction,
  248|                     "entry": float(entry),
  249|                     "sl": float(sl),
  250|                     "tp": float(tp),
  251|                     "outcome": result["outcome"],
  252|                     "rr_achieved": result["rr_achieved"],
  253|                     "duration_candles": result["duration_candles"],
  254|                     "mfe": result["mfe"],
  255|                     "mae": result["mae"],
  256|                     "features": features,
  257|                 }
  258|                 fout.write(json.dumps(record) + "\n")
  259|                 counts[direction] += 1
  260|                 counts[result["outcome"]] += 1
  261| 
  262|     finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
  263|     # Trailer: last-ran / finish time for this run_id (header already has started_at).
  264|     with out_path.open("a", encoding="utf-8") as fout:
  265|         fout.write(json.dumps({
  266|             "type": "run_footer",
  267|             "run_id": _run_id,
  268|             "trace_id": _trace_id,
  269|             "analysis_id": _analysis_id,
  270|             "instrument": instrument,
  271|             "started_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
  272|             "finished_at": finished_at,
  273|             "last_ran_at": finished_at,
  274|         }) + "\n")
  275|     try:
  276|         from utils.run_id_last_ran import record_run_last_ran
  277|         record_run_last_ran(
  278|             _run_id,
  279|             when=finished_at,
  280|             source="opportunity_scanner",
  281|             instrument=instrument,
  282|             artifact_path=str(out_path),
  283|             started_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
  284|         )
  285|     except Exception:  # noqa: BLE001 — index is fail-open
  286|         pass
  287| 
  288|     logger.info(
  289|         "OpportunityScanner: wrote %s | run_id=%s | trace_id=%s | analysis_id=%s | last_ran_at=%s | long=%d short=%d | TP_HIT=%d SL_HIT=%d TIMEOUT=%d",
  290|         out_path, _run_id, _trace_id, _analysis_id, finished_at, counts["long"], counts["short"],
  291|         counts["TP_HIT"], counts["SL_HIT"], counts["TIMEOUT"],
  292|     )
  293|     return out_path

### scripts.research.opportunity_scanner:_load_csv  (scripts/research/opportunity_scanner.py:48-57)
   48| def _load_csv(csv_path: Path) -> pd.DataFrame:
   49|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   50|     df = _corpus_load(csv_path, sequence_check=False).frame()
   51|     df.columns = [c.strip().lower() for c in df.columns]
   52|     if "timestamp" not in df.columns:
   53|         if "date" in df.columns and "time" in df.columns:
   54|             df["timestamp"] = df["date"].astype(str) + " " + df["time"].astype(str)
   55|         elif "date" in df.columns:
   56|             df["timestamp"] = df["date"]
   57|     return df

### scripts.research.opportunity_scanner:_simulate  (scripts/research/opportunity_scanner.py:60-156)
   60| def _simulate(direction: str, entry: float, sl: float, tp: float,
   61|               forward_bars: pd.DataFrame, risk_distance: float,
   62|               trail_mult: float = 0.5) -> dict:
   63|     """Forward-walk with a trailing stop (trail = trail_mult × risk_distance).
   64| 
   65|     Trail activates once price moves trail_mult×risk_distance favorably,
   66|     then follows the peak at trail_dist behind.  This populates all 4
   67|     Gaussian classes in rr_achieved:
   68|       class 0 (rr < 0)      — trail/SL hit before trail activation
   69|       class 1 (0 <= rr < 1) — trail triggered after partial favorable run
   70|       class 2 (1 <= rr < 2) — trail triggered after deeper favorable run
   71|       class 3 (rr >= 2)     — TP hit
   72| 
   73|     Conservative tie-break: if a single bar touches both TP and trail,
   74|     trail (SL) wins — matches existing backtest convention.
   75|     """
   76|     trail_dist = trail_mult * risk_distance
   77|     trail_stop = sl    # starts at original SL price
   78|     peak = entry       # most favorable price seen
   79|     mfe = 0.0
   80|     mae = 0.0
   81|     duration = 0
   82| 
   83|     for i, bar in enumerate(forward_bars.itertuples(index=False)):
   84|         high = float(bar.high)
   85|         low  = float(bar.low)
   86| 
   87|         if direction == "long":
   88|             peak = max(peak, high)
   89|             if peak >= entry + trail_dist:          # trail activated
   90|                 trail_stop = max(trail_stop, peak - trail_dist)
   91|             unrealized_hi = high - entry
   92|             unrealized_lo = low  - entry
   93|             sl_hit = low  <= trail_stop
   94|             tp_hit = high >= tp
   95|         else:                                        # short
   96|             peak = min(peak, low)
   97|             if peak <= entry - trail_dist:          # trail activated
   98|                 trail_stop = min(trail_stop, peak + trail_dist)
   99|             unrealized_hi = entry - low
  100|             unrealized_lo = entry - high
  101|             sl_hit = high >= trail_stop
  102|             tp_hit = low  <= tp
  103| 
  104|         if unrealized_hi > mfe:
  105|             mfe = unrealized_hi
  106|         if unrealized_lo < mae:
  107|             mae = unrealized_lo
  108|         duration = i + 1
  109| 
  110|         if sl_hit:
  111|             # If trail_stop has moved past TP, price must have crossed TP first
  112|             # before coming back to hit the trail — honour TP.
  113|             if (direction == "long"  and trail_stop >= tp) or \
  114|                (direction == "short" and trail_stop <= tp):
  115|                 rr = (tp - entry) / risk_distance if direction == "long" \
  116|                      else (entry - tp) / risk_distance
  117|                 return {
  118|                     "outcome": "TP_HIT",
  119|                     "rr_achieved": float(round(rr, 4)),
  120|                     "duration_candles": duration,
  121|                     "mfe": float(round(mfe, 6)),
  122|                     "mae": float(round(mae, 6)),
  123|                 }
  124|             rr = (trail_stop - entry) / risk_distance if direction == "long" \
  125|                  else (entry - trail_stop) / risk_distance
  126|             return {
  127|                 "outcome": "SL_HIT",
  128|                 "rr_achieved": float(round(rr, 4)),
  129|                 "duration_candles": duration,
  130|                 "mfe": float(round(mfe, 6)),
  131|                 "mae": float(round(mae, 6)),
  132|             }
  133|         if tp_hit:
  134|             rr = (tp - entry) / risk_distance if direction == "long" \
  135|                  else (entry - tp) / risk_distance
  136|             return {
  137|                 "outcome": "TP_HIT",
  138|                 "rr_achieved": float(round(rr, 4)),
  139|                 "duration_candles": duration,
  140|                 "mfe": float(round(mfe, 6)),
  141|                 "mae": float(round(mae, 6)),
  142|             }
  143| 
  144|     if len(forward_bars) == 0:
  145|         unrealized = 0.0
  146|     else:
  147|         last_close = float(forward_bars.iloc[-1]["close"])
  148|         unrealized = (last_close - entry) if direction == "long" else (entry - last_close)
  149|     rr = unrealized / risk_distance if risk_distance > 0 else 0.0
  150|     return {
  151|         "outcome": "TIMEOUT",
  152|         "rr_achieved": float(round(rr, 4)),
  153|         "duration_candles": duration,
  154|         "mfe": float(round(mfe, 6)),
  155|         "mae": float(round(mae, 6)),
  156|     }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.run_id_last_ran:get_run_last_ran  src/utils/run_id_last_ran.py:81  `def get_run_last_ran(run_id: str) -> Optional[dict[str, Any]]:`  - Return the saved last-ran record for run_id, or None.
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- utils.run_id_last_ran:record_run_last_ran  src/utils/run_id_last_ran.py:30  `def record_run_last_ran(`  - Upsert last_ran_at for run_id. Returns the updated record, or None on failure.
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

