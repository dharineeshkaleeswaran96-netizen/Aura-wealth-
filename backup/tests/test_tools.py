"""Tests for the calculators, currency converter and investment endpoints.
Run with:  python -m unittest discover -s tests -v"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend import config  # noqa: E402
from backend.app import create_app  # noqa: E402
from backend.services import calculators  # noqa: E402


class CalculatorMathTests(unittest.TestCase):
    def test_inflation_matches_compound_formula(self):
        r = calculators.inflation_projection(
            {"amount": 100000, "rate": 6, "years": 10}, countries={})
        self.assertAlmostEqual(r["future_cost"], 179084.77, delta=0.05)
        self.assertAlmostEqual(r["purchasing_power"], 55839.48, delta=0.05)

    def test_sip_matches_annuity_due_formula(self):
        # 10,000/month, 12% a year, 10 years: FV = P * ((1+i)^n - 1) / i * (1+i)
        r = calculators.sip_projection({"monthly": 10000, "return_rate": 12, "years": 10})
        self.assertEqual(r["invested"], 1200000)
        self.assertAlmostEqual(r["value"], 2323390, delta=5)

    def test_step_up_increases_value(self):
        flat = calculators.sip_projection({"monthly": 5000, "return_rate": 10, "years": 15})
        stepped = calculators.sip_projection({"monthly": 5000, "return_rate": 10, "years": 15, "step_up": 10})
        self.assertGreater(stepped["value"], flat["value"])


class ToolsApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        data_copy = os.path.join(self.tmp, "data")
        shutil.copytree(config.DATA_DIR, data_copy)
        # fx_live=False keeps tests offline and deterministic
        self.client = create_app(data_dir=data_copy, fx_live=False).test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_inflation_endpoint_uses_country_default(self):
        r = self.client.post("/api/calc/inflation", json={"amount": 100000, "country": "IN", "years": 5})
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(d["rate_used"], 4.5)
        self.assertEqual(len(d["schedule"]), 6)

    def test_inflation_validation(self):
        r = self.client.post("/api/calc/inflation", json={"amount": "", "years": 0, "country": "XX"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.get_json()["errors"]), {"amount", "years", "country"})

    def test_sip_endpoint_and_validation(self):
        ok = self.client.post("/api/calc/sip", json={"monthly": 5000, "return_rate": 12, "years": 5})
        self.assertEqual(ok.status_code, 200)
        bad = self.client.post("/api/calc/sip", json={"monthly": -1, "return_rate": 12, "years": 2.5})
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(set(bad.get_json()["errors"]), {"monthly", "years"})

    def test_currency_convert_inr_to_usd(self):
        r = self.client.get("/api/fx/convert?amount=1000&from=INR&to=USD")
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(d["converted"], 11.9)
        self.assertEqual(d["source"], "sample")

    def test_currency_unknown_code_rejected(self):
        r = self.client.get("/api/fx/convert?amount=10&from=XXX&to=USD")
        self.assertEqual(r.status_code, 400)
        self.assertIn("from", r.get_json()["errors"])

    def test_currency_rates_relative_to_base(self):
        d = self.client.get("/api/fx/rates?base=USD").get_json()
        self.assertAlmostEqual(d["rates"]["INR"], 84.0)
        self.assertNotIn("USD", d["rates"])

    def test_investments_crud_and_summary(self):
        seed = self.client.get("/api/investments").get_json()
        self.assertEqual(len(seed["holdings"]), 4)
        self.assertEqual(seed["totals"]["invested"], round(120*210.5 + 40*1480 + 10*6100 + 200000, 2))

        new = {"name": "Infosys", "symbol": "infy", "asset_type": "Equity",
               "units": "10", "avg_cost": "1000", "current_price": "1200"}
        r = self.client.post("/api/investments", json=new)
        self.assertEqual(r.status_code, 201)
        added = next(h for h in r.get_json()["holdings"] if h["name"] == "Infosys")
        self.assertEqual(added["symbol"], "INFY")
        self.assertEqual(added["gain"], 2000)

        hid = added["id"]
        p = self.client.patch(f"/api/investments/{hid}/price", json={"current_price": "900"})
        self.assertEqual(p.status_code, 200)
        updated = next(h for h in p.get_json()["holdings"] if h["id"] == hid)
        self.assertEqual(updated["gain"], -1000)

        d = self.client.delete(f"/api/investments/{hid}")
        self.assertEqual(d.status_code, 200)
        self.assertFalse(any(h["id"] == hid for h in d.get_json()["holdings"]))
        self.assertEqual(self.client.delete(f"/api/investments/{hid}").status_code, 404)

    def test_investment_validation(self):
        r = self.client.post("/api/investments", json={"name": "", "asset_type": "Bitcoin",
                                                       "units": "0", "avg_cost": "x", "current_price": "1"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.get_json()["errors"]), {"name", "asset_type", "units", "avg_cost"})

    def test_pages_are_served_and_nav_has_five_items(self):
        resp = self.client.get("/")
        html = resp.get_data(as_text=True)
        resp.close()
        for route in ("dashboard", "currency", "inflation", "sip", "investments"):
            self.assertIn(f'data-route="{route}"', html)
        self.assertNotIn("AI Financial Goal Planner", html)
        self.assertNotIn("Settings", html)


if __name__ == "__main__":
    unittest.main()
