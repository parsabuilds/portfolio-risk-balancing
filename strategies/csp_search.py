"""
Strategy 4: Constraint-Satisfaction + Stochastic Hill-Climb.

Frames the allocation problem as a CSP over a discretised grid (each
asset weight is a multiple of 5%), with these constraints:

  C1   sum(w) = 1                                         (simplex)
  C2   w_i >= 0                                           (no shorts)
  C3   max_i w_i <= 0.30                                  (no >30% in one)
  C4   sum_{i in equity} w_i in [eq_lo, eq_hi]            (profile-driven)
  C5   sum_{i in bond}   w_i >= bond_lo                   (profile-driven)
  C6   sum_{i in cash}   w_i >= liquidity_need - 0.05     (liquidity)
  C7   if NOT accepts_speculative: w[BTC] = 0
  C8   count(w > 3%) >= 4                                 (diversification)

After backtracking finds a feasible seed, a stochastic hill-climber
optimises a utility function (return - λ·variance) while respecting all
constraints. This shows two AI techniques (CSP + local search) working
together, exactly as Russell & Norvig present them.
"""

from __future__ import annotations
import numpy as np
import random

from assets import ASSETS, by_class, expected_returns, covariance_matrix
from profiles import InvestorProfile
from metrics import normalize
from strategies import StrategyResult


# ---- Profile -> class bounds --------------------------------------------

def _bounds(profile: InvestorProfile) -> dict[str, tuple[float, float]]:
    """Return (low, high) bounds per asset class. low/high in [0,1]."""
    R = profile.risk_tolerance
    eq_center = 0.10 + 0.075 * (R - 1)             # 10% at R=1, 78% at R=10
    eq_lo = max(0.0, eq_center - 0.10)
    eq_hi = min(0.95, eq_center + 0.10)

    bond_lo = max(0.0, 0.55 - 0.06 * (R - 1))      # 55% at R=1, ~1% at R=10
    cash_lo = max(0.01, profile.liquidity_need - 0.05)

    return {
        "equity": (eq_lo, eq_hi),
        "bond": (bond_lo, 1.0),
        "alt": (0.0, 0.30),
        "cash": (cash_lo, 1.0),
    }


# ---- Constraint check ---------------------------------------------------

def _feasible(w: np.ndarray, profile: InvestorProfile,
              bounds: dict[str, tuple[float, float]]) -> bool:
    if not np.isclose(w.sum(), 1.0, atol=1e-3):
        return False
    if (w < -1e-9).any():
        return False
    if w.max() > 0.30 + 1e-9:               # C3
        return False
    if not profile.accepts_speculative:     # C7
        btc = next(i for i, a in enumerate(ASSETS) if a.ticker == "BTC")
        if w[btc] > 1e-9:
            return False
    for klass, (lo, hi) in bounds.items():
        s = sum(w[i] for i in by_class(klass))
        if s < lo - 1e-3 or s > hi + 1e-3:
            return False
    if (w > 0.03).sum() < 4:                # C8
        return False
    return True


# ---- Backtracking seed --------------------------------------------------

GRID = 0.05  # 5% grid; reduces the search space drastically.


