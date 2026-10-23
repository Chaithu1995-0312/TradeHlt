
============================== PACKET C-0109#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0109#1/2 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
  [charts.chart_api] (authority: src/charts/chart_api.py module docstring; CLAUDE.md 6.5)
  - Read-only payload builder for the dashboard Trade Chart tab; pure orchestration of already-governed libraries; descriptive/UI only - no economic claim, no G001.
  - Every failure mode fails CLOSED and VISIBLY (missing run, unbound corpus, ...) - the F-079/F-083/F-085 silent-gap class must not recur.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneServer.start -> create_handler -> _json_bytes -> chart_payload -> _resolve_run -> _corpus_path -> _integrity_cached -> _cache_key
- Called from: charts.chart_api:_load_base_cached, control_plane.dashboard_api:TradingDashboardAPI.equity_curve_payload, control_plane.dashboard_api:TradingDashboardAPI.executive_payload, control_plane.dashboard_api:TradingDashboardAPI.trades_payload
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:create_handler  (src/control_plane/server.py:1589-2239)  [WINDOW 1589-1938 of a 651-line function: names defined above line 1589 are out of view - list them under Need to see, do not guess]
 1589| def create_handler(api: ControlPlaneAPI, dash_api: TradingDashboardAPI, report_api: RunReportAPI | None = None, context_api: ContextReportAPI | None = None, knowledge_api: KnowledgeAPI | None = None):
 1590|     import logging as _logging
 1591| 
 1592|     _req_log_path  = REPO_ROOT / "logs" / "control_plane" / "requests.log"
 1593|     _poll_log_path = REPO_ROOT / "logs" / "control_plane" / "polling.log"
 1594|     for _p in (_req_log_path, _poll_log_path):
 1595|         _p.parent.mkdir(parents=True, exist_ok=True)
 1596|     _req_logger  = _logging.getLogger("crt.requests")
 1597|     _poll_logger = _logging.getLogger("crt.polling")
 1598|     for _lg, _lpath in ((_req_logger, _req_log_path), (_poll_logger, _poll_log_path)):
 1599|         if not _lg.handlers:
 1600|             _fh = _logging.FileHandler(str(_lpath), encoding="utf-8")
 1601|             _fh.setFormatter(_logging.Formatter("%(asctime)s %(message)s", datefmt="%Y-%m-%dT%H:%M:%S"))
 1602|             _lg.addHandler(_fh)
 1603|             _lg.setLevel(_logging.INFO)
 1604|             _lg.propagate = False
 1605| 
 1606|     class Handler(BaseHTTPRequestHandler):
 1607|         server_version = "CRTControlPlane/1.0"
 1608| 
 1609|         def _send_json(self, code: int, payload: dict[str, Any]) -> None:
 1610|             _req_logger.info("  RESP %d %s", int(code), json.dumps(payload)[:300])
 1611|             body = _json_bytes(payload)
 1612|             self.send_response(code)
 1613|             self.send_header("Content-Type", "application/json; charset=utf-8")
 1614|             self.send_header("Content-Length", str(len(body)))
 1615|             self.send_header("Access-Control-Allow-Origin", "*")
 1616|             self.end_headers()
 1617|             self.wfile.write(body)
 1618| 
 1619|         def _send_html(self, code: int, html: str) -> None:
 1620|             body = html.encode("utf-8")
 1621|             self.send_response(code)
 1622|             self.send_header("Content-Type", "text/html; charset=utf-8")
 1623|             self.send_header("Content-Length", str(len(body)))
 1624|             self.end_headers()
 1625|             self.wfile.write(body)
 1626| 
 1627|         def _send_bytes(
 1628|             self,
 1629|             code: int,
 1630|             data: bytes,
 1631|             content_type: str,
 1632|             filename: str | None = None,
 1633|         ) -> None:
 1634|             self.send_response(code)
 1635|             self.send_header("Content-Type", content_type)
 1636|             self.send_header("Content-Length", str(len(data)))
 1637|             if filename:
 1638|                 self.send_header(
 1639|                     "Content-Disposition",
 1640|                     f'attachment; filename="{filename}"',
 1641|                 )
 1642|             self.end_headers()
 1643|             self.wfile.write(data)
 1644| 
 1645|         def _read_json_body(self) -> dict[str, Any]:
 1646|             content_length = int(self.headers.get("Content-Length", "0"))
 1647|             if content_length <= 0:
 1648|                 return {}
 1649|             payload = self.rfile.read(content_length).decode("utf-8")
 1650|             if not payload:
 1651|                 return {}
 1652|             loaded = json.loads(payload)
 1653|             _req_logger.info("  BODY %s", payload[:600])
 1654|             if isinstance(loaded, dict):
 1655|                 return loaded
 1656|             raise ValueError("Expected JSON object body.")
 1657| 
 1658|         def do_GET(self) -> None:
 1659|             parsed = urllib.parse.urlparse(self.path)
 1660|             path = parsed.path
 1661|             query = urllib.parse.parse_qs(parsed.query)
 1662|             try:
 1663|                 # ── Trading Dashboard routes (/dashboard and /api/*) ──────────
 1664|                 if path == "/dashboard":
 1665|                     self._send_html(HTTPStatus.OK, api.trading_dashboard_html())
 1666|                     return
 1667|                 if path == "/api/model_versions":
 1668|                     self._send_json(HTTPStatus.OK, dash_api.model_versions_payload())
 1669|                     return
 1670|                 if path == "/api/status":
 1671|                     _inst = query.get("instrument", ["EURUSD"])[0]
 1672|                     self._send_json(HTTPStatus.OK, dash_api.status_payload(_inst))
 1673|                     return
 1674|                 if path == "/api/models":
 1675|                     self._send_json(HTTPStatus.OK, dash_api.models_payload())
 1676|                     return
 1677|                 if path == "/api/zone_gate_models":
 1678|                     self._send_json(HTTPStatus.OK, dash_api.zone_gate_models_payload())
 1679|                     return
 1680|                 if path == "/api/rr_models":
 1681|                     self._send_json(HTTPStatus.OK, dash_api.rr_models_payload())
 1682|                     return
 1683|                 if path == "/api/tradenet_models":
 1684|                     self._send_json(HTTPStatus.OK, dash_api.tradenet_models_payload())
 1685|                     return
 1686|                 if path == "/api/instruments":
 1687|                     self._send_json(HTTPStatus.OK, dash_api.instruments_payload())
 1688|                     return
 1689|                 if path == "/api/opportunities":
 1690|                     try:
 1691|                         page     = int(query.get("page",     ["1"])[0])
 1692|                         per_page = int(query.get("per_page", ["20"])[0])
 1693|                         per_page = min(max(per_page, 1), 500)
 1694|                     except (ValueError, IndexError):
 1695|                         page, per_page = 1, 20
 1696|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1697|                     direction  = query.get("direction",  [""])[0]
 1698|                     outcome    = query.get("outcome",    [""])[0]
 1699|                     self._send_json(HTTPStatus.OK, dash_api.opportunities_payload(
 1700|                         instrument, page, per_page, direction, outcome))
 1701|                     return
 1702|                 if path == "/api/opportunity_stats":
 1703|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1704|                     self._send_json(HTTPStatus.OK, dash_api.opportunity_stats_payload(instrument))
 1705|                     return
 1706|                 if path == "/api/scan_jobs":
 1707|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1708|                     self._send_json(HTTPStatus.OK, dash_api.scan_jobs_payload(instrument))
 1709|                     return
 1710|                 if path == "/api/opportunity_analytics":
 1711|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1712|                     self._send_json(HTTPStatus.OK, dash_api.opportunity_analytics_payload(instrument))
 1713|                     return
 1714|                 if path == "/api/trades":
 1715|                     try:
 1716|                         page     = int(query.get("page",     ["1"])[0])
 1717|                         per_page = int(query.get("per_page", ["50"])[0])
 1718|                         per_page = min(max(per_page, 1), 200)
 1719|                     except (ValueError, IndexError):
 1720|                         page, per_page = 1, 50
 1721|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1722|                     run_id     = query.get("run_id", [""])[0] or None
 1723|                     self._send_json(HTTPStatus.OK, dash_api.trades_payload(
 1724|                         instrument, page, per_page, run_id))
 1725|                     return
 1726|                 if path == "/api/equity_curve":
 1727|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1728|                     run_id     = query.get("run_id", [""])[0] or None
 1729|                     self._send_json(HTTPStatus.OK, dash_api.equity_curve_payload(instrument, run_id))
 1730|                     return
 1731|                 if path == "/api/runs":
 1732|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1733|                     self._send_json(HTTPStatus.OK, dash_api.runs_payload(instrument))
 1734|                     return
 1735|                 if path == "/api/executive":
 1736|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1737|                     run_id     = query.get("run_id", [""])[0] or None
 1738|                     self._send_json(HTTPStatus.OK, dash_api.executive_payload(instrument, run_id))
 1739|                     return
 1740|                 if path == "/api/backtest_history":
 1741|                     self._send_json(HTTPStatus.OK, dash_api.backtest_history_payload())
 1742|                     return
 1743|                 if path == "/api/chart_series":
 1744|                     instrument = query.get("instrument", ["EURUSD"])[0]
 1745|                     run_id     = query.get("run_id", [""])[0] or None
 1746|                     timeframe  = query.get("timeframe", ["M15"])[0]
 1747|                     from_ts    = query.get("from", [""])[0] or None
 1748|                     to_ts      = query.get("to", [""])[0] or None
 1749|                     try:
 1750|                         limit = int(query.get("limit", ["1500"])[0])
 1751|                     except (ValueError, IndexError):
 1752|                         limit = 1500
 1753|                     self._send_json(HTTPStatus.OK, chart_payload(
 1754|                         instrument, run_id, timeframe, limit, from_ts, to_ts))
 1755|                     return
 1756|                 # ── Live Run Trace (read-only; ui_kits/run_trace) ─────────────
 1757|                 if path.startswith("/api/run_trace/"):
 1758|                     from control_plane import run_trace_api as _rt
 1759|                     _rid = query.get("run_id", [""])[0]
 1760|                     if path == "/api/run_trace/runs":
 1761|                         self._send_json(HTTPStatus.OK, _rt.list_runs())
 1762|                         return
 1763|                     if path == "/api/run_trace/meta":
 1764|                         self._send_json(HTTPStatus.OK, _rt.run_meta(_rid))  # KeyError -> 404 below
 1765|                         return
 1766|                     if path == "/api/run_trace/bars":
 1767|                         try:
 1768|                             _off = int(query.get("offset", ["0"])[0])
 1769|                             _lim = int(query.get("limit", ["1000"])[0])
 1770|                         except ValueError:
 1771|                             _off, _lim = 0, 1000
 1772|                         _cur = query.get("cursor", ["auto"])[0]
 1773|                         self._send_json(HTTPStatus.OK, _rt.bars(_rid, _off, _lim, cursor=_cur))
 1774|                         return
 1775|                 # ── Agent panel endpoints (read-only JSONL tails) ─────────────
 1776|                 if path == "/api/agent/findings":
 1777|                     try:
 1778|                         limit = int(query.get("limit", ["20"])[0])
 1779|                     except (ValueError, IndexError):
 1780|                         limit = 20
 1781|                     limit = min(max(limit, 1), 200)
 1782|                     self._send_json(HTTPStatus.OK, {
 1783|                         "findings": _tail_jsonl_lines(REPO_ROOT / "logs" / "agent_findings.jsonl", limit),
 1784|                     })
 1785|                     return
 1786|                 if path == "/api/agent/audit":
 1787|                     try:
 1788|                         limit = int(query.get("limit", ["20"])[0])
 1789|                     except (ValueError, IndexError):
 1790|                         limit = 20
 1791|                     limit = min(max(limit, 1), 500)
 1792|                     self._send_json(HTTPStatus.OK, {
 1793|                         "audit": _tail_jsonl_lines(REPO_ROOT / "logs" / "agent_audit.jsonl", limit),
 1794|                     })
 1795|                     return
 1796|                 if path == "/api/agent/llm_requests":
 1797|                     try:
 1798|                         limit = int(query.get("limit", ["20"])[0])
 1799|                     except (ValueError, IndexError):
 1800|                         limit = 20
 1801|                     limit = min(max(limit, 1), 200)
 1802|                     self._send_json(HTTPStatus.OK, {
 1803|                         "requests": _tail_jsonl_lines(REPO_ROOT / "logs" / "agent_llm_requests.jsonl", limit),
 1804|                     })
 1805|                     return
 1806|                 # ── Catalog endpoint — populates window.CATALOG in React UI ──
 1807|                 if path == "/catalog":
 1808|                     _data_dir    = REPO_ROOT / "data"
 1809|                     _cfg_dir     = REPO_ROOT / "configs" / "production"
 1810|                     data_csv     = sorted(
 1811|                         p.relative_to(REPO_ROOT).as_posix()
 1812|                         for p in _data_dir.glob("*.csv") if p.is_file()
 1813|                     ) if _data_dir.is_dir() else []
 1814|                     data_all     = sorted(
 1815|                         p.relative_to(REPO_ROOT).as_posix()
 1816|                         for p in _data_dir.glob("**/*") if p.is_file()
 1817|                     ) if _data_dir.is_dir() else []
 1818|                     prod_configs = sorted(
 1819|                         p.relative_to(REPO_ROOT).as_posix()
 1820|                         for p in _cfg_dir.glob("*.json")
 1821|                         if p.is_file() and "_archived_" not in p.name
 1822|                     ) if _cfg_dir.is_dir() else []
 1823|                     prod_versions = [Path(c).stem for c in prod_configs]
 1824|                     instruments   = dash_api.instruments_payload()["instruments"]
 1825|                     self._send_json(HTTPStatus.OK, {
 1826|                         "data_csv":      data_csv,
 1827|                         "data_all":      data_all,
 1828|                         "instruments":   instruments,
 1829|                         "prod_configs":  prod_configs,
 1830|                         "prod_versions": prod_versions,
 1831|                     })
 1832|                     return
 1833|                 # ── ui_kits/ static file serving (React UI kits) ─────────────
 1834| 
 1835|                 if path == "/api/knowledge/search":
 1836|                     q = query.get("q", [""])[0]
 1837|                     top_k = int(query.get("top_k", ["10"])[0] or 10)
 1838|                     truth_class = query.get("truth_class", [None])[0] or None
 1839|                     include_historical = query.get("include_historical", ["1"])[0] not in ("0", "false", "False")
 1840|                     explain = query.get("explain", ["0"])[0] in ("1", "true", "True")
 1841|                     if knowledge_api is None:
 1842|                         self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"ok": False, "error": "KnowledgeAPI not initialised"})
 1843|                         return
 1844|                     self._send_json(HTTPStatus.OK, knowledge_api.search_payload(
 1845|                         q, top_k=top_k, truth_class=truth_class,
 1846|                         include_historical=include_historical, explain=explain,
 1847|                     ))
 1848|                     return
 1849|                 if path == "/api/knowledge/status":
 1850|                     if knowledge_api is None:
 1851|                         self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"ok": False, "error": "KnowledgeAPI not initialised"})
 1852|                         return
 1853|                     self._send_json(HTTPStatus.OK, knowledge_api.status_payload())
 1854|                     return
 1855|                 if path.startswith("/ui_kits/"):
 1856|                     _MIME = {
 1857|                         ".html": "text/html; charset=utf-8",
 1858|                         ".js":   "application/javascript; charset=utf-8",
 1859|                         ".jsx":  "application/javascript; charset=utf-8",
 1860|                         ".css":  "text/css; charset=utf-8",
 1861|                         ".json": "application/json; charset=utf-8",
 1862|                         ".png":  "image/png",
 1863|                         ".jpg":  "image/jpeg",
 1864|                         ".svg":  "image/svg+xml",
 1865|                         ".md":   "text/plain; charset=utf-8",
 1866|                     }
 1867|                     _fp = REPO_ROOT / path.lstrip("/")
 1868|                     # Directory without trailing slash → redirect, so the page's
 1869|                     # relative <script src> resolve inside the directory.
 1870|                     if _fp.is_dir() and not path.endswith("/"):
 1871|                         self.send_response(HTTPStatus.FOUND)
 1872|                         self.send_header(
 1873|                             "Location", path + "/" + ("?" + parsed.query if parsed.query else "")
 1874|                         )
 1875|                         self.send_header("Content-Length", "0")
 1876|                         self.send_header("Access-Control-Allow-Origin", "*")
 1877|                         self.end_headers()
 1878|                         return
 1879|                     # Trailing slash or directory → serve index.html
 1880|                     if _fp.is_dir():
 1881|                         _fp = _fp / "index.html"
 1882|                     if not _fp.exists() or not _fp.is_file():
 1883|                         self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Not found: {path}"})
 1884|                         return
 1885|                     _ct   = _MIME.get(_fp.suffix.lower(), "application/octet-stream")
 1886|                     _body = _fp.read_bytes()
 1887|                     self.send_response(HTTPStatus.OK)
 1888|                     self.send_header("Content-Type", _ct)
 1889|                     self.send_header("Content-Length", str(len(_body)))
 1890|                     self.send_header("Access-Control-Allow-Origin", "*")
 1891|                     if _fp.suffix.lower() in (".js", ".jsx"):
 1892|                         self.send_header("Cache-Control", "no-store")
 1893|                     self.end_headers()
 1894|                     self.wfile.write(_body)
 1895|                     return
 1896|                 # ── Existing Control Plane routes ─────────────────────────────
 1897|                 if path == "/":
 1898|                     self.send_response(HTTPStatus.FOUND)
 1899|                     self.send_header("Location", "/ui_kits/control_plane/")
 1900|                     self.send_header("Content-Length", "0")
 1901|                     self.send_header("Access-Control-Allow-Origin", "*")
 1902|                     self.end_headers()
 1903|                     return
 1904|                 if path == "/commands":
 1905|                     self._send_json(HTTPStatus.OK, api.commands_payload())
 1906|                     return
 1907|                 if path == "/files":
 1908|                     glob_pattern = query.get("glob", [""])[0]
 1909|                     self._send_json(HTTPStatus.OK, api.files_payload(glob_pattern))
 1910|                     return
 1911|                 if path == "/runs":
 1912|                     self._send_json(HTTPStatus.OK, api.runs_payload(query.get("q", [""])[0]))
 1913|                     return
 1914|                 if path.startswith("/runs/") and path.endswith("/report/excel"):
 1915|                     run_id   = path.split("/")[2]
 1916|                     run_snap = api.run_payload(run_id)["run"]
 1917|                     logs     = api.logs_payload(run_id)["logs"]
 1918|                     arts     = api.artifacts_payload(run_id)["artifacts"]
 1919|                     if report_api is None:
 1920|                         self._send_json(HTTPStatus.SERVICE_UNAVAILABLE,
 1921|                                         {"error": "RunReportAPI not initialised"})
 1922|                         return
 1923|                     xlsx  = report_api.excel_bytes(run_snap, logs, arts)
 1924|                     fname = f"run_{run_id[:8]}_report.xlsx"
 1925|                     self._send_bytes(
 1926|                         HTTPStatus.OK, xlsx,
 1927|                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
 1928|                         filename=fname,
 1929|                     )
 1930|                     return
 1931|                 if path.startswith("/runs/") and path.endswith("/logs"):
 1932|                     run_id = path.split("/")[2]
 1933|                     self._send_json(HTTPStatus.OK, api.logs_payload(run_id))
 1934|                     return
 1935|                 if path.startswith("/runs/") and path.endswith("/artifacts"):
 1936|                     run_id = path.split("/")[2]
 1937|                     self._send_json(HTTPStatus.OK, api.artifacts_payload(run_id))
 1938|                     return
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.run_trace_api:list_runs  src/control_plane/run_trace_api.py:49  `def list_runs(root: Optional[Path] = None) -> dict:`  - Every run with a manifest, newest first, without the (large) config block.
- control_plane.run_trace_api:run_meta  src/control_plane/run_trace_api.py:76  `def run_meta(run_id: str, root: Optional[Path] = None) -> dict:`
- control_plane.run_trace_api:bars  src/control_plane/run_trace_api.py:113  `def bars(run_id: str, offset: int = 0, limit: int = 1000, root: Optional[Path] = None,`  - `cursor`: "byte" (JSONL tail), "row" (Parquet row index), or "auto" (row when the run is
- control_plane.server:_tail_jsonl_lines  src/control_plane/server.py:67  `def _tail_jsonl_lines(path: Path, limit: int) -> list[dict]:`  - Read the last ``limit`` valid JSON lines from a JSONL file.
- control_plane.dot_graph_context:resolve_flow_for_command  src/control_plane/dot_graph_context.py:199  `def resolve_flow_for_command(command_id: str, repo_root: Path,`  - Map a Workflow-DAG node (a command id) to its flow manifest.
- control_plane.dot_graph_context:build_flow_code_context  src/control_plane/dot_graph_context.py:255  `def build_flow_code_context(flow_manifest: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:`  - Synthesize a `code_context` (same shape as `extract_code_context`) from a flow's member modules,
- control_plane.dot_graph_context:extract_graph_context  src/control_plane/dot_graph_context.py:128  `def extract_graph_context(code_context: list[dict[str, Any]], repo_root: Path) -> dict[str, Any]:`  - Architectural graph context for the executed code.
- control_plane.server:_resolve_context_provider  src/control_plane/server.py:30  `def _resolve_context_provider() -> str:`  - CONTEXT_REPORT_PROVIDER overrides when set. Otherwise context_report.provider.
- control_plane.server:_make_llm_caller  src/control_plane/server.py:49  `def _make_llm_caller(provider: str):`  - Free BitNet-local → Groq caller for the local/groq providers; None otherwise.
- control_plane.dot_graph_context:list_flows  src/control_plane/dot_graph_context.py:274  `def list_flows(repo_root: Path) -> list[dict[str, Any]]:`  - All flows (manifest subset) for the explorer list. Modules stay start→end ordered.
- control_plane.dot_graph_context:get_flow  src/control_plane/dot_graph_context.py:282  `def get_flow(flow_name: str, repo_root: Path) -> dict[str, Any] | None:`
- control_plane.dot_graph_context:build_module_code_context  src/control_plane/dot_graph_context.py:289  `def build_module_code_context(module: str, repo_root: Path) -> list[dict[str, Any]]:`  - code_context (extract_code_context shape) for ONE module's top-level symbols.
TRIVIAL (omitted, <= 4 lines): _json_bytes, _corpus_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.runs_payload[2], ?.status_payload[2], charts.chart_series.ChartSeries

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET C-0109#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0109#2/2 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
  [charts.chart_api] (authority: src/charts/chart_api.py module docstring; CLAUDE.md 6.5)
  - Read-only payload builder for the dashboard Trade Chart tab; pure orchestration of already-governed libraries; descriptive/UI only - no economic claim, no G001.
  - Every failure mode fails CLOSED and VISIBLY (missing run, unbound corpus, ...) - the F-079/F-083/F-085 silent-gap class must not recur.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ControlPlaneServer.start -> create_handler -> _json_bytes -> chart_payload -> _resolve_run -> _corpus_path -> _integrity_cached -> _cache_key
- Called from: charts.chart_api:_load_base_cached, control_plane.dashboard_api:TradingDashboardAPI.equity_curve_payload, control_plane.dashboard_api:TradingDashboardAPI.executive_payload, control_plane.dashboard_api:TradingDashboardAPI.trades_payload
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:create_handler  (src/control_plane/server.py:1589-2239)  [WINDOW 1909-2239 of a 651-line function: names defined above line 1909 are out of view - list them under Need to see, do not guess]
 1589| def create_handler(api: ControlPlaneAPI, dash_api: TradingDashboardAPI, report_api: RunReportAPI | None = None, context_api: ContextReportAPI | None = None, knowledge_api: KnowledgeAPI | None = None):
 1590|     import logging as _logging
 1591| 
 1592|     _req_log_path  = REPO_ROOT / "logs" / "control_plane" / "requests.log"
 1593|     _poll_log_path = REPO_ROOT / "logs" / "control_plane" / "polling.log"
 1594|     for _p in (_req_log_path, _poll_log_path):
 1595|         _p.parent.mkdir(parents=True, exist_ok=True)
  ...
 1909|                     self._send_json(HTTPStatus.OK, api.files_payload(glob_pattern))
 1910|                     return
 1911|                 if path == "/runs":
 1912|                     self._send_json(HTTPStatus.OK, api.runs_payload(query.get("q", [""])[0]))
 1913|                     return
 1914|                 if path.startswith("/runs/") and path.endswith("/report/excel"):
 1915|                     run_id   = path.split("/")[2]
 1916|                     run_snap = api.run_payload(run_id)["run"]
 1917|                     logs     = api.logs_payload(run_id)["logs"]
 1918|                     arts     = api.artifacts_payload(run_id)["artifacts"]
 1919|                     if report_api is None:
 1920|                         self._send_json(HTTPStatus.SERVICE_UNAVAILABLE,
 1921|                                         {"error": "RunReportAPI not initialised"})
 1922|                         return
 1923|                     xlsx  = report_api.excel_bytes(run_snap, logs, arts)
 1924|                     fname = f"run_{run_id[:8]}_report.xlsx"
 1925|                     self._send_bytes(
 1926|                         HTTPStatus.OK, xlsx,
 1927|                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
 1928|                         filename=fname,
 1929|                     )
 1930|                     return
 1931|                 if path.startswith("/runs/") and path.endswith("/logs"):
 1932|                     run_id = path.split("/")[2]
 1933|                     self._send_json(HTTPStatus.OK, api.logs_payload(run_id))
 1934|                     return
 1935|                 if path.startswith("/runs/") and path.endswith("/artifacts"):
 1936|                     run_id = path.split("/")[2]
 1937|                     self._send_json(HTTPStatus.OK, api.artifacts_payload(run_id))
 1938|                     return
 1939|                 if path.startswith("/runs/") and path.endswith("/monitors"):
 1940|                     run_id = path.split("/")[2]
 1941|                     self._send_json(HTTPStatus.OK, api.monitors_payload(run_id))
 1942|                     return
 1943|                 if path == "/monitors/dashboard":
 1944|                     self._send_json(HTTPStatus.OK, api.dashboard_payload())
 1945|                     return
 1946|                 if path.startswith("/monitors/history/"):
 1947|                     command_id = path[len("/monitors/history/"):]
 1948|                     try:
 1949|                         limit = int(query.get("limit", ["50"])[0])
 1950|                     except (ValueError, IndexError):
 1951|                         limit = 50
 1952|                     self._send_json(HTTPStatus.OK, api.monitor_history_payload(command_id, limit=limit))
 1953|                     return
 1954|                 # ── Workflow-node Context (M5): code (flow) + run + doc per pipeline stage ──
 1955|                 if path.startswith("/workflow/nodes/") and path.endswith("/context"):
 1956|                     command_id = path[len("/workflow/nodes/"):-len("/context")]
 1957|                     from pathlib import Path as _Path
 1958|                     _repo_root = _Path(__file__).resolve().parents[2]
 1959|                     spec = api.manager._spec_by_id.get(command_id)
 1960|                     script = spec.script if spec else None
 1961|                     flow_man = resolve_flow_for_command(command_id, _repo_root, script=script)
 1962|                     # Architecture/code context for the node's flow (export by default — $0).
 1963|                     architecture: dict[str, Any] = {"available": False}
 1964|                     if flow_man is not None and context_api is not None:
 1965|                         flow_cc   = build_flow_code_context(flow_man, _repo_root)
 1966|                         graph_ctx = extract_graph_context(flow_cc, _repo_root)
 1967|                         provider  = _resolve_context_provider()
 1968|                         synth_run = {"command_id": command_id, "status": "flow-context"}
 1969|                         architecture = context_api.context_analysis(
 1970|                             synth_run, {"stdout": "", "stderr": ""}, [], flow_cc, graph_ctx,
 1971|                             provider=provider, llm_caller=_make_llm_caller(provider),
 1972|                         )
 1973|                         if architecture.get("source") == "export" and architecture.get("prompt"):
 1974|                             try:
 1975|                                 out_dir = _repo_root / "logs" / "context_prompts"
 1976|                                 out_dir.mkdir(parents=True, exist_ok=True)
 1977|                                 out_file = out_dir / f"flow_{flow_man['flow']}.md"
 1978|                                 out_file.write_text(
 1979|                                     f"<!-- system -->\n{architecture.get('system','')}\n\n"
 1980|                                     f"<!-- prompt -->\n{architecture['prompt']}\n", encoding="utf-8")
 1981|                                 architecture["prompt_file"] = str(
 1982|                                     out_file.relative_to(_repo_root)).replace("\\", "/")
 1983|                             except OSError:
 1984|                                 pass
 1985|                     # Latest run for this command (runs are sorted newest-first).
 1986|                     latest_run = None
 1987|                     try:
 1988|                         for r in api.runs_payload()["runs"]:
 1989|                             if r.get("command_id") == command_id:
 1990|                                 latest_run = api.run_payload(r["run_id"])["run"]
 1991|                                 latest_run["artifacts"] = api.artifacts_payload(r["run_id"])["artifacts"]
 1992|                                 break
 1993|                     except Exception:
 1994|                         latest_run = None
 1995|                     self._send_json(HTTPStatus.OK, {
 1996|                         "command":      command_id,
 1997|                         "title":        spec.title if spec else command_id,
 1998|                         "flow":         flow_man["flow"] if flow_man else None,
 1999|                         "flow_title":   flow_man.get("title") if flow_man else None,
 2000|                         "doc":          flow_man.get("doc") if flow_man else None,
 2001|                         "architecture": architecture,
 2002|                         "latest_run":   latest_run,
 2003|                     })
 2004|                     return
 2005|                 # ── Flow/Module Explorer (M6): browse flows + modules → docs/code/I-O ──
 2006|                 if path == "/flows":
 2007|                     from pathlib import Path as _Path
 2008|                     self._send_json(HTTPStatus.OK,
 2009|                                     {"flows": list_flows(_Path(__file__).resolve().parents[2])})
 2010|                     return
 2011|                 if path.startswith("/flows/") and path.endswith("/context"):
 2012|                     flow_name = path[len("/flows/"):-len("/context")]
 2013|                     module    = query.get("module", [""])[0].strip()
 2014|                     from pathlib import Path as _Path
 2015|                     _repo_root = _Path(__file__).resolve().parents[2]
 2016|                     flow_man = get_flow(flow_name, _repo_root)
 2017|                     if flow_man is None:
 2018|                         self._send_json(HTTPStatus.NOT_FOUND, {"error": f"unknown flow: {flow_name}"})
 2019|                         return
 2020|                     provider = _resolve_context_provider()
 2021|                     out: dict[str, Any] = {
 2022|                         "flow":    flow_name,
 2023|                         "title":   flow_man.get("title"),
 2024|                         "doc":     flow_man.get("doc"),
 2025|                         "inputs":  flow_man.get("inputs", []),
 2026|                         "outputs": flow_man.get("outputs", []),
 2027|                         "modules": flow_man.get("modules", []),
 2028|                     }
 2029|                     if module:
 2030|                         # Module-scoped: that module's code + architectural I/O + role.
 2031|                         code_ctx = build_module_code_context(module, _repo_root)
 2032|                         nbrs     = module_neighbors(module, _repo_root)
 2033|                         out.update({
 2034|                             "scope":       "module",
 2035|                             "module":      module,
 2036|                             "role":        module_role(module, _repo_root),
 2037|                             "depends_on":  nbrs.get("depends_on", []),
 2038|                             "imported_by": nbrs.get("imported_by", []),
 2039|                         })
 2040|                     else:
 2041|                         # Flow-scoped: the flow's representative code.
 2042|                         code_ctx = build_flow_code_context(flow_man, _repo_root)
 2043|                         out["scope"] = "flow"
 2044|                     out["code"] = code_ctx                     # inline "Code" view (capped blocks)
 2045|                     out["code_context_count"] = len(code_ctx)
 2046|                     if context_api is not None:
 2047|                         graph_ctx = extract_graph_context(code_ctx, _repo_root)
 2048|                         synth_run = {"command_id": module or flow_name, "status": "explorer"}
 2049|                         out["architecture"] = context_api.context_analysis(
 2050|                             synth_run, {"stdout": "", "stderr": ""}, [], code_ctx, graph_ctx,
 2051|                             provider=provider, llm_caller=_make_llm_caller(provider),
 2052|                         )
 2053|                         arch = out["architecture"]
 2054|                         if arch.get("source") == "export" and arch.get("prompt"):
 2055|                             try:
 2056|                                 out_dir = _repo_root / "logs" / "context_prompts"
 2057|                                 out_dir.mkdir(parents=True, exist_ok=True)
 2058|                                 tag = (module or flow_name).replace(".", "_")
 2059|                                 out_file = out_dir / f"explorer_{tag}.md"
 2060|                                 out_file.write_text(
 2061|                                     f"<!-- system -->\n{arch.get('system','')}\n\n"
 2062|                                     f"<!-- prompt -->\n{arch['prompt']}\n", encoding="utf-8")
 2063|                                 arch["prompt_file"] = str(
 2064|                                     out_file.relative_to(_repo_root)).replace("\\", "/")
 2065|                             except OSError:
 2066|                                 pass
 2067|                     self._send_json(HTTPStatus.OK, out)
 2068|                     return
 2069|                 if path.startswith("/runs/"):
 2070|                     run_id = path.split("/")[2]
 2071|                     self._send_json(HTTPStatus.OK, api.run_payload(run_id))
 2072|                     return
 2073|                 self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {path}"})
 2074|             except KeyError as exc:
 2075|                 self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
 2076|             except Exception as exc:
 2077|                 self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
 2078| 
 2079|         def do_OPTIONS(self) -> None:
 2080|             """CORS preflight — allows ui_kits pages served via file:// to call the API."""
 2081|             self.send_response(HTTPStatus.NO_CONTENT)
 2082|             self.send_header("Access-Control-Allow-Origin", "*")
 2083|             self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
 2084|             self.send_header("Access-Control-Allow-Headers", "Content-Type")
 2085|             self.end_headers()
 2086| 
 2087|         def do_POST(self) -> None:
 2088|             parsed = urllib.parse.urlparse(self.path)
 2089|             path = parsed.path
 2090|             try:
 2091|                 # ── Dashboard POST routes ─────────────────────────────────────
 2092|                 if path == "/api/promote_model":
 2093|                     body    = self._read_json_body()
 2094|                     version = body.get("version", "")
 2095|                     if not version:
 2096|                         self._send_json(HTTPStatus.BAD_REQUEST, {"error": "version required"})
 2097|                         return
 2098|                     force  = bool(body.get("force", False))
 2099|                     result = dash_api.promote_model_payload(version, force)
 2100|                     code   = HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_REQUEST
 2101|                     self._send_json(code, result)
 2102|                     return
 2103|                 if path == "/api/promote_zone_gate":
 2104|                     body   = self._read_json_body()
 2105|                     result = dash_api.promote_zone_gate_payload(body.get("version", ""))
 2106|                     self._send_json(HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_REQUEST, result)
 2107|                     return
 2108|                 if path == "/api/promote_rr":
 2109|                     body   = self._read_json_body()
 2110|                     result = dash_api.promote_rr_payload(body.get("version", ""))
 2111|                     self._send_json(HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_REQUEST, result)
 2112|                     return
 2113|                 if path == "/api/promote_tradenet":
 2114|                     body   = self._read_json_body()
 2115|                     result = dash_api.promote_tradenet_payload(body.get("version", ""))
 2116|                     self._send_json(HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_REQUEST, result)
 2117|                     return
 2118|                 if path == "/api/explain_model":
 2119|                     body       = self._read_json_body()
 2120|                     model_type = body.get("model_type", "")
 2121|                     version    = body.get("version", "")
 2122|                     if not model_type or not version:
 2123|                         self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "model_type and version required"})
 2124|                         return
 2125|                     result = dash_api.explain_model_payload(model_type, version)
 2126|                     self._send_json(HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_GATEWAY, result)
 2127|                     return
 2128|                 # ── Report LLM route ─────────────────────────────────────────
 2129|                 if path.startswith("/runs/") and path.endswith("/report/llm"):
 2130|                     run_id   = path.split("/")[2]
 2131|                     run_snap = api.run_payload(run_id)["run"]
 2132|                     logs     = api.logs_payload(run_id)["logs"]
 2133|                     arts     = api.artifacts_payload(run_id)["artifacts"]
 2134|                     if report_api is None:
 2135|                         self._send_json(HTTPStatus.SERVICE_UNAVAILABLE,
 2136|                                         {"error": "RunReportAPI not initialised"})
 2137|                         return
 2138|                     result = report_api.llm_analysis(run_snap, logs, arts)
 2139|                     code   = HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_GATEWAY
 2140|                     self._send_json(code, result)
 2141|                     return
 2142|                 # ── Context Report route ──────────────────────────────────────
 2143|                 if path.startswith("/runs/") and path.endswith("/context/report"):
 2144|                     run_id   = path.split("/")[2]
 2145|                     run_snap = api.run_payload(run_id)["run"]
 2146|                     logs     = api.logs_payload(run_id)["logs"]
 2147|                     arts     = api.artifacts_payload(run_id)["artifacts"]
 2148|                     if context_api is None:
 2149|                         self._send_json(HTTPStatus.SERVICE_UNAVAILABLE,
 2150|                                         {"error": "ContextReportAPI not initialised"})
 2151|                         return
 2152|                     from pathlib import Path as _Path
 2153|                     _repo_root = _Path(__file__).resolve().parents[2]
 2154|                     cmdline  = run_snap.get("command_line") or []
 2155|                     if isinstance(cmdline, str):
 2156|                         import shlex as _shlex
 2157|                         cmdline = _shlex.split(cmdline)
 2158|                     code_ctx = extract_code_context(
 2159|                         cmdline,
 2160|                         logs.get("stdout", ""),
 2161|                         logs.get("stderr", ""),
 2162|                         _repo_root,
 2163|                     )
 2164|                     # Flow-scoped architectural graph context (fail-open).
 2165|                     graph_ctx = extract_graph_context(code_ctx, _repo_root)
 2166|                     # Provider resolution (zero-cost by default): export = hand the prompt to Claude
 2167|                     # Code; local/groq = free BitNet→Groq via llm_chat; api = metered Anthropic.
 2168|                     provider   = _resolve_context_provider()
 2169|                     llm_caller = _make_llm_caller(provider)
 2170|                     result = context_api.context_analysis(
 2171|                         run_snap, logs, arts, code_ctx, graph_ctx,
 2172|                         provider=provider, llm_caller=llm_caller,
 2173|                     )
 2174|                     # export: also persist the prompt so it can be read directly in Claude Code.
 2175|                     if result.get("source") == "export" and result.get("prompt"):
 2176|                         try:
 2177|                             out_dir = _repo_root / "logs" / "context_prompts"
 2178|                             out_dir.mkdir(parents=True, exist_ok=True)
 2179|                             out_file = out_dir / f"{run_id}.md"
 2180|                             out_file.write_text(
 2181|                                 f"<!-- system -->\n{result.get('system','')}\n\n"
 2182|                                 f"<!-- prompt -->\n{result['prompt']}\n",
 2183|                                 encoding="utf-8",
 2184|                             )
 2185|                             result["prompt_file"] = str(out_file.relative_to(_repo_root)).replace("\\", "/")
 2186|                         except OSError:
 2187|                             pass
 2188|                     code   = HTTPStatus.OK if result.get("ok") else HTTPStatus.BAD_GATEWAY
 2189|                     self._send_json(code, result)
 2190|                     return
 2191|                 # ── Existing routes ───────────────────────────────────────────
 2192|                 if path.startswith("/commands/") and path.endswith("/runs"):
 2193|                     command_id = path[len("/commands/") : -len("/runs")]
 2194|                     payload = self._read_json_body()
 2195|                     args = payload.get("args", {})
 2196|                     if not isinstance(args, dict):
 2197|                         raise ValueError("args must be an object.")
 2198|                     self._send_json(HTTPStatus.CREATED, api.create_run_payload(command_id=command_id, args=args))
 2199|                     return
 2200|                 if path.startswith("/runs/") and path.endswith("/stop"):
 2201|                     run_id = path.split("/")[2]
 2202|                     self._send_json(HTTPStatus.OK, api.stop_payload(run_id))
 2203|                     return
 2204|                 # ── Agent findings synthesis ──────────────────────────────────
 2205|                 if path == "/api/agent/synthesize":
 2206|                     body   = self._read_json_body()
 2207|                     run_id = body.get("run_id", "").strip()
 2208|                     if not run_id:
 2209|                         self._send_json(HTTPStatus.BAD_REQUEST, {"error": "run_id required"})
 2210|                         return
 2211|                     try:
 2212|                         from src.agent.findings_synthesizer import synthesize_finding
 2213|                         finding = synthesize_finding(run_id)
 2214|                         ok = finding.get("status") not in ("run_not_found", "invalid_input")
 2215|                         self._send_json(
 2216|                             HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST,
 2217|                             {"ok": ok, "finding": finding},
 2218|                         )
 2219|                     except Exception as exc:
 2220|                         self._send_json(HTTPStatus.BAD_GATEWAY, {"ok": False, "error": str(exc)})
 2221|                     return
 2222|                 self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {path}"})
 2223|             except KeyError as exc:
 2224|                 self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
 2225|             except Exception as exc:
 2226|                 self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
 2227| 
 2228|         def log_message(self, fmt: str, *args: Any) -> None:
 2229|             import sys
 2230|             msg = fmt % args
 2231|             print(f"[CRT] {self.address_string()} {msg}", file=sys.stderr, flush=True)
 2232|             path = self.path
 2233|             is_poll = "/monitors" in path or path.startswith("/runs?") or path == "/monitors/dashboard"
 2234|             if is_poll:
 2235|                 _poll_logger.info("%s %s", self.address_string(), msg)
 2236|             else:
 2237|                 _req_logger.info("%s %s", self.address_string(), msg)
 2238| 
 2239|     return Handler
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.run_trace_api:list_runs  src/control_plane/run_trace_api.py:49  `def list_runs(root: Optional[Path] = None) -> dict:`  - Every run with a manifest, newest first, without the (large) config block.
- control_plane.run_trace_api:run_meta  src/control_plane/run_trace_api.py:76  `def run_meta(run_id: str, root: Optional[Path] = None) -> dict:`
- control_plane.run_trace_api:bars  src/control_plane/run_trace_api.py:113  `def bars(run_id: str, offset: int = 0, limit: int = 1000, root: Optional[Path] = None,`  - `cursor`: "byte" (JSONL tail), "row" (Parquet row index), or "auto" (row when the run is
- control_plane.server:_tail_jsonl_lines  src/control_plane/server.py:67  `def _tail_jsonl_lines(path: Path, limit: int) -> list[dict]:`  - Read the last ``limit`` valid JSON lines from a JSONL file.
- control_plane.dot_graph_context:resolve_flow_for_command  src/control_plane/dot_graph_context.py:199  `def resolve_flow_for_command(command_id: str, repo_root: Path,`  - Map a Workflow-DAG node (a command id) to its flow manifest.
- control_plane.dot_graph_context:build_flow_code_context  src/control_plane/dot_graph_context.py:255  `def build_flow_code_context(flow_manifest: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:`  - Synthesize a `code_context` (same shape as `extract_code_context`) from a flow's member modules,
- control_plane.dot_graph_context:extract_graph_context  src/control_plane/dot_graph_context.py:128  `def extract_graph_context(code_context: list[dict[str, Any]], repo_root: Path) -> dict[str, Any]:`  - Architectural graph context for the executed code.
- control_plane.server:_resolve_context_provider  src/control_plane/server.py:30  `def _resolve_context_provider() -> str:`  - CONTEXT_REPORT_PROVIDER overrides when set. Otherwise context_report.provider.
- control_plane.server:_make_llm_caller  src/control_plane/server.py:49  `def _make_llm_caller(provider: str):`  - Free BitNet-local → Groq caller for the local/groq providers; None otherwise.
- control_plane.dot_graph_context:list_flows  src/control_plane/dot_graph_context.py:274  `def list_flows(repo_root: Path) -> list[dict[str, Any]]:`  - All flows (manifest subset) for the explorer list. Modules stay start→end ordered.
- control_plane.dot_graph_context:get_flow  src/control_plane/dot_graph_context.py:282  `def get_flow(flow_name: str, repo_root: Path) -> dict[str, Any] | None:`
- control_plane.dot_graph_context:build_module_code_context  src/control_plane/dot_graph_context.py:289  `def build_module_code_context(module: str, repo_root: Path) -> list[dict[str, Any]]:`  - code_context (extract_code_context shape) for ONE module's top-level symbols.
TRIVIAL (omitted, <= 4 lines): _json_bytes, _corpus_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.runs_payload[2], ?.status_payload[2], charts.chart_series.ChartSeries

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET C-0110 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0110 (tier C) - root control_plane.server:run_server
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_server -> ControlPlaneServer.__init__ -> JobManager.__init__ -> default_monitors_path -> load_monitor_specs -> _warn -> JobManager._load_existing -> ControlPlaneAPI.__init__
- Called from: scripts.control_plane.run_server:main

CODE (only these functions are under review; STUBS are context only)
### control_plane.server:run_server  (src/control_plane/server.py:2294-2305)
 2294| def run_server(host: str = "127.0.0.1", port: int = 8787) -> None:
 2295|     server = ControlPlaneServer(host=host, port=port)
 2296|     server.start()
 2297|     print(f"CRT Control Plane running at {server.base_url}")
 2298|     print("Press Ctrl+C to stop.")
 2299|     try:
 2300|         while True:
 2301|             threading.Event().wait(3600)
 2302|     except KeyboardInterrupt:
 2303|         pass
 2304|     finally:
 2305|         server.stop()

### control_plane.server:ControlPlaneServer.__init__  (src/control_plane/server.py:2243-2253)
 2243|     def __init__(self, host: str = "127.0.0.1", port: int = 8787, manager: JobManager | None = None) -> None:
 2244|         self._host = host
 2245|         self._port = port
 2246|         self._manager = manager or JobManager()
 2247|         self._api = ControlPlaneAPI(self._manager)
 2248|         self._dash_api = TradingDashboardAPI()
 2249|         self._report_api = RunReportAPI()
 2250|         self._context_api = ContextReportAPI()
 2251|         self._knowledge_api = KnowledgeAPI()
 2252|         self._httpd: ThreadingHTTPServer | None = None
 2253|         self._thread: threading.Thread | None = None

### control_plane.jobs:JobManager.__init__  (src/control_plane/jobs.py:80-109)
   80|     def __init__(
   81|         self,
   82|         specs: tuple[CommandSpec, ...] | None = None,
   83|         state_dir: Path | None = None,
   84|         repo_root: Path | None = None,
   85|         monitors_path: Path | None = None,
   86|     ) -> None:
   87|         self._specs = specs or core_command_specs()
   88|         self._spec_by_id = command_map(self._specs)
   89|         self._repo_root = (repo_root or REPO_ROOT).resolve()
   90|         self._state_dir = (state_dir or (self._repo_root / "logs" / "control_plane")).resolve()
   91|         self._runs_dir = self._state_dir / "runs"
   92|         self._runs_dir.mkdir(parents=True, exist_ok=True)
   93|         self._history_dir = self._state_dir / "monitor_history"
   94|         self._history_dir.mkdir(parents=True, exist_ok=True)
   95|         # New structured storage roots
   96|         self._results_dir = self._repo_root / "results"   # results/{instrument}/*.json
   97|         self._logs_root   = self._repo_root / "logs"      # logs/{instrument}/*.log
   98|         self._results_dir.mkdir(parents=True, exist_ok=True)
   99|         # run_id → Path of its persisted state JSON (populated in create_run / _load_existing)
  100|         self._state_files: dict[str, Path] = {}
  101|         self._monitors_path = monitors_path or default_monitors_path(self._repo_root)
  102|         try:
  103|             self._monitor_specs: dict[str, tuple[MonitorFieldSpec, ...]] = load_monitor_specs(self._monitors_path)
  104|         except Exception:
  105|             self._monitor_specs = {}
  106|         self._lock = threading.Lock()
  107|         self._records: dict[str, RunRecord] = {}
  108|         self._processes: dict[str, subprocess.Popen[str]] = {}
  109|         self._load_existing()

### control_plane.monitors:load_monitor_specs  (src/control_plane/monitors.py:40-85)
   40| def load_monitor_specs(path: Path | str) -> dict[str, tuple[MonitorFieldSpec, ...]]:
   41|     p = Path(path)
   42|     if not p.exists():
   43|         return {}
   44|     try:
   45|         data = json.loads(p.read_text(encoding="utf-8"))
   46|     except Exception as exc:
   47|         _warn(f"failed to parse {p}: {exc}")
   48|         return {}
   49|     if not isinstance(data, dict):
   50|         _warn(f"{p}: expected top-level object")
   51|         return {}
   52|     out: dict[str, tuple[MonitorFieldSpec, ...]] = {}
   53|     for command_id, entries in data.items():
   54|         if not isinstance(entries, list):
   55|             _warn(f"{p}:{command_id} must be a list, skipping")
   56|             continue
   57|         specs: list[MonitorFieldSpec] = []
   58|         for idx, entry in enumerate(entries):
   59|             if not isinstance(entry, dict):
   60|                 _warn(f"{p}:{command_id}[{idx}] must be object, skipping")
   61|                 continue
   62|             source = entry.get("source")
   63|             if source not in ("jsonl_tail", "json_file", "log_regex", "file_stat"):
   64|                 _warn(f"{p}:{command_id}[{idx}] unknown source={source!r}, skipping")
   65|                 continue
   66|             fmt = entry.get("format", "str")
   67|             if fmt not in ("int", "float", "str", "duration", "timestamp"):
   68|                 _warn(f"{p}:{command_id}[{idx}] unknown format={fmt!r}, using str")
   69|                 fmt = "str"
   70|             try:
   71|                 spec = MonitorFieldSpec(
   72|                     name=str(entry["name"]),
   73|                     label=str(entry.get("label", entry["name"])),
   74|                     source=source,
   75|                     path_template=str(entry.get("path_template", "")),
   76|                     extractor=dict(entry.get("extractor", {})),
   77|                     format=fmt,
   78|                     unit=str(entry.get("unit", "")),
   79|                 )
   80|             except KeyError as exc:
   81|                 _warn(f"{p}:{command_id}[{idx}] missing required key {exc}, skipping")
   82|                 continue
   83|             specs.append(spec)
   84|         out[command_id] = tuple(specs)
   85|     return out

### control_plane.jobs:JobManager._load_existing  (src/control_plane/jobs.py:123-155)
  123|     def _load_existing(self) -> None:
  124|         """
  125|         Load persisted run records on startup.
  126|         Scans new location first (results/**/*.json with _run_record marker),
  127|         then falls back to legacy location (logs/control_plane/runs/*.json).
  128|         """
  129|         known = {f.name for f in dataclasses.fields(RunRecord)}
  130| 
  131|         # ── New structured location: results/{instrument}/{instrument}_{id}.json ──
  132|         for run_file in sorted(self._results_dir.glob("**/*.json")):
  133|             try:
  134|                 payload = json.loads(run_file.read_text(encoding="utf-8"))
  135|                 if not payload.get("_run_record"):
  136|                     continue   # skip real result files (calibration, backtest, etc.)
  137|                 filtered = {k: v for k, v in payload.items() if k in known}
  138|                 record = RunRecord(**filtered)
  139|                 self._records[record.run_id] = record
  140|                 self._state_files[record.run_id] = run_file
  141|             except Exception:
  142|                 continue
  143| 
  144|         # ── Legacy location: logs/control_plane/runs/{run_id}.json ──────────────
  145|         if self._runs_dir.exists():
  146|             for run_file in sorted(self._runs_dir.glob("*.json")):
  147|                 try:
  148|                     payload = json.loads(run_file.read_text(encoding="utf-8"))
  149|                     filtered = {k: v for k, v in payload.items() if k in known}
  150|                     record = RunRecord(**filtered)
  151|                     if record.run_id not in self._records:   # don't overwrite new-format record
  152|                         self._records[record.run_id] = record
  153|                         self._state_files[record.run_id] = run_file
  154|                 except Exception:
  155|                     continue
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.retrieval_api:KnowledgeAPI.__init__  src/control_plane/retrieval_api.py:23  `def __init__(self, pipeline: Any | None = None) -> None:`
- control_plane.registry:core_command_specs  src/control_plane/registry.py:206  `def core_command_specs() -> tuple[CommandSpec, ...]:`
- control_plane.registry:command_map  src/control_plane/registry.py:1154  `def command_map(specs: tuple[CommandSpec, ...] | None = None) -> dict[str, CommandSpec]:`
TRIVIAL (omitted, <= 4 lines): default_monitors_path, _warn, ControlPlaneAPI.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
control_plane.context_report.ContextReportAPI, control_plane.cp_types.RunRecord, control_plane.dashboard_api.TradingDashboardAPI, control_plane.report_api.RunReportAPI

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET C-0170 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0170 (tier C) - root control_plane.retrieval_api:KnowledgeAPI.status_payload
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Monitor.__init__ -> Monitor._get_current_commit -> RetrievalConfig.resolved_metrics_log [i] -> Retriever.__init__ [i] -> VectorStore.__init__ [i] -> IndexStore.status [i] -> IndexStore._load_manifest -> RetrievalConfig.index_manifest [i]
- Called from: control_plane.retrieval_api:KnowledgeAPI.status_payload, retrieval.index_store:IndexStore.build, retrieval.monitor:Monitor.record_index, retrieval.monitor:Monitor.snapshot, retrieval:RetrievalPipeline.__init__

CODE (only these functions are under review; STUBS are context only)
### retrieval.monitor:Monitor.__init__  (src/retrieval/monitor.py:48-55)
   48|     def __init__(self, config: RetrievalConfig) -> None:
   49|         self.config = config
   50|         self._queries: deque[dict] = deque(maxlen=config.monitor_window)
   51|         self._index_events: list[dict] = []
   52|         self._start_time = time.time()
   53|         self._indexed_commit = self._get_current_commit()
   54|         # Honour overridden roots so tests never write into the real repo.
   55|         self._log_path = config.resolved_metrics_log()

### retrieval.monitor:Monitor._get_current_commit  (src/retrieval/monitor.py:192-202)
  192|     def _get_current_commit(self) -> str:
  193|         """Get the current git commit hash."""
  194|         try:
  195|             result = subprocess.run(
  196|                 ["git", "rev-parse", "HEAD"],
  197|                 capture_output=True, text=True, timeout=5,
  198|                 cwd=self.config.repo_root,
  199|             )
  200|             return result.stdout.strip() if result.returncode == 0 else "unknown"
  201|         except Exception:
  202|             return "unknown"

### retrieval.config:RetrievalConfig.resolved_metrics_log  (src/retrieval/config.py:141-151)
  141|     def resolved_metrics_log(self) -> Path:
  142|         """Metrics log location, honouring an overridden root.
  143| 
  144|         The previous implementation hardcoded `repo_root/data/rag_metrics.jsonl`
  145|         while test fixtures overrode only `chroma_path`, so every test run wrote
  146|         into the real repository (the synthetic entries dated 2026-09-05 in
  147|         data/rag_metrics.jsonl are exactly that leak).
  148|         """
  149|         if self.metrics_log_path is not None:
  150|             return self.metrics_log_path
  151|         return self.index_dir / "rag_metrics.jsonl"

### retrieval.retriever:Retriever.__init__  (src/retrieval/retriever.py:90-98)
   90|     def __init__(
   91|         self,
   92|         lexical_index: LexicalIndex | None = None,
   93|         config: RetrievalConfig | None = None,
   94|         vector_store: Any = None,  # accepted for back-compat; unused
   95|     ) -> None:
   96|         self.config = config or build_default_config()
   97|         self.index = lexical_index or LexicalIndex(self.config)
   98|         self.store = vector_store  # legacy attribute; prefer self.index

### retrieval.vector_store:VectorStore.__init__  (src/retrieval/vector_store.py:57-65)
   57|     def __init__(self, config: RetrievalConfig) -> None:
   58|         self.config = config
   59|         self._client = None
   60|         self._collection = None
   61|         self._keyword_index: dict[str, list[tuple[str, float]]] = {}  # term -> [(chunk_id, tf-idf)]
   62|         self._chunk_texts: dict[str, str] = {}
   63|         self._chunk_metadata: dict[str, dict] = {}
   64|         self._total_docs = 0
   65|         self._total_chunks = 0

### retrieval.index_store:IndexStore.status  (src/retrieval/index_store.py:171-181)
  171|     def status(self) -> dict[str, Any]:
  172|         """Return index presence + counts without opening DuckDB."""
  173|         man = self._load_manifest()
  174|         return {
  175|             "ok": bool(man),
  176|             "index_dir": str(self.config.index_dir),
  177|             "manifest": man,
  178|             "chunks_jsonl_exists": self.config.chunks_jsonl().exists(),
  179|             "postings_jsonl_exists": self.config.postings_jsonl().exists(),
  180|             "records_jsonl_exists": self.config.records_jsonl().exists(),
  181|         }

### retrieval.index_store:IndexStore._load_manifest  (src/retrieval/index_store.py:316-323)
  316|     def _load_manifest(self) -> dict[str, Any]:
  317|         path = self.config.index_manifest()
  318|         if not path.is_file():
  319|             return {}
  320|         try:
  321|             return json.loads(path.read_text(encoding="utf-8"))
  322|         except (OSError, json.JSONDecodeError):
  323|             return {}
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.config:build_default_config  src/retrieval/config.py:154  `def build_default_config() -> RetrievalConfig:`  - Build a RetrievalConfig from the literals that ran when fields had defaults.
- retrieval.lexical:LexicalIndex.__init__  src/retrieval/lexical.py:267  `def __init__(self, config: RetrievalConfig) -> None:`
- retrieval.config:RetrievalConfig.chunks_jsonl  src/retrieval/config.py:125  `def chunks_jsonl(self) -> Path:`  - System-of-record chunk stream (JSONL, per repo convention).
- retrieval.config:RetrievalConfig.postings_jsonl  src/retrieval/config.py:129  `def postings_jsonl(self) -> Path:`  - Inverted-index posting stream (term, chunk_id, tf).
- retrieval.config:RetrievalConfig.records_jsonl  src/retrieval/config.py:133  `def records_jsonl(self) -> Path:`  - Typed registry records (findings, script registry, ...).
TRIVIAL (omitted, <= 4 lines): RetrievalConfig.index_manifest

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET C-0183 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0183 (tier C) - root training.bar_semantic_tracker:BarSemanticTracker.open
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.bar_semantic_tracker] (authority: src/training/bar_semantic_tracker.py module docstring)
  - Versioned, append-only bar-level semantic journal. kind and reason_code are closed enums per SCHEMA_VERSION (no free-text codes mid-run). Default mode writes interesting bars fully; the journal is for later LLM explanation without re-deriving CRT state.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BarSemanticTracker.open -> BarSemanticTracker.set_phase [i] -> BarSemanticTracker.on_streamed_bar [i] -> BarSemanticTracker._maybe_heartbeat -> BarSemanticTracker.on_sweep_candidate [i] -> BarSemanticTracker.on_label_skip [i] -> BarSemanticTracker.on_label_accepted [i] -> BarSemanticTracker.on_crt_exception [i]
