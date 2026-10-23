
============================== PACKET C-0094 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0094 (tier C) - root control_plane.jobs:JobManager._run_file
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): JobManager._run_file -> JobManager._pump [i] -> JobManager.snapshot [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### control_plane.jobs:JobManager._run_file  (src/control_plane/jobs.py:111-121)
  111|     def _run_file(self, run_id: str, instrument: str = "GENERAL") -> Path:
  112|         """
  113|         Return the state-JSON path for a run.
  114|         New format: results/{instrument}/{instrument}_{run_id[:8]}.json
  115|         Falls back to legacy path if state_files mapping not populated.
  116|         """
  117|         if run_id in self._state_files:
  118|             return self._state_files[run_id]
  119|         inst_dir = self._results_dir / instrument
  120|         inst_dir.mkdir(parents=True, exist_ok=True)
  121|         return inst_dir / f"{instrument}_{run_id[:8]}.json"

### control_plane.jobs:JobManager._pump  (src/control_plane/jobs.py:280-285)
  280|     def _pump(self, stream: Any, targets: list[Path]) -> None:
  281|         with stream:
  282|             for line in iter(stream.readline, ""):
  283|                 for path in targets:
  284|                     with path.open("a", encoding="utf-8") as handle:
  285|                         handle.write(line)

### control_plane.jobs:JobManager.snapshot  (src/control_plane/jobs.py:400-415)
  400|     def snapshot(self, record: RunRecord) -> dict[str, Any]:
  401|         return {
  402|             "run_id": record.run_id,
  403|             "command_id": record.command_id,
  404|             "args": record.args,
  405|             "command_line": record.command_line,
  406|             "status": record.status,
  407|             "exit_code": record.exit_code,
  408|             "started_at": record.started_at,
  409|             "ended_at": record.ended_at,
  410|             "log_paths": record.log_paths,
  411|             "artifact_paths": record.artifact_paths,
  412|             "pid": record.pid,
  413|             "error": record.error,
  414|             "monitor_snapshot": record.monitor_snapshot,
  415|         }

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


============================== PACKET C-0095 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0095 (tier C) - root control_plane.jobs:JobManager._execute_run
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): JobManager._execute_run -> JobManager._persist -> _extract_instrument -> _now_iso -> JobManager._discover_artifacts -> extract_fields -> resolve_path -> _format_value
- Called from: control_plane.jobs:JobManager.create_run, control_plane.jobs:JobManager.dashboard_snapshot, control_plane.jobs:JobManager.live_monitors, control_plane.jobs:JobManager.stop_run

