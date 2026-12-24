# Risk Models

**An enterprise risk model for a fictional insurer: measure how much risk it carries, then find the cheapest way to bring it within the board's risk appetite.**

The company, Northwind General Insurance, starts with a **solvency ratio of 121%**, below the board's minimum of 150%. The model tests all 64 combinations of six counter-measures and recommends the cheapest one that works: **30% quota-share reinsurance plus an interest-rate swap**. It costs 9.2m a year and lifts the solvency ratio to **157%**.

![Solvency ratio before and after mitigation](docs/solvency.png)

## What the model does

1. **Simulates 200,000 possible years** for the company (Monte Carlo, fixed seed so results are reproducible).
2. **Models five risks**, linked through correlated factors so a bad year for one can coincide with a bad year for another:
   - **Underwriting:** everyday claims (compound Poisson) plus catastrophes (Pareto)
   - **Equity market:** lognormal returns
   - **Interest rate:** mismatch between asset and liability duration
   - **Credit:** corporate bond defaults (Vasicek one-factor model)
   - **Operational:** fraud, cyber, IT failure and legal losses (frequency and severity)
3. **Measures the capital needed** to survive a 1-in-200 year, in the style of Solvency II: VaR and TVaR at 99.5%, solvency ratio, probability of ruin and diversification benefit.
4. **Ranks the risks** in a register by likelihood and impact.
5. **Tests every combination** of six counter-measures (2⁶ = 64) on the *same* simulated years, so the comparison is fair, and recommends the cheapest one that meets the board's appetite.

## Results

| | Before | After (A + D) |
|---|---:|---:|
| Capital required (SCR, 99.5% VaR) | 431.5m | 331.4m |
| Solvency ratio (appetite ≥ 150%) | 121% | **157%** |
| Probability of ruin in a year (appetite ≤ 0.2%) | 0.267% | **0.176%** |
| 1-in-200 loss | 346.2m | 277.2m |
| Expected result | 85.3m | 54.1m |
| Return on capital | 19.8% | 16.3% |

![Distribution of simulated one-year results](docs/distribution.png)

**The trade-off:** the programme gives up some expected profit, mostly profit passed to the reinsurer, in exchange for a much smaller tail. The company moves from outside its risk appetite to comfortably inside it. 44 of the 64 programmes meet the appetite; A + D is the cheapest.

### The biggest risks before mitigation

| Risk | Capital on its own | Rating |
|---|---:|---|
| Underwriting | 363.1m | High |
| Equity market | 197.9m | High |
| Interest rate | 123.5m | High |
| Operational | 109.9m | Medium |
| Credit | 37.1m | Low |

Added together these come to 831m, but the company needs only 431.5m, because the risks rarely all go wrong at once: a 48% diversification benefit.

### The counter-measures, each tested alone

| | Measure | Cost | Capital saved | Saved per 1m spent |
|---|---|---:|---:|---:|
| A | Quota-share reinsurance, 30% | 9.0m | 66.5m | 7.4 |
| B | Catastrophe excess-of-loss, 250m xs 40m | 13.8m | 84.6m | 6.1 |
| C | Equity put hedge | 2.7m | 8.0m | 3.0 |
| D | Interest-rate swap closing 80% of the duration gap | 0.2m | 19.2m | 113.5 |
| E | Sell BB bonds, buy AA/A | 3.4m | 1.7m | 0.5 |
| F | Operational controls + cyber insurance | 6.0m | 10.4m | 1.7 |

The swap (D) is by far the best value, but no single measure is enough on its own. Pairing it with reinsurance (A) is the cheapest combination that is.

## Run it yourself

```bash
pip install numpy
python3 actuarial_risk_model.py
```

It prints the full report, which is saved in [`risk_report.txt`](risk_report.txt). The figures above come from that run.

To rebuild the charts: `pip install matplotlib` then `python3 docs/make_charts.py`.

## What I'd add next

- Multi-year projection instead of a single year
- Sensitivity testing of the key assumptions, such as the correlations and catastrophe severity
- Reverse stress testing: which scenario would break the company?

---

Built by [Catherine Kasondi](https://portfolio-e7vh.onrender.com), Actuarial Science student at the University of Essex. Northwind General Insurance is fictional; all figures are model outputs, not real company data.
