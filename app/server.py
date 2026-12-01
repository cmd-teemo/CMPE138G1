import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
from urllib.parse import urlsplit

from .bigquery import BigQueryError
from .service import Service

STATIC = Path(__file__).parent / "static"


def create_server(project=None, port=8000, service=None):
    service = service if service is not None else Service(project)
    csrf = secrets.token_urlsafe(32)
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def send(self, value, status=200, content_type="application/json; charset=utf-8"):
            content = json.dumps(value).encode() if isinstance(value, (dict, list)) else value
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(content)

        def trusted_host(self):
            if self.headers.get("Host") not in hosts:
                self.send({"error": "Use the localhost address printed in the terminal"}, 403)
                return False
            return True

        def do_GET(self):
            if not self.trusted_host():
                return
            path = urlsplit(self.path).path
            if path == "/api/config":
                return self.send({**service.config(), "csrf": csrf})
            files = {"/": ("index.html", "text/html; charset=utf-8"),
                     "/style.css": ("style.css", "text/css; charset=utf-8"),
                     "/app.js": ("app.js", "text/javascript; charset=utf-8")}
            if path in files:
                name, mime = files[path]
                return self.send((STATIC / name).read_bytes(), content_type=mime)
            self.send({"error": "Not found"}, 404)

        def do_POST(self):
            if not self.trusted_host():
                return
            origin = self.headers.get("Origin")
            if origin and origin not in {"http://" + host for host in hosts}:
                return self.send({"error": "Request origin rejected"}, 403)
            if not hmac.compare_digest(self.headers.get("X-CSRF-Token", ""), csrf):
                return self.send({"error": "Refresh the page before continuing"}, 403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16384:
                    raise ValueError("Invalid request size")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object")
                routes = {
                    "/api/estimate": lambda: service.query(data),
                    "/api/query": lambda: service.query(data, execute=True),
                    "/api/refresh": service.refresh,
                    "/api/reset": lambda: service.reset(data.get("confirmation")),
                    "/api/tables": lambda: {"tables": service.configured().table_details()},
                    "/api/product": lambda: service.product(data),
                    "/api/product/update": lambda: service.update_product(data),
                    "/api/order/delete": lambda: service.delete_order(data),
                }
                operation = routes.get(urlsplit(self.path).path)
                if operation is None:
                    return self.send({"error": "Not found"}, 404)
                self.send(operation())
            except (ValueError, TypeError, KeyError) as exc:
                self.send({"error": str(exc)}, 400)
            except BigQueryError as exc:
                self.send({"error": str(exc)}, 409)
            except Exception:
                self.send({"error": "Unexpected server error; check the terminal"}, 500)
                import traceback
                traceback.print_exc()

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    hosts = {f"127.0.0.1:{server.server_port}", f"localhost:{server.server_port}"}
    return server


def serve(project=None, port=8000):
    server = create_server(project, port)
    print(f"Cymbal Pets: http://127.0.0.1:{server.server_port}", flush=True)
    print(f"Project: {project or 'not configured (use --project YOUR_PROJECT_ID)'} | Dataset: cmpe138_project | US", flush=True)
    print("Press Ctrl+C to stop. Google Cloud charges apply to executed jobs.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
