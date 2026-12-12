"""Life contingencies: mortality, life insurance and annuity values.

Plain Python with no Django imports, so it can be tested and reused on its own
(the pensions app uses it too).

Mortality follows the Gompertz-Makeham law  mu_x = A + B * c**x.
The default parameters are those of the Standard Ultimate Life Table (SULT)
from Dickson, Hardy & Waters, "Actuarial Mathematics for Life Contingent Risks".

All values use whole years: benefits are paid at the end of the year of death,
annuities are paid at the start of each year (annuity-due).
"""

import math
from dataclasses import dataclass

MAX_AGE = 120  # everyone is assumed to die before this age


@dataclass(frozen=True)
class Mortality:
    A: float = 0.00022
    B: float = 2.7e-6
    c: float = 1.124

    def p(self, x: int) -> float:
        """Probability a life aged x survives one year."""
        if x >= MAX_AGE - 1:
            return 0.0
        return math.exp(-self.A - self.B * self.c**x * (self.c - 1) / math.log(self.c))

    def q(self, x: int) -> float:
        """Probability a life aged x dies within one year."""
        return 1.0 - self.p(x)

    def tpx(self, t: int, x: int) -> float:
        """Probability a life aged x survives t years."""
        result = 1.0
        for k in range(t):
            result *= self.p(x + k)
        return result


DEFAULT_MORTALITY = Mortality()


def _years(x: int, n: int | None) -> int:
    """Number of years to sum over: n if given, otherwise to the end of the table."""
    remaining = MAX_AGE - x
    return remaining if n is None else min(n, remaining)


def annuity_due(x, i, n=None, mort=DEFAULT_MORTALITY):
    """Present value of 1 a year paid in advance while alive (for n years, or for life)."""
    v = 1 / (1 + i)
    total, survival = 0.0, 1.0
    for k in range(_years(x, n)):
        total += v**k * survival
        survival *= mort.p(x + k)
    return total


def term_insurance(x, i, n=None, mort=DEFAULT_MORTALITY):
    """Present value of 1 paid at the end of the year of death within n years (or whole life)."""
    v = 1 / (1 + i)
    total, survival = 0.0, 1.0
    for k in range(_years(x, n)):
        total += v ** (k + 1) * survival * mort.q(x + k)
        survival *= mort.p(x + k)
    return total


def whole_life_insurance(x, i, mort=DEFAULT_MORTALITY):
    return term_insurance(x, i, None, mort)


def pure_endowment(x, i, n, mort=DEFAULT_MORTALITY):
    """Present value of 1 paid in n years if the life is still alive."""
    return (1 / (1 + i)) ** n * mort.tpx(n, x)


def endowment_insurance(x, i, n, mort=DEFAULT_MORTALITY):
    """Pays 1 on death within n years, or 1 at the end of n years if alive."""
    return term_insurance(x, i, n, mort) + pure_endowment(x, i, n, mort)


def deferred_annuity_due(x, i, defer, mort=DEFAULT_MORTALITY):
    """Life annuity-due of 1 a year starting in `defer` years (e.g. at retirement)."""
    return pure_endowment(x, i, defer, mort) * annuity_due(x + defer, i, None, mort)


def life_table(start_age=0, radix=100_000, mort=DEFAULT_MORTALITY):
    """Rows of a life table: age, lx (alive), dx (deaths), qx, ex (curtate life expectancy)."""
    rows, lx = [], float(radix)
    for age in range(start_age, MAX_AGE):
        qx = mort.q(age)
        rows.append({"age": age, "lx": lx, "dx": lx * qx, "qx": qx})
        lx *= 1 - qx
    # curtate expectation e_x = sum_{k>=1} l_{x+k} / l_x, built backwards
    future = 0.0
    for idx in range(len(rows) - 1, -1, -1):
        rows[idx]["ex"] = future / rows[idx]["lx"] if rows[idx]["lx"] > 0 else 0.0
        future += rows[idx]["lx"]
    return rows


PRODUCTS = {
    "whole_life": "Whole life insurance",
    "term": "Term insurance",
    "endowment": "Endowment insurance",
    "annuity": "Life annuity (immediate, paid in advance)",
}


def quote(product, age, amount, interest, term=None, mort=DEFAULT_MORTALITY):
    """Price a single policy.

    `amount` is the sum assured for insurance, or the yearly payment for an annuity.
    Returns the single premium, the level annual premium and the factors used.
    """
    if product not in PRODUCTS:
        raise ValueError(f"Unknown product: {product}")
    if product in ("term", "endowment") and not term:
        raise ValueError("Term and endowment policies need a term in years.")
    if not 0 <= age < MAX_AGE - 1:
        raise ValueError(f"Age must be between 0 and {MAX_AGE - 2}.")

    if product == "whole_life":
        factor = whole_life_insurance(age, interest, mort)
        premium_years = None  # premiums paid for life
    elif product == "term":
        factor = term_insurance(age, interest, term, mort)
        premium_years = term
    elif product == "endowment":
        factor = endowment_insurance(age, interest, term, mort)
        premium_years = term
    else:  # annuity: bought with one single premium
        factor = annuity_due(age, interest, None, mort)
        premium_years = 1

    single_premium = amount * factor
    premium_annuity = annuity_due(age, interest, premium_years, mort)
    return {
        "product": PRODUCTS[product],
        "factor": factor,
        "single_premium": single_premium,
        "premium_annuity": premium_annuity,
        "annual_premium": single_premium / premium_annuity,
        "life_expectancy": life_table(age, mort=mort)[0]["ex"],
    }
