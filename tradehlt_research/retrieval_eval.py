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
    relevant: Annotated[list[Gold], Field(min_length=1, max_length=20)]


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
        old, new = legacy_overlap(memory, query, k), memory.search(query, k)
        cases.append({"query":query, "legacy":metrics(old,gold), "tfidf":metrics(new,gold),
                      "legacy_hits":[x["id"] for x in old], "tfidf_hits":[x["id"] for x in new]})
    aggregate = {name:{"mean_recall":sum(c[name]["recall"] for c in cases)/len(cases),
                       "mrr":sum(c[name]["reciprocal_rank"] for c in cases)/len(cases)}
                 for name in ("legacy","tfidf")}
    return {"status":"retrieval_evaluated", "top_k":k, "count":len(cases),
            "memory_sources":list(memory.sources), "backend":memory.backend,
            "aggregate":aggregate, "cases":cases,
            "scope":"User-labeled retrieval quality only; not factual-answer, causal or financial accuracy."}
