
============================== PACKET C-0097#1/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0097#1/3 (tier C) - root agent.modes.findings_mode:_findings_synthesize
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.groq_client] (authority: src/agent/groq_client.py module docstring; CLAUDE.md 4 (.env never read by assistants - runtime reads are the client's own job))
  - Agent-tier Groq client for post-run reasoning (findings synthesizer); distinct from config_layer.llm_inference_client.llm_chat (BitNet-local, hot-path).
  - stdlib urllib only; circuit-breaker on consecutive failures; empty-string fallback so callers degrade gracefully; JSONL request log at logs/agent_llm_requests.jsonl, REDACTED.
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
  [agent.findings_synthesizer] (authority: src/agent/findings_synthesizer.py module docstring; src/agent/modes/findings_mode.py docstring)
  - Pulls run record + log tails + a relevant source slice, sends a REDACTED prompt to GroqClient, appends a structured finding to logs/agent_findings.jsonl. Invoked on demand by findings.synthesize only (no background poller).
  - findings.synthesize is write=True (appends a line) and inherits the Executor confirm-gate; findings.list_recent / explain are read-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): core_command_specs -> _source_slice [i] -> _build_prompt [i] -> GroqClient.__init__ [i] -> _load_cfg -> _hash16 [i] -> _parse_json_object [i] -> GroqClient.chat [i]
- Called from: agent.findings_synthesizer:_resolve_script_path, agent.findings_synthesizer:synthesize_finding, control_plane.dashboard_api:TradingDashboardAPI.explain_model_payload, control_plane.jobs:JobManager.__init__, control_plane.registry:command_categories

CODE (only these functions are under review; STUBS are context only)
### control_plane.registry:core_command_specs  (src/control_plane/registry.py:206-1151)  [WINDOW 206-555 of a 946-line function: names defined above line 206 are out of view - list them under Need to see, do not guess]
  206| def core_command_specs() -> tuple[CommandSpec, ...]:
  207|     specs = (
  208|         CommandSpec(
  209|             id="data.prepare_data",
  210|             title="Prepare Data",
  211|             description="Convert and validate raw source files into normalized M15 outputs.",
  212|             category="Data Prep",
  213|             mode="python-file",
  214|             script="scripts/data/prepare_data.py",
  215|             args_schema=(
  216|                 ArgSpec("source", flag="--source", kind="choice", default="standard", choices=("histdata", "binance", "standard")),
  217|                 ArgSpec("files", flag="--files", kind="file-multi", default=[],
  218|                         file_glob="data/*",
  219|                         help="Source files to import (leave empty for auto-discover)"),
  220|                 ArgSpec("instrument", flag="--instrument", kind="choice",
  221|                         default="EURUSD", choices=_KNOWN_INSTRUMENTS,
  222|                         help="Target instrument symbol"),
  223|                 ArgSpec("output", flag="--output", kind="str", default="data"),
  224|                 ArgSpec("already_m15", flag="--already-m15", kind="bool", default=False),
  225|                 ArgSpec("validate_only", flag="--validate-only", kind="bool", default=False),
  226|             ),
  227|             artifacts=("data/*.csv",),
  228|         ),
  229|         CommandSpec(
  230|             id="data.unified_data_builder",
  231|             title="Unified Data Builder",
  232|             description="Build unified multi-instrument data outputs for CRT workflows.",
  233|             category="Data Prep",
  234|             mode="python-file",
  235|             script="scripts/data/unified_data_builder.py",
  236|             quickstart_notes=("Use for batch multi-instrument build when data arrives in mixed layouts.",),
  237|             args_schema=(
  238|                 ArgSpec("instruments", flag=None, kind="list", default=[],
  239|                         positional=True, positional_index=0,
  240|                         help="Instruments to build (empty = all configured). e.g. EURUSD GBPUSD"),
  241|                 ArgSpec("data_dir",      flag="--data-dir",      kind="str",  default="data",  help="Directory with raw M1 CSVs"),
  242|                 ArgSpec("output_dir",    flag="--output-dir",    kind="str",  default="data",  help="Directory to write M15 CSVs"),
  243|                 ArgSpec("validate_only", flag="--validate-only", kind="bool", default=False,   help="Validate existing M15 files only, no building"),
  244|                 ArgSpec("dry_run",       flag="--dry-run",       kind="bool", default=False,   help="Preview what would be built, no output"),
  245|             ),
  246|             artifacts=("data/*.csv", "results/**/*.json"),
  247|         ),
  248|         CommandSpec(
  249|             id="tuning.auto_tuner_multi",
  250|             title="Auto Tuner (Multi)",
  251|             description="Run multi-instrument tuner and emit checkpoint artifacts.",
  252|             category="Tuning",
  253|             mode="python-file",
  254|             script="scripts/training/auto_tuner_multi.py",
  255|             args_schema=(
  256|                 ArgSpec("csv", flag="--csv", kind="file", default=None, file_glob="data/*.csv", help="Single CSV file — overrides data_dir"),
  257|                 ArgSpec("instrument", flag="--instrument", kind="choice",
  258|                         default="EURUSD", choices=_KNOWN_INSTRUMENTS,
  259|                         help="Single instrument override (empty = all in data_dir)"),
  260|                 ArgSpec("data_dir", flag="--data-dir", kind="str", default="data", help="Directory containing per-instrument CSV files"),
  261|                 ArgSpec("instruments", flag="--instruments", kind="list", default=[], help="Comma-separated instrument list to tune (empty=all in data_dir)"),
  262|                 ArgSpec("output_dir", flag="--output-dir", kind="str", default="results/tuner", help="Directory for checkpoint and results output"),
  263|                 ArgSpec("n_iter", flag="--n-iter", kind="int", default=100, min_val=1, max_val=10000, help="Number of Bayesian search iterations (1–10000)"),
  264|                 ArgSpec("seed", flag="--seed", kind="int", default=42, min_val=0, max_val=2147483647, help="Random seed for reproducibility"),
  265|                 ArgSpec("workers", flag="--workers", kind="int", default=4, min_val=1, max_val=64, help="Parallel worker processes (1–64)"),
  266|                 ArgSpec("train_split", flag="--train-split", kind="float", default=1.0, min_val=0.1, max_val=1.0, help="Fraction of data used for training (0.1–1.0)"),
  267|                 ArgSpec("no_llm", flag="--no-llm", kind="bool", default=False, help="Disable LLM-assisted tuning hints"),
  268|             ),
  269|             artifacts=("results/tuner/**/*.json", "results/tuner/**/*.csv"),
  270|         ),
  271|         CommandSpec(
  272|             id="tuning.auto_tuner",
  273|             title="Auto Tuner",
  274|             description="Run single/multi instrument tuner for parameter optimization.",
  275|             category="Tuning",
  276|             mode="python-file",
  277|             script="scripts/training/auto_tuner.py",
  278|             args_schema=(
  279|                 ArgSpec("csv", flag="--csv", kind="file", default=None, file_glob="data/*.csv", help="Single CSV file"),
  280|                 ArgSpec("instrument", flag="--instrument", kind="choice",
  281|                         default="EURUSD", choices=_KNOWN_INSTRUMENTS,
  282|                         help="Single instrument override (empty = all in data_dir)"),
  283|                 ArgSpec("data_dir", flag="--data-dir", kind="str", default="data", help="Directory containing per-instrument CSV files"),
  284|                 ArgSpec("instruments", flag="--instruments", kind="list", default=[], help="Comma-separated instrument list (empty=all)"),
  285|                 ArgSpec("output_dir", flag="--output-dir", kind="str", default="results/tuner", help="Directory for checkpoint and results output"),
  286|                 ArgSpec("n_iter", flag="--n-iter", kind="int", default=100, min_val=1, max_val=10000, help="Number of Bayesian search iterations (1–10000)"),
  287|                 ArgSpec("seed", flag="--seed", kind="int", default=42, min_val=0, max_val=2147483647, help="Random seed for reproducibility"),
  288|                 ArgSpec("resume", flag="--resume", kind="file", default=None,
  289|                         file_glob="results/tuner/*.json",
  290|                         help="Resume from existing checkpoint JSON"),
  291|                 ArgSpec("multi", flag="--multi", kind="bool", default=False, help="Enable multi-instrument mode"),
  292|                 ArgSpec("verbose", flag="--verbose", kind="bool", default=False, help="Enable verbose logging"),
  293|             ),
  294|             artifacts=("results/tuner/**/*.json", "results/tuner/**/*.csv"),
  295|         ),
  296|         CommandSpec(
  297|             id="validation.config_validator",
  298|             title="Config Validator",
  299|             description="Validate production or candidate params with quality gates.",
  300|             category="Validation & Promotion",
  301|             mode="python-file",
  302|             script="src/config_layer/config_validator.py",
  303|             args_schema=(
  304|                 ArgSpec("subcommand", positional=True, positional_index=0, kind="choice", default="validate-prod", choices=("validate-prod", "validate-params")),
  305|                 ArgSpec("data_dir", flag="--data-dir", kind="str", default="data", applies_to=("validate-prod", "validate-params")),
  306|                 ArgSpec("version", flag="--version", kind="str", default=None, applies_to=("validate-prod",)),
  307|                 ArgSpec("output", flag="--output", kind="str",
  308|                         default="results/validation_report.json",
  309|                         applies_to=("validate-prod", "validate-params"),
  310|                         help="Output ValidationReport JSON path"),
  311|                 ArgSpec("params", flag="--params", kind="file", default=None,
  312|                         file_glob="configs/production/*.json",
  313|                         applies_to=("validate-params",),
  314|                         help="Config JSON to validate"),
  315|                 ArgSpec("config_id", flag="--config-id", kind="str", default="cli_validation", applies_to=("validate-params",)),
  316|             ),
  317|             artifacts=("results/validation/**/*.json", "results/validation/**/*.csv"),
  318|         ),
  319|         CommandSpec(
  320|             id="promotion.manager",
  321|             title="Promotion Manager",
  322|             description="List and promote validated configs into production registry.",
  323|             category="Validation & Promotion",
  324|             mode="python-file",
  325|             script="src/governance/promotion_manager.py",
  326|             args_schema=(
  327|                 ArgSpec("subcommand", positional=True, positional_index=0, kind="choice", default="list", choices=("list", "promote", "from-report")),
  328|                 ArgSpec("checkpoint", flag="--checkpoint", kind="file", default=None,
  329|                         file_glob="results/tuner/*.json",
  330|                         applies_to=("promote",),
  331|                         help="Tuner checkpoint JSON from auto_tuner_multi"),
  332|                 ArgSpec("version", flag="--version", kind="str", default=None,
  333|                         auto_default="date_version",
  334|                         applies_to=("promote", "from-report"),
  335|                         help="Version label — auto-filled as v5_auto_YYYY_MM"),
  336|                 ArgSpec("data_dir", flag="--data-dir", kind="str", default="data", applies_to=("promote",)),
  337|                 ArgSpec("instruments", flag="--instruments", kind="list", default=["EURUSD", "GBPUSD", "BTCUSDT", "XAUUSD"], applies_to=("promote",)),
  338|                 ArgSpec("notes", flag="--notes", kind="str", default="", applies_to=("promote", "from-report")),
  339|                 ArgSpec("no_llm", flag="--no-llm", kind="bool", default=False, applies_to=("promote",)),
  340|                 ArgSpec("report", flag="--report", kind="file", default=None,
  341|                         file_glob="results/**/*.json",
  342|                         applies_to=("from-report",),
  343|                         help="ValidationReport JSON from config_validator"),
  344|             ),
  345|             artifacts=("configs/production/*.json", "configs/promotion_log.jsonl", "results/validation/**/*.json"),
  346|         ),
  347|         CommandSpec(
  348|             id="governance.orchestrator",
  349|             title="Governance Orchestrator",
  350|             description="Run reflection → meta-governor → shadow gate → promotion loop.",
  351|             category="Validation & Promotion",
  352|             mode="python-file",
  353|             script="src/governance/orchestrator.py",
  354|             args_schema=(
  355|                 ArgSpec("compressed_summary", flag="--compressed-summary", kind="file", required=False,
  356|                         file_glob="logs/compressed_*.json",
  357|                         help="Pre-computed compressed summary JSON from compress_logs (mutually exclusive with --collector-log/--trades-csv)"),
  358|                 ArgSpec("collector_log", flag="--collector-log", kind="file", required=False,
  359|                         file_glob="logs/**/*.jsonl",
  360|                         help="Live collector JSONL log file (mutually exclusive with --compressed-summary)"),
  361|                 ArgSpec("trades_csv", flag="--trades-csv", kind="file", required=False,
  362|                         file_glob="results/**/*_trades.csv",
  363|                         help="Trades CSV from live runner or backtest (mutually exclusive with --compressed-summary)"),
  364|                 ArgSpec("baseline_pnl", flag="--baseline-pnl", kind="float", required=True, min_val=-10000000.0, max_val=10000000.0, help="Baseline PnL from same dataset for comparison"),
  365|                 ArgSpec("active_config", flag="--active-config", kind="file",
  366|                         default="configs/production/v2_multi_2026_04.json",
  367|                         file_glob="configs/production/*.json",
  368|                         help="Production config JSON to govern against"),
  369|                 ArgSpec("bitnet_bin", flag="--bitnet-bin", kind="str", default="./bitnet/bin/main", help="Path to BitNet binary"),
  370|                 ArgSpec("model_path", flag="--model-path", kind="str", default="./models/bitnet_b1_58_70b.gguf", help="Path to BitNet GGUF model file"),
  371|                 ArgSpec("audit_log", flag="--audit-log", kind="str", default="logs/governance_audit.jsonl", help="Path for governance audit log output"),
  372|                 ArgSpec("prompt_path", flag="--prompt-path", kind="str", default="logs/meta_prompt.txt", help="Path for meta-governor prompt output"),
  373|             ),
  374|             artifacts=("logs/governance_audit.jsonl", "logs/meta_prompt.txt", "configs/production/*.json"),
  375|         ),
  376|         CommandSpec(
  377|             id="replay.unified",
  378|             title="Unified Replay Harness",
  379|             description="Compare v2 execution truth and BitNet gate modes on the same data.",
  380|             category="Replay & Backtest",
  381|             mode="python-file",
  382|             script="src/runtime/unified_replay_harness.py",
  383|             args_schema=(
  384|                 ArgSpec("config", flag="--config", kind="file",
  385|                         default="configs/production/v2_multi_2026_04.json",
  386|                         file_glob="configs/production/*.json",
  387|                         help="Production config JSON to replay"),
  388|                 ArgSpec("data", flag="--data", kind="file", required=True, file_glob="data/*.csv", help="CSV data file for replay"),
  389|                 ArgSpec("months", flag="--months", kind="int", default=None, min_val=1, max_val=60, help="Months of data to include (1–60; empty=all)"),
  390|                 ArgSpec("output_dir", flag="--output-dir", kind="str", default="results/alignment", help="Directory for alignment report outputs"),
  391|             ),
  392|             artifacts=("results/alignment/**/*.json", "results/alignment/**/*.csv"),
  393|         ),
  394|         CommandSpec(
  395|             id="backtest.v2",
  396|             title="Backtest v2",
  397|             description="Run CRT backtest harness with execution-truth outputs.",
  398|             category="Replay & Backtest",
  399|             mode="python-file",
  400|             script="src/runtime/backtest_v2.py",
  401|             args_schema=(
  402|                 ArgSpec("csv", flag="--csv", kind="file", required=True, file_glob="data/*.csv", help="M15 OHLCV CSV file from data folder"),
  403|                 ArgSpec("instrument", flag="--instrument", kind="choice",
  404|                         default="AUTO", choices=_KNOWN_INSTRUMENTS + ("AUTO",),
  405|                         help="Instrument — used for output naming and session detection. AUTO = detect from CSV filename"),
  406|                 ArgSpec("output", flag="--output", kind="str", default="results", help="Directory for backtest result outputs"),
  407|                 ArgSpec("htf", flag="--htf", kind="int", default=None, min_val=1, max_val=100, help="Higher-timeframe lookback candles (1–100)"),
  408|                 ArgSpec("warmup", flag="--warmup", kind="int", default=None, min_val=10, max_val=1000, help="Candles to warm up indicators before scoring (10–1000)"),
  409|                 ArgSpec("capital", flag="--capital", kind="float", default=None, min_val=1000.0, max_val=10000000.0, help="Starting capital for simulation (1000–10000000)"),
  410|                 ArgSpec("risk_pct", flag="--risk-pct", kind="float", default=None, min_val=0.01, max_val=5.0, help="Risk per trade as % of capital (0.01–5.0)"),
  411|                 ArgSpec("spread", flag="--spread", kind="float", default=None, min_val=0.0, max_val=0.1, help="Simulated spread cost (0.0–0.1)"),
  412|                 ArgSpec("no_slip", flag="--no-slip", kind="bool", default=False, help="Disable slippage simulation"),
  413|                 ArgSpec("no_gap_reset", flag="--no-gap-reset", kind="bool", default=False, help="Disable gap-based state reset"),
  414|                 ArgSpec("sweep_age", flag="--sweep-age", kind="int", default=20, min_val=5, max_val=100, help="Candles before sweep signal expires (5–100)"),
  415|                 ArgSpec("decay", flag="--decay", kind="float", default=0.10, min_val=0.0, max_val=0.5, help="Score decay lambda per candle since retest (0.0–0.5)"),
  416|                 ArgSpec("threshold", flag="--threshold", kind="float", default=0.75, min_val=0.0, max_val=1.0, help="Minimum fusion score to open trade (0.0–1.0)"),
  417|             ),
  418|             artifacts=("results/**/*.json", "results/**/*_trades.csv", "results/**/*_summary.csv"),
  419|         ),
  420|         CommandSpec(
  421|             id="backtest.bitnet",
  422|             title="Backtest BitNet Gate",
  423|             description="Run row-level backtest with BitNet gate modes.",
  424|             category="Replay & Backtest",
  425|             mode="python-file",
  426|             script="src/runtime/backtest_bitnet.py",
  427|             args_schema=(
  428|                 ArgSpec("config", flag="--config", kind="file",
  429|                         default="configs/production/v2_multi_2026_04.json",
  430|                         file_glob="configs/production/*.json",
  431|                         help="Production config JSON"),
  432|                 ArgSpec("data", flag="--data", kind="file", default=None, file_glob="data/*.csv", help="M15 OHLCV CSV file from data folder"),
  433|                 ArgSpec("gate_mode", flag="--gate-mode", kind="choice", default="hard_gate", choices=("hard_gate", "score_only_audit", "force_accept_baseline"), help="BitNet gate behaviour: hard_gate blocks trades, score_only_audit logs without blocking, force_accept_baseline bypasses gate"),
  434|                 ArgSpec("months", flag="--months", kind="int", default=None, min_val=1, max_val=60, help="Months of data to include (1–60; empty=all)"),
  435|                 ArgSpec("output", flag="--output", kind="str", default=None, help="Output path for decision log (default=auto)"),
  436|             ),
  437|             artifacts=("logs/backtest_decisions_*.jsonl", "results/**/*.csv", "results/**/*.json"),
  438|         ),
  439|         CommandSpec(
  440|             id="baseline.capture",
  441|             title="Baseline Capture",
  442|             description="Capture a baseline manifest for current repo/model/config state.",
  443|             category="Replay & Backtest",
  444|             mode="python-file",
  445|             script="src/runtime/baseline_capture.py",
  446|             args_schema=(
  447|                 ArgSpec("label", flag="--label", kind="str", default="phase0"),
  448|                 ArgSpec("output_dir", flag="--output-dir", kind="str", default="results/baseline"),
  449|             ),
  450|             artifacts=("results/baseline/**/manifest.json",),
  451|         ),
  452|         CommandSpec(
  453|             id="live.inout_runner",
  454|             title="INOUT Live Runner",
  455|             description="Run INOUT strategy loop in controlled dry/live mode.",
  456|             category="Live Runner",
  457|             mode="module",
  458|             script="inout.runner",
  459|             args_schema=(
  460|                 ArgSpec("cycles", flag="--cycles", kind="int", default=0, min_val=0, max_val=100000, help="Max cycles to run (0=unlimited, 1–100000 for finite run)"),
  461|                 ArgSpec("config", flag="--config", kind="file", default=None,
  462|                         file_glob="configs/production/*.json",
  463|                         help="Production config JSON — must be promoted version"),
  464|             ),
  465|             artifacts=("logs/inout_runner.log", "logs/inout_heartbeat.jsonl", "logs/inout_audit.jsonl"),
  466|         ),
  467|         # ── Model Training ────────────────────────────────────────────────────
  468|         CommandSpec(
  469|             id="training.opportunity_scanner",
  470|             title="Opportunity Scanner",
  471|             description="Generate unbiased opportunity logs for Gaussian/Zone model training (Pipeline B).",
  472|             category="Model Training",
  473|             mode="python-file",
  474|             script="scripts/research/opportunity_scanner.py",
  475|             args_schema=(
  476|                 ArgSpec("csv",               flag="--csv",               kind="file",  required=True,  file_glob="data/*.csv", help="M15 OHLCV CSV file"),
  477|                 ArgSpec("instrument",        flag="--instrument",        kind="choice", required=True,
  478|                         choices=_KNOWN_INSTRUMENTS,
  479|                         help="Instrument symbol — embedded in output filename"),
  480|                 ArgSpec("tp_atr_mult",       flag="--tp-atr-mult",       kind="float", default=2.0,    min_val=0.5, max_val=10.0, help="TP = this × ATR (0.5–10)"),
  481|                 ArgSpec("sl_atr_mult",       flag="--sl-atr-mult",       kind="float", default=1.0,    min_val=0.1, max_val=5.0,  help="SL = this × ATR (0.1–5)"),
  482|                 ArgSpec("max_forward_candles", flag="--max-forward-candles", kind="int", default=40,   min_val=5,   max_val=200,  help="Max bars for forward simulation (5–200)"),
  483|                 ArgSpec("warmup_candles",    flag="--warmup-candles",    kind="int",   default=30,     min_val=10,  max_val=500,  help="Warm-up bars before recording (10–500)"),
  484|                 ArgSpec("output_dir",        flag="--output-dir",        kind="str",   default="logs", help="Output directory for JSONL files"),
  485|             ),
  486|             artifacts=("logs/opportunities_*.jsonl",),
  487|         ),
  488|         CommandSpec(
  489|             id="training.phase5_calibration",
  490|             title="Gaussian Model Training (Phase 5)",
  491|             description="Train and calibrate the Gaussian model from unbiased opportunity logs. Replaces hardcoded _P5_PARAMS.",
  492|             category="Model Training",
  493|             mode="python-file",
  494|             script="scripts/training/phase5_calibration.py",
  495|             args_schema=(
  496|                 ArgSpec("opportunities",  flag="--opportunities",  kind="file",  required=True,  file_glob="logs/opportunities_*.jsonl", help="Select opportunity JSONL from Opportunity Scanner"),
  497|                 ArgSpec("version",        flag="--version",        kind="str",   required=True,  auto_default="date_version", help="Version key — auto-filled as v5_auto_YYYY_MM"),
  498|                 ArgSpec("train",          flag="--train",          kind="bool",  default=True,   help="Run training (required to produce model file)"),
  499|                 ArgSpec("force",          flag="--force",          kind="bool",  default=False,  help="Save even if corr gate fails (MARGINAL models)"),
  500|                 ArgSpec("promote",        flag="--promote",        kind="bool",  default=False,  help="Auto-promote to registry if Phase-5 gates pass"),
  501|                 ArgSpec("train_ratio",    flag="--train-ratio",    kind="float", default=0.70,   min_val=0.1, max_val=1.0, help="Train/validation split ratio (0.1–1.0)"),
  502|                 ArgSpec("feature_subset", flag="--feature-subset", kind="str",   default="",    help="Comma-separated CANONICAL_FEATURE names to keep (others zeroed)"),
  503|                 ArgSpec("class_weights",  flag="--class-weights",  kind="str",   default="",    help="Comma-separated priors override (length = n_classes)"),
  504|                 ArgSpec("rr_buckets",     flag="--rr-buckets",     kind="str",   default="",    help="Comma-separated RR class upper-bound edges (default: 0.0,1.0,2.0)"),
  505|             ),
  506|             artifacts=("models/gaussian_*.json", "results/p5_calibration_*.json"),
  507|         ),
  508|         CommandSpec(
  509|             id="training.discover_zones",
  510|             title="Zone Gate Training (Discover Zones)",
  511|             description="Cluster opportunity logs into zone registry for the Zone Gate engine via KMeans. Each run saves a versioned file and registers in zone_gate_registry.json.",
  512|             category="Model Training",
  513|             mode="python-file",
  514|             script="scripts/research/discover_zones.py",
  515|             args_schema=(
  516|                 ArgSpec("opportunities",   flag="--opportunities",   kind="file-multi", required=True, file_glob="logs/opportunities_*.jsonl", help="Select one or more opportunity JSONLs (Ctrl/⌘ for multiple)"),
  517|                 ArgSpec("output",          flag="--output",          kind="str",   default="models/zone_registry.json", help="Canonical output path (also updated when --promote, which is default)"),
  518|                 ArgSpec("version",         flag="--version",         kind="str",   default=None, auto_default="date_version", help="Version key for zone_gate_registry — auto-filled as YYYYMM_v1"),
  519|                 ArgSpec("n_clusters",      flag="--n-clusters",      kind="int",   default=8,      min_val=2, max_val=64,   help="Number of zone clusters (2–64)"),
  520|                 ArgSpec("min_samples",     flag="--min-samples",     kind="int",   default=15,     min_val=1, max_val=1000, help="Drop clusters with fewer samples (1–1000)"),
  521|                 ArgSpec("feature_weights", flag="--feature-weights", kind="str",   default="",    help="Comma-separated weights per CANONICAL_FEATURE_ORDER (35 values)"),
  522|             ),
  523|             artifacts=("models/zone_registry_*.json", "models/zone_gate_registry.json"),
  524|         ),
  525|         CommandSpec(
  526|             id="training.build_rr_dataset",
  527|             title="Build RR Dataset",
  528|             description="Build RR training dataset from opportunity scanner JSONL (unbiased) or legacy trades CSVs. Each run saves a versioned dataset file and registers in rr_registry.json.",
  529|             category="Model Training",
  530|             mode="python-file",
  531|             script="scripts/data/build_rr_dataset.py",
  532|             args_schema=(
  533|                 ArgSpec("opportunities", flag="--opportunities", kind="file-multi",
  534|                         default=None, file_glob="logs/opportunities_*.jsonl",
  535|                         help="Opportunity JSONL files from scanner (unbiased — recommended)"),
  536|                 ArgSpec("csv",    flag="--csv",    kind="file", default=None,
  537|                         file_glob="results/**/*_trades.csv",
  538|                         help="Single *_trades.csv (legacy biased source)"),
  539|                 ArgSpec("dir",    flag="--dir",    kind="str",  default=None,
  540|                         help="Directory to scan recursively for *_trades.csv (legacy)"),
  541|                 ArgSpec("output", flag="--output", kind="str",
  542|                         default="models/rr_dataset.json",
  543|                         help="Canonical output dataset path"),
  544|                 ArgSpec("version", flag="--version", kind="str",
  545|                         default=None, auto_default="date_version",
  546|                         help="Version key for rr_registry — auto-filled as YYYYMM_v1"),
  547|             ),
  548|             artifacts=("models/rr_dataset_*.json", "models/rr_registry.json"),
  549|         ),
  550|         CommandSpec(
  551|             id="training.train_rr_model",
  552|             title="Train RR Model",
  553|             description="Train the RR Pattern Miner from a versioned RR dataset. Saves a uniquely-versioned model file and registers in rr_registry.json.",
  554|             category="Model Training",
  555|             mode="python-file",
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- agent.groq_client:GroqClient._circuit_open  src/agent/groq_client.py:167  `def _circuit_open(self) -> bool:`
- agent.groq_client:_append_request_log  src/agent/groq_client.py:136  `def _append_request_log(record: dict) -> None:`  - Fire-and-forget JSONL append; never raises.
- agent.groq_client:_now_iso  src/agent/groq_client.py:83  `def _now_iso() -> str:`
- agent.groq_client:_short_hash  src/agent/groq_client.py:87  `def _short_hash(s: str) -> str:`
- agent.groq_client:GroqClient._key_present  src/agent/groq_client.py:170  `def _key_present(self) -> bool:`
- agent.groq_client:redact  src/agent/groq_client.py:127  `def redact(text: str, patterns: Iterable[str] = _DEFAULT_REDACT) -> str:`  - Mask secret values in any prompt before logging or send.
TRIVIAL (omitted, <= 4 lines): _hash16

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], control_plane.cp_types.ArgSpec, control_plane.cp_types.CommandSpec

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


============================== PACKET C-0097#2/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0097#2/3 (tier C) - root agent.modes.findings_mode:_findings_synthesize
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.groq_client] (authority: src/agent/groq_client.py module docstring; CLAUDE.md 4 (.env never read by assistants - runtime reads are the client's own job))
  - Agent-tier Groq client for post-run reasoning (findings synthesizer); distinct from config_layer.llm_inference_client.llm_chat (BitNet-local, hot-path).
  - stdlib urllib only; circuit-breaker on consecutive failures; empty-string fallback so callers degrade gracefully; JSONL request log at logs/agent_llm_requests.jsonl, REDACTED.
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
  [agent.findings_synthesizer] (authority: src/agent/findings_synthesizer.py module docstring; src/agent/modes/findings_mode.py docstring)
  - Pulls run record + log tails + a relevant source slice, sends a REDACTED prompt to GroqClient, appends a structured finding to logs/agent_findings.jsonl. Invoked on demand by findings.synthesize only (no background poller).
  - findings.synthesize is write=True (appends a line) and inherits the Executor confirm-gate; findings.list_recent / explain are read-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): core_command_specs -> _source_slice [i] -> _build_prompt [i] -> GroqClient.__init__ [i] -> _load_cfg -> _hash16 [i] -> _parse_json_object [i] -> GroqClient.chat [i]
- Called from: agent.findings_synthesizer:_resolve_script_path, agent.findings_synthesizer:synthesize_finding, control_plane.dashboard_api:TradingDashboardAPI.explain_model_payload, control_plane.jobs:JobManager.__init__, control_plane.registry:command_categories

CODE (only these functions are under review; STUBS are context only)
### control_plane.registry:core_command_specs  (src/control_plane/registry.py:206-1151)  [WINDOW 526-875 of a 946-line function: names defined above line 526 are out of view - list them under Need to see, do not guess]
  206| def core_command_specs() -> tuple[CommandSpec, ...]:
  207|     specs = (
  208|         CommandSpec(
  209|             id="data.prepare_data",
  210|             title="Prepare Data",
  211|             description="Convert and validate raw source files into normalized M15 outputs.",
  212|             category="Data Prep",
  ...
  526|             id="training.build_rr_dataset",
  527|             title="Build RR Dataset",
  528|             description="Build RR training dataset from opportunity scanner JSONL (unbiased) or legacy trades CSVs. Each run saves a versioned dataset file and registers in rr_registry.json.",
  529|             category="Model Training",
  530|             mode="python-file",
  531|             script="scripts/data/build_rr_dataset.py",
  532|             args_schema=(
  533|                 ArgSpec("opportunities", flag="--opportunities", kind="file-multi",
  534|                         default=None, file_glob="logs/opportunities_*.jsonl",
  535|                         help="Opportunity JSONL files from scanner (unbiased — recommended)"),
  536|                 ArgSpec("csv",    flag="--csv",    kind="file", default=None,
  537|                         file_glob="results/**/*_trades.csv",
  538|                         help="Single *_trades.csv (legacy biased source)"),
  539|                 ArgSpec("dir",    flag="--dir",    kind="str",  default=None,
  540|                         help="Directory to scan recursively for *_trades.csv (legacy)"),
  541|                 ArgSpec("output", flag="--output", kind="str",
  542|                         default="models/rr_dataset.json",
  543|                         help="Canonical output dataset path"),
  544|                 ArgSpec("version", flag="--version", kind="str",
  545|                         default=None, auto_default="date_version",
  546|                         help="Version key for rr_registry — auto-filled as YYYYMM_v1"),
  547|             ),
  548|             artifacts=("models/rr_dataset_*.json", "models/rr_registry.json"),
  549|         ),
  550|         CommandSpec(
  551|             id="training.train_rr_model",
  552|             title="Train RR Model",
  553|             description="Train the RR Pattern Miner from a versioned RR dataset. Saves a uniquely-versioned model file and registers in rr_registry.json.",
  554|             category="Model Training",
  555|             mode="python-file",
  556|             script="scripts/training/train_rr_model.py",
  557|             args_schema=(
  558|                 ArgSpec("dataset", flag="--dataset", kind="file",
  559|                         default=None, file_glob="models/rr_dataset_*.json",
  560|                         help="RR dataset JSON (default: active version from rr_registry)"),
  561|                 ArgSpec("version", flag="--version", kind="str",
  562|                         default=None, auto_default="date_version",
  563|                         help="Version key for rr_registry — auto-filled as YYYYMM_v1"),
  564|                 ArgSpec("output", flag="--output", kind="str",
  565|                         default=None,
  566|                         help="Output model path (default: models/rr_model_{version}.json)"),
  567|                 ArgSpec("promote", flag="--promote", kind="bool", default=False,
  568|                         help="Set as active version after training (also writes canonical rr_model.json)"),
  569|             ),
  570|             artifacts=("models/rr_model_*.json", "models/rr_registry.json"),
  571|         ),
  572|         CommandSpec(
  573|             id="training.train_pipeline",
  574|             title="Train Pipeline (TradeNet / Gaussian)",
  575|             description="Run TradeNet binary classifier training or Gaussian registry update from fusion logs.",
  576|             category="Model Training",
  577|             mode="python-file",
  578|             script="scripts/training/train_pipeline.py",
  579|             args_schema=(
  580|                 ArgSpec("subcommand",    positional=True, positional_index=0, kind="choice", default="gaussian", choices=("tradenet", "gaussian")),
  581|                 ArgSpec("data",          flag="--data",          kind="file",  default=None,
  582|                         file_glob="results/**/*.json",
  583|                         applies_to=("tradenet",), help="Training data JSON (tradenet only)"),
  584|                 ArgSpec("output",        flag="--output",        kind="str",  default="results/training_result.json",
  585|                         applies_to=("tradenet",), help="Results JSON output path (tradenet only)"),
  586|                 ArgSpec("logs",          flag="--logs",          kind="file-multi", default=[],
  587|                         file_glob="logs/**/*_fusion.jsonl",
  588|                         applies_to=("gaussian",), help="One or more *_fusion.jsonl paths (gaussian only)"),
  589|                 ArgSpec("version",       flag="--version",       kind="str",  default=None,
  590|                         auto_default="date_version",
  591|                         applies_to=("gaussian",), help="Registry version key — auto-filled as v5_auto_YYYY_MM"),
  592|                 ArgSpec("no_promote",    flag="--no-promote",    kind="bool", default=False, applies_to=("gaussian",), help="Register but skip auto-promotion"),
  593|                 ArgSpec("force_promote", flag="--force-promote", kind="bool", default=False, applies_to=("gaussian",), help="Bypass regression guard in promote_gaussian()"),
  594|             ),
  595|             artifacts=("models/gaussian_*.json", "results/training_result.json"),
  596|         ),
  597|         CommandSpec(
  598|             id="training.auto_train",
  599|             title="Auto-Train Pipeline (Nightly)",
  600|             description="Full Pipeline-B nightly loop: scan opportunities → compress → Gaussian training → optional promotion.",
  601|             category="Model Training",
  602|             mode="python-file",
  603|             script="scripts/auto_train_from_opportunities.py",
  604|             args_schema=(
  605|                 ArgSpec("data_dir",            flag="--data-dir",            kind="str",  default="data",  help="Directory containing M15 CSV files"),
  606|                 ArgSpec("instruments",         flag="--instruments",         kind="list", default=[],      help="Instruments to process (empty = all 8 standard)"),
  607|                 ArgSpec("model_version",       flag="--model-version",       kind="str",  default=None,
  608|                         auto_default="date_version",
  609|                         help="Version key — auto-filled as v5_auto_YYYY_MM"),
  610|                 ArgSpec("max_forward_candles", flag="--max-forward-candles", kind="int",  default=40,      min_val=5, max_val=200, help="Forward simulation depth (5–200)"),
  611|                 ArgSpec("no_promote",          flag="--no-promote",          kind="bool", default=False,   help="Force promotion off even with --promote-if-approved"),
  612|                 ArgSpec("promote_if_approved", flag="--promote-if-approved", kind="bool", default=False,   help="Auto-promote if Phase-5 gates pass"),
  613|             ),
  614|             artifacts=("logs/opportunities_*.jsonl", "models/gaussian_*.json", "results/p5_calibration_*.json"),
  615|         ),
  616|         CommandSpec(
  617|             id="analysis.compress_logs",
  618|             title="Compress Logs for LLM",
  619|             description="Stream opportunity JSONL logs into a token-efficient JSON summary for LLM governance.",
  620|             category="Model Training",
  621|             mode="python-file",
  622|             script="scripts/analysis/compress_logs_for_llm.py",
  623|             args_schema=(
  624|                 ArgSpec("logs",           flag="--logs",           kind="file-multi", required=True, file_glob="logs/opportunities_*.jsonl", help="Select opportunity JSONLs to compress (Ctrl/⌘ for multiple)"),
  625|                 ArgSpec("output",         flag="--output",         kind="str",  required=True, default="logs/compressed_summary.json", auto_default="compressed_from_logs", help="Output path — auto-derived from selected log filename"),
  626|                 ArgSpec("top_n_features", flag="--top-n-features", kind="int",  default=8,     min_val=1, max_val=35, help="Top N features in correlation summary (1–35)"),
  627|             ),
  628|             artifacts=("logs/compressed_*.json",),
  629|         ),
  630|         # ── Maintenance ───────────────────────────────────────────────────────
  631|         CommandSpec(
  632|             id="maintenance.update_config_hash",
  633|             title="Update Config Hash",
  634|             description="Recompute and write the SHA-256 hash for a production config JSON. Run after any manual config edit.",
  635|             category="Maintenance",
  636|             mode="python-file",
  637|             script="scripts/update_config_hash.py",
  638|             args_schema=(
  639|                 ArgSpec("config_file", flag=None, kind="file", required=True, positional=True, positional_index=0,
  640|                         file_glob="configs/production/*.json", help="Production config JSON to hash"),
  641|                 ArgSpec("check",   flag="--check",   kind="bool", default=False, help="Only verify hash — do not update"),
  642|                 ArgSpec("dry_run", flag="--dry-run", kind="bool", default=False, help="Show what would change without writing"),
  643|             ),
  644|             artifacts=("configs/production/*.json",),
  645|         ),
  646|         CommandSpec(
  647|             id="maintenance.health_checker",
  648|             title="Health Checker",
  649|             description="Run system health checks and expose a status endpoint.",
  650|             category="Maintenance",
  651|             mode="python-file",
  652|             script="src/monitoring/health_checker.py",
  653|             args_schema=(
  654|                 ArgSpec("port", flag="--port", kind="int", default=8788, min_val=1024, max_val=65535, help="HTTP port for health endpoint (1024-65535)"),
  655|             ),
  656|             artifacts=("logs/health_checker.log",),
  657|         ),
  658|         CommandSpec(
  659|             id="maintenance.build_zone_registry",
  660|             title="Build Zone Registry from Trades",
  661|             description="Rebuild per-instrument zone registry JSON files from *_trades.csv output.",
  662|             category="Maintenance",
  663|             mode="python-file",
  664|             script="scripts/misc/build_zone_registry_from_trades.py",
  665|             args_schema=(
  666|                 ArgSpec("csv",             flag="--csv",             kind="file", default=None,
  667|                         file_glob="results/**/*_trades.csv", help="Single *_trades.csv to process"),
  668|                 ArgSpec("dir",             flag="--dir",             kind="str",  default=None, help="Directory to scan for *_trades.csv"),
  669|                 ArgSpec("glob",            flag="--glob",            kind="str",  default=None, help="Glob pattern for trades CSVs"),
  670|                 ArgSpec("output_root",     flag="--output-root",     kind="str",  default="models/bitnet", help="Base output dir for per-instrument registries"),
  671|                 ArgSpec("global_registry", flag="--global-registry", kind="bool", default=False, help="Write to models/zone_registry.json"),
  672|             ),
  673|             artifacts=("models/bitnet/**/*.json", "models/zone_registry.json"),
  674|         ),
  675|         # ── Groq Bridge ───────────────────────────────────────────────────────
  676|         CommandSpec(
  677|             id="groq.prepare_retrospective",
  678|             title="Prepare Retrospective",
  679|             description="Phase-1 Groq Bridge: prepare a retrospective prompt from trades/opportunities for LLM review.",
  680|             category="Groq Bridge",
  681|             mode="python-file",
  682|             script="scripts/groq_bridge/prepare_retrospective.py",
  683|             args_schema=(
  684|                 ArgSpec("source",             flag="--source",             kind="file",  default=None,
  685|                         file_glob="logs/*.jsonl", help="Source file (trades CSV or opportunities JSONL)"),
  686|                 ArgSpec("compressed_summary", flag="--compressed-summary", kind="file",  default=None,
  687|                         file_glob="logs/compressed_*.json", help="Pre-computed compressed summary JSON"),
  688|                 ArgSpec("target_model",       flag="--target-model",       kind="str",   default=None, help="Target model type (gaussian/feature_cluster_similarity/rr)"),
  689|                 ArgSpec("output",             flag="--output",             kind="str",   default=None, help="Output path for prompt file"),
  690|                 ArgSpec("summary",            flag="--summary",            kind="file",  default=None,
  691|                         file_glob="logs/*_summary.json", help="Optional pre-computed summary JSON"),
  692|                 ArgSpec("last_n",             flag="--last-n",             kind="int",   default=200, min_val=10, max_val=5000, help="Max recent rows to include (10-5000)"),
  693|                 ArgSpec("instrument",         flag="--instrument",         kind="str",   default="UNKNOWN", help="Instrument label for session ID"),
  694|                 ArgSpec("dry_run",            flag="--dry-run",            kind="bool",  default=False, help="Preview prompt without writing"),
  695|             ),
  696|             artifacts=("logs/groq_sessions/*/prompt.txt",),
  697|         ),
  698|         CommandSpec(
  699|             id="groq.ingest_response",
  700|             title="Ingest Groq Response",
  701|             description="Phase-1 Groq Bridge: ingest LLM JSON response and optionally apply config/training suggestions.",
  702|             category="Groq Bridge",
  703|             mode="python-file",
  704|             script="scripts/groq_bridge/ingest_response.py",
  705|             args_schema=(
  706|                 ArgSpec("session",            flag="--session",            kind="str",   default=None, help="Session ID (RETRO_...)"),
  707|                 ArgSpec("response_file",      flag="--response-file",      kind="file",  default=None,
  708|                         file_glob="logs/groq_sessions/**/*.json", help="Path to file with Groq JSON response"),
  709|                 ArgSpec("list_sessions",      flag="--list-sessions",      kind="bool",  default=False, help="List all sessions"),
  710|                 ArgSpec("show",               flag="--show",               kind="bool",  default=False, help="Show insights for a session"),
  711|                 ArgSpec("record_score",       flag="--record-score",       kind="float", default=None, help="Record post-backtest validation score"),
  712|                 ArgSpec("apply_config",       flag="--apply-config",       kind="bool",  default=False, help="Apply config changes from session"),
  713|                 ArgSpec("apply_to_training",  flag="--apply-to-training",  kind="bool",  default=False, help="Treat response as LLM hypertuning suggestions"),
  714|                 ArgSpec("target_model",       flag="--target-model",       kind="str",   default=None, help="Target model for --apply-to-training"),
  715|                 ArgSpec("opportunities",      flag="--opportunities",      kind="file",  default=None,
  716|                         file_glob="logs/opportunities_*.jsonl", help="Opportunity log to forward"),
  717|                 ArgSpec("version",            flag="--version",            kind="str",   default=None, auto_default="date_version", help="Model version label"),
  718|                 ArgSpec("groq_model",         flag="--groq-model",         kind="str",   default="llama-3.3-70b-versatile", help="Groq model name for logging"),
  719|             ),
  720|             artifacts=("logs/groq_sessions/**/insights.json",),
  721|         ),
  722|         CommandSpec(
  723|             id="groq.apply_llm_suggestions",
  724|             title="Apply LLM Suggestions",
  725|             description="Phase-1 Groq Bridge: apply LLM hyperparameter suggestions from a JSON response file to re-train a model.",
  726|             category="Groq Bridge",
  727|             mode="python-file",
  728|             script="scripts/groq_bridge/apply_llm_suggestions.py",
  729|             args_schema=(
  730|                 ArgSpec("target_model",    flag="--target-model",    kind="str",  required=True, help="Target model type (gaussian/feature_cluster_similarity/rr)"),
  731|                 ArgSpec("suggestions_file",flag="--suggestions-file",kind="file", required=True,
  732|                         file_glob="logs/groq_sessions/**/*.json", help="LLM JSON response file"),
  733|                 ArgSpec("opportunities",   flag="--opportunities",   kind="file", required=True,
  734|                         file_glob="logs/opportunities_*.jsonl", help="Opportunity JSONL used for training"),
  735|                 ArgSpec("version",         flag="--version",         kind="str",  required=True, auto_default="date_version", help="Version label for trained model"),
  736|             ),
  737|             artifacts=("models/gaussian_*.json", "models/zone_registry_*.json"),
  738|         ),
  739|         # ── Analysis ──────────────────────────────────────────────────────────
  740|         CommandSpec(
  741|             id="analysis.daily_crypto_structure",
  742|             title="Daily Crypto Structure",
  743|             description="Extract daily market structure from BTC/crypto JSONL collector logs into a CSV report.",
  744|             category="Analysis",
  745|             mode="python-file",
  746|             script="scripts/analysis/daily_crypto_structure.py",
  747|             args_schema=(
  748|                 ArgSpec("log",    flag="--log",    kind="file",  required=True, file_glob="logs/*.log", help="Collector log file"),
  749|                 ArgSpec("output", flag="--output", kind="str",   default="btc_daily_structure.csv", help="Output CSV path"),
  750|             ),
  751|             artifacts=("btc_daily_structure.csv",),
  752|         ),
  753|         CommandSpec(
  754|             id="analysis.schema_audit",
  755|             title="Schema Audit",
  756|             description="Audit trades CSV files for schema consistency against CANONICAL_FEATURES.",
  757|             category="Analysis",
  758|             mode="python-file",
  759|             script="scripts/analysis/schema_audit.py",
  760|             args_schema=(
  761|                 ArgSpec("root", flag="--root", kind="str",  default=None, help="Root dir to scan for *_trades.csv"),
  762|                 ArgSpec("csv",  flag="--csv",  kind="file", default=None, file_glob="results/**/*_trades.csv", help="Single trades CSV to check"),
  763|             ),
  764|             artifacts=(),
  765|         ),
  766|         CommandSpec(
  767|             id="analysis.sl_tp_comparator",
  768|             title="SL/TP Comparator",
  769|             description="Run dual SL/TP strategy comparison on an M15 CSV and report optimal settings.",
  770|             category="Analysis",
  771|             mode="python-file",
  772|             script="src/analytics/sl_tp_comparator.py",
  773|             args_schema=(
  774|                 ArgSpec("csv",        flag="--csv",        kind="file",   required=True, file_glob="data/*.csv", help="M15 OHLCV CSV file"),
  775|                 ArgSpec("instrument", flag="--instrument", kind="choice", default="UNKNOWN", choices=_KNOWN_INSTRUMENTS, help="Instrument symbol"),
  776|                 ArgSpec("output",     flag="--output",     kind="str",    default=None, help="Output JSON path"),
  777|                 ArgSpec("metric",     flag="--metric",     kind="str",    default=None, help="Primary comparison metric override"),
  778|             ),
  779|             artifacts=("results/sl_tp_comparison_*.json",),
  780|         ),
  781|         CommandSpec(
  782|             id="analysis.fusion_shadow",
  783|             title="Fusion Shadow Analysis",
  784|             description="Analyse EngineRunner fusion decisions from flow_collector.log — compares shadow vs live gate outputs.",
  785|             category="Analysis",
  786|             mode="python-file",
  787|             script="src/runtime/analyze_fusion_shadow.py",
  788|             args_schema=(
  789|                 ArgSpec("log_path",   flag="--log-path",   kind="str", default="logs/flow_collector.log", help="Collector log file path"),
  790|                 ArgSpec("output_dir", flag="--output-dir", kind="str", default="results/validation/automation", help="Output directory for analysis JSON"),
  791|             ),
  792|             artifacts=("results/validation/automation/*.json",),
  793|         ),
  794|         # ── TV Forensic (standalone Playwright instrument; CH-htfcrt-parent- ──
  795|         # ── candle-smc-v1, 2026-08-15 — registered, not previously reachable) ──
  796|         CommandSpec(
  797|             id="tv_forensic.capture",
  798|             title="TV Forensic — Capture",
  799|             description=(
  800|                 "Standalone Playwright tool: opens a public TradingView chart, frames an exact "
  801|                 "date window from data/XAUUSD_M15.csv's own broker clock (resolved by OHLC "
  802|                 "measurement, never hardcoded), and saves a screenshot + sidecar JSON with the "
  803|                 "resolved clock, achieved window, per-bar pixel geometry, and an engine-vs-TV "
  804|                 "diff. Does not touch the trading engine or any production config. Requires "
  805|                 "`pip install -r tools/tv_forensic/requirements.txt` + `playwright install "
  806|                 "chromium` (not part of the base repo environment)."
  807|             ),
  808|             category="Analysis",
  809|             mode="python-file",
  810|             script="tools/tv_forensic/capture_tv.py",
  811|             args_schema=(
  812|                 ArgSpec("preset", flag="--preset", kind="choice", default=None,
  813|                         choices=("jul28-m15", "jul28-long", "macro", "jul15-20", "all"),
  814|                         help="Named shot preset from shot_plan.json (overrides --from/--to)"),
  815|                 ArgSpec("symbol", flag="--symbol", kind="str", default="OANDA:XAUUSD", help="TradingView symbol"),
  816|                 ArgSpec("interval", flag="--interval", kind="str", default="15", help="Bar interval: 15, 240 (4H), 60, D, ..."),
  817|                 ArgSpec("start", flag="--from", kind="str", default=None, help='One-off window start, broker clock, e.g. "2026-07-28 03:45"'),
  818|                 ArgSpec("end", flag="--to", kind="str", default=None, help='One-off window end, broker clock, e.g. "2026-07-30 08:00"'),
  819|                 ArgSpec("clock", flag="--clock", kind="choice", default="broker", choices=("broker", "utc"), help="Clock basis for --from/--to"),
  820|                 ArgSpec("name", flag="--name", kind="str", default="custom_shot", help="Output name for a one-off capture"),
  821|                 ArgSpec("engine_csv", flag="--engine-csv", kind="file", default=None,
  822|                         file_glob="data/*.csv", help="Engine CSV (defaults to shot_plan.json's engine_csv)"),
  823|                 ArgSpec("headed", flag="--headed", kind="bool", default=False, help="Show the browser window instead of headless"),
  824|                 ArgSpec("via_ui", flag="--via-ui", kind="bool", default=False, help="Frame via the Go-to-date dialog instead of the widget API"),
  825|             ),
  826|             artifacts=("tools/tv_forensic/shots/*.png", "tools/tv_forensic/shots/*.json"),
  827|         ),
  828|         CommandSpec(
  829|             id="tv_forensic.annotate",
  830|             title="TV Forensic — Annotate",
  831|             description=(
  832|                 "Draws engine events onto a captured TV Forensic shot using the sidecar JSON's "
  833|                 "own pixel geometry (never hand-measured coordinates). An event outside the "
  834|                 "captured frame is listed as absent, never force-drawn; --strict makes that an "
  835|                 "error instead. Requires Pillow (`pip install -r tools/tv_forensic/"
  836|                 "requirements.txt`) and a prior `capture` run producing the sidecar."
  837|             ),
  838|             category="Analysis",
  839|             mode="python-file",
  840|             script="tools/tv_forensic/annotate.py",
  841|             args_schema=(
  842|                 ArgSpec("shot", flag="--shot", kind="str", default=None, help="Shot name without extension (mutually exclusive with --all)"),
  843|                 ArgSpec("all", flag="--all", kind="bool", default=False, help="Annotate every captured shot with a sidecar"),
  844|                 ArgSpec("strict", flag="--strict", kind="bool", default=False, help="Fail if any engine event falls outside the captured frame"),
  845|             ),
  846|             artifacts=("tools/tv_forensic/shots/*_ANNOTATED.png", "tools/tv_forensic/shots/*_ANNOTATED.json"),
  847|         ),
  848|         # ── Agent ─────────────────────────────────────────────────────────────
  849|         CommandSpec(
  850|             id="agent.cli",
  851|             title="Agent REPL",
  852|             description="Launch the CRT Trading Agent REPL for natural-language pipeline control.",
  853|             category="Agent",
  854|             mode="python-file",
  855|             script="src/agent/cli.py",
  856|             args_schema=(
  857|                 ArgSpec("resume", flag="--resume", kind="str", default=None, help="Resume a prior agent session by ID"),
  858|             ),
  859|             artifacts=("logs/agent_audit.jsonl", "logs/agent_intent_log.jsonl"),
  860|         ),
  861|         # ── Additional Data Prep ───────────────────────────────────────────────
  862|         CommandSpec(
  863|             id="data.historical_fetcher",
  864|             title="Historical Data Fetcher",
  865|             description="Fetch multi-pair historical OHLCV data from exchange APIs into data/ directory.",
  866|             category="Data Prep",
  867|             mode="python-file",
  868|             script="src/data_ingestion/historical_fetcher.py",
  869|             args_schema=(
  870|                 ArgSpec("pair",      flag="--pair",      kind="str",  default=None, help="Trading pair (e.g. EURUSD)"),
  871|                 ArgSpec("timeframe", flag="--timeframe", kind="str",  default="M15", help="Timeframe (e.g. M15, H1)"),
  872|                 ArgSpec("start",     flag="--start",     kind="str",  default=None, help="Start date YYYY-MM-DD"),
  873|                 ArgSpec("end",       flag="--end",       kind="str",  default=None, help="End date YYYY-MM-DD"),
  874|                 ArgSpec("all_pairs", flag="--all-pairs", kind="bool", default=False, help="Fetch all configured pairs"),
  875|             ),
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- agent.groq_client:GroqClient._circuit_open  src/agent/groq_client.py:167  `def _circuit_open(self) -> bool:`
- agent.groq_client:_append_request_log  src/agent/groq_client.py:136  `def _append_request_log(record: dict) -> None:`  - Fire-and-forget JSONL append; never raises.
- agent.groq_client:_now_iso  src/agent/groq_client.py:83  `def _now_iso() -> str:`
- agent.groq_client:_short_hash  src/agent/groq_client.py:87  `def _short_hash(s: str) -> str:`
- agent.groq_client:GroqClient._key_present  src/agent/groq_client.py:170  `def _key_present(self) -> bool:`
- agent.groq_client:redact  src/agent/groq_client.py:127  `def redact(text: str, patterns: Iterable[str] = _DEFAULT_REDACT) -> str:`  - Mask secret values in any prompt before logging or send.
TRIVIAL (omitted, <= 4 lines): _hash16

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], control_plane.cp_types.ArgSpec, control_plane.cp_types.CommandSpec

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


============================== PACKET C-0097#3/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0097#3/3 (tier C) - root agent.modes.findings_mode:_findings_synthesize
- Intended behaviour (spec):
  [agent] (authority: docs/memory/agent-memory.md (Important contracts); docs/reference/agent-reference.md 1, 6; CLAUDE.md 4)
  - The LLM classifies intent (and may fill missing arg VALUES); it never chooses tools or their order. Planning is a deterministic PLAN_REGISTRY lookup / bounded seed recipe.
  - Write tools (ToolSpec.write=True) require confirmed=True; write paths must stay under configs/production/, logs/, results/.
  - Quality gates inside handlers (ConfigValidator, PromotionManager, ShadowPromotionGate) are NOT bypassed by the agent.
  - The agent is an async-kitchen operator surface, not part of the per-candle hot path.
  [agent.groq_client] (authority: src/agent/groq_client.py module docstring; CLAUDE.md 4 (.env never read by assistants - runtime reads are the client's own job))
  - Agent-tier Groq client for post-run reasoning (findings synthesizer); distinct from config_layer.llm_inference_client.llm_chat (BitNet-local, hot-path).
  - stdlib urllib only; circuit-breaker on consecutive failures; empty-string fallback so callers degrade gracefully; JSONL request log at logs/agent_llm_requests.jsonl, REDACTED.
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
  [agent.findings_synthesizer] (authority: src/agent/findings_synthesizer.py module docstring; src/agent/modes/findings_mode.py docstring)
  - Pulls run record + log tails + a relevant source slice, sends a REDACTED prompt to GroqClient, appends a structured finding to logs/agent_findings.jsonl. Invoked on demand by findings.synthesize only (no background poller).
  - findings.synthesize is write=True (appends a line) and inherits the Executor confirm-gate; findings.list_recent / explain are read-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): core_command_specs -> _source_slice [i] -> _build_prompt [i] -> GroqClient.__init__ [i] -> _load_cfg -> _hash16 [i] -> _parse_json_object [i] -> GroqClient.chat [i]
- Called from: agent.findings_synthesizer:_resolve_script_path, agent.findings_synthesizer:synthesize_finding, control_plane.dashboard_api:TradingDashboardAPI.explain_model_payload, control_plane.jobs:JobManager.__init__, control_plane.registry:command_categories

CODE (only these functions are under review; STUBS are context only)
### control_plane.registry:core_command_specs  (src/control_plane/registry.py:206-1151)  [WINDOW 846-1151 of a 946-line function: names defined above line 846 are out of view - list them under Need to see, do not guess]
  206| def core_command_specs() -> tuple[CommandSpec, ...]:
  207|     specs = (
  208|         CommandSpec(
  209|             id="data.prepare_data",
  210|             title="Prepare Data",
  211|             description="Convert and validate raw source files into normalized M15 outputs.",
  212|             category="Data Prep",
  ...
  846|             artifacts=("tools/tv_forensic/shots/*_ANNOTATED.png", "tools/tv_forensic/shots/*_ANNOTATED.json"),
  847|         ),
  848|         # ── Agent ─────────────────────────────────────────────────────────────
  849|         CommandSpec(
  850|             id="agent.cli",
  851|             title="Agent REPL",
  852|             description="Launch the CRT Trading Agent REPL for natural-language pipeline control.",
  853|             category="Agent",
  854|             mode="python-file",
  855|             script="src/agent/cli.py",
  856|             args_schema=(
  857|                 ArgSpec("resume", flag="--resume", kind="str", default=None, help="Resume a prior agent session by ID"),
  858|             ),
  859|             artifacts=("logs/agent_audit.jsonl", "logs/agent_intent_log.jsonl"),
  860|         ),
  861|         # ── Additional Data Prep ───────────────────────────────────────────────
  862|         CommandSpec(
  863|             id="data.historical_fetcher",
  864|             title="Historical Data Fetcher",
  865|             description="Fetch multi-pair historical OHLCV data from exchange APIs into data/ directory.",
  866|             category="Data Prep",
  867|             mode="python-file",
  868|             script="src/data_ingestion/historical_fetcher.py",
  869|             args_schema=(
  870|                 ArgSpec("pair",      flag="--pair",      kind="str",  default=None, help="Trading pair (e.g. EURUSD)"),
  871|                 ArgSpec("timeframe", flag="--timeframe", kind="str",  default="M15", help="Timeframe (e.g. M15, H1)"),
  872|                 ArgSpec("start",     flag="--start",     kind="str",  default=None, help="Start date YYYY-MM-DD"),
  873|                 ArgSpec("end",       flag="--end",       kind="str",  default=None, help="End date YYYY-MM-DD"),
  874|                 ArgSpec("all_pairs", flag="--all-pairs", kind="bool", default=False, help="Fetch all configured pairs"),
  875|             ),
  876|             artifacts=("data/*.csv",),
  877|         ),
  878|         CommandSpec(
  879|             id="data.fetch_alphavantage",
  880|             title="Fetch Forex Data (AlphaVantage)",
  881|             description="Download M15 forex OHLCV candles from Alpha Vantage FX_INTRADAY API into data/.",
  882|             category="Data Prep",
  883|             mode="python-file",
  884|             script="scripts/data/fetch_candles_alphavantage.py",
  885|             args_schema=(
  886|                 ArgSpec("pair", flag="--pair", kind="choice", required=True,
  887|                         choices=("EURUSD", "GBPUSD", "AUDUSD", "USDJPY", "USDCHF", "USDCAD", "NZDUSD", "EURCAD"),
  888|                         help="Forex pair to fetch"),
  889|                 ArgSpec("start", flag="--start", kind="date", required=True,
  890|                         help="Start date inclusive (YYYY-MM-DD)"),
  891|                 ArgSpec("end",   flag="--end",   kind="date", required=True,
  892|                         help="End date exclusive (YYYY-MM-DD)"),
  893|                 ArgSpec("interval", flag="--interval", kind="choice", default="15min",
  894|                         choices=("1min", "5min", "15min", "30min", "60min"),
  895|                         help="Candle interval (default 15min)"),
  896|                 ArgSpec("api_key", flag="--api-key", kind="str", default=None,
  897|                         help="Alpha Vantage API key (falls back to AV_API_KEY env var then config)"),
  898|                 ArgSpec("out", flag="--out", kind="str", default="data",
  899|                         help="Output directory (default: data/)"),
  900|                 ArgSpec("config", flag="--config", kind="file",
  901|                         default="configs/production/v1_multi_2026_03.json",
  902|                         file_glob="configs/production/*.json",
  903|                         help="Production config JSON (provides api_key and defaults)"),
  904|             ),
  905|             artifacts=("data/*.csv",),
  906|         ),
  907|         CommandSpec(
  908|             id="data.fetch_hummingbot",
  909|             title="Fetch Crypto Data (Hummingbot)",
  910|             description="Download M15 crypto OHLCV candles from exchange via Hummingbot connector into data/.",
  911|             category="Data Prep",
  912|             mode="python-file",
  913|             script="scripts/data/fetch_candles_hummingbot.py",
  914|             args_schema=(
  915|                 ArgSpec("pair", flag="--pair", kind="choice", required=True,
  916|                         choices=("BTCUSDT", "ETHUSDT", "XAUUSD"),
  917|                         help="Crypto pair to fetch"),
  918|                 ArgSpec("exchange", flag="--exchange", kind="choice", default="binance",
  919|                         choices=("binance", "bybit", "okx", "kucoin", "kraken"),
  920|                         help="Exchange connector (default: binance)"),
  921|                 ArgSpec("start", flag="--start", kind="date", required=True,
  922|                         help="Start date inclusive (YYYY-MM-DD)"),
  923|                 ArgSpec("end",   flag="--end",   kind="date", required=True,
  924|                         help="End date exclusive (YYYY-MM-DD)"),
  925|                 ArgSpec("interval", flag="--interval", kind="choice", default="15m",
  926|                         choices=("1m", "5m", "15m", "30m", "1h", "4h", "1d"),
  927|                         help="Candle interval (default 15m)"),
  928|                 ArgSpec("out", flag="--out", kind="str", default="data",
  929|                         help="Output directory (default: data/)"),
  930|                 ArgSpec("config", flag="--config", kind="file",
  931|                         default="configs/production/v1_multi_2026_03.json",
  932|                         file_glob="configs/production/*.json",
  933|                         help="Production config JSON (provides exchange/interval defaults)"),
  934|             ),
  935|             artifacts=("data/*.csv",),
  936|         ),
  937|         # ── Additional Tuning ─────────────────────────────────────────────────
  938|         CommandSpec(
  939|             id="tuning.auto_tuner_gemini_gate",
  940|             title="Auto Tuner (Gemini Gate)",
  941|             description="CRT Engine auto-tuner with Gemini gate variant — multi-instrument Bayesian optimisation.",
  942|             category="Tuning",
  943|             mode="python-file",
  944|             script="scripts/training/auto_tuner_gemini_gate.py",
  945|             args_schema=(
  946|                 ArgSpec("csv",         flag="--csv",         kind="file",  default=None, file_glob="data/*.csv", help="Single M15 CSV path"),
  947|                 ArgSpec("instrument",  flag="--instrument",  kind="choice", default=None, choices=_KNOWN_INSTRUMENTS, help="Instrument symbol"),
  948|                 ArgSpec("data_dir",    flag="--data-dir",    kind="str",   default="data", help="Directory with M15 CSVs"),
  949|                 ArgSpec("instruments", flag="--instruments", kind="list",  default=[], help="Instruments for multi-instrument mode"),
  950|                 ArgSpec("output_dir",  flag="--output-dir",  kind="str",   default="results/tuner", help="Tuner output directory"),
  951|                 ArgSpec("n_iter",      flag="--n-iter",      kind="int",   default=100, min_val=1, max_val=1000, help="Bayesian optimisation iterations"),
  952|                 ArgSpec("seed",        flag="--seed",        kind="int",   default=42, help="Random seed"),
  953|                 ArgSpec("workers",     flag="--workers",     kind="int",   default=None, help="CPU workers (None=auto)"),
  954|                 ArgSpec("train_split", flag="--train-split", kind="float", default=1.0, min_val=0.1, max_val=1.0, help="Train split fraction"),
  955|             ),
  956|             artifacts=("results/tuner/checkpoint_*.json",),
  957|         ),
  958|         # ── Additional Validation & Promotion ────────────────────────────────
  959|         CommandSpec(
  960|             id="validation.portfolio",
  961|             title="Portfolio Validation",
  962|             description="Run portfolio-level validation across all instruments and emit a consolidated report.",
  963|             category="Validation & Promotion",
  964|             mode="python-file",
  965|             script="src/governance/portfolio_validation.py",
  966|             args_schema=(
  967|                 ArgSpec("output",  flag="--output",  kind="str",   default="results/portfolio", help="Output directory for validation reports"),
  968|                 ArgSpec("capital", flag="--capital", kind="float", default=100000.0, min_val=1000.0, help="Starting capital for portfolio simulation"),
  969|             ),
  970|             artifacts=("results/portfolio/*.json",),
  971|         ),
  972|         CommandSpec(
  973|             id="promotion.promote_v2",
  974|             title="Promote v2",
  975|             description="Thin wrapper for v2 multi-instrument promotion — validate and write production config.",
  976|             category="Validation & Promotion",
  977|             mode="python-file",
  978|             script="scripts/governance/promote_v2.py",
  979|             args_schema=(
  980|                 ArgSpec("version",   flag="--version",   kind="str",  default="v2_multi_2026_04", help="Production version label"),
  981|                 ArgSpec("dry_run",   flag="--dry-run",   kind="bool", default=False, help="Validate only — do not write"),
  982|                 ArgSpec("config_id", flag="--config-id", kind="str",  default="multi_strategy_v2_2026_05", help="Config ID label for validation report"),
  983|             ),
  984|             artifacts=("configs/production/*.json", "configs/promotion_log.jsonl"),
  985|         ),
  986|         # ── Model Training (additional) ───────────────────────────────────────
  987|         CommandSpec(
  988|             id="training.train_bitnet",
  989|             title="Train BitNet",
  990|             description="Train legacy BitNet ternary model from M15 CSV data.",
  991|             category="Model Training",
  992|             mode="python-file",
  993|             script="scripts/training/train_bitnet.py",
  994|             args_schema=(
  995|                 ArgSpec("csv",    flag="--csv",    kind="list",  default=[], help="M15 CSV paths (space-separated)"),
  996|                 ArgSpec("epochs", flag="--epochs", kind="int",   default=300, min_val=1, max_val=5000, help="Training epochs"),
  997|                 ArgSpec("lr",     flag="--lr",     kind="float", default=0.001, min_val=1e-6, max_val=1.0, help="Learning rate"),
  998|                 ArgSpec("out",    flag="--out",    kind="str",   default="model.json", help="Output model JSON path"),
  999|             ),
 1000|             artifacts=("model.json", "models/bitnet/**/*.json"),
 1001|         ),
 1002|         # ── Multi-LLM Research Lane (plan initiation — no API call) ─────────
 1003|         CommandSpec(
 1004|             id="research.initiate_plan",
 1005|             title="Initiate Multi-LLM Research Plan",
 1006|             description=(
 1007|                 "Prepare model-separated PROPOSAL + plan-design PROMPT + curated CONTEXT_BUNDLE "
 1008|                 "(ERP docs only; no full-repo scan). Paste into grok/deepseek/gemini/claude/chatgpt. "
 1009|                 "Does not call LLM APIs."
 1010|             ),
 1011|             category="Validation & Promotion",
 1012|             mode="python-file",
 1013|             script="scripts/multi_llm/initiate_plan.py",
 1014|             args_schema=(
 1015|                 ArgSpec(
 1016|                     "model",
 1017|                     flag="--model",
 1018|                     kind="choice",
 1019|                     default="grok",
 1020|                     choices=("deepseek", "grok", "gemini", "claude", "chatgpt", "all"),
 1021|                     help="Target LLM for plan initiation",
 1022|                 ),
 1023|                 ArgSpec("cycle", flag="--cycle", kind="str", default="", help="Cycle id (empty=auto RC-timestamp)"),
 1024|                 ArgSpec("focus", flag="--focus", kind="str", default="", help="Optional plan focus"),
 1025|                 ArgSpec("no_ledger", flag="--no-ledger", kind="bool", default=False, help="Skip ledger append"),
 1026|             ),
 1027|             artifacts=(
 1028|                 "multi_llm/research_lane/proposals/**/PROPOSAL.md",
 1029|                 "multi_llm/research_lane/proposals/**/PROMPT_FOR_*.md",
 1030|                 "multi_llm/research_lane/proposals/**/CONTEXT_BUNDLE.md",
 1031|                 "multi_llm/research_lane/research_cycle_ledger.jsonl",
 1032|             ),
 1033|         ),
 1034|         # ── SITS (Script & Implementation Traceability) operator CLIs ───────
 1035|         CommandSpec(
 1036|             id="governance.script_census",
 1037|             title="Script Census (SITS)",
 1038|             description=(
 1039|                 "Discover scripts/** + root *.py and optionally merge path-stable SCR stubs "
 1040|                 "(inventory observe layer; no trading behavior)."
 1041|             ),
 1042|             category="Validation & Promotion",
 1043|             mode="python-file",
 1044|             script="scripts/analysis/script_census.py",
 1045|             args_schema=(
 1046|                 ArgSpec(
 1047|                     "write_stubs",
 1048|                     flag="--write-stubs",
 1049|                     kind="str",
 1050|                     default="",
 1051|                     help="If set, merge stubs to this path (e.g. docs/governance/script_registry_stubs.jsonl)",
 1052|                 ),
 1053|                 ArgSpec(
 1054|                     "json",
 1055|                     flag="--json",
 1056|                     kind="str",
 1057|                     default="",
 1058|                     help="Optional census summary JSON output path",
 1059|                 ),
 1060|             ),
 1061|             artifacts=(
 1062|                 "docs/governance/script_registry_stubs.jsonl",
 1063|                 "reports/script_census.LATEST.json",
 1064|             ),
 1065|         ),
 1066|         CommandSpec(
 1067|             id="governance.seed_script_registry",
 1068|             title="Seed Script Registry (SITS)",
 1069|             description=(
 1070|                 "Project stubs + overlays + CommandSpec reverse-map into data/script_registry.jsonl "
 1071|                 "(GENERATED; inventory authority only)."
 1072|             ),
 1073|             category="Validation & Promotion",
 1074|             mode="python-file",
 1075|             script="scripts/governance/seed_script_registry.py",
 1076|             args_schema=(
 1077|                 ArgSpec(
 1078|                     "stubs",
 1079|                     flag="--stubs",
 1080|                     kind="str",
 1081|                     default="docs/governance/script_registry_stubs.jsonl",
 1082|                     help="PRIMARY stubs JSONL path",
 1083|                 ),
 1084|                 ArgSpec(
 1085|                     "out",
 1086|                     flag="--out",
 1087|                     kind="str",
 1088|                     default="data/script_registry.jsonl",
 1089|                     help="Generated registry JSONL path",
 1090|                 ),
 1091|             ),
 1092|             artifacts=("data/script_registry.jsonl",),
 1093|         ),
 1094|         CommandSpec(
 1095|             id="governance.query_scripts",
 1096|             title="Query Script Registry (SITS)",
 1097|             description=(
 1098|                 "Query/filter the script inventory; --validate runs schema + path checks; "
 1099|                 "--canonical-gap lists ACTIVE CANONICAL_CLI missing CommandSpec linkage."
 1100|             ),
 1101|             category="Validation & Promotion",
 1102|             mode="python-file",
 1103|             script="scripts/governance/query_scripts.py",
 1104|             args_schema=(
 1105|                 ArgSpec("summary", flag="--summary", kind="bool", default=True, help="Print summary JSON"),
 1106|                 ArgSpec("validate", flag="--validate", kind="bool", default=False, help="Schema/path validation"),
 1107|                 ArgSpec(
 1108|                     "canonical_gap",
 1109|                     flag="--canonical-gap",
 1110|                     kind="bool",
 1111|                     default=False,
 1112|                     help="ACTIVE CANONICAL_CLI without control_plane_id / allowlist",
 1113|                 ),
 1114|                 ArgSpec(
 1115|                     "missing_impl",
 1116|                     flag="--missing-impl",
 1117|                     kind="bool",
 1118|                     default=False,
 1119|                     help="logic_in_script without valid promotion plan",
 1120|                 ),
 1121|             ),
 1122|             artifacts=("data/script_registry.jsonl",),
 1123|         ),
 1124| 
 1125|         CommandSpec(
 1126|             id="knowledge.rag_index",
 1127|             title="Truth-tier RAG index",
 1128|             description=(
 1129|                 "Build or query the truth-tier lexical RAG index (DuckDB/Parquet). "
 1130|                 "Surfaces CURRENT/INTENDED/RECORDED divergence; never blends tiers."
 1131|             ),
 1132|             category="Research & Analysis",
 1133|             mode="python-file",
 1134|             script="scripts/rag_index.py",
 1135|             args_schema=(
 1136|                 ArgSpec("rebuild", flag="--rebuild", kind="bool", default=False, help="Full rebuild"),
 1137|             ),
 1138|             artifacts=("data/rag/chunks.jsonl", "data/rag/postings.jsonl", "data/rag/index_manifest.json"),
 1139|         ),
 1140|     )
 1141|     enriched: list[CommandSpec] = []
 1142|     for spec in specs:
 1143|         enriched.append(
 1144|             replace(
 1145|                 spec,
 1146|                 workflow_stage=_WORKFLOW_STAGE_BY_COMMAND.get(spec.id, spec.category),
 1147|                 quickstart_notes=_QUICKSTART_NOTES_BY_COMMAND.get(spec.id, ()),
 1148|                 recommended_next_command_ids=_RECOMMENDED_NEXT_BY_COMMAND.get(spec.id, ()),
 1149|             )
 1150|         )
 1151|     return tuple(enriched)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- agent.groq_client:GroqClient._circuit_open  src/agent/groq_client.py:167  `def _circuit_open(self) -> bool:`
- agent.groq_client:_append_request_log  src/agent/groq_client.py:136  `def _append_request_log(record: dict) -> None:`  - Fire-and-forget JSONL append; never raises.
- agent.groq_client:_now_iso  src/agent/groq_client.py:83  `def _now_iso() -> str:`
- agent.groq_client:_short_hash  src/agent/groq_client.py:87  `def _short_hash(s: str) -> str:`
- agent.groq_client:GroqClient._key_present  src/agent/groq_client.py:170  `def _key_present(self) -> bool:`
- agent.groq_client:redact  src/agent/groq_client.py:127  `def redact(text: str, patterns: Iterable[str] = _DEFAULT_REDACT) -> str:`  - Mask secret values in any prompt before logging or send.
TRIVIAL (omitted, <= 4 lines): _hash16

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], control_plane.cp_types.ArgSpec, control_plane.cp_types.CommandSpec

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


============================== PACKET C-0077 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0077 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [charts.chart_api] (authority: src/charts/chart_api.py module docstring; CLAUDE.md 6.5)
  - Read-only payload builder for the dashboard Trade Chart tab; pure orchestration of already-governed libraries; descriptive/UI only - no economic claim, no G001.
  - Every failure mode fails CLOSED and VISIBLY (missing run, unbound corpus, ...) - the F-079/F-083/F-085 silent-gap class must not recur.
  [charts.chart_series] (authority: src/charts/chart_series.py module docstring)
  - Pure series builder; the series file is the AUTHORITY for a chart export, the PNG is a view of it.
  - Timeframe ladder is DELEGATED: M15/H1/H4/D1 via research.resample.resample (causal: drops the trailing partial bucket, never fabricates candles across gaps); W1/MN1 via features.calendar_periods.aggregate_calendar.
  [charts.resolver_overlay] (authority: src/charts/resolver_overlay.py module docstring; F-069)
  - Precomputes and caches the CRTStateResolver per-bar track. It is a DIFFERENT CONSTRUCTION from the engine (spine) track in charts.crt_overlay (F-069), so callers must present them as two ribbons, not one measurement.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_base_cached -> load_base_candles -> build_config_pin [i] -> _parse_iso [i] -> _resolver_states_full [i] -> load_cached_track -> to_timeframe [i] -> downsample_states [i]
- Called from: charts.chart_api:_read_event_pins, charts.chart_api:_read_trades, charts.chart_api:chart_payload, scripts.analysis.render_chart:main

CODE (only these functions are under review; STUBS are context only)
### charts.chart_api:_load_base_cached  (src/charts/chart_api.py:57-71)
   57| def _load_base_cached(path: Path, instrument: str) -> tuple[list, Optional[str]]:
   58|     """Load the base M15 corpus once per (path, mtime, size). Returns (bars, error)."""
   59|     key = _cache_key(path)
   60|     if key is None:
   61|         return [], f"corpus not found: {path}"
   62|     if key in _CANDLE_CACHE:
   63|         return _CANDLE_CACHE[key], None
   64|     try:
   65|         bars = cs.load_base_candles(path, instrument)
   66|     except Exception as exc:                                       # noqa: BLE001
   67|         return [], f"corpus load failed ({type(exc).__name__}: {exc})"
   68|     if len(_CANDLE_CACHE) >= _CACHE_MAX_ENTRIES:
   69|         _CANDLE_CACHE.pop(next(iter(_CANDLE_CACHE)))
   70|     _CANDLE_CACHE[key] = bars
   71|     return bars, None

### charts.chart_series:load_base_candles  (src/charts/chart_series.py:105-112)
  105| def load_base_candles(csv_path: str | Path, instrument: str) -> list[Candle]:
  106|     """Stream the M15 base corpus through the governed loader.
  107| 
  108|     Goes through `CandleLoader`, NOT a bare csv read, so the XAUUSD fail-closed identity
  109|     guard (`guard_xauusd_csv_path`: path + sha256 + rows + range) stays on the load path.
  110|     """
  111|     from runtime.backtest_v2 import CandleLoader
  112|     return list(CandleLoader(str(csv_path), instrument).stream())

### charts.chart_series:build_config_pin  (src/charts/chart_series.py:179-241)
  179| def build_config_pin(
  180|     instrument: str, csv_path: str | Path, *,
  181|     run_config_version: str | None = None,
  182|     run_htf_clock_basis: str | None = None,
  183|     run_htf_candles_per_range: int | None = None,
  184| ) -> dict:
  185|     """ACTIVE_VERSION + config hash + corpus identity, PLUS (G4, 2026-09-10) the
  186|     displayed RUN's own recorded config provenance.
  187| 
  188|     `active_version` is read live from `configs/production/ACTIVE_VERSION` — it answers
  189|     "what config governs the system right now", nothing more. It is NOT the config that
  190|     produced the states this chart is drawing when the run predates a later config change
  191|     (an archived run's `events.jsonl` records CRT states under whatever config was active
  192|     when it ran). The `run_*` fields carry THAT run's own `summary.json` values instead —
  193|     callers pass them explicitly (this function does no run resolution of its own) so a
  194|     stale legend reads as `active_version != run_config_version` rather than silently
  195|     implying the current config governs archived states.
  196| 
  197|     Best-effort per field, but every field records WHY it is absent rather than silently
  198|     omitting itself — an unresolved pin must be visible, not invisible (the silent-gap
  199|     class of F-079/F-083/F-085).
  200|     """
  201|     pin: dict = {
  202|         "active_version": None,
  203|         "config_hash": None,
  204|         "corpus_path": str(csv_path).replace("\\", "/"),
  205|         "corpus_sha256": None,
  206|         "instrument": instrument,
  207|         "timestamp_clock": "UTC",
  208|         "clock_id": None,
  209|         "run_config_version": run_config_version,
  210|         "run_htf_clock_basis": run_htf_clock_basis,
  211|         "run_htf_candles_per_range": run_htf_candles_per_range,
  212|     }
  213|     try:
  214|         from config_layer.production_config import get_active_version
  215|         pin["active_version"] = get_active_version()
  216|     except Exception as exc:                                    # noqa: BLE001
  217|         pin["active_version"] = f"UNRESOLVED: {exc}"
  218|     try:
  219|         from config_layer.production_config import get_prod_metadata
  220|         pin["config_hash"] = get_prod_metadata().get("config_hash")
  221|     except Exception as exc:                                    # noqa: BLE001
  222|         pin["config_hash"] = f"UNRESOLVED: {exc}"
  223|     try:
  224|         from data_ingestion.corpus_store import load as _corpus_load   # CH-corpus-ssot
  225| 
  226|         _c = _corpus_load(csv_path, instrument, sequence_check=False)
  227|         pin["corpus_sha256"] = _c.sha256
  228|         pin["dataset_id"] = _c.dataset_id
  229|     except Exception as exc:                                    # noqa: BLE001
  230|         pin["corpus_sha256"] = f"UNRESOLVED: {exc}"
  231|     # Clock contract: bars are canonical UTC (the corpus SSOT normalized the declared source
  232|     # clock once); the legend names that. Raw broker stamps remain available as
  233|     # `source_timestamp` on the SSOT frame for comparison with broker-time screenshots.
  234|     try:
  235|         from data_ingestion.corpus_store import load as _corpus_load2
  236| 
  237|         _c2 = _corpus_load2(csv_path, instrument, sequence_check=False)
  238|         pin["clock_id"] = _c2.clock.clock_id if _c2.clock else None
  239|     except Exception as exc:                                    # noqa: BLE001
  240|         pin["clock_id"] = f"UNRESOLVED: {exc}"
  241|     return pin

### charts.chart_api:_parse_iso  (src/charts/chart_api.py:115-121)
  115| def _parse_iso(raw: Optional[str]) -> Optional[datetime]:
  116|     if not raw:
  117|         return None
  118|     try:
  119|         return datetime.fromisoformat(raw)
  120|     except ValueError:
  121|         return None

### charts.chart_api:_resolver_states_full  (src/charts/chart_api.py:199-214)
  199| def _resolver_states_full(instrument: str, corpus_sha: Optional[str],
  200|                            base_ts: list) -> tuple[list[str], str, int]:
  201|     """Per-base-bar resolver states (aligned to `base_ts`) plus source + transition count.
  202| 
  203|     Serves a precomputed cache ONLY if it matches this exact corpus sha256 — never computed
  204|     in-request (a multi-minute FeaturePipeline + resolver pass). Degrades to an all-
  205|     UNAVAILABLE track on any miss, matching `charts.crt_overlay`'s discipline.
  206|     """
  207|     try:
  208|         from charts.resolver_overlay import load_cached_track
  209|     except Exception as exc:                                       # noqa: BLE001
  210|         return ([RESOLVER_UNAVAILABLE_FALLBACK] * len(base_ts),
  211|                 f"UNAVAILABLE:resolver_overlay import failed ({exc})", 0)
  212| 
  213|     result = load_cached_track(instrument, corpus_sha, base_ts)
  214|     return (result.states, result.source, result.transitions)

### charts.resolver_overlay:load_cached_track  (src/charts/resolver_overlay.py:229-275)
  229| def load_cached_track(
  230|     instrument: str,
  231|     corpus_sha256: Optional[str],
  232|     base_ts: Sequence[datetime],
  233|     variant: str = DEFAULT_VARIANT,
  234| ) -> ResolverCacheResult:
  235|     """Read a cached resolver track and align it onto `base_ts` BY TIMESTAMP.
  236| 
  237|     Never computes — a missing or sha-mismatched cache degrades honestly rather than
  238|     blocking the request or fabricating a state (same discipline as `crt_overlay`).
  239|     """
  240|     n = len(base_ts)
  241|     if not corpus_sha256:
  242|         return ResolverCacheResult("not_cached", [RESOLVER_UNAVAILABLE] * n,
  243|                                     "UNAVAILABLE:no_corpus_sha", 0)
  244| 
  245|     out_dir = cache_dir(instrument, corpus_sha256, variant)
  246|     meta_path = out_dir / "meta.json"
  247|     states_path = out_dir / "states.csv"
  248|     if not meta_path.exists() or not states_path.exists():
  249|         return ResolverCacheResult("not_cached", [RESOLVER_UNAVAILABLE] * n,
  250|                                     "UNAVAILABLE:not_cached", 0)
  251| 
  252|     try:
  253|         meta = json.loads(meta_path.read_text(encoding="utf-8"))
  254|     except Exception as exc:                                       # noqa: BLE001
  255|         return ResolverCacheResult("error", [RESOLVER_UNAVAILABLE] * n,
  256|                                     f"UNAVAILABLE:meta_unreadable ({exc})", 0)
  257| 
  258|     if meta.get("corpus_sha256") != corpus_sha256:
  259|         return ResolverCacheResult("stale_cache", [RESOLVER_UNAVAILABLE] * n,
  260|                                     "UNAVAILABLE:stale_cache", 0,
  261|                                     detail=f"cached={meta.get('corpus_sha256')} requested={corpus_sha256}")
  262| 
  263|     by_ts: dict[str, str] = {}
  264|     try:
  265|         with open(states_path, "r", newline="", encoding="utf-8") as f:
  266|             for row in _csv.DictReader(f):
  267|                 by_ts[row["timestamp"]] = row["state"]
  268|     except Exception as exc:                                       # noqa: BLE001
  269|         return ResolverCacheResult("error", [RESOLVER_UNAVAILABLE] * n,
  270|                                     f"UNAVAILABLE:states_unreadable ({exc})", 0)
  271| 
  272|     aligned = [by_ts.get(ts.isoformat(), RESOLVER_UNAVAILABLE) for ts in base_ts]
  273|     transitions = sum(1 for i in range(1, n) if aligned[i] != aligned[i - 1]) if n else 0
  274|     variant_id = meta.get("variant_id") or meta.get("variant") or variant
  275|     return ResolverCacheResult("ok", aligned, f"RESOLVED:{variant_id}", transitions, variant_id)

### charts.chart_series:to_timeframe  (src/charts/chart_series.py:115-125)
  115| def to_timeframe(base: Sequence[Candle], timeframe: str, calendar=None) -> list[Candle]:
  116|     """Aggregate M15 `base` (canonical UTC) to `timeframe`. M15 is a pass-through copy.
  117|     `calendar`: the instrument's market calendar (features.market_calendar); None = UTC grid."""
  118|     if timeframe not in TIMEFRAMES:
  119|         raise ValueError(
  120|             f"unsupported timeframe {timeframe!r} (expected {list(TIMEFRAMES)})")
  121|     if timeframe == "M15":
  122|         return list(base)
  123|     if timeframe in _RESAMPLE_RULES:
  124|         return resample(list(base), timeframe, calendar)
  125|     return aggregate_calendar(list(base), timeframe, calendar)

### charts.chart_series:downsample_states  (src/charts/chart_series.py:128-155)
  128| def downsample_states(
  129|     base: Sequence[Candle],
  130|     base_states: Sequence[str],
  131|     htf: Sequence[Candle],
  132|     timeframe: str,
  133|     calendar=None,
  134| ) -> list[str]:
  135|     """Project per-M15 CRT states onto `htf` bars: state as of each bucket's LAST child.
  136| 
  137|     Causal by construction — a bucket's colour is the state once the bucket has closed,
  138|     never a state from a later bucket. Buckets with no resolved child fall back to
  139|     CRT_UNAVAILABLE rather than borrowing a neighbour's state.
  140|     """
  141|     if timeframe == "M15":
  142|         return list(base_states)
  143| 
  144|     if timeframe in _RESAMPLE_RULES:
  145|         def key(ts: datetime):
  146|             return bucket_floor(ts, timeframe, calendar)
  147|     else:
  148|         def key(ts: datetime):
  149|             return period_key(ts, timeframe, calendar)
  150| 
  151|     last_by_bucket: dict = {}
  152|     for c, s in zip(base, base_states):
  153|         last_by_bucket[key(c.timestamp)] = s
  154| 
  155|     return [last_by_bucket.get(key(h.timestamp), CRT_UNAVAILABLE) for h in htf]
STUBS (callees outside this flow - signature + first docstring line only)
- charts.chart_api:_cache_key  src/charts/chart_api.py:49  `def _cache_key(path: Path) -> Optional[tuple]:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- charts.resolver_overlay:cache_dir  src/charts/resolver_overlay.py:49  `def cache_dir(instrument: str, corpus_sha256: str, variant: str = DEFAULT_VARIANT) -> Path:`
- research.resample:resample  src/research/resample.py:134  `def resample(candles: list[Candle], rule: str, calendar=None) -> list[Candle]:`  - Aggregate chronologically-ordered `candles` into `rule` ({"M15","H1","H4"}) candles.
- features.calendar_periods:aggregate_calendar  src/features/calendar_periods.py:200  `def aggregate_calendar(candles: "Sequence[Candle]", rule: str, calendar=None) -> "list[Candle]":`  - Aggregate chronologically-ordered `candles` into `rule` ∈ {"W1", "MN1"} parent candles.
- research.resample:bucket_floor  src/research/resample.py:95  `def bucket_floor(ts, rule: str, calendar=None):`  - Bucket start of `ts` under `rule` — the one public floor for all supported rules.
- features.calendar_periods:period_key  src/features/calendar_periods.py:144  `def period_key(ts: datetime, rule: str, calendar=None):`  - Unified bucket key for ANY supported rule (hour-grid or calendar).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.stream[2]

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


============================== PACKET C-0079 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0079 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.run_trace_api] (authority: src/control_plane/run_trace_api.py module docstring)
  - Read-only API behind the Live Run Trace page: reads <root>/<run_id>/manifest.json and <INSTR>_bar_structure.jsonl (live runs from JSONL, parquet after close when present).
  [charts.chart_api] (authority: src/charts/chart_api.py module docstring; CLAUDE.md 6.5)
  - Read-only payload builder for the dashboard Trade Chart tab; pure orchestration of already-governed libraries; descriptive/UI only - no economic claim, no G001.
  - Every failure mode fails CLOSED and VISIBLY (missing run, unbound corpus, ...) - the F-079/F-083/F-085 silent-gap class must not recur.
  [charts.chart_series] (authority: src/charts/chart_series.py module docstring)
  - Pure series builder; the series file is the AUTHORITY for a chart export, the PNG is a view of it.
  - Timeframe ladder is DELEGATED: M15/H1/H4/D1 via research.resample.resample (causal: drops the trailing partial bucket, never fabricates candles across gaps); W1/MN1 via features.calendar_periods.aggregate_calendar.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): slice_window -> _read_trades [i] -> _safe_float -> _read_event_pins [i] -> _find_gap_bands [i] -> list_runs [i] -> _root -> run_meta [i]
- Called from: charts.chart_api:chart_payload, control_plane.run_trace_api:_run_dir, control_plane.server:create_handler, scripts.analysis.render_chart:main

CODE (only these functions are under review; STUBS are context only)
### charts.chart_series:slice_window  (src/charts/chart_series.py:158-167)
  158| def slice_window(
  159|     bars: Sequence[Candle],
  160|     start: Optional[datetime] = None,
  161|     end: Optional[datetime] = None,
  162| ) -> tuple[list[Candle], list[int]]:
  163|     """Inclusive [start, end] window. Returns (bars, original indices)."""
  164|     idx = [i for i, c in enumerate(bars)
  165|            if (start is None or c.timestamp >= start)
  166|            and (end is None or c.timestamp <= end)]
  167|     return [bars[i] for i in idx], idx

### charts.chart_api:_read_trades  (src/charts/chart_api.py:124-151)
  124| def _read_trades(trades_path: Path, instrument: str,
  125|                   start: Optional[datetime], end: Optional[datetime]) -> list[dict]:
  126|     if not trades_path.exists():
  127|         return []
  128|     out: list[dict] = []
  129|     with open(trades_path, newline="", encoding="utf-8") as f:
  130|         for row in csv.DictReader(f):
  131|             opened = _parse_iso(row.get("opened_at"))
  132|             if opened is None:
  133|                 continue
  134|             if start is not None and opened < start:
  135|                 continue
  136|             if end is not None and opened > end:
  137|                 continue
  138|             out.append({
  139|                 "trade_id":    row.get("trade_id"),
  140|                 "direction":   row.get("direction"),
  141|                 "opened_at":   row.get("opened_at"),
  142|                 "closed_at":   row.get("closed_at"),
  143|                 "entry_fill":  _safe_float(row.get("entry_fill")),
  144|                 "sl":          _safe_float(row.get("sl")),
  145|                 "tp1":         _safe_float(row.get("tp1")),
  146|                 "tp2":         _safe_float(row.get("tp2")),
  147|                 "exit_fill":   _safe_float(row.get("exit_fill")),
  148|                 "exit_reason": row.get("exit_reason"),
  149|                 "pnl_rr_net":  _safe_float(row.get("pnl_rr_net")),
  150|             })
  151|     return out

### charts.chart_api:_safe_float  (src/charts/chart_api.py:154-160)
  154| def _safe_float(v: Any) -> Optional[float]:
  155|     if v in (None, ""):
  156|         return None
  157|     try:
  158|         return float(v)
  159|     except (TypeError, ValueError):
  160|         return None

### charts.chart_api:_read_event_pins  (src/charts/chart_api.py:163-193)
  163| def _read_event_pins(events_path: Path,
  164|                       start: Optional[datetime], end: Optional[datetime]) -> list[dict]:
  165|     if not events_path.exists():
  166|         return []
  167|     out: list[dict] = []
  168|     with open(events_path, "r", encoding="utf-8") as f:
  169|         for line in f:
  170|             line = line.strip()
  171|             if not line or not any(k in line for k in _STATE_EVENT_KINDS):
  172|                 continue
  173|             try:
  174|                 rec = json.loads(line)
  175|             except json.JSONDecodeError:
  176|                 continue
  177|             if rec.get("event") not in _STATE_EVENT_KINDS:
  178|                 continue
  179|             ts = _parse_iso(rec.get("timestamp"))
  180|             if ts is None:
  181|                 continue
  182|             if start is not None and ts < start:
  183|                 continue
  184|             if end is not None and ts > end:
  185|                 continue
  186|             out.append({
  187|                 "event":     rec.get("event"),
  188|                 "timestamp": rec.get("timestamp"),
  189|                 "direction": rec.get("direction"),
  190|                 "price":     rec.get("price"),
  191|                 "reason":    rec.get("reason"),
  192|             })
  193|     return out

### charts.chart_api:_find_gap_bands  (src/charts/chart_api.py:96-112)
   96| def _find_gap_bands(bars: list, bar_minutes: float = 15.0, factor: float = 2.5) -> list[dict]:
   97|     """Consecutive-bar gaps wider than `factor`x the base cadence — a description for the
   98|     chart to shade, not a re-implementation of the dataset_integrity gap classifier (which
   99|     reports counts/pct, not windows)."""
  100|     out: list[dict] = []
  101|     if len(bars) < 2:
  102|         return out
  103|     threshold = bar_minutes * factor * 60.0
  104|     for i in range(1, len(bars)):
  105|         delta = (bars[i].timestamp - bars[i - 1].timestamp).total_seconds()
  106|         if delta > threshold:
  107|             out.append({
  108|                 "from": bars[i - 1].timestamp.isoformat(),
  109|                 "to": bars[i].timestamp.isoformat(),
  110|                 "span_minutes": round(delta / 60.0, 1),
  111|             })
  112|     return out

### control_plane.run_trace_api:list_runs  (src/control_plane/run_trace_api.py:49-73)
   49| def list_runs(root: Optional[Path] = None) -> dict:
   50|     """Every run with a manifest, newest first, without the (large) config block."""
   51|     runs = []
   52|     base = _root(root)
   53|     if base.is_dir():
   54|         for mp in base.glob("*/manifest.json"):
   55|             try:
   56|                 m = json.loads(mp.read_text(encoding="utf-8"))
   57|             except (OSError, json.JSONDecodeError):
   58|                 continue  # a manifest mid-replace is skipped this poll, not reported broken
   59|             ident = m.get("identity", {})
   60|             runs.append({
   61|                 "run_id": mp.parent.name,
   62|                 "status": m.get("status"),
   63|                 "instrument": ident.get("instrument"),
   64|                 "config_version": ident.get("config_version"),
   65|                 "rows": m.get("rows"),
   66|                 "corpus_rows": m.get("corpus_rows"),
   67|                 "started_at": m.get("started_at"),
   68|                 "finished_at": m.get("finished_at"),
   69|                 "features_in_rows": m.get("features_in_rows"),
   70|                 "parquet": bool((m.get("parquet") or {}).get("verified")),
   71|             })
   72|     runs.sort(key=lambda r: r.get("started_at") or "", reverse=True)
   73|     return {"root": str(base), "runs": runs}
STUBS (callees outside this flow - signature + first docstring line only)
- charts.chart_api:_parse_iso  src/charts/chart_api.py:115  `def _parse_iso(raw: Optional[str]) -> Optional[datetime]:`
- control_plane.run_trace_api:_run_dir  src/control_plane/run_trace_api.py:35  `def _run_dir(run_id: str, root: Optional[Path] = None) -> Path:`
- control_plane.run_trace_api:_load_manifest  src/control_plane/run_trace_api.py:45  `def _load_manifest(d: Path) -> dict:`
TRIVIAL (omitted, <= 4 lines): _root, run_meta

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


============================== PACKET C-0086#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0086#1/2 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
  [control_plane.code_context_extractor] (authority: src/control_plane/code_context_extractor.py module docstring)
  - AST-based extraction of the functions/classes likely executed in a run, from (1) the main script path in command_line (all top-level symbols) and (2) file paths in stdout/stderr tracebacks (only the hit functions). Pure stdlib, no src.* imports.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ast_symbols -> _symbols_hitting_line [i] -> _find_script_path [i] -> ControlPlaneAPI.trading_dashboard_html [i] -> TradingDashboardAPI.model_versions_payload [i] -> TradingDashboardAPI._gaussian_model_version -> TradingDashboardAPI._zone_gate_version -> TradingDashboardAPI._rr_model_version
- Called from: control_plane.code_context_extractor:extract_code_context, control_plane.server:create_handler
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:ControlPlaneAPI.trading_dashboard_html  (src/control_plane/server.py:995-1586)  [WINDOW 995-1344 of a 592-line function: names defined above line 995 are out of view - list them under Need to see, do not guess]
  995|     def trading_dashboard_html(self) -> str:  # noqa: C901  (long but self-contained)
  996|         return """<!doctype html>
  997| <html lang="en">
  998| <head>
  999|   <meta charset="utf-8"/>
 1000|   <meta name="viewport" content="width=device-width,initial-scale=1"/>
 1001|   <title>CRT Trading Dashboard</title>
 1002|   <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
 1003|   <style>
 1004|     :root{--bg:#0f1724;--panel:#122033;--line:#23364e;--text:#e6edf7;
 1005|       --muted:#9fb0c8;--accent:#0ea5a3;--warn:#f59e0b;--ok:#22c55e;--bad:#ef4444}
 1006|     *{box-sizing:border-box}
 1007|     body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--text);font-size:14px}
 1008|     a{color:var(--accent)}
 1009|     header{padding:12px 18px;border-bottom:1px solid var(--line);display:flex;
 1010|       justify-content:space-between;align-items:center;background:rgba(0,0,0,.2)}
 1011|     header h1{margin:0;font-size:17px}
 1012|     .back{font-size:13px;color:var(--accent);text-decoration:none;
 1013|       padding:5px 10px;border:1px solid var(--accent);border-radius:6px}
 1014|     .back:hover{background:rgba(14,165,163,.12)}
 1015|     nav.tabs{display:flex;gap:0;border-bottom:1px solid var(--line);
 1016|       padding:0 18px;background:rgba(0,0,0,.1)}
 1017|     nav.tabs button{background:none;border:none;color:var(--muted);padding:10px 16px;
 1018|       cursor:pointer;font-size:13px;border-bottom:2px solid transparent;margin-bottom:-1px}
 1019|     nav.tabs button.active{color:var(--accent);border-bottom-color:var(--accent)}
 1020|     nav.tabs button:hover{color:var(--text)}
 1021|     .tab-content{display:none;padding:18px}
 1022|     .tab-content.active{display:block}
 1023|     .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;
 1024|       padding:16px;margin-bottom:14px}
 1025|     .card h3{margin:0 0 12px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em}
 1026|     .stat-row{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:14px}
 1027|     .stat{background:var(--panel);border:1px solid var(--line);border-radius:8px;
 1028|       padding:10px 16px;min-width:160px}
 1029|     .stat .label{font-size:11px;color:var(--muted);margin-bottom:4px}
 1030|     .stat .value{font-size:18px;font-weight:600}
 1031|     .stat-sub{font-size:10px;color:var(--muted);margin-top:3px}
 1032|     .badge{display:inline-block;padding:2px 8px;border-radius:4px;font-size:12px;font-weight:600}
 1033|     .badge.ok{background:rgba(34,197,94,.15);color:var(--ok)}
 1034|     .badge.bad{background:rgba(239,68,68,.15);color:var(--bad)}
 1035|     .badge.warn{background:rgba(245,158,11,.15);color:var(--warn)}
 1036|     table{width:100%;border-collapse:collapse;font-size:13px}
 1037|     th{text-align:left;padding:8px 10px;color:var(--muted);font-weight:500;
 1038|       border-bottom:1px solid var(--line);font-size:12px}
 1039|     td{padding:7px 10px;border-bottom:1px solid rgba(35,54,78,.5)}
 1040|     tr:hover td{background:rgba(14,165,163,.04)}
 1041|     tr.active-row td{background:rgba(14,165,163,.08);border-left:3px solid var(--accent)}
 1042|     .corr-ok{color:var(--ok)} .corr-warn{color:var(--warn)} .corr-bad{color:var(--bad)}
 1043|     .pnl-pos{color:var(--ok)} .pnl-neg{color:var(--bad)}
 1044|     .verdict-ok{color:var(--ok)} .verdict-warn{color:var(--warn)} .verdict-bad{color:var(--bad)}
 1045|     .btn{padding:4px 10px;background:var(--accent);color:#000;border:none;border-radius:5px;
 1046|       cursor:pointer;font-size:12px;font-weight:600}
 1047|     .btn:hover{opacity:.85} .btn:disabled{opacity:.4;cursor:default}
 1048|     .btn-sm{padding:3px 8px;background:rgba(14,165,163,.15);color:var(--accent);
 1049|       border:1px solid var(--accent);border-radius:5px;cursor:pointer;font-size:12px}
 1050|     .btn-sm:hover{background:rgba(14,165,163,.28)} .btn-sm:disabled{opacity:.4;cursor:default}
 1051|     .filters{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
 1052|     .filters select,.filters input{background:var(--panel);border:1px solid var(--line);
 1053|       color:var(--text);padding:5px 8px;border-radius:6px;font-size:13px}
 1054|     .pagination{display:flex;gap:6px;align-items:center;margin-top:10px;font-size:13px}
 1055|     .pagination span{color:var(--muted)}
 1056|     .chart-wrap{position:relative;height:240px;margin-top:16px}
 1057|     .error-banner{background:rgba(239,68,68,.12);border:1px solid var(--bad);
 1058|       color:var(--bad);padding:8px 12px;border-radius:6px;margin-bottom:12px;font-size:13px}
 1059|     .loading{color:var(--muted);font-size:13px;padding:16px 0}
 1060|   </style>
 1061| </head>
 1062| <body>
 1063| <header>
 1064|   <h1>CRT Trading Dashboard</h1>
 1065|   <a href="/" class="back">&#8592; Control Plane</a>
 1066| </header>
 1067| 
 1068| <nav class="tabs">
 1069|   <button class="tab active" data-tab="status">Status</button>
 1070|   <button class="tab" data-tab="models">Models</button>
 1071|   <button class="tab" data-tab="opportunities">Opportunities</button>
 1072|   <button class="tab" data-tab="trades">Trades</button>
 1073|   <button class="tab" data-tab="backtests">Backtests</button>
 1074| </nav>
 1075| 
 1076| <!-- ═══════════════════════ STATUS TAB ═══════════════════════ -->
 1077| <div id="tab-status" class="tab-content active">
 1078|   <div id="status-error"></div>
 1079|   <div class="stat-row" id="status-stats">
 1080|     <div class="stat"><div class="label">Active Config</div><div class="value" id="s-config" style="font-size:13px">…</div></div>
 1081|     <div class="stat"><div class="label">Active Model</div><div class="value" id="s-model" style="font-size:14px">…</div></div>
 1082|     <div class="stat"><div class="label">Model Corr</div><div class="value" id="s-corr">…</div></div>
 1083|     <div class="stat"><div class="label">Kill Switch</div><div class="value" id="s-ks">…</div></div>
 1084|     <div class="stat"><div class="label">Trades (24h)</div><div class="value" id="s-trades">…</div></div>
 1085|   </div>
 1086|   <!-- ── Active Model Versions ──────────────────────────────── -->
 1087|   <div style="margin:16px 0 8px;font-size:11px;font-weight:600;color:var(--muted);
 1088|               text-transform:uppercase;letter-spacing:.08em">
 1089|     Active Model Versions (used in backtest)
 1090|   </div>
 1091|   <div id="mv-grid" style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:18px">
 1092|     <div class="stat" id="mv-gaussian">
 1093|       <div class="label">Gaussian</div>
 1094|       <div class="value" id="mv-g-version" style="font-size:14px">…</div>
 1095|       <div class="stat-sub" id="mv-g-meta"></div>
 1096|     </div>
 1097|     <div class="stat" id="mv-zonegate">
 1098|       <div class="label">Zone Gate</div>
 1099|       <div class="value" id="mv-z-version" style="font-size:14px">…</div>
 1100|       <div class="stat-sub" id="mv-z-meta"></div>
 1101|     </div>
 1102|     <div class="stat" id="mv-rr">
 1103|       <div class="label">RR Miner</div>
 1104|       <div class="value" id="mv-r-version" style="font-size:14px">…</div>
 1105|       <div class="stat-sub" id="mv-r-meta"></div>
 1106|     </div>
 1107|     <div class="stat" id="mv-tradenet">
 1108|       <div class="label">TradeNet</div>
 1109|       <div class="value" id="mv-t-version" style="font-size:14px">…</div>
 1110|       <div class="stat-sub" id="mv-t-meta"></div>
 1111|     </div>
 1112|   </div>
 1113|   <div class="stat-row">
 1114|     <div class="stat" style="cursor:pointer" onclick="switchTab('models')">
 1115|       <div class="label">&#8594; Model Registry</div>
 1116|       <div class="value" style="font-size:13px;color:var(--accent)">View all models</div>
 1117|     </div>
 1118|     <div class="stat" style="cursor:pointer" onclick="switchTab('opportunities')">
 1119|       <div class="label">&#8594; Opportunity Explorer</div>
 1120|       <div class="value" style="font-size:13px;color:var(--accent)">Browse signals</div>
 1121|     </div>
 1122|     <div class="stat" style="cursor:pointer" onclick="switchTab('trades')">
 1123|       <div class="label">&#8594; Trade Journal</div>
 1124|       <div class="value" style="font-size:13px;color:var(--accent)">View closed trades</div>
 1125|     </div>
 1126|   </div>
 1127| </div>
 1128| 
 1129| <!-- ═══════════════════════ MODELS TAB ══════════════════════ -->
 1130| <div id="tab-models" class="tab-content">
 1131|   <div id="models-error"></div>
 1132|   <div class="card">
 1133|     <h3>Gaussian Model Registry</h3>
 1134|     <div id="models-loading" class="loading">Loading…</div>
 1135|     <table id="models-table" style="display:none">
 1136|       <thead><tr>
 1137|         <th>Version</th><th>Corr</th><th>Cal.Error</th>
 1138|         <th>Train Samples</th><th>Trained At</th><th>Active</th><th>Action</th>
 1139|       </tr></thead>
 1140|       <tbody id="models-body"></tbody>
 1141|     </table>
 1142|   </div>
 1143| </div>
 1144| 
 1145| <!-- ═════════════════════ OPPORTUNITIES TAB ═════════════════ -->
 1146| <div id="tab-opportunities" class="tab-content">
 1147|   <div id="opp-error"></div>
 1148|   <div class="filters">
 1149|     <label style="color:var(--muted);font-size:12px">Instrument</label>
 1150|     <select id="opp-inst"></select>
 1151|     <label style="color:var(--muted);font-size:12px">Direction</label>
 1152|     <select id="opp-dir">
 1153|       <option value="">All</option><option value="long">Long</option><option value="short">Short</option>
 1154|     </select>
 1155|     <label style="color:var(--muted);font-size:12px">Outcome</label>
 1156|     <select id="opp-outcome">
 1157|       <option value="">All</option><option value="TP_HIT">TP Hit</option>
 1158|       <option value="SL_HIT">SL Hit</option><option value="TIMEOUT">Timeout</option>
 1159|     </select>
 1160|     <button class="btn-sm" onclick="loadOpportunities(1)">Apply</button>
 1161|   </div>
 1162|   <div class="card">
 1163|     <h3>Win Rate by Session</h3>
 1164|     <div class="chart-wrap"><canvas id="opp-chart"></canvas></div>
 1165|   </div>
 1166|   <div class="card">
 1167|     <h3>Opportunity Records</h3>
 1168|     <div id="opp-loading" class="loading">Loading…</div>
 1169|     <table id="opp-table" style="display:none">
 1170|       <thead><tr>
 1171|         <th>Timestamp</th><th>Direction</th><th>Outcome</th>
 1172|         <th>RR Achieved</th><th>Duration (c)</th><th>MFE</th><th>MAE</th>
 1173|       </tr></thead>
 1174|       <tbody id="opp-body"></tbody>
 1175|     </table>
 1176|     <div class="pagination">
 1177|       <button class="btn-sm" id="opp-prev" onclick="oppPage(-1)">&#8592; Prev</button>
 1178|       <span id="opp-page-info">–</span>
 1179|       <button class="btn-sm" id="opp-next" onclick="oppPage(1)">Next &#8594;</button>
 1180|     </div>
 1181|   </div>
 1182| </div>
 1183| 
 1184| <!-- ═══════════════════════ TRADES TAB ══════════════════════ -->
 1185| <div id="tab-trades" class="tab-content">
 1186|   <div id="trades-error"></div>
 1187|   <div class="filters">
 1188|     <label style="color:var(--muted);font-size:12px">Instrument</label>
 1189|     <select id="trades-inst"></select>
 1190|     <button class="btn-sm" onclick="loadTrades(1)">Apply</button>
 1191|   </div>
 1192|   <div class="card">
 1193|     <h3>Equity Curve</h3>
 1194|     <div class="chart-wrap" style="height:260px"><canvas id="equity-chart"></canvas></div>
 1195|   </div>
 1196|   <div class="card">
 1197|     <h3>Trade Journal</h3>
 1198|     <div id="trades-loading" class="loading">Loading…</div>
 1199|     <table id="trades-table" style="display:none">
 1200|       <thead><tr>
 1201|         <th>Trade ID</th><th>Opened At</th><th>Direction</th>
 1202|         <th>PnL (RR)</th><th>Exit Reason</th><th>Session</th><th>Capital After</th>
 1203|       </tr></thead>
 1204|       <tbody id="trades-body"></tbody>
 1205|     </table>
 1206|     <div class="pagination">
 1207|       <button class="btn-sm" id="trades-prev" onclick="tradesPage(-1)">&#8592; Prev</button>
 1208|       <span id="trades-page-info">–</span>
 1209|       <button class="btn-sm" id="trades-next" onclick="tradesPage(1)">Next &#8594;</button>
 1210|     </div>
 1211|   </div>
 1212| </div>
 1213| 
 1214| <!-- ══════════════════════ BACKTESTS TAB ════════════════════ -->
 1215| <div id="tab-backtests" class="tab-content">
 1216|   <div id="bt-error"></div>
 1217|   <div class="card">
 1218|     <h3>Phase-5 Calibration History</h3>
 1219|     <div id="bt-loading" class="loading">Loading…</div>
 1220|     <table id="bt-table" style="display:none">
 1221|       <thead><tr>
 1222|         <th>Version</th><th>N Samples</th><th>Corr</th><th>Cal.Error</th>
 1223|         <th>Verdict</th><th>Approved</th><th>Trained At</th>
 1224|       </tr></thead>
 1225|       <tbody id="bt-body"></tbody>
 1226|     </table>
 1227|   </div>
 1228| </div>
 1229| 
 1230| <script>
 1231| // ─── State ────────────────────────────────────────────────────────────────────
 1232| var oppPage_n = 1, trPage_n = 1;
 1233| var oppChartInst = null, eqChartInst = null;
 1234| var tabLoaded = {};
 1235| var SESSION_LABELS = {"1.0":"Asian","2.0":"London","3.0":"New York"};
 1236| 
 1237| // ─── Tab switching ────────────────────────────────────────────────────────────
 1238| function switchTab(name){
 1239|   document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
 1240|   document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
 1241|   document.querySelector('.tab[data-tab="'+name+'"]').classList.add('active');
 1242|   document.getElementById('tab-'+name).classList.add('active');
 1243|   if(!tabLoaded[name]){
 1244|     tabLoaded[name] = true;
 1245|     if(name==='models')      loadModels();
 1246|     if(name==='opportunities'){ loadInstruments('opp-inst', ()=>{ loadOppStats(); loadOpportunities(1); }); }
 1247|     if(name==='trades')      { loadInstruments('trades-inst', ()=>loadTrades(1)); }
 1248|     if(name==='backtests')   loadBacktests();
 1249|   }
 1250| }
 1251| document.querySelectorAll('.tab').forEach(b=>{
 1252|   b.onclick = ()=>switchTab(b.dataset.tab);
 1253| });
 1254| 
 1255| // ─── Helpers ──────────────────────────────────────────────────────────────────
 1256| function fmtFloat(v,d){ return (v==null)?'—':Number(v).toFixed(d||4); }
 1257| function fmtInt(v){ return (v==null)?'—':Number(v).toLocaleString(); }
 1258| function showError(id, msg){ var el=document.getElementById(id);
 1259|   if(el) el.innerHTML='<div class="error-banner">'+msg+'</div>'; }
 1260| function clearError(id){ var el=document.getElementById(id); if(el) el.innerHTML=''; }
 1261| 
 1262| function corrClass(v){
 1263|   if(v==null) return '';
 1264|   return v>=0.05?'corr-ok':v>=0.01?'corr-warn':'corr-bad';
 1265| }
 1266| function calClass(v){
 1267|   if(v==null) return '';
 1268|   return v<0.02?'corr-ok':v<0.05?'corr-warn':'corr-bad';
 1269| }
 1270| function verdictClass(s){
 1271|   if(!s) return '';
 1272|   s=s.toUpperCase();
 1273|   if(s.includes('APPROVED')||s.includes('PASS')) return 'verdict-ok';
 1274|   if(s.includes('REJECT')||s.includes('FAIL')) return 'verdict-bad';
 1275|   return 'verdict-warn';
 1276| }
 1277| 
 1278| // ─── Instruments ──────────────────────────────────────────────────────────────
 1279| function loadInstruments(selId, cb){
 1280|   fetch('/api/instruments').then(r=>r.json()).then(d=>{
 1281|     var sel=document.getElementById(selId);
 1282|     sel.innerHTML='';
 1283|     (d.instruments||['EURUSD']).forEach(i=>{
 1284|       var o=document.createElement('option'); o.value=i; o.textContent=i; sel.appendChild(o);
 1285|     });
 1286|     if(cb) cb();
 1287|   }).catch(e=>{ console.warn('instruments',e); if(cb) cb(); });
 1288| }
 1289| 
 1290| // ─── Status ───────────────────────────────────────────────────────────────────
 1291| function loadStatus(){
 1292|   clearError('status-error');
 1293|   fetch('/api/status').then(r=>r.json()).then(d=>{
 1294|     document.getElementById('s-config').textContent = d.active_config||'—';
 1295|     document.getElementById('s-model').textContent  = d.active_model_version||'none';
 1296|     document.getElementById('s-corr').textContent   = fmtFloat(d.active_model_corr);
 1297|     document.getElementById('s-trades').textContent = d.trades_last_24h||0;
 1298|     var ks=d.kill_switch||{};
 1299|     var ksEl=document.getElementById('s-ks');
 1300|     if(ks.tripped){
 1301|       ksEl.innerHTML='<span class="badge bad">TRIPPED ('+ks.trip_reason+')</span>';
 1302|     } else {
 1303|       ksEl.innerHTML='<span class="badge ok">SAFE</span>';
 1304|     }
 1305|   }).catch(e=>showError('status-error','Status fetch failed: '+e));
 1306|   loadModelVersions();
 1307| }
 1308| 
 1309| // ─── Model Versions (all 4) ───────────────────────────────────────────────────
 1310| function loadModelVersions(){
 1311|   fetch('/api/model_versions').then(r=>r.json()).then(d=>{
 1312|     var g=d.gaussian||{}, z=d.feature_cluster_similarity||{}, r=d.rr_model||{}, t=d.tradenet||{};
 1313| 
 1314|     // Gaussian
 1315|     document.getElementById('mv-g-version').textContent = g.version||'—';
 1316|     document.getElementById('mv-g-meta').textContent    =
 1317|       g.corr!=null ? 'corr '+Number(g.corr).toFixed(4) : (g.status||'');
 1318|     _mvStatus('mv-gaussian', g.status);
 1319| 
 1320|     // Zone Gate — prefer named version from registry; fallback to zone count
 1321|     document.getElementById('mv-z-version').textContent =
 1322|       z.version || (z.zone_count!=null ? z.zone_count+' zone'+(z.zone_count!==1?'s':'') : '—');
 1323|     document.getElementById('mv-z-meta').textContent =
 1324|       (z.zone_count!=null ? z.zone_count+' zones' : (z.schema_version||'')) +
 1325|       (z.total_versions>1 ? ' · '+z.total_versions+' ver' : '') +
 1326|       (z.trained_at ? ' · '+z.trained_at : (z.updated_at ? ' · '+z.updated_at : ''));
 1327|     _mvStatus('mv-zonegate', z.status);
 1328| 
 1329|     // RR Miner — prefer named version; fallback to sample count
 1330|     document.getElementById('mv-r-version').textContent =
 1331|       r.version || (r.n_samples!=null ? r.n_samples+' samples' : '—');
 1332|     document.getElementById('mv-r-meta').textContent =
 1333|       (r.n_samples!=null ? r.n_samples+' samples' : '') +
 1334|       (r.total_versions>1 ? ' · '+r.total_versions+' ver' : '') +
 1335|       (r.model_exists ? ' · model ok' : ' · no model');
 1336|     _mvStatus('mv-rr', r.status);
 1337| 
 1338|     // TradeNet
 1339|     document.getElementById('mv-t-version').textContent = t.version||'—';
 1340|     document.getElementById('mv-t-meta').textContent =
 1341|       (t.trained_at||'') +
 1342|       (t.total_versions ? ' · '+t.total_versions+' ver' : (t.count ? ' · '+t.count+' files' : ''));
 1343|     _mvStatus('mv-tradenet', t.status);
 1344|   }).catch(e=>console.warn('model_versions fetch failed:', e));
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.dashboard_api:_read_json  src/control_plane/dashboard_api.py:38  `def _read_json(path: Path) -> dict | list | None:`  - Read and parse a JSON file. Returns None on any error.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- control_plane.dashboard_api:TradingDashboardAPI._tradenet_version  src/control_plane/dashboard_api.py:462  `def _tradenet_version(self) -> dict[str, Any]:`
TRIVIAL (omitted, <= 4 lines): _symbols_hitting_line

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


============================== PACKET C-0086#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0086#2/2 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
  [control_plane.code_context_extractor] (authority: src/control_plane/code_context_extractor.py module docstring)
  - AST-based extraction of the functions/classes likely executed in a run, from (1) the main script path in command_line (all top-level symbols) and (2) file paths in stdout/stderr tracebacks (only the hit functions). Pure stdlib, no src.* imports.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ast_symbols -> _symbols_hitting_line [i] -> _find_script_path [i] -> ControlPlaneAPI.trading_dashboard_html [i] -> TradingDashboardAPI.model_versions_payload [i] -> TradingDashboardAPI._gaussian_model_version -> TradingDashboardAPI._zone_gate_version -> TradingDashboardAPI._rr_model_version
- Called from: control_plane.code_context_extractor:extract_code_context, control_plane.server:create_handler
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:ControlPlaneAPI.trading_dashboard_html  (src/control_plane/server.py:995-1586)  [WINDOW 1315-1586 of a 592-line function: names defined above line 1315 are out of view - list them under Need to see, do not guess]
  995|     def trading_dashboard_html(self) -> str:  # noqa: C901  (long but self-contained)
  996|         return """<!doctype html>
  997| <html lang="en">
  998| <head>
  999|   <meta charset="utf-8"/>
 1000|   <meta name="viewport" content="width=device-width,initial-scale=1"/>
 1001|   <title>CRT Trading Dashboard</title>
  ...
 1315|     document.getElementById('mv-g-version').textContent = g.version||'—';
 1316|     document.getElementById('mv-g-meta').textContent    =
 1317|       g.corr!=null ? 'corr '+Number(g.corr).toFixed(4) : (g.status||'');
 1318|     _mvStatus('mv-gaussian', g.status);
 1319| 
 1320|     // Zone Gate — prefer named version from registry; fallback to zone count
 1321|     document.getElementById('mv-z-version').textContent =
 1322|       z.version || (z.zone_count!=null ? z.zone_count+' zone'+(z.zone_count!==1?'s':'') : '—');
 1323|     document.getElementById('mv-z-meta').textContent =
 1324|       (z.zone_count!=null ? z.zone_count+' zones' : (z.schema_version||'')) +
 1325|       (z.total_versions>1 ? ' · '+z.total_versions+' ver' : '') +
 1326|       (z.trained_at ? ' · '+z.trained_at : (z.updated_at ? ' · '+z.updated_at : ''));
 1327|     _mvStatus('mv-zonegate', z.status);
 1328| 
 1329|     // RR Miner — prefer named version; fallback to sample count
 1330|     document.getElementById('mv-r-version').textContent =
 1331|       r.version || (r.n_samples!=null ? r.n_samples+' samples' : '—');
 1332|     document.getElementById('mv-r-meta').textContent =
 1333|       (r.n_samples!=null ? r.n_samples+' samples' : '') +
 1334|       (r.total_versions>1 ? ' · '+r.total_versions+' ver' : '') +
 1335|       (r.model_exists ? ' · model ok' : ' · no model');
 1336|     _mvStatus('mv-rr', r.status);
 1337| 
 1338|     // TradeNet
 1339|     document.getElementById('mv-t-version').textContent = t.version||'—';
 1340|     document.getElementById('mv-t-meta').textContent =
 1341|       (t.trained_at||'') +
 1342|       (t.total_versions ? ' · '+t.total_versions+' ver' : (t.count ? ' · '+t.count+' files' : ''));
 1343|     _mvStatus('mv-tradenet', t.status);
 1344|   }).catch(e=>console.warn('model_versions fetch failed:', e));
 1345| }
 1346| 
 1347| function _mvStatus(id, status){
 1348|   var el=document.getElementById(id); if(!el) return;
 1349|   el.style.borderLeft = (status==='active'||status==='ok')   ? '3px solid var(--ok)'   :
 1350|                         (status==='no-model'||status==='missing'||status==='empty') ?
 1351|                                                                 '3px solid var(--warn)' :
 1352|                                                                 '3px solid var(--line)';
 1353| }
 1354| 
 1355| // ─── Models ───────────────────────────────────────────────────────────────────
 1356| function loadModels(){
 1357|   clearError('models-error');
 1358|   document.getElementById('models-loading').style.display='block';
 1359|   document.getElementById('models-table').style.display='none';
 1360|   fetch('/api/models').then(r=>r.json()).then(d=>{
 1361|     document.getElementById('models-loading').style.display='none';
 1362|     if(d.error){ showError('models-error',d.error); return; }
 1363|     var tbody=document.getElementById('models-body');
 1364|     tbody.innerHTML='';
 1365|     (d.models||[]).forEach(m=>{
 1366|       var tr=document.createElement('tr');
 1367|       if(m.active) tr.classList.add('active-row');
 1368|       var corr=fmtFloat(m.corr_expected_rr);
 1369|       var cal=fmtFloat(m.calibration_error);
 1370|       var date=(m.trained_at||'').slice(0,10)||'—';
 1371|       var activeBadge=m.active?'<span class="badge ok">&#10003; Active</span>':'';
 1372|       var promoteBtn=m.active?
 1373|         '<button class="btn-sm" disabled>Active</button>':
 1374|         `<button class="btn-sm" onclick="promoteModel('${m.version}')">Promote</button>`;
 1375|       tr.innerHTML='<td>'+m.version+'</td>'+
 1376|         '<td class="'+corrClass(m.corr_expected_rr)+'">'+corr+'</td>'+
 1377|         '<td class="'+calClass(m.calibration_error)+'">'+cal+'</td>'+
 1378|         '<td>'+fmtInt(m.n_train)+'</td>'+
 1379|         '<td>'+date+'</td>'+
 1380|         '<td>'+activeBadge+'</td>'+
 1381|         '<td>'+promoteBtn+'</td>';
 1382|       tbody.appendChild(tr);
 1383|     });
 1384|     document.getElementById('models-table').style.display='';
 1385|   }).catch(e=>{
 1386|     document.getElementById('models-loading').style.display='none';
 1387|     showError('models-error','Models fetch failed: '+e);
 1388|   });
 1389| }
 1390| 
 1391| function promoteModel(version){
 1392|   if(!confirm('Promote model "'+version+'" as active?')) return;
 1393|   fetch('/api/promote_model',{method:'POST',
 1394|     headers:{'Content-Type':'application/json'},
 1395|     body:JSON.stringify({version:version})
 1396|   }).then(r=>r.json()).then(d=>{
 1397|     if(d.ok){ loadModels(); loadStatus(); }
 1398|     else alert('Promote failed: '+d.reason);
 1399|   }).catch(e=>alert('Error: '+e));
 1400| }
 1401| 
 1402| // ─── Opportunities ────────────────────────────────────────────────────────────
 1403| function loadOppStats(){
 1404|   var inst=document.getElementById('opp-inst').value||'EURUSD';
 1405|   fetch('/api/opportunity_stats?instrument='+inst).then(r=>r.json()).then(d=>{
 1406|     var labels=[], data=[];
 1407|     Object.entries(d.win_rate_by_session||{}).sort().forEach(([k,v])=>{
 1408|       labels.push(SESSION_LABELS[k]||('Sess '+k));
 1409|       data.push(Math.round(v*1000)/10);
 1410|     });
 1411|     if(oppChartInst){ oppChartInst.destroy(); oppChartInst=null; }
 1412|     var ctx=document.getElementById('opp-chart').getContext('2d');
 1413|     oppChartInst=new Chart(ctx,{
 1414|       type:'bar',
 1415|       data:{labels:labels,datasets:[{
 1416|         label:'Win Rate (%)',data:data,
 1417|         backgroundColor:'rgba(14,165,163,0.55)',borderColor:'rgba(14,165,163,1)',borderWidth:1
 1418|       }]},
 1419|       options:{responsive:true,maintainAspectRatio:false,
 1420|         plugins:{legend:{display:false}},
 1421|         scales:{y:{beginAtZero:true,max:60,ticks:{callback:v=>v+'%'},
 1422|           grid:{color:'rgba(35,54,78,.5)'},
 1423|           ticks:{color:'#9fb0c8'}},
 1424|           x:{grid:{color:'rgba(35,54,78,.5)'},ticks:{color:'#9fb0c8'}}}}
 1425|     });
 1426|   }).catch(e=>console.warn('opp stats',e));
 1427| }
 1428| 
 1429| function loadOpportunities(page){
 1430|   clearError('opp-error');
 1431|   oppPage_n=page;
 1432|   var inst=document.getElementById('opp-inst').value||'EURUSD';
 1433|   var dir =document.getElementById('opp-dir').value||'';
 1434|   var oc  =document.getElementById('opp-outcome').value||'';
 1435|   var url ='/api/opportunities?instrument='+inst+'&page='+page+'&per_page=20&direction='+dir+'&outcome='+oc;
 1436|   document.getElementById('opp-loading').style.display='block';
 1437|   document.getElementById('opp-table').style.display='none';
 1438|   fetch(url).then(r=>r.json()).then(d=>{
 1439|     document.getElementById('opp-loading').style.display='none';
 1440|     if(d.error){ showError('opp-error',d.error); return; }
 1441|     var tbody=document.getElementById('opp-body');
 1442|     tbody.innerHTML='';
 1443|     (d.records||[]).forEach(r=>{
 1444|       var tr=document.createElement('tr');
 1445|       var rr=r.rr_achieved!=null?Number(r.rr_achieved).toFixed(3):'—';
 1446|       var dirBadge=r.direction==='long'?
 1447|         '<span class="badge ok">L</span>':'<span class="badge bad">S</span>';
 1448|       var ocBadge=r.outcome==='TP_HIT'?
 1449|         '<span class="badge ok">TP</span>':
 1450|         r.outcome==='SL_HIT'?'<span class="badge bad">SL</span>':
 1451|         '<span class="badge warn">TMO</span>';
 1452|       tr.innerHTML='<td>'+(r.timestamp||'').slice(0,16)+'</td>'+
 1453|         '<td>'+dirBadge+'</td>'+
 1454|         '<td>'+ocBadge+'</td>'+
 1455|         '<td>'+rr+'</td>'+
 1456|         '<td>'+(r.duration_candles||'—')+'</td>'+
 1457|         '<td>'+fmtFloat(r.mfe,4)+'</td>'+
 1458|         '<td>'+fmtFloat(r.mae,4)+'</td>';
 1459|       tbody.appendChild(tr);
 1460|     });
 1461|     document.getElementById('opp-table').style.display='';
 1462|     var est=d.total_count_estimate||0;
 1463|     var total_pages=est>0?Math.ceil(est/20):'?';
 1464|     document.getElementById('opp-page-info').textContent=
 1465|       'Page '+page+' / ~'+total_pages+' (est. '+est.toLocaleString()+' records)';
 1466|     document.getElementById('opp-prev').disabled=(page<=1);
 1467|     document.getElementById('opp-next').disabled=!d.has_more;
 1468|   }).catch(e=>{
 1469|     document.getElementById('opp-loading').style.display='none';
 1470|     showError('opp-error','Opportunities fetch failed: '+e);
 1471|   });
 1472| }
 1473| function oppPage(delta){ loadOpportunities(Math.max(1,oppPage_n+delta)); }
 1474| 
 1475| // ─── Trades + Equity ──────────────────────────────────────────────────────────
 1476| function loadEquityCurve(){
 1477|   var inst=document.getElementById('trades-inst').value||'EURUSD';
 1478|   fetch('/api/equity_curve?instrument='+inst).then(r=>r.json()).then(d=>{
 1479|     var curve=d.curve||[];
 1480|     var labels=curve.map(p=>p.date);
 1481|     var pnl   =curve.map(p=>p.cumulative_pnl_rr);
 1482|     var cap   =curve.map(p=>p.capital);
 1483|     if(eqChartInst){ eqChartInst.destroy(); eqChartInst=null; }
 1484|     var ctx=document.getElementById('equity-chart').getContext('2d');
 1485|     eqChartInst=new Chart(ctx,{
 1486|       type:'line',
 1487|       data:{labels:labels,datasets:[
 1488|         {label:'Cumulative PnL (R)',data:pnl,borderColor:'#0ea5a3',
 1489|           tension:0.1,fill:false,pointRadius:0,yAxisID:'y'},
 1490|         {label:'Capital',data:cap,borderColor:'#f59e0b',
 1491|           tension:0.1,fill:false,pointRadius:0,yAxisID:'y1'}
 1492|       ]},
 1493|       options:{responsive:true,maintainAspectRatio:false,
 1494|         plugins:{legend:{labels:{color:'#9fb0c8'}}},
 1495|         scales:{
 1496|           y:{position:'left',grid:{color:'rgba(35,54,78,.5)'},ticks:{color:'#9fb0c8'}},
 1497|           y1:{position:'right',grid:{drawOnChartArea:false},ticks:{color:'#f59e0b'}},
 1498|           x:{ticks:{color:'#9fb0c8',maxTicksLimit:10},grid:{color:'rgba(35,54,78,.5)'}}
 1499|         }
 1500|       }
 1501|     });
 1502|   }).catch(e=>console.warn('equity',e));
 1503| }
 1504| 
 1505| function loadTrades(page){
 1506|   clearError('trades-error');
 1507|   trPage_n=page;
 1508|   var inst=document.getElementById('trades-inst').value||'EURUSD';
 1509|   var url='/api/trades?instrument='+inst+'&page='+page+'&per_page=50';
 1510|   document.getElementById('trades-loading').style.display='block';
 1511|   document.getElementById('trades-table').style.display='none';
 1512|   fetch(url).then(r=>r.json()).then(d=>{
 1513|     document.getElementById('trades-loading').style.display='none';
 1514|     if(d.error){ showError('trades-error',d.error); return; }
 1515|     var tbody=document.getElementById('trades-body');
 1516|     tbody.innerHTML='';
 1517|     (d.records||[]).forEach(r=>{
 1518|       var tr=document.createElement('tr');
 1519|       var pnl=r.pnl_rr_net!=null?Number(r.pnl_rr_net).toFixed(3):'—';
 1520|       var pnlClass=r.pnl_rr_net>0?'pnl-pos':r.pnl_rr_net<0?'pnl-neg':'';
 1521|       var cap=r.capital_after!=null?Number(r.capital_after).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2}):'—';
 1522|       var sessLabel=SESSION_LABELS[String(r.session)]||r.session||'—';
 1523|       tr.innerHTML='<td>'+r.trade_id+'</td>'+
 1524|         '<td>'+(r.opened_at||'').slice(0,16)+'</td>'+
 1525|         '<td>'+r.direction+'</td>'+
 1526|         '<td class="'+pnlClass+'">'+pnl+'</td>'+
 1527|         '<td>'+r.exit_reason+'</td>'+
 1528|         '<td>'+sessLabel+'</td>'+
 1529|         '<td>'+cap+'</td>';
 1530|       tbody.appendChild(tr);
 1531|     });
 1532|     document.getElementById('trades-table').style.display='';
 1533|     var total=d.total_count||0;
 1534|     var total_pages=Math.max(1,Math.ceil(total/50));
 1535|     document.getElementById('trades-page-info').textContent=
 1536|       'Page '+page+' / '+total_pages+' ('+total+' trades)';
 1537|     document.getElementById('trades-prev').disabled=(page<=1);
 1538|     document.getElementById('trades-next').disabled=(page>=total_pages);
 1539|   }).catch(e=>{
 1540|     document.getElementById('trades-loading').style.display='none';
 1541|     showError('trades-error','Trades fetch failed: '+e);
 1542|   });
 1543|   loadEquityCurve();
 1544| }
 1545| function tradesPage(delta){ loadTrades(Math.max(1,trPage_n+delta)); }
 1546| 
 1547| // ─── Backtests ────────────────────────────────────────────────────────────────
 1548| function loadBacktests(){
 1549|   clearError('bt-error');
 1550|   document.getElementById('bt-loading').style.display='block';
 1551|   document.getElementById('bt-table').style.display='none';
 1552|   fetch('/api/backtest_history').then(r=>r.json()).then(d=>{
 1553|     document.getElementById('bt-loading').style.display='none';
 1554|     var tbody=document.getElementById('bt-body');
 1555|     tbody.innerHTML='';
 1556|     (d.backtests||[]).forEach(b=>{
 1557|       if(b.error){ return; }  // skip corrupt entries
 1558|       var tr=document.createElement('tr');
 1559|       var approvedBadge=b.integration_approved?
 1560|         '<span class="badge ok">&#10003;</span>':
 1561|         '<span class="badge bad">&#10007;</span>';
 1562|       var verdict=(b.verdict||'').slice(0,60)+(b.verdict&&b.verdict.length>60?'…':'');
 1563|       var vClass=verdictClass(b.verdict||'');
 1564|       tr.innerHTML='<td>'+b.version+'</td>'+
 1565|         '<td>'+fmtInt(b.n_samples)+'</td>'+
 1566|         '<td class="'+corrClass(b.corr_expected_rr)+'">'+fmtFloat(b.corr_expected_rr)+'</td>'+
 1567|         '<td class="'+calClass(b.calibration_error)+'">'+fmtFloat(b.calibration_error)+'</td>'+
 1568|         '<td class="'+vClass+'" title="'+(b.verdict||'')+'">'+verdict+'</td>'+
 1569|         '<td>'+approvedBadge+'</td>'+
 1570|         '<td>'+(b.trained_at||'').slice(0,10)||'—'+'</td>';
 1571|       tbody.appendChild(tr);
 1572|     });
 1573|     document.getElementById('bt-table').style.display='';
 1574|   }).catch(e=>{
 1575|     document.getElementById('bt-loading').style.display='none';
 1576|     showError('bt-error','Backtests fetch failed: '+e);
 1577|   });
 1578| }
 1579| 
 1580| // ─── Init ─────────────────────────────────────────────────────────────────────
 1581| loadStatus();
 1582| setInterval(loadStatus, 10000);
 1583| </script>
 1584| </body>
 1585| </html>
 1586| """
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.dashboard_api:_read_json  src/control_plane/dashboard_api.py:38  `def _read_json(path: Path) -> dict | list | None:`  - Read and parse a JSON file. Returns None on any error.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- control_plane.dashboard_api:TradingDashboardAPI._tradenet_version  src/control_plane/dashboard_api.py:462  `def _tradenet_version(self) -> dict[str, Any]:`
TRIVIAL (omitted, <= 4 lines): _symbols_hitting_line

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


============================== PACKET C-0087 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0087 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
  [control_plane.context_report] (authority: src/control_plane/context_report.py module docstring)
  - ContextReportAPI: stateless, optional-import guard for anthropic, operates on raw dicts passed from server routes; consumes the flow-context layer (dot_graph_context) to situate executed code in its subsystem.
  [control_plane.report_api] (authority: src/control_plane/report_api.py module docstring)
  - RunReportAPI: Excel generation + Groq LLM analysis for run-history reports; stdlib + openpyxl + urllib; no src.* imports; operates on raw dicts from server routes.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _env_required -> TradingDashboardAPI.promote_model_payload [i] -> TradingDashboardAPI.promote_zone_gate_payload [i] -> TradingDashboardAPI._promote_registry -> TradingDashboardAPI.promote_rr_payload [i] -> TradingDashboardAPI.promote_tradenet_payload [i] -> TradingDashboardAPI.explain_model_payload [i] -> RunReportAPI.llm_analysis [i]
- Called from: control_plane.context_report:ContextReportAPI.context_analysis, control_plane.server:create_handler
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.dashboard_api:TradingDashboardAPI.promote_model_payload  (src/control_plane/dashboard_api.py:500-537)
  500|     def promote_model_payload(self, version: str, force: bool = False) -> dict[str, Any]:
  501|         """
  502|         Set `version` as active in gaussian_registry.json.
  503|         Atomic write: write to .tmp then os.replace().
  504| 
  505|         NOTE: No cross-process file lock is held here.  model_registry.py uses
  506|         its own _file_lock advisory lock.  Last-writer-wins via os.replace()
  507|         is sufficient for operator use from the dashboard.
  508|         """
  509|         try:
  510|             reg = json.loads(GAUSSIAN_REGISTRY.read_text(encoding="utf-8"))
  511|         except Exception as exc:
  512|             return {"ok": False, "reason": f"cannot read registry: {exc}", "active_version": None}
  513| 
  514|         # Validate version exists and is not a meta key
  515|         if version.startswith("_") or version not in reg or not isinstance(reg[version], dict):
  516|             return {"ok": False, "reason": f"version '{version}' not found in registry", "active_version": None}
  517| 
  518|         if not force and reg[version].get("active"):
  519|             return {"ok": False, "reason": f"version '{version}' is already active", "active_version": version}
  520| 
  521|         try:
  522|             # Deactivate all, activate target
  523|             for key, entry in reg.items():
  524|                 if key.startswith("_") or not isinstance(entry, dict):
  525|                     continue
  526|                 entry["active"] = False
  527|             reg[version]["active"] = True
  528| 
  529|             # Atomic write
  530|             tmp = GAUSSIAN_REGISTRY.with_suffix(".tmp")
  531|             tmp.write_text(json.dumps(reg, indent=2), encoding="utf-8")
  532|             os.replace(tmp, GAUSSIAN_REGISTRY)
  533| 
  534|             return {"ok": True, "reason": f"promoted {version}", "active_version": version}
  535| 
  536|         except Exception as exc:
  537|             return {"ok": False, "reason": str(exc), "active_version": None}

### control_plane.dashboard_api:TradingDashboardAPI._promote_registry  (src/control_plane/dashboard_api.py:541-556)
  541|     def _promote_registry(self, reg_path: Path, version: str, label: str) -> dict[str, Any]:
  542|         """Generic atomic promote for any model registry JSON."""
  543|         try:
  544|             reg = json.loads(reg_path.read_text(encoding="utf-8"))
  545|         except Exception as exc:
  546|             return {"ok": False, "reason": f"cannot read {label} registry: {exc}"}
  547|         if version not in reg or not isinstance(reg[version], dict):
  548|             return {"ok": False, "reason": f"{label} version '{version}' not found"}
  549|         for k, e in reg.items():
  550|             if isinstance(e, dict):
  551|                 e["active"] = False
  552|         reg[version]["active"] = True
  553|         tmp = reg_path.with_suffix(".tmp")
  554|         tmp.write_text(json.dumps(reg, indent=2), encoding="utf-8")
  555|         os.replace(tmp, reg_path)
  556|         return {"ok": True, "reason": f"{label} promoted: {version}", "active_version": version}

### control_plane.dashboard_api:TradingDashboardAPI.explain_model_payload  (src/control_plane/dashboard_api.py:1290-1357)
 1290|     def explain_model_payload(self, model_type: str, version: str) -> dict[str, Any]:
 1291|         """Call GroqClient to generate a plain-English explanation of model training results.
 1292| 
 1293|         model_type: one of "gaussian", "feature_cluster_similarity", "rr", "tradenet"
 1294|         version:    registry key (e.g. "v5_auto_2026_06_eth")
 1295|         Returns:    {"ok": True, "explanation": str} or {"ok": False, "error": str}
 1296|         """
 1297|         REGISTRIES: dict[str, Path] = {
 1298|             "gaussian":  MODELS_DIR / "gaussian_registry.json",
 1299|             "feature_cluster_similarity": MODELS_DIR / "zone_gate_registry.json",
 1300|             "rr":        MODELS_DIR / "rr_registry.json",
 1301|             "tradenet":  MODELS_DIR / "tradenet_registry.json",
 1302|         }
 1303|         reg_path = REGISTRIES.get(model_type)
 1304|         if not reg_path or not reg_path.exists():
 1305|             return {"ok": False, "error": f"Unknown model type or missing registry: {model_type}"}
 1306| 
 1307|         try:
 1308|             registry = json.loads(reg_path.read_text(encoding="utf-8"))
 1309|         except Exception as exc:
 1310|             return {"ok": False, "error": f"Registry parse error: {exc}"}
 1311| 
 1312|         entry = registry.get(version)
 1313|         if not entry or not isinstance(entry, dict):
 1314|             return {"ok": False, "error": f"Version not found: {version}"}
 1315| 
 1316|         metrics = entry.get("metrics") or {}
 1317|         ctx_lines = [
 1318|             f"Model type: {model_type}",
 1319|             f"Version: {version}",
 1320|             f"Trained at: {(entry.get('trained_at') or '—')[:10]}",
 1321|             f"Active: {entry.get('active', False)}",
 1322|             f"Instrument: {entry.get('instrument', 'multi')}",
 1323|             f"Run ID: {entry.get('run_id', 'n/a')}",
 1324|         ]
 1325|         # Append all metric fields
 1326|         for k, v in metrics.items():
 1327|             ctx_lines.append(f"{k}: {v}")
 1328|         # Model-type-specific extras
 1329|         for field in ("n_zones", "n_samples", "n_features", "n_clusters_requested",
 1330|                       "ridge_alpha", "calibration_error", "corr_expected_rr"):
 1331|             val = entry.get(field)
 1332|             if val is not None:
 1333|                 ctx_lines.append(f"{field}: {val}")
 1334|         if entry.get("n_train"):
 1335|             ctx_lines.append(f"n_train: {entry['n_train']}")
 1336| 
 1337|         context = "\n".join(ctx_lines)
 1338|         prompt = (
 1339|             f"You are an expert quant analyst reviewing a machine-learning trading model.\n\n"
 1340|             f"Model stats:\n{context}\n\n"
 1341|             f"In 3–5 bullet points, explain in plain English:\n"
 1342|             f"1. How good is this model (correlation, calibration, accuracy)?\n"
 1343|             f"2. Is the training dataset large enough to trust?\n"
 1344|             f"3. Any red flags or concerns?\n"
 1345|             f"4. Is it ready for live trading?\n"
 1346|             f"Be concise, specific, and use non-technical language where possible."
 1347|         )
 1348| 
 1349|         try:
 1350|             from src.agent.groq_client import GroqClient
 1351|             client = GroqClient()
 1352|             explanation = client.chat(prompt, max_tokens=512)
 1353|             if not explanation:
 1354|                 return {"ok": False, "error": "Groq returned empty response (check GROQ_API_KEY or circuit breaker)"}
 1355|             return {"ok": True, "explanation": explanation, "version": version, "model_type": model_type}
 1356|         except Exception as exc:
 1357|             return {"ok": False, "error": str(exc)}

### control_plane.report_api:RunReportAPI.llm_analysis  (src/control_plane/report_api.py:246-318)
  246|     def llm_analysis(
  247|         self,
  248|         run: dict[str, Any],
  249|         logs: dict[str, str],
  250|         artifacts: list[dict[str, Any]],
  251|     ) -> dict[str, Any]:
  252|         """
  253|         Build the same structured content that goes into the Excel file,
  254|         pass it to Groq, and ask for bullet-point analysis of what happened.
  255| 
  256|         Returns:
  257|             {"ok": True,  "analysis": "<bullet points>"}   on success
  258|             {"ok": False, "error":    "<reason>"}           on any failure
  259|         """
  260|         _load_dotenv()
  261|         api_key = _env_required("GROQ_API_KEY", "report_api").strip()
  262|         if not api_key:
  263|             return {"ok": False, "error": "GROQ_API_KEY not set in environment (add to .env or export)"}
  264| 
  265|         excel_context = self._build_excel_context(run, logs, artifacts)
  266| 
  267|         divider = "=" * 60
  268|         task_block = "\n".join([
  269|             divider,
  270|             "TASK: Analyse the run above and produce a clear bullet-point summary.",
  271|             "Format your answer as bullet points ONLY (use the bullet character: •).",
  272|             "Cover ALL of the following — one bullet per topic:",
  273|             "  • What command ran and with which key arguments",
  274|             "  • Whether the run succeeded or failed, and why",
  275|             "  • Key numeric results visible in stdout (corr, calibration_error, fitness,",
  276|             "    trade count, drawdown, win rate, verdict — whatever is present)",
  277|             "  • Any errors, exceptions, or warnings found in stderr or stdout",
  278|             "  • Which output files / artifacts were produced (and whether they exist on disk)",
  279|             "  • Recommended next step for the operator",
  280|             "Be factual and specific — quote actual numbers from the logs where available.",
  281|             "No preamble, no explanation, no extra commentary — just the bullet points.",
  282|         ])
  283|         prompt = (
  284|             "You are a trading-system analyst. "
  285|             "Below is the complete run report (same data as the downloaded Excel file) "
  286|             "for an automated backtest or model-training run.\n\n"
  287|             + excel_context
  288|             + "\n\n"
  289|             + task_block
  290|         )
  291| 
  292|         body = json.dumps({
  293|             "model":       _GROQ_MODEL,
  294|             "messages":    [{"role": "user", "content": prompt}],
  295|             "max_tokens":  768,
  296|             "temperature": 0.2,
  297|         }).encode("utf-8")
  298| 
  299|         req = urllib.request.Request(
  300|             _GROQ_URL,
  301|             data=body,
  302|             headers={
  303|                 "Content-Type":  "application/json",
  304|                 "Authorization": f"Bearer {api_key}",
  305|                 "User-Agent":    "CRTControlPlane/1.0 (trading-system-analyst)",
  306|             },
  307|             method="POST",
  308|         )
  309|         try:
  310|             with urllib.request.urlopen(req, timeout=30) as resp:
  311|                 data = json.loads(resp.read().decode("utf-8"))
  312|             text = data["choices"][0]["message"]["content"]
  313|             return {"ok": True, "analysis": text}
  314|         except urllib.error.HTTPError as exc:
  315|             body_err = exc.read().decode("utf-8", errors="replace")
  316|             return {"ok": False, "error": f"HTTP {exc.code}: {body_err[:300]}"}
  317|         except Exception as exc:
  318|             return {"ok": False, "error": str(exc)}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- agent.groq_client:GroqClient.__init__  src/agent/groq_client.py:155  `def __init__(self, cfg: dict | None = None):`
- agent.groq_client:GroqClient.chat  src/agent/groq_client.py:184  `def chat(self, prompt: str, system: str = "", max_tokens: int | None = None) -> str:`
- control_plane.report_api:_load_dotenv  src/control_plane/report_api.py:35  `def _load_dotenv() -> None:`  - Parse <repo_root>/.env and populate os.environ for any key not already set.
- control_plane.report_api:_env_required  src/control_plane/report_api.py:18  `def _env_required(name: str, consumer: str) -> str:`
- control_plane.report_api:RunReportAPI._build_excel_context  src/control_plane/report_api.py:159  `def _build_excel_context(`  - Render the same four Excel sheets as plain text sections.
TRIVIAL (omitted, <= 4 lines): _env_required, TradingDashboardAPI.promote_zone_gate_payload, TradingDashboardAPI.promote_rr_payload, TradingDashboardAPI.promote_tradenet_payload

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


============================== PACKET C-0088 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0088 (tier C) - root control_plane.dashboard_api:RunContext.__repr__
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RunContext.__repr__ -> TradingDashboardAPI.status_payload [i] -> _find_latest_trades_csv -> _iso_now -> TradingDashboardAPI.runs_payload [i] -> _iter_run_dirs -> RunContext.__init__ -> _read_json
- Called from: charts.chart_api:chart_payload, control_plane.dashboard_api:TradingDashboardAPI._rr_model_version, control_plane.dashboard_api:TradingDashboardAPI._tradenet_version, control_plane.dashboard_api:TradingDashboardAPI._zone_gate_version, control_plane.dashboard_api:TradingDashboardAPI.executive_payload
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.dashboard_api:TradingDashboardAPI.status_payload  (src/control_plane/dashboard_api.py:193-277)
  193|     def status_payload(self, instrument: str = "EURUSD") -> dict[str, Any]:
  194|         """
  195|         Returns per-instrument runtime status.
  196|         Args:
  197|             instrument: trading pair (e.g. "EURUSD", "BTCUSDT")
  198|         Returns:
  199|             instrument, active_config, active_model_version, active_model_corr,
  200|             latest_run, kill_switch, trades_last_24h
  201|         """
  202|         # Active config version
  203|         try:
  204|             active_config = ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip()
  205|         except FileNotFoundError:
  206|             active_config = "unknown"
  207| 
  208|         # Per-instrument active model: scan models/{instrument}/ for latest run dir
  209|         active_model_version = None
  210|         active_model_corr    = None
  211|         latest_run           = None
  212|         inst_models_dir = MODELS_DIR / instrument
  213|         try:
  214|             if inst_models_dir.is_dir():
  215|                 runs = sorted(
  216|                     d.name for d in inst_models_dir.iterdir() if d.is_dir()
  217|                 )
  218|                 if runs:
  219|                     latest_run  = runs[-1]
  220|                     run_dir     = inst_models_dir / latest_run
  221|                     g_files     = sorted(run_dir.glob("gaussian_*.json"))
  222|                     if g_files:
  223|                         stem = g_files[-1].stem          # e.g. "gaussian_v6_2026_05_eur"
  224|                         active_model_version = stem.replace("gaussian_", "", 1)
  225|                         model_data = _read_json(g_files[-1])
  226|                         if isinstance(model_data, dict):
  227|                             m = model_data.get("metrics") or {}
  228|                             active_model_corr = m.get("corr_expected_rr")
  229|         except Exception:
  230|             pass
  231| 
  232|         # Kill switch state (global — not per-instrument)
  233|         ks: dict[str, Any] = {
  234|             "tripped": False,
  235|             "trip_reason": None,
  236|             "trip_ts": None,
  237|             "daily_loss_inr": None,
  238|             "weekly_loss_inr": None,
  239|         }
  240|         raw_ks = _read_json(KILL_SWITCH_FILE)
  241|         if isinstance(raw_ks, dict):
  242|             ks["tripped"]         = bool(raw_ks.get("tripped", False))
  243|             ks["trip_reason"]     = raw_ks.get("trip_reason") or None
  244|             ks["trip_ts"]         = raw_ks.get("trip_ts") or None
  245|             ks["daily_loss_inr"]  = raw_ks.get("daily_loss_inr")
  246|             ks["weekly_loss_inr"] = raw_ks.get("weekly_loss_inr")
  247| 
  248|         # Trades in last 24h for the requested instrument
  249|         trades_last_24h = 0
  250|         csv_path = _find_latest_trades_csv(instrument)
  251|         if csv_path:
  252|             try:
  253|                 cutoff = _iso_now() - timedelta(hours=24)
  254|                 with open(csv_path, newline="", encoding="utf-8") as f:
  255|                     reader = csv.DictReader(f)
  256|                     for row in reader:
  257|                         ts_raw = row.get("opened_at", "")
  258|                         try:
  259|                             ts = datetime.fromisoformat(ts_raw.replace(" ", "T"))
  260|                             if ts.tzinfo is None:
  261|                                 ts = ts.replace(tzinfo=timezone.utc)
  262|                             if ts >= cutoff:
  263|                                 trades_last_24h += 1
  264|                         except (ValueError, AttributeError):
  265|                             pass
  266|             except Exception:
  267|                 pass
  268| 
  269|         return {
  270|             "instrument":           instrument,
  271|             "active_config":        active_config,
  272|             "active_model_version": active_model_version,
  273|             "active_model_corr":    active_model_corr,
  274|             "latest_run":           latest_run,
  275|             "kill_switch":          ks,
  276|             "trades_last_24h":      trades_last_24h,
  277|         }

### control_plane.dashboard_api:_find_latest_trades_csv  (src/control_plane/dashboard_api.py:150-158)
  150| def _find_latest_trades_csv(instrument: str) -> Path | None:
  151|     """
  152|     Find the most recent INSTRUMENT_trades.csv under results/run_*/.
  153|     Directory names embed timestamps (run_YYYYMMDD_HHMMSS_INSTRUMENT),
  154|     so lexicographic sort gives chronological order.
  155|     """
  156|     pattern = RESULTS_DIR / f"run_*" / f"{instrument}_trades.csv"
  157|     matches = sorted(REPO_ROOT.glob(f"results/run_*/{instrument}_trades.csv"))
  158|     return matches[-1] if matches else None

### control_plane.dashboard_api:TradingDashboardAPI.runs_payload  (src/control_plane/dashboard_api.py:1044-1076)
 1044|     def runs_payload(self, instrument: str = "EURUSD") -> dict[str, Any]:
 1045|         """
 1046|         List every backtest run for an instrument (newest first), each carrying a
 1047|         lightweight metrics preview so the run dropdown can show result context.
 1048| 
 1049|         A run is the `results/run_<ts>_<INSTR>/` directory; ``run_id`` is the
 1050|         directory name (e.g. ``run_20260812_113506_XAUUSD``).
 1051|         """
 1052|         runs = list(_iter_run_dirs(instrument))
 1053|         runs.reverse()  # newest first
 1054|         out = []
 1055|         for r in runs:
 1056|             summary = _read_json(r.summary_path) if r.summary_path.exists() else None
 1057|             s = summary if isinstance(summary, dict) else {}
 1058|             out.append({
 1059|                 "run_id":    r.run_id,
 1060|                 "instrument": instrument,
 1061|                 "dir":       str(r.run_dir),
 1062|                 "started_at": r.run_id.replace("run_", "", 1) if r.run_id.startswith("run_") else r.run_id,
 1063|                 "source":    "results",
 1064|                 "has_trades": r.trades_path.exists(),
 1065|                 "has_summary": r.summary_path.exists(),
 1066|                 "has_events": r.events_path.exists(),
 1067|                 "metrics": {
 1068|                     "approved_trades":   s.get("approved_trades"),
 1069|                     "win_rate":          s.get("win_rate"),
 1070|                     "avg_rr_net":        s.get("avg_rr_net"),
 1071|                     "total_pnl_rr_net":  s.get("total_pnl_rr_net"),
 1072|                     "max_drawdown_pct":  s.get("max_drawdown_pct"),
 1073|                     "config_version":    s.get("config_version"),
 1074|                 } if s else None,
 1075|             })
 1076|         return {"instrument": instrument, "runs": out, "total": len(out)}

### control_plane.dashboard_api:_iter_run_dirs  (src/control_plane/dashboard_api.py:68-82)
   68| def _iter_run_dirs(instrument: str):
   69|     """Yield RunContext for every results/run_<ts>_<INSTR>/ dir (oldest first).
   70| 
   71|     Guard on the directory name suffix ``_<INSTR>`` so the run belongs to the
   72|     selected instrument (prevents cross-coin runid confusion). Backtest dirs are
   73|     named ``run_YYYYMMDD_HHMMSS_<INSTR>`` so lexicographic order = chronological.
   74|     """
   75|     glob = f"run_*_{instrument}/"
   76|     # dirs whose name ends with _<INSTR> (the guaranteed backtest shape)
   77|     for d in sorted(RESULTS_DIR.glob(glob)):
   78|         if not d.is_dir():
   79|             continue
   80|         # A trades csv (or summary json) confirms this is a real backtest run.
   81|         if (d / f"{instrument}_trades.csv").exists() or (d / f"{instrument}_summary.json").exists():
   82|             yield RunContext(d, instrument)

### control_plane.dashboard_api:RunContext.__init__  (src/control_plane/dashboard_api.py:56-62)
   56|     def __init__(self, run_dir: Path, instrument: str) -> None:
   57|         self.run_dir: Path = run_dir
   58|         self.instrument: str = instrument
   59|         self.run_id: str = run_dir.name
   60|         self.summary_path: Path = run_dir / f"{instrument}_summary.json"
   61|         self.trades_path: Path = run_dir / f"{instrument}_trades.csv"
   62|         self.events_path: Path = run_dir / f"{instrument}_events.jsonl"

### control_plane.dashboard_api:_read_json  (src/control_plane/dashboard_api.py:38-43)
   38| def _read_json(path: Path) -> dict | list | None:
   39|     """Read and parse a JSON file. Returns None on any error."""
   40|     try:
   41|         return json.loads(path.read_text(encoding="utf-8"))
   42|     except Exception:
   43|         return None
TRIVIAL (omitted, <= 4 lines): RunContext.__repr__, _iso_now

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

