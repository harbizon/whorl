<p><img src="web/img/logo.svg" alt="Whorl" height="56"></p>

**How trackable is your browser without cookies, and how much do privacy defenses help?**

Whorl is a browser fingerprint privacy lab, built as a Data Privacy course project. The name comes from the *whorl*, the spiral ridge pattern that makes a human fingerprint identifiable. It reads 22 attributes of a visitor's browser (screen, fonts, GPU, canvas and audio rendering, time zone…), measures how identifying each one is, and evaluates two anti-fingerprinting defenses (**normalization** and **noise**) with numbers: entropy in bits, uniqueness percentage, anonymity sets and re-identification rate, before vs after.

![Dashboard](docs/screenshots/dashboard.png)

---

## Try it online (no install)

Open **<https://harbizon.github.io/whorl/>** in any browser and press **Scan my browser**. The result appears in about a second: how unique your browser is, which attributes give you away, and how much each defense helps. The online demo compares your browser with the 500 synthetic fingerprints and stores nothing. Running the Python app below is optional; it adds the real-participant database.

## Quick start (2 minutes)

Requirements: **Python 3.10 or newer**. Nothing else to install: the backend uses only the Python standard library and the frontend has no build step.

```bash
git clone https://github.com/harbizon/whorl.git
cd whorl
python run.py            # on some systems: python3 run.py
```

The browser opens at <http://localhost:8000>. Press **Scan my browser**.

On the first start the database is empty, so 500 **synthetic** fingerprints (seed 42) are added automatically and labelled as synthetic everywhere. That way every number and chart exists before any real person participates.

### Other commands

```bash
python -m whorl serve --port 8000              # start the server (no browser)
python -m whorl serve --host 0.0.0.0           # let classmates on the same Wi-Fi join: http://<your-PC-IP>:8000
python -m whorl seed --n 500 --seed 42 --replace   # (re)create the synthetic dataset
python -m whorl report --source all            # write results/ (tables, CSV, SVG charts) for the report
python -m whorl report --source real           # results from real (consenting) participants only
python -m whorl clear --source real            # delete all real contributions (e.g. at course end)
python -m whorl export-static                  # rebuild web/data/demo.js for the serverless demo
python -m unittest -v                          # run the 32 automated tests
```

### Serverless demo

Double-clicking `web/index.html`, or putting the `web/` folder on any static web host, runs **demo mode** without the Python server: your browser is compared with the 500 synthetic fingerprints in `web/data/demo.js`, and contributing is disabled.

---

## What it measures

| Metric | Definition |
|---|---|
| Shannon entropy of an attribute | `H(A) = −Σ p(v) log2 p(v)` over the dataset (bits) |
| Normalized entropy | `H(A) / log2(N)`, comparable between datasets of different size (0–1) |
| Your bits for an attribute (surprisal) | `−log2(count(your value) / N)` |
| Identifying information of your full fingerprint | `log2((N+1) / (matches+1))`; `log2(N+1)` bits single you out |
| Uniqueness | share of fingerprints that appear exactly once in the dataset |
| Anonymity set | how many fingerprints in the dataset are identical to yours (bucketed 1, 2–5, 6–50, >50) |
| Re-identification (linkability) | share of users whose fingerprint on a second visit matches exactly one first-visit fingerprint, their own |

**Two trackers are modelled.** A *naive* tracker uses all 22 attributes as observed. An *adaptive* tracker notices that randomized attributes change between visits and ignores them. Noise makes naive uniqueness look like 100% while re-identification drops to 0%, so the honest headline number is the adaptive one.

## Defenses evaluated

Rules are data in [`web/spec.json`](web/spec.json), implemented identically in Python ([`whorl/defense.py`](whorl/defense.py)) and JavaScript ([`web/js/core.js`](web/js/core.js)); a test checks both give the same result.

| Profile | What changes | Real-world analogue |
|---|---|---|
| No defense | nothing | most browsers |
| Noise only | canvas, audio and text-metric outputs get fresh random values each visit | Brave “farbling” |
| Normalization | reduced user agent (browser + major version + OS), `UTC`, `en-US`, screen rounded to 200×100, standard fonts / plugins / GPU string, pixel ratio 1, 4 cores, 8 GB… | Tor Browser, Firefox `resistFingerprinting`, Chrome UA reduction |
| Normalization + noise | both | Tor-style uniformity plus Brave-style randomization |

