"""Run from the TradeHlt checkout with python -m tradehlt_research."""
import argparse
import csv
import http.client
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from .loop import choose, cycle, read_context
from .admission import receipt
from .agent import research_cycle
from .memory import Memory
from .model import complete, configuration, described, ollama_spec

OLLAMA_URL = "http://127.0.0.1:11434"


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "example.csv"
        lines = ["trade_id,instrument,direction,pnl_rr_net"]
        for i in range(60):
            lines.append(f"T{i},SYNTHETIC,{'LONG' if i % 2 else 'SHORT'},{i % 4 - 1}")
        source.write_text("\n".join(lines), encoding="utf-8")
        def fixture(system, task):
            return json.dumps(dict(choice=1, prediction="higher", reason="Synthetic demonstration",
                                   confounder="The row generator determines both groups"))
        result = cycle(source, root / "out", read_context(root, None)[1], fixture,
                       {"provider": "fixture"}, 30)
        result.pop("plan")
        result.pop("result")
        result["demo"] = "Synthetic fixture, scripted proposal, temporary records removed"
        return result


def default_embedding_model(repo):
    """Where the saved Sentence Transformers model is read from unless --embedding-model says otherwise."""
    return Path(os.environ.get("TRADEHLT_EMBEDDING_MODEL") or Path(repo)/"data/models/local-minilm")


def load_memory(args, paths):
    # Without memory files there is nothing to embed, so no model is needed.
    return Memory.load(paths,method=args.retrieval,embedding_model=args.embedding_model) if paths else Memory.load([])


def run_observed(args, operation, metadata=None, command=None):
    from .observability import observed
    return observed(args.repo.resolve(), command or args.command, vars(args), operation, metadata)


