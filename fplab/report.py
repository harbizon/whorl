"""Writes the results used in the written report: Markdown tables, JSON, CSV and
SVG charts (no plotting library needed)."""
import csv
import json
from html import escape
from pathlib import Path

from . import metrics, spec

BLUE = "#257de0"
INK = "#191919"
INK2 = "#555555"
GRID = "#e3e3e3"
RAMP = ["#0f4a96", "#2370cd", "#6aabf1", "#b6d5f8"]  # set size 1 (darkest) .. > 50 (lightest)


def _svg(width, height, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="Times New Roman, serif" role="img">'
            f'<title>{escape(title)}</title><rect width="100%" height="100%" fill="#ffffff"/>{body}</svg>')


def entropy_chart(attrs, title):
    rows = sorted(attrs, key=lambda a: -a["entropy"])
    w, left, right, top, bar_h, gap = 760, 190, 70, 46, 16, 6
    h = top + len(rows) * (bar_h + gap) + 30
    vmax = max(a["entropy"] for a in rows) or 1
    scale = (w - left - right) / vmax
    out = [f'<text x="{left}" y="24" font-size="16" font-weight="bold" fill="{INK}">{escape(title)}</text>']
    for i, a in enumerate(rows):
        y = top + i * (bar_h + gap)
        bw = max(2, a["entropy"] * scale)
        out.append(f'<text x="{left - 8}" y="{y + 12}" font-size="13" text-anchor="end" fill="{INK}">{escape(a["label"])}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{bw:.1f}" height="{bar_h}" rx="3" fill="{BLUE}"/>')
        out.append(f'<text x="{left + bw + 6:.1f}" y="{y + 12}" font-size="12" fill="{INK2}">{a["entropy"]:.2f} bits</text>')
    y = top + len(rows) * (bar_h + gap) + 18
    out.append(f'<text x="{left}" y="{y}" font-size="12" fill="{INK2}">Shannon entropy per attribute (bits)</text>')
    return _svg(w, h, "".join(out), title)


def defense_chart(profiles, title):
    w, h, left, top, bottom = 760, 360, 60, 50, 70
    plot_h = h - top - bottom
    n = len(profiles)
    slot = (w - left - 30) / n
    bw = min(90, slot * 0.5)
    out = [f'<text x="{left}" y="24" font-size="16" font-weight="bold" fill="{INK}">{escape(title)}</text>']
    for t in (0, 25, 50, 75, 100):
        y = top + plot_h * (1 - t / 100)
        out.append(f'<line x1="{left}" x2="{w - 30}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/>')
        out.append(f'<text x="{left - 8}" y="{y + 4:.1f}" font-size="12" text-anchor="end" fill="{INK2}">{t}%</text>')
    for i, p in enumerate(profiles):
        u = p["adaptive"]["uniqueness"] * 100
        x = left + slot * i + (slot - bw) / 2
        bh = plot_h * u / 100
        y = top + plot_h - bh
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(bh, 1):.1f}" rx="3" fill="{BLUE}"/>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{y - 6:.1f}" font-size="13" font-weight="bold" text-anchor="middle" fill="{INK}">{u:.1f}%</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{top + plot_h + 20}" font-size="13" text-anchor="middle" fill="{INK}">{escape(p["label"])}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{top + plot_h + 38}" font-size="11" text-anchor="middle" fill="{INK2}">'
                   f'{p["adaptive"]["entropy"]:.2f} bits, linkable {p["linkability_adaptive"] * 100:.0f}%</text>')
    out.append(f'<text x="{left}" y="{h - 8}" font-size="12" fill="{INK2}">Share of fingerprints that are unique (adaptive tracker that ignores randomized attributes)</text>')
    return _svg(w, h, "".join(out), title)


def sets_chart(profiles, title):
    w, left, top, bar_h, gap = 760, 170, 70, 26, 14
    h = top + len(profiles) * (bar_h + gap) + 30
    plot_w = w - left - 30
    labels = [b[2] for b in metrics.SET_BUCKETS]
    out = [f'<text x="{left}" y="24" font-size="16" font-weight="bold" fill="{INK}">{escape(title)}</text>']
    lx = left
    for i, lab in enumerate(labels):  # legend
        out.append(f'<rect x="{lx}" y="38" width="12" height="12" rx="2" fill="{RAMP[i]}"/>')
        out.append(f'<text x="{lx + 16}" y="48" font-size="12" fill="{INK}">set size {escape(lab)}</text>')
        lx += 130
    for r, p in enumerate(profiles):
        y = top + r * (bar_h + gap)
        out.append(f'<text x="{left - 8}" y="{y + 17}" font-size="13" text-anchor="end" fill="{INK}">{escape(p["label"])}</text>')
        x = left
        for i, d in enumerate(p["adaptive"]["distribution"]):
            seg = plot_w * d["share"]
            if seg <= 0:
                continue
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{max(seg - 2, 1):.1f}" height="{bar_h}" fill="{RAMP[i]}"/>')
            if seg > 34:
                color = "#ffffff" if i < 2 else INK
                out.append(f'<text x="{x + seg / 2:.1f}" y="{y + 17}" font-size="12" text-anchor="middle" fill="{color}">{d["share"] * 100:.0f}%</text>')
            x += seg
    out.append(f'<text x="{left}" y="{h - 6}" font-size="12" fill="{INK2}">Share of users by anonymity-set size (how many identical fingerprints share theirs)</text>')
    return _svg(w, h, "".join(out), title)


