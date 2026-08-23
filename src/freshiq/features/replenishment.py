"""Replenishment features: safety stock, reorder point and recommendations.

Standard inventory theory, applied with one important adjustment for fresh
produce: **safety stock is capped by shelf life**. The textbook formula will
happily recommend holding twelve days of buffer on a product that lives for two,
which converts a stock-out problem into a waste problem. Nothing in the standard
formula knows about expiry, so the cap has to be applied explicitly.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.config.settings import SETTINGS
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def add_replenishment_features(
    listings: pd.DataFrame, demand_stats: pd.DataFrame
) -> pd.DataFrame:
    """Derive safety stock, reorder point and a reorder recommendation.

    Parameters
    ----------
    listings:
        Batch-level frame carrying ``Category`` and inventory position.
    demand_stats:
        Per-category daily demand mean and standard deviation.

    """
    result = listings.copy()

    # Cast the category key to string before mapping: mapping a categorical
    # Series returns a Categorical, which cannot take part in arithmetic.
    category = result["Category"].astype("string")
    regime = result["Temperature_Regime"].astype("string")

    result["Daily_Demand_Mean"] = (
        category.map(demand_stats["mean"]).astype("float64").fillna(0.0)
    )
    result["Daily_Demand_Std"] = (
        category.map(demand_stats["std"]).astype("float64").fillna(0.0)
    )
    result["Lead_Time_Days"] = (
        regime.map(SETTINGS.lead_time_days).astype("float64").fillna(2).astype(int)
    )

    # Safety stock = z * sigma * sqrt(lead time), the standard formula for
    # demand variability over a fixed lead time.
    raw_safety_stock = (
        SETTINGS.service_level_z
        * result["Daily_Demand_Std"]
        * np.sqrt(result["Lead_Time_Days"])
    )

    # The fresh-produce adjustment: never hold more buffer than the product can
    # physically survive. Holding a 12-day buffer on a 2-day salad guarantees
    # waste, so the cap is the binding constraint for perishables.
    shelf_life_cap = result["Daily_Demand_Mean"] * result["Shelf_Life_Days"]
    result["Safety_Stock_Estimate"] = (
        np.minimum(raw_safety_stock, shelf_life_cap).clip(lower=0).round(1)
    )
    result["Safety_Stock_Capped_By_Shelf_Life"] = raw_safety_stock > shelf_life_cap

    result["Reorder_Point"] = (
        result["Daily_Demand_Mean"] * result["Lead_Time_Days"]
        + result["Safety_Stock_Estimate"]
    ).round(1)

    # Recommendation logic, ordered by urgency. Expired stock is never
    # reordered against - it must be written off first, and recommending a
    # replenishment on it would hide the write-off.
    result["Reorder_Recommendation"] = np.select(
        [
            result["Is_Expired"],
            result["Available_To_Promise"] <= 0,
            result["Available_To_Promise"] < result["Reorder_Point"],
            result["Is_Near_Expiry"] & (result["Inventory_Remaining"] > 0),
            result["Is_Slow_Moving"],
        ],
        [
            "Write off - expired",
            "Reorder urgently - no stock available",
            "Reorder - below reorder point",
            "Mark down - near expiry, do not reorder",
            "Reduce intake - slow moving",
        ],
        default="No action - adequately stocked",
    )

    result["Requires_Action"] = (
        result["Reorder_Recommendation"] != "No action - adequately stocked"
    )

    logger.info(
        "Replenishment: %s",
        result["Reorder_Recommendation"].value_counts().to_dict(),
    )
    return result
