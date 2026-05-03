"""
Strategy 1: Rule-Based Expert System.

Encodes finance-textbook heuristics as a small production system. Each
rule fires by inspecting the InvestorProfile and either sets a class-level
target (e.g. "equities = 60%") or a hard constraint (e.g. "no Bitcoin").
Targets are then distributed within each class equally across its members.

This is the simplest, most explainable AI decision-making pattern - it is
also the easiest one for the user to audit, which is why it is included
even though it is the least flexible of the five.
"""

from __future__ import annotations
import numpy as np

from assets import ASSETS, by_class
from profiles import InvestorProfile
from metrics import normalize
from strategies import StrategyResult


# Equity / bond / cash split as a function of the 1-10 risk-tolerance
# score. Rough mapping of the classic "100 - age" heuristic generalised.
_BASE_TABLE = {
    1:  {"equity": 0.10, "bond": 0.55, "alt": 0.05, "cash": 0.30},
    2:  {"equity": 0.20, "bond": 0.55, "alt": 0.05, "cash": 0.20},
    3:  {"equity": 0.30, "bond": 0.50, "alt": 0.07, "cash": 0.13},
    4:  {"equity": 0.40, "bond": 0.45, "alt": 0.07, "cash": 0.08},
    5:  {"equity": 0.50, "bond": 0.35, "alt": 0.10, "cash": 0.05},
    6:  {"equity": 0.60, "bond": 0.25, "alt": 0.10, "cash": 0.05},
    7:  {"equity": 0.70, "bond": 0.18, "alt": 0.09, "cash": 0.03},
    8:  {"equity": 0.78, "bond": 0.10, "alt": 0.10, "cash": 0.02},
    9:  {"equity": 0.82, "bond": 0.05, "alt": 0.12, "cash": 0.01},
    10: {"equity": 0.85, "bond": 0.02, "alt": 0.12, "cash": 0.01},
}


def run(profile: InvestorProfile) -> StrategyResult:
    reasoning: list[str] = []
    targets = dict(_BASE_TABLE[profile.risk_tolerance])
    reasoning.append(
        f"R1: risk_tolerance={profile.risk_tolerance} -> base mix "
        f"equity {targets['equity']:.0%}, bond {targets['bond']:.0%}, "
        f"alt {targets['alt']:.0%}, cash {targets['cash']:.0%}."
    )

    # R2: liquidity adjustment.
    if profile.liquidity_need >= 0.20:
        delta = profile.liquidity_need - 0.05
        targets["cash"] += delta
        targets["equity"] = max(0.0, targets["equity"] - delta)
        reasoning.append(
            f"R2: liquidity_need={profile.liquidity_need:.0%} >= 20% -> "
            f"shift {delta:.0%} from equities into cash."
        )

    # R3: short-horizon protection.
    if profile.horizon_years < 7:
        shift = 0.10
        targets["equity"] = max(0.0, targets["equity"] - shift)
        targets["bond"] += shift
        reasoning.append(
            f"R3: horizon={profile.horizon_years}y < 7 -> move 10% from "
            f"equities into bonds (volatility hasn't time to mean-revert)."
        )

    # R4: speculative-asset filter.
    allow_btc = profile.accepts_speculative and profile.risk_tolerance >= 5
    if not allow_btc:
        reasoning.append(
            "R4: speculative filter -> exclude Bitcoin "
            f"(accepts_speculative={profile.accepts_speculative}, "
            f"risk={profile.risk_tolerance})."
        )

    # Renormalise after adjustments.
    s = sum(targets.values())
    targets = {k: v / s for k, v in targets.items()}

    # Within-class distribution: equal-weight, except (a) inside 'alt' we
    # let BTC capture half the alt allocation when allowed (and 0
    # otherwise), and (b) treasuries get 60% of the bond bucket because
    # they offer the equity hedge that corporates do not.
    w = np.zeros(len(ASSETS))

    eq_idx = by_class("equity")
    for i in eq_idx:
        w[i] = targets["equity"] / len(eq_idx)

    bond_idx = by_class("bond")
    # 60% to treasuries (lower correlation to equity), 40% to corporates.
    for i in bond_idx:
        ticker = ASSETS[i].ticker
        if ticker == "TREAS":
            w[i] = targets["bond"] * 0.60
        else:
            w[i] = targets["bond"] * 0.40

    alt_idx = by_class("alt")
    btc_share = 0.50 if allow_btc else 0.0
    other_alts = [i for i in alt_idx if ASSETS[i].ticker != "BTC"]
    for i in alt_idx:
        if ASSETS[i].ticker == "BTC":
            w[i] = targets["alt"] * btc_share
        else:
            w[i] = targets["alt"] * (1 - btc_share) / max(len(other_alts), 1)

    cash_idx = by_class("cash")
    for i in cash_idx:
        w[i] = targets["cash"] / len(cash_idx)

    w = normalize(w)
    reasoning.append(
        f"R5: within-class distribution applied; {len(reasoning)} rules fired."
    )

    return StrategyResult(name="Rule-Based", weights=w, reasoning=reasoning)