def run(args):
    if args.llm == "ollama":
        if args.ollama_model is None:
            raise ValueError("--llm ollama needs --ollama-model, e.g. qwen2.5:7b-instruct")
        llm = ollama_spec(args.ollama_url, args.ollama_model)
    elif args.ollama_model is not None or args.ollama_url != OLLAMA_URL:
        raise ValueError("--ollama-model and --ollama-url need --llm ollama")
    else:
        llm = None
    args.llm_spec = llm
    semantic_options = args.retrieval is not None or args.embedding_model is not None
    args.retrieval = args.retrieval or "hybrid"
    args.embedding_model = args.embedding_model or default_embedding_model(args.repo)
    if args.command in ("gate-record", "holdout-check", "review", "review-log"):
        return run_review(args)
    if args.command == "h4-week":
        from .h4_week import run_week
        return run_week(args)
    if args.full_stack or args.local_llm or args.columnar:
        raise ValueError("Weekly workflow options require h4-week")
    if args.monitor_demo and args.command!="monitor":
        raise ValueError("--monitor-demo applies only to monitor")
    if args.command=="monitor":
        from .monitor import serve
        serve(args.repo,args.monitor_port,args.monitor_demo)
        return {"status":"monitor_stopped"}
    if args.command == "research":
        from .orchestration import load_langgraph
        load_langgraph()
    if args.command not in ("memory-search","retrieval-eval","research") and semantic_options:
        raise ValueError("Semantic options apply only to memory-search, retrieval-eval or research")
    if args.judge_local and args.command not in ("ai-eval", "chart-check"):
        raise ValueError("--judge-local applies only to ai-eval or chart-check")
    if args.command in ("eval-export", "ai-eval", "chart-check"):
        from .ai_evaluation import read_bytes, export_case, evaluate
        if args.command == "eval-export":
            if args.plan is None or args.result is None:
                raise ValueError("Use --plan and --result for eval-export")
            return export_case(read_bytes(args.plan), read_bytes(args.result))
        if args.benchmark is None:
            raise ValueError("Use --benchmark with independently reviewed AI evaluation labels")
        completion = metadata = None
        if args.judge_local:
            if not math.isfinite(args.timeout) or args.timeout <= 0:
                raise ValueError("Invalid timeout")
            gate, metadata = configuration(args.repo.resolve())
            gate = {**gate, "chat_temperature": 0.0}
            metadata = {**metadata, "temperature": 0.0, **described(llm)}
            def completion(system, task):
                return complete(gate, system, task, args.timeout, llm)
        def score(raw):
            def evaluate_ai(observer):
                judge = None
                if completion is not None:
                    def judge(system, task):
                        return observer.call("llm.judge", completion, system, task)
                return observer.call("evaluation.ai", evaluate, raw, judge, metadata)
            return run_observed(args,evaluate_ai,metadata,"ai-eval")
        raw = read_bytes(args.benchmark)
        if args.command == "chart-check":
            from .chart_check import chart_check
            return chart_check(raw, score)
        return score(raw)
    if args.command == "demo":
        return demo()
    if args.command in ("memory-search", "retrieval-eval"):
        if not args.memory:
            raise ValueError("Choose explicit reviewed memory files with --memory")
        memory = load_memory(args,args.memory)
        try:
            if args.command == "memory-search":
                return {"backend":memory.backend, "sources":list(memory.sources),
                        "hits":memory.search(args.focus,args.top_k)}
            if args.benchmark is None:
                raise ValueError("Use --benchmark with a user-labeled retrieval benchmark")
            from .retrieval_eval import evaluate
            def evaluate_retrieval(observer):
                with args.benchmark.open("rb") as stream:
                    raw = stream.read(1_000_001)
                from .evidence import digest
                result = observer.call("evaluation.retrieval",evaluate,memory,raw,args.top_k)
                return {**result, "benchmark_sha256":digest(raw)}
            return run_observed(args,evaluate_retrieval)
        finally:
            memory.close()
    root = args.repo.resolve()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise ValueError("Invalid timeout")
    if args.command == "model-check":
        gate, version = configuration(root)
        prompt = 'Synthetic fixture. Reply exactly {"choice":1,"prediction":"higher","reason":"fixture","confounder":"fixture"}'
        response = complete(gate, "No market data. JSON only.", prompt, args.timeout, llm)
        choose(response, [["direction","LEFT","RIGHT"]])
        return {"status":"configured_endpoint_responded",**version,**described(llm),"scope":"Synthetic protocol check only"}
    if args.source:
        source = args.source.absolute()
    else:
        reports = sorted((root / "results/research_execution").glob("*/report.json"))
        if len(reports) != 1:
            raise ValueError("Select one discovery report.json or *_trades.csv with --source. "
                             f"Found {len(reports)} research reports.")
        source = reports[0]
    out = root / "results/local_research"
    for folder in (root / "results", out):
        if folder.is_symlink():
            raise ValueError("Refusing symlinked output directory")
    path, context = read_context(root, args.context)
    notes = args.notes.read_text(encoding="utf-8-sig") if args.notes else ""
    if len(notes) > 6000:
        raise ValueError("Use a research note under 6001 characters")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise ValueError("Invalid timeout")
    metadata = {**described(llm), "context_file": path.name}

    def propose(system, task):
        gate, version = configuration(root)
        metadata.update(version)
        return complete(gate, system, task, args.timeout, llm)

    if args.cycles < 1:
        raise ValueError("--cycles must be positive")
    def recheck():
        return receipt(source, args.admission, root)
    admission = recheck()
    out = out / "reviewed-v3" / admission["dataset_id"]
    if out.is_symlink() or out.parent.is_symlink():
        raise ValueError("Refusing symlinked reviewed history")
    memory = (load_memory(args,args.memory + ([args.notes] if args.notes else []))
              if args.command == "research" else None)
    from .review import gate_verdicts
    verdicts = gate_verdicts(root) if args.command == "research" else []
    try:
        output = []
        for _ in range(1 if args.command == "inspect" else args.cycles):
            if args.command == "research":
                def run_cycle(observer):
                    return research_cycle(source,out,context,propose,metadata,args.min_group,admission,
                                          memory,args.focus,args.max_steps, recheck=recheck,
                                          features_path=args.features,observer=observer,
                                          gate_verdicts=verdicts)
                result = run_observed(args,run_cycle,metadata)
            else:
                result = cycle(source, out, context, propose, metadata, args.min_group,
                               notes, args.focus, inspect=args.command == "inspect", admission=admission, recheck=recheck)
            result["context_file"] = str(path) if not result.get("resumed") else "frozen plan (no new prompt)"
            output.append(result)
            if result.get("status") != "measured" or result.get("observability",{}).get("status") == "unavailable":
                break
        return output[0] if len(output) == 1 else output
    finally:
        if memory is not None:
            memory.close()


