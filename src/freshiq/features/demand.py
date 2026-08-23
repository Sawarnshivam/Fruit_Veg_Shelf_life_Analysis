"""Demand features: rates, rolling windows and demand scoring.

The rolling-window functions here are written to be honest about the 21-day
observation window (finding SEM-01). A 30-day rolling mean over 21 days of data
is not a 30-day mean - it is a 21-day mean wearing a misleading label. Rather
than silently returning that, or returning zero, the windows return ``NA`` and
the accompanying ``*_Has_Full_Window`` flag says so explicitly.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.config.settings import SETTINGS
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def build_daily_demand(claims: pd.DataFrame) -> pd.DataFrame:
    """Aggregate order lines into a gap-filled daily demand series.

    Days with no orders must appear as zero rather than be absent. A rolling
    mean computed over a series with missing days silently averages across
    calendar gaps, overstating demand on quiet days.
    """
    daily = (
        claims.groupby("Order_Date", observed=True)
        .agg(
            Order_Count=("Claim_ID", "count"),
            Fulfilled_Orders=("Is_Fulfilled", "sum"),
            Cancelled_Orders=("Is_Lost", "sum"),
            Quantity_Ordered=("Allocated_Quantity", "sum"),
            Quantity_Fulfilled=("Quantity_Fulfilled", "sum"),
        )
        .reset_index()
    )

    full_range = pd.date_range(
        daily["Order_Date"].min(), daily["Order_Date"].max(), freq="D"
    )
    daily = (
        daily.set_index("Order_Date")
        .reindex(full_range, fill_value=0)
        .rename_axis("Order_Date")
        .reset_index()
    )

    logger.info(
        "Daily demand series: %d days from %s to %s",
        len(daily),
        daily["Order_Date"].min().date(),
        daily["Order_Date"].max().date(),
    )
    return daily


def add_rolling_demand(
    daily: pd.DataFrame,
    value_column: str = "Quantity_Ordered",
    windows: tuple[int, ...] | None = None,
) -> pd.DataFrame:
    """Add rolling means, flagging windows the observation period cannot fill.

    A window is only reported when at least one complete window exists in the
    series. Otherwise the column is present (so downstream schemas stay stable)
    but holds ``NA``, and the companion flag records that the history is
    insufficient rather than the demand being zero.
    """
    result = daily.copy()
    windows = windows or SETTINGS.rolling_windows
    observed_days = len(result)

    for window in windows:
        column = f"Rolling_{window}D_Demand"
        has_full_window = observed_days >= window

        if has_full_window:
            result[column] = (
                result[value_column].rolling(window=window, min_periods=window).mean()
            ).round(2)
        else:
            result[column] = pd.NA
            logger.warning(
                "Rolling %d-day demand not computable: only %d days observed. "
                "Reporting as insufficient history rather than as zero.",
                window,
                observed_days,
            )

        result[f"Rolling_{window}D_Has_Full_Window"] = has_full_window

    # Simple moving average and day-on-day change, both safe at this window.
    # Only exposed when a 7-day window was actually requested and computed.
    if "Rolling_7D_Demand" in result.columns:
        result["Moving_Average_7D"] = result["Rolling_7D_Demand"]
    result["Demand_Change_Pct"] = (
        result[value_column].pct_change().replace([np.inf, -np.inf], np.nan) * 100
    ).round(2)

    return result


def add_day_part_seasonality(claims: pd.DataFrame) -> pd.DataFrame:
    """Derive the only seasonality signal this dataset genuinely supports.

    Calendar seasonality needs at least two full cycles; 21 days provides none.
    What the data *does* carry is ``Meal_Type`` - the day-part an item is
    merchandised for - plus the hour and weekday of each order. Those are real
    intra-week and intra-day patterns, and they are labelled as such so nobody
    mistakes them for a seasonal trend.
    """
    result = claims.copy()
    timestamp = pd.to_datetime(result["Order_Timestamp"])

    result["Order_Hour"] = timestamp.dt.hour
    result["Order_Day_Of_Week"] = timestamp.dt.dayofweek

    result["Order_Day_Part"] = pd.cut(
        result["Order_Hour"],
        bins=[-1, 5, 11, 16, 21, 23],
        labels=["Night", "Morning", "Afternoon", "Evening", "Late Night"],
        ordered=False,
    )
    return result


def add_batch_demand_rates(listings: pd.DataFrame) -> pd.DataFrame:
    """Derive per-batch demand rates and a composite demand score."""
    result = listings.copy()

    # Claim rate: orders raised per unit of stock offered. Normalising by
    # quantity keeps a 50-unit batch with 2 orders from looking as attractive
    # as a 4-unit batch with 2 orders.
    quantity = result["Quantity"].replace(0, np.nan)
    result["Claim_Rate"] = (result["Order_Count"] / quantity).fillna(0).round(4)

    # Fill rate: share of orders on this batch that were actually fulfilled.
    orders = result["Order_Count"].replace(0, np.nan)
    result["Fill_Rate"] = (
        (result["Fulfilled_Order_Count"] / orders * 100).fillna(0).round(2)
    )
    result["Cancellation_Rate"] = (
        (result["Cancelled_Order_Count"] / orders * 100).fillna(0).round(2)
    )

    # Demand score 0-100: blends how much interest a batch attracted with how
    # much of it converted. Percentile-ranked so it is comparable across
    # categories with very different absolute volumes.
    interest = result["Claim_Rate"].rank(pct=True)
    conversion = result["Sell_Through_Rate"].rank(pct=True)
    result["Demand_Score"] = ((0.5 * interest + 0.5 * conversion) * 100).round(2)

    result["Is_Fast_Moving"] = result["Order_Count"] >= SETTINGS.fast_moving_min_claims
    result["Is_Slow_Moving"] = result["Order_Count"] <= SETTINGS.slow_moving_max_claims
    result["Movement_Class"] = np.select(
        [result["Is_Fast_Moving"], result["Is_Slow_Moving"]],
        ["Fast Moving", "Slow Moving"],
        default="Medium Moving",
    )

    logger.info("Movement: %s", result["Movement_Class"].value_counts().to_dict())
    return result
