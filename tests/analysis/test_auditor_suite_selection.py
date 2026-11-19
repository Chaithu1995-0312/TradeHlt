"""Audit collection must select exact declared files and fail before broad fallback."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location('audit_workbook_selector',
    Path(__file__).resolve().parents[2]/'scripts/analysis/test_functionality_excel.py')
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


@pytest.fixture
def suite(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, 'REPO', tmp_path)
    for folder, name in [('features','test_K_example.py'), ('engines','test_L_example.py')]:
        path = tmp_path/'tests'/folder/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('def test_example(): pass\n', encoding='utf-8')
    return gen.Suite('Fixture', tmp_path/'unused', tmp_path/'out.xlsx', 'Intent', 'Pointer',
        ('tests/features/test_K_example.py','tests/engines/test_L_example.py'))


def test_explicit_membership_spans_domains_without_selecting_neighbors(suite):
    assert [p.relative_to(gen.REPO).as_posix() for p in gen.suite_test_files(suite)] == list(suite.modules)


@pytest.mark.parametrize('kind', ['empty','missing','duplicate'])
def test_invalid_scope_fails_before_starting_pytest(suite, monkeypatch, kind):
    if kind == 'empty':
        suite = suite._replace(modules=())
    elif kind == 'missing':
        suite = suite._replace(modules=('tests/missing.py',))
    else:
        suite = suite._replace(modules=(suite.modules[0],)*2)
    def forbidden(*args, **kwargs):
        pytest.fail('An invalid selection must never start a pytest child')
    monkeypatch.setattr(gen.subprocess, 'run', forbidden)
    with pytest.raises(gen.CollectFailed, match='empty, duplicate or missing'):
        gen.collect_nodeids(suite)


def test_unmigrated_directory_discovery_is_retained(suite):
    directory = gen.REPO/'tests/features'
    assert gen.suite_test_files(suite._replace(directory=directory, modules=())) == tuple(directory.glob('test_*.py'))


def test_collector_routes_exact_paths_and_filters_foreign_nodeids(suite, monkeypatch):
    wanted = suite.modules[0]+'::test_example[with-parameter]'
    absolute = (gen.REPO/suite.modules[1]).as_posix()+'::test_example'
    def collect(command, **kwargs):
        assert command[-2:] == list(suite.modules)
        assert kwargs['cwd'] == gen.REPO
        return SimpleNamespace(returncode=0, stderr='', stdout='\n'.join([
            '2 tests collected', wanted, absolute, 'tests/unrelated.py::test_example', 'tests/features/test_K_example.py.other::test_example']))
    monkeypatch.setattr(gen.subprocess, 'run', collect)
    assert gen.collect_nodeids(suite) == [wanted, suite.modules[1]+'::test_example']


@pytest.mark.parametrize('output', ['', 'duplicate', 'nonzero', 'timeout', 'launch'])
def test_collector_does_not_turn_incomplete_collection_into_success(suite, monkeypatch, output):
    def collect(*args, **kwargs):
        if output == 'timeout':
            raise gen.subprocess.TimeoutExpired('pytest',120)
        if output == 'launch':
            raise OSError('cannot start')
        node = suite.modules[0]+'::test_example'
        return SimpleNamespace(returncode=2 if output=='nonzero' else 0,
            stderr='collection failure', stdout=node+'\n'+node if output=='duplicate' else '')
    monkeypatch.setattr(gen.subprocess, 'run', collect)
    with pytest.raises(gen.CollectFailed):
        gen.collect_nodeids(suite)