CODE (only these functions are under review; STUBS are context only)
### control_plane.jobs:JobManager._execute_run  (src/control_plane/jobs.py:310-398)
  310|     def _execute_run(self, run_id: str) -> None:
  311|         with self._lock:
  312|             record = self._records[run_id]
  313|             record.status = "running"
  314|             self._persist(record)
  315| 
  316|         stdout_path = Path(record.log_paths["stdout"])
  317|         stderr_path = Path(record.log_paths["stderr"])
  318|         combined_path = Path(record.log_paths["combined"])
  319|         stdout_path.write_text("", encoding="utf-8")
  320|         stderr_path.write_text("", encoding="utf-8")
  321|         combined_path.write_text("", encoding="utf-8")
  322| 
  323|         spec = self._spec_by_id[record.command_id]
  324|         try:
  325|             env = os.environ.copy()
  326|             env["PYTHONUNBUFFERED"] = "1"
  327|             proc = subprocess.Popen(
  328|                 record.command_line,
  329|                 cwd=str(self._repo_root),
  330|                 stdout=subprocess.PIPE,
  331|                 stderr=subprocess.PIPE,
  332|                 text=True,
  333|                 env=env,
  334|             )
  335|             with self._lock:
  336|                 self._processes[run_id] = proc
  337|                 record.pid = proc.pid
  338|                 self._persist(record)
  339| 
  340|             stdout_thread = threading.Thread(
  341|                 target=self._pump, args=(proc.stdout, [stdout_path, combined_path]), daemon=True
  342|             )
  343|             stderr_thread = threading.Thread(
  344|                 target=self._pump, args=(proc.stderr, [stderr_path, combined_path]), daemon=True
  345|             )
  346|             stdout_thread.start()
  347|             stderr_thread.start()
  348| 
  349|             exit_code = proc.wait()
  350|             stdout_thread.join(timeout=2.0)
  351|             stderr_thread.join(timeout=2.0)
  352| 
  353|             with self._lock:
  354|                 record = self._records[run_id]
  355|                 record.exit_code = exit_code
  356|                 if record.status == "stopped":
  357|                     pass
  358|                 elif exit_code in spec.success_exit_codes:
  359|                     record.status = "succeeded"
  360|                 else:
  361|                     record.status = "failed"
  362|                 record.ended_at = _now_iso()
  363|                 record.artifact_paths = self._discover_artifacts(spec, record.args)
  364|                 # --- monitor snapshot + rolling history (must not affect run status) ---
  365|                 try:
  366|                     mon_specs = self._monitor_specs.get(record.command_id, ())
  367|                     if mon_specs:
  368|                         final = extract_fields(
  369|                             mon_specs, record.args, record.run_id,
  370|                             self._repo_root, self._state_dir,
  371|                         )
  372|                         record.monitor_snapshot = final
  373|                         hist_path = self._history_dir / f"{record.command_id}.jsonl"
  374|                         with hist_path.open("a", encoding="utf-8") as fh:
  375|                             fh.write(json.dumps({
  376|                                 "run_id": record.run_id,
  377|                                 "command_id": record.command_id,
  378|                                 "status": record.status,
  379|                                 "started_at": record.started_at,
  380|                                 "ended_at": record.ended_at,
  381|                                 "fields": final,
  382|                             }) + "\n")
  383|                 except Exception as mon_exc:
  384|                     with combined_path.open("a", encoding="utf-8") as handle:
  385|                         handle.write(f"\n[monitor-error] {mon_exc}\n")
  386|                 # ---
  387|                 self._processes.pop(run_id, None)
  388|                 self._persist(record)
  389|         except Exception as exc:
  390|             with self._lock:
  391|                 record = self._records[run_id]
  392|                 record.status = "failed"
  393|                 record.error = str(exc)
  394|                 record.ended_at = _now_iso()
  395|                 self._processes.pop(run_id, None)
  396|                 self._persist(record)
  397|             with combined_path.open("a", encoding="utf-8") as handle:
  398|                 handle.write(f"\n[control-plane-error] {exc}\n")

### control_plane.jobs:JobManager._persist  (src/control_plane/jobs.py:157-185)
  157|     def _persist(self, record: RunRecord) -> None:
  158|         """Write run state to its designated JSON file (new structured path or legacy fallback)."""
  159|         path = self._state_files.get(record.run_id)
  160|         if path is None:
  161|             # Fallback: derive instrument from args and write to new location
  162|             inst = _extract_instrument(record.args, record.command_id)
  163|             inst_dir = self._results_dir / inst
  164|             inst_dir.mkdir(parents=True, exist_ok=True)
  165|             path = inst_dir / f"{inst}_{record.run_id[:8]}.json"
  166|             self._state_files[record.run_id] = path
  167| 
  168|         payload = {
  169|             "_run_record": True,               # marker — prevents mixing with real result files
  170|             "run_id": record.run_id,
  171|             "command_id": record.command_id,
  172|             "args": record.args,
  173|             "command_line": record.command_line,
  174|             "status": record.status,
  175|             "exit_code": record.exit_code,
  176|             "started_at": record.started_at,
  177|             "ended_at": record.ended_at,
  178|             "log_paths": record.log_paths,
  179|             "artifact_paths": record.artifact_paths,
  180|             "pid": record.pid,
  181|             "error": record.error,
  182|             "monitor_snapshot": record.monitor_snapshot,
  183|         }
  184|         path.parent.mkdir(parents=True, exist_ok=True)
  185|         path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

