"""
Run the full experimental suite, dump JSON + figures into ../results/.

This is the script the build_report.py reads from. Re-running it from a
fresh checkout reproduces every figure and number that appears in the
final PDF.
"""

from __future__ import annotations
from pathlib import Path
import json

import numpy as np
from scipy.optimize import minimize

from assets import ASSETS, expected_returns, covariance_matrix, by_class
from profiles import PROFILES, InvestorProfile
from metrics import (portfolio_return, portfolio_volatility, sharpe_ratio,
                     hhi, effective_n, class_exposure, normalize)
from strategies import StrategyResult
from strategies import (rule_based as S_rule,
                        fuzzy as S_fuzzy,
                        mean_variance as S_mv,
                        csp_search as S_csp,
                        genetic as S_ga)
import plotting

HERE = Path(__file__).parent
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)


STRATEGIES = [S_rule, S_fuzzy, S_mv, S_csp, S_ga]


# ---- Efficient frontier (for the risk-return scatter) ------------------

def efficient_frontier(n_points: int = 30) -> list[tuple[float, float]]:
    """Solve min variance subject to E[R] >= target, for a grid of targets."""
    mu = expected_returns()
    cov = covariance_matrix()
    n = len(mu)

    targets = np.linspace(mu.min() + 1e-3, mu.max() - 1e-3, n_points)
    out = []
    for t in targets:
        cons = [
            {"type": "eq",   "fun": lambda w: w.sum() - 1.0},
            {"type": "ineq", "fun": lambda w, t=t: w @ mu - t},
        ]
        bounds = [(0.0, 1.0)] * n
        w0 = np.ones(n) / n
        res = minimize(lambda w: w @ cov @ w, w0,
                       method="SLSQP", bounds=bounds, constraints=cons,
                       options={"maxiter": 200, "ftol": 1e-9})
        if res.success:
            w = normalize(res.x)
            out.append((float(np.sqrt(w @ cov @ w)), float(w @ mu)))
    out.sort()
    return out


# ---- Per-profile run ---------------------------------------------------

def run_profile(profile: InvestorProfile) -> list[StrategyResult]:
    results = []
    results.append(S_rule.run(profile))
    results.append(S_fuzzy.run(profile))
    results.append(S_mv.run(profile))
    results.append(S_csp.run(profile))
    results.append(S_ga.run(profile))
    return results


# ---- Stress test -------------------------------------------------------

def stress_returns(results: list[StrategyResult]) -> tuple[list[float], list[float]]:
    """Return (normal_1y_returns, stress_1y_returns) for each strategy.

    Normal: just the expected-return inner product.
    Stress: equities drop 30% in one year, bonds tread water (+2%), gold
    rises 10%, BTC drops 50%, REIT drops 25%, cash earns 2.5%.
    """
    normal, stress = [], []
    shock = np.zeros(len(ASSETS))
    for i, a in enumerate(ASSETS):
        if a.klass == "equity":
            shock[i] = -0.30
        elif a.klass == "bond":
            shock[i] = 0.02
        elif a.ticker == "GOLD":
            shock[i] = 0.10
        elif a.ticker == "BTC":
            shock[i] = -0.50
        elif a.ticker == "REIT":
            shock[i] = -0.25
        else:  # cash
            shock[i] = 0.025
    for r in results:
        normal.append(portfolio_return(r.weights))
        stress.append(float(r.weights @ shock))
    return normal, stress


# ---- Sensitivity sweep -------------------------------------------------

def sensitivity_sweep() -> dict[str, list[tuple[int, dict]]]:
    """For each strategy, compute its class exposure across risk
    tolerances 1..10, holding the rest of the profile fixed (moderate
    horizon=15y, liquidity=0.10, accepts_speculative=True)."""
    out: dict[str, list[tuple[int, dict]]] = {s.run.__module__.split(".")[-1]: []
                                              for s in STRATEGIES}
    name_map = {
        "rule_based": "Rule-Based",
        "fuzzy": "Fuzzy",
        "mean_variance": "Mean-Variance",
        "csp_search": "CSP+Search",
        "genetic": "Genetic",
    }
    out_named: dict[str, list[tuple[int, dict]]] = {v: [] for v in name_map.values()}

    for R in range(1, 11):
        prof = InvestorProfile(label=f"R={R}", risk_tolerance=R,
                               horizon_years=15, liquidity_need=0.10,
                               accepts_speculative=True)
        for mod in STRATEGIES:
            res = mod.run(prof)
            short = mod.__name__.split(".")[-1]
            display = name_map[short]
            out_named[display].append((R, class_exposure(res.weights)))
    return out_named


# ---- Main --------------------------------------------------------------

def main():
    np.set_printoptions(precision=3, suppress=True)
    summary: dict = {"profiles": {}}

    # Frontier (used by all profile scatter plots).
    print("Computing efficient frontier...")
    frontier = efficient_frontier(n_points=30)

    # Per-profile runs.
    ga_curves: dict[str, list[float]] = {}
    for prof in PROFILES:
        print(f"\n=== {prof.label} ===")
        results = run_profile(prof)
        for r in results:
            print(f"  {r.name:14s}  E[R]={portfolio_return(r.weights):.2%}  "
                  f"σ={portfolio_volatility(r.weights):.2%}  "
                  f"Sharpe={sharpe_ratio(r.weights):.2f}  "
                  f"HHI={hhi(r.weights):.3f}  "
                  f"effN={effective_n(r.weights):.1f}")

        # Plots.
        plotting.fig_allocations(prof.label, results)
        plotting.fig_risk_return(prof.label, results, frontier=frontier)

        normal, stress = stress_returns(results)
        plotting.fig_stress(prof.label, results, normal, stress)

        # Save numbers for the report.
        summary["profiles"][prof.label] = {
            "profile": {
                "risk_tolerance": prof.risk_tolerance,
                "horizon_years": prof.horizon_years,
                "liquidity_need": prof.liquidity_need,
                "accepts_speculative": prof.accepts_speculative,
            },
            "strategies": [
                {
                    "name": r.name,
                    "weights": r.weights.tolist(),
                    "expected_return": portfolio_return(r.weights),
                    "volatility": portfolio_volatility(r.weights),
                    "sharpe": sharpe_ratio(r.weights),
                    "hhi": hhi(r.weights),
                    "effective_n": effective_n(r.weights),
                    "stress_return": stress[i],
                    "reasoning": r.reasoning,
                    "extra": {k: v for k, v in r.extra.items()
                              if k != "best_per_gen"},
                }
                for i, r in enumerate(results)
            ],
        }
        # Capture GA curve for convergence plot.
        ga_res = next(r for r in results if r.name == "Genetic")
        ga_curves[prof.label] = ga_res.extra["best_per_gen"]

    # Sensitivity sweep.
    print("\nRunning sensitivity sweep...")
    curves = sensitivity_sweep()
    plotting.fig_sensitivity(curves)
    summary["sensitivity"] = {
        name: [{"R": R, "exposure": expo} for R, expo in pts]
        for name, pts in curves.items()
    }

    # GA convergence.
    plotting.fig_ga_convergence(ga_curves)

    # Save JSON.
    out_json = RESULTS / "summary.json"
    with out_json.open("w") as f:
        json.dump(summary, f, indent=2, default=float)
    print(f"\nWrote {out_json}")
    print("Done.")


if __name__ == "__main__":
    main()
