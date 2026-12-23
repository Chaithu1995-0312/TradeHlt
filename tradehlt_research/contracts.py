"""Pydantic wire contracts; data-specific checks remain in the research tools.

The strict JSON parser still rejects duplicate keys and non-finite constants
before Pydantic sees the object. No malformed response can reach a tool.
"""
from typing import Annotated, Literal

import pydantic
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, field_validator

from .evidence import parse

Text = Annotated[str, StringConstraints(min_length=1, max_length=400)]
EvidenceIDs = Annotated[list[Text], Field(max_length=5)]
Group = Literal["direction", "session", "day_of_week"]


class StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)

    @field_validator("*")
    @classmethod
    def printable(cls, value):
        if isinstance(value, str) and (not value.strip() or not value.isprintable()):
            raise ValueError("Text must be printable and nonempty")
        return value


class Empty(StrictContract):
    pass


class Search(StrictContract):
    query: Annotated[str, StringConstraints(min_length=1, max_length=240)]
    limit: Annotated[int, Field(ge=1, le=5)]


class Stop(StrictContract):
    reason: Text


class Compare(StrictContract):
    field: Group
    left: Text
    right: Text
    stratum: Group | None
    prediction: Literal["higher", "lower"]
    reason: Text
    confounder: Text
    evidence_ids: EvidenceIDs


class FeatureExperiment(StrictContract):
    feature: Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,79}$")]
    design: Literal["rank_correlation", "median_contrast"]
    control: Group | None
    prediction: Literal["positive", "negative"]
    reason: Text
    confounder: Text
    evidence_ids: EvidenceIDs
    validation_question: Text


class Choice(StrictContract):
    choice: Annotated[int, Field(ge=1)]
    prediction: Literal["higher", "lower"]
    reason: Text
    confounder: Text


class Reflection(StrictContract):
    interpretation: Text
    limitation: Text
    next_question: Text


class Envelope(StrictContract):
    tool: Text
    args: dict


TOOLS = {
    "inspect_dataset": Empty,
    "search_research": Search,
    "read_history": Empty,
    "read_gate_verdicts": Empty,
    "propose_experiment": Compare,
    "inspect_features": Empty,
    "propose_feature_experiment": FeatureExperiment,
    "stop": Stop,
}


def validated(contract, obj):
    try:
        return contract.model_validate(obj, strict=True).model_dump()
    except ValidationError:
        # Do not echo arbitrary model-controlled data into the next prompt.
        raise ValueError(f"Response does not match {contract.__name__} schema") from None


def tool_call(raw, enabled):
    envelope = validated(Envelope, parse(raw))
    name = envelope["tool"]
    if name not in enabled or name not in TOOLS:
        raise ValueError("Tool is not enabled")
    return name, validated(TOOLS[name], envelope["args"])


def schema(contract):
    """Remove presentation-only titles; retain the generated JSON Schema."""
    def strip_titles(node):
        if isinstance(node, list):
            return [strip_titles(v) for v in node]
        if isinstance(node, dict):
            return {k: strip_titles(v) for k, v in node.items() if k != "title"}
        return node
    return strip_titles(contract.model_json_schema())


def tool_schemas(enabled):
    return {name: schema(TOOLS[name]) for name in enabled}


def version():
    return pydantic.__version__
