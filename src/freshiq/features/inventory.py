"""Inventory position and movement features."""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.config.settings import SETTINGS
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def add_inventory_features(
    listings: pd.DataFrame, batch_demand: pd.DataFrame
) -> pd.DataFrame:
    """Join allocated demand onto batches and derive the inventory position."""
    result = listings.merge(batch_demand, on="Food_ID", how="left")

    # A batch with no orders has zero demand, not missing demand. The
    # distinction matters: dead stock is an observation, not a gap.
    demand_columns = [
        "Order_Count",
        "Fulfilled_Order_Count",
        "Cancelled_Order_Count",
        "Pending_Order_Count",
        "Quantity_Fulfilled",
        "Quantity_Reserved",
        "Quantity_Lost",
    ]
    for column in demand_columns:
        if column in result.columns:
            result[column] = result[column].fillna(0)

    result["Inventory_Remaining"] = (
        result["Quantity"] - result["Quantity_Fulfilled"]
    ).clip(lower=0)

    # What could still be promised to a customer: physical stock less what is
    # already committed to open orders.
    result["Available_To_Promise"] = (
        result["Quantity"] - result["Quantity_Fulfilled"] - result["Quantity_Reserved"]
    ).clip(lower=0)

    quantity = result["Quantity"].replace(0, np.nan)
    result["Inventory_Utilisation_Pct"] = (
        (result["Quantity_Fulfilled"] / quantity * 100).fillna(0).round(2)
    )
    result["Sell_Through_Rate"] = (
        (result["Quantity_Fulfilled"] / quantity).fillna(0).round(4)
    )

    # Turnover at batch grain: units sold per unit of average stock held. With a
    # single stock snapshot, average inventory is approximated as the midpoint
    # of opening and closing quantity - the standard simplification when only
    # endpoints are known.
    average_inventory = (
        (result["Quantity"] + result["Inventory_Remaining"]) / 2
    ).replace(0, np.nan)
    result["Inventory_Turnover"] = (
        (result["Quantity_Fulfilled"] / average_inventory).fillna(0).round(4)
    )

    # Days of stock left at the observed rate of sale.
    daily_rate = (result["Quantity_Fulfilled"] / SETTINGS.rolling_windows[1]).replace(
        0, np.nan
    )
    result["Days_On_Hand"] = (
        (result["Inventory_Remaining"] / daily_rate).replace([np.inf, -np.inf], np.nan)
    ).round(2)

    logger.info(
        "Inventory: %.0f units held, %.0f fulfilled, %.0f remaining "
        "(utilisation %.1f%%)",
        result["Quantity"].sum(),
        result["Quantity_Fulfilled"].sum(),
        result["Inventory_Remaining"].sum(),
        100 * result["Quantity_Fulfilled"].sum() / result["Quantity"].sum(),
    )
    return result
