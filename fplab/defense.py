"""Anti-fingerprinting defenses applied to an attribute dictionary.

Two families of defenses are modelled (both used by real browsers):

* normalization ("everyone looks the same"): values are replaced by a common
  value or coarse bucket, as Tor Browser and Firefox resistFingerprinting do;
* noise / randomization ("look different every time"): rendering outputs
  (canvas, audio, text metrics) get random per-visit noise, as Brave does.

web/js/core.js implements the same rules; tests/vectors/defense.json checks
that both implementations agree.
"""
import random
import re

from . import spec

_EDGE = re.compile(r"Edg(?:e|A|iOS)?/(\d+)")
_OPERA = re.compile(r"(?:OPR|OPT)/(\d+)")
_SAMSUNG = re.compile(r"SamsungBrowser/(\d+)")
_FIREFOX = re.compile(r"(?:Firefox|FxiOS)/(\d+)")
_CHROME = re.compile(r"(?:Chrome|CriOS|HeadlessChrome)/(\d+)")
_SAFARI = re.compile(r"Version/(\d+)(?:\.\d+)*.*Safari/")


def browser_family(ua):
    for name, rx in (("Edge", _EDGE), ("Opera", _OPERA), ("Samsung", _SAMSUNG),
                     ("Firefox", _FIREFOX), ("Chrome", _CHROME), ("Safari", _SAFARI)):
        m = rx.search(ua)
        if m:
            return name, m.group(1)
    return "Other", "0"


def os_family(ua):
    if "Windows" in ua:
        return "Windows"
    if "Android" in ua:
        return "Android"
    if "iPhone" in ua or "iPad" in ua or "iPod" in ua:
        return "iOS"
    if "CrOS" in ua:
        return "ChromeOS"
    if "Mac OS X" in ua or "Macintosh" in ua:
        return "macOS"
    if "Linux" in ua or "X11" in ua:
        return "Linux"
    return "Other"


def ua_reduce(ua):
    """Keep only browser family, major version and OS family (like Chrome's UA reduction)."""
    name, major = browser_family(ua)
    return f"{name}/{major} ({os_family(ua)})"


def bucket_screen(value, step):
    m = re.fullmatch(r"(\d+)x(\d+)", value or "")
    if not m:
        return value
    w, h = int(m.group(1)), int(m.group(2))
    sw, sh = step
    w = max(sw, (w // sw) * sw)
    h = max(sh, (h // sh) * sh)
    return f"{w}x{h}"


def normalize_value(attr, value):
    rule = attr.get("normalize")
    if not rule:
        return value
    op = rule["op"]
    if op == "set":
        return rule["value"]
    if op == "ua_reduce":
        return ua_reduce(value)
    if op == "bucket_screen":
        return bucket_screen(value, rule["step"])
    raise ValueError(f"unknown normalize op {op}")


def noise_value(rng):
    return "noise:" + "".join(rng.choice("0123456789abcdef") for _ in range(12))


def apply_defense(attrs, profile_key, rng=None):
    """Return a new attribute dict as a tracker would observe it under the profile."""
    prof = spec.profile(profile_key)
    rng = rng or random.Random()
    out = {}
    for attr in spec.attributes():
        key = attr["key"]
        value = attrs.get(key, "")
        if prof["noise"] and attr.get("noise"):
            value = noise_value(rng)
        elif prof["normalize"]:
            value = normalize_value(attr, value)
        out[key] = value
    return out


def tracker_keys(profile_key, adaptive=True):
    """Attributes a tracker would use. An adaptive tracker drops attributes it
    observes to change between visits (the randomized ones)."""
    prof = spec.profile(profile_key)
    keys = spec.attribute_keys()
    if adaptive and prof["noise"]:
        noisy = set(spec.noisy_keys())
        keys = [k for k in keys if k not in noisy]
    return keys