- Called from: scripts.training.train_gaussian_xauusd:build_training_units, scripts.training.train_gaussian_xauusd:main

CODE (only these functions are under review; STUBS are context only)
### training.bar_semantic_tracker:BarSemanticTracker.open  (src/training/bar_semantic_tracker.py:255-266)
  255|     def open(self) -> "BarSemanticTracker":
  256|         self.path.parent.mkdir(parents=True, exist_ok=True)
  257|         self._fh = self.path.open("a", encoding="utf-8")
  258|         self._t0 = time.perf_counter()
  259|         self.emit(
  260|             Kind.PHASE_START,
  261|             ReasonCode.PHASE_BEGIN,
  262|             bar_index=-1,
  263|             timestamp=None,
  264|             extra={"phase": self.phase},
  265|         )
  266|         return self

### training.bar_semantic_tracker:BarSemanticTracker.set_phase  (src/training/bar_semantic_tracker.py:268-292)
  268|     def set_phase(self, phase: str) -> None:
  269|         if phase == self.phase:
  270|             return
  271|         # close previous phase mark
  272|         self.emit(
  273|             Kind.PHASE_END,
  274|             ReasonCode.PHASE_COMPLETE,
  275|             bar_index=self._n_streamed - 1 if self._n_streamed else -1,
  276|             timestamp=None,
  277|             extra={
  278|                 "phase": self.phase,
  279|                 "n_streamed": self._n_streamed,
  280|                 "n_units": self._n_units,
  281|                 "n_skips": int(sum(self._skip_counts.values())),
  282|                 "elapsed_s": time.perf_counter() - self._t0,
  283|             },
  284|         )
  285|         self.phase = phase
  286|         self.emit(
  287|             Kind.PHASE_START,
  288|             ReasonCode.PHASE_BEGIN,
  289|             bar_index=self._n_streamed - 1 if self._n_streamed else -1,
  290|             timestamp=None,
  291|             extra={"phase": self.phase},
  292|         )

