"""The "Protect yourself" logic in web/js/protect.js: browser detection,
ranking of the visitor's riskiest attributes, and scan-to-scan comparison."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from whorl import spec, synthetic

NODE = shutil.which("node")

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1",
    "curl/8.5.0",
]


@unittest.skipUnless(NODE, "Node.js not installed; protect test skipped")
class ProtectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        vectors = {"user_agents": USER_AGENTS, "record": synthetic.generate(1, seed=3)[0]}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(vectors, fh)
            vpath = fh.name
        try:
            out = subprocess.run([NODE, str(Path(__file__).with_name("protect_check.js")), vpath],
                                 capture_output=True, text=True, check=True, encoding="utf-8")
        finally:
            Path(vpath).unlink()
        cls.js = json.loads(out.stdout)

    def test_browser_detection(self):
        self.assertEqual(self.js["browsers"], ["chrome", "firefox", "edge", "safari", "chrome", "other"])
        self.assertEqual(self.js["brave"], "brave")

    def test_every_attribute_and_browser_has_advice(self):
        self.assertEqual(self.js["adviceKeys"], sorted(spec.attribute_keys()))
        self.assertEqual(self.js["stepKeys"], self.js["browserKeys"])

    def test_risk_list_ranks_by_bits_and_skips_low_values(self):
        risks = self.js["risks"]
        self.assertEqual(len(risks), 5)
        bits = [r[1] for r in risks]
        self.assertEqual(bits, sorted(bits, reverse=True))
        self.assertTrue(all(b >= 1 for b in bits))
        self.assertTrue(all(r[2] for r in risks))

    def test_snapshot_keeps_only_hashes(self):
        self.assertFalse(self.js["snapshotHasRawValues"])

    def test_compare(self):
        self.assertEqual(self.js["same"], ["same", 0, False])
        verdict, changed, before, after, new_fp = self.js["better"]
        self.assertEqual(verdict, "better")
        self.assertEqual(changed, ["languages", "timezone"])
        self.assertEqual((before, after, new_fp), (0, 6, True))
        self.assertEqual(self.js["worse"], "worse")


if __name__ == "__main__":
    unittest.main()
