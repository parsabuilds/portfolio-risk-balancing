"""
Portfolio metrics. Pure functions, no side effects.

A *portfolio* is a length-N weight vector w (numpy array) where w_i >= 0
and sum(w) = 1. The metrics below all assume that convention.
"""

from __future__ import annotations
import numpy as np

from assets import expected_returns, covariance_matrix, ASSETS


def portfolio_return(w: np.ndarray) -> float:
    """Annualized expected return: w · μ."""
    return float(w @ expected_returns())


def portfolio_volatility(w: np.ndarray) -> float:
    """Annualized standard deviation: sqrt(w · Σ · w)."""
    cov = covariance_matrix()
    return float(np.sqrt(w @ cov @ w))


def sharpe_ratio(w: np.ndarray, rf: float = 0.025) -> float:
    """(E[R] - rf) / sigma. Standard risk-adjusted return."""
    sd = portfolio_volatility(w)
    if sd < 1e-9:
        return 0.0
    return (portfolio_return(w) - rf) / sd


def hhi(w: np.ndarray) -> float:
    """
    Herfindahl-Hirschman Index of concentration: sum(w_i^2).
    Range: 1/N (perfectly diversified) to 1.0 (single-asset). Lower = more
    diversified. Used as the "diversification score" in the report.
    """
    return float(np.sum(w ** 2))


def effective_n(w: np.ndarray) -> float:
    """Effective number of holdings = 1 / HHI. Intuitive interpretation:
    a portfolio with HHI=0.25 behaves as if it held 4 equal-weight assets."""
    h = hhi(w)
    return 1.0 / h if h > 1e-9 else float(len(w))


def class_exposure(w: np.ndarray) -> dict[str, float]:
    """Aggregate weight per asset class (equity / bond / alt / cash)."""
    out: dict[str, float] = {}
    for i, a in enumerate(ASSETS):
        out[a.klass] = out.get(a.klass, 0.0) + float(w[i])
    return out


def normalize(w: np.ndarray) -> np.ndarray:
    """Project onto the simplex by clipping to [0, +inf) then rescaling."""
    w = np.clip(w, 0.0, None)
    s = w.sum()
    if s < 1e-12:
        return np.ones_like(w) / len(w)
    return w / s
