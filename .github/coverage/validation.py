"""Evidence checks for coverage and test relocation; no application imports or execution.

Counts are exact rather than rounded percentages. A missing file, missing branch
measurement, duplicate test or changed input can never produce a complete result.
"""
from collections import Counter
from pathlib import PurePosixPath
from xml.etree import ElementTree


def _path(value):
    name = value.replace("\\", "/")
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts or ":" in name:
        raise ValueError(f"Expected repository-relative path: {value!r}")
    return path.as_posix()


def junit_outcomes(path):
    """Count actual case records, including collection/setup errors and skip reasons."""
    root = ElementTree.parse(path).getroot()
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError("Not a JUnit testsuite/testsuites document")
    result = dict(total=0, passed=0, failed=0, errors=0, skipped=0, issues=[])
    for case in root.iter("testcase"):
        result["total"] += 1
        states = [tag for tag in ("failure", "error", "skipped") if case.find(tag) is not None]
        if len(states) > 1:
            raise ValueError("Contradictory outcome tags on a test case")
        state = states[0] if states else None
        bucket = {"failure": "failed", "error": "errors", "skipped": "skipped"}.get(state, "passed")
        result[bucket] += 1
        if state:
            node = case.find(state)
            result["issues"].append({"class": case.get("classname", ""), "name": case.get("name", ""),
                                     "outcome": state, "message": node.get("message", ""),
                                     "detail": node.text or ""})
    result["status"] = "EMPTY" if not result["total"] else (
        "FAILED" if result["failed"] or result["errors"] else (
            "INCOMPLETE" if result["skipped"] else "PASSED"))
    return result


def _count(summary, key):
    value = summary[key]
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid coverage count {key}={value!r}")
    return value


def coverage_result(report, inventory):
    """Evaluate a declared source inventory, keeping unreported files visible.

    The caller owns the inventory. This does not establish that the inventory is
    the whole repository. Branch-free measured files are valid; empty scope is not.
    """
    scope = [_path(p) for p in inventory]
    if len(scope) != len(set(scope)):
        raise ValueError("Duplicate coverage inventory paths")
    files = {_path(p): value for p, value in report["files"].items()}
    if len(files) != len(report["files"]):
        raise ValueError("Coverage paths collide after normalization")
    missing = sorted(set(scope) - files.keys())
    branch = report.get("meta", {}).get("branch_coverage") is True
    totals = dict(statements=0, covered_statements=0, missing_statements=0,
                  branches=0, covered_branches=0, missing_branches=0)
    for path in scope:
        if path not in files:
            continue
        summary = files[path]["summary"]
        total, covered, missed = (_count(summary, k) for k in ("num_statements", "covered_lines", "missing_lines"))
        if covered + missed != total:
            raise ValueError(f"Inconsistent statement counts: {path}")
        totals["statements"] += total
        totals["covered_statements"] += covered
        totals["missing_statements"] += missed
        if branch:
            total_b, covered_b, missed_b = (_count(summary, k) for k in ("num_branches", "covered_branches", "missing_branches"))
            if covered_b + missed_b != total_b:
                raise ValueError(f"Inconsistent branch counts: {path}")
            totals["branches"] += total_b
            totals["covered_branches"] += covered_b
            totals["missing_branches"] += missed_b
    status = "COMPLETE"
    if not scope or not totals["statements"]:
        status = "EMPTY"
    elif missing or totals["missing_statements"]:
        status = "INCOMPLETE"
    elif not branch:
        status = "BRANCHES_NOT_MEASURED"
    elif totals["missing_branches"]:
        status = "INCOMPLETE"
    return {"status": status, "scope": sorted(scope), "unreported": missing,
            "branch_measured": branch, **totals}


def compare_snapshots(before, after):
    """Reject changed, added or removed inputs and HEAD/instrumentation changes."""
    if not before["hashes"]:
        raise ValueError("Baseline snapshot has no input hashes")
    for snapshot in (before, after):
        if not snapshot.get("head") or not snapshot.get("instrumentation"):
            raise ValueError("Snapshot lacks HEAD or instrumentation identity")
    changed = sorted(path for path in before["hashes"].keys() | after["hashes"].keys()
                     if before["hashes"].get(path) != after["hashes"].get(path))
    identity_changed = [key for key in ("head", "instrumentation") if before.get(key) != after.get(key)]
    return {"status": "STALE" if changed or identity_changed else "STABLE",
            "changed_paths": changed, "changed_identity": identity_changed}


def reconcile_nodeids(before, after, moves):
    """Normalize only complete file components, then compare node-ID multisets.

    Duplicate collection and non-bijective moves are errors, even if the total
    number of cases happens to match. Parametrized case IDs remain unchanged.
    """
    mapping = {_path(old): _path(new) for old, new in moves.items()}
    if len(mapping) != len(moves) or len(set(mapping.values())) != len(mapping):
        raise ValueError("Migration map must be one-to-one")
    def normalized(node, relocate):
        file, sep, case = node.partition("::")
        if not sep or not case:
            raise ValueError(f"Expected collected node ID: {node!r}")
        file = _path(file)
        return (mapping.get(file, file) if relocate else file) + sep + case

    old = Counter(normalized(node, True) for node in before)
    new = Counter(normalized(node, False) for node in after)
    duplicates = sorted(node for node, count in (old | new).items() if count > 1)
    removed, added = sorted((old - new).elements()), sorted((new - old).elements())
    return {"status": "MATCH" if not (duplicates or removed or added) else "MISMATCH",
            "removed": removed, "added": added, "duplicates": duplicates,
            "before_count": old.total(), "after_count": new.total()}
