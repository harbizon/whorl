"""Small web server (Python standard library only).

Routes
  GET  /                      the web app (web/)
  GET  /api/health            {"ok": true}
  GET  /api/summary?source=   metrics for all | real | synthetic
  GET  /api/tables?source=    hashed frequency tables for local, in-browser comparison
  POST /api/submit            store one fingerprint; requires explicit consent
  POST /api/delete            delete a stored fingerprint with its deletion code

Privacy by design: the server never logs or stores IP addresses, sets no
cookies, and publishes only aggregates and hashed tables.
"""
import json
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import metrics, spec
from .storage import Store

MAX_BODY = 64 * 1024
MAX_REAL_ROWS = 20000  # protects the class dataset from being flooded
SOURCES = ("all", "real", "synthetic")

mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("application/json", ".json")


class Cache:
    def __init__(self):
        self._lock = threading.Lock()
        self._data = {}

    def get(self, key, version, compute):
        with self._lock:
            hit = self._data.get(key)
            if hit and hit[0] == version:
                return hit[1]
        value = compute()
        with self._lock:
            self._data[key] = (version, value)
        return value


def validate_submission(payload):
    """Return (attributes, error). Rejects anything without explicit consent."""
    if not isinstance(payload, dict):
        return None, "body must be a JSON object"
    if payload.get("consent") is not True:
        return None, "explicit consent is required"
    if payload.get("consent_version") != spec.load_spec()["consent_version"]:
        return None, "privacy notice version mismatch; reload the page"
    attrs = payload.get("attributes")
    if not isinstance(attrs, dict):
        return None, "attributes must be an object"
    keys = spec.attribute_keys()
    unknown = set(attrs) - set(keys)
    if unknown:
        return None, f"unknown attributes: {sorted(unknown)[:5]}"
    missing = [k for k in keys if k not in attrs]
    if missing:
        return None, f"missing attributes: {missing[:5]}"
    for k in keys:
        v = attrs[k]
        if not isinstance(v, str) or not v or len(v) > 512:
            return None, f"attribute {k} must be a non-empty string of at most 512 characters"
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in v):
            return None, f"attribute {k} contains control characters"
    return {k: attrs[k] for k in keys}, None


def make_handler(store, cache):
    class Handler(BaseHTTPRequestHandler):
        server_version = "FingerprintLab"
        sys_version = ""

        def log_message(self, fmt, *args):  # never log client IP addresses
            pass

        # ---- helpers -------------------------------------------------------------
        def _headers(self, status, ctype, length):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data:; style-src 'self'; "
                             "script-src 'self'; connect-src 'self'; frame-ancestors 'self'")
            self.end_headers()

        def _json(self, status, obj):
            body = json.dumps(obj, separators=(",", ":")).encode()
            self._headers(status, "application/json; charset=utf-8", len(body))
            self.wfile.write(body)

        def _source(self, query):
            src = parse_qs(query).get("source", ["all"])[0]
            return src if src in SOURCES else None

        def _body(self):
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return None
            if length <= 0 or length > MAX_BODY:
                return None
            try:
                return json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return None

        # ---- routes --------------------------------------------------------------
        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/api/health":
                return self._json(200, {"ok": True, "counts": store.counts()})
            if url.path in ("/api/summary", "/api/tables"):
                src = self._source(url.query)
                if not src:
                    return self._json(400, {"error": "source must be all, real or synthetic"})
                version = store.version()
                if url.path == "/api/summary":
                    data = cache.get(("summary", src), version, lambda: metrics.summarize(store.records(src)))
                    data = dict(data, source=src, counts=store.counts())
                else:
                    data = cache.get(("tables", src), version, lambda: metrics.lookup_tables(store.records(src)))
                return self._json(200, data)
            return self._static(url.path)

        def do_POST(self):
            url = urlparse(self.path)
            payload = self._body()
            if payload is None:
                return self._json(400, {"error": "invalid or too large JSON body"})
            if url.path == "/api/submit":
                attrs, err = validate_submission(payload)
                if err:
                    return self._json(400, {"error": err})
                if store.counts()["real"] >= MAX_REAL_ROWS:
                    return self._json(503, {"error": "the dataset is full; ask the organiser"})
                row_id, token = store.add(attrs, "real", spec.load_spec()["consent_version"])
                return self._json(201, {"stored": True, "fp_id": spec.fingerprint_id(attrs),
                                        "deletion_code": token})
            if url.path == "/api/delete":
                token = payload.get("deletion_code") if isinstance(payload, dict) else None
                if not isinstance(token, str) or not token:
                    return self._json(400, {"error": "deletion_code required"})
                return self._json(200, {"deleted": store.delete_by_token(token)})
            return self._json(404, {"error": "not found"})

        def _static(self, path):
            if path in ("", "/"):
                path = "/index.html"
            target = (spec.WEB_DIR / path.lstrip("/")).resolve()
            web_root = spec.WEB_DIR.resolve()
            if web_root not in target.parents or not target.is_file():
                return self._json(404, {"error": "not found"})
            data = target.read_bytes()
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith("json"):
                ctype += "; charset=utf-8"
            self._headers(200, ctype, len(data))
            self.wfile.write(data)

    return Handler


def make_server(host="127.0.0.1", port=8000, db_path=None):
    store = Store(db_path) if db_path else Store()
    httpd = ThreadingHTTPServer((host, port), make_handler(store, Cache()))
    httpd.store = store
    return httpd
