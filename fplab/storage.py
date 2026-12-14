"""SQLite storage. Only fingerprint attributes are stored: no IP address, no
cookies, no name. Each consenting visitor gets a random deletion code; only its
SHA-256 hash is kept, so the database alone cannot be used to delete or link."""
import json
import secrets
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from . import spec

DEFAULT_DB = spec.ROOT / "data" / "fingerprintlab.sqlite3"
SOURCES = ("real", "synthetic")

SCHEMA = """
CREATE TABLE IF NOT EXISTS visits (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT NOT NULL,
    source          TEXT NOT NULL CHECK (source IN ('real', 'synthetic')),
    fp_id           TEXT NOT NULL,
    attributes      TEXT NOT NULL,
    consent_version TEXT,
    delete_hash     TEXT
);
CREATE INDEX IF NOT EXISTS visits_source ON visits(source);
"""


class Store:
    def __init__(self, path=DEFAULT_DB):
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.executescript(SCHEMA)
        self._db.commit()

    def close(self):
        self._db.close()

    def add(self, attrs, source="real", consent_version=None):
        if source not in SOURCES:
            raise ValueError("bad source")
        keys = spec.attribute_keys()
        clean = {k: str(attrs.get(k, ""))[:512] for k in keys}
        token = secrets.token_urlsafe(12) if source == "real" else None
        with self._lock:
            cur = self._db.execute(
                "INSERT INTO visits (created_at, source, fp_id, attributes, consent_version, delete_hash) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (datetime.now(timezone.utc).isoformat(timespec="seconds"), source,
                 spec.fingerprint_id(clean, keys), json.dumps(clean, sort_keys=True), consent_version,
                 spec.sha256_hex(token) if token else None))
            self._db.commit()
        return cur.lastrowid, token

    def add_many(self, records, source="synthetic"):
        keys = spec.attribute_keys()
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        rows = []
        for r in records:
            clean = {k: str(r.get(k, ""))[:512] for k in keys}
            rows.append((now, source, spec.fingerprint_id(clean, keys), json.dumps(clean, sort_keys=True), None, None))
        with self._lock:
            self._db.executemany(
                "INSERT INTO visits (created_at, source, fp_id, attributes, consent_version, delete_hash) "
                "VALUES (?, ?, ?, ?, ?, ?)", rows)
            self._db.commit()
        return len(rows)

    def delete_by_token(self, token):
        with self._lock:
            cur = self._db.execute("DELETE FROM visits WHERE source = 'real' AND delete_hash = ?",
                                   (spec.sha256_hex(token),))
            self._db.commit()
        return cur.rowcount

    def clear(self, source):
        with self._lock:
            cur = self._db.execute("DELETE FROM visits WHERE source = ?", (source,))
            self._db.commit()
        return cur.rowcount

    def records(self, source="all"):
        q, args = "SELECT attributes FROM visits", ()
        if source in SOURCES:
            q, args = q + " WHERE source = ?", (source,)
        with self._lock:
            rows = self._db.execute(q + " ORDER BY id", args).fetchall()
        return [json.loads(r[0]) for r in rows]

    def counts(self):
        with self._lock:
            rows = self._db.execute("SELECT source, COUNT(*) FROM visits GROUP BY source").fetchall()
        out = {s: 0 for s in SOURCES}
        out.update(dict(rows))
        out["all"] = out["real"] + out["synthetic"]
        return out

    def version(self):
        """Changes whenever data changes; used to cache computed metrics."""
        with self._lock:
            return self._db.execute("SELECT COUNT(*), COALESCE(MAX(id), 0), total_changes() FROM visits").fetchone()
