"""Read-only projection of local research and observability records."""
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import re
from datetime import datetime, timezone

from .evidence import digest, parse
from .observability import AI_METRICS, RETRIEVAL_METHODS, RUN_ID, SHA, metric_summary

FRAMEWORKS = (("Pydantic","pydantic","Structured tool contracts"),("Scikit-learn","scikit-learn","TF-IDF / statistics"),
              ("Sentence Transformers","sentence-transformers","Dense embeddings"),("ChromaDB","chromadb","Vector retrieval"),
              ("LangGraph","langgraph","Agent orchestration"),("Ragas","ragas","Evidence precision / recall"),
              ("DeepEval","deepeval","Tool and answer evaluation"),("OpenTelemetry","opentelemetry-sdk","Execution traces"),
              ("MLflow","mlflow","Run tracking"))
MAX_FILE = 12_000_000
MAX_RUNS = 100
MAX_PLANS = 2000


def installed():
    rows = []
    for name, package, role in FRAMEWORKS:
        try:
            found = version(package)
        except PackageNotFoundError:
            found = None
        rows.append({"name":name,"package":package,"role":role,"version":found})
    return rows


def read_record(path, root):
    # Never follow links or client-supplied arbitrary paths.
    if path != path.absolute() or path.resolve() != path or not path.is_relative_to(root):
        raise ValueError("Unsafe local record path")
    if not path.is_file():
        return None, None
    with path.open("rb") as fp:
        raw = fp.read(MAX_FILE+1)
    if len(raw) > MAX_FILE:
        raise ValueError("Monitor record exceeds size limit")
    doc = parse(raw)
    if not isinstance(doc,dict):
        raise ValueError("Expected object record")
    return doc, raw


def safe_read(path, root):
    try:
        return read_record(path,root)[0]
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


def evaluation_projection(command, result):
    """Per-case metric metadata only. No questions, model text or source excerpts."""
    aggregate = metric_summary(command,result)
    cases = []
    for i,case in enumerate(result.get("cases",[])[:200],1):
        row = {"case":i}
        if command == "ai-eval":
            for key in AI_METRICS:
                item = case.get(key,{})
                if isinstance(item,dict):
                    row[key] = {k:item[k] for k in ("status","score","reason") if k in item}
            for key in ("invalid_tool_turns","judge_calls","no_gold_context_abstained"):
                if key in case:
                    row[key] = case[key]
        elif command == "retrieval-eval":
            for key in RETRIEVAL_METHODS:
                if isinstance(case.get(key),dict):
                    row[key] = {k:case[key].get(k) for k in ("recall","reciprocal_rank","abstained") if k in case[key]}
        cases.append(row)
    return {"aggregate":aggregate,"cases":cases,"case_count":len(result.get("cases",[]))}


def folder(root):
    return root/"results/local_research_observability"


def trace_only_info(trace):
    """V8 traces predate the monitor summary. Recover only observable span metadata."""
    metrics = {"llm_calls":0,"retrieval_calls":0,"retrieved_hits":0,
               "rejected_tool_turns":0,"error_spans":0,"spans":0}
    info = {"state":"trace_only","metrics":metrics,"trace_id":trace.get("trace_id")}
    for span in trace.get("spans",[]):
        if not isinstance(span,dict):
            continue
        metrics["spans"] += 1
        name = span.get("name","")
        attrs = span.get("attributes") or {}
        status = span.get("status") or {}
        if name in ("tradehlt.research","tradehlt.ai-eval","tradehlt.retrieval-eval","tradehlt.h4-week"):
            info["command"] = name.split(".",1)[1]
            info["outcome"] = attrs.get("run.outcome")
            try:
                elapsed = (datetime.fromisoformat(span["end_time"].replace("Z","+00:00"))-
                           datetime.fromisoformat(span["start_time"].replace("Z","+00:00"))).total_seconds()
                if elapsed >= 0:
                    metrics["duration_ms"] = elapsed*1000
            except (ValueError,TypeError,KeyError,AttributeError):
                pass
        if name in ("llm.proposal","llm.reflection","llm.judge"):
            metrics["llm_calls"] += 1
        if name == "retrieval.search":
            metrics["retrieval_calls"] += 1
            hits = attrs.get("retrieval.hit_count",0)
            if type(hits) is int and hits>=0:
                metrics["retrieved_hits"] += hits
        if attrs.get("tool.rejected") is True:
            metrics["rejected_tool_turns"] += 1
        if isinstance(status,dict) and status.get("status_code")=="ERROR":
            metrics["error_spans"] += 1
    return info


