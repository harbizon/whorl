import math
import unittest
from collections import Counter

from fplab import metrics


class EntropyTests(unittest.TestCase):
    def test_uniform_four_values_is_two_bits(self):
        self.assertAlmostEqual(metrics.entropy(Counter("abcd")), 2.0)

    def test_constant_attribute_has_zero_entropy(self):
        self.assertEqual(metrics.entropy(Counter("aaaa")), 0.0)

    def test_skewed_distribution(self):
        # p = 1/2, 1/4, 1/4 -> 1.5 bits
        self.assertAlmostEqual(metrics.entropy(Counter("aabc")), 1.5)

    def test_normalized_entropy_bounds(self):
        self.assertAlmostEqual(metrics.normalized_entropy(math.log2(8), 8), 1.0)
        self.assertEqual(metrics.normalized_entropy(0.0, 1), 0.0)

    def test_surprisal(self):
        self.assertAlmostEqual(metrics.surprisal(1, 8), 3.0)
        self.assertAlmostEqual(metrics.surprisal(4, 8), 1.0)
        self.assertAlmostEqual(metrics.surprisal(0, 7), 3.0)  # unseen value: 1 among 8


class UniquenessTests(unittest.TestCase):
    def test_joint_stats(self):
        ids = ["a", "a", "b", "c", "d", "d", "d", "e"]
        s = metrics.joint_stats(ids)
        self.assertEqual(s["n"], 8)
        self.assertEqual(s["distinct"], 5)
        self.assertEqual(s["unique"], 3)  # b, c, e
        self.assertAlmostEqual(s["uniqueness"], 3 / 8)
        self.assertAlmostEqual(s["mean_anonymity_set"], (2 + 2 + 1 + 1 + 3 + 3 + 3 + 1) / 8, places=3)
        dist = {d["bucket"]: d["count"] for d in s["distribution"]}
        self.assertEqual(dist["1 (unique)"], 3)
        self.assertEqual(dist["2-5"], 5)
        self.assertEqual(sum(dist.values()), 8)

    def test_linkability(self):
        keys = ["x"]
        a = [{"x": "1"}, {"x": "2"}, {"x": "2"}, {"x": "3"}]
        b = [{"x": "1"}, {"x": "2"}, {"x": "2"}, {"x": "9"}]
        # user0 linked; users 1,2 ambiguous; user3 changed
        self.assertAlmostEqual(metrics.linkability(a, b, keys), 0.25)

    def test_attribute_stats(self):
        recs = [{"timezone": "UTC"}, {"timezone": "UTC"}, {"timezone": "Asia/Baghdad"}, {"timezone": "Europe/Berlin"}]
        stats = {s["key"]: s for s in metrics.attribute_stats(recs, ["timezone"])}
        self.assertAlmostEqual(stats["timezone"]["entropy"], 1.5)
        self.assertEqual(stats["timezone"]["distinct"], 3)
        self.assertEqual(stats["timezone"]["top_share"], 0.5)


if __name__ == "__main__":
    unittest.main()
