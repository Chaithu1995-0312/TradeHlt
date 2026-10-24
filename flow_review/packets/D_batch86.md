EPIC-86 TIER D batch 86 (wave D3): 12 flows, ~1177 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0111 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0111 (tier D) - root scripts.analysis.graph_query:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DependencyGraph.cycles -> DependencyGraph.stats [i]
- Called from: scripts.analysis.graph_query:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.graph_query:DependencyGraph.cycles  (scripts/analysis/graph_query.py:186-228)
  186|     def cycles(self) -> str:
  187|         """Find circular dependencies."""
  188|         cycles_list = []
  189| 
  190|         def dfs(node, path, visited):
  191|             if node in path:
  192|                 cycle_start = path.index(node)
  193|                 cycle = path[cycle_start:] + [node]
  194|                 cycles_list.append(cycle)
  195|                 return
  196| 
  197|             if node in visited:
  198|                 return
  199| 
  200|             visited.add(node)
  201|             for neighbor in self.forward_edges[node]:
  202|                 dfs(neighbor, path + [node], visited.copy())
  203| 
  204|         for node in list(self.forward_edges.keys()):
  205|             dfs(node, [], set())
  206| 
  207|         # Deduplicate
  208|         unique = []
  209|         for cycle in cycles_list:
  210|             normalized = tuple(sorted(set(cycle)))
  211|             if normalized not in [tuple(sorted(set(c))) for c in unique]:
  212|                 unique.append(cycle)
  213| 
  214|         result = f"CIRCULAR DEPENDENCIES\n"
  215|         result += "-" * 70 + "\n"
  216| 
  217|         if not unique:
  218|             result += "\n[OK] No cycles detected\n"
  219|         else:
  220|             result += f"\n[WARNING] Found {len(unique)} unique cycles:\n\n"
  221|             for i, cycle in enumerate(unique[:10], 1):
  222|                 result += f"Cycle {i}:\n"
  223|                 for j, node in enumerate(cycle[:-1]):
  224|                     result += f"  {node}\n"
  225|                     result += f"    |\n"
  226|                 result += f"  {cycle[-1]}\n\n"
  227| 
  228|         return result

### scripts.analysis.graph_query:DependencyGraph.stats  (scripts/analysis/graph_query.py:230-257)
  230|     def stats(self) -> str:
  231|         """Overall statistics."""
  232|         # Compute centrality
  233|         in_degree = defaultdict(int)
  234|         out_degree = defaultdict(int)
  235| 
  236|         for src, dst in self.edges:
  237|             in_degree[dst] += 1
  238|             out_degree[src] += 1
  239| 
  240|         most_depended = sorted(in_degree.items(), key=lambda x: x[1], reverse=True)[:5]
  241|         most_dependent = sorted(out_degree.items(), key=lambda x: x[1], reverse=True)[:5]
  242| 
  243|         result = "CODEBASE STATISTICS\n"
  244|         result += "-" * 70 + "\n"
  245|         result += f"\nModules: {len(self.nodes)}\n"
  246|         result += f"Dependencies: {len(self.edges)}\n"
  247|         result += f"Packages: {len(self.packages)}\n"
  248| 
  249|         result += f"\nTOP DEPENDED-ON (bottlenecks):\n"
  250|         for mod, count in most_depended:
  251|             result += f"  {mod:50s} {count:3d} in-edges\n"
  252| 
  253|         result += f"\nTOP DEPENDENT (exporters):\n"
  254|         for mod, count in most_dependent:
  255|             result += f"  {mod:50s} {count:3d} out-edges\n"
  256| 
  257|         return result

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