def markdown(summary, source, seed):
    lines = [f"# FingerprintLab results ({source} dataset, N = {summary['n']})", ""]
    if source != "real":
        lines += ["> Includes SYNTHETIC fingerprints generated with `python -m fplab seed` "
                  f"(seed {seed}). Synthetic numbers demonstrate the method; they are not measurements of real users.", ""]
    j = summary["joint"]
    lines += [
        "## Overall", "",
        "| Metric | Value |", "|---|---|",
        f"| Fingerprints (N) | {summary['n']} |",
        f"| Distinct fingerprints | {j['distinct']} |",
        f"| Unique fingerprints | {j['unique']} ({j['uniqueness'] * 100:.1f}%) |",
        f"| Entropy of full fingerprint | {j['entropy']:.2f} bits (max log2 N = {j['max_entropy']:.2f}) |",
        f"| Normalized entropy | {j['normalized_entropy']:.3f} |",
        f"| Sum of attribute entropies | {summary['sum_of_attribute_entropies']:.2f} bits (overestimates: attributes are correlated) |",
        f"| Bits needed to single out one user | {summary['bits_needed_to_single_out']:.2f} |",
        "", "## Entropy per attribute", "",
        "| Attribute | Entropy (bits) | Normalized | Distinct values | Most common value share |", "|---|---|---|---|---|"]
    for a in sorted(summary["attributes"], key=lambda a: -a["entropy"]):
        lines.append(f"| {a['label']} | {a['entropy']:.2f} | {a['normalized_entropy']:.3f} | {a['distinct']} | {a['top_share'] * 100:.1f}% |")
    lines += ["", "## Defenses: before vs after", "",
              "Adaptive tracker = ignores attributes that change between visits (randomized ones). "
              "Naive tracker = uses every attribute as-is.", "",
              "| Defense | Uniqueness (adaptive) | Entropy (bits) | Mean anonymity set | Re-identified on 2nd visit (adaptive) | Uniqueness (naive) | Re-identified (naive) | Attributes altered |",
              "|---|---|---|---|---|---|---|---|"]
    for p in summary["profiles"]:
        a = p["adaptive"]
        lines.append(f"| {p['label']} | {a['uniqueness'] * 100:.1f}% | {a['entropy']:.2f} | {a['mean_anonymity_set']:.2f} | "
                     f"{p['linkability_adaptive'] * 100:.1f}% | {p['naive']['uniqueness'] * 100:.1f}% | "
                     f"{p['linkability_naive'] * 100:.1f}% | {p['attributes_altered_per_visit']:.1f} |")
    base = summary["profiles"][0]["adaptive"]["uniqueness"]
    best = summary["profiles"][-1]["adaptive"]["uniqueness"]
    lines += ["", f"Uniqueness drops from {base * 100:.1f}% to {best * 100:.1f}% "
              f"({(base - best) * 100:.1f} percentage points) with normalization + noise.", "",
              "## Anonymity sets", "",
              "| Defense | " + " | ".join(b[2] for b in metrics.SET_BUCKETS) + " |",
              "|---|" + "---|" * len(metrics.SET_BUCKETS)]
    for p in summary["profiles"]:
        lines.append(f"| {p['label']} | " + " | ".join(f"{d['share'] * 100:.1f}%" for d in p["adaptive"]["distribution"]) + " |")
    lines.append("")
    return "\n".join(lines)


def write_report(records, out_dir, source="all", seed=42):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = metrics.summarize(records)
    if not summary["n"]:
        raise SystemExit("No fingerprints in the database. Run: python -m fplab seed")
    tag = " (synthetic data)" if source == "synthetic" else " (includes synthetic data)" if source == "all" else ""
    (out / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out / "results.md").write_text(markdown(summary, source, seed), encoding="utf-8")
    with open(out / "attribute_entropy.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["attribute", "label", "entropy_bits", "normalized_entropy", "distinct_values", "top_value_share"])
        for a in summary["attributes"]:
            w.writerow([a["key"], a["label"], a["entropy"], a["normalized_entropy"], a["distinct"], a["top_share"]])
    with open(out / "defenses.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["profile", "uniqueness_adaptive", "entropy_bits", "mean_anonymity_set", "linkability_adaptive",
                    "uniqueness_naive", "linkability_naive", "attributes_altered"])
        for p in summary["profiles"]:
            a = p["adaptive"]
            w.writerow([p["profile"], a["uniqueness"], a["entropy"], a["mean_anonymity_set"], p["linkability_adaptive"],
                        p["naive"]["uniqueness"], p["linkability_naive"], p["attributes_altered_per_visit"]])
    (out / "chart_entropy.svg").write_text(entropy_chart(summary["attributes"], f"Entropy per attribute, N = {summary['n']}{tag}"), encoding="utf-8")
    (out / "chart_defenses.svg").write_text(defense_chart(summary["profiles"], f"Uniqueness before vs after defenses{tag}"), encoding="utf-8")
    (out / "chart_anonymity_sets.svg").write_text(sets_chart(summary["profiles"], f"Anonymity-set sizes per defense{tag}"), encoding="utf-8")
    return summary


def static_bundle(records):
    """Data for the serverless demo: spec + summary + hashed lookup tables, synthetic only."""
    summary = metrics.summarize(records)
    return {"spec": spec.load_spec(),
            "summary": dict(summary, source="synthetic", counts={"real": 0, "synthetic": len(records), "all": len(records)}),
            "tables": metrics.lookup_tables(records), "static": True}


def static_script(bundle):
    """A classic script, so the demo also works when index.html is opened from disk (file://)."""
    return ("/* Generated by `python -m fplab export-static`. SYNTHETIC data only. Do not edit. */\n"
            "window.FPLAB_STATIC = " + json.dumps(bundle, separators=(",", ":"), sort_keys=True) + ";\n")
