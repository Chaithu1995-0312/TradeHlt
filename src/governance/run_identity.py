"""
run_identity.py — the canonical Run-Identity authority (EFAP Stage 0/2).

The single source of truth for a run's identity record and for the join gate
that prevents Run A + Run B artifacts from being treated as one object.

Identity record (written as ``run_identity.json`` inside every run dir and carried
on every derived report):

    run_id:             <run_YYYYMMDD_HHMMSS_INSTRUMENT>  — minted once per run
    config_version:     <ACTIVE_VERSION>                   — human config version
    config_hash:        <sha256 from config registry meta>
    dataset_hash:       <sha256 of the consumed CSV/candle range (registered formula,
                        never inlined / never invented)>
    artifact_timestamp: <UTC ISO8601>
    identity_status:    VERIFIED | UNVERIFIED

VERIFIED  ⇔ all five data fields present and non-empty.
UNVERIFIED ⇔ any field missing/unprovable (e.g. historic pre-2026-09-16 runs that
             never recorded hashes). RECOMPUTE != RECOVER: an UNVERIFIED record is
             never silently upgraded, and UNVERIFIED inherits down to every derived
             report built on it.

The join gate (Stage 2) is::

    def can_join(a, b):                    # a, b → RunIdentity records
        if a.identity_status != "VERIFIED": return False
        if b.identity_status != "VERIFIED": return False
        if a.run_id      != b.run_id:         return False
        if a.config_hash != b.config_hash:    return False
        return True

Pure functions + a CLI audit. No side effects on import.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from copy import deepcopy
from collections.abc import Mapping
from datetime import date, time
from enum import Enum
import math
import marshal

VERIFIED = "VERIFIED"
UNVERIFIED = "UNVERIFIED"

# Canonical machine-readable join-gate reason codes (CI-greppable, archived with evidence).
DENY_UNVERIFIED_OPERAND = "UNVERIFIED_OPERAND"
DENY_RUN_ID_MISMATCH = "RUN_ID_MISMATCH"
DENY_CONFIG_HASH_MISMATCH = "CONFIG_HASH_MISMATCH"
ALLOW_REASON_CODE = "JOIN_ALLOWED"
DENY_CRT_BINDING = "CRT_RUN_BINDING_MISMATCH"
CRT_RUN_BINDING_VERSION = "1.0"
CRT_RUN_BINDING_HISTORY = frozenset({"1.0"})
CRT_ARTIFACT_BINDING_VERSION = "1.0"
CRT_ARTIFACT_BINDING_HISTORY = frozenset({"1.0"})

_IDENTITY_FIELDS = (
    "run_id",
    "config_version",
    "config_hash",
    "dataset_hash",
    "artifact_timestamp",
    "identity_status",
)


def dataset_hash(filepath: "str | Path") -> str:
    """SHA-256 of a data file's bytes (registered formula — the one place dataset
    hashing is defined). Deterministic: same bytes → same digest."""
    return hashlib.sha256(Path(filepath).read_bytes()).hexdigest()


def _verified(*values: object) -> bool:
    return all(v is not None and str(v).strip() != "" for v in values)


@dataclass(frozen=True)
class RunIdentity:
    """Legacy string identity with an optional, validated CRT package extension."""

    run_id: str = ""
    config_version: str = ""
    config_hash: str = ""
    dataset_hash: str = ""
    artifact_timestamp: str = ""
    identity_status: str = UNVERIFIED
    crt_run_binding: dict | None = None

    @property
    def is_verified(self) -> bool:
        return self.identity_status == VERIFIED and (self.crt_run_binding is None
            or valid_crt_run_binding(self.crt_run_binding, self.run_id))

    def to_dict(self) -> dict:
        result = {k: getattr(self, k) for k in _IDENTITY_FIELDS}
        if self.crt_run_binding is not None:
            result["crt_run_binding"] = deepcopy(self.crt_run_binding)
        return result

    @classmethod
    def from_dict(cls, d: dict) -> "RunIdentity":
        return cls(
            run_id=str(d.get("run_id") or ""),
            config_version=str(d.get("config_version") or ""),
            config_hash=str(d.get("config_hash") or ""),
            dataset_hash=str(d.get("dataset_hash") or ""),
            artifact_timestamp=str(d.get("artifact_timestamp") or ""),
            identity_status=str(d.get("identity_status") or UNVERIFIED),
            crt_run_binding=(deepcopy(d["crt_run_binding"]) if d.get("crt_run_binding") is not None
                             else {} if "crt_run_binding" in d else None),
        )

    @classmethod
    def from_json_file(cls, path: "str | Path") -> "RunIdentity":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def can_join(a: RunIdentity, b: RunIdentity) -> tuple[bool, str]:
    """EFAP Stage-2 join gate. Returns (allowed, reason).

    Deny order is load-bearing: any UNVERIFIED operand denies FIRST (closes the
    historical-run loophole), then run identity, then config identity. Each deny
    reason carries a canonical machine-readable code after ``[CODE]``.
    """
    if a.identity_status != VERIFIED:
        return False, (
            f"JOIN DENIED [{DENY_UNVERIFIED_OPERAND}]: "
            f"left artifact identity_status={a.identity_status} (not VERIFIED)"
        )
    if b.identity_status != VERIFIED:
        return False, (
            f"JOIN DENIED [{DENY_UNVERIFIED_OPERAND}]: "
            f"right artifact identity_status={b.identity_status} (not VERIFIED)"
        )
    if a.run_id != b.run_id:
        return False, (
            f"JOIN DENIED [{DENY_RUN_ID_MISMATCH}]: "
            f"cross-run join {a.run_id!r} != {b.run_id!r}"
        )
    if a.config_hash != b.config_hash:
        return False, (
            f"JOIN DENIED [{DENY_CONFIG_HASH_MISMATCH}]: "
            f"config_hash mismatch {a.config_hash[:8]} != {b.config_hash[:8]}"
        )
    if a.crt_run_binding is not None or b.crt_run_binding is not None:
        if (not valid_crt_run_binding(a.crt_run_binding, a.run_id)
                or not valid_crt_run_binding(b.crt_run_binding, b.run_id)
                or a.crt_run_binding != b.crt_run_binding
                or a.dataset_hash != b.dataset_hash
                or a.dataset_hash != a.crt_run_binding["feed"]["corpus_sha256"]
                or b.dataset_hash != b.crt_run_binding["feed"]["corpus_sha256"]):
            return False, f"JOIN DENIED [{DENY_CRT_BINDING}]: missing, invalid or different CRT run package"
    return True, f"JOIN ALLOWED [{ALLOW_REASON_CODE}]: {a.run_id}"


def validate_join_artifacts(left_path: "str | Path", right_path: "str | Path") -> tuple[bool, str]:
    """Convenience: can_join() over two on-disk ``run_identity.json`` records."""
    return can_join(
        RunIdentity.from_json_file(left_path),
        RunIdentity.from_json_file(right_path),
    )


def _main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="run_identity", description="EFAP run-identity gate")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pj = sub.add_parser("validate-join", help="deny/allow a join between two run_identity.json records")
    pj.add_argument("left", help="path to a run_identity.json")
    pj.add_argument("right", help="path to a run_identity.json")

    pm = sub.add_parser("show", help="print one run_identity.json record")
    pm.add_argument("path", help="path to a run_identity.json")

    args = ap.parse_args(argv)
    if args.cmd == "validate-join":
        ok, reason = validate_join_artifacts(args.left, args.right)
        print(reason)
        return 0 if ok else 1
    if args.cmd == "show":
        r = RunIdentity.from_json_file(args.path)
        print(json.dumps(r.to_dict(), indent=2))
        return 0
    return 2


def build_identity(
    run_id: str,
    config_version: str,
    config_hash: str,
    dataset_hash: str,
    artifact_timestamp: str | None = None,
) -> RunIdentity:
    """Construct an identity record, computing ``identity_status``.

    VERIFIED requires every data field present AND non-empty. Any missing/unprovable
    field ⇒ UNVERIFIED (never fabricated — RECOMPUTE != RECOVER)."""
    ts = artifact_timestamp or datetime.now(timezone.utc).isoformat()
    status = (
        VERIFIED
        if _verified(run_id, config_version, config_hash, dataset_hash, ts)
        else UNVERIFIED
    )
    return RunIdentity(
        run_id=run_id,
        config_version=config_version,
        config_hash=config_hash,
        dataset_hash=dataset_hash,
        artifact_timestamp=ts,
        identity_status=status,
    )

def _identity_value(value):
    """Closed deterministic encoding; never default=str an unknown runtime object."""
    if isinstance(value, Enum):
        return _identity_value(value.value)
    if is_dataclass(value) and not isinstance(value, type):
        return _identity_value({f.name: getattr(value, f.name) for f in fields(value)})
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else {"float": str(value)}
    if isinstance(value, (datetime, date, time)):
        return {"type": type(value).__name__, "iso": value.isoformat()}
    if isinstance(value, Path):
        return {"path": value.as_posix()}
    if isinstance(value, Mapping):
        # Feature timestamp maps have datetime keys; retain types and deterministic order.
        pairs = [(_identity_value(k), _identity_value(v)) for k, v in value.items()]
        return {"mapping": sorted(pairs, key=lambda pair: json.dumps(pair[0], sort_keys=True))}
    if isinstance(value, (list, tuple)):
        return [_identity_value(v) for v in value]
    if type(value).__module__.split(".")[0] == "numpy":
        return {"numpy_dtype": str(value.dtype), "shape": list(value.shape),
                "values": _identity_value(value.tolist())}
    raise ValueError(f"unsupported identity value: {type(value).__module__}.{type(value).__name__}")


def identity_digest(value) -> str:
    """Canonical SHA-256 for the additive CRT package, not a new dataset formula."""
    return hashlib.sha256(json.dumps(_identity_value(value), sort_keys=True,
                                    separators=(",", ":"), ensure_ascii=True,
                                    allow_nan=False).encode("utf-8")).hexdigest()


def callable_fingerprint(fn) -> dict:
    """Pin the bound implementation, including a substituted Python method's code.

    Captured closure/global state is not certified; production eligibility is separate.
    """
    fn = getattr(fn, "__func__", fn)
    code = getattr(fn, "__code__", None)
    if code is None:
        raise ValueError("CRT binding requires an inspectable Python callable")
    return {"symbol": fn.__module__ + "." + fn.__qualname__,
            # v3+ encodes reference sharing: retaining an event's string constant can
            # change those bytes without changing code. v2 pins code content instead.
            "code_sha256": hashlib.sha256(marshal.dumps(code, 2)).hexdigest(),
            "defaults_sha256": identity_digest({"defaults": fn.__defaults__, "kwdefaults": fn.__kwdefaults__})}


def build_crt_run_binding(run_id: str, route: str, components: dict, feed: dict, selection: dict) -> dict:
    """Mint provenance only. Never grants production or upgrades an EFAP status."""
    result = {"schema_version": CRT_RUN_BINDING_VERSION, "run_id": run_id,
              "route": route, "components": deepcopy(components), "feed": deepcopy(feed),
              "selection": deepcopy(selection),
              "binding_status": "BOUND", "production_eligible": False}
    result["package_sha256"] = identity_digest(result)
    if not valid_crt_run_binding(result, run_id):
        raise ValueError("incomplete CRT per-run binding")
    return result


def valid_crt_run_binding(binding, run_id: str) -> bool:
    """Fail closed on absent/unknown/malformed extension fields or stale content hash."""
    fields = {"schema_version", "run_id", "route", "components", "feed",
              "binding_status", "production_eligible", "package_sha256", "selection"}
    try:
        if not isinstance(binding, dict) or set(binding) != fields:
            return False
        if (binding["schema_version"] != CRT_RUN_BINDING_VERSION or not run_id
                or binding["run_id"] != run_id
                or binding["route"] not in {"shared_native", "recorded_replay"}
                or binding["binding_status"] != "BOUND" or binding["production_eligible"] is not False):
            return False
        selection = binding["selection"]
        if (not isinstance(selection, dict) or set(selection) != {"constructor_id", "profile", "source"}
                or selection["profile"] != {"shared_native": "strict_founding_v1",
                                            "recorded_replay": "engine_compatible"}[binding["route"]]
                or not isinstance(selection["constructor_id"], str)
                or len(selection["constructor_id"]) != 64  # structural: sha256 hex digest length
                or any(c not in "0123456789abcdef" for c in selection["constructor_id"])):
            return False
        source = selection["source"]
        if binding["route"] == "shared_native":
            if source is not None:
                return False
        elif (not isinstance(source, dict) or set(source) != {"run_id", "policy_id", "manifest_sha256", "events_sha256"}
              or not all(isinstance(v, str) and v for v in source.values())
              or any(len(source[k]) != 64 or any(c not in "0123456789abcdef" for c in source[k])  # structural: sha256 hex digest length
                     for k in ("policy_id", "manifest_sha256", "events_sha256"))):
            return False
        components, feed = binding["components"], binding["feed"]
        required = {"configuration", "features", "capabilities", "implementation", "selection"}
        if not isinstance(components, dict) or not isinstance(feed, dict) or set(components) != required:
            return False
        for digest in list(components.values()) + [feed["corpus_sha256"], feed["stream_sha256"]]:
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):  # structural: sha256 hex digest length
                return False
        if (set(feed) != {"corpus_sha256", "stream_sha256", "rows", "start", "end", "timestamp_clock"}
                or type(feed["rows"]) is not int or feed["rows"] < 1
                or not feed["start"] or not feed["end"] or feed["timestamp_clock"] != "UTC"):
            return False
        timestamps = [datetime.fromisoformat(feed[k]) for k in ("start", "end")]
        if any(ts.utcoffset() != timezone.utc.utcoffset(ts) for ts in timestamps) or timestamps[1] < timestamps[0]:
            return False
        payload = {k: v for k, v in binding.items() if k != "package_sha256"}
        return binding["package_sha256"] == identity_digest(payload)
    except (KeyError, TypeError, ValueError):
        return False


def bind_crt_identity(identity: RunIdentity, binding: dict) -> RunIdentity:
    """Attach a validated additive package without changing the legacy EFAP verdict."""
    if not valid_crt_run_binding(binding, identity.run_id):
        raise ValueError("invalid CRT per-run binding")
    if identity.dataset_hash != binding["feed"]["corpus_sha256"]:
        raise ValueError("CRT package dataset differs from run identity")
    return RunIdentity(**{**identity.to_dict(), "crt_run_binding": deepcopy(binding)})


class CandleFeedIdentity:
    """Check every consumed bar against the admitted parser stream before execution.

    Version 1 requires the entire admitted corpus in order, including warmup. Windows
    must be admitted separately; indexes are never rebased to fit founding packets.
    """
    def __init__(self, expected, *, corpus_sha256: str, rows: int):
        self.expected = iter(expected)
        self.corpus_sha256 = corpus_sha256
        self.rows = rows
        self.count = 0
        self.start = self.end = ""
        self._hash = hashlib.sha256()

    @staticmethod
    def _row(candle):
        ts = candle.timestamp
        if not isinstance(ts, datetime):
            raise ValueError("CRT feed requires datetime timestamps")
        ts = ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)
        values = [float(getattr(candle, name)) for name in ("open", "high", "low", "close", "volume")]
        if not all(math.isfinite(v) for v in values) or type(candle.index) is not int:
            raise ValueError("CRT feed requires finite OHLCV and integer indexes")
        return [ts.isoformat(), *values, candle.index]

    def admit(self, candle):
        expected = next(self.expected, None)
        actual = self._row(candle)
        if expected is None or actual != self._row(expected):
            raise ValueError(f"CRT consumed feed mismatch at row {self.count}")
        self._hash.update(json.dumps(actual, separators=(",", ":"), allow_nan=False).encode("utf-8") + b"\n")
        self.start = self.start or actual[0]
        self.end = actual[0]
        self.count += 1

    def finish(self) -> dict:
        if self.count != self.rows or next(self.expected, None) is not None or self.count < 1:
            raise ValueError("CRT consumed feed incomplete or declared count differs")
        return {"corpus_sha256": self.corpus_sha256, "stream_sha256": self._hash.hexdigest(),
                "rows": self.count, "start": self.start, "end": self.end, "timestamp_clock": "UTC"}



_CRT_ARTIFACT_ROLES = ("events", "trades_csv", "construction_trace")


def _crt_artifact_path(pointer, root: Path):
    if pointer is None or pointer == "":
        return None
    if not isinstance(pointer, str):
        raise ValueError("CRT artifact pointer must be a string")
    path = Path(pointer)
    return (path if path.is_absolute() else root / path).resolve()


def _crt_bound_record(manifest: dict, root: Path) -> tuple[RunIdentity, RunIdentity]:
    raw = manifest["identity"]
    if not isinstance(raw, dict):
        raise ValueError("missing bound CRT identity")
    record = RunIdentity.from_dict(raw)
    if (not valid_crt_run_binding(record.crt_run_binding, record.run_id)
            or record.run_id != manifest["run_id"]
            or record.dataset_hash != record.crt_run_binding["feed"]["corpus_sha256"]
            or record.identity_status not in {VERIFIED, UNVERIFIED}):
        raise ValueError("invalid bound CRT identity")
    if record.identity_status == VERIFIED and not _verified(
            record.run_id, record.config_version, record.config_hash,
            record.dataset_hash, record.artifact_timestamp):
        raise ValueError("incomplete VERIFIED CRT identity")
    identity_path = _crt_artifact_path(manifest["artifacts"]["identity"], root)
    sidecar = None if identity_path is None else json.loads(identity_path.read_bytes())
    if sidecar != raw:
        raise ValueError("CRT identity sidecar differs from manifest")
    fingerprint = manifest["fingerprint"]
    if any(fingerprint[k] != getattr(record, k) for k in
           ("config_version", "config_hash", "dataset_hash")):
        raise ValueError("CRT manifest fingerprint differs from identity")
    return record, RunIdentity.from_dict(sidecar)


def _crt_artifact_contents(manifest: dict, root: Path):
    entries, contents = {}, {}
    identity_path = _crt_artifact_path(manifest["artifacts"]["identity"], root)
    seen = set()
    for role in _CRT_ARTIFACT_ROLES:
        path = _crt_artifact_path(manifest["artifacts"].get(role), root)
        if path is None:
            entries[role] = None  # an empty writer output is explicitly absent
            continue
        if path == identity_path or path.name == "run_manifest.json" or path in seen:
            raise ValueError("aliased or self-referential CRT artifact")
        seen.add(path)
        data = path.read_bytes()
        entries[role] = {"path": str(path), "sha256": hashlib.sha256(data).hexdigest()}
        contents[role] = data
    return entries, contents


def _validate_crt_output_rows(record: RunIdentity, contents: dict) -> None:
    import csv
    import io
    for role in ("events", "trades_csv"):
        if role not in contents:
            continue
        text = contents[role].decode("utf-8")
        rows = ([json.loads(line) for line in text.splitlines()] if role == "events"
                else list(csv.DictReader(io.StringIO(text))))
        if not rows:
            raise ValueError("declared CRT row artifact is empty")
        for row in rows:
            if (not isinstance(row, dict) or row.get("run_id") != record.run_id
                    or row.get("crt_package_sha256") != record.crt_run_binding["package_sha256"]
                    or row.get("identity_status") != record.identity_status):
                raise ValueError("CRT output row differs from bound identity")


def seal_crt_artifacts(manifest: dict, *, root: Path) -> dict:
    """Seal declared finalized output bytes; never mint or upgrade identity.

    The inline envelope excludes itself, the manifest and the identity file.
    Null roles describe absent writer outputs, not a missing file fallback.
    """
    record, sidecar = _crt_bound_record(manifest, root)
    entries, contents = _crt_artifact_contents(manifest, root)
    _validate_crt_output_rows(record, contents)
    envelope = {"schema_version": CRT_ARTIFACT_BINDING_VERSION,
                "run_id": record.run_id,
                "package_sha256": record.crt_run_binding["package_sha256"],
                "identity_sha256": identity_digest(manifest["identity"]),
                "artifacts": entries}
    return dict(envelope, envelope_sha256=identity_digest(envelope))


def read_crt_consumer_artifacts(manifest: dict, *, root: Path,
                                run_id: str, corpus_sha: str) -> dict:
    """Validate bound outputs and return the exact bytes checked, not a reread.

    Legacy evidence is explicitly unbound. A present malformed extension or
    seal never falls back to legacy. This is provenance, not authenticity.
    """
    raw = manifest.get("identity")
    if raw is not None and not isinstance(raw, dict):
        raise ValueError("invalid CRT manifest identity container")
    raw = raw or {}
    if "crt_run_binding" not in raw:
        if "crt_artifact_binding" in manifest:
            raise ValueError("CRT artifact seal without bound identity")
        pointer = manifest.get("artifacts", {}).get("identity")
        if pointer:
            sidecar = json.loads(_crt_artifact_path(pointer, root).read_bytes())
            if not isinstance(sidecar, dict) or "crt_run_binding" in sidecar:
                raise ValueError("one-sided CRT bound identity")
        return {"identity_evidence": "LEGACY_UNBOUND", "identity": None, "contents": {}}
    record, sidecar = _crt_bound_record(manifest, root)
    if record.run_id != run_id or record.dataset_hash != corpus_sha:
        raise ValueError("CRT consumer run/corpus identity mismatch")
    envelope = manifest["crt_artifact_binding"]
    expected_fields = {"schema_version", "run_id", "package_sha256", "identity_sha256",
                       "artifacts", "envelope_sha256"}
    if (not isinstance(envelope, dict) or set(envelope) != expected_fields
            or envelope["schema_version"] != CRT_ARTIFACT_BINDING_VERSION
            or envelope["run_id"] != record.run_id
            or envelope["package_sha256"] != record.crt_run_binding["package_sha256"]
            or envelope["identity_sha256"] != identity_digest(raw)
            or envelope["envelope_sha256"] != identity_digest(
                {k: v for k, v in envelope.items() if k != "envelope_sha256"})):
        raise ValueError("invalid CRT artifact seal")
    entries, contents = _crt_artifact_contents(manifest, root)
    if envelope["artifacts"] != entries:
        raise ValueError("CRT artifact content or pointer mismatch")
    _validate_crt_output_rows(record, contents)
    allowed, reason = can_join(record, sidecar)
    if not allowed:
        if record.identity_status == UNVERIFIED:
            return {"identity_evidence": "BOUND_UNVERIFIED", "identity": record,
                    "contents": {}, "reason": reason}
        raise ValueError(reason)
    return {"identity_evidence": "BOUND_VERIFIED", "identity": record, "contents": contents}


if __name__ == "__main__":
    raise SystemExit(_main())
