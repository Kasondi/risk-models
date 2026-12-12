"""
Enterprise Risk Assessment & Mitigation Model
=============================================
Role: Risk Management Actuary
Company: "Northwind General Insurance" (fictional property & casualty insurer)

PART 1 - RISK ASSESSMENT
    Monte Carlo simulation (1-year horizon) of the company's main risks:
      1. Underwriting risk  - attritional claims (compound Poisson) + catastrophes (Pareto)
      2. Equity market risk - lognormal equity returns
      3. Interest rate risk - asset/liability duration mismatch
      4. Credit risk        - Vasicek one-factor default model on corporate bonds
      5. Operational risk   - frequency/severity model (fraud, cyber, IT failure, legal)
    Risks are correlated through a Gaussian factor structure.
    Outputs: standalone and aggregate VaR / TVaR, capital requirement (SCR at 99.5%,
    Solvency II style), solvency ratio, probability of ruin, diversification benefit
    and a ranked risk register.

PART 2 - RISK MITIGATION
    Candidate counter-measures, each with a cost:
      A. Quota-share reinsurance      (underwriting)
      B. Catastrophe excess-of-loss   (underwriting / cat)
      C. Equity put-option hedge      (market)
      D. Receiver interest-rate swap  (interest rate / ALM)
      E. Credit quality upgrade       (credit)
      F. Operational controls + cyber insurance (operational)
    Every combination (2^6 = 64) is re-simulated with the SAME random numbers
    (common random numbers), and the cheapest programme that meets the board's
    risk appetite is recommended.

Run:  python3 actuarial_risk_model.py
Only requires numpy.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from statistics import NormalDist

import numpy as np

N_SIMS = 200_000
SEED = 2026
CONF = 0.995              # Solvency II calibration
TARGET_SOLVENCY = 1.50    # risk appetite: own funds >= 150% of SCR
MAX_RUIN_PROB = 0.002     # risk appetite: P(own funds exhausted) <= 0.2%
_N = NormalDist()


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def norm_cdf(x: np.ndarray) -> np.ndarray:
    """Vectorised standard normal CDF (Abramowitz-Stegun 7.1.26, |err| < 1.5e-7)."""
    z = np.abs(x) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * z)
    poly = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741
           + t * (-1.453152027 + t * 1.061405429))))
    erf = 1.0 - poly * np.exp(-z * z)
    return 0.5 * (1.0 + np.sign(x) * erf)


def var(losses: np.ndarray, q: float = CONF) -> float:
    return float(np.quantile(losses, q))


def tvar(losses: np.ndarray, q: float = CONF) -> float:
    v = np.quantile(losses, q)
    return float(losses[losses >= v].mean())


def lognormal_params(mean: float, cv: float) -> tuple[float, float]:
    """Convert mean & coefficient of variation into lognormal mu, sigma."""
    sigma2 = math.log(1.0 + cv ** 2)
    return math.log(mean) - sigma2 / 2.0, math.sqrt(sigma2)


# ----------------------------------------------------------------------------
# Company profile (all figures in $ millions)
# ----------------------------------------------------------------------------
@dataclass
class Company:
    name: str = "Northwind General Insurance (fictional)"
    own_funds: float = 520.0            # available capital
    premium: float = 1_000.0            # net earned premium
    expense_ratio: float = 0.28
    # underwriting
    attritional_mean: float = 620.0
    attritional_cv: float = 0.06
    cat_freq: float = 0.6               # expected cat events per year
    cat_min: float = 15.0               # Pareto scale (smallest modelled cat)
    cat_alpha: float = 1.5              # Pareto tail index (heavy tail)
    # investments
    equity: float = 450.0
    equity_mu: float = 0.06
    equity_sigma: float = 0.20
    bonds: float = 2_400.0
    bond_duration: float = 4.5
    liabilities: float = 2_300.0        # best-estimate reserves
    liab_duration: float = 7.0
    rate_vol: float = 0.009             # 1-yr std dev of parallel rate shift
    # credit: (exposure, 1-yr PD, LGD, yield spread)
    credit_book: dict = field(default_factory=lambda: {
        "AA":  (500.0, 0.0005, 0.45, 0.006),
        "A":   (600.0, 0.0012, 0.45, 0.009),
        "BBB": (600.0, 0.0040, 0.50, 0.014),
        "BB":  (300.0, 0.0150, 0.55, 0.030),
    })
    credit_rho: float = 0.20            # asset correlation (Basel style)
    # operational
    op_freq: float = 3.0
    op_sev_mean: float = 4.0
    op_sev_cv: float = 3.0
    # correlations between drivers: equity shock, rate shock, credit factor
    # (signs chosen so a positive draw is "bad" for every driver)
    corr: np.ndarray = field(default_factory=lambda: np.array([
        [1.00, 0.30, 0.55],   # equity crash
        [0.30, 1.00, 0.20],   # rates fall
        [0.55, 0.20, 1.00],   # credit stress
    ]))


# ----------------------------------------------------------------------------
# Random scenarios (generated once, reused for every strategy = fair comparison)
# ----------------------------------------------------------------------------
@dataclass
class Scenarios:
    z_attr: np.ndarray
    cat_losses: np.ndarray      # shape (N, K) individual cat event losses (0 = no event)
    z_eq: np.ndarray
    z_rate: np.ndarray
    z_cred: np.ndarray
    op_losses: np.ndarray       # shape (N, M) individual op-loss events
    op_u: np.ndarray            # uniforms for thinning op frequency under controls


def generate_scenarios(c: Company, n: int = N_SIMS, seed: int = SEED) -> Scenarios:
    rng = np.random.default_rng(seed)

    # Correlated market / rate / credit drivers via Cholesky
    L = np.linalg.cholesky(c.corr)
    z = rng.standard_normal((n, 3)) @ L.T

    # Catastrophes: Poisson count, Pareto severities
    k_max = 12
    n_cat = np.minimum(rng.poisson(c.cat_freq, n), k_max)
    sev = c.cat_min * (1.0 - rng.random((n, k_max))) ** (-1.0 / c.cat_alpha)
    cat = np.where(np.arange(k_max) < n_cat[:, None], sev, 0.0)

    # Operational losses: Poisson count, lognormal severities
    m_max = 20
    n_op = np.minimum(rng.poisson(c.op_freq, n), m_max)
    mu, s = lognormal_params(c.op_sev_mean, c.op_sev_cv)
    op_sev = rng.lognormal(mu, s, (n, m_max))
    op = np.where(np.arange(m_max) < n_op[:, None], op_sev, 0.0)

    return Scenarios(
        z_attr=rng.standard_normal(n),
        cat_losses=cat,
        z_eq=z[:, 0], z_rate=z[:, 1], z_cred=z[:, 2],
        op_losses=op,
        op_u=rng.random((n, m_max)),
    )


# ----------------------------------------------------------------------------
# Mitigation strategies
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Mitigation:
    code: str
    name: str
    targets: str
    description: str


MITIGATIONS = [
    Mitigation("A", "Quota-share reinsurance 30%", "Underwriting",
               "Cede 30% of premium & claims; ceding commission covers expenses minus a 3% margin."),
    Mitigation("B", "Cat XL 250 xs 40 per event", "Catastrophe",
               "Reinsurer pays per-event cat losses between 40m and 290m; priced at 2.0x expected recovery."),
    Mitigation("C", "Equity put hedge (80% strike, 70%)", "Market",
               "Buy 1-yr puts on 70% of equity book; cost = 1.3x expected payoff."),
    Mitigation("D", "Receiver swap closing 80% of duration gap", "Interest rate",
               "Receive-fixed swap; cost 4bp running on notional."),
    Mitigation("E", "Sell BB, rotate to AA/A", "Credit",
               "Replace sub-investment-grade bonds; cost = foregone spread."),
    Mitigation("F", "Op-risk controls + cyber cover", "Operational",
               "Controls cut event frequency 40%; insurance caps any single event at 10m. Cost 6m p.a."),
]


# ----------------------------------------------------------------------------
# Loss engine: returns losses by risk type (positive = loss of own funds)
# ----------------------------------------------------------------------------
def simulate_losses(c: Company, s: Scenarios, active: frozenset[str] = frozenset()) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    costs: dict[str, float] = {}

    # ---- 1. Underwriting (attritional + cat) -------------------------------
    mu, sig = lognormal_params(c.attritional_mean, c.attritional_cv)
    attritional = np.exp(mu + sig * s.z_attr)
    cat = s.cat_losses.copy()

    if "B" in active:                                   # Cat XL per event
        retention, limit, loading = 40.0, 250.0, 2.0
        recovery = np.clip(cat - retention, 0.0, limit)
        cat = cat - recovery
        costs["B"] = loading * recovery.sum(axis=1).mean()

    expenses = c.expense_ratio * c.premium
    uw_result = c.premium - expenses - attritional - cat.sum(axis=1)

    if "A" in active:                                   # Quota share
        q, margin = 0.30, 0.03
        # cede q of (premium - claims); commission = q*expenses; reinsurer keeps a margin
        ceded = q * (c.premium - expenses - attritional - cat.sum(axis=1))
        uw_result = uw_result - ceded
        costs["A"] = q * c.premium * margin
    out["Underwriting"] = -uw_result

    # ---- 2. Equity market ---------------------------------------------------
    eq_ret = np.exp(c.equity_mu - 0.5 * c.equity_sigma ** 2 - c.equity_sigma * s.z_eq) - 1.0
    eq_pnl = c.equity * eq_ret
    if "C" in active:
        hedge_ratio, strike = 0.70, 0.80
        payoff = hedge_ratio * c.equity * np.maximum(strike - (1.0 + eq_ret), 0.0)
        eq_pnl = eq_pnl + payoff
        costs["C"] = 1.3 * payoff.mean()
    out["Equity market"] = -eq_pnl

    # ---- 3. Interest rate (ALM duration gap) -------------------------------
    dr = -c.rate_vol * s.z_rate                         # positive z => rates fall
    dollar_gap = c.liab_duration * c.liabilities - c.bond_duration * c.bonds
    rate_loss = dollar_gap * (-dr)                      # liabilities rise more than assets
    if "D" in active:
        hedge = 0.80
        rate_loss = rate_loss * (1.0 - hedge)
        swap_notional = hedge * dollar_gap / 10.0       # 10-yr swap, duration ~10
        costs["D"] = 0.0004 * swap_notional
    out["Interest rate"] = rate_loss

    # ---- 4. Credit (Vasicek large-portfolio) -------------------------------
    book = dict(c.credit_book)
    if "E" in active:
        bb_exp, _, _, bb_spread = book.pop("BB")
        aa_exp, aa_pd, aa_lgd, aa_spread = book["AA"]
        a_exp, a_pd, a_lgd, a_spread = book["A"]
        book["AA"] = (aa_exp + bb_exp / 2, aa_pd, aa_lgd, aa_spread)
        book["A"] = (a_exp + bb_exp / 2, a_pd, a_lgd, a_spread)
        costs["E"] = bb_exp * (bb_spread - (aa_spread + a_spread) / 2) * 0.5  # net of lower expected default
    credit_loss = np.zeros_like(s.z_cred)
    rho = c.credit_rho
    for exp_, pd_, lgd, _ in book.values():
        threshold = _N.inv_cdf(pd_)
        dr_cond = norm_cdf((threshold + math.sqrt(rho) * s.z_cred) / math.sqrt(1.0 - rho))
        credit_loss += exp_ * lgd * dr_cond
    out["Credit"] = credit_loss

    # ---- 5. Operational ----------------------------------------------------
    op = s.op_losses
    if "F" in active:
        keep = s.op_u >= 0.40                           # 40% of events prevented
        op = np.where(keep, np.minimum(op, 10.0), 0.0)
        costs["F"] = 6.0
    out["Operational"] = op.sum(axis=1)

    out["_mitigation_cost"] = np.full_like(s.z_attr, sum(costs.values()))
    return out


# ----------------------------------------------------------------------------
# Metrics
# ----------------------------------------------------------------------------
RISKS = ["Underwriting", "Equity market", "Interest rate", "Credit", "Operational"]


def assess(c: Company, losses: dict[str, np.ndarray]) -> dict:
    total = sum(losses[r] for r in RISKS) + losses["_mitigation_cost"]
    expected = float(total.mean())
    # SCR = unexpected loss at 99.5% (VaR minus expected result)
    scr = var(total) - expected
    standalone = {r: var(losses[r]) - losses[r].mean() for r in RISKS}
    sum_standalone = sum(standalone.values())
    own_funds_after = c.own_funds - total
    return {
        "expected_result": -expected,
        "scr": scr,
        "tvar": tvar(total) - expected,
        "solvency_ratio": c.own_funds / scr,
        "ruin_prob": float((own_funds_after < 0).mean()),
        "standalone": standalone,
        "diversification": 1.0 - scr / sum_standalone,
        "mitigation_cost": float(losses["_mitigation_cost"][0]),
        "total": total,
    }


def risk_register(c: Company, losses: dict[str, np.ndarray], m: dict) -> list[dict]:
    """Score each risk on likelihood (1-5) and impact (1-5) like a corporate risk register."""
    rows = []
    for r in RISKS:
        x = losses[r] - losses[r].mean()
        p_big = float((x > 0.05 * c.own_funds).mean())          # P(unexpected loss > 5% of capital)
        impact_pct = (var(losses[r]) - losses[r].mean()) / c.own_funds
        likelihood = int(np.digitize(p_big, [0.01, 0.05, 0.15, 0.30]) + 1)
        impact = int(np.digitize(impact_pct, [0.05, 0.10, 0.20, 0.35]) + 1)
        score = likelihood * impact
        rating = "HIGH" if score >= 15 else "MEDIUM" if score >= 8 else "LOW"
        rows.append(dict(risk=r, p_big=p_big, impact_pct=impact_pct, likelihood=likelihood,
                         impact=impact, score=score, rating=rating,
                         share=m["standalone"][r] / sum(m["standalone"].values())))
    return sorted(rows, key=lambda d: d["score"], reverse=True)


# ----------------------------------------------------------------------------
# Reporting
# ----------------------------------------------------------------------------
def line(ch: str = "-", n: int = 88) -> str:
    return ch * n


def print_assessment(c: Company, m: dict, reg: list[dict], title: str) -> None:
    print(line("="))
    print(title)
    print(line("="))
    print(f"Company           : {c.name}")
    print(f"Own funds         : {c.own_funds:10,.1f} m")
    print(f"Expected result   : {m['expected_result']:10,.1f} m  (after mitigation costs: {m['mitigation_cost']:.1f} m)")
    print(f"SCR (VaR 99.5%)   : {m['scr']:10,.1f} m")
    print(f"TVaR 99.5%        : {m['tvar']:10,.1f} m")
    print(f"Solvency ratio    : {m['solvency_ratio']:10.0%}   (appetite >= {TARGET_SOLVENCY:.0%})")
    print(f"P(ruin, 1 year)   : {m['ruin_prob']:10.3%}   (appetite <= {MAX_RUIN_PROB:.1%})")
    print(f"Diversification   : {m['diversification']:10.1%}")
    print()
    print("RISK REGISTER")
    print(f"{'Risk':<16}{'Standalone SCR':>15}{'% of total':>12}{'P(loss>5% cap)':>16}"
          f"{'L':>4}{'I':>4}{'Score':>7}{'Rating':>9}")
    print(line())
    for row in reg:
        print(f"{row['risk']:<16}{m['standalone'][row['risk']]:>13,.1f} m{row['share']:>12.1%}"
              f"{row['p_big']:>16.2%}{row['likelihood']:>4}{row['impact']:>4}{row['score']:>7}{row['rating']:>9}")
    print()


def verdict(m: dict) -> bool:
    return m["solvency_ratio"] >= TARGET_SOLVENCY and m["ruin_prob"] <= MAX_RUIN_PROB


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main() -> None:
    c = Company()
    s = generate_scenarios(c)

    # ---------------- PART 1: ASSESS ----------------
    base_losses = simulate_losses(c, s)
    base = assess(c, base_losses)
    base_reg = risk_register(c, base_losses, base)
    print_assessment(c, base, base_reg, "PART 1 - BASELINE RISK ASSESSMENT")
    print("Within risk appetite?", "YES" if verdict(base) else "NO - action required")
    print()

    # ---------------- PART 2: COUNTER ---------------
    print(line("="))
    print("PART 2 - MITIGATION ANALYSIS")
    print(line("="))
    print("Individual counter-measures (each tested alone against the baseline):")
    print(f"{'Code':<5}{'Measure':<42}{'Cost':>8}{'SCR saved':>11}{'Saved/Cost':>12}{'New ratio':>11}")
    print(line())
    for mit in MITIGATIONS:
        m = assess(c, simulate_losses(c, s, frozenset(mit.code)))
        saved = base["scr"] - m["scr"]
        eff = saved / m["mitigation_cost"] if m["mitigation_cost"] else float("inf")
        print(f"{mit.code:<5}{mit.name:<42}{m['mitigation_cost']:>6.1f} m{saved:>9.1f} m{eff:>12.1f}"
              f"{m['solvency_ratio']:>11.0%}")
    print()

    # Evaluate every combination and pick the cheapest that meets appetite.
    # Tie-break: highest expected result after cost, then highest solvency ratio.
    results = []
    codes = [m.code for m in MITIGATIONS]
    for k in range(len(codes) + 1):
        for combo in itertools.combinations(codes, k):
            m = assess(c, simulate_losses(c, s, frozenset(combo)))
            results.append((combo, m))

    feasible = [(cb, m) for cb, m in results if verdict(m)]
    print(f"Combinations tested: {len(results)};  meeting risk appetite: {len(feasible)}")
    if not feasible:
        best_cb, best = max(results, key=lambda r: r[1]["solvency_ratio"])
        print("No programme meets appetite -> recommend capital raise in addition to:")
    else:
        best_cb, best = min(feasible, key=lambda r: (r[1]["mitigation_cost"], -r[1]["solvency_ratio"]))
        print("Recommended (cheapest programme meeting appetite):")
    for code in best_cb:
        mit = next(x for x in MITIGATIONS if x.code == code)
        print(f"  [{mit.code}] {mit.name:<42} -> {mit.targets}: {mit.description}")
    print()

    print("Top 5 feasible programmes by cost:")
    for cb, m in sorted(feasible, key=lambda r: r[1]["mitigation_cost"])[:5]:
        print(f"  {'+'.join(cb) or '(none)':<14} cost {m['mitigation_cost']:6.1f} m   "
              f"SCR {m['scr']:7.1f} m   ratio {m['solvency_ratio']:5.0%}   ruin {m['ruin_prob']:.3%}")
    print()

    best_losses = simulate_losses(c, s, frozenset(best_cb))
    print_assessment(c, best, risk_register(c, best_losses, best),
                     "POST-MITIGATION RISK PROFILE (" + "+".join(best_cb) + ")")

    # ---------------- BEFORE / AFTER SUMMARY ---------
    print(line("="))
    print("BEFORE vs AFTER")
    print(line("="))
    rows = [
        ("SCR (m)", base["scr"], best["scr"], "{:,.1f}"),
        ("TVaR 99.5% (m)", base["tvar"], best["tvar"], "{:,.1f}"),
        ("Solvency ratio", base["solvency_ratio"], best["solvency_ratio"], "{:.0%}"),
        ("P(ruin)", base["ruin_prob"], best["ruin_prob"], "{:.3%}"),
        ("Expected result (m)", base["expected_result"], best["expected_result"], "{:,.1f}"),
        ("1-in-200 loss (m)", var(base["total"]), var(best["total"]), "{:,.1f}"),
    ]
    print(f"{'Metric':<22}{'Before':>14}{'After':>14}")
    for name, b, a, fmt in rows:
        print(f"{name:<22}{fmt.format(b):>14}{fmt.format(a):>14}")
    roc_before = base["expected_result"] / base["scr"]
    roc_after = best["expected_result"] / best["scr"]
    print(f"{'Return on capital':<22}{roc_before:>14.1%}{roc_after:>14.1%}")
    print()
    print("Interpretation: the programme gives up some expected profit (mitigation cost) to cut")
    print("tail risk; capital released and return on risk capital show whether that trade is worth it.")


if __name__ == "__main__":
    main()
