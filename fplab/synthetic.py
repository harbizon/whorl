"""Seeded generator of SYNTHETIC browser fingerprints.

The dataset is clearly labelled `synthetic` in the database and in every chart.
It exists so the metrics can be computed and demonstrated before real
participants (with consent) contribute fingerprints.

Each synthetic visitor is built from a hidden device model (operating system,
phone/laptop model, browser, GPU) so attributes are correlated the way they are
in real data: an iPhone has an Apple GPU and Safari's canvas output, a Windows
laptop has Intel/NVIDIA renderers and desktop screen sizes, and so on. A small
"university computer lab" cluster of identical machines is included, because
identical managed machines are a real source of non-unique fingerprints.

Value formats match what web/js/collector.js produces in a real browser.
The distributions are plausible assumptions, not measurements.
"""
import hashlib
import random

from . import spec


def _h(*parts, n=12):
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:n]


def _pick(rng, weighted):
    items, weights = zip(*weighted)
    return rng.choices(items, weights=weights, k=1)[0]


# ---- version pools (December 2026) -------------------------------------------------------
CHROME_MAJOR = [(158, 55), (157, 22), (156, 8), (155, 4), (152, 3), (149, 3), (144, 2), (138, 2), (131, 1)]
FIREFOX_MAJOR = [(159, 60), (158, 20), (153, 10), (140, 10)]
SAFARI_VER = [("27.2", 40), ("27.1", 25), ("27.0", 10), ("26.6", 15), ("26.4", 6), ("18.7", 4)]
SAMSUNG_MAJOR = [(29, 60), (28, 30), (27, 10)]
OPERA_MAJOR = [(122, 50), (121, 30), (119, 20)]

