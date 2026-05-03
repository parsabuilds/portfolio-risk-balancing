"""All five AI decision strategies expose a uniform interface.

A strategy is a callable:

    strategy(profile: InvestorProfile) -> StrategyResult

where StrategyResult is the dataclass below. This uniform shape lets the
experiments harness loop over strategies without knowing which one is
which - mirroring the `select(...) -> next_job` interface used in the
prior CPU-scheduling project.
"""

from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np


@dataclass
class StrategyResult:
    name: str                     # short label for tables / plots
    weights: np.ndarray           # length-N, non-negative, sums to 1
    reasoning: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)  # strategy-specific telemetry
