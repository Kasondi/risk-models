"""Life contingencies: mortality, life insurance and annuity values.

Plain Python with no Django imports, so it can be tested and reused on its own
(the pensions app uses it too).

Mortality tables are the ones in the Orange Book ("Formulae and Tables for
Examinations"), taken from the official 92-series file published by the
Institute and Faculty of Actuaries (CMI), stored in life/tables/:

  AM92      assured males, two-year select and ultimate
  PMA92C20  male pensioners, PMA92 projected to calendar year 2020
  PFA92C20  female pensioners, PFA92 projected to calendar year 2020

All values use whole years: benefits are paid at the end of the year of death,
annuities are paid at the start of each year (annuity-due). At 4% and 6% the
results match the values printed in the Orange Book.
"""

import csv
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

TABLES_DIR = Path(__file__).parent / "tables"


@dataclass(frozen=True)
class Table:
    code: str
    name: str
    ultimate: dict = field(repr=False)  # age -> q_x
    select_0: dict = field(default_factory=dict, repr=False)  # age -> q_[x]
    select_1: dict = field(default_factory=dict, repr=False)  # age -> q_[x-1]+1

    @property
    def min_age(self):
        return min(self.ultimate)

    @property
    def max_age(self):
        return max(self.ultimate)  # q = 1 at this age

    @property
    def has_select(self):
        return bool(self.select_0)

    @property
    def max_select_age(self):
        return max(self.select_0) if self.select_0 else None

    def check_age(self, x, select=False):
        top = self.max_select_age if select else self.max_age - 1
        if not self.min_age <= x <= top:
            kind = "select " if select else ""
            raise ValueError(f"{self.code} {kind}rates cover ages {self.min_age} to {top}.")

    def qs(self, x, select=False):
        """Death probabilities for each future year of a life aged x now:
        [q for year 1, q for year 2, ...] up to the end of the table.

        With select=True the life has just been accepted for insurance at age x,
        so the first two years use the lower select rates q_[x] and q_[x]+1.
        """
        self.check_age(x, select)
        result = [self.ultimate[age] for age in range(x, self.max_age + 1)]
        if select:
            result[0] = self.select_0[x]
            if x + 1 in self.select_1:
                result[1] = self.select_1[x + 1]
        return result


def _read_csv(name):
    with open(TABLES_DIR / name, newline="") as f:
        return list(csv.DictReader(f))


def _column(rows, col):
    return {int(r["age"]): float(r[col]) for r in rows if r[col] != ""}


def improvement_factor(x, year=2020, base_year=1992):
    """CMI 92-series reduction factor RF(x, t): the Orange Book's C20 tables are
    the 1992 base rates multiplied by this, with t = 2020 - 1992 = 28 years."""
    if x < 60:
        alpha, f = 0.13, 0.55
    elif x <= 110:
        alpha = 1 - 0.87 * (110 - x) / 50
        f = (0.55 * (110 - x) + 0.29 * (x - 60)) / 50
    else:
        alpha, f = 1.0, 0.29
    return alpha + (1 - alpha) * (1 - f) ** ((year - base_year) / 20)


def _projected(rows):
    base = _column(rows, "q")
    q = {x: v * improvement_factor(x) for x, v in base.items()}
    q[max(q)] = 1.0  # end of table: everyone dies
    return q


@lru_cache(maxsize=None)
def get_table(code):
    if code == "AM92":
        rows = _read_csv("am92.csv")
        return Table(
            "AM92",
            "AM92 – assured males (select and ultimate)",
            ultimate=_column(rows, "q_ultimate"),
            select_0=_column(rows, "q_select_0"),
            select_1=_column(rows, "q_select_1"),
        )
    if code == "PMA92C20":
        return Table("PMA92C20", "PMA92C20 – male pensioners", _projected(_read_csv("pma92.csv")))
    if code == "PFA92C20":
        return Table("PFA92C20", "PFA92C20 – female pensioners", _projected(_read_csv("pfa92.csv")))
    raise ValueError(f"Unknown mortality table: {code}")


TABLES = {
    "AM92": "AM92 – assured males",
    "PMA92C20": "PMA92C20 – male pensioners",
    "PFA92C20": "PFA92C20 – female pensioners",
}
DEFAULT_TABLE = "AM92"


# ---------------------------------------------------------------------------
# Building blocks. Each takes a list of death probabilities `qs` (from
# Table.qs) so the same code works for any table, select or ultimate.
# ---------------------------------------------------------------------------

def _annuity_due(qs, i, n=None):
    v = 1 / (1 + i)
    years = len(qs) if n is None else min(n, len(qs))
    total, survival = 0.0, 1.0
    for k in range(years):
        total += v**k * survival
        survival *= 1 - qs[k]
    return total


def _term_insurance(qs, i, n=None):
    v = 1 / (1 + i)
    years = len(qs) if n is None else min(n, len(qs))
    total, survival = 0.0, 1.0
    for k in range(years):
        total += v ** (k + 1) * survival * qs[k]
        survival *= 1 - qs[k]
    return total


