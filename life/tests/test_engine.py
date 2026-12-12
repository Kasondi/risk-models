from django.test import SimpleTestCase

from life import engine
from life.engine import get_table


class OrangeBookValueTests(SimpleTestCase):
    """Values printed in the Orange Book ("Formulae and Tables for Examinations")."""

    def test_am92_ultimate(self):
        self.assertAlmostEqual(engine.annuity_due(40, 0.04), 20.005, places=3)
        self.assertAlmostEqual(engine.annuity_due(65, 0.04), 12.276, places=3)
        self.assertAlmostEqual(engine.whole_life_insurance(40, 0.04), 0.23056, places=5)

    def test_am92_select(self):
        self.assertAlmostEqual(engine.annuity_due(40, 0.04, select=True), 20.009, places=3)

    def test_pensioner_tables(self):
        self.assertAlmostEqual(engine.annuity_due(65, 0.04, table="PMA92C20"), 13.666, places=3)
        self.assertAlmostEqual(engine.annuity_due(65, 0.04, table="PFA92C20"), 14.871, places=3)


class TableDataTests(SimpleTestCase):
    def test_am92_rates_from_official_file(self):
        t = get_table("AM92")
        self.assertEqual((t.min_age, t.max_age, t.max_select_age), (17, 120, 90))
        self.assertEqual(t.ultimate[17], 0.0006)
        self.assertEqual(t.select_0[17], 0.000427)
        self.assertEqual(t.ultimate[120], 1.0)

    def test_select_rates_used_for_first_two_years_only(self):
        t = get_table("AM92")
        qs = t.qs(40, select=True)
        self.assertEqual(qs[0], t.select_0[40])
        self.assertEqual(qs[1], t.select_1[41])
        self.assertEqual(qs[2], t.ultimate[42])

    def test_c20_is_lighter_than_base_1992(self):
        # Projecting to 2020 lowers death rates below age 110 and leaves 110+ alone
        self.assertLess(engine.improvement_factor(65), 1)
        self.assertEqual(engine.improvement_factor(115), 1)

    def test_ages_outside_table_are_rejected(self):
        with self.assertRaises(ValueError):
            get_table("AM92").qs(16)
        with self.assertRaises(ValueError):
            get_table("AM92").qs(95, select=True)


class FormulaTests(SimpleTestCase):
    def test_insurance_annuity_identity(self):
        # A_x + d * ä_x = 1, for every table and for select lives too
        i, d = 0.06, 0.06 / 1.06
        for table in engine.TABLES:
            for x in (30, 60, 90):
                self.assertAlmostEqual(
                    engine.whole_life_insurance(x, i, table) + d * engine.annuity_due(x, i, None, table), 1, places=10
                )
        self.assertAlmostEqual(
            engine.endowment_insurance(40, i, 20, select=True) + d * engine.annuity_due(40, i, 20, select=True),
            1, places=10,
        )

    def test_life_table_is_consistent(self):
        rows = engine.life_table("AM92")
        self.assertEqual(rows[0]["lx"], 100_000)
        self.assertAlmostEqual(sum(r["dx"] for r in rows), 100_000, places=4)
        self.assertAlmostEqual(rows[23]["ex"], engine.life_expectancy(40), places=8)

    def test_quote_annual_premium_is_single_premium_spread(self):
        q = engine.quote("endowment", 40, 50_000, 0.04, term=20, select=True)
        self.assertAlmostEqual(q["annual_premium"] * q["premium_annuity"], q["single_premium"])
        self.assertLess(q["annual_premium"], q["single_premium"])

    def test_quote_errors(self):
        with self.assertRaises(ValueError):
            engine.quote("term", 40, 1000, 0.04)  # no term
        with self.assertRaises(ValueError):
            engine.quote("annuity", 65, 1000, 0.04, table="PMA92C20", select=True)  # no select rates


class LifeViewTests(SimpleTestCase):
    def test_pages_load(self):
        self.assertContains(self.client.get("/life/"), "Single premium")
        self.assertContains(self.client.get("/life/table/"), "AM92")
        self.assertContains(self.client.get("/life/table/", {"table": "PFA92C20"}), "female pensioners")

    def test_invalid_input_shows_error(self):
        base = {"product": "annuity", "table": "AM92", "age": 40, "amount": 1000, "interest": 4}
        self.assertContains(self.client.get("/life/", {**base, "product": "term"}), "Enter a term")
        self.assertContains(self.client.get("/life/", {**base, "table": "PMA92C20", "select": "on"}),
                            "has no select rates")
        self.assertContains(self.client.get("/life/", {**base, "age": 95, "select": "on"}), "select rates cover ages")
