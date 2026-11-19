"""Adversarial evidence checks: false-green, lost tests and stale-input cases."""
import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / ".github" / "coverage" / "validation.py"
_SPEC = importlib.util.spec_from_file_location("coverage_validation", _PATH)
checks = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(checks)


def report(*, statements=2, covered=2, missed=0, branches=2, covered_b=2, missed_b=0, measured=True):
    return {"meta": {"branch_coverage": measured}, "files": {"src/example.py": {"summary": {
        "num_statements": statements, "covered_lines": covered, "missing_lines": missed,
        "num_branches": branches, "covered_branches": covered_b, "missing_branches": missed_b,
    }}}}


def junit(tmp_path, body, root="testsuite"):
    path = tmp_path / "junit.xml"
    path.write_text(f"<{root}>{body}</{root}>", encoding="utf-8")
    return path


def test_junit_mixed_results_preserve_setup_error_and_skip_reasons(tmp_path):
    data = checks.junit_outcomes(junit(tmp_path, '<testcase name="pass"/><testcase name="bad"><failure message="wrong">trace</failure></testcase><testcase classname="collect" name="setup"><error message="import"/></testcase><testcase name="environment"><skipped message="missing terminal"/></testcase>', root="testsuites"))
    assert {k: data[k] for k in ("total", "passed", "failed", "errors", "skipped", "status")} == {
        "total": 4, "passed": 1, "failed": 1, "errors": 1, "skipped": 1, "status": "FAILED"}
    assert data["issues"][0]["detail"] == "trace"
    assert data["issues"][1]["class"] == "collect"
    assert data["issues"][2]["message"] == "missing terminal"


@pytest.mark.parametrize("body,status", [('', 'EMPTY'), ('<testcase/>', 'PASSED'),
    ('<testcase><skipped/></testcase>', 'INCOMPLETE'), ('<testcase><error/></testcase>', 'FAILED')])
def test_junit_does_not_call_an_empty_or_skipped_run_passed(tmp_path, body, status):
    assert checks.junit_outcomes(junit(tmp_path, body))["status"] == status


@pytest.mark.parametrize("body,root", [('', 'html'), ('<testcase><failure/><skipped/></testcase>', 'testsuite')])
def test_junit_rejects_non_junit_and_contradictory_results(tmp_path, body, root):
    with pytest.raises(ValueError):
        checks.junit_outcomes(junit(tmp_path, body, root))


def test_complete_means_exact_statement_and_branch_counts():
    result = checks.coverage_result(report(), ["src/example.py"])
    assert result["status"] == "COMPLETE"
    assert result["missing_statements"] == result["missing_branches"] == 0


def test_rounded_100_percent_cannot_hide_a_missing_statement():
    data = report(statements=100000, covered=99999, missed=1)
    data["files"]["src/example.py"]["summary"]["percent_covered_display"] = "100"
    assert checks.coverage_result(data, ["src/example.py"])["status"] == "INCOMPLETE"


def test_unexecuted_file_remains_in_declared_denominator():
    result = checks.coverage_result(report(), ["src/example.py", "src/never_imported.py"])
    assert result["status"] == "INCOMPLETE"
    assert result["unreported"] == ["src/never_imported.py"]


@pytest.mark.parametrize("options,status", [({'measured': False}, 'BRANCHES_NOT_MEASURED'),
    ({'covered_b': 1, 'missed_b': 1}, 'INCOMPLETE'),
    ({'branches': 0, 'covered_b': 0}, 'COMPLETE'),
    ({'statements': 0, 'covered': 0}, 'EMPTY')])
def test_branch_measurement_is_required_but_branch_free_code_is_valid(options, status):
    assert checks.coverage_result(report(**options), ["src/example.py"])["status"] == status


def test_empty_inventory_is_not_a_coverage_success():
    assert checks.coverage_result(report(), [])["status"] == "EMPTY"


@pytest.mark.parametrize("data,paths", [
    (report(), ['src/example.py', 'src/example.py']),
    (report(), ['/tmp/example.py']), (report(), ['../secret.py']), (report(), ['C:/example.py']),
    (report(), ['']), (report(covered=3), ['src/example.py']),
    (report(covered_b=3), ['src/example.py']),
    (report(statements=True), ['src/example.py']), (report(missed=-1), ['src/example.py'])])
