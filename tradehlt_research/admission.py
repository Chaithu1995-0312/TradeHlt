"""Explicit discovery review receipt. A local operator attests prior use; never infer it."""
from pathlib import Path
import re

from .evidence import HEX, digest, parse

MARKER = "EXPLORATORY_NOT_HOLDOUT"


def receipt(source, manifest):
    if manifest is None:
        raise ValueError("Measurement requires --admission with a reviewed discovery-file fingerprint")
    manifest = Path(manifest)
    raw = manifest.read_bytes()
    entry = parse(raw)
    expected = {"schema_version", "dataset_id", "role", "sha256", "reviewed_by", "review_note"}
    if not isinstance(entry, dict) or set(entry) != expected or type(entry["schema_version"]) is not int or entry["schema_version"] != 1:
        raise ValueError("Invalid discovery admission schema")
    if entry["role"] != "discovery":
        raise ValueError("Only explicitly reviewed discovery data may be measured")
    if not isinstance(entry["dataset_id"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", entry["dataset_id"]):
        raise ValueError("Invalid dataset ID")
    for field in ("reviewed_by", "review_note"):
        if not isinstance(entry[field], str) or not 1 <= len(entry[field].strip()) <= 500:
            raise ValueError(f"Invalid admission {field}")
    if not isinstance(entry["sha256"], str) or not HEX.fullmatch(entry["sha256"]):
        raise ValueError("Invalid evidence fingerprint")
    if digest(Path(source).read_bytes()) != entry["sha256"]:
        raise ValueError("Discovery admission fingerprint mismatch")
    return {"dataset_id": entry["dataset_id"], "sha256": entry["sha256"],
            "role": entry["role"], "reviewed_by": entry["reviewed_by"],
            "review_note": entry["review_note"], "receipt_sha256": digest(raw),
            "trust": "operator_attested_discovery_not_independently_certified"}
