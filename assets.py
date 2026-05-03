"""
Asset universe for the portfolio risk-balancing decision system.

Statistics are *long-run historical estimates*: annualized expected return,
annualized volatility (standard deviation of returns), and a correlation
matrix. They are hard-coded so the project is fully reproducible and does
not depend on any live market feed - the topic explicitly asks for a
decision/reasoning system, not a live trading system.

Sources for the chosen numbers (rounded for clarity):
- Equity / bond / REIT estimates: Damodaran NYU "Historical Returns" dataset
  (1928-2023 US data) and MSCI factsheets for international/EM.
- Gold: World Gold Council long-run real returns, adjusted to nominal.
- Cash: 3-month T-bill historical mean.
- Bitcoin: BTC-USD 2014-2024 annualized stats from CoinMetrics, capped to
  reflect *forward-looking* expectations rather than backward extrapolation.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass


@dataclass
class Asset:
    ticker: str           # short symbol, used in tables
    name: str             # human-readable label
    klass: str            # broad asset class: equity / bond / alt / cash
    expected_return: float  # annualized, in decimal (0.10 = 10%)
    volatility: float       # annualized standard deviation, decimal


# Order matters: it defines the column order of the covariance matrix.
ASSETS: list[Asset] = [
    Asset("LARGE",  "US Large-Cap Equity",       "equity", 0.100, 0.155),
    Asset("SMALL",  "US Small-Cap Equity",       "equity", 0.110, 0.205),
    Asset("INTL",   "International Developed",   "equity", 0.075, 0.170),
    Asset("EM",     "Emerging-Market Equity",    "equity", 0.085, 0.225),
    Asset("TREAS",  "US Treasury Bonds (10y)",   "bond",   0.035, 0.060),
    Asset("CORP",   "US Corporate Bonds",        "bond",   0.050, 0.080),
    Asset("REIT",   "Real-Estate Investment Tr.", "alt",   0.085, 0.180),
    Asset("GOLD",   "Gold",                      "alt",    0.055, 0.160),
    Asset("CASH",   "Cash / 3-mo T-Bills",       "cash",   0.025, 0.010),
    Asset("BTC",    "Bitcoin",                   "alt",    0.250, 0.700),
]

N = len(ASSETS)


# --- Correlation matrix --------------------------------------------------
#
# Values reflect the textbook diversification story:
#   * US large/small/intl/EM equities are highly correlated to each other.
#   * Treasuries are weakly negatively correlated with equity ("flight to
#     quality"); corporate bonds sit in between.
#   * Gold and cash are near-zero / mildly negative correlated with risk
#     assets.
#   * Bitcoin has a *moderate* positive correlation with risk-on equities
#     since 2018; it is intentionally NOT a perfect hedge - this is the
#     interesting tension the strategies must navigate.

_CORR = np.array([
    # LARGE SMALL INTL  EM   TREAS CORP REIT GOLD CASH  BTC
    [ 1.00, 0.85, 0.78, 0.72,-0.20, 0.20, 0.65, 0.05, 0.00, 0.30],  # LARGE
    [ 0.85, 1.00, 0.70, 0.70,-0.15, 0.20, 0.60, 0.05, 0.00, 0.32],  # SMALL
    [ 0.78, 0.70, 1.00, 0.75,-0.10, 0.20, 0.55, 0.10, 0.00, 0.28],  # INTL
    [ 0.72, 0.70, 0.75, 1.00,-0.05, 0.25, 0.50, 0.15, 0.00, 0.30],  # EM
    [-0.20,-0.15,-0.10,-0.05, 1.00, 0.55,-0.10, 0.10, 0.10,-0.05],  # TREAS
    [ 0.20, 0.20, 0.20, 0.25, 0.55, 1.00, 0.20, 0.05, 0.05, 0.05],  # CORP
    [ 0.65, 0.60, 0.55, 0.50,-0.10, 0.20, 1.00, 0.10, 0.00, 0.25],  # REIT
    [ 0.05, 0.05, 0.10, 0.15, 0.10, 0.05, 0.10, 1.00, 0.00, 0.20],  # GOLD
    [ 0.00, 0.00, 0.00, 0.00, 0.10, 0.05, 0.00, 0.00, 1.00, 0.00],  # CASH
    [ 0.30, 0.32, 0.28, 0.30,-0.05, 0.05, 0.25, 0.20, 0.00, 1.00],  # BTC
], dtype=float)


def expected_returns() -> np.ndarray:
    return np.array([a.expected_return for a in ASSETS])


def volatilities() -> np.ndarray:
    return np.array([a.volatility for a in ASSETS])


def covariance_matrix() -> np.ndarray:
    """Σ_ij = σ_i σ_j ρ_ij."""
    s = volatilities()
    return _CORR * np.outer(s, s)


def tickers() -> list[str]:
    return [a.ticker for a in ASSETS]


def names() -> list[str]:
    return [a.name for a in ASSETS]


def by_class(klass: str) -> list[int]:
    """Indices of assets in a given class (equity / bond / alt / cash)."""
    return [i for i, a in enumerate(ASSETS) if a.klass == klass]
