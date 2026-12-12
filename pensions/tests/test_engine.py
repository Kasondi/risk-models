from django.test import SimpleTestCase, TestCase

from life.engine import annuity_due, deferred_annuity_due
from pensions.engine import Assumptions, MemberData, value_member, value_scheme
from pensions.models import Member


class PensionEngineTests(SimpleTestCase):
    a = Assumptions(discount_rate=0.04, salary_growth=0.03, accrual_rate=1 / 60)

    def test_active_member(self):
        r = value_member(MemberData("A", 45, 30_000, 10, 65), self.a)
        final_salary = 30_000 * 1.03**20
        self.assertAlmostEqual(r["final_salary"], final_salary)
        self.assertAlmostEqual(r["pension"], 10 / 60 * final_salary)
        self.assertAlmostEqual(r["liability"], r["pension"] * deferred_annuity_due(45, 0.04, 20, "PMA92C20"))
        self.assertAlmostEqual(r["service_cost"], r["liability"] / 10)

    def test_pensioner(self):
        r = value_member(MemberData("P", 70, 24_000, 30, 65, sex="F"), self.a)
        self.assertEqual(r["status"], "Pensioner")
        self.assertEqual(r["table"], "PFA92C20")
        self.assertAlmostEqual(r["liability"], 30 / 60 * 24_000 * annuity_due(70, 0.04, None, "PFA92C20"))
        self.assertEqual(r["service_cost"], 0)

    def test_women_cost_more_than_men(self):
        # Women live longer, so the same pension is worth more
        man = value_member(MemberData("M", 65, 30_000, 20, 65, sex="M"), self.a)
        woman = value_member(MemberData("F", 65, 30_000, 20, 65, sex="F"), self.a)
        self.assertGreater(woman["liability"], man["liability"])

    def test_higher_discount_rate_lowers_liability(self):
        members = [MemberData("A", 40, 40_000, 5)]
        low = value_scheme(members, Assumptions(discount_rate=0.03))["total_liability"]
        high = value_scheme(members, Assumptions(discount_rate=0.06))["total_liability"]
        self.assertGreater(low, high)


class PensionViewTests(TestCase):
    def test_add_value_and_remove_member(self):
        self.assertContains(self.client.get("/pensions/"), "No members yet")
        self.client.post("/pensions/", {"name": "Ann", "sex": "F", "age": 50, "salary": 40000,
                                        "service": 20, "retirement_age": 65})
        self.assertContains(self.client.get("/pensions/"), "Total liability")
        member = Member.objects.get(name="Ann")
        self.client.post(f"/pensions/members/{member.pk}/delete/")
        self.assertFalse(Member.objects.exists())