============================== PACKET D-0112 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0112 (tier D) - root scripts.analysis.graph_query:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> DependencyGraph.__init__ -> DependencyGraph._parse -> DependencyGraph.module_info [i] -> DependencyGraph.downstream [i] -> DependencyGraph.shortest_path [i] -> DependencyGraph.package_info [i] -> DependencyGraph.flow_info [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.graph_query:main  (scripts/analysis/graph_query.py:260-303)
  260| def main():
  261|     parser = argparse.ArgumentParser(
  262|         description="Query the Tradelatest dependency graph",
  263|         formatter_class=argparse.RawDescriptionHelpFormatter,
  264|         epilog=__doc__
  265|     )
  266| 
  267|     parser.add_argument("--module", help="Show dependencies of a module")
  268|     parser.add_argument("--downstream", help="Show modules depending on this")
  269|     parser.add_argument("--path", nargs=2, metavar=("FROM", "TO"), help="Shortest path between modules")
  270|     parser.add_argument("--package", help="Show all modules in a package")
  271|     parser.add_argument("--flow", help="Show a flow's topology")
  272|     parser.add_argument("--cycles", action="store_true", help="Find circular dependencies")
  273|     parser.add_argument("--stats", action="store_true", help="Show overall statistics")
  274| 
  275|     args = parser.parse_args()
  276| 
  277|     if not any([args.module, args.downstream, args.path, args.package, args.flow, args.cycles, args.stats]):
  278|         parser.print_help()
  279|         sys.exit(1)
  280| 
  281|     repo_root = Path(__file__).resolve().parents[2]
  282|     graph_path = repo_root / "graph.dot"
  283| 
  284|     if not graph_path.exists():
  285|         print(f"[ERROR] graph.dot not found at {graph_path}")
  286|         sys.exit(1)
  287| 
  288|     graph = DependencyGraph(graph_path)
  289| 
  290|     if args.module:
  291|         print(graph.module_info(args.module))
  292|     elif args.downstream:
  293|         print(graph.downstream(args.downstream))
  294|     elif args.path:
  295|         print(graph.shortest_path(args.path[0], args.path[1]))
  296|     elif args.package:
  297|         print(graph.package_info(args.package))
  298|     elif args.flow:
  299|         print(graph.flow_info(args.flow))
  300|     elif args.cycles:
  301|         print(graph.cycles())
  302|     elif args.stats:
  303|         print(graph.stats())

### scripts.analysis.graph_query:DependencyGraph.__init__  (scripts/analysis/graph_query.py:28-35)
   28|     def __init__(self, dot_path: Path):
   29|         self.path = dot_path
   30|         self.nodes = set()
   31|         self.edges = []
   32|         self.forward_edges = defaultdict(set)  # node -> [deps]
   33|         self.reverse_edges = defaultdict(set)  # node <- [dependents]
   34|         self.packages = defaultdict(set)
   35|         self._parse()

### scripts.analysis.graph_query:DependencyGraph._parse  (scripts/analysis/graph_query.py:37-55)
   37|     def _parse(self):
   38|         """Parse graph.dot."""
   39|         content = self.path.read_text(encoding='utf-8')
   40| 
   41|         # Parse nodes
   42|         for match in re.finditer(r'"([^"]+)"\s*(?:\[[^\]]*\])?\s*;', content):
   43|             node = match.group(1)
   44|             self.nodes.add(node)
   45|             # Track by package
   46|             pkg = node.split('.')[0]
   47|             self.packages[pkg].add(node)
   48| 
   49|         # Parse edges
   50|         for match in re.finditer(r'"([^"]+)"\s*->\s*"([^"]+)"\s*;', content):
   51|             src, dst = match.group(1), match.group(2)
   52|             if src in self.nodes and dst in self.nodes:
   53|                 self.edges.append((src, dst))
   54|                 self.forward_edges[src].add(dst)
   55|                 self.reverse_edges[dst].add(src)

### scripts.analysis.graph_query:DependencyGraph.module_info  (scripts/analysis/graph_query.py:57-82)
   57|     def module_info(self, module: str):
   58|         """Show all dependencies of a module."""
   59|         if module not in self.nodes:
   60|             return f"[ERROR] Module '{module}' not found"
   61| 
   62|         direct_deps = self.forward_edges[module]
   63|         direct_dependents = self.reverse_edges[module]
   64| 
   65|         result = f"MODULE: {module}\n"
   66|         result += "-" * 70 + "\n"
   67| 
   68|         if direct_deps:
   69|             result += f"\nDEPENDENCIES ({len(direct_deps)}):\n"
   70|             for dep in sorted(direct_deps):
   71|                 result += f"  -> {dep}\n"
   72|         else:
   73|             result += "\nNo direct dependencies\n"
   74| 
   75|         if direct_dependents:
   76|             result += f"\nDEPENDED ON BY ({len(direct_dependents)}):\n"
   77|             for dep in sorted(direct_dependents):
   78|                 result += f"  <- {dep}\n"
   79|         else:
   80|             result += "\nNo modules depend on this\n"
   81| 
   82|         return result

### scripts.analysis.graph_query:DependencyGraph.downstream  (scripts/analysis/graph_query.py:84-107)
   84|     def downstream(self, module: str) -> str:
   85|         """Find all modules that depend on this (transitive)."""
   86|         if module not in self.nodes:
   87|             return f"[ERROR] Module '{module}' not found"
   88| 
   89|         # BFS to find all dependents
   90|         visited = set()
   91|         queue = deque(self.reverse_edges[module])
   92| 
   93|         while queue:
   94|             node = queue.popleft()
   95|             if node in visited:
   96|                 continue
   97|             visited.add(node)
   98|             for dep in self.reverse_edges[node]:
   99|                 queue.append(dep)
  100| 
  101|         result = f"MODULES DEPENDING ON: {module}\n"
  102|         result += "-" * 70 + "\n"
  103|         result += f"\nTransitive dependents ({len(visited)}):\n"
  104|         for node in sorted(visited):
  105|             result += f"  <- {node}\n"
  106| 
  107|         return result

### scripts.analysis.graph_query:DependencyGraph.shortest_path  (scripts/analysis/graph_query.py:109-137)
  109|     def shortest_path(self, src: str, dst: str) -> str:
  110|         """Find shortest import path from src to dst."""
  111|         if src not in self.nodes:
  112|             return f"[ERROR] Source '{src}' not found"
  113|         if dst not in self.nodes:
  114|             return f"[ERROR] Destination '{dst}' not found"
  115| 
  116|         # BFS
  117|         visited = {src}
  118|         queue = deque([(src, [src])])
  119| 
  120|         while queue:
  121|             node, path = queue.popleft()
  122| 
  123|             if node == dst:
  124|                 result = f"SHORTEST PATH: {src} -> {dst}\n"
  125|                 result += "-" * 70 + "\n"
  126|                 result += f"\nPath length: {len(path) - 1}\n"
  127|                 for i, module in enumerate(path):
  128|                     indent = "  " * i
  129|                     result += f"{indent}-> {module}\n"
  130|                 return result
  131| 
  132|             for next_node in self.forward_edges[node]:
  133|                 if next_node not in visited:
  134|                     visited.add(next_node)
  135|                     queue.append((next_node, path + [next_node]))
  136| 
  137|         return f"[ERROR] No path found from {src} to {dst}"

### scripts.analysis.graph_query:DependencyGraph.package_info  (scripts/analysis/graph_query.py:139-151)
  139|     def package_info(self, package: str) -> str:
  140|         """Show all modules in a package."""
  141|         if package not in self.packages:
  142|             return f"[ERROR] Package '{package}' not found"
  143| 
  144|         modules = sorted(self.packages[package])
  145|         result = f"PACKAGE: {package}\n"
  146|         result += "-" * 70 + "\n"
  147|         result += f"\nModules ({len(modules)}):\n"
  148|         for mod in modules:
  149|             result += f"  * {mod}\n"
  150| 
  151|         return result

### scripts.analysis.graph_query:DependencyGraph.flow_info  (scripts/analysis/graph_query.py:153-184)
  153|     def flow_info(self, flow_name: str) -> str:
  154|         """Load and display a flow graph."""
  155|         repo_root = self.path.parent
  156|         flow_path = repo_root / "flow_graphs" / f"{flow_name}.dot"
  157| 
  158|         if not flow_path.exists():
  159|             return f"[ERROR] Flow '{flow_name}' not found. Available: agent, control_plane, governance, research, runtime, telemetry, training"
  160| 
  161|         content = flow_path.read_text(encoding='utf-8')
  162| 
  163|         # Parse flow nodes/edges
  164|         flow_nodes = set()
  165|         for match in re.finditer(r'"([^"]+)"\s*(?:\[[^\]]*\])?\s*;', content):
  166|             flow_nodes.add(match.group(1))
  167| 
  168|         flow_edges = []
  169|         for match in re.finditer(r'"([^"]+)"\s*->\s*"([^"]+)"\s*;', content):
  170|             flow_edges.append((match.group(1), match.group(2)))
  171| 
  172|         result = f"FLOW: {flow_name}\n"
  173|         result += "-" * 70 + "\n"
  174|         result += f"\nModules ({len(flow_nodes)}):\n"
  175|         for node in sorted(flow_nodes):
  176|             result += f"  * {node}\n"
  177| 
  178|         result += f"\nDependencies ({len(flow_edges)}):\n"
  179|         for src, dst in sorted(flow_edges)[:20]:
  180|             result += f"  {src} -> {dst}\n"
  181|         if len(flow_edges) > 20:
  182|             result += f"  ... and {len(flow_edges) - 20} more\n"
  183| 
  184|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.graph_query:DependencyGraph.cycles  scripts/analysis/graph_query.py:186  `def cycles(self) -> str:`  - Find circular dependencies.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.stats[2]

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


============================== PACKET D-0128 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0128 (tier D) - root scripts.analysis.market_language_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): census_s3 -> census_s5 [i] -> census_s6 [i] -> _tokens -> census_s7 [i] -> census_s8 [i] -> _render_md [i] -> _summary [i]
- Called from: scripts.analysis.market_language_census:main, scripts.analysis.market_language_census:run

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.market_language_census:census_s3  (scripts/analysis/market_language_census.py:216-231)
  216| def census_s3(crt_id: dict, enum_rows: list) -> dict:
  217|     identity = crt_id.get("identity") or {}
  218|     crt_edges = []
  219|     for src, targets in (identity.get("valid_transitions") or {}).items():
  220|         for tgt in targets:
  221|             crt_edges.append({"parent": src, "child": tgt})
  222|     enum_edges = []
  223|     for r in enum_rows:
  224|         enum_edges.append({"parent": r["parent"], "child": r["state_name"]})
  225|     return {
  226|         "crt_machine_transition_edges": crt_edges,
  227|         "crt_parent_timeframe_states": identity.get("parent_timeframe_states"),
  228|         "feature_enum_feature_to_state": enum_edges,
  229|         "note": "crt_machine edges are transition edges from crt_state_identity.yaml "
  230|                 "valid_transitions (implementation-evidence), not an inferred hierarchy.",
  231|     }

### scripts.analysis.market_language_census:census_s5  (scripts/analysis/market_language_census.py:287-324)
  287| def census_s5(ont: dict, crt_states: dict, shapes: dict, s1: dict) -> dict:
  288|     enum_names = {r["state_name"] for r in _feature_enum_states(ont)}
  289|     feature_names = {r["name"] for r in s1["rows"]}
  290|     grounded = enum_names | feature_names  # a predicate key is grounded as a feature OR state name
  291|     crt_refs = set()
  292|     for st in (crt_states.get("states") or []):
  293|         for k in (st.get("when") or {}):
  294|             crt_refs.add(k)
  295|     shape_refs = set()
  296|     for sh in (shapes.get("shapes") or []):
  297|         for k in (sh.get("when") or {}):
  298|             shape_refs.add(k)
  299|     planner_req = set()
  300|     try:
  301|         src = PLANNER_PY.read_text(encoding="utf-8")
  302|         chunk = src.split("_REQUIRED_FEATURE_KEYS", 1)[1].split(")", 1)[0]
  303|         planner_req = {x.strip("'\", ") for x in chunk.splitlines()
  304|                        if x.strip().startswith('"') and '"' in x}
  305|         planner_req = {x for x in planner_req if x}
  306|     except Exception:  # noqa: BLE001
  307|         planner_req = set()
  308|     return {
  309|         "chain": [
  310|             {"layer": "OHLCV (source_inputs)",
  311|              "names": list((ont.get("source_inputs") or {}).keys())},
  312|             {"layer": "Features (S1)", "count": s1["_n"]},
  313|             {"layer": "Feature identities referenced by CRT predicates",
  314|              "names": sorted(crt_refs), "not_grounded": sorted(crt_refs - grounded)},
  315|             {"layer": "Feature identities referenced by Shape predicates",
  316|              "names": sorted(shape_refs), "not_grounded": sorted(shape_refs - grounded)},
  317|             {"layer": "Trade-planner required feature keys",
  318|              "names": sorted(planner_req)},
  319|         ],
  320|         "note": "Code relationships, not prose: a feature is bound to a vector slot (S1); "
  321|                 "feature-enum states are declared in ontology states blocks (S2b); CRT/Shape "
  322|                 "predicates reference those state names (verified above); the planner consumes "
  323|                 "the features (required-keys).",
  324|     }

