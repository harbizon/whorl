import random
import unittest

from whorl import defense, metrics, spec, synthetic

UA = {
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36": "Chrome/158 (Windows)",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36 Edg/158.0.0.0": "Edge/158 (Windows)",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 26_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.2 Mobile/15E148 Safari/604.1": "Safari/26 (iOS)",
    "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/29.0 Chrome/130.0.0.0 Mobile Safari/537.36": "Samsung/29 (Android)",
    "Mozilla/5.0 (X11; Linux x86_64; rv:159.0) Gecko/20100101 Firefox/159.0": "Firefox/159 (Linux)",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 OPR/86.0.0.0": "Opera/86 (macOS)",
    "curl/8.0": "Other/0 (Other)",
}


class DefenseTests(unittest.TestCase):
    def test_ua_reduce(self):
        for ua, expected in UA.items():
            self.assertEqual(defense.ua_reduce(ua), expected, ua)

    def test_bucket_screen(self):
        self.assertEqual(defense.bucket_screen("1536x864", [200, 100]), "1400x800")
        self.assertEqual(defense.bucket_screen("390x844", [200, 100]), "200x800")
        self.assertEqual(defense.bucket_screen("120x50", [200, 100]), "200x100")
        self.assertEqual(defense.bucket_screen("n/a", [200, 100]), "n/a")

    def test_profiles_change_only_their_attributes(self):
        rec = synthetic.generate(1, seed=7)[0]
        normalized = {a["key"] for a in spec.attributes() if a.get("normalize")}
        noisy = set(spec.noisy_keys())
        self.assertEqual(defense.apply_defense(rec, "none"), rec)
        n = defense.apply_defense(rec, "noise", random.Random(1))
        self.assertEqual({k for k in rec if rec[k] != n[k]}, noisy)
        z = defense.apply_defense(rec, "normalize")
        self.assertTrue({k for k in rec if rec[k] != z[k]} <= normalized)
        self.assertFalse(normalized & noisy, "an attribute should be either normalized or randomized")

    def test_normalization_is_idempotent(self):
        for rec in synthetic.generate(50, seed=3):
            once = defense.apply_defense(rec, "normalize")
            # ua_reduce of an already reduced value is not meaningful; check the rest
            twice = defense.apply_defense(once, "normalize")
            for k in once:
                if k != "userAgent":
                    self.assertEqual(once[k], twice[k], k)

    def test_noise_differs_between_visits(self):
        rec = synthetic.generate(1, seed=1)[0]
        a = defense.apply_defense(rec, "noise", random.Random(1))
        b = defense.apply_defense(rec, "noise", random.Random(2))
        self.assertNotEqual(a["canvas"], b["canvas"])
        self.assertEqual(a["timezone"], b["timezone"])

    def test_adaptive_tracker_drops_noisy_attributes(self):
        self.assertEqual(defense.tracker_keys("none"), spec.attribute_keys())
        keys = defense.tracker_keys("normalize_noise")
        self.assertFalse(set(keys) & set(spec.noisy_keys()))
        self.assertEqual(defense.tracker_keys("noise", adaptive=False), spec.attribute_keys())


class SyntheticTests(unittest.TestCase):
    def test_deterministic_and_complete(self):
        a = synthetic.generate(200, seed=42)
        b = synthetic.generate(200, seed=42)
        c = synthetic.generate(200, seed=43)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        keys = spec.attribute_keys()
        for r in a:
            self.assertEqual(list(r), keys)
            self.assertTrue(all(isinstance(v, str) and v for v in r.values()))

    def test_plausible_uniqueness_and_defense_order(self):
        s = metrics.summarize(synthetic.generate(500, seed=42))
        u = {p["profile"]: p["adaptive"]["uniqueness"] for p in s["profiles"]}
        # published studies: 80-95% unique in samples of this size
        self.assertTrue(0.75 <= u["none"] <= 0.97, u)
        self.assertLess(u["normalize"], u["none"])
        self.assertLess(u["normalize_noise"], u["normalize"])
        self.assertLessEqual(u["noise"], u["none"])
        noise = [p for p in s["profiles"] if p["profile"] == "noise"][0]
        self.assertEqual(noise["linkability_naive"], 0.0)  # randomized values never match
        self.assertEqual(noise["naive"]["uniqueness"], 1.0)
        none = s["profiles"][0]
        self.assertEqual(none["linkability_adaptive"], none["adaptive"]["uniqueness"])

    def test_lookup_tables_are_hashed(self):
        recs = synthetic.generate(30, seed=5)
        t = metrics.lookup_tables(recs)
        self.assertEqual(t["n"], 30)
        self.assertEqual(sum(t["joint"]["none"].values()), 30)
        blob = str(t)
        self.assertNotIn("Asia/Baghdad", blob)
        self.assertNotIn("Mozilla", blob)
        k = spec.value_key("timezone", recs[0]["timezone"])
        self.assertGreaterEqual(t["attributes"]["none"]["timezone"][k], 1)


if __name__ == "__main__":
    unittest.main()
