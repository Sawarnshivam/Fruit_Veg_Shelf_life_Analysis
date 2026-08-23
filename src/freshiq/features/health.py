"""Business Health Score.

A single number that cannot be gamed by trading one problem for another.

Any analyst can drive waste to zero by understocking, and any analyst can reach
a 100% fill rate by overstocking. Reporting either in isolation rewards exactly
the behaviour the business does not want. The composite below prices in both
sides of that trade-off plus the two things that make a good result sustainable:
selling stock while it is still fresh, and doing it with suppliers who can keep
it up.

Weights come from ``SETTINGS.health_weights`` (assumption A-15) and are
validated at import to sum to 1.0, so the score always stays on a 0-100 scale.
"""

from __future__ import annotations

import pandas as pd

from freshiq.config.settings import SETTINGS
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

HEALTH_BANDS: list[tuple[float, str]] = [
    (80.0, "Healthy"),
    (65.0, "Acceptable"),
    (50.0, "Under pressure"),
    (0.0, "Critical"),
]


def band_for(score: float) -> str:
    """Return the health band for a score."""
    for threshold, label in HEALTH_BANDS:
        if score >= threshold:
            return label
    return "Critical"


def compute_business_health(
    listings: pd.DataFrame, suppliers: pd.DataFrame
) -> dict[str, float | str]:
    """Compute the overall Business Health Score and its components."""
    weights = SETTINGS.health_weights

    total_orders = listings["Order_Count"].sum()
    fulfilled_orders = listings["Fulfilled_Order_Count"].sum()
    fill_rate = 100 * fulfilled_orders / total_orders if total_orders else 0.0

    total_quantity = listings["Quantity"].sum()
    wasted_quantity = listings.loc[listings["Is_Expired"], "Inventory_Remaining"].sum()
    waste_rate = 100 * wasted_quantity / total_quantity if total_quantity else 0.0

    freshness = float(listings["Freshness_Score"].mean())
    supplier_quality = float(suppliers["Provider_Quality_Score"].dropna().mean())

    score = (
        weights["fill_rate"] * fill_rate
        + weights["waste_rate_inverse"] * (100 - waste_rate)
        + weights["freshness"] * freshness
        + weights["supplier_quality"] * supplier_quality
    )

    result = {
        "Business_Health_Score": round(score, 2),
        "Health_Band": band_for(score),
        "Component_Fill_Rate": round(fill_rate, 2),
        "Component_Waste_Rate": round(waste_rate, 2),
        "Component_Freshness": round(freshness, 2),
        "Component_Supplier_Quality": round(supplier_quality, 2),
    }
    logger.info(
        "Business Health Score: %(Business_Health_Score)s (%(Health_Band)s)", result
    )
    return result
