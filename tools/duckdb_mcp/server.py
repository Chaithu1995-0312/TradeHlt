"""Read-only DuckDB MCP server over data/corpus.duckdb (stdio, stdlib + duckdb only).

Why this exists: the configured server (`uvx mcp-server-duckdb`) could not start — `uvx`
is not installed in this venv, so Claude sessions lost SQL access to the research views.
This replaces it with no new dependencies: `duckdb` is already in the venv.

Read-only twice over:
  1. the database file is opened with `read_only=True`;
  2. every SQL string passes `utils.duckdb_query._ReadOnlyConnection` (the repo's
     STORY-43.2 guard: write/admin keywords and Relation-API write methods are refused).

Protocol: MCP over stdio = newline-delimited JSON-RPC 2.0. Handles initialize, ping,
tools/list, tools/call; notifications get no reply. Nothing but JSON goes to stdout.

Run:  venv/Scripts/python.exe tools/duckdb_mcp/server.py --db-path data/corpus.duckdb
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO / "src"))

import duckdb  # noqa: E402

from utils.duckdb_query import WriteRefusedError, _ReadOnlyConnection  # noqa: E402

_SERVER_INFO = {"name": "tradelatest-duckdb", "version": "1.0.0"}
_DEFAULT_PROTOCOL = "2025-06-18"
_DEFAULT_MAX_ROWS = 200
_HARD_MAX_ROWS = 2000

_TOOLS = [
    {
        "name": "query",
        "description": (
            "Run one read-only SQL query against data/corpus.duckdb (DuckDB dialect). "
            "Writes, ATTACH, COPY, SET, PRAGMA etc. are refused. Returns at most max_rows rows "
            "as a tab-separated table, plus the total row count."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "A single SELECT / WITH / DESCRIBE query."},
                "max_rows": {"type": "integer", "description": f"Row cap (default {_DEFAULT_MAX_ROWS}, max {_HARD_MAX_ROWS})."},
            },
            "required": ["sql"],
        },
    },
    {
        "name": "list_views",
        "description": "List every table/view with its row count, or the error if its backing file is missing.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "describe",
        "description": "Column names and types of one table or view.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
]


class Corpus:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _con(self) -> _ReadOnlyConnection:
        # Fresh connection per call: a failed statement cannot leave an aborted
        # transaction behind for the next call.
        return _ReadOnlyConnection(duckdb.connect(self.db_path, read_only=True))

    def query(self, sql: str, max_rows: int) -> str:
        cap = max(1, min(int(max_rows), _HARD_MAX_ROWS))
        rel = self._con().sql(sql)
        if rel is None:
            return "(statement returned no result set)"
        cols = list(rel.columns)
        rows = rel.fetchmany(cap + 1)
        more = len(rows) > cap
        rows = rows[:cap]
        lines = ["\t".join(cols)] + ["\t".join("" if v is None else str(v) for v in r) for r in rows]
        tail = f"\n... truncated at {cap} rows" if more else f"\n({len(rows)} rows)"
        return "\n".join(lines) + tail

    def list_views(self) -> str:
        names = self._con().sql(
            "select table_name, table_type from information_schema.tables order by table_name"
        ).fetchall()
        out = []
        for name, kind in names:
            try:
                n = self._con().sql(f'select count(*) from "{name}"').fetchone()[0]
                out.append(f"{kind}\t{name}\t{n}")
            except Exception as e:  # noqa: BLE001 - a missing backing file is reported, not fatal
                out.append(f"{kind}\t{name}\tUNAVAILABLE: {str(e).splitlines()[0][:160]}")
        return "kind\tname\trows\n" + "\n".join(out)

    def describe(self, name: str) -> str:
        safe = name.replace('"', '""')
        rows = self._con().sql(f'describe "{safe}"').fetchall()
        return "column\ttype\n" + "\n".join(f"{r[0]}\t{r[1]}" for r in rows)


def _result(text: str, is_error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def handle(corpus: Corpus, msg: dict) -> dict | None:
    method = msg.get("method")
    if "id" not in msg:  # notification (e.g. notifications/initialized)
        return None
    rid = msg["id"]
    params = msg.get("params") or {}
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": params.get("protocolVersion", _DEFAULT_PROTOCOL),
            "capabilities": {"tools": {}},
            "serverInfo": _SERVER_INFO,
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": _TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "query":
                res = _result(corpus.query(args["sql"], args.get("max_rows", _DEFAULT_MAX_ROWS)))
            elif name == "list_views":
                res = _result(corpus.list_views())
            elif name == "describe":
                res = _result(corpus.describe(args["name"]))
            else:
                return {"jsonrpc": "2.0", "id": rid,
                        "error": {"code": -32602, "message": f"unknown tool {name!r}"}}
        except WriteRefusedError as e:
            res = _result(f"REFUSED (read-only): {e}", is_error=True)
        except Exception as e:  # noqa: BLE001 - SQL errors go back to the caller as tool errors
            res = _result(f"{type(e).__name__}: {e}", is_error=True)
        return {"jsonrpc": "2.0", "id": rid, "result": res}
    return {"jsonrpc": "2.0", "id": rid,
            "error": {"code": -32601, "message": f"method not found: {method}"}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db-path", default=str(_REPO / "data" / "corpus.duckdb"))
    args = ap.parse_args()
    db = Path(args.db_path)
    if not db.is_file():
        print(f"database not found: {db}", file=sys.stderr)
        return 2
    corpus = Corpus(str(db))
    out = sys.stdout.buffer
    for raw in sys.stdin.buffer:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line.decode("utf-8"))
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            reply = handle(corpus, msg)
        if reply is not None:
            out.write(json.dumps(reply, default=str).encode("utf-8") + b"\n")
            out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