ANDROID_PHONES = [
    # (name, screen, dpr, cores, memGB, gpu, weight)
    ("Galaxy A15", "384x854", "2.8125", 8, 4, "Mali-G52 MC2", 14),
    ("Galaxy A25", "384x832", "2.8125", 8, 8, "Mali-G68", 10),
    ("Galaxy A55", "384x832", "2.8125", 8, 8, "Samsung Xclipse 530", 8),
    ("Galaxy S23", "360x780", "3", 8, 8, "Adreno (TM) 740", 6),
    ("Galaxy S24 Ultra", "384x824", "3.75", 8, 8, "Adreno (TM) 750", 4),
    ("Redmi Note 13", "393x873", "2.75", 8, 8, "Adreno (TM) 610", 14),
    ("Redmi 13C", "360x800", "2", 8, 4, "Mali-G52 MC2", 10),
    ("POCO X6", "393x873", "2.75", 8, 8, "Adreno (TM) 710", 5),
    ("Infinix Hot 40", "360x804", "2", 8, 8, "Mali-G57 MC2", 8),
    ("Tecno Spark 20", "360x800", "2", 8, 4, "Mali-G57 MC2", 6),
    ("Honor X8b", "393x873", "2.75", 8, 8, "Adreno (TM) 610", 5),
    ("Oppo A78", "360x800", "2", 8, 8, "Mali-G57 MC2", 5),
    ("Pixel 8", "412x915", "2.625", 8, 8, "Mali-G715", 2),
    ("Realme C55", "393x852", "2.75", 8, 8, "Mali-G52 MC2", 3),
]
IPHONES = [
    ("iPhone 11", "414x896", "2", 6, 7), ("iPhone 12", "390x844", "3", 6, 8),
    ("iPhone 13", "390x844", "3", 6, 12), ("iPhone 14", "390x844", "3", 6, 9),
    ("iPhone 14 Pro Max", "430x932", "3", 6, 8), ("iPhone 15", "393x852", "3", 6, 10),
    ("iPhone 15 Pro Max", "430x932", "3", 6, 9), ("iPhone 16", "393x852", "3", 6, 8),
    ("iPhone 16 Pro", "402x874", "3", 6, 6), ("iPhone 17", "402x874", "3", 6, 5),
    ("iPhone SE", "375x667", "2", 6, 3), ("iPhone XR", "414x896", "2", 6, 3),
]
WINDOWS_PCS = [
    # (name, screen, dpr, cores, mem, gpu-renderer, frame, weight)
    ("HP 250 G9 i5", "1366x768", "1", 8, 8, "Intel(R) UHD Graphics", "0,0,40,0", 10),
    ("Dell Inspiron i7", "1536x864", "1.25", 12, 8, "Intel(R) Iris(R) Xe Graphics", "0,0,48,0", 10),
    ("Lenovo IdeaPad i5", "1536x864", "1.25", 12, 8, "Intel(R) Iris(R) Xe Graphics", "0,0,48,0", 9),
    ("Lenovo Legion", "1920x1080", "1", 16, 8, "NVIDIA GeForce RTX 3060 Laptop GPU", "0,0,48,0", 5),
    ("ASUS TUF", "1920x1080", "1", 16, 8, "NVIDIA GeForce RTX 4050 Laptop GPU", "0,0,48,0", 5),
    ("Acer Aspire", "1920x1080", "1", 8, 8, "Intel(R) UHD Graphics 620", "0,0,40,0", 8),
    ("HP Victus", "1920x1080", "1.25", 12, 8, "NVIDIA GeForce GTX 1650", "0,0,48,0", 5),
    ("Gaming PC", "1920x1080", "1", 20, 8, "NVIDIA GeForce RTX 4060", "0,0,48,0", 4),
    ("Gaming PC 2K", "2560x1440", "1", 16, 8, "AMD Radeon RX 6600", "0,0,48,0", 2),
    ("Old desktop", "1600x900", "1", 4, 4, "Intel(R) HD Graphics 4600", "0,0,40,0", 3),
    ("Surface Laptop", "1504x1003", "1.5", 8, 8, "Intel(R) Iris(R) Xe Graphics", "0,0,48,0", 1),
]
MACS = [
    ("MacBook Air M1", "1440x900", "2", 8, 8, "Apple M1", 4), ("MacBook Air M2", "1470x956", "2", 8, 8, "Apple M2", 4),
    ("MacBook Pro M3", "1512x982", "2", 11, 8, "Apple M3 Pro", 2), ("iMac M3", "2240x1260", "2", 8, 8, "Apple M3", 1),
]
FONT_POOL_WIN_EXTRA = ["Agency FB", "Arabic Typesetting", "Bahnschrift", "Calibri", "Cambria", "Candara",
                       "Century Gothic", "Franklin Gothic", "Gill Sans MT", "Leelawadee UI", "Lucida Bright",
                       "MS Outlook", "MS Reference Sans Serif", "Nirmala UI", "Segoe UI Light", "Simplified Arabic",
                       "Traditional Arabic", "Univers CE 55 Medium", "Sakkal Majalla", "Andalus"]
FONT_POOL_MAC_EXTRA = ["Helvetica Neue", "Menlo", "Monaco", "Futura Bold PT", "Geneva", "Gill Sans", "Kailasa",
                       "Luminari", "Microsoft Office fonts", "Adobe fonts"]
TIMEZONES = [("Asia/Baghdad", 920), ("Europe/Istanbul", 20), ("Asia/Dubai", 10), ("UTC", 10),
             ("Europe/Berlin", 8), ("Asia/Tehran", 8), ("Asia/Riyadh", 8), ("America/New_York", 5),
             ("Europe/London", 5), ("Asia/Amman", 3), ("Europe/Stockholm", 3)]
LANGS_MOBILE = [("ar-IQ,ar,en-US", 30), ("ar-IQ", 14), ("en-US", 18), ("ar", 10), ("ar,en-US", 10),
                ("en-US,en", 6), ("en-GB,en", 4), ("ar-IQ,ar,en-US,en", 4), ("ku-IQ,ar-IQ,en-US", 2),
                ("ar-SA,ar,en", 2)]
LANGS_DESKTOP = [("en-US,en", 45), ("en-US", 20), ("ar,en-US,en", 10), ("ar-IQ,ar,en-US,en", 8),
                 ("en-GB,en-US,en", 6), ("ar", 5), ("en-US,en,ar", 4), ("de-DE,de,en-US,en", 1),
                 ("tr-TR,tr,en-US,en", 1)]


