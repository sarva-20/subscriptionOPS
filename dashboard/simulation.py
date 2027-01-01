"""Pure calculations for dashboard what-if scenarios."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ScenarioProjection:
    baseline_mrr: float
    projected_mrr: float
    projected_churn_rate_pct: float

    @property
    def mrr_change(self) -> float:
        return self.projected_mrr - self.baseline_mrr


def simulate_scenario(
    current_mrr: float,
    observed_churn_rate_pct: float,
    price_increase_pct: float,
    churn_reduction_pct: float,
) -> ScenarioProjection:
    values = (
        current_mrr,
        observed_churn_rate_pct,
        price_increase_pct,
        churn_reduction_pct,
    )
    if not all(isfinite(value) for value in values):
        raise ValueError("Scenario inputs must be finite numbers.")
    if current_mrr < 0:
        raise ValueError("Current MRR cannot be negative.")
    if not 0 <= observed_churn_rate_pct <= 100:
        raise ValueError("Observed churn rate must be between 0 and 100.")
    if not 0 <= price_increase_pct <= 100:
        raise ValueError("Price increase must be between 0 and 100.")
    if not 0 <= churn_reduction_pct <= 100:
        raise ValueError("Churn reduction must be between 0 and 100.")

    projected_churn_rate = observed_churn_rate_pct * (1 - churn_reduction_pct / 100)
    baseline_mrr = current_mrr * (1 - observed_churn_rate_pct / 100)
    projected_mrr = (
        current_mrr
        * (1 + price_increase_pct / 100)
        * (1 - projected_churn_rate / 100)
    )
    return ScenarioProjection(
        baseline_mrr=baseline_mrr,
        projected_mrr=projected_mrr,
        projected_churn_rate_pct=projected_churn_rate,
    )