### training.bar_semantic_tracker:BarSemanticTracker.on_streamed_bar  (src/training/bar_semantic_tracker.py:443-499)
  443|     def on_streamed_bar(
  444|         self,
  445|         *,
  446|         bar_index: int,
  447|         timestamp: Any,
  448|         crt_state: Optional[str],
  449|         crt_event: Optional[str],
  450|         is_warmup: bool,
  451|         warmup_n: int,
  452|     ) -> None:
  453|         """Call once per streamed candle after CRT (or during warmup)."""
  454|         self._n_streamed += 1
  455|         prev = self._last_state
  456| 
  457|         if is_warmup:
  458|             # Only journal warmup sparsely: first, every heartbeat, last handled by progress
  459|             if self._n_streamed == 1 or self._n_streamed % self.heartbeat_every == 0:
  460|                 self.emit(
  461|                     Kind.WARMUP,
  462|                     ReasonCode.WARMUP_SKIP,
  463|                     bar_index=bar_index,
  464|                     timestamp=timestamp,
  465|                     crt_state=crt_state,
  466|                     crt_state_prev=prev,
  467|                     extra={"warmup_n": warmup_n, "n_streamed": self._n_streamed},
  468|                 )
  469|             self._maybe_heartbeat(bar_index, timestamp, crt_state)
  470|             return
  471| 
  472|         # State transition = always interesting
  473|         if crt_state is not None and prev is not None and crt_state != prev:
  474|             self.emit(
  475|                 Kind.STATE_TRANSITION,
  476|                 ReasonCode.STATE_CHANGED,
  477|                 bar_index=bar_index,
  478|                 timestamp=timestamp,
  479|                 crt_state=crt_state,
  480|                 crt_state_prev=prev,
  481|                 crt_event=crt_event,
  482|                 action="observe",
  483|             )
  484|         elif self.every_bar:
  485|             self.emit(
  486|                 Kind.CRT_TICK,
  487|                 ReasonCode.CRT_OK,
  488|                 bar_index=bar_index,
  489|                 timestamp=timestamp,
  490|                 crt_state=crt_state,
  491|                 crt_state_prev=prev,
  492|                 crt_event=crt_event,
  493|                 action="observe",
  494|             )
  495|         else:
  496|             if crt_state is not None:
  497|                 self._last_state = crt_state
  498| 
  499|         self._maybe_heartbeat(bar_index, timestamp, crt_state)

