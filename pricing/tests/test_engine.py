from django.test import SimpleTestCase

from pricing.engine import PricingInputs, gross_premium, price


class PricingEngineTests(SimpleTestCase):
    def test_gross_premium_formula(self):
        inp = PricingInputs(frequency=0.1, severity=1000, fixed_expense=20,
                            expense_pct=0.1, commission_pct=0.1, profit_pct=0.05)
        self.assertAlmostEqual(gross_premium(inp), 120 / 0.75)

    def test_breakdown_adds_up_to_gross_premium(self):
        r = price(PricingInputs(0.05, 4000, 25, 0.1, 0.1, 0.05, policies=1000))
        self.assertAlmostEqual(sum(b["amount"] for b in r["breakdown"]), r["gross_premium"])
        self.assertAlmostEqual(r["portfolio_premium"], r["gross_premium"] * 1000)

    def test_loadings_of_100_percent_are_rejected(self):
        with self.assertRaises(ValueError):
            gross_premium(PricingInputs(0.1, 100, expense_pct=0.5, commission_pct=0.5))

    def test_sensitivity_base_row_matches(self):
        r = price(PricingInputs(0.05, 4000))
        base = next(s for s in r["sensitivity"] if s["change"] == 0)
        self.assertAlmostEqual(base["frequency"], r["gross_premium"])


class PricingViewTests(SimpleTestCase):
    def test_page_loads_with_example(self):
        self.assertContains(self.client.get("/pricing/"), "Gross premium per policy")

    def test_form_rejects_loadings_over_100(self):
        r = self.client.get("/pricing/", {"frequency": 0.1, "severity": 100, "fixed_expense": 0,
                                          "expense_pct": 60, "commission_pct": 40, "profit_pct": 0, "policies": 1})
        self.assertContains(r, "less than 100%")
