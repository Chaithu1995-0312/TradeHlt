"""Offline labeled retrieval comparison; no model calls or trade measurements."""
from typing import Annotated

from pydantic import Field, StringConstraints

from .contracts import StrictContract, validated
from .evidence import parse
from .memory import WORDS


class Gold(StrictContract):
    sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    line: Annotated[int, Field(ge=1)]


class Case(StrictContract):
    query: Annotated[str, StringConstraints(min_length=1, max_length=240)]
    relevant: Annotated[list[Gold], Field(max_length=20)]


class Benchmark(StrictContract):
    version: Annotated[int, Field(ge=1, le=1)]
    cases: Annotated[list[Case], Field(min_length=1, max_length=200)]


def key(item):
    return item["sha256"], item["line"]


def legacy_overlap(memory, query, k):
    """The historical V3 comparator, for evaluation only."""
    words = set(WORDS.findall(query.lower()))
    ranked = []
    for item in memory.entries:
        score = len(words & set(WORDS.findall((item["heading"] + " " + item["excerpt"]).lower())))
        if score:
            ranked.append((score, item))
    return [item for _, item in sorted(ranked, key=lambda t: (-t[0], t[1]["id"]))[:k]]


def metrics(hits, gold):
    if not gold:
        return {"recall":None,"reciprocal_rank":None,"abstained":not hits}
    # Gold labels refer to source lines; duplicate chunks of a line count once.
    found = {key(item) for item in hits} & gold
    return {"recall":len(found)/len(gold),
            "reciprocal_rank":next((1/i for i, item in enumerate(hits, 1) if key(item) in gold), 0.)}


def evaluate(memory, raw, k=5):
    if type(k) is not int or not 1 <= k <= 5:
        raise ValueError("Use top-k in 1..5")
    if len(raw) > 1_000_000:
        raise ValueError("Retrieval benchmark exceeds 1 MB")
    benchmark = validated(Benchmark, parse(raw))
    universe = {key(item) for item in memory.entries}
    cases = []
    for case in benchmark["cases"]:
        gold = {key(item) for item in case["relevant"]}
        if len(gold) != len(case["relevant"]) or not gold <= universe:
            raise ValueError("Gold labels must uniquely identify lines in the selected memory snapshots")
        query = case["query"]
        rankings = {"legacy":legacy_overlap(memory,query,k),**memory.compare(query,k)}
        cases.append({"query":query, "answerable":bool(gold),
                      **{name:metrics(hits,gold) for name,hits in rankings.items()},
                      **{name+"_hits":[x["id"] for x in hits] for name,hits in rankings.items()}})
    methods = list(rankings)
    answerable = [c for c in cases if c["answerable"]]
    no_answer = [c for c in cases if not c["answerable"]]
    aggregate = {}
    for name in methods:
        aggregate[name] = {
            "mean_recall":sum(c[name]["recall"] for c in answerable)/len(answerable) if answerable else None,
            "mrr":sum(c[name]["reciprocal_rank"] for c in answerable)/len(answerable) if answerable else None,
            "no_answer_abstention_rate":sum(c[name]["abstained"] for c in no_answer)/len(no_answer) if no_answer else None}
    return {"status":"retrieval_evaluated", "top_k":k, "count":len(cases),
            "answerable_count":len(answerable),"no_answer_count":len(no_answer),
            "memory_sources":list(memory.sources), "backend":memory.backend,
            "aggregate":aggregate, "cases":cases,
            "scope":"User-labeled retrieval quality only; not factual-answer, causal or financial accuracy."}
