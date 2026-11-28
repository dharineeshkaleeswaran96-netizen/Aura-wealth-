"""Run with:  python -m unittest discover -s tests -v"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend import config  # noqa: E402
from backend.app import create_app  # noqa: E402
from backend.services import finance  # noqa: E402


class FinanceTests(unittest.TestCase):
    def test_metrics_match_prototype_formulas(self):
        m = finance.compute_metrics(84500, 32000, 16200)
        self.assertEqual(m["total_expenses"], 48200)
        self.assertEqual(m["net_profit"], 36300)
        self.assertEqual(m["break_even"], 24300)
        self.assertEqual(m["overhead_share"], 33.6)

    def test_zero_revenue_has_zero_margin(self):
        m = finance.compute_metrics(0, 100, 50)
        self.assertEqual(m["profit_margin"], 0.0)
        self.assertLess(m["net_profit"], 0)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        data_copy = os.path.join(self.tmp, "data")
        shutil.copytree(config.DATA_DIR, data_copy)
        self.client = create_app(data_dir=data_copy).test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_health(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "ok")

    def test_dashboard_seed_data(self):
        r = self.client.get("/api/dashboard")
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(d["metrics"]["net_profit"], 36300)
        self.assertEqual(d["revenue_change"], 12.4)
        self.assertEqual(len(d["history"]), 6)
        self.assertEqual(d["history"][-1]["label"], "Current")
        self.assertEqual(len(d["suggestions"]), 3)
        self.assertEqual(d["roadmap"]["progress_label"], "Progress: 2 of 4 Completed")

    def test_diagnostic_updates_and_persists(self):
        payload = {"name": "Test Co", "category": "Retail & E-commerce",
                   "revenue": "100000", "expenses": "40000", "operating": "10000"}
        r = self.client.post("/api/diagnostic", json=payload)
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(d["profile"]["name"], "Test Co")
        self.assertEqual(d["metrics"]["net_profit"], 50000)
        again = self.client.get("/api/dashboard").get_json()
        self.assertEqual(again["profile"]["name"], "Test Co")

    def test_diagnostic_validation_errors(self):
        r = self.client.post("/api/diagnostic", json={
            "name": "", "category": "Nope", "revenue": "-5", "expenses": "abc", "operating": "1"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.get_json()["errors"]), {"name", "category", "revenue", "expenses"})

    def test_diagnostic_rejects_non_object_body(self):
        r = self.client.post("/api/diagnostic", data="not json", content_type="text/plain")
        self.assertEqual(r.status_code, 400)

    def test_unknown_api_returns_json_404(self):
        r = self.client.get("/api/nope")
        self.assertEqual(r.status_code, 404)
        self.assertIn("error", r.get_json())

    def test_frontend_is_served(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Investment Management", r.data)
        r.close()
        for path in ("/js/common.js", "/js/app.js", "/js/dashboard.js", "/css/styles.css"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            resp.close()

    def test_path_traversal_is_blocked(self):
        r = self.client.get("/..%2F..%2Fbackend%2Fconfig.py")
        self.assertNotEqual(r.status_code, 200)


if __name__ == "__main__":
    unittest.main()
