"""Supplier quality scoring.

A supplier whose stock consistently expires unsold destroys margin just as
surely as one who delivers late, but nothing in a delivery-punctuality metric
would ever reveal it. The score here is built from outcomes the data actually
observes rather than from service-level fields the source does not contain.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Weights for the composite supplier quality score. Stated here so they can be
#: argued with rather than reverse-engineered from the output.
QUALITY_WEIGHTS: dict[str, float] = {
    "sell_through": 0.35,  # does their stock actually move?
    "waste_avoidance": 0.30,  # how much of it dies on the shelf?
    "fulfilment": 0.20,  # do orders against it convert?
    "freshness": 0.15,  # how much life is left when it arrives?
}


def build_supplier_metrics(
    listings: pd.DataFrame, providers: pd.DataFrame
) -> pd.DataFrame:
    """Aggregate batch outcomes to one row per supplier and score them."""
    aggregated = (
        listings.groupby("Provider_ID", observed=True)
        .agg(
            Batch_Count=("Food_ID", "count"),
            Total_Quantity=("Quantity", "sum"),
            Total_Fulfilled=("Quantity_Fulfilled", "sum"),
            Total_Remaining=("Inventory_Remaining", "sum"),
            Dead_Stock_Batches=("Is_Dead_Stock", "sum"),
            Expired_Batches=("Is_Expired", "sum"),
            Total_Orders=("Order_Count", "sum"),
            Fulfilled_Orders=("Fulfilled_Order_Count", "sum"),
            Estimated_Revenue=("Estimated_Revenue", "sum"),
            Estimated_Waste_Cost=("Estimated_Waste_Cost", "sum"),
            Mean_Freshness=("Freshness_Score", "mean"),
            Mean_Shelf_Life=("Shelf_Life_Days", "mean"),
        )
        .reset_index()
    )

    quantity = aggregated["Total_Quantity"].replace(0, np.nan)
    orders = aggregated["Total_Orders"].replace(0, np.nan)
    batches = aggregated["Batch_Count"].replace(0, np.nan)

    aggregated["Sell_Through_Pct"] = (
        (aggregated["Total_Fulfilled"] / quantity * 100).fillna(0).round(2)
    )
    aggregated["Waste_Rate_Pct"] = (
        (aggregated["Dead_Stock_Batches"] / batches * 100).fillna(0).round(2)
    )
    aggregated["Fulfilment_Rate_Pct"] = (
        (aggregated["Fulfilled_Orders"] / orders * 100).fillna(0).round(2)
    )
    aggregated["Estimated_Waste_Pct_Of_Revenue"] = (
        (
            aggregated["Estimated_Waste_Cost"]
            / aggregated["Estimated_Revenue"].replace(0, np.nan)
            * 100
        )
        .replace([np.inf, -np.inf], np.nan)
        .round(2)
    )

    # Composite score. Each component is already a 0-100 percentage, so the
    # weighted sum stays on the same scale and remains interpretable.
    aggregated["Provider_Quality_Score"] = (
        QUALITY_WEIGHTS["sell_through"] * aggregated["Sell_Through_Pct"]
        + QUALITY_WEIGHTS["waste_avoidance"] * (100 - aggregated["Waste_Rate_Pct"])
        + QUALITY_WEIGHTS["fulfilment"] * aggregated["Fulfilment_Rate_Pct"]
        + QUALITY_WEIGHTS["freshness"] * aggregated["Mean_Freshness"].fillna(0)
    ).round(2)

    aggregated["Supplier_Rank"] = (
        aggregated["Provider_Quality_Score"]
        .rank(ascending=False, method="min")
        .astype("Int64")
    )
    aggregated["Supplier_Tier"] = pd.cut(
        aggregated["Provider_Quality_Score"],
        bins=[-0.01, 40, 60, 75, 100],
        labels=["Exit candidate", "Needs coaching", "Reliable", "Strategic partner"],
    )

    result = providers.merge(aggregated, on="Provider_ID", how="left")

    logger.info(
        "Scored %d active suppliers. Tiers: %s",
        len(aggregated),
        result["Supplier_Tier"].value_counts().to_dict(),
    )
    return result
