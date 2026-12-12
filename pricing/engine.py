"""Premium pricing: frequency x severity with expense and profit loadings.

Plain Python with no Django imports.

    pure (risk) premium = claim frequency x average claim size
    gross premium       = (pure premium + fixed expense per policy)
                          / (1 - expense % - commission % - profit %)
"""

from dataclasses import dataclass


@dataclass
class PricingInputs:
    frequency: float  # expected claims per policy per year, e.g. 0.05
    severity: float  # average cost of one claim
    fixed_expense: float = 0.0  # admin cost per policy
    expense_pct: float = 0.0  # other expenses, as a fraction of premium (0.10 = 10%)
    commission_pct: float = 0.0
    profit_pct: float = 0.0
    policies: int = 1  # number of policies in the portfolio


def gross_premium(inp: PricingInputs) -> float:
    loading = inp.expense_pct + inp.commission_pct + inp.profit_pct
    if loading >= 1:
        raise ValueError("Expense, commission and profit percentages must add up to less than 100%.")
    return (inp.frequency * inp.severity + inp.fixed_expense) / (1 - loading)


def price(inp: PricingInputs) -> dict:
    """Premium per policy, how it splits up, and portfolio totals."""
    if inp.frequency < 0 or inp.severity < 0 or inp.policies < 1:
        raise ValueError("Frequency and severity cannot be negative, and there must be at least one policy.")

    pure = inp.frequency * inp.severity
    gross = gross_premium(inp)
    breakdown = [
        ("Expected claims (pure premium)", pure),
        ("Fixed expense", inp.fixed_expense),
        ("Other expenses", gross * inp.expense_pct),
        ("Commission", gross * inp.commission_pct),
        ("Profit", gross * inp.profit_pct),
    ]
    return {
        "pure_premium": pure,
        "gross_premium": gross,
        "loss_ratio": pure / gross if gross else 0.0,
        "breakdown": [
            {"label": label, "amount": amount, "share": amount / gross if gross else 0.0}
            for label, amount in breakdown
        ],
        "portfolio_claims": pure * inp.policies,
        "portfolio_premium": gross * inp.policies,
        "sensitivity": sensitivity(inp),
    }


def sensitivity(inp: PricingInputs, changes=(-0.2, -0.1, 0.0, 0.1, 0.2)) -> list[dict]:
    """Gross premium if frequency or severity turn out higher or lower than assumed."""
    rows = []
    for change in changes:
        f = PricingInputs(**{**inp.__dict__, "frequency": inp.frequency * (1 + change)})
        s = PricingInputs(**{**inp.__dict__, "severity": inp.severity * (1 + change)})
        rows.append({"change": change, "frequency": gross_premium(f), "severity": gross_premium(s)})
    return rows
