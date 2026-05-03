"""
Strategy 2: Fuzzy Logic Controller.

Risk tolerance, horizon, and liquidity are all *vague* concepts. Fuzzy
logic (Zadeh, 1965) handles them naturally: the same risk tolerance of 5
is "somewhat conservative" AND "somewhat aggressive" with degrees of
membership in [0, 1]. We use Mamdani-style inference: triangular
membership for inputs, a small rule base, max-min composition, and
weighted-average defuzzification on the *class targets*.
"""

from __future__ import annotations
import numpy as np

from assets import ASSETS, by_class
from profiles import InvestorProfile
from metrics import normalize
from strategies import StrategyResult


# --- Membership functions ------------------------------------------------

def _tri(x: float, a: float, b: float, c: float) -> float:
    """Triangular MF with vertices a < b < c, peak 1.0 at b."""
    if x <= a or x >= c:
        return 0.0
    if x == b:
        return 1.0
    return (x - a) / (b - a) if x < b else (c - x) / (c - b)


def _risk_mf(r: float) -> dict[str, float]:
    return {
        "low":  _tri(r, 1, 1, 5),
        "med":  _tri(r, 3, 5.5, 8),
        "high": _tri(r, 6, 10, 10),
    }


def _horizon_mf(h: float) -> dict[str, float]:
    return {
        "short": _tri(h, 0, 0, 8),
        "med":   _tri(h, 5, 12, 20),
        "long":  _tri(h, 15, 30, 40),
    }


def _liquidity_mf(L: float) -> dict[str, float]:
    return {
        "low":  _tri(L, 0.0, 0.0, 0.15),
        "med":  _tri(L, 0.05, 0.20, 0.35),
        "high": _tri(L, 0.20, 0.50, 0.50),
    }


# --- Rule base -----------------------------------------------------------
# Each rule is (antecedent_dict, consequent_dict). The antecedent's firing
# strength is the min of its membership values (Mamdani min). The
# consequent gives target weights for each class.

RULES: list[tuple[dict, dict]] = [
    # Rule, risk dimension dominates:
    ({"risk": "low"},  {"equity": 0.20, "bond": 0.55, "alt": 0.05, "cash": 0.20}),
    ({"risk": "med"},  {"equity": 0.55, "bond": 0.30, "alt": 0.10, "cash": 0.05}),
    ({"risk": "high"}, {"equity": 0.78, "bond": 0.07, "alt": 0.13, "cash": 0.02}),
    # Horizon-driven adjustments:
    ({"horizon": "short"}, {"equity": 0.30, "bond": 0.45, "alt": 0.05, "cash": 0.20}),
    ({"horizon": "long"},  {"equity": 0.75, "bond": 0.10, "alt": 0.13, "cash": 0.02}),
    # Liquidity-driven safety:
    ({"liquidity": "high"}, {"equity": 0.25, "bond": 0.40, "alt": 0.05, "cash": 0.30}),
    # Compound rule: aggressive AND long horizon -> tilt to alts.
    ({"risk": "high", "horizon": "long"},
        {"equity": 0.70, "bond": 0.05, "alt": 0.23, "cash": 0.02}),
]


def run(profile: InvestorProfile) -> StrategyResult:
    reasoning: list[str] = []

    risk = _risk_mf(profile.risk_tolerance)
    horizon = _horizon_mf(profile.horizon_years)
    liq = _liquidity_mf(profile.liquidity_need)

    reasoning.append(
        f"Memberships: risk={ {k:round(v,2) for k,v in risk.items()} }, "
        f"horizon={ {k:round(v,2) for k,v in horizon.items()} }, "
        f"liquidity={ {k:round(v,2) for k,v in liq.items()} }."
    )

    fired = []
    for ant, cons in RULES:
        strength_terms = []
        for dim, label in ant.items():
            mf = {"risk": risk, "horizon": horizon, "liquidity": liq}[dim]
            strength_terms.append(mf[label])
        s = min(strength_terms)
        if s > 0:
            fired.append((ant, cons, s))

    if not fired:
        # safety fallback: equal-weight class targets
        fired = [({}, {"equity": 0.4, "bond": 0.3, "alt": 0.1, "cash": 0.2}, 1.0)]

    # Defuzzify by weighted average.
    total_strength = sum(s for _, _, s in fired)
    targets = {"equity": 0, "bond": 0, "alt": 0, "cash": 0}
    for _, cons, s in fired:
        for k, v in cons.items():
            targets[k] += s * v
    for k in targets:
        targets[k] /= total_strength

    reasoning.append(f"{len(fired)} rules fired; "
                     f"defuzzified targets: " +
                     ", ".join(f"{k} {v:.0%}" for k, v in targets.items()))

    # Within-class distribution: weighted by 1/volatility (lower-vol assets
    # of a class get a slightly higher share). This is what makes fuzzy
    # different from pure rule-based: it has a continuous tilt instead of
    # a discrete equal-weight split.
    w = np.zeros(len(ASSETS))
    for klass in ("equity", "bond", "alt", "cash"):
        idx = by_class(klass)
        if not idx:
            continue
        # Bitcoin gets a fuzzy share within 'alt' proportional to risk-high
        # membership (so a low-risk investor naturally gets ~0% BTC even
        # without an explicit IF-THEN exclusion rule).
        if klass == "alt":
            btc_idx = next(i for i in idx if ASSETS[i].ticker == "BTC")
            other_idx = [i for i in idx if i != btc_idx]
            btc_share = risk["high"]  # in [0, 1]
            w[btc_idx] = targets["alt"] * btc_share
            for i in other_idx:
                w[i] = targets["alt"] * (1 - btc_share) / len(other_idx)
        else:
            inv_vol = np.array([1.0 / ASSETS[i].volatility for i in idx])
            inv_vol /= inv_vol.sum()
            for j, i in enumerate(idx):
                w[i] = targets[klass] * inv_vol[j]

    w = normalize(w)
    return StrategyResult(name="Fuzzy", weights=w, reasoning=reasoning)