### control_plane.jobs:_extract_instrument  (src/control_plane/jobs.py:30-76)
   30| def _extract_instrument(args: dict[str, Any], command_id: str = "") -> str:
   31|     """
   32|     Derive instrument/coin label from run args for directory naming.
   33| 
   34|     Priority order:
   35|       1. args["instrument"]                     — explicit (backtest, scanner, etc.)
   36|       2. args["csv"] stem first segment         — "data/EURUSD_M15.csv" → "EURUSD"
   37|       3. args["opportunities"] first path       — "logs/opportunities_EURUSD.jsonl" → "EURUSD"
   38|       4. args["logs"] first path                — same opportunities-style pattern
   39|       5. command_id category prefix             — "training.discover_zones" → "TRAINING"
   40|       6. Fallback                               → "GENERAL"
   41| 
   42|     Returns an UPPERCASE string safe for use as a directory name.
   43|     """
   44|     # 1. Explicit instrument arg
   45|     inst = str(args.get("instrument") or "").strip().upper()
   46|     if inst:
   47|         return inst
   48| 
   49|     # 2. CSV path: data/EURUSD_M15.csv → stem "EURUSD_M15" → first segment "EURUSD"
   50|     csv_val = str(args.get("csv") or "").strip()
   51|     if csv_val:
   52|         part = Path(csv_val).stem.split("_")[0].upper()
   53|         if 2 <= len(part) <= 10:
   54|             return part
   55| 
   56|     # 3 & 4. List-type paths: opportunities_EURUSD.jsonl → last "_"-segment "EURUSD"
   57|     for key in ("opportunities", "logs"):
   58|         val: Any = args.get(key, "")
   59|         if isinstance(val, list):
   60|             val = val[0] if val else ""
   61|         val = str(val or "").strip()
   62|         if val:
   63|             stem = Path(val).stem                       # "opportunities_EURUSD"
   64|             parts = stem.rsplit("_", 1)
   65|             if len(parts) == 2:
   66|                 candidate = parts[-1].upper()
   67|                 if 2 <= len(candidate) <= 10:
   68|                     return candidate
   69| 
   70|     # 5. Command category: "training.discover_zones" → "TRAINING"
   71|     if "." in command_id:
   72|         cat = command_id.split(".")[0].upper()
   73|         if cat:
   74|             return cat
   75| 
   76|     return "GENERAL"

### control_plane.jobs:JobManager._discover_artifacts  (src/control_plane/jobs.py:287-308)
  287|     def _discover_artifacts(self, spec: CommandSpec, args: dict[str, Any]) -> list[str]:
  288|         found: set[str] = set()
  289|         for pattern in spec.artifacts:
  290|             full = str((self._repo_root / pattern).resolve())
  291|             for match in glob.glob(full, recursive=True):
  292|                 p = Path(match)
  293|                 if p.exists():
  294|                     found.add(str(p.resolve()))
  295| 
  296|         output_like = ("output", "output_dir", "out", "report", "checkpoint")
  297|         for key in output_like:
  298|             value = args.get(key)
  299|             if not value:
  300|                 continue
  301|             p = (self._repo_root / str(value)).resolve()
  302|             if p.is_file():
  303|                 found.add(str(p))
  304|             elif p.is_dir():
  305|                 for child in p.rglob("*"):
  306|                     if child.is_file():
  307|                         found.add(str(child.resolve()))
  308|         return sorted(found)

### control_plane.monitors:extract_fields  (src/control_plane/monitors.py:283-308)
  283| def extract_fields(
  284|     specs: tuple[MonitorFieldSpec, ...],
  285|     args: Mapping[str, Any],
  286|     run_id: str,
  287|     repo_root: Path,
  288|     state_dir: Path,
  289| ) -> list[dict[str, Any]]:
  290|     out: list[dict[str, Any]] = []
  291|     for spec in specs:
  292|         entry: dict[str, Any] = {
  293|             "name": spec.name,
  294|             "label": spec.label,
  295|             "value": None,
  296|             "unit": spec.unit,
  297|             "format": spec.format,
  298|         }
  299|         try:
  300|             resolved = resolve_path(spec.path_template, args, run_id, repo_root, state_dir)
  301|             if resolved is None or not resolved.exists():
  302|                 raise FileNotFoundError(f"path not found: {spec.path_template}")
  303|             raw = _EXTRACTORS[spec.source](resolved, spec.extractor)
  304|             entry["value"] = _format_value(raw, spec.format)
  305|         except Exception as exc:
  306|             entry["error"] = f"{type(exc).__name__}: {exc}"
  307|         out.append(entry)
  308|     return out