### scripts.analysis.market_language_census:census_s6  (scripts/analysis/market_language_census.py:339-378)
  339| def census_s6(sections: dict, shape_list: list) -> dict:
  340|     label = {r["state_name"]: ("state", "feature_enum")
  341|              for r in sections["s2"]["vocabularies"]["feature_enum"]["rows"]}
  342|     for r in sections["s2"]["vocabularies"]["crt_machine"]["rows"]:
  343|         label[r["state_name"]] = ("state", "crt_machine")
  344|     for r in sections["s2"]["vocabularies"]["smc_choch"]["rows"]:
  345|         label[r["state_name"]] = ("state", "smc_choch")
  346|     for r in sections["s4"]:
  347|         label.setdefault(r["name"], ("trade", r["vocabulary"]))
  348|     for r in sections["s1"]["rows"]:
  349|         label.setdefault(r["name"], ("feature", r["section"]))
  350|     for sh in shape_list:
  351|         if sh.get("name"):
  352|             label.setdefault(sh["name"], ("shape", "shape_layer"))
  353| 
  354|     # 1) EXACT-NAME overlaps — the same word (case-insensitive) used verbatim in >=2 vocabularies.
  355|     occ = defaultdict(set)
  356|     for word, tag in label.items():
  357|         occ[str(word).upper()].add(f"{tag[0]}/{tag[1]}")
  358|     exact = [{"kind": "exact_name", "word": w, "appears_in": sorted(tags)}
  359|              for w, tags in sorted(occ.items()) if len(tags) > 1]
  360| 
  361|     # 2) CONCEPT-TOKEN overlaps — a linguistic stem shared across >=2 vocabularies
  362|     #    (e.g. 'sweep' in feature liquidity_sweep, feature sweep_detected, CRT SWEEP,
  363|     #     shape DoubleSweepTrap). Surfaced, never normalised.
  364|     stem = defaultdict(set)  # stem -> {(type/vocab, original_word)}
  365|     for word, tag in label.items():
  366|         for tok in _tokens(word):
  367|             stem[tok].add((f"{tag[0]}/{tag[1]}", str(word)))
  368|     concept = []
  369|     for tok, members in sorted(stem.items()):
  370|         vocabs = {m[0] for m in members}
  371|         if len(vocabs) >= 2:
  372|             concept.append({
  373|                 "kind": "concept_token",
  374|                 "stem": tok,
  375|                 "vocabularies": sorted(vocabs),
  376|                 "member_words": sorted({m[1].lower() for m in members}),
  377|             })
  378|     return {"exact_name_overlaps": exact, "concept_token_overlaps": concept}

### scripts.analysis.market_language_census:_tokens  (scripts/analysis/market_language_census.py:328-336)
  328| def _tokens(name) -> set:
  329|     """Deterministic tokenisation of a vocabulary word (camelCase + snake_case).
  330| 
  331|     'DoubleSweepTrap' -> {double, sweep, trap}; 'liquidity_sweep' -> {liquidity, sweep};
  332|     'SWEEP' -> {sweep}. Used solely to surface concept-stem overlaps across vocabularies.
  333|     """
  334|     joined = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(name))
  335|     joined = re.sub(r"[^A-Za-z0-9]+", " ", joined)
  336|     return {t.lower() for t in joined.split() if t}

### scripts.analysis.market_language_census:census_s7  (scripts/analysis/market_language_census.py:382-399)
  382| def census_s7(ont: dict, enum_rows: list, shapes: dict, s1: dict) -> dict:
  383|     enum_names = {r["state_name"] for r in enum_rows}
  384|     no_state = [r["name"] for r in s1["rows"]
  385|                 if r["n_states"] == 0 and r["section"] != "source_inputs"]
  386|     undefined_shape_refs = []
  387|     for sh in (shapes.get("shapes") or []):
  388|         for k in (sh.get("when") or {}):
  389|             if k not in enum_names:
  390|                 undefined_shape_refs.append({"shape": sh.get("name"), "ref_key": k})
  391|     no_parent = [r["state_name"] for r in enum_rows if not r["parent"]]
  392|     return {
  393|         "features_with_no_state": sorted(no_state),
  394|         "states_with_no_feature_parent": sorted(no_parent),
  395|         "shape_predicate_keys_referencing_undefined_feature_state": sorted(
  396|             undefined_shape_refs, key=lambda d: (d.get("shape") or "", d.get("ref_key") or "")),
  397|         "note": "Orphans are reported, never silently normalised. A shape.when key that is not a "
  398|                 "declared feature-enum state is a linkage gap to surface.",
  399|     }

### scripts.analysis.market_language_census:census_s8  (scripts/analysis/market_language_census.py:551-572)
  551| def census_s8(sections: dict, shape_list: list) -> list:
  552|     """S8 — single canonical vocabulary table: word | type | parent | vocabulary | source_file."""
  553|     table = []
  554|     for r in sections["s1"]["rows"]:
  555|         table.append({"word": r["name"], "type": "feature", "parent": r["section"],
  556|                       "vocabulary": "feature_schema", "source_file": r["source_file"]})
  557|     for stub in ("crt_machine", "feature_enum", "smc_choch"):
  558|         for r in sections["s2"]["vocabularies"][stub]["rows"]:
  559|             table.append({"word": r["state_name"], "type": "state",
  560|                           "parent": r.get("parent") or "",
  561|                           "vocabulary": stub, "source_file": r.get("source_file", "")})
  562|     for r in sections["s4"]:
  563|         table.append({"word": r["name"], "type": "trade", "parent": r.get("parent") or "",
  564|                       "vocabulary": f"trade/{r.get('vocabulary','')}",
  565|                       "source_file": r["source_file"]})
  566|     for sh in shape_list:
  567|         if sh.get("name"):
  568|             table.append({"word": sh["name"], "type": "shape", "parent": sh.get("family") or "",
  569|                           "vocabulary": "shape_layer", "source_file": _rel(SHAPES)})
  570|     table = [r for r in table if r["word"]]
  571|     table.sort(key=lambda r: (r["word"].upper(), r["type"], r["source_file"]))
  572|     return table

### scripts.analysis.market_language_census:_render_md  (scripts/analysis/market_language_census.py:471-527)
  471| def _render_md(res: dict) -> str:
  472|     L = []
  473|     L.append("# Market Language Census (deterministic)")
  474|     L.append("")
  475|     L.append(f"Generated: `{res['generated_at']}`")
  476|     L.append("")
  477|     L.append("## Authority files (every emitted word is cited to one of these)")
  478|     for a in res["authority_files"]:
  479|         L.append(f"- `{a}`")
  480|     L.append("")
  481|     L.append("## S1 — Feature schema")
  482|     L.append("| name | fm_id | section | lifecycle | formula/source | vector_index | n_states |")
  483|     L.append("|---|---|---|---|---|---|---|")
  484|     for r in res["S1_feature_schema"]["rows"]:
  485|         L.append(f"| {r['name']} | {r['fm_id']} | {r['section']} | {r['lifecycle']} | "
  486|                  f"{r['formula_or_source']!r} | {r['vector_index']} | {r['n_states']} |")
  487|     L.append("")
  488|     L.append("## S2 — State schema (four distinct vocabularies, never merged)")
  489|     for vname in ("crt_machine", "feature_enum", "smc_choch"):
  490|         v = res["S2_state_schema"]["vocabularies"][vname]
  491|         L.append(f"### `{vname}` — {v.get('note','')}  ({v['_n']})")
  492|         L.append("| state | parent | activation | source |")
  493|         L.append("|---|---|---|---|")
  494|         for r in v["rows"]:
  495|             cond = r.get("activation_condition")
  496|             if isinstance(cond, dict):
  497|                 cond = " AND ".join(f"{k}={val}" for k, val in cond.items())
  498|             L.append(f"| {r['state_name']} | {r.get('parent') or ''} | {cond!r} | "
  499|                      f"{r.get('source_file','')} |")
  500|         L.append("")
  501|     L.append("## S6 — Duplicates / overlaps (surfaced, not normalised)")
  502|     L.append("### Exact-name overlaps (same word reused in >=2 vocabularies)")
  503|     L.append("| word | appears in |")
  504|     L.append("|---|---|")
  505|     for o in res["S6_duplicates_overlaps"]["exact_name_overlaps"]:
  506|         L.append(f"| {o['word']} | {', '.join(o['appears_in'])} |")
  507|     L.append("")
  508|     L.append("### Concept-token overlaps (linguistic stem shared across vocabularies)")
  509|     L.append("| stem | vocabularies | member words |")
  510|     L.append("|---|---|---|")
  511|     for o in res["S6_duplicates_overlaps"]["concept_token_overlaps"]:
  512|         L.append(f"| {o['stem']} | {', '.join(o['vocabularies'])} | {', '.join(o['member_words'])} |")
  513|     L.append("")
  514|     L.append("## S7 — Orphans")
  515|     nf = ", ".join(res["S7_orphans"]["features_with_no_state"])
  516|     L.append(f"- features with no declared state: `{nf or '(none)'}`")
  517|     L.append("- shape predicates referencing an undefined feature-state: `%s`" %
  518|              res["S7_orphans"]["shape_predicate_keys_referencing_undefined_feature_state"])
  519|     L.append("")
  520|     L.append("## S8 — Canonical vocabulary")
  521|     L.append("| word | type | parent | vocabulary | source_file |")
  522|     L.append("|---|---|---|---|---|")
  523|     for r in res["S8_canonical_vocabulary"]:
  524|         L.append(f"| {r['word']} | {r['type']} | {r['parent']} | {r['vocabulary']} | "
  525|                  f"{r['source_file']} |")
  526|     L.append("")
  527|     return "\n".join(L)

### scripts.analysis.market_language_census:_summary  (scripts/analysis/market_language_census.py:458-468)
  458| def _summary(res: dict) -> str:
  459|     st = res["S2_state_schema"]["vocabularies"]
  460|     n2 = sum(v["_n"] for v in st.values())
  461|     ov = len(res["S6_duplicates_overlaps"]["exact_name_overlaps"])
  462|     ct = len(res["S6_duplicates_overlaps"]["concept_token_overlaps"])
  463|     orphan_feats = len(res["S7_orphans"]["features_with_no_state"])
  464|     return (f"    S1 features={res['S1_feature_schema']['_n']}  "
  465|             f"states(all-vocabs)={n2}  "
  466|             f"canonical-vocab(S8)={len(res['S8_canonical_vocabulary'])}  "
  467|             f"exact-overlaps(S6)={ov}  concept-overlaps(S6)={ct}  "
  468|             f"orphan-no-state-feats(S7)={orphan_feats}")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.market_language_census:_feature_enum_states  scripts/analysis/market_language_census.py:139  `def _feature_enum_states(ont: dict) -> list:`