### training.bar_semantic_tracker:BarSemanticTracker._maybe_heartbeat  (src/training/bar_semantic_tracker.py:598-622)
  598|     def _maybe_heartbeat(
  599|         self,
  600|         bar_index: int,
  601|         timestamp: Any,
  602|         crt_state: Optional[str],
  603|     ) -> None:
  604|         if self.heartbeat_every <= 0:
  605|             return
  606|         if self._n_streamed % self.heartbeat_every != 0:
  607|             return
  608|         # Prefer stream ordinal for progress (candle.index is often 0/unset on loaders).
  609|         stream_i = max(self._n_streamed - 1, 0)
  610|         self.emit(
  611|             Kind.PROGRESS,
  612|             ReasonCode.HEARTBEAT,
  613|             bar_index=stream_i if (bar_index is None or bar_index <= 0) else bar_index,
  614|             timestamp=timestamp,
  615|             crt_state=crt_state,
  616|             action="progress",
  617|             force=True,
  618|             extra={
  619|                 "stream_ordinal": stream_i,
  620|                 "candle_index_field": bar_index,
  621|             },
  622|         )

### training.bar_semantic_tracker:BarSemanticTracker.on_sweep_candidate  (src/training/bar_semantic_tracker.py:501-517)
  501|     def on_sweep_candidate(
  502|         self,
  503|         *,
  504|         bar_index: int,
  505|         timestamp: Any,
  506|         crt_state: Optional[str],
  507|         direction: Optional[str],
  508|     ) -> None:
  509|         self.emit(
  510|             Kind.SWEEP_CANDIDATE,
  511|             ReasonCode.SWEEP_DETECTED,
  512|             bar_index=bar_index,
  513|             timestamp=timestamp,
  514|             crt_state=crt_state,
  515|             direction=direction,
  516|             action="evaluate_label",
  517|         )