### control_plane.monitors:resolve_path  (src/control_plane/monitors.py:92-129)
   92| def resolve_path(
   93|     template: str,
   94|     args: Mapping[str, Any],
   95|     run_id: str,
   96|     repo_root: Path,
   97|     state_dir: Path,
   98| ) -> Path | None:
   99|     def _sub(match: re.Match[str]) -> str:
  100|         token = match.group(1)
  101|         if token.startswith("args."):
  102|             key = token[len("args."):]
  103|             val = args.get(key)
  104|             return "" if val is None else str(val)
  105|         if token == "run_id":
  106|             return run_id
  107|         if token == "repo_root":
  108|             return str(repo_root)
  109|         if token == "log_dir":
  110|             return str((state_dir / run_id).resolve())
  111|         return ""
  112| 
  113|     resolved = _TEMPLATE_RE.sub(_sub, template)
  114|     if not resolved:
  115|         return None
  116| 
  117|     p = Path(resolved)
  118|     if not p.is_absolute():
  119|         p = (repo_root / p).resolve()
  120|     else:
  121|         p = p.resolve()
  122| 
  123|     if _GLOB_CHARS.search(str(p)):
  124|         matches = glob.glob(str(p), recursive=True)
  125|         if not matches:
  126|             return None
  127|         matches.sort(key=lambda m: Path(m).stat().st_mtime if Path(m).exists() else 0, reverse=True)
  128|         return Path(matches[0])
  129|     return p

### control_plane.monitors:_format_value  (src/control_plane/monitors.py:258-280)
  258| def _format_value(value: Any, fmt: MonitorFormat) -> Any:
  259|     if value is None:
  260|         return None
  261|     try:
  262|         if fmt == "int":
  263|             return int(float(value))
  264|         if fmt == "float":
  265|             return round(float(value), 6)
  266|         if fmt == "timestamp":
  267|             if isinstance(value, (int, float)):
  268|                 return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
  269|             return str(value)
  270|         if fmt == "duration":
  271|             secs = float(value)
  272|             if secs < 0:
  273|                 secs = 0.0
  274|             total = int(secs)
  275|             h, rem = divmod(total, 3600)
  276|             m, s = divmod(rem, 60)
  277|             return f"{h}:{m:02d}:{s:02d}"
  278|         return str(value)
  279|     except Exception:
  280|         return value
TRIVIAL (omitted, <= 4 lines): _now_iso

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


