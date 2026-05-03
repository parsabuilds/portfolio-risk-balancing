"""
Investor profiles - the user-facing input to every AI strategy.

A profile expresses the human-side trade-off (risk vs. stability) that the
decision system must reason about. Three canonical profiles are defined for
the experiments; the strategies are general and accept any valid profile.
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass
class InvestorProfile:
    label: str
    # Risk tolerance on a 1-10 ordinal scale. 1 = "preserve capital at all
    # cost", 10 = "maximise expected growth, volatility is fine".
    risk_tolerance: int
    # Investment horizon in years. Longer horizon -> more equity allowed
    # because volatility averages out over time.
    horizon_years: int
    # Liquidity need in [0, 1]. Higher = more cash + bonds required so the
    # investor can withdraw without selling at a loss.
    liquidity_need: float
    # Whether the investor is open to highly volatile alternative assets
    # such as Bitcoin. Used as a hard filter by the rule-based and CSP
    # strategies (the others can shrink the weight to 0 organically).
    accepts_speculative: bool


PROFILES: list[InvestorProfile] = [
    InvestorProfile(
        label="Conservative Retiree",
        risk_tolerance=2,
        horizon_years=5,
        liquidity_need=0.30,
        accepts_speculative=False,
    ),
    InvestorProfile(
        label="Moderate Professional",
        risk_tolerance=6,
        horizon_years=15,
        liquidity_need=0.10,
        accepts_speculative=True,
    ),
    InvestorProfile(
        label="Aggressive Student",
        risk_tolerance=9,
        horizon_years=30,
        liquidity_need=0.05,
        accepts_speculative=True,
    ),
]