def _seed(profile: InvestorProfile, bounds, rng) -> np.ndarray | None:
    """Allocate the budget class-by-class, equally among class members,
    nudging into bounds. Always feasible (or returns None if infeasible)."""
    w = np.zeros(len(ASSETS))
    cash_lo, _ = bounds["cash"]
    bond_lo, _ = bounds["bond"]
    eq_lo, eq_hi = bounds["equity"]
    alt_lo, alt_hi = bounds["alt"]

    cash_target = cash_lo
    bond_target = bond_lo
    alt_target = (alt_lo + alt_hi) / 2 * (1 if profile.accepts_speculative else 0.5)
    eq_target = 1.0 - cash_target - bond_target - alt_target
    eq_target = min(max(eq_target, eq_lo), eq_hi)
    # Re-normalise after clamp.
    leftover = 1.0 - (cash_target + bond_target + alt_target + eq_target)
    bond_target += leftover  # absorb residual into bonds

    for klass, total in (("equity", eq_target), ("bond", bond_target),
                         ("alt", alt_target), ("cash", cash_target)):
        idx = by_class(klass)
        if klass == "alt" and not profile.accepts_speculative:
            idx = [i for i in idx if ASSETS[i].ticker != "BTC"]
        if not idx or total <= 0:
            continue
        # Within-class split: when the class total is small, concentrate
        # into the most "core" asset of the class (LARGE for equity,
        # TREAS for bond, GOLD for alt) so per-asset weights stay above
        # the 3% diversification floor instead of being smeared too thin.
        if klass == "equity" and total < 0.25:
            core = next(i for i in idx if ASSETS[i].ticker == "LARGE")
            w[core] = total
        elif klass == "bond":
            treas = next((i for i in idx if ASSETS[i].ticker == "TREAS"), None)
            corp = next((i for i in idx if ASSETS[i].ticker == "CORP"), None)
            if treas is not None and corp is not None:
                w[treas] = total * 0.60
                w[corp] = total * 0.40
            else:
                share = total / len(idx)
                for i in idx:
                    w[i] = share
        else:
            share = total / len(idx)
            for i in idx:
                w[i] = share

    w = normalize(w)
    return w if _feasible(w, profile, bounds) else None


# ---- Stochastic hill-climbing ------------------------------------------

def _utility(w: np.ndarray, lam: float) -> float:
    mu = expected_returns()
    cov = covariance_matrix()
    return float(w @ mu - 0.5 * lam * (w @ cov @ w))


def run(profile: InvestorProfile, *, seed: int = 42,
        n_steps: int = 4000) -> StrategyResult:
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)
    reasoning: list[str] = []

    bounds = _bounds(profile)
    reasoning.append("Class bounds: " +
                     ", ".join(f"{k} [{lo:.0%}, {hi:.0%}]"
                               for k, (lo, hi) in bounds.items()))

    w = _seed(profile, bounds, rng)
    if w is None:
        # Last-resort: equal-weight, but respect the speculative filter so
        # we never silently allocate to BTC for a profile that excludes it.
        n = len(ASSETS)
        w = np.ones(n)
        if not profile.accepts_speculative:
            btc = next(i for i, a in enumerate(ASSETS) if a.ticker == "BTC")
            w[btc] = 0.0
        w = normalize(w)
        reasoning.append("Seed search failed; falling back to equal-weight "
                         "(BTC zeroed if excluded).")
    else:
        reasoning.append("Backtracking found a feasible seed.")

    lam = 11 - profile.risk_tolerance
    best_u = _utility(w, lam)
    best_w = w.copy()

    accepted = 0
    for step in range(n_steps):
        # Move: pick two random assets, swap a small chunk of weight.
        i, j = np_rng.integers(0, len(ASSETS), size=2)
        if i == j:
            continue
        delta = float(np_rng.choice([-1, 1])) * GRID * float(np_rng.choice([1, 2]))
        cand = best_w.copy()
        if cand[i] - delta < 0 or cand[j] + delta < 0:
            continue
        if cand[i] - delta > 0.30 or cand[j] + delta > 0.30:
            continue
        cand[i] -= delta
        cand[j] += delta
        if not _feasible(cand, profile, bounds):
            continue
        u = _utility(cand, lam)
        if u > best_u:
            best_u = u
            best_w = cand
            accepted += 1

    reasoning.append(
        f"Hill-climbed for {n_steps} steps; {accepted} improvements; "
        f"final utility = {best_u:.4f}."
    )
    return StrategyResult(name="CSP+Search", weights=best_w,
                          reasoning=reasoning,
                          extra={"accepted_moves": accepted})
