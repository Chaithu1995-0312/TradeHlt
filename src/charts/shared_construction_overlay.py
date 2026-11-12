"""Read recorded schema-3 steps through THIS run's explicit artifact pointer.

No constructor/resolver execution, cache search, state carry-forward or founding
geometry reconstruction. This is structural-step evidence, not a trade lifecycle.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from config_layer.crt_constructor import PROFILE_ENGINE_COMPATIBLE, PROFILE_STRICT_FOUNDING
from runtime.crt_replay_source import SUPPORTED_CRT_REPLAY_TIMEFRAMES
from runtime.crt_construction_trace import CURRENT_TRACE_SCHEMA_VERSION, ONTOLOGY_M15_STATES

_ROOT = Path(__file__).resolve().parents[2]
_STATUSES = {"WARMUP", "NO_ENGINE", "NOT_SELECTED", "CURRENT_STEP",
             "NO_CURRENT_STEP", "BAR_MISMATCH", "READ_ERROR"}


def _timestamp(value):
    dt = datetime.fromisoformat(value) if isinstance(value, str) else value
    if not isinstance(dt, datetime):
        raise ValueError("invalid trace timestamp")
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def load_shared_track(run_dir: Path, *, run_id: str, instrument: str,
                      corpus_sha: str | None, base_ts: list, timeframe: str = "M15") -> dict:
    """Fail closed on ambiguous/mixed identity; pad missing bars without guessing.

    The existing run_manifest_v2 artifacts mapping supplies the path. Relative
    paths follow the writer's repository-relative convention, never a filename
    search. Config identity must be consistent across all rows; this is not a
    replacement for production certification. Bound runs additionally require the
    canonical run/artifact envelope and consume its checked bytes.
    """
    identity_evidence = "UNAVAILABLE"

    def unavailable(reason):
        return {"states": ["UNAVAILABLE"] * len(base_ts),
                "statuses": ["UNAVAILABLE"] * len(base_ts),
                "handover_ids": [None] * len(base_ts),
                "source": f"UNAVAILABLE:{reason}", "identity_evidence": identity_evidence}

    if (not isinstance(corpus_sha, str) or len(corpus_sha) != 64  # structural: sha256 hex digest length
            or any(c not in "0123456789abcdef" for c in corpus_sha)):
        return unavailable("shared construction requires full corpus hash")
    try:
        manifest = json.loads((Path(run_dir) / "run_manifest.json").read_text(encoding="utf-8"))
        if (manifest["run_id"] != run_id or manifest["instrument"] != instrument
                or timeframe not in SUPPORTED_CRT_REPLAY_TIMEFRAMES
                or manifest["timeframe"] != timeframe):
            raise ValueError("shared construction manifest identity mismatch")
        from governance.run_identity import read_crt_consumer_artifacts
        identity_evidence = "INVALID_BOUND"
        evidence = read_crt_consumer_artifacts(manifest, root=_ROOT,
                                               run_id=run_id, corpus_sha=corpus_sha)
        identity_evidence = evidence["identity_evidence"]
        if identity_evidence == "BOUND_UNVERIFIED":
            return unavailable("bound CRT identity is UNVERIFIED")
        bound_identity = evidence["identity"]
        pointer = (manifest.get("artifacts") or {}).get("construction_trace")
        if pointer is None:
            # The trace is opt-in (`crt_construction_trace.enabled`, false in every config):
            # a run without one has recorded nothing, which is not an identity failure.
            return unavailable("no construction_trace recorded for this run "
                               "(crt_construction_trace.enabled was false)")
        if not isinstance(pointer, str) or not pointer:
            raise ValueError("missing construction_trace artifact pointer")
        path = Path(pointer)
        if not path.is_absolute():
            path = _ROOT / path
        by_ts = {}
        config_identity = None
        policy_identity = None
        previous_ts = None
        previous_index = None
        data = (evidence["contents"]["construction_trace"] if bound_identity is not None
                else path.read_bytes())
        for line in data.decode("utf-8").splitlines():
            row = json.loads(line)
            if (row["schema_version"] != CURRENT_TRACE_SCHEMA_VERSION
                    or row["run_id"] != run_id or row["instrument"] != instrument
                    or row["timeframe"] != timeframe or row["corpus_sha256"] != corpus_sha
                    or row["construction.source"] != "shared_constructor"
                    or row["producer_id"] != "shared_construction_trace_v3"
                    or row["comparison_mode"] not in {"independent", "shared_only"}):
                raise ValueError("shared construction trace identity mismatch")
            config = (row["config_version"], row["config_hash"], row["comparison_mode"])
            if any(not isinstance(v, str) or not v for v in config):
                raise ValueError("missing trace config identity")
            if config_identity is not None and config != config_identity:
                raise ValueError("mixed trace config identity")
            if bound_identity is not None and config[:2] != (
                    bound_identity.config_version, bound_identity.config_hash):
                raise ValueError("trace configuration differs from bound run")
            config_identity = config
            ts = _timestamp(row["timestamp"])
            index = row["bar_index"]
            if (type(index) is not int or index < 0 or
                    (previous_index is not None and index <= previous_index) or
                    (previous_ts is not None and ts <= previous_ts)):
                raise ValueError("duplicate or unordered shared trace bar")
            previous_index, previous_ts = index, ts
            status, step = row["construction.status"], row["construction.step"]
            handover_id = row["construction.handover_id"]
            if status not in _STATUSES or row["phase"] not in {"WARMUP", "LIVE"}:
                raise ValueError("invalid shared trace status/phase")
            if (status == "WARMUP") != (row["phase"] == "WARMUP"):
                raise ValueError("inconsistent shared trace warmup status")
            if handover_id is not None and (not isinstance(handover_id, str) or not handover_id):
                raise ValueError("invalid recorded handover identity")
            state = "UNAVAILABLE"
            if status == "CURRENT_STEP":
                if (not isinstance(step, dict) or step.get("state_after") not in ONTOLOGY_M15_STATES
                        or step.get("profile") not in {PROFILE_ENGINE_COMPATIBLE, PROFILE_STRICT_FOUNDING}
                        or "policy_id" not in step
                        or type(row["construction.engine_bar_index"]) is not int
                        or row["construction.engine_bar_index"] < 0):
                    raise ValueError("invalid current construction step")
                # Engine-compatible steps deliberately have no strict policy ID.
                pid = step["policy_id"]
                if ((step["profile"] == PROFILE_ENGINE_COMPATIBLE and pid is not None)
                        or (step["profile"] == PROFILE_STRICT_FOUNDING
                            and (not isinstance(pid, str) or not pid))):
                    raise ValueError("invalid construction policy identity")
                if (bound_identity is not None and step["profile"] !=
                        bound_identity.crt_run_binding["selection"]["profile"]):
                    raise ValueError("trace profile differs from bound route")
                identity = (step["profile"], pid)
                if policy_identity is not None and identity != policy_identity:
                    raise ValueError("mixed construction policy identity")
                policy_identity = identity
                state = step["state_after"]
            elif step is not None:
                raise ValueError("non-current trace carries a construction step")
            by_ts[ts] = (state, status, handover_id)
        if not by_ts:
            raise ValueError("empty shared construction trace")
        aligned = [by_ts.get(_timestamp(ts), ("UNAVAILABLE", "MISSING_BAR", None)) for ts in base_ts]
        return {"states": [r[0] for r in aligned], "statuses": [r[1] for r in aligned],
                "handover_ids": [r[2] for r in aligned],
                "source": "RECORDED:shared_constructor/schema3",
                "identity_evidence": identity_evidence}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if identity_evidence == "BOUND_VERIFIED":
            identity_evidence = "INVALID_BOUND"
        return unavailable(f"shared construction ({exc})")