SNAPSHOT = "2f63d81e77b98466047aff36826ddacf"


def weekly_file(root, run):
    if run == SNAPSHOT:
        return root/"userinvestigation/h4_week_20260727/report.json"
    return folder(root)/"weekly"/run/"report.json"


def weekly_summary(doc):
    return {"command":"h4-week", "state":"finished", "outcome":"h4_described",
            "params":{"orchestrator":doc.get("orchestrator"),
                      "retrieval":doc["retrieval"]["backend"]["method"]},
            "metrics":{}, "frameworks":doc.get("frameworks",{})}


def weekly_record(root,run):
    doc = safe_read(weekly_file(root,run),root)
    if not doc or doc.get("status")!="h4_described":
        return None
    from .h4_week import load_week, measure, FINGERPRINT
    try:
        bars,raw = load_week(root)
        if (doc["source_sha256_lf"]!=FINGERPRINT or doc["bars_sha256"]!=digest(raw)
                or doc["bars"]!=bars or doc["measurement"]!=measure(bars)):
            return None
        weekly_summary(doc)
    except (KeyError,ValueError,TypeError,OSError,RuntimeError):
        return None
    return doc


def run_index(root):
    base = folder(root)
    locations = ("summaries","progress","traces")
    candidates = {}
    errors = 0
    for name in locations:
        directory = base/name
        if directory.resolve() != directory:
            errors += 1
            continue
        if not directory.is_dir():
            continue
        for p in directory.iterdir():
            if p.suffix != ".json" or not RUN_ID.fullmatch(p.stem) or p.is_symlink():
                continue
            try:
                mtime = p.stat().st_mtime
                candidates[p.stem] = max(candidates.get(p.stem,0),mtime)
            except OSError:
                errors += 1
    weekly = base/"weekly"
    weeks = set()
    if weekly.resolve()==weekly and weekly.is_dir():
        weeks.update(p.name for p in weekly.iterdir() if RUN_ID.fullmatch(p.name) and not p.is_symlink())
    weeks.add(SNAPSHOT)
    for run in weeks:
        path = weekly_file(root,run)
        try:
            if path.resolve()==path and path.is_file():
                candidates.setdefault(run,path.stat().st_mtime if run!=SNAPSHOT else 0)
        except (OSError,RuntimeError):
            errors += 1
    rows = []
    for run,mtime in sorted(candidates.items(),key=lambda v:v[1],reverse=True)[:MAX_RUNS]:
        summary = safe_read(base/"summaries"/(run+".json"),root)
        if not summary and run in weeks:
            doc = weekly_record(root,run)
            if doc:
                summary = weekly_summary(doc)
            elif run==SNAPSHOT or not (base/"traces"/(run+".json")).is_file():
                errors += 1
                continue
        progress = safe_read(base/"progress"/(run+".json"),root)
        trace = safe_read(base/"traces"/(run+".json"),root) if summary is None else None
        source = summary or (trace_only_info(trace) if trace else progress) or {}
        state = source.get("state") if summary or (progress and not trace) else "trace_only"
        if state not in ("finished","failed","running","trace_only"):
            state = "trace_only"
        if state == "running" and datetime.now(timezone.utc).timestamp()-mtime > 120:
            state = "stale"
        command = source.get("command")
        if command is None and trace:
            command = next((s.get("name","").split(".",1)[1] for s in trace.get("spans",[])
                            if isinstance(s,dict) and s.get("name") in
                            ("tradehlt.research","tradehlt.ai-eval","tradehlt.retrieval-eval")),None)
        rows.append({"id":run,"state":state,"command":command,"outcome":source.get("outcome"),
                     "updated":datetime.fromtimestamp(mtime,timezone.utc).isoformat() if mtime else None,
                     "metrics":source.get("metrics",{}),"trace_id":source.get("trace_id") or (trace or {}).get("trace_id")})
    return {"demo":False,"frameworks":installed(),"runs":rows,"total":len(candidates),"errors":errors}