## Results on the synthetic dataset (N = 500, seed 42)

| Defense | Unique (adaptive tracker) | Entropy | Re-identified on 2nd visit |
|---|---|---|---|
| No defense | 89.8% | 8.71 bits | 89.8% |
| Noise only | 87.0% | 8.68 bits | 87.0% (naive tracker: 0%) |
| Normalization | 57.6% | 8.04 bits | 57.6% |
| Normalization + noise | **22.8%** | 6.32 bits | 22.8% |

Full tables: [`results/results.md`](results/results.md). With other seeds the numbers move by a few points (seed 7: 88.4% → 17.0%; seed 123: 89.8% → 21.2%). With N = 2000 uniqueness falls to 76.8% → 8.2%: bigger crowds hide people better, the effect reported by Gómez-Boix et al. (2018). These numbers come from **synthetic** data and illustrate the method; re-run `python -m whorl report --source real` once classmates have contributed. For comparison, published studies found 83.6% (Eckersley 2010, N≈470k) and 89.4% (Laperdrix et al. 2016, N≈118k) of browsers unique.

---

## Protect yourself

A website cannot delete or change a browser fingerprint: the browser produces it again on every visit. After a scan, Whorl helps the visitor make it less rare and check the effect:

- **What identifies you most**: your five rarest values, each with one short action.
- **Settings for your browser**: the setting that changes many values at once (Firefox Strict and `privacy.resistFingerprinting`, Brave Shields, Edge Strict tracking prevention, Safari advanced fingerprinting protection), detected from the user agent.
- **Preview**: your own values under the normalization + noise defense, with the new fingerprint ID and how many browsers you would share it with.
- **Re-scan after changes**: compares a new scan with your first scan in the tab and lists what changed, including values that made you rarer. Only hashed values are kept, in `sessionStorage`, so they disappear when the tab is closed.
- The page also points to **Delete my contribution** for anyone who shared their fingerprint.

The logic is in [`web/js/protect.js`](web/js/protect.js) and is tested by `tests/test_protect.py`.

## Privacy by design

* **Explicit consent.** Scanning happens in your browser and stores nothing. Data is stored only after you tick the consent box and press *Contribute*; the server rejects submissions without `consent: true` and the current privacy-notice version.
* **Data minimisation.** Only the 22 attribute strings are stored. Long values (canvas images, font lists, math results) are reduced to short SHA-256 digests in the browser. No name, no IP address (the server does not even log requests), no cookies, no location.
* **Local comparison.** To show “1 in N”, the browser downloads hashed frequency tables (`/api/tables`) and compares itself locally, so your fingerprint never leaves your device unless you contribute.
* **Right to erasure.** Contributors get a random deletion code; only its hash is stored. `POST /api/delete` removes the entry.
* **No third parties.** The vendored FingerprintJS copy had a telemetry request to a third-party CDN; it was removed. Strict Content-Security-Policy (`default-src 'self'`).

## Limitations (read before quoting numbers)

* **Second visits are simulated.** Re-identification assumes stable attributes do not change between two visits. Real fingerprints drift (browser updates, new fonts, zoom), so real linkability is somewhat lower than uniqueness.
* **"If everyone used it".** Each defense is applied to the whole dataset. One person using a rare defense alone can become *more* unique, which is why Tor Browser makes all its users look alike.
* **Small samples look more unique.** Uniqueness depends on dataset size; compare percentages only between datasets of similar N.
* **Synthetic data reflects assumptions.** The generator's distributions are plausible guesses, not measurements.
* **22 attributes only.** Real trackers also use IP address, TLS and HTTP header fingerprints, behaviour and more; this project measures the browser-side JavaScript surface.
* **Browsers tested automatically:** Chrome (desktop and phone sizes), including simulated privacy settings (randomized canvas as in Brave, blocked canvas/WebGL, no audio API, blocked storage) and opening the page from disk. Firefox and Safari use the same FingerprintJS sources but were not run automatically here.

