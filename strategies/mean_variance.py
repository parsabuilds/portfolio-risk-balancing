"""
Strategy 3: Utility-Based Agent — Mean-Variance Optimisation (Markowitz).

A utility-based agent maximises a numeric utility function over actions.
For portfolios the standard utility is

    U(w) = w·μ - (λ/2) · w·Σ·w

where λ > 0 is the risk-aversion coefficient. Higher λ -> the agent
penalises variance more, choosing a stabler portfolio. The risk_tolerance
1-10 score is mapped to λ via λ = 11 - risk_tolerance, so a conservative
investor (R=2) gets λ=9 while an aggressive one (R=9) gets λ=2.

This is the classical Nobel-prize result (Markowitz 1952). The
optimisation is a quadratic program with simplex constraints; we solve
it with scipy.optimize.minimize using SLSQP.
"""

from __future__ import annotations
import numpy as np
from scipy.optimize import minimize

from assets import ASSETS, expected_returns, covariance_matrix, by_class
from profiles import InvestorProfile
from metrics import normalize, portfolio_return, portfolio_volatility
from strategies import StrategyResult


def _solve(lam: float, exclude: list[int] | None = None,
           liq_min: float | None = None) -> np.ndarray:
    n = len(ASSETS)
    mu = expected_returns()
    cov = covariance_matrix()

    def neg_util(w):
        return -(w @ mu) + 0.5 * lam * (w @ cov @ w)

    def neg_util_grad(w):
        return -mu + lam * (cov @ w)

    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1.0}]
    if liq_min is not None:
        cash_idx = by_class("cash")
        cons.append({
            "type": "ineq",
            "fun": lambda w, idx=cash_idx, m=liq_min: sum(w[i] for i in idx) - m,
        })

    bounds = []
    excluded = set(exclude or [])
    for i in range(n):
        bounds.append((0.0, 0.0) if i in excluded else (0.0, 1.0))

    w0 = np.ones(n) / n
    res = minimize(neg_util, w0, jac=neg_util_grad,
                   method="SLSQP", bounds=bounds, constraints=cons,
                   options={"maxiter": 250, "ftol": 1e-9})
    return normalize(res.x)


def run(profile: InvestorProfile) -> StrategyResult:
    reasoning: list[str] = []
    lam = 11 - profile.risk_tolerance
    reasoning.append(
        f"Map risk_tolerance={profile.risk_tolerance} -> "
        f"risk-aversion λ={lam}."
    )

    excluded: list[int] = []
    if not profile.accepts_speculative:
        btc = next(i for i, a in enumerate(ASSETS) if a.ticker == "BTC")
        excluded.append(btc)
        reasoning.append("Speculative filter: Bitcoin excluded (bound=0).")

    liq_min: float | None = None
    if profile.liquidity_need >= 0.20:
        # Soft floor: cash class >= liquidity_need - 5% buffer.
        liq_min = max(0.0, profile.liquidity_need - 0.05)
        reasoning.append(f"Liquidity constraint: cash >= {liq_min:.0%}.")

    w = _solve(lam, exclude=excluded, liq_min=liq_min)
    reasoning.append(
        f"SLSQP solution: E[R]={portfolio_return(w):.2%}, "
        f"σ={portfolio_volatility(w):.2%}, "
        f"utility={(w @ expected_returns()) - 0.5 * lam * (w @ covariance_matrix() @ w):.4f}."
    )

    return StrategyResult(name="Mean-Variance",
                          weights=w, reasoning=reasoning,
                          extra={"lambda": lam})