def linked_research(root, plan_sha):
    if not isinstance(plan_sha,str) or not SHA.fullmatch(plan_sha):
        return {"status":"not_linked"}
    base = root/"results/local_research/reviewed-v3"
    if base.resolve()!=base or not base.is_dir():
        return {"status":"not_found"}
    count = 0
    # Fixed known ledger structure; never open a path from a record or request.
    for dataset in base.iterdir():
        if dataset.is_symlink() or not dataset.is_dir():
            continue
        for source in dataset.iterdir():
            if source.is_symlink() or not source.is_dir() or not SHA.fullmatch(source.name):
                continue
            ledger = source/"v2"
            if ledger.is_symlink() or not ledger.is_dir():
                continue
            for path in ledger.glob("*.plan.json"):
                if not re.fullmatch(r"\d{6}\.plan\.json",path.name):
                    continue
                count += 1
                if count > MAX_PLANS:
                    return {"status":"scan_limit"}
                try:
                    plan, raw = read_record(path,root)
                    if raw is None or digest(raw)!=plan_sha:
                        continue
                    if (plan.get("version") not in (2,3) or plan.get("scope")!="exploratory_only"
                        or plan["admission"]["role"]!="discovery" or plan["admission"]["dataset_id"]!=dataset.name
                        or plan["admission"]["sha256"]!=source.name or plan["source"]["sha256"]!=source.name):
                        return {"status":"unverified_discovery_record"}
                    result = safe_read(path.with_name(path.name.replace(".plan.json",".result.json")),root)
                    if result is None or result.get("plan_sha256")!=plan_sha:
                        return {"status":"missing_or_mismatched_result"}
                    return {"status":"linked_discovery_record","plan_sha256":plan_sha,
                            "proposal":plan.get("hypothesis"),"frameworks":plan.get("frameworks",{}),
                            "tools":plan.get("tool_trace",[]),"evidence":plan.get("evidence",[]),
                            "reflection":result.get("reflection"),"measurement":result.get("measurement"),
                            "scope":"Recorded discovery output; hash linkage checked, measurement not replayed."}
                except (OSError,RuntimeError,ValueError,TypeError,KeyError):
                    continue
    return {"status":"not_found"}


def run_detail(root, run):
    if not RUN_ID.fullmatch(run):
        raise ValueError("Invalid run ID")
    base = folder(root)
    summary = safe_read(base/"summaries"/(run+".json"),root)
    progress = safe_read(base/"progress"/(run+".json"),root)
    trace = safe_read(base/"traces"/(run+".json"),root)
    weekly = weekly_record(root,run)
    if weekly and not summary:
        summary = weekly_summary(weekly)
    if not any((summary,progress,trace)):
        return None
    info = summary or (trace_only_info(trace) if trace else progress) or {"state":"trace_only","metrics":{}}
    # Final SDK span record outranks an interrupted progress snapshot.
    display_trace = trace or (progress or {}).get("trace") or {}
    if weekly and weekly["evaluation"].get("status")=="ai_evaluated":
        info["evaluation"] = evaluation_projection("ai-eval",weekly["evaluation"])
        info["benchmark_sha256"] = weekly.get("benchmark_sha256")
    return {"id":run,"summary":info,"trace":display_trace,"weekly":weekly,
            "research":linked_research(root,info.get("plan_sha256")) if summary else {"status":"not_linked"}}