============================== PACKET C-0096 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0096 (tier C) - root control_plane.monitors:_extract_jsonl_tail
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _extract_jsonl_tail -> _walk_key -> _extract_json_file [i] -> _walk_jsonpath -> _extract_log_regex [i] -> _extract_file_stat [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### control_plane.monitors:_extract_jsonl_tail  (src/control_plane/monitors.py:190-204)
  190| def _extract_jsonl_tail(path: Path, cfg: Mapping[str, Any]) -> Any:
  191|     key = str(require(cfg, "key", section_name="control_plane", consumer="monitors"))
  192|     if not key:
  193|         raise ValueError("jsonl_tail requires 'key'")
  194|     size = path.stat().st_size
  195|     read_from = max(0, size - 65536)
  196|     with path.open("rb") as fh:
  197|         fh.seek(read_from)
  198|         chunk = fh.read()
  199|     text = chunk.decode("utf-8", errors="replace")
  200|     lines = [ln for ln in text.splitlines() if ln.strip()]
  201|     if not lines:
  202|         raise ValueError("empty jsonl")
  203|     last = json.loads(lines[-1])
  204|     return _walk_key(last, key)

### control_plane.monitors:_walk_key  (src/control_plane/monitors.py:132-141)
  132| def _walk_key(obj: Any, dotted: str) -> Any:
  133|     cur: Any = obj
  134|     for part in dotted.split("."):
  135|         if part == "__len__":
  136|             return len(cur)
  137|         if isinstance(cur, dict):
  138|             cur = cur[part]
  139|         else:
  140|             raise KeyError(f"cannot access '{part}' on non-dict at '{dotted}'")
  141|     return cur

### control_plane.monitors:_walk_jsonpath  (src/control_plane/monitors.py:147-187)
  147| def _walk_jsonpath(obj: Any, jsonpath: str) -> Any:
  148|     if not jsonpath:
  149|         return obj
  150|     cur: Any = obj
  151|     parts = [p for p in re.split(r"\.(?![^\[]*\])", jsonpath) if p]
  152|     for part in parts:
  153|         if part == "__len__":
  154|             return len(cur)
  155|         m = _JSONPATH_TOKEN.match(part)
  156|         if m:
  157|             cur = cur[int(m.group(1))]
  158|             continue
  159|         while part.startswith("["):
  160|             m2 = re.match(r"^\[(-?\d+)\]", part)
  161|             if not m2:
  162|                 break
  163|             cur = cur[int(m2.group(1))]
  164|             part = part[m2.end():]
  165|             if not part:
  166|                 break
  167|         if not part:
  168|             continue
  169|         if part == "__len__":
  170|             return len(cur)
  171|         head, _, tail = part.partition("[")
  172|         if head:
  173|             if isinstance(cur, dict):
  174|                 cur = cur[head]
  175|             else:
  176|                 raise KeyError(f"cannot access '{head}' on non-dict")
  177|         while tail:
  178|             m3 = re.match(r"^(-?\d+)\]", tail)
  179|             if not m3:
  180|                 break
  181|             cur = cur[int(m3.group(1))]
  182|             tail = tail[m3.end():]
  183|             if tail.startswith("["):
  184|                 tail = tail[1:]
  185|             else:
  186|                 break
  187|     return cur

### control_plane.monitors:_extract_log_regex  (src/control_plane/monitors.py:213-235)
  213| def _extract_log_regex(path: Path, cfg: Mapping[str, Any]) -> Any:
  214|     pattern = cfg.get("pattern")
  215|     if not pattern:
  216|         raise ValueError("log_regex requires 'pattern'")
  217|     group = int(require(cfg, "group", section_name="control_plane", consumer="monitors"))
  218|     scan = require(cfg, "scan", section_name="control_plane", consumer="monitors")
  219|     size = path.stat().st_size
  220|     if scan == "first":
  221|         read_from = 0
  222|         read_size = min(size, 262144)
  223|     else:
  224|         read_from = max(0, size - 262144)
  225|         read_size = size - read_from
  226|     with path.open("rb") as fh:
  227|         fh.seek(read_from)
  228|         chunk = fh.read(read_size)
  229|     text = chunk.decode("utf-8", errors="replace")
  230|     regex = re.compile(pattern, re.MULTILINE)
  231|     matches = list(regex.finditer(text))
  232|     if not matches:
  233|         raise ValueError("no regex match")
  234|     target = matches[0] if scan == "first" else matches[-1]
  235|     return target.group(group)

### control_plane.monitors:_extract_file_stat  (src/control_plane/monitors.py:238-247)
  238| def _extract_file_stat(path: Path, cfg: Mapping[str, Any]) -> Any:
  239|     attr = require(cfg, "attr", section_name="control_plane", consumer="monitors")
  240|     if attr == "exists":
  241|         return path.exists()
  242|     st = path.stat()
  243|     if attr == "size":
  244|         return st.st_size
  245|     if attr == "mtime":
  246|         return st.st_mtime
  247|     raise ValueError(f"unknown file_stat attr={attr!r}")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- charts.chart_series:ChartSeries.end  src/charts/chart_series.py:95  `def end(self) -> Optional[datetime]:`
TRIVIAL (omitted, <= 4 lines): _extract_json_file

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


============================== PACKET C-0098 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0098 (tier C) - root control_plane.registry:command_categories
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): command_categories -> dump_specs_json [i] -> command_spec_to_json
- Called from: control_plane.server:ControlPlaneAPI.commands_payload

CODE (only these functions are under review; STUBS are context only)
### control_plane.registry:command_categories  (src/control_plane/registry.py:1159-1166)
 1159| def command_categories(specs: tuple[CommandSpec, ...] | None = None) -> list[str]:
 1160|     seen: set[str] = set()
 1161|     out: list[str] = []
 1162|     for spec in (specs or core_command_specs()):
 1163|         if spec.category not in seen:
 1164|             seen.add(spec.category)
 1165|             out.append(spec.category)
 1166|     return out

### control_plane.registry:command_spec_to_json  (src/control_plane/registry.py:1271-1303)
 1271| def command_spec_to_json(spec: CommandSpec) -> dict[str, Any]:
 1272|     return {
 1273|         "id": spec.id,
 1274|         "title": spec.title,
 1275|         "description": spec.description,
 1276|         "category": spec.category,
 1277|         "mode": spec.mode,
 1278|         "script": spec.script,
 1279|         "args_schema": [
 1280|             {
 1281|                 "key": a.key,
 1282|                 "flag": a.flag,
 1283|                 "kind": a.kind,
 1284|                 "required": a.required,
 1285|                 "default": a.default,
 1286|                 "choices": list(a.choices),
 1287|                 "help": a.help,
 1288|                 "positional": a.positional,
 1289|                 "positional_index": a.positional_index,
 1290|                 "applies_to": list(a.applies_to),
 1291|                 "min_val": a.min_val,
 1292|                 "max_val": a.max_val,
 1293|                 "file_glob": a.file_glob,
 1294|                 "auto_default": a.auto_default,
 1295|             }
 1296|             for a in spec.args_schema
 1297|         ],
 1298|         "artifacts": list(spec.artifacts),
 1299|         "success_exit_codes": list(spec.success_exit_codes),
 1300|         "workflow_stage": spec.workflow_stage or spec.category,
 1301|         "quickstart_notes": list(spec.quickstart_notes),
 1302|         "recommended_next_command_ids": list(spec.recommended_next_command_ids),
 1303|     }
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.registry:core_command_specs  src/control_plane/registry.py:206  `def core_command_specs() -> tuple[CommandSpec, ...]:`
TRIVIAL (omitted, <= 4 lines): dump_specs_json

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