### training.bar_semantic_tracker:BarSemanticTracker.on_label_skip  (src/training/bar_semantic_tracker.py:519-540)
  519|     def on_label_skip(
  520|         self,
  521|         reason: ReasonCode,
  522|         *,
  523|         bar_index: int,
  524|         timestamp: Any,
  525|         crt_state: Optional[str] = None,
  526|         direction: Optional[str] = None,
  527|         extra: Optional[dict] = None,
  528|     ) -> None:
  529|         self._skip_counts[reason.value] += 1
  530|         kind = Kind.HOLDOUT if reason == ReasonCode.IN_HOLDOUT_WINDOW else Kind.LABEL_SKIPPED
  531|         self.emit(
  532|             kind,
  533|             reason,
  534|             bar_index=bar_index,
  535|             timestamp=timestamp,
  536|             crt_state=crt_state,
  537|             direction=direction,
  538|             action="skip",
  539|             extra=extra,
  540|         )

### training.bar_semantic_tracker:BarSemanticTracker.on_label_accepted  (src/training/bar_semantic_tracker.py:542-575)
  542|     def on_label_accepted(
  543|         self,
  544|         *,
  545|         bar_index: int,
  546|         timestamp: Any,
  547|         crt_state: Optional[str],
  548|         direction: str,
  549|         y_rr: float,
  550|         rr_gross: float,
  551|         exit_reason: str,
  552|         entry: float,
  553|         atr_abs: float,
  554|         sl_atr_mult: float,
  555|         tp_atr_mult: float,
  556|     ) -> None:
  557|         self._n_units += 1
  558|         self.emit(
  559|             Kind.LABEL_ACCEPTED,
  560|             ReasonCode.LABEL_OK,
  561|             bar_index=bar_index,
  562|             timestamp=timestamp,
  563|             crt_state=crt_state,
  564|             direction=direction,
  565|             action="label",
  566|             extra={
  567|                 "y_rr": y_rr,
  568|                 "rr_gross": rr_gross,
  569|                 "exit_reason": exit_reason,
  570|                 "entry": entry,
  571|                 "atr_abs": atr_abs,
  572|                 "sl_atr_mult": sl_atr_mult,
  573|                 "tp_atr_mult": tp_atr_mult,
  574|             },
  575|         )

