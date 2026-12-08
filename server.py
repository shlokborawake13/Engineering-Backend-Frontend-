"""Minimal stdlib HTTP server exposing the jobfeed search API and frontend."""
import json
import os
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from jobfeed.feed import load, search

ROOT_DIR = Path(__file__).resolve().parent
DATA_PATH = ROOT_DIR / "data" / "jobs.json"
INDEX_PATH = ROOT_DIR / "index.html"
CONFIG_PATH = ROOT_DIR / "config.js"


def _parse_bool(value, default=True):
    if value is None:
        return default
    v = value.strip().lower()
    if v in {"false", "0", "no", "off"}:
        return False
    if v in {"true", "1", "yes", "on"}:
        return True
    return default


def make_handler(jobs):
    """Create a request handler class bound to an in-memory jobs list."""
    applications = []
    applications_lock = threading.Lock()

    class JobFeedHandler(BaseHTTPRequestHandler):
        def _send_cors_headers(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, status, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, path, content_type):
            if not path.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return
            body = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self._send_cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self.send_response(HTTPStatus.NO_CONTENT)
            self._send_cors_headers()
            self.end_headers()

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path
            params = parse_qs(parsed.query)

            if path == "/jobs":
                city = params.get("city", [None])[0]
                role_contains = params.get("q", params.get("role_contains", [None]))[0]
                fresher_raw = params.get("fresher_only", [None])[0]
                fresher_only = _parse_bool(fresher_raw, default=True)
                results = search(
                    jobs,
                    city=city,
                    role_contains=role_contains,
                    fresher_only=fresher_only,
                )
                self._send_json(HTTPStatus.OK, results)
                return

            if path == "/cities":
                fresher_raw = params.get("fresher_only", [None])[0]
                fresher_only = _parse_bool(fresher_raw, default=True)
                cities = sorted({j["city"] for j in search(jobs, fresher_only=fresher_only) if j.get("city")})
                self._send_json(HTTPStatus.OK, cities)
                return

            if path == "/health":
                self._send_json(HTTPStatus.OK, {"status": "ok"})
                return

            if path in {"/", "/index.html"}:
                self._send_file(INDEX_PATH, "text/html; charset=utf-8")
                return

            if path == "/config.js":
                self._send_file(CONFIG_PATH, "application/javascript; charset=utf-8")
                return

            if path == "/data/jobs.json":
                self._send_file(DATA_PATH, "application/json; charset=utf-8")
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self):
            parsed = urlparse(self.path)
            if parsed.path != "/apply":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length"})
                return

            if length <= 0 or length > 65536:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request body size"})
                return

            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON"})
                return

            if not isinstance(payload, dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON object required"})
                return

            job_id = str(payload.get("job_id") or "").strip()
            name = str(payload.get("name") or "").strip()
            email = str(payload.get("email") or "").strip()
            if not job_id or not name or "@" not in email:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "job_id, name, and a valid email are required"},
                )
                return

            with applications_lock:
                app_record = {
                    "application_id": f"APP-{len(applications) + 1:03d}",
                    "status": "submitted",
                    "submitted_at": datetime.now(timezone.utc).isoformat(),
                    "job_id": job_id,
                    "title": str(payload.get("title") or "").strip(),
                    "company": str(payload.get("company") or "").strip(),
                    "city": str(payload.get("city") or "").strip(),
                    "name": name,
                    "email": email,
                    "phone": str(payload.get("phone") or "").strip(),
                    "portfolio_url": str(payload.get("portfolio_url") or "").strip(),
                    "note": str(payload.get("note") or "").strip(),
                }
                applications.append(app_record)

            self._send_json(HTTPStatus.CREATED, app_record)

        def log_message(self, format, *args):
            super().log_message(format, *args)

    return JobFeedHandler


def create_server(host="0.0.0.0", port=None, data_path=DATA_PATH):
    if port is None:
        port = int(os.environ.get("PORT", "8000"))
    jobs = load(str(data_path))
    return ThreadingHTTPServer((host, port), make_handler(jobs))


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    server = create_server(host=host, port=port)
    print(f"Serving job feed on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
