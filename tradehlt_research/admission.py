"""Resolve operator-approved discovery inputs before accessing source bytes."""
from dataclasses import dataclass
from pathlib import Path
import re

from .evidence import HEX, digest, parse

REGISTRY = Path("results/local_research/discovery-admissions.json")
DATASET_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}")
KINDS = {"csv", "account_backtest"}


@dataclass(frozen=True)
class DiscoveryApproval:
    path: Path
    dataset_id: str
    sha256: str
    kind: str

    def identity(self):
        return {"dataset_id": self.dataset_id, "classification": "discovery",
                "expected_sha256": self.sha256, "kind": self.kind}


def approved_source(root, source):
    """Only the local operator's registry, not CSV/report metadata, can authorize access."""
    root = Path(root).resolve(strict=True)
    registry = root / REGISTRY
    if any(p.is_symlink() for p in (registry, registry.parent, registry.parent.parent)):
        raise ValueError("Refusing symlinked discovery registry or parent")
    if not registry.is_file():
        raise ValueError(f"No discovery approvals. Review the dataset and configure {REGISTRY}.")
    with registry.open("rb") as fp:
        raw = fp.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("Discovery registry exceeds the size limit")
    doc = parse(raw)
    if not isinstance(doc, dict) or type(doc.get("version")) is not int or doc["version"] != 1:
        raise ValueError("Expected discovery registry version 1")
    if set(doc) != {"version", "datasets"} or not isinstance(doc["datasets"], list):
        raise ValueError("Malformed discovery registry")
    requested = Path(source).absolute()
    resolved = requested.resolve()
    if requested != resolved:
        raise ValueError("Use the canonical source path, not a symlink or indirect path")
    approvals, ids = {}, set()
    fields = {"path", "dataset_id", "classification", "sha256", "kind"}
    for row in doc["datasets"]:
        if not isinstance(row, dict) or set(row) != fields or not all(isinstance(v, str) for v in row.values()):
            raise ValueError("Malformed discovery approval")
        if (not DATASET_ID.fullmatch(row["dataset_id"]) or not HEX.fullmatch(row["sha256"])
                or row["classification"] != "discovery" or row["kind"] not in KINDS):
            raise ValueError("Invalid discovery approval")
        path = root / row["path"]
        if path != path.resolve() or path.suffix.lower() != (
                ".csv" if row["kind"] == "csv" else ".json"):
            raise ValueError("Invalid canonical discovery approval path or extension")
        if path in approvals or row["dataset_id"] in ids:
            raise ValueError("Duplicate discovery path or dataset ID")
        approvals[path] = DiscoveryApproval(path, row["dataset_id"], row["sha256"], row["kind"])
        ids.add(row["dataset_id"])
    if resolved not in approvals:
        raise ValueError("Source is not approved for discovery. No source data read.")
    return approvals[resolved]


def receipt(source, manifest, root=None, role="discovery"):
    """Resolve an operator receipt. Hold-out data (role="holdout") needs an explicit manifest."""
    if role not in ("discovery", "holdout"):
        raise ValueError("Unknown data role")
    if manifest is None and role != "discovery":
        raise ValueError("Hold-out data needs an explicit operator-reviewed receipt")
    if manifest is None:
        approval = approved_source(root or Path.cwd(), source)
        if digest(approval.path.read_bytes()) != approval.sha256:
            raise ValueError("Discovery registry fingerprint mismatch")
        return {"dataset_id": approval.dataset_id, "sha256": approval.sha256,
                "role": "discovery", "path": str(approval.path),
                "receipt_sha256": digest(str((approval.path, approval.dataset_id, approval.sha256, approval.kind)).encode()),
                "trust": "operator_attested_discovery_not_independently_certified"}
    manifest = Path(manifest)
    raw = manifest.read_bytes()
    entry = parse(raw)
    expected = {"schema_version", "dataset_id", "role", "sha256", "reviewed_by", "review_note", "path"}
    if not isinstance(entry, dict) or set(entry) != expected or type(entry["schema_version"]) is not int or entry["schema_version"] != 1:
        raise ValueError("Invalid discovery admission schema")
    if entry["role"] != role:
        raise ValueError(f"Only explicitly reviewed {role} data may be measured here")
    if not isinstance(entry["dataset_id"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", entry["dataset_id"]):
        raise ValueError("Invalid dataset ID")
    for field in ("reviewed_by", "review_note"):
        if not isinstance(entry[field], str) or not 1 <= len(entry[field].strip()) <= 500:
            raise ValueError(f"Invalid admission {field}")
    if not isinstance(entry["sha256"], str) or not HEX.fullmatch(entry["sha256"]):
        raise ValueError("Invalid evidence fingerprint")
    requested = Path(source).absolute()
    if requested != requested.resolve() or not isinstance(entry["path"], str):
        raise ValueError("Use the canonical source path")
    approved = Path(root or Path.cwd()) / entry["path"]
    if approved != approved.resolve() or approved != requested:
        raise ValueError("Source path is not approved; no source data read")
    if digest(requested.read_bytes()) != entry["sha256"]:
        raise ValueError(f"{role.capitalize()} admission fingerprint mismatch")
    return {"dataset_id": entry["dataset_id"], "sha256": entry["sha256"],
            "role": entry["role"], "path": str(requested), "reviewed_by": entry["reviewed_by"],
            "review_note": entry["review_note"], "receipt_sha256": digest(raw),
            "trust": "operator_attested_discovery_not_independently_certified"}