- scripts.analysis.market_language_census:_rel  scripts/analysis/market_language_census.py:85  `def _rel(path: Path) -> str:`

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


============================== PACKET D-0134 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0134 (tier D) - root scripts.analysis.ohlcv_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _split_stem -> _sha256 [i] -> logical_rollup [i] -> _git [i] -> render_md [i]
- Called from: scripts.analysis.ohlcv_census:_classify, scripts.analysis.ohlcv_census:build_records, scripts.analysis.ohlcv_census:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.ohlcv_census:_split_stem  (scripts/analysis/ohlcv_census.py:305-313)
  305| def _split_stem(stem: str):
  306|     """Return (symbol, tf, derived_marker) from a filename stem."""
  307|     low = stem.lower()
  308|     marker = next((m for m in _DERIVED_SUFFIX_MARKERS if m in low), None)
  309|     parts = stem.split("_")
  310|     for i, tok in enumerate(parts):
  311|         if tok.upper() in _TF_TOKENS:
  312|             return "_".join(parts[:i]).upper(), tok.upper(), marker
  313|     return None, None, marker

### scripts.analysis.ohlcv_census:_sha256  (scripts/analysis/ohlcv_census.py:161-166)
  161| def _sha256(p: Path) -> str:
  162|     h = hashlib.sha256()
  163|     with open(p, "rb") as f:
  164|         for chunk in iter(lambda: f.read(1 << 20), b""):
  165|             h.update(chunk)
  166|     return h.hexdigest()

### scripts.analysis.ohlcv_census:logical_rollup  (scripts/analysis/ohlcv_census.py:415-437)
  415| def logical_rollup(records: list[dict]) -> list[dict]:
  416|     """One row per logical corpus id over ACTIVE claimants (non-quarantined,
  417|     non-archived, non-derived, OHLCV-schema, canonical name)."""
  418|     active = [r for r in records
  419|               if r["authority_class"] in ("AUTHORITATIVE_RAW", "AUTHORITATIVE_CANONICAL")
  420|               and r["instrument"] != "UNKNOWN"]
  421|     by_logical: dict[str, list[dict]] = {}
  422|     for r in active:
  423|         by_logical.setdefault(r["logical_corpus_id"], []).append(r)
  424|     out = []
  425|     for lid in sorted(by_logical):
  426|         claims = by_logical[lid]
  427|         hashes = sorted({c["sha256"] for c in claims})
  428|         out.append({
  429|             "logical_corpus_id": lid,
  430|             "n_claimants": len(claims),
  431|             "claimant_paths": sorted(c["physical_path"] for c in claims),
  432|             "claimant_families": sorted({c["corpus_family_id"] for c in claims}),
  433|             "distinct_hashes": len(hashes),
  434|             "authority_ambiguous": len(claims) > 1,
  435|             "same_logical_different_bytes": len(claims) > 1 and len(hashes) > 1,
  436|         })
  437|     return out

### scripts.analysis.ohlcv_census:render_md  (scripts/analysis/ohlcv_census.py:441-575)
  441| def render_md(records, rollup, meta) -> str:
  442|     def row(cells):
  443|         return "| " + " | ".join(str(c) for c in cells) + " |"
  444| 
  445|     lines = [
  446|         "# OHLCV Corpus Census — PHASE 1 (OHLCV Truth Closure) PASS A",
  447|         "",
  448|         "| Field | Value |",
  449|         "|---|---|",
  450|         "| Program | Layer-by-layer repository audit (bottom-up) |",
  451|         "| Phase | 1 of 16 — OHLCV Truth |",
  452|         "| Pass | A (Evidence Freeze) |",
  453|         f"| Generated (UTC) | {meta['generated_at_utc']} |",
  454|         f"| Pinned commit | `{meta['repository_commit']}` (worktree DIRTY — hashes pin on-disk bytes) |",
  455|         f"| Branch | `{meta['branch']}` |",
  456|         "| Machine-readable twin | `docs/governance/ohlcv-corpus-fingerprint-manifest-2026-07-10.json` |",
  457|         f"| Generator | `scripts/analysis/ohlcv_census.py` v{SCRIPT_VERSION} (deterministic; stdlib) |",
  458|         "| Verdict | (none — PASS A emits evidence only; closure adjudication is PASS B) |",
  459|         "",
  460|         "**Scope note.** This census inventories PHYSICAL artifacts and applies the",
  461|         "declared identity rules. Inventorying N files is NOT a claim that logical",
  462|         "corpus authority is closed (C2). Timestamps in every scanned file are",
  463|         "tz-NAIVE; 'UTC' is an assumption to be proven per acquisition path in the",
  464|         "temporal-semantics report, not a census finding. Gap statistics here are",
  465|         "session-BLIND raw inter-bar deltas (the session-aware interpretation is",
  466|         "`dataset_integrity._analyze_gaps`'s job) — a weekend close appears as a",
  467|         "'gap' below and that is expected, not a defect.",
  468|         "",
  469|         "## Identity / authority rules applied",
  470|         "",
  471|         "| Rule | Effect |",
  472|         "|---|---|",
  473|     ]
  474|     for rid in sorted(AUTHORITY_RULES):
  475|         lines.append(row([f"`{rid}`", AUTHORITY_RULES[rid]]))
  476| 
  477|     lines += [
  478|         "",
  479|         "## Family summary",
  480|         "",
  481|         "| corpus_family_id | files | OHLCV-schema | rows (sum, scanned) | authority classes |",
  482|         "|---|---|---|---|---|",
  483|     ]
  484|     fams: dict[str, list[dict]] = {}
  485|     for r in records:
  486|         fams.setdefault(r["corpus_family_id"], []).append(r)
  487|     for fam in sorted(fams):
  488|         rs = fams[fam]
  489|         n_ohlcv = sum(1 for r in rs if r["schema_class"] in ("OHLCV", "OHLCV_PLUS_EXTRA"))
  490|         rows_sum = sum(r["rows"] or 0 for r in rs)
  491|         classes = sorted({r["authority_class"] for r in rs})
  492|         lines.append(row([f"`{fam}`", len(rs), n_ohlcv, rows_sum, ", ".join(classes)]))
  493| 
  494|     lines += [
  495|         "",
  496|         "## Logical-corpus rollup (ACTIVE claimants only)",
  497|         "",
  498|         "A logical corpus is AMBIGUOUS when more than one active (non-quarantined,",
  499|         "non-archived, non-derived) physical file claims the same `{SYMBOL}_{TF}`",
  500|         "identity. `same_logical_different_bytes` is the stronger flag: identical",
  501|         "logical name resolving to different data.",
  502|         "",
  503|         "| logical_corpus_id | claimants | families | distinct hashes | AMBIGUOUS | different bytes |",
  504|         "|---|---|---|---|---|---|",
  505|     ]
  506|     for lr in rollup:
  507|         lines.append(row([
  508|             f"`{lr['logical_corpus_id']}`", lr["n_claimants"],
  509|             ", ".join(f"`{f}`" for f in lr["claimant_families"]),
  510|             lr["distinct_hashes"],
  511|             "**YES**" if lr["authority_ambiguous"] else "no",
  512|             "**YES**" if lr["same_logical_different_bytes"] else "no",
  513|         ]))
  514|     n_amb = sum(1 for lr in rollup if lr["authority_ambiguous"])
  515|     n_diff = sum(1 for lr in rollup if lr["same_logical_different_bytes"])
  516|     lines += [
  517|         "",
  518|         f"**{len(rollup)} logical corpora; {n_amb} AMBIGUOUS; "
  519|         f"{n_diff} with same-logical-different-bytes.**",
  520|         "",
  521|         "## Physical artifact census",
  522|         "",
  523|         "Full per-artifact detail (all fields incl. per-format timestamp counts and",
  524|         "authority evidence text) lives in the machine twin. `dupTS`/`oOo` = duplicate /",
  525|         "out-of-order timestamp COUNTS (the runtime loader raises on the first; census",
  526|         "counts all). `gaps` = inter-bar deltas > modal (session-blind).",
  527|         "",
  528|         "| id | path | class | conf | schema | rows | first ts | last ts | modal(s) | gaps | dupTS | oOo | zeroVol | negV | OHLCviol | dupGrp |",
  529|         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
  530|     ]
  531|     for r in records:
  532|         lines.append(row([
  533|             r["physical_artifact_id"], f"`{r['physical_path']}`",
  534|             r["authority_class"], r["authority_confidence"], r["schema_class"],
  535|             r.get("rows", ""), r.get("first_timestamp") or "", r.get("last_timestamp") or "",
  536|             r.get("modal_delta_seconds", ""), r.get("gap_events_gt_modal", ""),
  537|             r.get("duplicate_timestamps", ""), r.get("out_of_order_timestamps", ""),
  538|             r.get("zero_volume_rows", ""), r.get("negative_volume_rows", ""),
  539|             r.get("ohlc_violations", ""), r.get("duplicate_content_group") or "",
  540|         ]))
  541| 
  542|     all_zero = [r for r in records if r.get("volume_all_zero")]
  543|     lines += [
  544|         "",
  545|         "## Latent volume-substitution exposure",
  546|         "",
  547|         "`FeaturePipeline.compute_volume_features` (src/features/feature_pipeline.py:202-233)",
  548|         "substitutes `high-low` into `volume` when a frame's volume column is ALL-zero.",
  549|         f"Artifacts whose ENTIRE volume column is zero (would activate the proxy): "
  550|         f"**{len(all_zero)}**",
  551|     ]
  552|     for r in all_zero:
  553|         lines.append(f"- `{r['physical_path']}` ({r['authority_class']})")
  554|     lines += [
  555|         "",
  556|         "## What this census did NOT do",
  557|         "",
  558|         "- No closure verdict, no BLOCKER adjudication (PASS B).",
  559|         "- No session-aware gap gating (that is `dataset_integrity.validate_dataset`).",
  560|         "- No remediation, no file moves, no quarantining.",
  561|         "- No economic claim of any kind.",
  562|         "- Parquet artifacts hashed but not parsed (stdlib constraint) — stats UNKNOWN.",
  563|         "",
  564|         "```text",
  565|         f"OHLCV_CENSUS_FILES = {len(records)}",
  566|         f"OHLCV_CENSUS_LOGICAL = {len(rollup)}",
  567|         f"OHLCV_CENSUS_AMBIGUOUS_LOGICAL = {n_amb}",
  568|         f"OHLCV_CENSUS_SAME_LOGICAL_DIFFERENT_BYTES = {n_diff}",
  569|         f"OHLCV_CENSUS_ALL_ZERO_VOLUME_FILES = {len(all_zero)}",
  570|         "OHLCV_CENSUS_STATUS = EVIDENCE_FROZEN",
  571|         "NEXT = PASS-A lineage / temporal / contradiction artifacts; closure = PASS B",
  572|         "```",
  573|         "",
  574|     ]
  575|     return "\n".join(lines)
