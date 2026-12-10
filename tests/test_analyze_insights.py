"""Offline tests for scripts/analyze_insights.py (stdlib unittest)."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skill" / "chatgpt-ads-performance" / "scripts"))

import analyze_insights as ai  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = ai.main([*map(str, argv), "--format", "json"])
    assert code == 0
    report = json.loads(buf.getvalue())
    return report, {e["entity"]: e for e in report["entities"]}


class CurrentApiShape(unittest.TestCase):
    def test_click_basis_excludes_view_through(self):
        _, by = run(FIX / "api_current.json", "--group-by", "campaign_id", "--target-cpa", "50")
        a = by["cmpn_A"]
        self.assertAlmostEqual(a["cpa"], 800 / 12, places=2)
        self.assertNotEqual(a["status"], "healthy")
        self.assertIn("view-through-majority", a["flags"])

    def test_total_basis_is_opt_in(self):
        _, by = run(FIX / "api_current.json", "--group-by", "campaign_id", "--conversion-basis", "total")
        self.assertEqual(by["cmpn_A"]["conversions"], 40)

    def test_order_created_revenue_recognized(self):
        report, by = run(FIX / "api_current.json", "--group-by", "campaign_id", "--target-roas", "2")
        b = by["cmpn_B"]
        self.assertAlmostEqual(b["roas"], 4.5)
        self.assertEqual(b["status"], "healthy")
        self.assertEqual(report["currency"], "BRL")
        self.assertEqual(b["frequency"], 3.0)

    def test_null_revenue_is_not_zero(self):
        _, by = run(FIX / "api_current.json", "--group-by", "campaign_id", "--target-roas", "2")
        self.assertIsNone(by["cmpn_A"]["roas"])
        self.assertEqual(by["cmpn_A"]["status"], "tracking-risk")

    def test_prefixed_keys_and_micros(self):
        _, by = run(FIX / "prefixed_micros.json", "--group-by", "campaign_id", "--currency", "BRL",
                    "--target-cpa", "50")
        c = by["cmpn_C"]
        self.assertEqual(c["impressions"], 20000)
        self.assertEqual(c["spend"], 800.0)
        self.assertAlmostEqual(c["cpa"], 40.0)

    def test_ptbr_csv(self):
        report, by = run(FIX / "ptbr.csv", "--group-by", "campaign_id", "--currency", "BRL")
        d = by["cmpn_D"]
        self.assertEqual(report["decimal_format"], "comma")
        self.assertEqual(d["impressions"], 20000)
        self.assertAlmostEqual(d["spend"], 1234.56)
        self.assertAlmostEqual(d["ctr"], 0.02)

    def test_missing_conversions_not_invented(self):
        _, by = run(FIX / "no_conversions.json", "--group-by", "campaign_id", "--currency", "BRL")
        e = by["cmpn_E"]
        self.assertIsNone(e["conversions"])
        self.assertIsNone(e["cvr"])

    def test_directional_never_healthy(self):
        _, by = run(FIX / "small.json", "--group-by", "campaign_id", "--currency", "BRL", "--target-cpa", "40")
        s = by["cmpn_S"]
        self.assertEqual(s["evidence"], "directional")
        self.assertEqual(s["status"], "watch")
        self.assertNotIn("scale-candidate", s["flags"])

    def test_entity_comparison_and_cpa_decomposition(self):
        report, by = run(FIX / "api_current.json", "--prior", FIX / "api_prior.json", "--group-by", "campaign_id",
                         "--attribution", "30d/1d/ad_event_time", "--prior-attribution", "30d/1d/ad_event_time")
        dec = by["cmpn_A"]["change"]["cpa_decomposition"]
        self.assertIsNotNone(dec)
        self.assertAlmostEqual(dec["cpc_share"] + dec["cvr_share"], 1.0, places=6)
        self.assertFalse(any("Attribution" in w for w in report["warnings"]))

    def test_attribution_mismatch_warns(self):
        report, _ = run(FIX / "api_current.json", "--prior", FIX / "api_prior.json", "--group-by", "campaign_id",
                        "--attribution", "30d/1d", "--prior-attribution", "7d/0d")
        self.assertTrue(any("Attribution differs" in w for w in report["warnings"]))

    def test_self_test(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(ai.self_test(), 0)


if __name__ == "__main__":
    unittest.main()