## Synthetic data disclosure

`whorl/synthetic.py` generates plausible fingerprints from hidden device models (Android phones, iPhones, Windows laptops, Macs, Linux PCs, and a small cluster of identical university-lab PCs), with an Iraqi-university-like locale mix. Distributions are assumptions, not measurements. Synthetic rows are stored with `source = 'synthetic'`, and the dashboard and every chart say so.

## Project structure

```
run.py                 one-command start
whorl/                 Python backend (standard library only)
  server.py            HTTP server + JSON API, no IP logging
  storage.py           SQLite storage (data/whorl.sqlite3)
  metrics.py           entropy, uniqueness, anonymity sets, linkability
  defense.py           normalization and noise defenses
  synthetic.py         seeded synthetic dataset
  report.py            Markdown/CSV/JSON/SVG results for the report
web/                   frontend (plain HTML/CSS/JS, no build)
  img/                 logo, mark and icon (SVG)
  fonts/               Manrope typeface (SIL Open Font License)
  spec.json            the 22 attributes and defense rules (shared by Python and JS)
  js/collector.js      turns FingerprintJS components into the 22 attributes
  js/core.js           fingerprint ids, defenses, surprisal (mirror of the Python code)
  js/protect.js        "Protect yourself": per-browser steps, riskiest attributes, scan comparison
  js/sha256.js         SHA-256 (works on plain-http LAN addresses too)
  js/app.js            dashboard
  vendor/              FingerprintJS v3.4.2 (MIT), telemetry removed
tests/                 32 tests: metrics, defenses, synthetic data, API, JS/Python parity, demo data
results/               generated results for the report
```

## Credits and licence

* Collection engine: the entropy sources of [FingerprintJS v3.4.2](https://github.com/fingerprintjs/fingerprintjs/tree/v3.4.2), © FingerprintJS, Inc., MIT licence (see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)). Whorl adds everything else: attribute model, dataset, metrics, defenses, consent flow, server and interface.
* Typeface: [Manrope](https://github.com/googlefonts/manrope), SIL Open Font License 1.1 ([`web/fonts/OFL-manrope.txt`](web/fonts/OFL-manrope.txt)).
* Whorl code and logo: MIT licence, see [`LICENSE`](LICENSE).

## References

1. P. Eckersley, “How Unique Is Your Web Browser?”, *Privacy Enhancing Technologies Symposium (PETS)*, 2010.
2. P. Laperdrix, W. Rudametkin, B. Baudry, “Beauty and the Beast: Diverting modern web browsers to build unique browser fingerprints”, *IEEE Symposium on Security and Privacy*, 2016.
3. A. Gómez-Boix, P. Laperdrix, B. Baudry, “Hiding in the Crowd: an Analysis of the Effectiveness of Browser Fingerprinting at Large Scale”, *The Web Conference (WWW)*, 2018.
4. P. Laperdrix, N. Bielova, B. Baudry, G. Avoine, “Browser Fingerprinting: A Survey”, *ACM Transactions on the Web*, 14(2), 2020.
5. The Tor Project, “The Design and Implementation of the Tor Browser”, section on cross-origin fingerprinting unlinkability.
6. Brave Software, “Fingerprinting protections” (farbling), Brave privacy documentation.

---

## بالعربي: التشغيل بسرعة

للتجربة بدون تثبيت: افتح <https://harbizon.github.io/whorl/> واضغط **Scan my browser**. للتشغيل الكامل على جهازك:

1. نزّل Python 3.10 أو أحدث من python.org (على ويندوز فعّل خيار *Add Python to PATH*).
2. نزّل المشروع وافتح المجلد بالطرفية واكتب: `python run.py`
3. يفتح المتصفح على `http://localhost:8000`، اضغط **Scan my browser**.
4. لمخرجات التقرير (جداول ورسوم): `python -m whorl report`، وتطلع بمجلد `results/`.
5. للاختبارات: `python -m unittest -v`.

البيانات الاصطناعية (500 بصمة) مكتوب عليها *synthetic* بكل مكان، وبيانات الأشخاص الحقيقيين ما تنحفظ إلا بموافقتهم الصريحة.
