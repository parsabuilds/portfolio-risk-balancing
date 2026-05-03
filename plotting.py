"""All matplotlib figure generation. Each function writes a PNG and
returns its path. Style is intentionally clean (no top/right spines,
muted teal palette) to match the report's accent color #0e6e6e."""

from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from assets import ASSETS, expected_returns, covariance_matrix
from metrics import portfolio_return, portfolio_volatility, hhi
from strategies import StrategyResult


HERE = Path(__file__).parent
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)

# ---- Style --------------------------------------------------------------

ACCENT = "#0e6e6e"
ACCENT_LIGHT = "#3aa8a8"
PALETTE = {
    "Rule-Based":    "#7a1f3a",
    "Fuzzy":         "#d97706",
    "Mean-Variance": "#0e6e6e",
    "CSP+Search":    "#1f3a68",
    "Genetic":       "#3a7a3a",
}


def _style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)


# ---- Figure 1: stacked allocations across strategies (per profile) ------

def fig_allocations(profile_label: str,
                    results: list[StrategyResult]) -> Path:
    n_strat = len(results)
    n_assets = len(ASSETS)
    cmap = plt.colormaps.get_cmap("tab20")
    colors = [cmap(i / max(n_assets - 1, 1)) for i in range(n_assets)]

    fig, ax = plt.subplots(figsize=(7.0, 3.0))
    bottoms = np.zeros(n_strat)
    for j in range(n_assets):
        heights = np.array([r.weights[j] for r in results])
        ax.bar([r.name for r in results], heights,
               bottom=bottoms, color=colors[j],
               edgecolor="white", linewidth=0.6,
               label=ASSETS[j].ticker)
        bottoms += heights

    ax.set_ylabel("Allocation")
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_title(f"Allocations across strategies — {profile_label}",
                 fontsize=11, color="#222")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5),
              fontsize=8, frameon=False, ncol=1)
    _style_ax(ax)
    fig.tight_layout()

    safe = profile_label.lower().replace(" ", "_")
    out = RESULTS / f"alloc_{safe}.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out


# ---- Figure 2: risk vs. return scatter for one profile ------------------

def fig_risk_return(profile_label: str,
                    results: list[StrategyResult],
                    frontier: list[tuple[float, float]] | None = None) -> Path:
    fig, ax = plt.subplots(figsize=(5.8, 3.4))

    # Efficient frontier underlay.
    if frontier:
        xs = [v for v, _ in frontier]
        ys = [r for _, r in frontier]
        ax.plot(xs, ys, color="#aaaaaa", linewidth=1.2,
                linestyle="--", label="Efficient frontier", zorder=1)

    # Individual asset markers (small, gray).
    mu = expected_returns()
    cov = covariance_matrix()
    sd = np.sqrt(np.diag(cov))
    ax.scatter(sd, mu, color="#cccccc", edgecolor="#888",
               s=22, zorder=2, label="Single asset")
    for i, a in enumerate(ASSETS):
        ax.annotate(a.ticker, (sd[i], mu[i]), fontsize=6.5,
                    color="#666", xytext=(3, 3), textcoords="offset points")

    # Strategy points.
    for r in results:
        ax.scatter([portfolio_volatility(r.weights)],
                   [portfolio_return(r.weights)],
                   s=90, color=PALETTE.get(r.name, ACCENT),
                   edgecolor="black", linewidth=0.8,
                   label=r.name, zorder=3)

    ax.set_xlabel("Annualised volatility σ")
    ax.set_ylabel("Annualised expected return E[R]")
    ax.set_title(f"Risk-return positioning — {profile_label}", fontsize=11)
    ax.set_xlim(left=0)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.legend(loc="lower right", fontsize=7.5, frameon=False)
    _style_ax(ax)
    fig.tight_layout()

    safe = profile_label.lower().replace(" ", "_")
    out = RESULTS / f"riskret_{safe}.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out


# ---- Figure 3: sensitivity sweep (equity-share vs. risk tolerance) ------

def fig_sensitivity(curves: dict[str, list[tuple[int, dict]]]) -> Path:
    """curves: {strategy_name: [(R, class_exposure_dict), ...]}"""
    fig, ax = plt.subplots(figsize=(5.8, 3.0))
    for name, points in curves.items():
        rs = [r for r, _ in points]
        eq = [c.get("equity", 0) for _, c in points]
        ax.plot(rs, eq, marker="o", linewidth=1.4, markersize=4,
                color=PALETTE.get(name, ACCENT), label=name)
    ax.set_xlabel("Risk tolerance score (1 = conservative, 10 = aggressive)")
    ax.set_ylabel("Equity share")
    ax.set_xticks(range(1, 11))
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.set_title("How each strategy responds to changing risk tolerance",
                 fontsize=11)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    _style_ax(ax)
    fig.tight_layout()
    out = RESULTS / "sensitivity.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out


# ---- Figure 4: GA convergence -------------------------------------------

def fig_ga_convergence(per_profile_curves: dict[str, list[float]]) -> Path:
    fig, ax = plt.subplots(figsize=(5.4, 2.8))
    for label, curve in per_profile_curves.items():
        ax.plot(range(1, len(curve) + 1), curve, linewidth=1.3, label=label)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Best fitness in population")
    ax.set_title("Genetic-algorithm convergence", fontsize=11)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    _style_ax(ax)
    fig.tight_layout()
    out = RESULTS / "ga_convergence.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out


# ---- Figure 5: stress-test bar chart ------------------------------------

def fig_stress(profile_label: str,
               results: list[StrategyResult],
               returns_normal: list[float],
               returns_stress: list[float]) -> Path:
    fig, ax = plt.subplots(figsize=(5.8, 2.8))
    x = np.arange(len(results))
    w = 0.38
    ax.bar(x - w/2, returns_normal, width=w,
           color=ACCENT, label="Normal regime")
    ax.bar(x + w/2, returns_stress, width=w,
           color="#b94e4e", label="Stress regime (-30% equities)")
    ax.set_xticks(x)
    ax.set_xticklabels([r.name for r in results], fontsize=8.5)
    ax.set_ylabel("1-year return")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.set_title(f"Stress test — {profile_label}", fontsize=11)
    ax.axhline(0, color="black", linewidth=0.6)
    ax.legend(fontsize=8, frameon=False)
    _style_ax(ax)
    fig.tight_layout()
    safe = profile_label.lower().replace(" ", "_")
    out = RESULTS / f"stress_{safe}.png"
    fig.savefig(out, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out