TRIVIAL (omitted, <= 4 lines): _git

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], row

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


============================== PACKET D-0137 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0137 (tier D) - root scripts.analysis.p1_sweep_memory_diag:_reset_with_memory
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _reset_with_memory -> _process_with_memory [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p1_sweep_memory_diag:_process_with_memory  (scripts/analysis/p1_sweep_memory_diag.py:74-97)
   74| def _process_with_memory(self, candle, htf_candle_id):
   75|     # Only inject when: RANGE state, no current sweep_event, persistent dir exists
   76|     last_dir = getattr(self.state, "_last_sweep_dir", None)
   77|     if (
   78|         self.state.current_state == CRTState.RANGE
   79|         and self.state.sweep_event is None
   80|         and last_dir is not None
   81|     ):
   82|         # Synthetic stub -- only `direction` matters for double_confirmed check:
   83|         #   double_confirmed = prev_sweep is not None and prev_sweep.direction != direction
   84|         stub = SweepEvent(
   85|             direction=last_dir,
   86|             price=0.0,
   87|             candle=candle,
   88|             candle_index=self.state.current_candle_index,
   89|         )
   90|         self.state.sweep_event = stub           # visible to detect_sweep via self.state
   91|         result = _orig_process(self, candle, htf_candle_id)
   92|         # Restore: if no real sweep fired, detect_sweep returned None and the stub
   93|         # was never replaced by try_range_to_sweep -- clear it so it does not bleed.
   94|         if self.state.sweep_event is stub:
   95|             self.state.sweep_event = None
   96|         return result
   97|     return _orig_process(self, candle, htf_candle_id)
TRIVIAL (omitted, <= 4 lines): _reset_with_memory

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.crt_engine_v2.SweepEvent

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


============================== PACKET D-0138 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0138 (tier D) - root scripts.analysis.p2_disp_exemption_diag:_should_reset_with_disp_exemption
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _should_reset_with_disp_exemption -> pct [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p2_disp_exemption_diag:_should_reset_with_disp_exemption  (scripts/analysis/p2_disp_exemption_diag.py:69-81)
   69| def _should_reset_with_disp_exemption(self, state, current_candle, current_htf_id):
   70|     if state.active_range is None:
   71|         return False, ""
   72|     # Protect active trades (unchanged from original)
   73|     if state.active_trade and state.active_trade.status in ("OPEN", "TP1"):
   74|         return False, ""
   75|     # HTF exemption: extended to include DISPLACEMENT
   76|     if current_htf_id != state.active_range.htf_candle_id:
   77|         if state.current_state in (CRTState.DISPLACEMENT, CRTState.EXPANSION, CRTState.RETEST):
   78|             return False, ""   # <- only change vs original: DISPLACEMENT added
   79|         return True, f"HTF changed: {state.active_range.htf_candle_id} -> {current_htf_id}"
   80|     # Retrace and extension: pass through to original (retrace/extension guards unchanged)
   81|     return _orig_should_reset(self, state, current_candle, current_htf_id)
TRIVIAL (omitted, <= 4 lines): pct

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


============================== PACKET D-0139 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0139 (tier D) - root scripts.analysis.p3a_zone_attribution_diag:_process_zone_logging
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _process_zone_logging -> _record_zone_meta [i] -> _resolve_data_file [i] -> _bucket [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p3a_zone_attribution_diag:_process_zone_logging  (scripts/analysis/p3a_zone_attribution_diag.py:77-94)
   77| def _process_zone_logging(self, candle, htf_candle_id):
   78|     rng = self.state.active_range
   79|     ret = getattr(self.state, "retest_candle", None)
   80|     if rng is not None and ret is not None:
   81|         span   = rng.h_ref - rng.l_ref
   82|         entry  = ret.close
   83|         _zone_ctx.clear()
   84|         _zone_ctx.update({
   85|             "h_ref":          round(rng.h_ref, 6),
   86|             "l_ref":          round(rng.l_ref, 6),
   87|             "entry_price":    round(entry, 6),
   88|             "zone_pct":       round((entry - rng.l_ref) / span, 4) if span > 0 else 0.5,
   89|             "range_size_pct": round(span / max(entry, 1e-9), 4),
   90|             "direction":      self.state.direction.value if self.state.direction else None,
   91|         })
   92|     else:
   93|         _zone_ctx.clear()
   94|     return _orig_process(self, candle, htf_candle_id)

### scripts.analysis.p3a_zone_attribution_diag:_record_zone_meta  (scripts/analysis/p3a_zone_attribution_diag.py:106-111)
  106| def _record_zone_meta(self, event_type, candle, **kwargs):
  107|     if event_type == "FILTER_REJECTED" and "zone" in kwargs.get("reason", "").lower():
  108|         meta = dict(kwargs.get("metadata") or {})
  109|         meta.update(copy.copy(_zone_ctx))   # shallow copy: all values are scalars
  110|         kwargs["metadata"] = meta
  111|     return _orig_record(self, event_type, candle, **kwargs)

### scripts.analysis.p3a_zone_attribution_diag:_resolve_data_file  (scripts/analysis/p3a_zone_attribution_diag.py:128-144)
  128| def _resolve_data_file(instrument: str, csv_override: str | None) -> str:
  129|     if csv_override:
  130|         p = Path(csv_override)
  131|         if not p.exists():
  132|             sys.exit(f"[ERROR] --csv path not found: {csv_override}")
  133|         return str(p)
  134|     candidates = [
  135|         _ROOT / "data" / f"{instrument}_M15.csv",
  136|         _ROOT / "data" / f"{instrument}_M15_2year.csv",
  137|         _ROOT / "data" / f"{instrument}_M15_2year.xlsx",
  138|         _ROOT / "data" / f"{instrument}_M15.xlsx",
  139|     ]
  140|     for c in candidates:
  141|         if c.exists():
  142|             return str(c)
  143|     checked = "\n  ".join(str(c) for c in candidates)
  144|     sys.exit(f"[ERROR] No data file found for {instrument}. Checked:\n  {checked}")

### scripts.analysis.p3a_zone_attribution_diag:_bucket  (scripts/analysis/p3a_zone_attribution_diag.py:234-251)
  234| def _bucket(pct, direction):
  235|     """Which relaxation threshold would admit this setup?"""
  236|     if direction == "LONG":
  237|         pos = pct          # LONG: zone_pct = (entry - l_ref) / span; lower = deeper discount
  238|         if pos <= 0.50: return "passes_baseline (<=50%)"
  239|         if pos <= 0.55: return "passes_at_55%"
  240|         if pos <= 0.60: return "passes_at_60%"
  241|         if pos <= 0.67: return "passes_at_67%"
  242|         return "blocked_above_67%"
  243|     else:
  244|         # SHORT: entry must be ABOVE mid; zone_pct = (entry - l_ref) / span
  245|         # SHORT rejection means entry < mid, i.e., zone_pct < 0.50
  246|         pos = 1.0 - pct    # distance from top; higher = deeper premium
  247|         if pos <= 0.50: return "passes_baseline (>=50%)"
  248|         if pos <= 0.55: return "passes_at_55%"
  249|         if pos <= 0.60: return "passes_at_60%"
  250|         if pos <= 0.67: return "passes_at_67%"
  251|         return "blocked_above_67%"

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


============================== PACKET D-0142 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0142 (tier D) - root scripts.analysis.p3c1_build_trade_audit:_build_trade_audited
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _build_trade_audited -> _lineage_hash -> _resolve_data_file [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p3c1_build_trade_audit:_build_trade_audited  (scripts/analysis/p3c1_build_trade_audit.py:93-204)
   93| def _build_trade_audited(self, state, risk_engine=None):
   94|     """
   95|     Snapshot state immediately before calling original build_trade.
   96|     Determines which guard clause (if any) will fire, without calling it
   97|     — then calls original and records actual outcome.
   98|     """
   99|     # Determine which fields are present / absent
  100|     has_range   = state.active_range is not None
  101|     has_sweep   = getattr(state, "sweep_event", None) is not None
  102|     has_disp    = getattr(state, "displacement_candle", None) is not None
  103|     has_retest  = getattr(state, "retest_candle", None) is not None
  104|     direction   = state.direction
  105|     # Direct access, no getattr default (a default could only mask a rename).
  106|     atr         = state.atr_abs   # ABSOLUTE atr, NOT the close-relative FM-041 `atr`
  107|     atr_present = isinstance(atr, float) and atr > 0
  108|     risk_score  = state.risk_score
  109|     cached_feats = state.cached_features or {}
  110| 
  111|     # Lineage depth: count of non-None lineage anchor fields
  112|     lineage_depth = sum([has_range, has_sweep, has_disp, has_retest,
  113|                          direction != Direction.NONE if direction else False,
  114|                          atr_present])
  115| 
  116|     # Missing dependencies (explicit list, not just first guard)
  117|     missing_deps = []
  118|     if not has_range:             missing_deps.append("active_range")
  119|     if not has_sweep:             missing_deps.append("sweep_event")
  120|     if not has_disp:              missing_deps.append("displacement_candle")
  121|     if not has_retest:            missing_deps.append("retest_candle")
  122|     if direction == Direction.NONE: missing_deps.append("direction")
  123|     if not atr_present:           missing_deps.append("atr")
  124| 
  125|     # State hash — verifies build_trade does not mutate lineage objects
  126|     hash_before = _lineage_hash(state)
  127| 
  128|     # Predict guard outcome (first guard that fires)
  129|     predicted_guard = None
  130|     if not has_range or not has_sweep:
  131|         predicted_guard = "missing range or sweep"
  132|     elif not has_disp:
  133|         predicted_guard = "no displacement candle"
  134|     elif direction == Direction.NONE:
  135|         predicted_guard = "direction NONE"
  136|     else:
  137|         predicted_guard = None  # should succeed (may still fail on inverted SL)
  138| 
  139|     # Intent classification (mirrors _derive_trade_intent)
  140|     _intent = "n/a"
  141|     if cached_feats:
  142|         try:
  143|             _intent = ExecutionEngine._derive_trade_intent(
  144|                 cached_feats, crt_cfg.breakout_disp_threshold, direction)   # EPIC-84 A3b
  145|         except Exception:
  146|             _intent = "error"
  147| 
  148|     record = {
  149|         # --- Execution contract fields (new) ---
  150|         "build_trade_success":   None,           # filled after call
  151|         "missing_dependencies":  missing_deps,   # list of absent required fields
  152|         "lineage_depth":         lineage_depth,  # 0-6 (6 = all anchors present)
  153|         "state_hash_before":     hash_before,    # 12-char SHA prefix
  154|         "state_hash_after":      None,           # filled after call
  155|         # --- Existing fields ---
  156|         "has_range":     has_range,
  157|         "has_sweep":     has_sweep,
  158|         "has_disp":      has_disp,
  159|         "has_retest":    has_retest,
  160|         "direction":     direction.value if direction else "NONE",
  161|         "atr":           round(atr, 8) if isinstance(atr, float) else atr,
  162|         "has_risk_score": risk_score is not None,
  163|         "risk_score_val": round(risk_score.final, 4) if risk_score and hasattr(risk_score, "final") else None,
  164|         "cached_features_keys": sorted(cached_feats.keys()) if cached_feats else [],
  165|         "n_cached_features": len(cached_feats),
  166|         "predicted_guard": predicted_guard,
  167|         "intent": _intent,
  168|         # Geometry snapshot (for zone position and SL inputs)
  169|         "sweep_price":      round(state.sweep_event.price, 6) if has_sweep else None,
  170|         "disp_low":         round(state.displacement_candle.low,  6) if has_disp else None,
  171|         "disp_high":        round(state.displacement_candle.high, 6) if has_disp else None,
  172|         "retest_close":     round(state.retest_candle.close, 6) if has_retest else None,
  173|         "range_h_ref":      round(state.active_range.h_ref, 6) if has_range else None,
  174|         "range_l_ref":      round(state.active_range.l_ref, 6) if has_range else None,
  175|         # Zone position at build_trade time (for comparison with P3a zone_pct)
  176|         "zone_pct": None,
  177|     }
  178| 
  179|     if has_range and has_retest:
  180|         span = state.active_range.h_ref - state.active_range.l_ref
  181|         if span > 0:
  182|             record["zone_pct"] = round(
  183|                 (state.retest_candle.close - state.active_range.l_ref) / span, 4
  184|             )
  185| 
  186|     # Call original
  187|     result = _orig_build_trade(self, state, risk_engine)
  188| 
  189|     # Post-call: verify no lineage mutation and record outcome
  190|     hash_after = _lineage_hash(state)
  191|     record["state_hash_after"]   = hash_after
  192|     record["build_trade_success"] = result is not None
  193|     record["outcome"] = "SUCCESS" if result is not None else "FAILED"
  194|     if result is not None:
  195|         record["trade_id"] = result.id
  196|         record["entry"]    = round(result.entry_price, 6)
  197|         record["sl"]       = round(result.sl_price,    6)
  198|         record["tp1"]      = round(result.tp1_price,   6)
  199|         record["tp2"]      = round(result.tp2_price,   6)
  200|         record["risk_dist"] = round(abs(result.entry_price - result.sl_price), 6)
  201|         record["risk_pct"] = result.risk_pct
  202| 
  203|     _audit_records.append(record)
  204|     return result

### scripts.analysis.p3c1_build_trade_audit:_lineage_hash  (scripts/analysis/p3c1_build_trade_audit.py:79-90)
   79| def _lineage_hash(state) -> str:
   80|     """SHA-256 (12-char prefix) of object identities for the 5 lineage anchors.
   81|     Identical hash before/after confirms build_trade does NOT mutate lineage fields."""
   82|     parts = [
   83|         id(state.active_range)                                      if state.active_range is not None else "None",
   84|         id(getattr(state, "sweep_event", None))                     if getattr(state, "sweep_event", None) is not None else "None",
   85|         id(getattr(state, "displacement_candle", None))             if getattr(state, "displacement_candle", None) is not None else "None",
   86|         id(getattr(state, "retest_candle", None))                   if getattr(state, "retest_candle", None) is not None else "None",
   87|         state.direction.value if state.direction else "NONE",
   88|     ]
   89|     raw = "|".join(str(p) for p in parts).encode()
   90|     return hashlib.sha256(raw).hexdigest()[:12]

### scripts.analysis.p3c1_build_trade_audit:_resolve_data_file  (scripts/analysis/p3c1_build_trade_audit.py:220-236)
  220| def _resolve_data_file(instrument: str, csv_override: str | None) -> str:
  221|     if csv_override:
  222|         p = Path(csv_override)
  223|         if not p.exists():
  224|             sys.exit(f"[ERROR] --csv path not found: {csv_override}")
  225|         return str(p)
  226|     candidates = [
  227|         _ROOT / "data" / f"{instrument}_M15.csv",
  228|         _ROOT / "data" / f"{instrument}_M15_2year.csv",
  229|         _ROOT / "data" / f"{instrument}_M15_2year.xlsx",
  230|         _ROOT / "data" / f"{instrument}_M15.xlsx",
  231|     ]
  232|     for c in candidates:
  233|         if c.exists():
  234|             return str(c)
  235|     checked = "\n  ".join(str(c) for c in candidates)
  236|     sys.exit(f"[ERROR] No data file found for {instrument}. Checked:\n  {checked}")
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:ExecutionEngine._derive_trade_intent  src/config_layer/crt_engine_v2.py:2588  `def _derive_trade_intent(inputs: dict, breakout_disp_threshold: float,`  - Classify trade intent for TP1 multiplier selection (EPIC-84 A3b).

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


============================== PACKET D-0144 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0144 (tier D) - root scripts.analysis.p4_execution_intent_attribution:_record_with_attribution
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _record_with_attribution -> _build_trade_with_attribution [i] -> _capture_state -> _resolve_data_file [i] -> _safe [i] -> _fmt -> _stat [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p4_execution_intent_attribution:_record_with_attribution  (scripts/analysis/p4_execution_intent_attribution.py:180-192)
  180| def _record_with_attribution(self, event_type, candle, **kwargs):
  181|     if event_type == "FILTER_REJECTED":
  182|         reason = kwargs.get("reason", "")
  183|         snap = _capture_state(self._state, reason, candle)
  184|         snap["filter_reason"] = reason
  185|         if "zone" in reason.lower():
  186|             snap["filter_type"] = "zone"
  187|         elif "off_session" in reason.lower():
  188|             snap["filter_type"] = "session"
  189|         else:
  190|             snap["filter_type"] = "other"
  191|         _rejected_setups.append(snap)
  192|     return _orig_record(self, event_type, candle, **kwargs)

### scripts.analysis.p4_execution_intent_attribution:_build_trade_with_attribution  (scripts/analysis/p4_execution_intent_attribution.py:203-217)
  203| def _build_trade_with_attribution(self, state, risk_engine=None):
  204|     result = _orig_build_trade(self, state, risk_engine)
  205|     if result is not None:
  206|         # Use the candle from retest_candle as the "entry candle" proxy
  207|         # (retest_candle IS the entry candle at this point)
  208|         ret = getattr(state, "retest_candle", None)
  209|         snap = _capture_state(state, "EXECUTED", ret)
  210|         snap["trade_id"]    = result.id
  211|         snap["entry_price"] = round(result.entry_price, 6)
  212|         snap["sl"]          = round(result.sl_price,    6)
  213|         snap["risk_dist"]   = round(abs(result.entry_price - result.sl_price), 6)
  214|         snap["risk_pct"]    = result.risk_pct
  215|         snap["filter_type"] = "executed"
  216|         _executed_setups.append(snap)
  217|     return result

### scripts.analysis.p4_execution_intent_attribution:_capture_state  (scripts/analysis/p4_execution_intent_attribution.py:90-171)
   90| def _capture_state(state, label: str, candle=None) -> dict:
   91|     feats = state.cached_features or {}
   92|     rng   = state.active_range
   93|     ret   = getattr(state, "retest_candle", None)
   94| 
   95|     zone_pct = None
   96|     if rng is not None and ret is not None:
   97|         span = rng.h_ref - rng.l_ref
   98|         if span > 0:
   99|             zone_pct = round((ret.close - rng.l_ref) / span, 4)
  100| 
  101|     # Session from candle timestamp
  102|     session_name = "UNKNOWN"
  103|     if candle is not None:
  104|         ts_time = candle.timestamp.time()
  105|         from datetime import time as _time
  106|         _session_map = {
  107|             "LONDON":  (_time(7,  0), _time(10, 0)),
  108|             "NEWYORK": (_time(13, 0), _time(16, 0)),
  109|             "ASIA":    (_time(0,  0), _time(3,  0)),
  110|         }
  111|         for _name, (_start, _end) in _session_map.items():
  112|             if _start <= ts_time <= _end:
  113|                 session_name = _name
  114|                 break
  115|         else:
  116|             session_name = "OFF_SESSION"
  117| 
  118|     # Intent
  119|     _intent = "n/a"
  120|     try:
  121|         _intent = ExecutionEngine._derive_trade_intent(
  122|             feats, crt_cfg.breakout_disp_threshold, state.direction)   # EPIC-84 A3b
  123|     except Exception:
  124|         pass
  125| 
  126|     rs = state.risk_score
  127| 
  128|     # candles_since_sweep: NOT stored in cached_features — computed from engine state.
  129|     # Using None (not 0) when either index is unavailable to avoid silently encoding missing→0.
  130|     _cur_idx = getattr(state, "current_candle_index", None)
  131|     _ret_idx = getattr(state, "retest_candle_index",  None)
  132|     _csr = (max(0, _cur_idx - _ret_idx)
  133|             if (_cur_idx is not None and _ret_idx is not None) else None)
  134| 
  135|     # double_sweep is stored in cached_features as bool (False in this dataset);
  136|     # explicit int() conversion keeps it numeric for _stat() comparisons.
  137|     _ds = feats.get("double_sweep", None)
  138|     _ds = int(_ds) if _ds is not None else None
  139| 
  140|     return {
  141|         "label":               label,
  142|         "direction":           state.direction.value if state.direction else "NONE",
  143|         "zone_pct":            zone_pct,
  144|         "session":             session_name,
  145|         "intent":              _intent,
  146|         "risk_score_final":    round(rs.final, 4)          if rs else None,
  147|         "risk_score_sweep":    round(rs.sweep_score, 4)    if rs else None,
  148|         "risk_score_breakout": round(rs.breakout_score, 4) if rs else None,
  149|         "risk_score_retest":   round(rs.retest_score, 4)   if rs else None,
  150|         "risk_score_time":     round(rs.time_score, 4)     if rs else None,
  151|         "risk_score_decay":    round(rs.decay_factor, 4)   if rs else None,
  152|         # Canonical features from cached_features (see crt_engine_v2.py:737-744)
  153|         # Present: retest_depth, body_ratio, disp_strength, double_sweep, session, retest_index
  154|         # Absent:  momentum_score, volume_ratio, volume_spike, sweep_detected, candles_since_sweep
  155|         "retest_depth":        float(feats.get("retest_depth",  0.0)) if "retest_depth"  in feats else None,
  156|         "disp_strength":       float(feats.get("disp_strength", 0.0)) if "disp_strength" in feats else None,
  157|         "body_ratio":          float(feats.get("body_ratio",    0.0)) if "body_ratio"    in feats else None,
  158|         "candles_since_sweep": _csr,  # derived from engine state, NOT cached_features
  159|         "double_sweep":        _ds,    # stored as bool in cached_features; None if absent
  160|         # Genuinely absent from cached_features (show None so _stat() reports 'n/a' correctly)
  161|         "momentum_score":      None,
  162|         "sweep_detected":      None,
  163|         "volume_ratio":        None,
  164|         "volume_spike":        None,
  165|         "n_feats":             len(feats),
  166|         # Range geometry
  167|         "range_h_ref":         round(rng.h_ref, 6) if rng else None,
  168|         "range_l_ref":         round(rng.l_ref, 6) if rng else None,
  169|         "entry_close":         round(ret.close, 6) if ret else None,
  170|         "timestamp":           str(candle.timestamp) if candle else None,
  171|     }

### scripts.analysis.p4_execution_intent_attribution:_resolve_data_file  (scripts/analysis/p4_execution_intent_attribution.py:233-249)
  233| def _resolve_data_file(instrument: str, csv_override: str | None) -> str:
  234|     if csv_override:
  235|         p = Path(csv_override)
  236|         if not p.exists():
  237|             sys.exit(f"[ERROR] --csv path not found: {csv_override}")
  238|         return str(p)
  239|     candidates = [
  240|         _ROOT / "data" / f"{instrument}_M15.csv",
  241|         _ROOT / "data" / f"{instrument}_M15_2year.csv",
  242|         _ROOT / "data" / f"{instrument}_M15_2year.xlsx",
  243|         _ROOT / "data" / f"{instrument}_M15.xlsx",
  244|     ]
  245|     for c in candidates:
  246|         if c.exists():
  247|             return str(c)
  248|     checked = "\n  ".join(str(c) for c in candidates)
  249|     sys.exit(f"[ERROR] No data file found for {instrument}. Checked:\n  {checked}")

### scripts.analysis.p4_execution_intent_attribution:_stat  (scripts/analysis/p4_execution_intent_attribution.py:301-314)
  301| def _stat(lst, key, filter_fn=None):
  302|     vals = [r[key] for r in lst if r.get(key) is not None]
  303|     if filter_fn:
  304|         vals = [v for v in vals if filter_fn(v)]
  305|     if not vals:
  306|         return {"n": 0, "mean": None, "med": None, "min": None, "max": None}
  307|     s = sorted(vals)
  308|     return {
  309|         "n":   len(s),
  310|         "mean": round(statistics.mean(s), 4),
  311|         "med":  round(statistics.median(s), 4),
  312|         "min":  round(min(s), 4),
  313|         "max":  round(max(s), 4),
  314|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:ExecutionEngine._derive_trade_intent  src/config_layer/crt_engine_v2.py:2588  `def _derive_trade_intent(inputs: dict, breakout_disp_threshold: float,`  - Classify trade intent for TP1 multiplier selection (EPIC-84 A3b).
TRIVIAL (omitted, <= 4 lines): _safe, _fmt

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


============================== PACKET D-0155 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0155 (tier D) - root scripts.analysis.phase1_shadow_create_economic_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _git -> _md_table [i]
- Called from: scripts.analysis.phase1_shadow_create_economic_census:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_create_economic_census:_git  (scripts/analysis/phase1_shadow_create_economic_census.py:85-97)
   85| def _git() -> dict:
   86|     try:
   87|         sha = subprocess.check_output(
   88|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT), text=True
   89|         ).strip()
   90|         dirty = bool(
   91|             subprocess.check_output(
   92|                 ["git", "status", "--porcelain"], cwd=str(_ROOT), text=True
   93|             ).strip()
   94|         )
   95|         return {"git_sha": sha, "tree_dirty": dirty}
   96|     except Exception:
   97|         return {"git_sha": None, "tree_dirty": None}

### scripts.analysis.phase1_shadow_create_economic_census:_md_table  (scripts/analysis/phase1_shadow_create_economic_census.py:448-461)
  448| def _md_table(rows: list[dict], title: str) -> list[str]:
  449|     lines = [f"## {title}", "", "| Feature | Bucket | n | E | E_AL | lift | PF | WR | power |",
  450|              "|---|---|---:|---:|---:|---:|---:|---:|---|"]
  451|     for r in rows:
  452|         e = "n/a" if r["E"] is None else f"{r['E']:+.4f}"
  453|         ea = "n/a" if r["E_always_long"] is None else f"{r['E_always_long']:+.4f}"
  454|         lf = "n/a" if r["lift_vs_al"] is None else f"{r['lift_vs_al']:+.4f}"
  455|         pf = "n/a" if r["PF"] is None else f"{r['PF']:.3f}"
  456|         wr = "n/a" if r["win_rate"] is None else f"{r['win_rate']:.3f}"
  457|         lines.append(
  458|             f"| {r['feature']} | {r['bucket']} | {r['n']} | {e} | {ea} | {lf} | {pf} | {wr} | {r['power']} |"
  459|         )
  460|     lines.append("")
  461|     return lines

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


============================== PACKET D-0156 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0156 (tier D) - root scripts.analysis.phase1_shadow_create_economic_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _finite -> _tb_dir [i] -> _hour_bucket [i] -> _net [i] -> _mfe_mae [i] -> _score -> _pf -> bucket_table [i]
- Called from: scripts.analysis.phase1_shadow_create_economic_census:attach_features, scripts.analysis.phase1_shadow_create_economic_census:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_create_economic_census:_finite  (scripts/analysis/phase1_shadow_create_economic_census.py:329-336)
  329| def _finite(v: Any) -> Optional[float]:
  330|     try:
  331|         x = float(v)
  332|     except (TypeError, ValueError):
  333|         return None
  334|     if math.isnan(x) or math.isinf(x):
  335|         return None
  336|     return x

### scripts.analysis.phase1_shadow_create_economic_census:_tb_dir  (scripts/analysis/phase1_shadow_create_economic_census.py:124-131)
  124| def _tb_dir(tb: Any) -> Optional[str]:
  125|     try:
  126|         v = float(tb)
  127|     except (TypeError, ValueError):
  128|         return None
  129|     if math.isnan(v) or v == 0:
  130|         return None
  131|     return "LONG" if v > 0 else "SHORT"

### scripts.analysis.phase1_shadow_create_economic_census:_hour_bucket  (scripts/analysis/phase1_shadow_create_economic_census.py:134-147)
  134| def _hour_bucket(hour: Any) -> str:
  135|     try:
  136|         h = int(hour)
  137|     except (TypeError, ValueError):
  138|         return "UNKNOWN"
  139|     if 0 <= h < 8:
  140|         return "ASIA_0_8"
  141|     if 8 <= h < 13:
  142|         return "LONDON_8_13"
  143|     if 13 <= h < 17:
  144|         return "LONDON_NY_OVERLAP_13_17"
  145|     if 17 <= h < 22:
  146|         return "NY_17_22"
  147|     return "OFFHOURS_22_24"

### scripts.analysis.phase1_shadow_create_economic_census:_net  (scripts/analysis/phase1_shadow_create_economic_census.py:380-395)
  380| def _net(
  381|     corpus: list[dict],
  382|     bar_index: int,
  383|     direction: Optional[str],
  384|     atr: Optional[float],
  385|     horizon: int,
  386|     cost_model: ComponentCostModel,
  387| ) -> Optional[float]:
  388|     if direction not in ("LONG", "SHORT") or not atr or atr <= 0:
  389|         return None
  390|     gross = close_at_horizon(corpus, bar_index, direction, atr, horizon)
  391|     if gross is None:
  392|         return None
  393|     side = "long" if direction == "LONG" else "short"
  394|     cost_r = cost_model.cost_price(exit_kind="TIMEOUT", direction=side, nights_held=0) / atr
  395|     return gross - cost_r

### scripts.analysis.phase1_shadow_create_economic_census:_mfe_mae  (scripts/analysis/phase1_shadow_create_economic_census.py:398-406)
  398| def _mfe_mae(corpus: list[dict], bar_index: int, direction: Optional[str], atr: Optional[float], horizon: int):
  399|     if direction not in ("LONG", "SHORT") or not atr or atr <= 0:
  400|         return None, None
  401|     ex = excursion(corpus, bar_index, atr, horizon)
  402|     if ex is None:
  403|         return None, None
  404|     if direction == "LONG":
  405|         return ex["up"], ex["down"]
  406|     return ex["down"], ex["up"]

### scripts.analysis.phase1_shadow_create_economic_census:_score  (scripts/analysis/phase1_shadow_create_economic_census.py:108-121)
  108| def _score(xs: list[float]) -> dict:
  109|     n = len(xs)
  110|     if n == 0:
  111|         return {
  112|             "n": 0, "expectancy": None, "PF": None, "win_rate": None, "power": "EMPTY"
  113|         }
  114|     wins = sum(1 for x in xs if x > 0)
  115|     return {
  116|         "n": n,
  117|         "expectancy": round(st.mean(xs), 6),
  118|         "PF": round(_pf(xs), 4),
  119|         "win_rate": round(wins / n, 6),
  120|         "power": "INSUFFICIENT" if n < MIN_N else "WEAK",
  121|     }

### scripts.analysis.phase1_shadow_create_economic_census:_pf  (scripts/analysis/phase1_shadow_create_economic_census.py:100-105)
  100| def _pf(xs: list[float]) -> float:
  101|     gp = sum(x for x in xs if x > 0)
  102|     gl = -sum(x for x in xs if x < 0)
  103|     if gl <= 0:
  104|         return PF_CAP if gp > 0 else 0.0
  105|     return min(gp / gl, PF_CAP)

### scripts.analysis.phase1_shadow_create_economic_census:bucket_table  (scripts/analysis/phase1_shadow_create_economic_census.py:409-445)
  409| def bucket_table(rows: list[dict], key: str, dir_key: str, h: int = 20) -> list[dict]:
  410|     groups: dict[str, list[float]] = defaultdict(list)
  411|     al_groups: dict[str, list[float]] = defaultdict(list)
  412|     net_key = f"{dir_key}_H{h}"
  413|     al_key = f"always_long_H{h}"
  414|     for r in rows:
  415|         b = r.get(key)
  416|         if b is None or b == "":
  417|             b = "UNAVAILABLE"
  418|         b = str(b)
  419|         nv = r.get(net_key)
  420|         av = r.get(al_key)
  421|         if nv is not None:
  422|             groups[b].append(nv)
  423|         if av is not None:
  424|             al_groups[b].append(av)
  425|     out = []
  426|     for b in sorted(groups, key=lambda x: (-len(groups[x]), x)):
  427|         mem = _score(groups[b])
  428|         al = _score(al_groups.get(b, []))
  429|         lift = None
  430|         if mem["expectancy"] is not None and al["expectancy"] is not None:
  431|             lift = round(mem["expectancy"] - al["expectancy"], 6)
  432|         out.append(
  433|             {
  434|                 "feature": key,
  435|                 "bucket": b,
  436|                 "n": mem["n"],
  437|                 "E": mem["expectancy"],
  438|                 "PF": mem["PF"],
  439|                 "win_rate": mem["win_rate"],
  440|                 "E_always_long": al["expectancy"],
  441|                 "lift_vs_al": lift,
  442|                 "power": mem["power"],
  443|             }
  444|         )
  445|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.horizon:close_at_horizon  src/research/probes/horizon.py:7  `def close_at_horizon(`  - gross_R for a hold-to-horizon, no-TP/SL object. None if the window is truncated.
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.
- research.probes.excursion:excursion  src/research/probes/excursion.py:21  `def excursion(corpus: list[dict], i: int, atr: float, horizon: int) -> Optional[dict]:`  - Uncapped (up, down) excursion in ATR units over bars i+1 .. i+horizon.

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


============================== PACKET D-0160 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0160 (tier D) - root scripts.analysis.phase1_shadow_memory_timing_race_mine:_bucket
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _bucket
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_shadow_memory_timing_race_mine:_bucket  (scripts/analysis/phase1_shadow_memory_timing_race_mine.py:44-53)
   44| def _bucket(hour: int) -> str:
   45|     if 0 <= hour < 8:
   46|         return "ASIA_0_8"
   47|     if 8 <= hour < 13:
   48|         return "LONDON_8_13"
   49|     if 13 <= hour < 17:
   50|         return "LONDON_NY_OVERLAP_13_17"
   51|     if 17 <= hour < 22:
   52|         return "NY_17_22"
   53|     return "OFFHOURS_22_24"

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