def test_invalid_inventory_or_forged_coverage_counts_are_refused(data, paths):
    with pytest.raises(ValueError):
        checks.coverage_result(data, paths)


def test_path_normalization_detects_report_collisions():
    data = report()
    data['files']['src\\example.py'] = data['files']['src/example.py']
    with pytest.raises(ValueError, match='collide'):
        checks.coverage_result(data, ['src/example.py'])


def test_windows_paths_match_a_posix_inventory():
    assert checks.coverage_result(report(), ['src\\example.py'])["status"] == 'COMPLETE'


def test_coverage_without_branch_metadata_cannot_claim_complete():
    data = report()
    del data['meta']
    assert checks.coverage_result(data, ['src/example.py'])["status"] == 'BRANCHES_NOT_MEASURED'


def test_snapshot_drift_includes_additions_deletions_and_head_changes():
    before = {'head':'one', 'instrumentation':'branch', 'hashes':{'src/a.py':'a', 'src/b.py':'b'}}
    assert checks.compare_snapshots(before, before)["status"] == 'STABLE'
    after = {'head':'two', 'instrumentation':'line', 'hashes':{'src/a.py':'changed', 'src/c.py':'new'}}
    assert checks.compare_snapshots(before, after) == {
        'status':'STALE', 'changed_paths':['src/a.py','src/b.py','src/c.py'],
        'changed_identity':['head','instrumentation']}


@pytest.mark.parametrize('before,after', [
    ({'head':'a','instrumentation':'branch','hashes':{}}, {'head':'a','instrumentation':'branch','hashes':{}}),
    ({'head':'a','hashes':{'src/a.py':'a'}}, {'head':'a','hashes':{'src/a.py':'a'}}),
    ({'head':'a','instrumentation':'branch','hashes':{'src/a.py':'a'}}, {'instrumentation':'branch','hashes':{'src/a.py':'a'}}),
])
def test_missing_snapshot_provenance_cannot_be_called_stable(before, after):
    with pytest.raises(ValueError):
        checks.compare_snapshots(before, after)


def test_relocation_preserves_parametrized_identity_without_prefix_overreach():
    before = ['tests/test_a.py::test_x[LONG-SHORT]', 'tests/test_ab.py::test_y']
    after = ['tests/config_layer/test_a.py::test_x[LONG-SHORT]', 'tests/test_ab.py::test_y']
    assert checks.reconcile_nodeids(before, after, {'tests/test_a.py':'tests/config_layer/test_a.py'})['status'] == 'MATCH'


def test_equal_collection_totals_cannot_hide_a_lost_case():
    result = checks.reconcile_nodeids(['tests/a.py::test_a'], ['tests/a.py::test_b'], {})
    assert result['status'] == 'MISMATCH'
    assert result['removed'] == ['tests/a.py::test_a'] and result['added'] == ['tests/a.py::test_b']
    assert result['before_count'] == result['after_count'] == 1


def test_duplicate_collection_fails_even_when_both_sides_match():
    duplicate = ['tests/a.py::test_a'] * 2
    result = checks.reconcile_nodeids(duplicate, duplicate, {})
    assert result['status'] == 'MISMATCH' and result['duplicates'] == ['tests/a.py::test_a']


@pytest.mark.parametrize('mapping', [
    {'tests/a.py':'tests/z.py', 'tests/b.py':'tests/z.py'},
    {'tests/a.py':'tests/z.py', 'tests\\a.py':'tests/b.py'},
    {'tests/a.py::test_x':'tests/z.py'}])
def test_non_bijective_and_case_grain_migration_maps_are_refused(mapping):
    with pytest.raises(ValueError):
        checks.reconcile_nodeids([], [], mapping)


@pytest.mark.parametrize('node', ['tests/a.py', 'tests/a.py::'])
def test_uncollected_or_incomplete_node_ids_are_refused(node):
    with pytest.raises(ValueError):
        checks.reconcile_nodeids([node], [], {})