============================== PACKET C-0099 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0099 (tier C) - root control_plane.registry:generate_cli_matrix_markdown
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): generate_cli_matrix_markdown -> shell_preview -> render_command -> merge_command_args -> _coerce -> build_command_line
- Called from: control_plane.jobs:JobManager.create_run, scripts.analysis.generate_cli_matrix:main

CODE (only these functions are under review; STUBS are context only)
### control_plane.registry:generate_cli_matrix_markdown  (src/control_plane/registry.py:1306-1339)
 1306| def generate_cli_matrix_markdown(specs: tuple[CommandSpec, ...] | None = None) -> str:
 1307|     lines: list[str] = []
 1308|     chosen = specs or core_command_specs()
 1309|     lines.append("# CLI Matrix (Generated)\n")
 1310|     lines.append("Generated from `src/control_plane/registry.py`.\n")
 1311|     lines.append("| ID | Category | Invocation | Artifacts | Suggested Next |")
 1312|     lines.append("|---|---|---|---|---|")
 1313|     for spec in chosen:
 1314|         seed_args: dict[str, Any] = {}
 1315|         for arg in spec.args_schema:
 1316|             # Seed required args with no default
 1317|             if arg.required and arg.default is None:
 1318|                 if arg.kind == "int":
 1319|                     seed_args[arg.key] = 1
 1320|                 elif arg.kind == "float":
 1321|                     seed_args[arg.key] = 1.0
 1322|                 elif arg.kind == "list":
 1323|                     seed_args[arg.key] = ["VALUE"]
 1324|                 elif arg.kind == "choice" and arg.choices:
 1325|                     seed_args[arg.key] = arg.choices[0]
 1326|                 else:
 1327|                     seed_args[arg.key] = f"<{arg.key}>"
 1328|             # Also fix optional choice args whose default is not in choices
 1329|             elif (arg.kind == "choice" and arg.choices and arg.default is not None
 1330|                   and arg.default not in arg.choices):
 1331|                 seed_args[arg.key] = arg.choices[0]
 1332|         try:
 1333|             preview = shell_preview(render_command(spec, seed_args))
 1334|         except (ValueError, KeyError):
 1335|             preview = f"python -m {spec.script} ..."
 1336|         artifacts = ", ".join(spec.artifacts) if spec.artifacts else "-"
 1337|         suggested = ", ".join(spec.recommended_next_command_ids) if spec.recommended_next_command_ids else "-"
 1338|         lines.append(f"| `{spec.id}` | {spec.category} | `{preview}` | `{artifacts}` | `{suggested}` |")
 1339|     return "\n".join(lines) + "\n"

### control_plane.registry:merge_command_args  (src/control_plane/registry.py:1191-1216)
 1191| def merge_command_args(spec: CommandSpec, user_args: dict[str, Any] | None) -> dict[str, Any]:
 1192|     user_args = user_args or {}
 1193|     merged: dict[str, Any] = {}
 1194|     selected_subcommand: str | None = None
 1195|     for arg in spec.args_schema:
 1196|         if arg.key == "subcommand":
 1197|             selected_subcommand = user_args.get(arg.key, arg.default)
 1198|             break
 1199|     for arg in spec.args_schema:
 1200|         if arg.applies_to and selected_subcommand not in arg.applies_to:
 1201|             merged[arg.key] = None
 1202|             continue
 1203|         value = user_args.get(arg.key, arg.default)
 1204|         if value is None and arg.required:
 1205|             raise ValueError(f"Missing required argument: {arg.key}")
 1206|         if value is not None:
 1207|             value = _coerce(arg.kind, value)
 1208|         if arg.kind == "choice" and value is not None and arg.choices and value not in arg.choices:
 1209|             raise ValueError(f"Invalid value for {arg.key}: {value}. Choices={arg.choices}")
 1210|         if arg.kind in ("int", "float") and value is not None:
 1211|             if arg.min_val is not None and value < arg.min_val:
 1212|                 raise ValueError(f"{arg.key} must be >= {arg.min_val}, got {value}")
 1213|             if arg.max_val is not None and value > arg.max_val:
 1214|                 raise ValueError(f"{arg.key} must be <= {arg.max_val}, got {value}")
 1215|         merged[arg.key] = value
 1216|     return merged

