"""One pinned, previously investigated XAUUSD week. Descriptive evidence only."""
import csv
from datetime import datetime, timedelta
from io import StringIO
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict
from uuid import uuid4

from pydantic import Field, model_validator

from . import contracts, retrieval_eval
from .evidence import digest, parse
from .loop import read_context, save_once
from .memory import Memory
from .model import configuration, described, local_completion, ollama_completion

SOURCE = "userinvestigation/xauusd_h4_20260706_20260807.csv"
FINGERPRINT = "601b85da176314f58315664d14aae384507eeb761e4a5434241ea8fede6cdcd6"
MONDAY = datetime(2026, 7, 27)
GOAL = "How often did a lower H4 close rebound at the next close and regain the pre-drop close?"
RULE = ("Compare consecutive closes within this week. After B < A, C > B is a rebound. "
        "C >= A fully recovers the drop. Count overlapping observations, never infer trades.")
QUERY = "XAUUSD H4 rebound after a lower close"
EXPECTED = {"name":"search_research","args":{"query":QUERY,"limit":5}}


class Bar(contracts.StrictContract):
    timestamp: str
    open: float = Field(gt=0, allow_inf_nan=False)
    high: float = Field(gt=0, allow_inf_nan=False)
    low: float = Field(gt=0, allow_inf_nan=False)
    close: float = Field(gt=0, allow_inf_nan=False)
    volume: float = Field(ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def bounds(self):
        if not self.low <= min(self.open,self.close) <= max(self.open,self.close) <= self.high:
            raise ValueError("Inconsistent candle")
        return self


def extract(raw):
    stream = csv.reader(StringIO(raw.decode("utf-8-sig")), strict=True)
    names = list(Bar.model_fields)
    if next(stream, None) != names:
        raise ValueError("Expected timestamp,open,high,low,close,volume")
    selected = []
    lines = [names]
    previous = None
    for row in stream:
        if len(row) != 6:
            raise ValueError("Invalid H4 record")
        stamp = datetime.strptime(row[0],"%Y-%m-%d %H:%M:%S")
        if previous is not None and stamp <= previous:
            raise ValueError("Repeated or out-of-order H4 timestamp")
        previous = stamp
        if not MONDAY <= stamp < MONDAY + timedelta(days=5):
            continue
        if stamp != MONDAY + timedelta(hours=4*len(selected)):
            raise ValueError("Gap or off-grid timestamp in H4 week")
        selected.append(Bar(timestamp=row[0], **dict(zip(names[1:],map(float,row[1:])))).model_dump())
        lines.append(row)
    if len(selected) != 30:
        raise ValueError("Expected six H4 records each weekday")
    out = StringIO()
    csv.writer(out,lineterminator="\n").writerows(lines)
    return selected,out.getvalue().encode()


def load_week(root):
    source = root/SOURCE
    if source.resolve()!=source:
        raise ValueError("Use the original unlinked investigation snapshot")
    with source.open("rb") as fp:
        raw = fp.read(100_001).replace(b"\r\n",b"\n")
    if digest(raw)!=FINGERPRINT:
        raise ValueError("Unexpected historical H4 source. This replay is scoped to the pinned investigation.")
    return extract(raw)


def measure(bars):
    events = []
    for a,b,c in zip(bars,bars[1:],bars[2:]):
        if b["close"] >= a["close"]:
            continue
        outcome = ("full" if c["close"]>=a["close"] else
                   "partial" if c["close"]>b["close"] else "no_rebound")
        events.append({"drop_at":b["timestamp"],"evaluated_at":c["timestamp"],
                       "before":a["close"],"lower":b["close"],"next":c["close"],"outcome":outcome})
    counts = {k:sum(e["outcome"]==k for e in events) for k in ("full","partial","no_rebound")}
    return {"bars":len(bars),"open":bars[0]["open"],"close":bars[-1]["close"],
            "high":max(b["high"] for b in bars),"low":min(b["low"] for b in bars),
            "eligible_drops":len(events),"rebounds":counts["full"]+counts["partial"],**counts,
            "unresolved_final_drop":bars[-1]["close"]<bars[-2]["close"],"events":events}


def project(bars, output):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        import duckdb
    except ImportError:
        raise ValueError("Install the columnar extra for PyArrow and DuckDB") from None
    path = output/"bars.parquet"
    pq.write_table(pa.Table.from_pylist(bars),path)
    with duckdb.connect(":memory:") as db:
        rows = db.execute("SELECT * FROM read_parquet(?) ORDER BY timestamp",[str(path)]).fetchall()
    if rows != [tuple(b.values()) for b in bars]:
        raise ValueError("DuckDB Parquet replay differs from source rows")
    return {"pyarrow":pa.__version__,"duckdb":duckdb.__version__,"rows_verified":len(rows),
            "sha256":digest(path.read_bytes())}


def day_notes(bars, events):
    # All notes are retrospective. No selection of trades or future holdout labels.
    notes = []
    for start in range(0,30,6):
        day = bars[start]["timestamp"][:10]
        outcomes = [e for e in events if e["drop_at"].startswith(day)]
        notes.append(f"{day} XAUUSD H4 lower close observations by drop date. " +
                     " ".join(f"{e['drop_at'][11:16]} {e['lower']} next {e['next']} "
                              f"{e['outcome'].replace('_',' ')}" for e in outcomes))
    return notes


class FlowState(TypedDict, total=False):
    bars: list
    measurement: dict
    columnar: dict
    retrieval: dict
    lookup: dict
    reflection: dict
    evaluation: dict


def run_stages(nodes, driver):
    if driver == "python":
        state = {}
        for _,fn in nodes:
            state.update(fn(state))
        return state
    from .orchestration import load_langgraph
    Graph,start,end,_,tracing,_ = load_langgraph()
    graph = Graph(FlowState)
    previous = start
    for name,fn in nodes:
        graph.add_node(name,fn)
        graph.add_edge(previous,name)
        previous = name
    graph.add_edge(previous,end)
    with tracing(enabled=False):
        return graph.compile().invoke({"bars":[]})


def pipeline(args, root, output, metadata, observer):
    def call(name,fn,*values):
        return observer.call(name,fn,*values) if observer else fn(*values)

    def ingest(state):
        bars,raw = load_week(root)
        with (output/"bars.csv").open("xb") as fp:
            fp.write(raw)
        return {"bars":bars,"columnar":project(bars,output) if args.columnar else {"status":"not_requested"}}

    def count(state):
        return {"measurement":measure(state["bars"])}

    gate = context = None
    if args.local_llm:
        gate, version = configuration(root)
        metadata.update(version)
        metadata.update(described(getattr(args,"llm_spec",None)))
        context = read_context(root,args.context)[1]
        metadata["context_sha256"] = digest(context.encode())

    def complete(system,task):
        return model_complete(gate,system,task,args.timeout,getattr(args,"llm_spec",None))

    def retrieve(state):
        tool = EXPECTED
        if args.local_llm:
            task = json.dumps({"goal":GOAL,"query":QUERY,"limit":5,
                               "tools":contracts.tool_schemas(["search_research"])})
            raw = call("llm.proposal",complete,context+"\nH4 evidence lookup only. Return a search_research "
                       "tool envelope with the supplied query and limit. Do not propose trades.",task)
            name,arguments = contracts.tool_call(raw,["search_research"])
            tool = {"name":name,"args":arguments}
        notes = day_notes(state["bars"],state["measurement"]["events"])
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"h4-days.txt"
            path.write_bytes(("\n".join(notes)+"\n").encode())
            memory = Memory.load([path],method=args.retrieval,embedding_model=args.embedding_model)
            try:
                sha = memory.sources[0]["sha256"]
                labels = [{"query":line[:10],"relevant":[{"sha256":sha,"line":i}]}
                          for i,line in enumerate(notes,1)]
                benchmark = json.dumps({"version":1,"cases":labels}).encode()
                scored = call("evaluation.retrieval",retrieval_eval.evaluate,memory,benchmark,1)
                hits = call("retrieval.search",memory.search,tool["args"]["query"],tool["args"]["limit"])
                return {"retrieval":{"backend":memory.backend,"date_lookup_top1":scored["aggregate"],
                                     "label_count":len(labels),"notes_sha256":sha},
                        "lookup":{"tool":tool,"actor":"local_llm" if args.local_llm else "fixed_query",
                                  "hits":hits,"expected_ids":[item["id"] for item in memory.entries]}}
            finally:
                memory.close()

    def review(state):
        if not args.local_llm:
            return {"reflection":{"status":"not_requested"}}
        prompt = json.dumps({"goal":GOAL,"rule":RULE,"measurement":state["measurement"],
                             "retrieved_days":[h["excerpt"] for h in state["lookup"]["hits"]],
                             "schema":contracts.schema(contracts.Reflection)})
        raw = call("llm.reflection",complete,context+"\nThis task only asks for a descriptive H4 reflection. "
                   "Use the given counts, no trading advice. Return exactly the requested JSON.",prompt)
        return {"reflection":{"status":"model_commentary_unverified",
                              **contracts.validated(contracts.Reflection,parse(raw))}}

    def assess(state):
        if not args.ai_eval:
            return {"evaluation":{"status":"not_requested"}}
        from .ai_evaluation import evaluate
        lookup = state["lookup"]
        case = {"id":"H4-week-20260727","input":GOAL,
                "retrieved_context_ids":[h["id"] for h in lookup["hits"]],
                "reference_context_ids":lookup["expected_ids"],
                "tools_called":[lookup["tool"]],"expected_tools":[EXPECTED],"invalid_tool_turns":0,
                "actual_output":state["reflection"]["interpretation"],
                "grounding_context":[RULE,json.dumps(state["measurement"])],
                "reference_contexts":[]}
        # No independent reference narrative is available to judge agreement.
        def judge(system,task):
            return call("llm.judge",model_complete,{**gate,"chat_temperature":0.0},system,task,args.timeout,getattr(args,"llm_spec",None))
        raw = json.dumps({"version":1,"cases":[case]}).encode()
        return {"evaluation":call("evaluation.ai",evaluate,raw,judge if args.judge_local else None,
                                  {**metadata,"temperature":0.0} if args.judge_local else None)}

    def node(name,fn):
        def invoke(state):
            return call("h4."+name,fn,state)
        return name,invoke
    nodes = [node("ingest",ingest),node("count",count),node("retrieve",retrieve),
             node("review",review),node("assess",assess)]
    state = run_stages(nodes,args.orchestrator)
    evaluation = state["evaluation"]
    return {"status":"h4_described","goal":GOAL,"rule":RULE,"instrument":"XAUUSD","timeframe":"H4",
            "week":"2026-07-27 / 2026-07-31","clock":"source file time, timezone unverified",
            "scope":"Historical discovery only. Overlapping observations. No trading or economic claims.",
            "source":SOURCE,"source_sha256_lf":FINGERPRINT,"bars_sha256":digest((output/"bars.csv").read_bytes()),
            "orchestrator":args.orchestrator,"pydantic":contracts.version(),"model":dict(metadata),
            **state,"aggregate":evaluation.get("aggregate",{}),"frameworks":evaluation.get("frameworks",{}),
            "benchmark_sha256":evaluation.get("benchmark_sha256")}


def model_complete(gate, system, task, timeout, spec):
    """BitNet via llama_gate unless the operator chose --llm ollama."""
    if spec is None:
        return local_completion(gate, system, task, timeout)
    return ollama_completion(spec, gate, system, task, timeout)


def run_week(args):
    from .observability import observed
    if args.full_stack:
        args.orchestrator,args.retrieval = "langgraph","hybrid"
        args.local_llm = args.ai_eval = args.judge_local = args.observe = args.columnar = True
    if args.judge_local:
        args.ai_eval = True
    if args.ai_eval:
        args.local_llm = True
    if (args.retrieval=="tfidf") != (args.embedding_model is None):
        raise ValueError("Hybrid/semantic mode requires --embedding-model pointing to a saved local model")
    if not math.isfinite(args.timeout) or args.timeout<=0:
        raise ValueError("Invalid timeout")
    root = args.repo.resolve()
    base = root/"results/local_research_observability/weekly"
    if base.resolve()!=base:
        raise ValueError("Refusing linked weekly output")
    metadata = {}
    def operation(observer):
        run_id = observer.run_id if observer else uuid4().hex
        output = base/run_id
        output.mkdir(parents=True,exist_ok=False)
        report = pipeline(args,root,output,metadata,observer)
        save_once(output/"report.json",report)
        return {"run_id":run_id,**report}
    if args.observe:
        return observed(root,"h4-week",vars(args),operation,metadata)
    return operation(None)