def run_review(args):
    from .review import decide, gate_run, holdout_check, log
    root = args.repo.resolve()
    if args.command == "review-log":
        return log(root)
    if args.command == "gate-record":
        if args.evidence is None:
            raise ValueError("Use --evidence with gate-record")
        return gate_run(root, args.evidence)
    if args.plan is None:
        raise ValueError(f"Use --plan with {args.command}")
    if args.command == "holdout-check":
        if args.holdout_source is None or args.holdout_admission is None:
            raise ValueError("Use --holdout-source and --holdout-admission with holdout-check")
        return holdout_check(root, args.plan, args.holdout_source.absolute(), args.holdout_admission)
    if args.decision is None or args.reason is None or args.reviewer is None:
        raise ValueError("Use --decision, --reason and --reviewer with review")
    return decide(root, args.plan, args.decision, args.reason, args.reviewer, args.evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("demo", "inspect", "run", "research", "model-check", "memory-search", "retrieval-eval", "eval-export", "ai-eval", "chart-check", "monitor", "h4-week", "gate-record", "holdout-check", "review", "review-log"))
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="TradeHlt checkout")
    parser.add_argument("--source", type=Path, help="Discovery report.json or historical *_trades.csv")
    parser.add_argument("--context", default=os.environ.get("TRADEHLT_CONTEXT"))
    parser.add_argument("--notes", type=Path, help="Short prior findings or unresolved questions")
    parser.add_argument("--focus", default="", help="Research question")
    parser.add_argument("--features", type=Path, help="Reviewed recorded feature manifest for dynamic experiments")
    parser.add_argument("--admission", type=Path, help="Operator-reviewed discovery receipt JSON")
    parser.add_argument("--memory", type=Path, action="append", default=[], help="Explicit local research note, repeatable")
    parser.add_argument("--benchmark", type=Path, help="Labeled retrieval or AI evaluation benchmark JSON, or chart reports for chart-check")
    parser.add_argument("--plan", type=Path, help="Recorded discovery plan for eval-export")
    parser.add_argument("--result", type=Path, help="Matching discovery result for eval-export")
    parser.add_argument("--full-stack",action="store_true",help="H4 replay with the local models and the DuckDB cross-check too")
    parser.add_argument("--columnar",action="store_true",help="Cross-check H4 Parquet rows with DuckDB")
    parser.add_argument("--local-llm",action="store_true",help="Local H4 tool lookup and reflection")
    parser.add_argument("--ai-eval",action="store_true",help="Always on now; accepted so older commands still work")
    parser.add_argument("--monitor-port",type=int,default=8765,help="Local read-only monitor port")
    parser.add_argument("--monitor-demo",action="store_true",help="Show clearly labeled synthetic monitor preview")
    parser.add_argument("--observe", action="store_true", help="Always on now; accepted so older commands still work")
    parser.add_argument("--judge-local", action="store_true", help="Opt in to local model judging for ai-eval or chart-check")
    parser.add_argument("--top-k", type=int, default=5, help="Retrieval test result count 1–5")
    parser.add_argument("--retrieval", choices=("semantic","hybrid"),
                        help="Memory retrieval method (default: hybrid)")
    parser.add_argument("--embedding-model", type=Path,
                        help="Saved local Sentence Transformers model directory, never downloaded "
                             "(default: $TRADEHLT_EMBEDDING_MODEL, else data/models/local-minilm)")
    parser.add_argument("--orchestrator", choices=("langgraph",), default="langgraph",
                        help="Always LangGraph; accepted so older commands still work")
    parser.add_argument("--max-steps", type=int, default=7, help="V2 model tool requests per experiment")
    parser.add_argument("--cycles", type=int, default=1, help="Maximum sequential research steps")
    parser.add_argument("--min-group", type=int, default=30, help="Descriptive count floor per side")
    parser.add_argument("--llm", choices=("bitnet", "ollama"), default="bitnet",
                        help="Local model backend: BitNet via llama_gate (default) or a loopback Ollama server")
    parser.add_argument("--ollama-model", help="Ollama model tag, required with --llm ollama")
    parser.add_argument("--ollama-url", default=OLLAMA_URL, help="Loopback Ollama URL")
    parser.add_argument("--holdout-source", type=Path, help="Hold-out trades CSV or report for holdout-check")
    parser.add_argument("--holdout-admission", type=Path, help="Operator-reviewed hold-out receipt JSON")
    parser.add_argument("--evidence", type=Path, help="Honesty-gate evidence.json for gate-record or review")
    parser.add_argument("--decision", choices=("admit", "reject"), help="Human review decision for review")
    parser.add_argument("--reason", help="Reviewer's reason for the decision")
    parser.add_argument("--reviewer", help="Name of the person deciding")
    parser.add_argument("--timeout", type=float, default=120, help="Model HTTP socket timeout in seconds")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, csv.Error,
            http.client.HTTPException) as error:
        print(f"Research stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
