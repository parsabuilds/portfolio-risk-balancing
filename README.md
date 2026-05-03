# Reasoning About Risk

A comparative study of **five different AI decision strategies** for portfolio
allocation, evaluated on a 10-asset universe (US/international equities,
government and corporate bonds, REITs, gold, cash, and Bitcoin).

The goal is **not** to predict the market or to trade. It is to study how
different families of AI techniques reason about the same fundamental
trade-off — expected return versus the stability of that return — and to
expose where they agree, where they disagree, and what each one's blind
spots are.

> See `report/Report_ParsaRajabi.pdf` for the full write-up: methodology,
> tables of results, figures, and discussion.

## The five strategies

| # | Strategy        | AI family                                | Core idea                                   |
|---|-----------------|------------------------------------------|---------------------------------------------|
| 1 | Rule-Based      | Symbolic / production rules              | IF–THEN rules over class-level targets      |
| 2 | Fuzzy           | Fuzzy logic (Mamdani inference)          | Triangular memberships + min–max composition |
| 3 | Mean-Variance   | Utility-based agent (Markowitz)          | maximise `w·μ − (λ/2)·w·Σ·w` via SLSQP      |
| 4 | CSP + Search    | Constraint satisfaction + local search   | Backtracking seed + stochastic hill-climb   |
| 5 | Genetic         | Evolutionary computation                 | Tournament + crossover + Gaussian mutation  |

Each strategy implements the same uniform interface:

```python
def run(profile: InvestorProfile) -> StrategyResult:
    ...
    return StrategyResult(name=..., weights=..., reasoning=[...])
```

so the experiments harness can iterate over them without knowing which one is
which — the same shape used to compare CPU schedulers in operating-systems
courseware.

## What the data shows

Across three canonical investor profiles (Conservative / Moderate / Aggressive)
plus a sensitivity sweep across the full risk-tolerance range:

- **Mean-Variance** has the highest Sharpe ratio in every experiment, but
  concentrates the Aggressive portfolio at 81% S&P-500 + 15% Bitcoin — the
  classic Markowitz "corner solution" pathology.
- **Genetic** stays diversified (≈10 effective holdings) thanks to its
  HHI-concentration penalty, and survives a synthetic −30% equity stress test
  about 13 percentage points better than Mean-Variance.
- **Each strategy's response to changing risk tolerance is a fingerprint** of
  its underlying AI mechanism: Rule-Based is linear, Fuzzy steps in plateaus,
  Mean-Variance and CSP+Search rise smoothly, Genetic stays nearly flat.

There is no universal winner — it is an explainability-versus-optimality
trade-off, and the right answer for a real robo-advisor is a hybrid.

## Repository layout

```
.
├── README.md
├── assets.py                     10-asset universe + covariance matrix
├── profiles.py                   investor profile dataclass + 3 canonicals
├── metrics.py                    return, vol, Sharpe, HHI, etc.
├── plotting.py                   matplotlib figure helpers
├── experiments.py                runs everything; writes results/
├── build_report.py               assembles the PDF (ReportLab)
├── strategies/
│   ├── __init__.py               StrategyResult dataclass
│   ├── rule_based.py             (1) Symbolic expert system
│   ├── fuzzy.py                  (2) Mamdani fuzzy controller
│   ├── mean_variance.py          (3) Utility-based agent (Markowitz)
│   ├── csp_search.py             (4) CSP + stochastic hill-climb
│   └── genetic.py                (5) Genetic algorithm
├── results/                      generated PNGs + summary.json
└── report/
    └── Report_ParsaRajabi.pdf    final 6-page write-up
```

## Reproduce from a fresh clone

Requires Python 3.10+ with `numpy`, `scipy`, `matplotlib`, and `reportlab`.

```bash
pip install numpy scipy matplotlib reportlab

python3 experiments.py     # runs all 5 strategies on all 3 profiles, writes results/*.png + summary.json
python3 build_report.py    # rebuilds report/Report_ParsaRajabi.pdf from the results
```

`experiments.py` is fully deterministic (fixed random seeds), so every figure
and number in the PDF is bit-for-bit reproducible.

## Author

Parsa Rajabi
