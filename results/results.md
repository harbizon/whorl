# FingerprintLab results (synthetic dataset, N = 500)

> Includes SYNTHETIC fingerprints generated with `python -m fplab seed` (seed 42). Synthetic numbers demonstrate the method; they are not measurements of real users.

## Overall

| Metric | Value |
|---|---|
| Fingerprints (N) | 500 |
| Distinct fingerprints | 464 |
| Unique fingerprints | 449 (89.8%) |
| Entropy of full fingerprint | 8.71 bits (max log2 N = 8.97) |
| Normalized entropy | 0.971 |
| Sum of attribute entropies | 52.72 bits (overestimates: attributes are correlated) |
| Bits needed to single out one user | 8.97 |

## Entropy per attribute

| Attribute | Entropy (bits) | Normalized | Distinct values | Most common value share |
|---|---|---|---|---|
| Text metrics | 5.64 | 0.630 | 112 | 10.6% |
| Canvas rendering | 5.47 | 0.610 | 105 | 8.0% |
| Screen resolution | 4.80 | 0.536 | 68 | 17.0% |
| User agent | 4.60 | 0.513 | 69 | 18.8% |
| WebGL GPU | 4.24 | 0.473 | 30 | 14.0% |
| Installed fonts | 3.39 | 0.378 | 60 | 43.0% |
| Languages | 3.20 | 0.357 | 14 | 24.8% |
| Pixel ratio | 3.07 | 0.343 | 15 | 20.4% |
| Platform | 2.16 | 0.241 | 6 | 34.2% |
| Display preferences | 1.95 | 0.217 | 8 | 42.4% |
| Math precision | 1.84 | 0.205 | 6 | 46.0% |
| CPU arch / PDF viewer | 1.76 | 0.197 | 5 | 44.0% |
| CPU cores | 1.73 | 0.193 | 6 | 60.2% |
| Audio signal | 1.69 | 0.188 | 6 | 61.8% |
| Screen frame (taskbar) | 1.64 | 0.183 | 7 | 60.0% |
| Device memory (GB) | 1.31 | 0.146 | 3 | 63.4% |
| Vendor / engine | 1.03 | 0.115 | 4 | 78.8% |
| Plugins | 1.00 | 0.112 | 2 | 50.6% |
| Touch support | 0.97 | 0.109 | 2 | 59.4% |
| Time zone | 0.69 | 0.076 | 10 | 91.4% |
| Storage & cookies | 0.32 | 0.036 | 2 | 94.2% |
| Color depth | 0.20 | 0.023 | 2 | 96.8% |

## Defenses: before vs after

Adaptive tracker = ignores attributes that change between visits (randomized ones). Naive tracker = uses every attribute as-is.

| Defense | Uniqueness (adaptive) | Entropy (bits) | Mean anonymity set | Re-identified on 2nd visit (adaptive) | Uniqueness (naive) | Re-identified (naive) | Attributes altered |
|---|---|---|---|---|---|---|---|
| No defense | 89.8% | 8.71 | 1.99 | 89.8% | 89.8% | 89.8% | 0.0 |
| Noise only | 87.0% | 8.68 | 2.02 | 87.0% | 100.0% | 0.0% | 3.0 |
| Normalization | 57.6% | 8.04 | 3.48 | 57.6% | 57.6% | 57.6% | 10.2 |
| Normalization + noise | 22.8% | 6.32 | 14.38 | 22.8% | 100.0% | 0.0% | 13.2 |

Uniqueness drops from 89.8% to 22.8% (67.0 percentage points) with normalization + noise.

## Anonymity sets

| Defense | 1 (unique) | 2-5 | 6-50 | > 50 |
|---|---|---|---|---|
| No defense | 89.8% | 5.8% | 4.4% | 0.0% |
| Noise only | 87.0% | 8.6% | 4.4% | 0.0% |
| Normalization | 57.6% | 30.2% | 12.2% | 0.0% |
| Normalization + noise | 22.8% | 27.4% | 49.8% | 0.0% |