def _ua_android(browser, ver, model):
    if browser == "Chrome":
        return f"Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{ver}.0.0.0 Mobile Safari/537.36"
    if browser == "Samsung":
        return (f"Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) "
                f"SamsungBrowser/{ver}.0 Chrome/{ver + 101}.0.0.0 Mobile Safari/537.36")
    if browser == "Opera":
        return (f"Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{ver + 36}.0.0.0 Mobile Safari/537.36 OPR/{ver}.0.0")
    if browser == "Firefox":
        return f"Mozilla/5.0 (Android 15; Mobile; rv:{ver}.0) Gecko/{ver}.0 Firefox/{ver}.0"
    raise ValueError(browser)


def _ua_ios(browser, ios, ver):
    os_part = ios.replace(".", "_")
    if browser == "Safari":
        return (f"Mozilla/5.0 (iPhone; CPU iPhone OS {os_part} like Mac OS X) AppleWebKit/605.1.15 "
                f"(KHTML, like Gecko) Version/{ver} Mobile/15E148 Safari/604.1")
    return (f"Mozilla/5.0 (iPhone; CPU iPhone OS {os_part} like Mac OS X) AppleWebKit/605.1.15 "
            f"(KHTML, like Gecko) CriOS/{ver}.0.0.0 Mobile/15E148 Safari/604.1")


def _ua_desktop(os_name, browser, ver):
    if os_name == "Windows":
        base = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        if browser == "Firefox":
            return f"Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:{ver}.0) Gecko/20100101 Firefox/{ver}.0"
    elif os_name == "macOS":
        base = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
        if browser == "Firefox":
            return f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:{ver}.0) Gecko/20100101 Firefox/{ver}.0"
        if browser == "Safari":
            return f"{base} AppleWebKit/605.1.15 (KHTML, like Gecko) Version/{ver} Safari/605.1.15"
    else:
        base = "Mozilla/5.0 (X11; Linux x86_64)"
        if browser == "Firefox":
            return f"Mozilla/5.0 (X11; Linux x86_64; rv:{ver}.0) Gecko/20100101 Firefox/{ver}.0"
    chrome = f"{base} AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{ver}.0.0.0 Safari/537.36"
    if browser == "Edge":
        return chrome + f" Edg/{ver}.0.0.0"
    if browser == "Opera":
        return chrome.replace(f"Chrome/{ver}", f"Chrome/{ver + 36}") + f" OPR/{ver}.0.0.0"
    return chrome


def _engine(browser):
    if browser == "Firefox":
        return "gecko"
    if browser == "Safari":
        return "webkit"
    return "blink"


def _vendor(browser, ios=False):
    if ios or browser == "Safari":
        return "Apple Computer, Inc.|" + ("chrome" if browser == "Chrome" else "")
    if browser == "Firefox":
        return "|"
    flavor = {"Chrome": "chrome", "Edge": "chrome", "Opera": "chrome", "Samsung": "chrome"}[browser]
    return f"Google Inc.|{flavor}"


def _version(rng, browser):
    pools = {"Chrome": CHROME_MAJOR, "Edge": CHROME_MAJOR, "Firefox": FIREFOX_MAJOR,
             "Samsung": SAMSUNG_MAJOR, "Opera": OPERA_MAJOR, "Safari": SAFARI_VER}
    return _pick(rng, pools[browser])


def _media(gamut, hdr=False, motion=0, forced=0, engine="blink"):
    inverted = "na" if engine == "blink" else "0"
    return f"{gamut}|{'hdr' if hdr else 'sdr'}|contrast:0|motion:{motion}|forced:{forced}|inverted:{inverted}|mono:0"


def _storage(private, cookies=True):
    return f"s:1|l:1|idb:{0 if private else 1}|odb:0|cookies:{1 if cookies else 0}"


