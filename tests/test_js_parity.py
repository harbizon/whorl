"""The browser (web/js/core.js, sha256.js) and the server (whorl/) must compute
identical hashes, fingerprint ids and defenses, otherwise in-browser comparison
with the dataset would be wrong. Runs the JS side with Node.js if installed."""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from whorl import defense, spec, synthetic
from tests.test_defense_and_data import UA

NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js not installed; JS parity test skipped")
class JsParityTests(unittest.TestCase):
    def test_parity(self):
        records = synthetic.generate(80, seed=11)
        strings = ["", "abc", "سلام بغداد", "x" * 1000, "emoji \U0001F44B test", "line1\nline2"]
        vectors = {"strings": strings, "user_agents": list(UA), "records": records}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(vectors, fh, ensure_ascii=False)
            vpath = fh.name
        try:
            out = subprocess.run([NODE, str(Path(__file__).with_name("js_parity.js")), vpath],
                                 capture_output=True, text=True, check=True, encoding="utf-8")
        finally:
            Path(vpath).unlink()
        js = json.loads(out.stdout)
        keys = spec.attribute_keys()
        self.assertEqual(js["sha"], [spec.sha256_hex(s) for s in strings])
        self.assertEqual(js["ua"], [defense.ua_reduce(u) for u in UA])
        self.assertEqual(js["ids"], [spec.fingerprint_id(r) for r in records])
        self.assertEqual(js["valueKeys"], [[spec.value_key(k, r[k]) for k in keys] for r in records])
        self.assertEqual(js["normalized"], [defense.apply_defense(r, "normalize") for r in records])
        nk = defense.tracker_keys("normalize_noise")
        self.assertEqual(js["normIds"], [spec.fingerprint_id(defense.apply_defense(r, "normalize_noise", random.Random(0)), nk)
                                         for r in records])
        for changed in js["noiseChanged"]:
            self.assertEqual(set(changed), set(spec.noisy_keys()))


if __name__ == "__main__":
    unittest.main()
