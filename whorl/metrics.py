"""Privacy metrics for a dataset of browser fingerprints.

Definitions (as used by Eckersley 2010 "How Unique Is Your Web Browser?" and
Laperdrix et al. 2016 "Beauty and the Beast"):

* Shannon entropy of an attribute A over N fingerprints:
      H(A) = - sum_v p(v) * log2 p(v),   p(v) = count(v) / N
* Normalized entropy: H(A) / log2(N), comparable across dataset sizes (0..1).
* Surprisal (self-information) of one value: I(v) = -log2 p(v) bits.
* Anonymity set of a fingerprint: how many fingerprints in the dataset are identical to it.
* Uniqueness: share of fingerprints whose anonymity set has size 1.
* Linkability: share of users whose fingerprint on a second visit matches exactly
  one first-visit fingerprint, and that fingerprint is their own (a tracker
  re-identifies them without cookies).
"""
import math
import random
from collections import Counter

from . import defense, spec

SET_BUCKETS = [(1, 1, "1 (unique)"), (2, 5, "2-5"), (6, 50, "6-50"), (51, None, "> 50")]


def entropy(counts, n=None):
    n = n if n is not None else sum(counts.values())
    if n == 0:
        return 0.0
    h = 0.0
    for c in counts.values():
        if c:
            p = c / n
            h -= p * math.log2(p)
    return h + 0.0  # avoid -0.0


def normalized_entropy(h, n):
    return h / math.log2(n) if n > 1 else 0.0


def surprisal(count, n):
    """Bits of information revealed by a value seen `count` times in n records.
    A value never seen before is treated as seen once among n + 1."""
    if count <= 0:
        return math.log2(n + 1)
    return math.log2(n / count)


def attribute_stats(records, keys=None):
    keys = keys or spec.attribute_keys()
    labels = {a["key"]: a["label"] for a in spec.attributes()}
    groups = {a["key"]: a["group"] for a in spec.attributes()}
    n = len(records)
    out = []
    for key in keys:
        counts = Counter(r.get(key, "") for r in records)
        h = entropy(counts, n)
        top_value, top_count = counts.most_common(1)[0] if counts else ("", 0)
        out.append({
            "key": key,
            "label": labels.get(key, key),
            "group": groups.get(key, ""),
            "entropy": round(h, 4),
            "normalized_entropy": round(normalized_entropy(h, n), 4),
            "distinct": len(counts),
            "unique_values": sum(1 for c in counts.values() if c == 1),
            "top_share": round(top_count / n, 4) if n else 0.0,
        })
    return out


def set_size_distribution(fp_ids):
    """Share of fingerprints (not of distinct ids) per anonymity-set-size bucket."""
    counts = Counter(fp_ids)
    n = len(fp_ids)
    dist = []
    for lo, hi, label in SET_BUCKETS:
        k = sum(1 for f in fp_ids if counts[f] >= lo and (hi is None or counts[f] <= hi))
        dist.append({"bucket": label, "count": k, "share": round(k / n, 4) if n else 0.0})
    return dist


def joint_stats(fp_ids):
    n = len(fp_ids)
    counts = Counter(fp_ids)
    unique = sum(1 for f in fp_ids if counts[f] == 1)
    h = entropy(counts, n)
    return {
        "n": n,
        "distinct": len(counts),
        "unique": unique,
        "uniqueness": round(unique / n, 4) if n else 0.0,
        "entropy": round(h, 4),
        "max_entropy": round(math.log2(n), 4) if n > 1 else 0.0,
        "normalized_entropy": round(normalized_entropy(h, n), 4),
        # average size of the anonymity set a random user falls into
        "mean_anonymity_set": round(sum(counts[f] for f in fp_ids) / n, 3) if n else 0.0,
        "distribution": set_size_distribution(fp_ids),
    }


def linkability(visits_a, visits_b, keys):
    """Fraction of users re-identified: B-visit fingerprint matches exactly one
    A-visit fingerprint and it belongs to the same user (same index)."""
    ids_a = [spec.fingerprint_id(r, keys) for r in visits_a]
    ids_b = [spec.fingerprint_id(r, keys) for r in visits_b]
    where = {}
    for i, f in enumerate(ids_a):
        where.setdefault(f, []).append(i)
    linked = sum(1 for i, f in enumerate(ids_b) if where.get(f) == [i])
    n = len(ids_a)
    return round(linked / n, 4) if n else 0.0


def evaluate_profile(records, profile_key, seed=2026):
    """Uniqueness, entropy and linkability of the dataset as seen through a defense.

    Each record is one visit (A). A second visit (B) of the same browser is
    simulated by applying the defense again with fresh randomness: stable
    attributes stay equal, randomized ones change.
    """
    rng_a = random.Random(f"{seed}:{profile_key}:A")
    rng_b = random.Random(f"{seed}:{profile_key}:B")
    visits_a = [defense.apply_defense(r, profile_key, rng_a) for r in records]
    visits_b = [defense.apply_defense(r, profile_key, rng_b) for r in records]

    all_keys = spec.attribute_keys()
    adaptive_keys = defense.tracker_keys(profile_key, adaptive=True)

    naive_ids = [spec.fingerprint_id(r, all_keys) for r in visits_a]
    adaptive_ids = [spec.fingerprint_id(r, adaptive_keys) for r in visits_a]

    changed = 0
    for orig, seen in zip(records, visits_a):
        changed += sum(1 for k in all_keys if orig.get(k, "") != seen[k])
    prof = spec.profile(profile_key)
    return {
        "profile": profile_key,
        "label": prof["label"],
        "naive": joint_stats(naive_ids),
        "adaptive": joint_stats(adaptive_ids),
        "adaptive_keys": adaptive_keys,
        "linkability_naive": linkability(visits_a, visits_b, all_keys),
        "linkability_adaptive": linkability(visits_a, visits_b, adaptive_keys),
        "attributes_altered_per_visit": round(changed / len(records), 2) if records else 0.0,
        "attributes": attribute_stats(visits_a, adaptive_keys),
    }


def summarize(records, seed=2026):
    """Everything the dashboard and the report need, for one dataset."""
    n = len(records)
    result = {
        "n": n,
        "bits_needed_to_single_out": round(math.log2(n), 3) if n > 1 else 0.0,
        "attributes": attribute_stats(records) if n else [],
        "profiles": [evaluate_profile(records, p["key"], seed) for p in spec.profiles()] if n else [],
    }
    if n:
        result["joint"] = result["profiles"][0]["naive"]
        result["sum_of_attribute_entropies"] = round(sum(a["entropy"] for a in result["attributes"]), 3)
    return result


def lookup_tables(records):
    """Hashed frequency tables that let a browser compare itself with the dataset
    locally, so a visitor's fingerprint never has to leave the browser.

    Raw values are not published: each value is replaced by value_key(key, value).
    Joint tables are keyed by the fingerprint id seen by an adaptive tracker.
    """
    tables = {"n": len(records), "attributes": {}, "joint": {}}
    for prof in spec.profiles():
        pk = prof["key"]
        rng = random.Random(f"tables:{pk}")
        seen = [defense.apply_defense(r, pk, rng) for r in records]
        keys = defense.tracker_keys(pk, adaptive=True)
        tables["joint"][pk] = dict(Counter(spec.fingerprint_id(r, keys) for r in seen))
        if pk in ("none", "normalize"):
            per = {}
            for k in keys:
                per[k] = dict(Counter(spec.value_key(k, r.get(k, "")) for r in seen))
            tables["attributes"][pk] = per
    return tables
