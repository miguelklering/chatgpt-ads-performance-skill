"""Offline tests for scripts/check_api_drift.py."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skill" / "chatgpt-ads-performance" / "scripts"))

import check_api_drift as drift  # noqa: E402

SPEC = {
    "info": {"version": "2.3.0"},
    "paths": {"/campaigns": {"get": {}, "post": {}}},
    "components": {"schemas": {
        "BiddingStrategyTypeParam": {"enum": ["fixed_bid", "maximize_clicks"]},
        "BiddingConfigParams": {"properties": {"max_bid_micros": {}, "strategy": {}}},
    }},
}
DOCS = "### October 26, 2026\n\nSomething.\n"


class DriftTests(unittest.TestCase):
    def test_no_drift(self):
        fp = drift.fingerprint(SPEC, DOCS)
        self.assertEqual(drift.diff(fp, drift.fingerprint(SPEC, DOCS)), [])

    def test_same_version_content_change_detected(self):
        old = drift.fingerprint(SPEC, DOCS)
        new_spec = {**SPEC, "components": {"schemas": {
            "BiddingStrategyTypeParam": {"enum": ["fixed_bid", "maximize_clicks", "target_cpa"]},
            "BiddingConfigParams": {"properties": {"max_bid_micros": {"deprecated": True}, "strategy": {},
                                                   "target_micros": {}}},
        }}}
        changes = drift.diff(old, drift.fingerprint(new_spec, DOCS + "Max Bid will be deprecated on January 1, 2027.\n"))
        text = "\n".join(changes)
        self.assertIn("spec content changed while version stayed 2.3.0", text)
        self.assertIn("target_cpa", text)
        self.assertIn("target_micros", text)
        self.assertIn("deprecated field: BiddingConfigParams.max_bid_micros", text)
        self.assertIn("deprecation note", text)

    def test_baseline_is_valid(self):
        import json
        baseline = json.loads((ROOT / "skill/chatgpt-ads-performance/references/api-baseline.json").read_text())
        self.assertIn("target_cpa", baseline["enums"]["BiddingStrategyTypeParam"])
        self.assertIn("GET /audit_logs", baseline["operations"])


if __name__ == "__main__":
    unittest.main()