def _survival(qs, n):
    result = 1.0
    for k in range(min(n, len(qs))):
        result *= 1 - qs[k]
    return result if n <= len(qs) else 0.0


# ---------------------------------------------------------------------------
# Public functions, named like the Orange Book symbols.
# ---------------------------------------------------------------------------

def annuity_due(x, i, n=None, table=DEFAULT_TABLE, select=False):
    """ä_x (or ä_x:n): 1 a year paid in advance while alive, for n years or for life."""
    return _annuity_due(get_table(table).qs(x, select), i, n)


def term_insurance(x, i, n=None, table=DEFAULT_TABLE, select=False):
    """A^1_x:n: 1 paid at the end of the year of death within n years (whole life if n is None)."""
    return _term_insurance(get_table(table).qs(x, select), i, n)


def whole_life_insurance(x, i, table=DEFAULT_TABLE, select=False):
    """A_x."""
    return term_insurance(x, i, None, table, select)


def pure_endowment(x, i, n, table=DEFAULT_TABLE, select=False):
    """nE_x: 1 paid in n years if the life is still alive."""
    return (1 / (1 + i)) ** n * _survival(get_table(table).qs(x, select), n)


def endowment_insurance(x, i, n, table=DEFAULT_TABLE, select=False):
    """A_x:n: 1 on death within n years, or 1 at the end of n years if alive."""
    return term_insurance(x, i, n, table, select) + pure_endowment(x, i, n, table, select)


def deferred_annuity_due(x, i, defer, table=DEFAULT_TABLE):
    """n|ä_x: life annuity-due of 1 a year starting in `defer` years (e.g. at retirement)."""
    t = get_table(table)
    if x + defer > t.max_age:
        return 0.0
    return pure_endowment(x, i, defer, table) * annuity_due(x + defer, i, None, table)


def life_table(table=DEFAULT_TABLE, radix=100_000):
    """Rows of the ultimate life table: age, lx, dx, qx, ex (curtate life expectancy),
    plus select rates where the table has them."""
    t = get_table(table)
    rows, lx = [], float(radix)
    for age in range(t.min_age, t.max_age + 1):
        qx = t.ultimate[age]
        rows.append({
            "age": age, "lx": lx, "dx": lx * qx, "qx": qx,
            "q_select_0": t.select_0.get(age), "q_select_1": t.select_1.get(age),
        })
        lx *= 1 - qx
    future = 0.0
    for idx in range(len(rows) - 1, -1, -1):
        rows[idx]["ex"] = future / rows[idx]["lx"] if rows[idx]["lx"] > 0 else 0.0
        future += rows[idx]["lx"]
    return rows


def life_expectancy(x, table=DEFAULT_TABLE, select=False):
    """Curtate expectation of life e_x."""
    qs = get_table(table).qs(x, select)
    total, survival = 0.0, 1.0
    for q in qs:
        survival *= 1 - q
        total += survival
    return total


def survival_curve(x, table=DEFAULT_TABLE, select=False):
    """Probability of being alive at each future age, for a chart."""
    qs = get_table(table).qs(x, select)
    ages, probs, survival = [], [], 1.0
    for k, q in enumerate(qs):
        ages.append(x + k)
        probs.append(survival)
        survival *= 1 - q
    return ages, probs


PRODUCTS = {
    "whole_life": "Whole life insurance",
    "term": "Term insurance",
    "endowment": "Endowment insurance",
    "annuity": "Life annuity (immediate, paid in advance)",
}


def quote(product, age, amount, interest, term=None, table=DEFAULT_TABLE, select=False):
    """Price a single policy.

    `amount` is the sum assured for insurance, or the yearly payment for an annuity.
    Returns the single premium, the level annual premium and the factors used.
    """
    if product not in PRODUCTS:
        raise ValueError(f"Unknown product: {product}")
    if product in ("term", "endowment") and not term:
        raise ValueError("Term and endowment policies need a term in years.")
    t = get_table(table)
    if select and not t.has_select:
        raise ValueError(f"{table} has no select rates. Untick 'select' or choose AM92.")
    t.check_age(age, select)

    qs = t.qs(age, select)
    if product == "whole_life":
        factor = _term_insurance(qs, interest)
        premium_years = None  # premiums paid for life
    elif product == "term":
        factor = _term_insurance(qs, interest, term)
        premium_years = term
    elif product == "endowment":
        factor = _term_insurance(qs, interest, term) + (1 / (1 + interest)) ** term * _survival(qs, term)
        premium_years = term
    else:  # annuity: bought with one single premium
        factor = _annuity_due(qs, interest)
        premium_years = 1

    single_premium = amount * factor
    premium_annuity = _annuity_due(qs, interest, premium_years)
    return {
        "product": PRODUCTS[product],
        "table": t.name,
        "select": select,
        "factor": factor,
        "single_premium": single_premium,
        "premium_annuity": premium_annuity,
        "annual_premium": single_premium / premium_annuity,
        "life_expectancy": life_expectancy(age, table, select),
    }
