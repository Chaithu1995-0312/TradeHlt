"""Shared stage routing with an optional, local LangGraph backend."""
from importlib.metadata import version
from typing import Any
from typing_extensions import TypedDict
from uuid import uuid4


class ResearchState(TypedDict, total=False):
    route: str
    steps: int
    calls: list[dict]
    prompt_hashes: list[str]
    registry: dict[str, dict]
    initial_evidence: list[dict]
    raw_response: Any
    hypothesis: dict
    plan: dict
    path: str
    resumed: bool
    plan_hash: str
    measurement: dict
    reflection: dict
    result: dict


def load_langgraph():
    try:
        from langgraph.graph import StateGraph, START, END
        from langgraph.checkpoint.memory import InMemorySaver
        from langsmith import tracing_context
    except ImportError:
        raise ValueError("LangGraph orchestration requires pip install ./tradehlt_research[orchestration]") from None
    return StateGraph,START,END,InMemorySaver,tracing_context,version("langgraph")


def run_python(stages):
    """Dependency-light compatibility runner over the same stage functions."""
    state = {"route":"prepare"}
    nodes = {name:getattr(stages,name) for name in
             ("prepare","model","dispatch","freeze","measure","reflect","publish")}
    while state["route"] != "end":
        state.update(nodes[state["route"]](state))
    return state["result"]


def build_graph(stages, components):
    StateGraph,START,END,InMemorySaver,_,_ = components
    graph = StateGraph(ResearchState)
    for name in ("prepare","model","dispatch","freeze","measure","reflect","publish"):
        graph.add_node(name,getattr(stages,name))
    graph.add_edge(START,"prepare")
    graph.add_conditional_edges("prepare",lambda state:state["route"],
                                {"model":"model","measure":"measure"})
    graph.add_edge("model","dispatch")
    graph.add_conditional_edges("dispatch",lambda state:state["route"],
                                {"model":"model","freeze":"freeze","end":END})
    graph.add_edge("freeze","measure")
    graph.add_edge("measure","reflect")
    graph.add_edge("reflect","publish")
    graph.add_edge("publish",END)
    return graph.compile(checkpointer=InMemorySaver())


def run_langgraph(stages, components):
    # Never let inherited LangSmith environment settings send research text,
    # model replies, tool calls or results to a hosted tracing endpoint.
    tracing_context = components[4]
    with tracing_context(enabled=False):
        graph = build_graph(stages,components)
        state = graph.invoke({"route":"prepare"},config={
            "configurable":{"thread_id":uuid4().hex},
            "recursion_limit":2*stages.max_steps+10})
    return state["result"]
