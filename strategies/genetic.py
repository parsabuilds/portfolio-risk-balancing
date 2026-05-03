"""
Strategy 5: Genetic Algorithm.

A population of N candidate portfolios evolves over G generations under
tournament selection, arithmetic crossover, and Gaussian mutation
followed by simplex projection. The fitness function rewards utility
(return - λ·variance) and penalises concentration (HHI) and infeasible
class exposures - so diversification emerges from selection pressure
rather than being hard-coded as in the rule-based or CSP variants.
"""

from __future__ import annotations
import numpy as np

from assets import ASSETS, by_class, expected_returns, covariance_matrix
from profiles import InvestorProfile
from metrics import normalize, hhi
from strategies import StrategyResult


def _fitness(w: np.ndarray, profile: InvestorProfile, lam: float) -> float:
    mu = expected_returns()
    cov = covariance_matrix()
    util = float(w @ mu - 0.5 * lam * (w @ cov @ w))

    penalty = 0.0
    # Concentration penalty: HHI=0.10 perfectly diversified, 1.0 single-asset.
    penalty += 0.5 * hhi(w)
    # Liquidity floor.
    cash = sum(w[i] for i in by_class("cash"))
    if cash < max(0.01, profile.liquidity_need - 0.05):
        penalty += 1.0 * (profile.liquidity_need - cash)
    # Speculative filter.
    if not profile.accepts_speculative:
        btc = next(i for i, a in enumerate(ASSETS) if a.ticker == "BTC")
        penalty += 5.0 * w[btc]
    # Single-asset cap (soft, via penalty).
    over = max(0.0, w.max() - 0.35)
    penalty += 5.0 * over

    return util - penalty


def run(profile: InvestorProfile, *, pop: int = 80, gens: int = 200,
        seed: int = 7) -> StrategyResult:
    rng = np.random.default_rng(seed)
    n = len(ASSETS)
    lam = 11 - profile.risk_tolerance

    # Initialise: random Dirichlet samples cover the simplex uniformly.
    population = rng.dirichlet(np.ones(n), size=pop)
    fitness = np.array([_fitness(w, profile, lam) for w in population])

    best_per_gen = []

    for g in range(gens):
        # Tournament selection (size 3).
        new_pop = np.empty_like(population)
        for k in range(pop):
            cand = rng.integers(0, pop, size=3)
            best = cand[np.argmax(fitness[cand])]
            new_pop[k] = population[best]

        # Arithmetic crossover (BLX-α like): child = αp1 + (1-α)p2.
        for k in range(0, pop, 2):
            if k + 1 >= pop:
                break
            alpha = rng.uniform(0.3, 0.7)
            p1, p2 = new_pop[k].copy(), new_pop[k + 1].copy()
            new_pop[k] = alpha * p1 + (1 - alpha) * p2
            new_pop[k + 1] = (1 - alpha) * p1 + alpha * p2

        # Gaussian mutation, then simplex projection (clip + renormalise).
        sigma = 0.05 * (1 - g / gens)  # anneal mutation strength
        mutation = rng.normal(0, sigma, size=new_pop.shape)
        new_pop = new_pop + mutation
        new_pop = np.clip(new_pop, 0, None)
        sums = new_pop.sum(axis=1, keepdims=True)
        sums[sums == 0] = 1.0
        new_pop = new_pop / sums

        population = new_pop
        fitness = np.array([_fitness(w, profile, lam) for w in population])
        best_per_gen.append(float(fitness.max()))

    best_idx = int(np.argmax(fitness))
    w = normalize(population[best_idx])

    reasoning = [
        f"Population={pop}, generations={gens}, λ={lam}.",
        "Fitness = utility − 0.5·HHI − liquidity-shortfall penalty − BTC-block penalty − cap-overshoot penalty.",
        f"Best fitness improved from {best_per_gen[0]:.4f} to {best_per_gen[-1]:.4f} ({100*(best_per_gen[-1]-best_per_gen[0])/abs(best_per_gen[0]+1e-9):.1f}% gain).",
    ]
    return StrategyResult(name="Genetic", weights=w, reasoning=reasoning,
                          extra={"best_per_gen": best_per_gen, "lambda": lam})