def _fonts(names):
    names = sorted(set(names))
    return f"{len(names)} fonts #{_h('fonts', *names)}"


def _android(rng):
    model = _pick(rng, [(m, m[6]) for m in ANDROID_PHONES])
    name, screen, dpr, cores, mem, gpu, _ = model
    browser = _pick(rng, [("Chrome", 74), ("Samsung", 14 if name.startswith("Galaxy") else 2),
                          ("Opera", 6), ("Firefox", 4)])
    ver = _version(rng, browser)
    engine = _engine(browser)
    # Text-size / display-size accessibility settings change the reported CSS screen size.
    if rng.random() < 0.18:
        w, h = map(int, screen.split("x"))
        f = rng.choice([0.9, 0.92, 1.1, 1.125])
        screen = f"{round(w * f)}x{round(h * f)}"
    fonts = [] if rng.random() < 0.9 else ["Roboto Flex"]
    webgl = "n/a" if engine == "gecko" and rng.random() < 0.5 else f"Qualcomm | {gpu}" if "Adreno" in gpu else f"ARM | {gpu}"
    return {
        "userAgent": _ua_android(browser, ver, name),
        "platform": "Linux armv8l" if rng.random() < 0.3 else "Linux aarch64",
        "vendor": _vendor(browser),
        "languages": _pick(rng, LANGS_MOBILE),
        "screen": screen,
        "screenFrame": "0,0,0,0",
        "pixelRatio": dpr,
        "colorDepth": "24",
        "mediaPrefs": _media("srgb" if "A1" in name or "Redmi 13" in name else "p3", engine=engine),
        "hardwareConcurrency": str(cores),
        "deviceMemory": "n/a" if engine == "gecko" else str(mem),
        "touch": "5|1|1",
        "webgl": webgl,
        "misc": f"arch:{'127' if engine == 'blink' else 'na'}|pdf:false|oscpu:{'Linux armv81' if engine == 'gecko' else 'na'}",
        "canvas": f"w1 #{_h('canvas', engine, gpu, dpr, ver if engine == 'blink' and ver < 140 else 'cur')}",
        "audio": {"blink": "124.04347527516074", "gecko": "35.73833402246237"}[engine] if "Mali" in gpu
        else {"blink": "124.08072766105033", "gecko": "35.749968223273754"}[engine],
        "fontPreferences": f"#{_h('fp', engine, name.split()[0], dpr, rng.random() < 0.15 and rng.randint(1, 4))}",
        "math": f"#{_h('math', engine, 'arm')}",
        "fonts": _fonts(fonts),
        "plugins": "0 plugins #e3b0c44298fc",
        "storage": _storage(rng.random() < 0.05),
    }


def _iphone(rng):
    name, screen, dpr, cores, _ = _pick(rng, [(m, m[4]) for m in IPHONES])
    ios = _pick(rng, [("18.7", 15), ("26.1", 20), ("26.2", 25), ("26.4", 10), ("26.6", 8), ("27.1", 12), ("27.2", 10)])
    browser = _pick(rng, [("Safari", 82), ("Chrome", 18)])
    ver = ios.split(".")[0] + "." + ios.split(".")[1] if browser == "Safari" else _version(rng, "Chrome")
    if rng.random() < 0.12:  # Display Zoom
        w, h = map(int, screen.split("x"))
        screen = f"{round(w * 0.88)}x{round(h * 0.88)}"
    return {
        "userAgent": _ua_ios(browser, ios, ver),
        "platform": "iPhone",
        "vendor": _vendor(browser, ios=True),
        "languages": _pick(rng, LANGS_MOBILE),
        "screen": screen,
        "screenFrame": "0,0,0,0",
        "pixelRatio": dpr,
        "colorDepth": "24",
        "mediaPrefs": _media("p3", hdr="Pro" in name, engine="webkit"),
        "hardwareConcurrency": "4",
        "deviceMemory": "n/a",
        "touch": "5|1|1",
        "webgl": "Apple Inc. | Apple GPU",
        "misc": "arch:na|pdf:true|oscpu:na",
        "canvas": f"w1 #{_h('canvas', 'ios', ios.split('.')[0], dpr)}",
        "audio": "35.10893253237009" if ios.startswith("18") else "35.10892752557993",
        "fontPreferences": f"#{_h('fp', 'ios', ios.split('.')[0], rng.random() < 0.2 and rng.randint(1, 6))}",
        "math": f"#{_h('math', 'webkit')}",
        "fonts": _fonts(["Helvetica Neue", "Kailasa", "Luminari", "Futura Bold PT"]),
        "plugins": "0 plugins #e3b0c44298fc" if browser == "Chrome" else "5 plugins #6b6d1c5e9a01",
        "storage": _storage(rng.random() < 0.08, cookies=rng.random() > 0.02),
    }