### control_plane.registry:_coerce  (src/control_plane/registry.py:1173-1188)
 1173| def _coerce(kind: str, value: Any) -> Any:
 1174|     if kind == "int":
 1175|         return int(value)
 1176|     if kind == "float":
 1177|         return float(value)
 1178|     if kind == "bool":
 1179|         return bool(value)
 1180|     if kind in ("list", "file-multi"):
 1181|         if value is None:
 1182|             return []
 1183|         if isinstance(value, list):
 1184|             return value
 1185|         if isinstance(value, str):
 1186|             return [v.strip() for v in value.split(",") if v.strip()]
 1187|         raise ValueError(f"Expected list-compatible value, got {type(value)}")
 1188|     return value

### control_plane.registry:build_command_line  (src/control_plane/registry.py:1219-1259)
 1219| def build_command_line(spec: CommandSpec, merged_args: dict[str, Any]) -> list[str]:
 1220|     if spec.mode == "python-file":
 1221|         command = [sys.executable, str(REPO_ROOT / spec.script)]
 1222|     else:
 1223|         command = [sys.executable, "-m", spec.script]
 1224| 
 1225|     positionals = [a for a in spec.args_schema if a.positional]
 1226|     positionals.sort(key=lambda a: a.positional_index)
 1227|     for arg in positionals:
 1228|         value = merged_args.get(arg.key)
 1229|         if value is None:
 1230|             continue
 1231|         if arg.kind in ("list", "file-multi"):
 1232|             for item in list(value):
 1233|                 command.append(str(item))
 1234|         else:
 1235|             command.append(str(value))
 1236| 
 1237|     for arg in spec.args_schema:
 1238|         if arg.positional:
 1239|             continue
 1240|         value = merged_args.get(arg.key)
 1241|         if value is None:
 1242|             continue
 1243|         if arg.kind == "bool":
 1244|             if value:
 1245|                 command.append(arg.flag or "")
 1246|             continue
 1247|         if arg.kind in ("list", "file-multi"):
 1248|             values = list(value)
 1249|             if not values:
 1250|                 continue
 1251|             command.append(arg.flag or "")
 1252|             for item in values:
 1253|                 command.append(str(item))
 1254|             continue
 1255|         if not arg.flag:
 1256|             continue
 1257|         command.extend([arg.flag, str(value)])
 1258| 
 1259|     return [part for part in command if part]
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.registry:core_command_specs  src/control_plane/registry.py:206  `def core_command_specs() -> tuple[CommandSpec, ...]:`
TRIVIAL (omitted, <= 4 lines): shell_preview, render_command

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


============================== PACKET C-0105 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0105 (tier C) - root control_plane.server:ControlPlaneAPI.runs_payload
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneAPI.runs_payload -> JobManager.list_runs [i]
- Called from: control_plane.jobs:JobManager.dashboard_snapshot

CODE (only these functions are under review; STUBS are context only)
### control_plane.jobs:JobManager.list_runs  (src/control_plane/jobs.py:190-202)
  190|     def list_runs(self, query: str = "") -> list[RunRecord]:
  191|         with self._lock:
  192|             runs = list(self._records.values())
  193|         runs.sort(key=lambda r: r.started_at or "", reverse=True)
  194|         if not query:
  195|             return runs
  196|         needle = query.lower().strip()
  197|         if not needle:
  198|             return runs
  199|         return [
  200|             r for r in runs
  201|             if needle in r.run_id.lower() or needle in r.command_id.lower() or needle in json.dumps(r.args).lower()
  202|         ]
TRIVIAL (omitted, <= 4 lines): ControlPlaneAPI.runs_payload

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.snapshot[3]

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

