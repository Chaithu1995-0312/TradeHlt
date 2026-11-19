"""FR-243: canonical names are unique and model descriptors are stable snapshots."""

import hashlib
import json

import pytest

from features import feature_schema as schema


def _ontology(first_key="a", second_key="b", second_index=1):
    return {schema._ITERATED_SECTIONS[0]: {
        "first": {"lineage": {"vector_key": first_key, "vector_index": 0}},
        "second": {"lineage": {"vector_key": second_key, "vector_index": second_index}},
        "not_a_vector": {"lineage": {"vector_key": [], "vector_index": []}},
    }}


@pytest.mark.parametrize("cross_section", [False, True])
def test_duplicate_vector_names_at_different_indices_raise(monkeypatch, cross_section):
    ontology = _ontology(second_key="a")
    if cross_section:
        entries = ontology[schema._ITERATED_SECTIONS[0]]
        ontology[schema._ITERATED_SECTIONS[1]] = {"second": entries.pop("second")}
    monkeypatch.setattr(schema, "load_ontology", lambda: ontology)
    with pytest.raises(RuntimeError, match="vector_key.*a"):
        schema._generate_canonical_features()


@pytest.mark.parametrize("index", [0, 2])
def test_duplicate_indices_and_gaps_still_raise(monkeypatch, index):
    monkeypatch.setattr(schema, "load_ontology", lambda: _ontology(second_index=index))
    with pytest.raises(RuntimeError, match="vector_index"):
        schema._generate_canonical_features()


def test_non_vector_entries_do_not_acquire_vector_requirements(monkeypatch):
    monkeypatch.setattr(schema, "load_ontology", _ontology)
    assert schema._generate_canonical_features() == ("a", "b")


def test_model_descriptor_detaches_from_callers_list():
    names = ["model_input_a", "model_input_b"]
    descriptor = schema.SchemaObject("subset", 2, "1", names)
    checksum = descriptor.checksum
    names[:] = ["different"]
    assert descriptor.features == ["model_input_a", "model_input_b"]
    assert descriptor.n_features == len(descriptor.features) == 2
    assert descriptor.checksum == checksum
    assert descriptor.checksum == hashlib.md5(
        json.dumps(descriptor.features, sort_keys=True).encode()
    ).hexdigest()


@pytest.mark.parametrize("view", ["features", "feature_names", "getitem", "get", "items", "values"])
def test_public_list_views_cannot_mutate_descriptor(view):
    descriptor = schema.SchemaObject("subset", 2, "1", ["a", "b"])
    lists = {
        "features": descriptor.features,
        "feature_names": descriptor.feature_names,
        "getitem": descriptor["features"],
        "get": descriptor.get("features"),
        "items": dict(descriptor.items())["features"],
        "values": next(value for value in descriptor.values() if isinstance(value, list)),
    }
    assert isinstance(lists[view], list)
    lists[view].append("extra")
    assert descriptor.features == descriptor.feature_names == descriptor["features"] == ["a", "b"]


@pytest.mark.parametrize("attribute,value", [
    ("features", ["changed"]), ("feature_names", ["changed"]),
    ("n_features", 99), ("checksum", "changed"), ("name", "changed"), ("version", "changed"),
])
def test_descriptor_metadata_cannot_be_reassigned(attribute, value):
    descriptor = schema.SchemaObject("subset", 2, "1", ["a", "b"])
    with pytest.raises(AttributeError):
        setattr(descriptor, attribute, value)


def test_descriptor_dimension_must_match_its_own_names():
    with pytest.raises(ValueError, match="n_features"):
        schema.SchemaObject("subset", 3, "1", ["a", "b"])


@pytest.mark.parametrize("invalid_name", ["", []])
def test_descriptor_requires_immutable_feature_names(invalid_name):
    with pytest.raises(ValueError, match="feature names"):
        schema.SchemaObject("subset", 1, "1", [invalid_name])


def test_model_subset_order_is_independent_of_named_rule_fields():
    from features.gaussian_schema_contract import extract_model_feature_vector

    descriptor = schema.SchemaObject("subset", 2, "1", ["momentum_score", "ema_fast"])
    inputs = {"ema_fast": 100.0, "momentum_score": 0.25, "rule_context": "keep named"}
    assert extract_model_feature_vector(inputs, descriptor.feature_names) == [0.25, 100.0]
    assert inputs["rule_context"] == "keep named"


def test_live_schema_identity_and_model_list_interfaces_are_preserved():
    # Re-pinned 2026-11-18 to schema 13.0 (F-133..F-135: renames + slot meanings; 79 slots, order unchanged).
    assert schema.SCHEMA_VERSION == "13.0"
    assert schema.CANONICAL_FEATURE_DIM == len(schema.CANONICAL_FEATURES) == 79
    assert schema.SCHEMA_HASH == "e8a765172b03d1f42aea83ee9d251113"
    assert schema.FEATURE_ORDER_HASH == "6945b671f49f8cf7"
    for descriptor in (schema.GAUSSIAN_SCHEMA, schema.TRADENET_SCHEMA):
        assert descriptor.features == list(schema.CANONICAL_FEATURES)
        assert descriptor.feature_names == descriptor.get("features")
        assert dict(descriptor.items()) == {
            "name": descriptor.name, "n_features": 79, "version": "3.0",
            "features": list(schema.CANONICAL_FEATURES),
        }