### training.bar_semantic_tracker:BarSemanticTracker.on_crt_exception  (src/training/bar_semantic_tracker.py:577-596)
  577|     def on_crt_exception(
  578|         self,
  579|         *,
  580|         bar_index: int,
  581|         timestamp: Any,
  582|         error: BaseException,
  583|     ) -> None:
  584|         self._skip_counts[ReasonCode.CRT_ERROR.value] += 1
  585|         self.emit(
  586|             Kind.CRT_EXCEPTION,
  587|             ReasonCode.CRT_ERROR,
  588|             bar_index=bar_index,
  589|             timestamp=timestamp,
  590|             action="skip",
  591|             extra={
  592|                 "error_type": type(error).__name__,
  593|                 "error_msg": str(error)[:300],
  594|             },
  595|             force=True,
  596|         )
STUBS (callees outside this flow - signature + first docstring line only)
- training.bar_semantic_tracker:BarSemanticTracker.emit  src/training/bar_semantic_tracker.py:338  `def emit(`  - Write one semantic event. Returns the event dict.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET C-0184 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0184 (tier C) - root training.bar_semantic_tracker:BarSemanticTracker.close
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.bar_semantic_tracker] (authority: src/training/bar_semantic_tracker.py module docstring)
  - Versioned, append-only bar-level semantic journal. kind and reason_code are closed enums per SCHEMA_VERSION (no free-text codes mid-run). Default mode writes interesting bars fully; the journal is for later LLM explanation without re-deriving CRT state.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BarSemanticTracker.close -> BarSemanticTracker.emit -> _render_narrative -> _utc_now -> _default_action -> BarSemanticTracker.summary
