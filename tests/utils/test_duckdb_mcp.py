"""Executable read-only and stdio contracts for the local DuckDB MCP harness."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

duckdb = pytest.importorskip('duckdb')
SERVER = Path(__file__).resolve().parents[2] / 'tools/duckdb_mcp/server.py'
spec = importlib.util.spec_from_file_location('tested_duckdb_mcp', SERVER)
mcp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcp)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / 'fixture.duckdb'
    with duckdb.connect(str(path)) as con:
        con.execute('create table quotes(id integer, label varchar)')
        con.execute("insert into quotes values (1, 'gold'), (2, NULL), (3, 'silver')")
        con.execute('create table "odd""name" (value integer)')
        # This view can be catalogued even though its external backing file is gone.
        backing = tmp_path / 'backing.parquet'
        con.execute("copy (select 1 as x) to ? (format parquet)", [str(backing)])
        escaped = str(backing).replace("'", "''")
        con.execute(f"create or replace view unavailable as select * from read_parquet('{escaped}')")
    backing.unlink()
    return path


def call(corpus, tool_name, **arguments):
    return mcp.handle(corpus, {'jsonrpc': '2.0', 'id': 7, 'method': 'tools/call',
                              'params': {'name': tool_name, 'arguments': arguments}})


def test_real_database_query_preserves_values_and_caps_rows(database):
    corpus = mcp.Corpus(str(database))
    assert corpus.query('select * from quotes order by id', 100) == 'id\tlabel\n1\tgold\n2\t\n3\tsilver\n(3 rows)'
    assert corpus.query('select * from quotes order by id', 0) == 'id\tlabel\n1\tgold\n... truncated at 1 rows'
    output = corpus.query('select range as n from range(2001)', 99999)
    assert output.endswith('1999\n... truncated at 2000 rows')
    assert len(output.splitlines()) == 2002
    assert corpus.query('select * from quotes where false', 5) == 'id\tlabel\n(0 rows)'


def test_views_report_missing_backing_file_and_describe_quotes_identifier(database):
    corpus = mcp.Corpus(str(database))
    listing = corpus.list_views()
    assert 'BASE TABLE\tquotes\t3' in listing
    assert 'VIEW\tunavailable\tUNAVAILABLE:' in listing
    assert corpus.describe('quotes') == 'column\ttype\nid\tINTEGER\nlabel\tVARCHAR'
    assert corpus.describe('odd"name') == 'column\ttype\nvalue\tINTEGER'


@pytest.mark.parametrize('sql', [
    'delete from quotes', 'create table forbidden(x int)',
    "copy quotes to 'forbidden.parquet'", 'attach \'other.duckdb\' as other',
    'set threads=2', 'select 1; drop table quotes',
])
def test_tools_refuse_writes_and_keep_database_readable(database, sql):
    corpus = mcp.Corpus(str(database))
    reply = call(corpus, 'query', sql=sql)
    assert reply['result']['isError'] is True
    assert reply['result']['content'][0]['text'].startswith('REFUSED (read-only):')
    assert corpus.query('select count(*) as n from quotes', 1) == 'n\n3\n(1 rows)'


def test_protocol_routes_real_tools_and_reports_sql_errors(database):
    corpus = mcp.Corpus(str(database))
    for name, arguments, expected in [
        ('query', {'sql': 'select 42 as answer'}, 'answer\n42\n(1 rows)'),
        ('describe', {'name': 'quotes'}, 'column\ttype\nid\tINTEGER\nlabel\tVARCHAR'),
    ]:
        reply = call(corpus, name, **arguments)
        assert reply == {'jsonrpc': '2.0', 'id': 7, 'result': mcp._result(expected)}
    assert 'BASE TABLE\tquotes\t3' in call(corpus, 'list_views')['result']['content'][0]['text']
    bad = call(corpus, 'query', sql='select * from nonexistent')
    assert bad['result']['isError'] is True
    assert 'CatalogException:' in bad['result']['content'][0]['text']
    assert call(corpus, 'unknown')['error']['code'] == -32602


def test_initialization_notifications_ping_and_unknown_method():
    assert mcp.handle(None, {'method': 'notifications/initialized'}) is None
    init = mcp.handle(None, {'id': 1, 'method': 'initialize'})['result']
    assert init['protocolVersion'] == mcp._DEFAULT_PROTOCOL
    assert init['capabilities'] == {'tools': {}}
    assert init['serverInfo'] == mcp._SERVER_INFO
    assert mcp.handle(None, {'id': 2, 'method': 'initialize',
                            'params': {'protocolVersion': 'custom'}})['result']['protocolVersion'] == 'custom'
    assert mcp.handle(None, {'id': 3, 'method': 'ping'}) == {'jsonrpc': '2.0', 'id': 3, 'result': {}}
    tools = mcp.handle(None, {'id': 4, 'method': 'tools/list'})['result']['tools']
    assert {t['name'] for t in tools} == {'query', 'list_views', 'describe'}
    assert mcp.handle(None, {'id': 5, 'method': 'unknown'})['error']['code'] == -32601


def test_no_result_set_is_explicit(monkeypatch):
    class EmptyConnection:
        def sql(self, sql):
            return None
    corpus = mcp.Corpus('unused')
    monkeypatch.setattr(corpus, '_con', lambda: EmptyConnection())
    assert corpus.query('select 1', 1) == '(statement returned no result set)'


def test_stdio_recovers_from_invalid_json_and_suppresses_notifications(database):
    requests = [
        {'id': 1, 'method': 'initialize'},
        {'method': 'notifications/initialized'},
        {'id': 2, 'method': 'tools/call', 'params': {'name': 'query', 'arguments': {'sql': 'select 9 as n'}}},
        {'id': 3, 'method': 'ping'},
    ]
    payload = '\nnot-json\n' + '\n'.join(json.dumps(r) for r in requests) + '\n'
    child = subprocess.run([sys.executable, str(SERVER), '--db-path', str(database)],
                           input=payload, text=True, capture_output=True, timeout=30)
    assert child.returncode == 0, child.stderr
    replies = [json.loads(line) for line in child.stdout.splitlines()]
    assert len(replies) == 4
    assert replies[0]['error']['code'] == -32700
    assert [r['id'] for r in replies] == [None, 1, 2, 3]
    assert replies[2]['result'] == mcp._result('n\n9\n(1 rows)')
    assert child.stderr == ''


def test_stdio_missing_database_fails_without_stdout(tmp_path):
    child = subprocess.run([sys.executable, str(SERVER), '--db-path', str(tmp_path/'absent.duckdb')],
                           input='', text=True, capture_output=True, timeout=30)
    assert child.returncode == 2
    assert child.stdout == ''
    assert 'database not found:' in child.stderr
