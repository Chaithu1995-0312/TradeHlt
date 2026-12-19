"""Local, read-only HTTP monitor. No commands, file browsing, or model invocation."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .monitor_data import run_index, run_detail, demo_data

ASSETS = {"/":("monitor.html","text/html; charset=utf-8"),
          "/monitor.css":("monitor.css","text/css; charset=utf-8"),
          "/monitor.js":("monitor.js","text/javascript; charset=utf-8")}


def handler(root, demo=False):
    root = Path(root).resolve()
    preview = demo_data() if demo else None

    class MonitorHandler(BaseHTTPRequestHandler):
        def reply(self, status, data, mime):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy",
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("X-Frame-Options","DENY")
            self.end_headers()
            self.wfile.write(data)

        def json(self,status,value):
            self.reply(status,json.dumps(value,ensure_ascii=True,allow_nan=False).encode(),"application/json; charset=utf-8")

        def do_GET(self):
            # Bind only to IPv4 loopback and reject DNS-rebinding/cross-origin hosts.
            port = self.server.server_port
            hosts = (f"127.0.0.1:{port}",f"localhost:{port}")
            host = self.headers.get("Host")
            origin = self.headers.get("Origin")
            if host not in hosts or (origin and origin != "http://"+host):
                self.json(403,{"error":"Local monitor only"})
                return
            path = urlsplit(self.path)
            try:
                if path.path in ASSETS and not path.query:
                    name,mime = ASSETS[path.path]
                    self.reply(200,files("tradehlt_research").joinpath(name).read_bytes(),mime)
                elif path.path == "/api/overview" and not path.query:
                    self.json(200,preview[0] if preview else run_index(root))
                elif path.path == "/api/run":
                    query = parse_qs(path.query,strict_parsing=True,max_num_fields=1)
                    if set(query)!={"id"} or len(query["id"])!=1:
                        raise ValueError("Invalid run selector")
                    run = query["id"][0]
                    value = preview[1].get(run) if preview else run_detail(root,run)
                    self.json(200 if value else 404,value or {"error":"Run not found"})
                else:
                    self.json(404,{"error":"Not found"})
            except (ValueError,TypeError,KeyError,OSError,RuntimeError):
                self.json(400,{"error":"Record unavailable or invalid selector"})

        def do_POST(self):
            self.json(405,{"error":"Read-only monitor"})

        def log_message(self, *_):
            # Do not persist URLs or identifiers in HTTP access logs.
            pass

    return MonitorHandler


def serve(root, port=8765, demo=False):
    if type(port) is not int or not 1024<=port<=65535:
        raise ValueError("Select a monitor port in 1024..65535")
    with ThreadingHTTPServer(("127.0.0.1",port),handler(root,demo)) as server:
        print(f"TradeHlt Research Monitor: http://127.0.0.1:{port}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
