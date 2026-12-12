from django.test import SimpleTestCase, TestCase

from life import engine
from life.engine import Mortality


class LifeEngineTests(SimpleTestCase):
    def test_matches_published_sult_values_at_5_percent(self):
        # Published Standard Ultimate Life Table values at i = 5%
        self.assertAlmostEqual(engine.annuity_due(65, 0.05), 13.5498, places=3)
        self.assertAlmostEqual(engine.whole_life_insurance(65, 0.05), 0.35477, places=4)

    def test_insurance_annuity_identity(self):
        # A_x + d * a_x = 1 for whole life, and for endowment over the same term
        i, d = 0.04, 0.04 / 1.04
        for x in (20, 50, 80):
            self.assertAlmostEqual(engine.whole_life_insurance(x, i) + d * engine.annuity_due(x, i), 1, places=10)
            self.assertAlmostEqual(
                engine.endowment_insurance(x, i, 15) + d * engine.annuity_due(x, i, 15), 1, places=10
            )

    def test_no_mortality_gives_annuity_certain(self):
        immortal = Mortality(A=0, B=0, c=1.0001)
        v = 1 / 1.05
        certain = sum(v**k for k in range(10))
        self.assertAlmostEqual(engine.annuity_due(30, 0.05, 10, immortal), certain, places=6)
        self.assertAlmostEqual(engine.term_insurance(30, 0.05, 10, immortal), 0, places=6)

    def test_life_table_is_consistent(self):
        rows = engine.life_table(0)
        self.assertEqual(rows[0]["lx"], 100_000)
        self.assertAlmostEqual(sum(r["dx"] for r in rows), 100_000, places=4)
        self.assertGreater(rows[0]["ex"], rows[60]["ex"])

    def test_quote_annual_premium_is_single_premium_spread(self):
        q = engine.quote("endowment", 40, 50_000, 0.05, term=20)
        self.assertAlmostEqual(q["annual_premium"] * q["premium_annuity"], q["single_premium"])
        self.assertLess(q["annual_premium"], q["single_premium"])

    def test_quote_needs_term_for_term_products(self):
        with self.assertRaises(ValueError):
            engine.quote("term", 40, 1000, 0.05)


class LifeViewTests(TestCase):
    def test_pages_load(self):
        self.assertContains(self.client.get("/life/"), "Single premium")
        self.assertContains(self.client.get("/life/table/"), "Life table")

    def test_invalid_input_shows_error(self):
        r = self.client.get("/life/", {"product": "term", "age": 40, "amount": 1000, "interest": 5})
        self.assertContains(r, "Enter a term")