def demo_data():
    """Clearly synthetic UI preview. No framework execution or actual scores implied."""
    from datetime import timedelta
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    stamp = lambda ms:(start+timedelta(milliseconds=ms)).isoformat()
    run = "d"*32
    trace_id = "a"*32
    spans = []
    spec = [("tradehlt.research",0,4250,None,"UNSET",{}),("stage.prepare",0,280,0,"UNSET",{}),
            ("retrieval.search",45,220,1,"UNSET",{"retrieval.hit_count":2}),
            ("stage.model",280,1600,0,"UNSET",{}),("llm.proposal",300,1580,3,"UNSET",{}),
            ("stage.dispatch",1600,1640,0,"ERROR",{"tool.rejected":True}),
            ("stage.model",1640,2820,0,"UNSET",{}),("llm.proposal",1650,2810,6,"UNSET",{}),
            ("stage.dispatch",2820,2890,0,"UNSET",{"tool.name":"propose_experiment"}),
            ("stage.freeze",2890,2970,0,"UNSET",{}),("stage.measure",2970,3050,0,"UNSET",{}),
            ("stage.reflect",3050,4200,0,"UNSET",{}),("llm.reflection",3060,4190,11,"UNSET",{}),
            ("stage.publish",4200,4250,0,"UNSET",{})]
    for i,(name,a,b,parent,status,attrs) in enumerate(spec):
        spans.append({"name":name,"context":{"trace_id":"0x"+trace_id,"span_id":f"0x{i+1:016x}"},
                      "parent_id":f"0x{parent+1:016x}" if parent is not None else None,
                      "start_time":stamp(a),"end_time":stamp(b),"status":{"status_code":status},"attributes":attrs})
    metrics={"duration_ms":4250,"llm_calls":3,"retrieval_calls":1,"rejected_tool_turns":1,"error_spans":1,
             "retrieved_hits":2,"spans":len(spans)}
    summary={"state":"finished","command":"research","outcome":"measured","metrics":metrics,
             "trace_id":trace_id,"params":{"orchestrator":"python","retrieval":"tfidf"},"demo":True}
    detail={"id":run,"summary":summary,"trace":{"trace_id":trace_id,"spans":spans},
            "research":{"status":"synthetic_preview","proposal":{"field":"direction","prediction":"higher","reason":"Scripted fixture"},
                        "tools":[{"error":"Example invalid tool envelope"},{"tool":"propose_experiment","args":{"field":"direction"}}],
                        "evidence":[{"id":"M-DEMO-1","excerpt":"Example reviewed note"}],
                        "reflection":{"status":"model_commentary_unverified","interpretation":"Illustrative output only",
                                      "limitation":"Synthetic fixture","next_question":"Review actual evidence"},
                        "measurement":{"scope":"Synthetic demonstration; no market measurement"}}}
    eval_id = "e"*32
    aggregate={"id_context_precision.mean":.5,"id_context_precision.scored":2,"id_context_precision.total":2,
               "id_context_recall.mean":.75,"id_context_recall.scored":2,"id_context_recall.total":2,
               "tool_exact_match.mean":.5,"tool_exact_match.scored":2,"tool_exact_match.total":2,
               "reflection_faithfulness.scored":0,"reflection_faithfulness.total":2}
    eval_summary={"state":"finished","command":"ai-eval","outcome":"ai_evaluated","trace_id":"b"*32,
                  "metrics":{"duration_ms":310,"llm_calls":0,"error_spans":0},
                  "evaluation":{"aggregate":aggregate,"cases":[{"case":1,"id_context_precision":{"status":"scored","score":.5},
                     "id_context_recall":{"status":"scored","score":1},"tool_exact_match":{"status":"scored","score":1},
                     "reflection_faithfulness":{"status":"not_requested","score":None}}],"case_count":2},"demo":True}
    eval_detail={"id":eval_id,"summary":eval_summary,"trace":{"spans":[]},"research":{"status":"not_linked"}}
    overview={"demo":True,"frameworks":installed(),"total":2,"errors":0,
              "runs":[{"id":run,"updated":stamp(4250),**summary},{"id":eval_id,"updated":stamp(4600),**eval_summary}]}
    return overview,{run:detail,eval_id:eval_detail}