- Called from: training.bar_semantic_tracker:BarSemanticTracker._maybe_heartbeat, training.bar_semantic_tracker:BarSemanticTracker.on_crt_exception, training.bar_semantic_tracker:BarSemanticTracker.on_label_accepted, training.bar_semantic_tracker:BarSemanticTracker.on_label_skip, training.bar_semantic_tracker:BarSemanticTracker.on_streamed_bar

CODE (only these functions are under review; STUBS are context only)
### training.bar_semantic_tracker:BarSemanticTracker.close  (src/training/bar_semantic_tracker.py:294-314)
  294|     def close(self) -> dict:
  295|         if not self._closed:
  296|             self.emit(
  297|                 Kind.PHASE_END,
  298|                 ReasonCode.PHASE_COMPLETE,
  299|                 bar_index=self._n_streamed - 1 if self._n_streamed else -1,
  300|                 timestamp=None,
  301|                 extra={
  302|                     "phase": self.phase,
  303|                     "n_streamed": self._n_streamed,
  304|                     "n_units": self._n_units,
  305|                     "n_skips": int(sum(self._skip_counts.values())),
  306|                     "elapsed_s": time.perf_counter() - self._t0,
  307|                 },
  308|             )
  309|             if self._fh is not None:
  310|                 self._fh.flush()
  311|                 self._fh.close()
  312|                 self._fh = None
  313|             self._closed = True
  314|         return self.summary()

### training.bar_semantic_tracker:BarSemanticTracker.emit  (src/training/bar_semantic_tracker.py:338-440)
  338|     def emit(
  339|         self,
  340|         kind: Kind,
  341|         reason: ReasonCode,
  342|         *,
  343|         bar_index: int,
  344|         timestamp: Any,
  345|         crt_state: Optional[str] = None,
  346|         crt_state_prev: Optional[str] = None,
  347|         crt_event: Optional[str] = None,
  348|         direction: Optional[str] = None,
  349|         action: Optional[str] = None,
  350|         extra: Optional[dict[str, Any]] = None,
  351|         force: bool = False,
  352|     ) -> dict:
  353|         """Write one semantic event. Returns the event dict."""
  354|         if self._closed or self._fh is None:
  355|             raise RuntimeError("BarSemanticTracker is closed")
  356| 
  357|         elapsed = time.perf_counter() - self._t0
  358|         rate = (self._n_streamed / elapsed) if elapsed > 0 and self._n_streamed else 0.0
  359|         remaining = max(self.total_bars - self._n_streamed, 0)
  360|         eta = (remaining / rate) if rate > 0 else 0.0
  361|         pct = (
  362|             100.0 * self._n_streamed / self.total_bars if self.total_bars > 0 else 0.0
  363|         )
  364| 
  365|         fields: dict[str, Any] = {
  366|             "phase": self.phase,
  367|             "instrument": self.instrument,
  368|             "run_id": self.run_id,
  369|             "bar_index": bar_index,
  370|             "total_bars": self.total_bars,
  371|             "timestamp": str(timestamp) if timestamp is not None else None,
  372|             "pct": pct,
  373|             "rate_bps": rate,
  374|             "eta_s": eta,
  375|             "n_units": self._n_units,
  376|             "n_streamed": self._n_streamed,
  377|             "n_skips": int(sum(self._skip_counts.values())),
  378|             "elapsed_s": elapsed,
  379|             "crt_state": crt_state,
  380|             "crt_state_prev": crt_state_prev if crt_state_prev is not None else self._last_state,
  381|             "crt_event": crt_event,
  382|             "direction": direction,
  383|         }
  384|         if extra:
  385|             fields.update(extra)
  386| 
  387|         narrative = _render_narrative(reason, fields)
  388| 
  389|         event = {
  390|             "schema_version": SCHEMA_VERSION,
  391|             "tracker_id": TRACKER_ID,
  392|             "run_id": self.run_id,
  393|             "instrument": self.instrument,
  394|             "phase": self.phase,
  395|             "wall_utc": _utc_now(),
  396|             "kind": kind.value,
  397|             "reason_code": reason.value,
  398|             "bar_index": bar_index,
  399|             "timestamp": str(timestamp) if timestamp is not None else None,
  400|             "crt_state_prev": fields.get("crt_state_prev"),
  401|             "crt_state": crt_state,
  402|             "crt_event": crt_event,
  403|             "direction": direction,
  404|             "action": action or _default_action(kind),
  405|             "narrative": narrative,
  406|             "progress": {
  407|                 "n_streamed": self._n_streamed,
  408|                 "total_bars": self.total_bars,
  409|                 "pct": round(pct, 3),
  410|                 "rate_bars_per_s": round(rate, 3),
  411|                 "eta_s": round(eta, 1),
  412|                 "n_units": self._n_units,
  413|                 "elapsed_s": round(elapsed, 2),
  414|             },
  415|             "payload": {k: v for k, v in (extra or {}).items() if k not in fields},
  416|         }
  417|         # Keep payload copy of label fields when present
  418|         for k in (
  419|             "y_rr", "rr_gross", "exit_reason", "entry", "atr_abs",
  420|             "score", "expected_rr", "warmup_n", "holdout_start",
  421|             "exit_model", "error_type", "error_msg", "note",
  422|             "sl_atr_mult", "tp_atr_mult",
  423|         ):
  424|             if k in fields and fields[k] is not None and k not in event["payload"]:
  425|                 event["payload"][k] = fields[k]
  426| 
  427|         line = json.dumps(event, default=str, ensure_ascii=False)
  428|         self._fh.write(line + "\n")
  429|         self._n_events += 1
  430|         self._kind_counts[kind.value] += 1
  431| 
  432|         # Heartbeat kinds also go to stdout (operator visibility)
  433|         if kind in (Kind.PROGRESS, Kind.PHASE_START, Kind.PHASE_END, Kind.NOTE):
  434|             print(f"[BAR_SEM] {narrative}", flush=True)
  435|         elif kind in (Kind.LABEL_ACCEPTED, Kind.CRT_EXCEPTION) or force:
  436|             print(f"[BAR_SEM] {narrative}", flush=True)
  437| 
  438|         if crt_state is not None:
  439|             self._last_state = crt_state
  440|         return event

### training.bar_semantic_tracker:_render_narrative  (src/training/bar_semantic_tracker.py:187-230)
  187| def _render_narrative(reason: ReasonCode, fields: dict[str, Any]) -> str:
  188|     tmpl = _NARRATIVE_TEMPLATES.get(reason, "{reason_code}")
  189|     # Safe defaults so missing keys do not crash the journal
  190|     base: dict[str, Any] = {
  191|         "phase": "?",
  192|         "instrument": "?",
  193|         "run_id": "?",
  194|         "bar_index": -1,
  195|         "total_bars": 0,
  196|         "timestamp": "?",
  197|         "pct": 0.0,
  198|         "rate_bps": 0.0,
  199|         "eta_s": 0.0,
  200|         "n_units": 0,
  201|         "n_streamed": 0,
  202|         "n_skips": 0,
  203|         "elapsed_s": 0.0,
  204|         "warmup_n": 0,
  205|         "crt_state": "?",
  206|         "crt_state_prev": "?",
  207|         "event_clause": "",
  208|         "direction": "?",
  209|         "holdout_start": "?",
  210|         "exit_model": "?",
  211|         "error_type": "?",
  212|         "error_msg": "?",
  213|         "y_rr": 0.0,
  214|         "rr_gross": 0.0,
  215|         "exit_reason": "?",
  216|         "entry": 0.0,
  217|         "atr_abs": 0.0,
  218|         "score": 0.0,
  219|         "expected_rr": 0.0,
  220|         "note": "",
  221|         "reason_code": reason.value,
  222|     }
  223|     base.update({k: v for k, v in fields.items() if v is not None})
  224|     # event_clause convenience
  225|     if base.get("crt_event"):
  226|         base["event_clause"] = f", crt_event={base['crt_event']}"
  227|     try:
  228|         return tmpl.format(**base)
  229|     except Exception:
  230|         return f"{reason.value}: { {k: base.get(k) for k in ('bar_index','timestamp','crt_state')} }"

### training.bar_semantic_tracker:_default_action  (src/training/bar_semantic_tracker.py:625-641)
  625| def _default_action(kind: Kind) -> str:
  626|     return {
  627|         Kind.PHASE_START: "lifecycle",
  628|         Kind.PHASE_END: "lifecycle",
  629|         Kind.PROGRESS: "progress",
  630|         Kind.WARMUP: "skip",
  631|         Kind.CRT_TICK: "observe",
  632|         Kind.STATE_TRANSITION: "observe",
  633|         Kind.SWEEP_CANDIDATE: "evaluate_label",
  634|         Kind.LABEL_ACCEPTED: "label",
  635|         Kind.LABEL_SKIPPED: "skip",
  636|         Kind.HOLDOUT: "skip",
  637|         Kind.CRT_EXCEPTION: "skip",
  638|         Kind.FEATURE_MISS: "skip",
  639|         Kind.EVAL_SCORE: "score",
  640|         Kind.NOTE: "note",
  641|     }.get(kind, "observe")

