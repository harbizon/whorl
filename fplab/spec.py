"""Loads web/spec.json, the single source of truth shared with the browser code."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
SPEC_PATH = WEB_DIR / "spec.json"


@lru_cache(maxsize=1)
def load_spec():
    with open(SPEC_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def attribute_keys():
    return [a["key"] for a in load_spec()["attributes"]]


def attributes():
    return load_spec()["attributes"]


def profiles():
    return load_spec()["profiles"]


def profile(key):
    for p in profiles():
        if p["key"] == key:
            return p
    raise KeyError(f"unknown defense profile: {key}")


def noisy_keys():
    return [a["key"] for a in attributes() if a.get("noise")]


def sha256_hex(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(attrs, keys):
    """Canonical text of a fingerprint. web/js/core.js builds the exact same string."""
    return "\n".join(f"{k}={attrs.get(k, '')}" for k in keys)


def fingerprint_id(attrs, keys=None):
    """32 hex chars (128 bits) of SHA-256 over the canonical text."""
    keys = keys if keys is not None else attribute_keys()
    return sha256_hex(canonical(attrs, keys))[:32]


def value_key(key, value):
    """Hashed lookup key used in published frequency tables (raw values are never published)."""
    return sha256_hex(f"{key}={value}")[:16]
