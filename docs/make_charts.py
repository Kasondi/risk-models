"""Rebuild the README charts and cover image from the model's own output.

Run: pip install numpy matplotlib && python3 docs/make_charts.py
"""
import os, sys, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import actuarial_risk_model as m

out = os.path.dirname(os.path.abspath(__file__))
c = m.Company(); s = m.generate_scenarios(c)
base_l = m.simulate_losses(c, s); base = m.assess(c, base_l)
best_l = m.simulate_losses(c, s, frozenset("AD")); best = m.assess(c, best_l)

TEAL, GREY, RED, INK, MUTED = "#0f766e", "#b8bfc6", "#c2410c", "#16191d", "#5b636e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#d0d4d8",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False})

# 1. Solvency ratio before/after vs appetite
fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
vals = [base["solvency_ratio"] * 100, best["solvency_ratio"] * 100]
bars = ax.barh(["After (A + D)", "Before"][::-1], vals, color=[GREY, TEAL], height=0.55)
ax.axvline(150, color=RED, lw=2, ls="--"); ax.text(148, 0.5, "Board\nminimum\n150%", color=RED, fontsize=9.5, va="center", ha="right")
for b, v in zip(bars, vals):
    ax.text(v - 3, b.get_y() + b.get_height() / 2, f"{v:.0f}%", ha="right", va="center", color="white", fontweight="bold")
ax.set_xlim(0, 180); ax.set_xlabel("Solvency ratio (own funds ÷ capital required)")
ax.set_title("Solvency ratio rises from 121% to 157%", loc="left", color=INK, fontweight="bold", pad=12)
fig.tight_layout(); fig.savefig(f"{out}/solvency.png"); plt.close(fig)

# 2. Distribution of one-year results before/after, with 1-in-200 loss
fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
rb, ra = -base["total"], -best["total"]  # positive = profit
bins = np.linspace(-500, 300, 121)
ax.hist(rb, bins=bins, color=GREY, alpha=.9, label="Before")
ax.hist(ra, bins=bins, color=TEAL, alpha=.75, label="After (A + D)")
vb, va = -m.var(base["total"]), -m.var(best["total"])
ax.axvline(vb, color=MUTED, lw=1.6, ls="--"); ax.axvline(va, color=TEAL, lw=1.6, ls="--")
ax.annotate(f"1-in-200 loss\nbefore: {abs(vb):.0f}m", xy=(vb, 0.55), xycoords=("data", "axes fraction"), xytext=(-6, 0), textcoords="offset points", ha="right", color=MUTED, fontsize=9.5)
ax.annotate(f"after:\n{abs(va):.0f}m", xy=(va, 0.55), xycoords=("data", "axes fraction"), xytext=(6, 0), textcoords="offset points", ha="left", color=TEAL, fontsize=9.5, fontweight="bold")
ax.set_yscale("log"); ax.set_yticks([])
ax.set_xlabel("One-year result (m), from 200,000 simulated years"); ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.02))
ax.set_title("The worst years get less severe after mitigation", loc="left", color=INK, fontweight="bold")
fig.tight_layout(); fig.savefig(f"{out}/distribution.png"); plt.close(fig)

# 3. Cover image for the portfolio card (1200x630)
fig = plt.figure(figsize=(8, 4.2), dpi=150); fig.patch.set_facecolor("#0f766e")
ax = fig.add_axes([0, 0, 1, 0.5]); ax.set_facecolor("#0f766e")
ax.hist(rb, bins=bins, color="#5eead4", alpha=.35); ax.hist(ra, bins=bins, color="white", alpha=.85)
ax.set_yscale("log"); ax.set_xlim(bins[0], bins[-1]); ax.axis("off")
fig.text(0.06, 0.7, "121% → 157%", color="white", fontsize=44, fontweight="bold", va="center")
fig.text(0.06, 0.56, "solvency ratio after mitigation", color="#ccfbf1", fontsize=17, va="center")
fig.savefig(f"{out}/cover.png", facecolor=fig.get_facecolor()); plt.close(fig)