### training.bar_semantic_tracker:BarSemanticTracker.summary  (src/training/bar_semantic_tracker.py:316-335)
  316|     def summary(self) -> dict:
  317|         elapsed = time.perf_counter() - self._t0
  318|         return {
  319|             "schema_version": SCHEMA_VERSION,
  320|             "tracker_id": TRACKER_ID,
  321|             "run_id": self.run_id,
  322|             "instrument": self.instrument,
  323|             "path": str(self.path).replace("\\", "/"),
  324|             "phase": self.phase,
  325|             "n_streamed": self._n_streamed,
  326|             "n_units": self._n_units,
  327|             "n_events": self._n_events,
  328|             "skip_counts": dict(self._skip_counts),
  329|             "kind_counts": dict(self._kind_counts),
  330|             "elapsed_s": elapsed,
  331|             "rate_bars_per_s": (self._n_streamed / elapsed) if elapsed > 0 else 0.0,
  332|             "every_bar": self.every_bar,
  333|             "heartbeat_every": self.heartbeat_every,
  334|             "total_bars": self.total_bars,
  335|         }
TRIVIAL (omitted, <= 4 lines): _utc_now

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET C-0185 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0185 (tier C) - root training.evaluator:GaussianEvalResult.print
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.evaluator] (authority: src/training/evaluator.py module docstring)
  - Model evaluation: accuracy, confidence buckets, score-outcome calibration. The selection composite weights high-confidence bucket win rates more than raw accuracy (you only trade when confidence is high). evaluate_gaussian evaluates a GaussianNBModel against raw paired data.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianEvalResult.print -> should_update [i] -> EvalResult.print [i] -> evaluate [i] -> _composite_score
- Called from: scripts.training.phase5_calibration:run_tradenet_training

CODE (only these functions are under review; STUBS are context only)
### training.evaluator:GaussianEvalResult.print  (src/training/evaluator.py:47-69)
   47|     def print(self, label: str = "", reporter=None) -> None:
   48|         """
   49|         Print evaluation summary.
   50| 
   51|         Parameters
   52|         ----------
   53|         label    : optional tag shown in the header
   54|         reporter : optional InsightReporter — if provided, generates LLM narrative
   55|                    in addition to the static table output
   56|         """
   57|         tag = f" [{label}]" if label else ""
   58|         print(f"\n  GaussianEval{tag}  n={self.n_samples}")
   59|         print(f"  corr(expected_rr, pnl_rr): {self.corr_expected_rr:+.4f}")
   60|         print(f"  Calibration error:          {self.calibration_error:+.4f}")
   61|         print(f"  Mean expected_rr:           {self.mean_expected_rr:.4f}")
   62|         print(f"  Mean actual_rr:             {self.mean_actual_rr:.4f}")
   63|         print(f"  Class distribution:         {self.class_distribution}")
   64|         print()
   65|         if reporter is not None:
   66|             try:
   67|                 reporter.eval_report(self, model_type=f"Gaussian{tag}")
   68|             except Exception as e:
   69|                 log.debug(f"GaussianEvalResult.print: reporter error (non-fatal): {e}")

### training.evaluator:should_update  (src/training/evaluator.py:146-204)
  146| def should_update(
  147|     ml_metrics: dict,
  148|     gaussian_metrics: dict,
  149|     corr_margin: float = 0.02,
  150| ) -> tuple[bool, str]:
  151|     """
  152|     Safe ML → Gaussian update gate.
  153| 
  154|     ML is accepted ONLY IF:
  155|       1. ml_corr > gaussian_corr + margin (statistically better)
  156|       2. ml_calibration_error < gaussian_calibration_error
  157|       3. Both correlations are well-defined (n >= 3)
  158| 
  159|     Parameters
  160|     ----------
  161|     ml_metrics       : dict with keys corr_expected_rr, calibration_error
  162|     gaussian_metrics : dict with keys corr_expected_rr, calibration_error
  163|     corr_margin      : minimum improvement required (default 0.02)
  164| 
  165|     Returns
  166|     -------
  167|     (should_update: bool, reason: str)
  168|     """
  169|     ml_corr    = ml_metrics.get("corr_expected_rr",  0.0)
  170|     ml_cal     = ml_metrics.get("calibration_error",  1.0)
  171|     gauss_corr = gaussian_metrics.get("corr_expected_rr", 0.0)
  172|     gauss_cal  = gaussian_metrics.get("calibration_error", 1.0)
  173| 
  174|     corr_better = ml_corr > gauss_corr + corr_margin
  175|     cal_better  = ml_cal  < gauss_cal
  176| 
  177|     if corr_better and cal_better:
  178|         reason = (
  179|             f"ML approved: corr {gauss_corr:+.4f} → {ml_corr:+.4f} "
  180|             f"(+{ml_corr - gauss_corr:.4f} > margin={corr_margin}) "
  181|             f"AND calibration {gauss_cal:.4f} → {ml_cal:.4f}"
  182|         )
  183|         return True, reason
  184|     elif corr_better and not cal_better:
  185|         reason = (
  186|             f"ML BLOCKED: corr improvement passes ({ml_corr:+.4f} > "
  187|             f"{gauss_corr:+.4f} + {corr_margin}) BUT calibration worsened "
  188|             f"({ml_cal:.4f} > {gauss_cal:.4f})"
  189|         )
  190|         return False, reason
  191|     elif cal_better and not corr_better:
  192|         reason = (
  193|             f"ML BLOCKED: calibration improved ({ml_cal:.4f} < {gauss_cal:.4f}) "
  194|             f"BUT correlation gain insufficient "
  195|             f"({ml_corr:+.4f} - {gauss_corr:+.4f} = {ml_corr - gauss_corr:.4f} < {corr_margin})"
  196|         )
  197|         return False, reason
  198|     else:
  199|         reason = (
  200|             f"ML BLOCKED: no improvement — "
  201|             f"corr {gauss_corr:+.4f} → {ml_corr:+.4f}, "
  202|             f"calibration {gauss_cal:.4f} → {ml_cal:.4f}"
  203|         )
  204|         return False, reason

### training.evaluator:EvalResult.print  (src/training/evaluator.py:220-253)
  220|     def print(self, label: str = "", reporter=None) -> None:
  221|         """
  222|         Print evaluation summary.
  223| 
  224|         Parameters
  225|         ----------
  226|         label    : optional tag shown in the header
  227|         reporter : optional InsightReporter — if provided, generates LLM narrative
  228|         """
  229|         tag = f" [{label}]" if label else ""
  230|         print(f"\n  Eval{tag}  n={self.n_samples}")
  231|         print(f"  Accuracy:  {self.accuracy:.4f}")
  232|         print(f"  Precision: {self.precision:.4f}")
  233|         print(f"  Recall:    {self.recall:.4f}")
  234|         print(f"  Composite: {self.composite_score:.4f}")
  235|         print(f"  Confidence buckets:")
  236|         for bucket_label, stats in self.bucket_stats.items():
  237|             wr = stats.get("win_rate")
  238|             wr_str = f"{wr:.3f}" if wr is not None else "  N/A"
  239|             print(f"    {bucket_label}  count={stats['count']:>4}  win_rate={wr_str}")
  240|         print()
  241|         if reporter is not None:
  242|             eval_dict = {
  243|                 "n_samples":          self.n_samples,
  244|                 "corr_expected_rr":   self.composite_score,
  245|                 "calibration_error":  1.0 - self.accuracy,
  246|                 "mean_expected_rr":   self.composite_score,
  247|                 "mean_actual_rr":     self.accuracy,
  248|                 "class_distribution": self.bucket_stats,
  249|             }
  250|             try:
  251|                 reporter.eval_report(eval_dict, model_type=f"ML{tag}")
  252|             except Exception as e:
  253|                 log.debug(f"EvalResult.print: reporter error (non-fatal): {e}")

### training.evaluator:evaluate  (src/training/evaluator.py:260-328)
  260| def evaluate(
  261|     model,
  262|     X: list[list[float]],
  263|     y: list[int],
  264|     threshold: float = 0.5,
  265| ) -> EvalResult:
  266|     """
  267|     Evaluate a trained TradeNet on held-out validation data.
  268| 
  269|     Parameters
  270|     ----------
  271|     model     : trained model (eval mode)
  272|     X         : feature vectors (validation set — future data only)
  273|     y         : ground-truth labels
  274|     threshold : decision threshold for binary predictions
  275| 
  276|     Returns
  277|     -------
  278|     EvalResult
  279|     """
  280|     import torch
  281| 
  282|     model.eval()
  283|     X_t = torch.tensor(X, dtype=torch.float32)
  284|     y_arr = list(y)
  285| 
  286|     with torch.no_grad():
  287|         preds_raw = model(X_t).numpy().flatten().tolist()
  288| 
  289|     n = len(preds_raw)
  290|     pred_labels = [1 if p >= threshold else 0 for p in preds_raw]
  291| 
  292|     # ── Accuracy ──────────────────────────────────────────────────────────────
  293|     correct  = sum(pl == yl for pl, yl in zip(pred_labels, y_arr))
  294|     accuracy = correct / n if n > 0 else 0.0
  295| 
  296|     # ── Precision / Recall ────────────────────────────────────────────────────
  297|     tp = sum(pl == 1 and yl == 1 for pl, yl in zip(pred_labels, y_arr))
  298|     fp = sum(pl == 1 and yl == 0 for pl, yl in zip(pred_labels, y_arr))
  299|     fn = sum(pl == 0 and yl == 1 for pl, yl in zip(pred_labels, y_arr))
  300|     precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
  301|     recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
  302| 
  303|     # ── Confidence buckets ────────────────────────────────────────────────────
  304|     bucket_stats: dict[str, dict] = {}
  305|     for lo, hi, label in CONFIDENCE_BUCKETS:
  306|         bucket = [
  307|             yl for p, yl in zip(preds_raw, y_arr)
  308|             if lo <= p < hi
  309|         ]
  310|         if bucket:
  311|             bucket_stats[label] = {
  312|                 "count":    len(bucket),
  313|                 "win_rate": sum(bucket) / len(bucket),
  314|             }
  315|         else:
  316|             bucket_stats[label] = {"count": 0, "win_rate": None}
  317| 
  318|     # ── Composite score (trading-weighted) ────────────────────────────────────
  319|     composite = _composite_score(accuracy, bucket_stats)
  320| 
  321|     return EvalResult(
  322|         n_samples       = n,
  323|         accuracy        = accuracy,
  324|         precision       = precision,
  325|         recall          = recall,
  326|         bucket_stats    = bucket_stats,
  327|         composite_score = composite,
  328|     )

### training.evaluator:_composite_score  (src/training/evaluator.py:335-348)
  335| def _composite_score(accuracy: float, bucket_stats: dict) -> float:
  336|     """
  337|     Weighted score that rewards high-confidence bucket accuracy.
  338|     Trading only happens at high confidence — overall accuracy is secondary.
  339| 
  340|     Weights:
  341|       40% overall accuracy
  342|       30% win_rate in [0.70-0.80] bucket
  343|       30% win_rate in [0.80-1.00] bucket
  344|     """
  345|     wr_high  = bucket_stats.get("0.70-0.80", {}).get("win_rate") or 0.0
  346|     wr_elite = bucket_stats.get("0.80-1.00", {}).get("win_rate") or 0.0
  347| 
  348|     return (0.40 * accuracy) + (0.30 * wr_high) + (0.30 * wr_elite)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.insight_reporter:InsightReporter.eval_report  src/config_layer/insight_reporter.py:201  `def eval_report(`  - Narrate a model evaluation result.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.

