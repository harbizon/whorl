"""The serverless demo data (web/data/demo.js) must be up to date with the code."""
import json
import unittest

from fplab import report, spec, synthetic


class StaticDemoTests(unittest.TestCase):
    def test_demo_bundle_is_current(self):
        path = spec.WEB_DIR / "data" / "demo.js"
        text = path.read_text(encoding="utf-8")
        payload = text[text.index("window.FPLAB_STATIC = ") + len("window.FPLAB_STATIC = "):].rstrip().rstrip(";")
        bundle = json.loads(payload)
        self.assertEqual(bundle["spec"], spec.load_spec(), "demo.js embeds an old spec.json")
        fresh = report.static_bundle(synthetic.generate(500, 42))
        self.assertEqual(bundle, json.loads(json.dumps(fresh)),
                         "web/data/demo.js is stale: run `python -m fplab export-static`")
        self.assertTrue(bundle["static"])
        self.assertEqual(bundle["summary"]["counts"]["real"], 0)


if __name__ == "__main__":
    unittest.main()