def _desktop(rng, os_name, lab=False):
    if os_name == "macOS":
        name, screen, dpr, cores, mem, gpu, _ = _pick(rng, [(m, m[6]) for m in MACS])
        frame = "25,0,0,0" if rng.random() < 0.7 else "25,0,70,0"
        browser = _pick(rng, [("Safari", 45), ("Chrome", 48), ("Firefox", 7)])
        renderer = {"Safari": "Apple Inc. | Apple GPU", "Firefox": "Apple | Apple M1, or similar"}.get(
            browser, f"Google Inc. (Apple) | ANGLE (Apple, ANGLE Metal Renderer: {gpu}, Unspecified Version)")
        platform = "MacIntel"
        base_fonts = ["Helvetica Neue", "Menlo", "Monaco", "Geneva", "Gill Sans", "Kailasa", "Luminari", "Futura Bold PT"]
        extra_pool = FONT_POOL_MAC_EXTRA
        math_arch = "arm"
    else:
        if os_name == "Linux":
            name, screen, dpr, cores, mem, gpu, frame = ("Linux PC", _pick(rng, [("1920x1080", 6), ("1366x768", 2), ("2560x1440", 1)]),
                                                          "1", rng.choice([4, 8, 12, 16]), 8,
                                                          rng.choice(["Mesa Intel(R) UHD Graphics 620 (KBL GT2)", "AMD Radeon Graphics (radeonsi, renoir)", "NVIDIA GeForce GTX 1060/PCIe/SSE2"]),
                                                          rng.choice(["0,0,0,0", "27,0,0,0", "0,0,0,70"]))
            browser = _pick(rng, [("Chrome", 50), ("Firefox", 50)])
            platform = "Linux x86_64"
            base_fonts = []
            extra_pool = ["Ubuntu", "DejaVu Sans", "Liberation Mono", "Noto Color Emoji", "Cantarell"]
        else:
            if lab:
                name, screen, dpr, cores, mem, gpu, frame = ("Lab PC (HP ProDesk)", "1920x1080", "1", 8, 8,
                                                              "Intel(R) UHD Graphics 630", "0,0,40,0")
                browser = "Chrome"
            else:
                name, screen, dpr, cores, mem, gpu, frame, _ = _pick(rng, [(m, m[7]) for m in WINDOWS_PCS])
                browser = _pick(rng, [("Chrome", 68), ("Edge", 18), ("Firefox", 10), ("Opera", 4)])
            platform = "Win32"
            base_fonts = ["Bahnschrift", "Leelawadee UI", "Nirmala UI", "Segoe UI Light", "Simplified Arabic",
                          "Traditional Arabic", "Arabic Typesetting", "Sakkal Majalla", "Andalus"]
            extra_pool = FONT_POOL_WIN_EXTRA
        vendor_name = "Intel" if "Intel" in gpu else "NVIDIA" if "NVIDIA" in gpu else "AMD"
        api = "Direct3D11 vs_5_0 ps_5_0, D3D11" if os_name == "Windows" else "OpenGL 4.6"
        renderer = (f"Mozilla | {'Intel(R) HD Graphics' if vendor_name == 'Intel' else 'NVIDIA GeForce GTX 980' if vendor_name == 'NVIDIA' else 'Radeon R9 200 Series'}, or similar"
                    if browser == "Firefox" else f"Google Inc. ({vendor_name}) | ANGLE ({vendor_name}, {gpu} ({api}), {api.split(',')[0]})")
        math_arch = "x86"
    ver = _version(rng, browser) if not lab else 158
    engine = _engine(browser)
    if lab:
        fonts = base_fonts + ["Calibri", "Cambria", "Candara", "Franklin Gothic", "MS Outlook"]
    else:
        has_office = rng.random() < 0.6
        fonts = list(base_fonts) + (["Calibri", "Cambria", "Candara", "Franklin Gothic", "MS Outlook"] if has_office and os_name == "Windows" else [])
        fonts += [f for f in extra_pool if rng.random() < 0.12]
    zoom = 1.0 if lab or rng.random() < 0.8 else rng.choice([0.9, 1.1, 1.25])
    if zoom != 1.0:  # browser zoom changes CSS screen size and devicePixelRatio
        w, h = map(int, screen.split("x"))
        screen = f"{round(w / zoom)}x{round(h / zoom)}"
        dpr = str(round(float(dpr) * zoom, 3)).rstrip("0").rstrip(".")
    return {
        "userAgent": _ua_desktop(os_name, browser, ver),
        "platform": platform,
        "vendor": _vendor(browser) if os_name != "macOS" or browser != "Safari" else "Apple Computer, Inc.|",
        "languages": "en-US,en" if lab else _pick(rng, LANGS_DESKTOP),
        "screen": screen,
        "screenFrame": frame,
        "pixelRatio": dpr,
        "colorDepth": "30" if os_name == "macOS" else "24",
        "mediaPrefs": _media("p3" if os_name == "macOS" else "srgb", engine=engine,
                             motion=1 if rng.random() < 0.03 else 0, forced=1 if rng.random() < 0.01 else 0),
        "hardwareConcurrency": str(cores),
        "deviceMemory": "n/a" if engine in ("gecko", "webkit") else str(mem),
        "touch": "10|1|1" if "Surface" in name else "0|0|0",
        "webgl": renderer,
        "misc": f"arch:{'255' if math_arch == 'x86' and engine == 'blink' else 'na'}|pdf:true|oscpu:{'Windows NT 10.0; Win64; x64' if engine == 'gecko' and os_name == 'Windows' else 'na'}",
        "canvas": f"w1 #{_h('canvas', os_name, engine, gpu.split()[0], dpr, ver if engine == 'blink' and ver < 145 else 'cur', 0 if lab else rng.random() < 0.08 and rng.randint(1, 50))}",
        "audio": {"blink": "124.04347527516074", "gecko": "35.73833402246237", "webkit": "35.10893253237009"}[engine],
        "fontPreferences": f"#{_h('fp', os_name, engine, dpr, len(fonts) > 15, 0 if lab else rng.random() < 0.2 and rng.randint(1, 8))}",
        "math": f"#{_h('math', engine, math_arch)}",
        "fonts": _fonts(fonts),
        "plugins": "5 plugins #6b6d1c5e9a01" if rng.random() > 0.03 else "0 plugins #e3b0c44298fc",
        "storage": _storage(False if lab else rng.random() < 0.06),
    }


def generate(n=500, seed=42, lab_share=0.05):
    """Return n synthetic fingerprint dicts. Same (n, seed) gives the same data."""
    rng = random.Random(seed)
    out = []
    keys = spec.attribute_keys()
    for _ in range(n):
        r = rng.random()
        if r < lab_share:
            rec = _desktop(rng, "Windows", lab=True)
        else:
            kind = _pick(rng, [("android", 46), ("ios", 14), ("Windows", 32), ("macOS", 5), ("Linux", 3)])
            if kind == "android":
                rec = _android(rng)
            elif kind == "ios":
                rec = _iphone(rng)
            else:
                rec = _desktop(rng, kind)
        rec["timezone"] = "Asia/Baghdad" if rec["languages"] == "en-US,en" and r < lab_share else _pick(rng, TIMEZONES)
        out.append({k: rec[k] for k in keys})
    return out
