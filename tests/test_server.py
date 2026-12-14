import json
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from fplab import spec, synthetic
from fplab.server import make_server


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "t.sqlite3"
        cls.httpd = make_server("127.0.0.1", 0, cls.db)
        cls.httpd.store.add_many(synthetic.generate(60, seed=1), "synthetic")
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.attrs = synthetic.generate(1, seed=99)[0]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.httpd.store.close()
        cls.tmp.cleanup()

    def req(self, path, body=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(self.base + path, data=data, method="POST" if data is not None else "GET",
                                   headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def submit(self, **overrides):
        body = {"consent": True, "consent_version": spec.load_spec()["consent_version"], "attributes": dict(self.attrs)}
        body.update(overrides)
        return self.req("/api/submit", body)

    def test_static_files_and_headers(self):
        status, headers, body = self.req("/")
        self.assertEqual(status, 200)
        self.assertIn(b"FingerprintLab", body)
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertNotIn("Set-Cookie", headers)
        for path in ("/spec.json", "/js/app.js", "/css/app.css", "/vendor/fingerprintjs-3.4.2.js"):
            self.assertEqual(self.req(path)[0], 200, path)

    def test_bad_content_length(self):
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.httpd.server_address[1], timeout=5)
        conn.putrequest("POST", "/api/submit")
        conn.putheader("Content-Length", "abc")
        conn.endheaders()
        resp = conn.getresponse()
        self.assertEqual(resp.status, 400)
        conn.close()

    def test_unknown_routes(self):
        self.assertEqual(self.req("/api/nope", {"a": 1})[0], 404)
        self.assertEqual(self.req("/does-not-exist.html")[0], 404)

    def test_path_traversal_blocked(self):
        for path in ("/../fplab/server.py", "/%2e%2e/fplab/server.py", "/..%2f..%2fetc/passwd"):
            self.assertEqual(self.req(path)[0], 404, path)

    def test_summary_and_tables(self):
        status, _, body = self.req("/api/summary?source=synthetic")
        self.assertEqual(status, 200)
        s = json.loads(body)
        self.assertEqual(s["n"], 60)
        self.assertEqual(len(s["attributes"]), len(spec.attribute_keys()))
        self.assertEqual([p["profile"] for p in s["profiles"]], [p["key"] for p in spec.profiles()])
        status, _, body = self.req("/api/tables?source=synthetic")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["n"], 60)
        self.assertEqual(self.req("/api/summary?source=evil")[0], 400)

    def test_consent_is_required(self):
        self.assertEqual(self.submit(consent=False)[0], 400)
        self.assertEqual(self.submit(consent="yes")[0], 400)
        body = {"consent_version": spec.load_spec()["consent_version"], "attributes": self.attrs}
        self.assertEqual(self.req("/api/submit", body)[0], 400)
        self.assertEqual(self.submit(consent_version="old")[0], 400)

    def test_validation(self):
        bad = dict(self.attrs, extra="x")
        self.assertEqual(self.submit(attributes=bad)[0], 400)
        missing = dict(self.attrs)
        missing.pop("canvas")
        self.assertEqual(self.submit(attributes=missing)[0], 400)
        self.assertEqual(self.submit(attributes=dict(self.attrs, canvas=5))[0], 400)
        self.assertEqual(self.submit(attributes=dict(self.attrs, canvas="x" * 600))[0], 400)
        self.assertEqual(self.submit(attributes=dict(self.attrs, canvas=""))[0], 400)
        self.assertEqual(self.submit(attributes=dict(self.attrs, canvas="a\nuserAgent=x"))[0], 400)
        self.assertEqual(self.req("/api/submit", raw=b"not json")[0], 400)
        self.assertEqual(self.req("/api/submit", raw=b"[1, 2]")[0], 400)
        self.assertEqual(self.req("/api/submit", raw=b"x" * (70 * 1024))[0], 400)

    def test_submit_then_delete(self):
        status, _, body = self.submit()
        self.assertEqual(status, 201)
        res = json.loads(body)
        self.assertEqual(res["fp_id"], spec.fingerprint_id(self.attrs))
        code = res["deletion_code"]
        s = json.loads(self.req("/api/summary?source=real")[2])
        self.assertGreaterEqual(s["n"], 1)
        # nothing but attributes, time, source, hashes is stored
        con = sqlite3.connect(self.db)
        cols = [r[1] for r in con.execute("PRAGMA table_info(visits)")]
        self.assertEqual(cols, ["id", "created_at", "source", "fp_id", "attributes", "consent_version", "delete_hash"])
        self.assertEqual(con.execute("SELECT COUNT(*) FROM visits WHERE delete_hash = ?", (code,)).fetchone()[0], 0)
        con.close()
        self.assertEqual(json.loads(self.req("/api/delete", {"deletion_code": "wrong"})[2])["deleted"], 0)
        self.assertEqual(json.loads(self.req("/api/delete", {"deletion_code": code})[2])["deleted"], 1)
        self.assertEqual(json.loads(self.req("/api/delete", {"deletion_code": code})[2])["deleted"], 0)


if __name__ == "__main__":
    unittest.main()
