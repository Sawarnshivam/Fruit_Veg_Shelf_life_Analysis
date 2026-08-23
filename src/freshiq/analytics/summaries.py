"""Summary tables.

Pre-aggregated views shaped for direct consumption by Excel pivot tables and
Power BI. Building them here rather than in the BI tool keeps one definition of
each aggregate, so Excel and Power BI cannot quietly diverge.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def _safe_pct(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Percentage that returns NaN rather than inf on a zero denominator."""
    return (100.0 * numerator / denominator.replace(0, np.nan)).round(2)


def category_summary(inventory: pd.DataFrame) -> pd.DataFrame:
    """One row per category: the category manager's landing table."""
    summary = (
        inventory.groupby("Category", observed=True)
        .agg(
            Department=("Department", "first"),
            Temperature_Regime=("Temperature_Regime", "first"),
            Shelf_Life_Days=("Shelf_Life_Days", "first"),
            Batches=("Food_ID", "count"),
            Units_Held=("Quantity", "sum"),
            Units_Sold=("Quantity_Fulfilled", "sum"),
            Units_Remaining=("Inventory_Remaining", "sum"),
            Dead_Stock_Batches=("Is_Dead_Stock", "sum"),
            Expired_Batches=("Is_Expired", "sum"),
            Total_Orders=("Order_Count", "sum"),
            Fulfilled_Orders=("Fulfilled_Order_Count", "sum"),
            Cancelled_Orders=("Cancelled_Order_Count", "sum"),
            Avg_Freshness=("Freshness_Score", "mean"),
            Avg_Waste_Risk=("Waste_Risk_Score", "mean"),
            Avg_Turnover=("Inventory_Turnover", "mean"),
            Estimated_Revenue=("Estimated_Revenue", "sum"),
            Estimated_Waste_Cost=("Estimated_Waste_Cost", "sum"),
            Estimated_Lost_Revenue=("Estimated_Lost_Revenue", "sum"),
            ABC_Class=("ABC_Class", "first"),
            XYZ_Class=("XYZ_Class", "first"),
        )
        .reset_index()
    )

    summary["Sell_Through_Pct"] = _safe_pct(
        summary["Units_Sold"], summary["Units_Held"]
    )
    summary["Dead_Stock_Rate_Pct"] = _safe_pct(
        summary["Dead_Stock_Batches"], summary["Batches"]
    )
    summary["Fill_Rate_Pct"] = _safe_pct(
        summary["Fulfilled_Orders"], summary["Total_Orders"]
    )
    summary["Revenue_Share_Pct"] = _safe_pct(
        summary["Estimated_Revenue"],
        pd.Series([summary["Estimated_Revenue"].sum()] * len(summary)),
    )
    summary["Avg_Freshness"] = summary["Avg_Freshness"].round(2)
    summary["Avg_Waste_Risk"] = summary["Avg_Waste_Risk"].round(2)
    summary["Avg_Turnover"] = summary["Avg_Turnover"].round(4)

    logger.info("Category summary: %d categories", len(summary))
    return summary.sort_values("Estimated_Revenue", ascending=False)


def supplier_summary(suppliers: pd.DataFrame, top_n: int | None = None) -> pd.DataFrame:
    """Active suppliers ranked by quality score.

    Inactive suppliers are excluded rather than scored zero - they have no
    outcomes to be judged on.
    """
    active = suppliers[~suppliers["Is_Inactive_Supplier"]].copy()
    columns = [
        "Provider_ID",
        "Name",
        "Type",
        "Sourcing_Model",
        "Region",
        "Zone",
        "Dark_Store",
        "Batch_Count",
        "Total_Quantity",
        "Total_Fulfilled",
        "Dead_Stock_Batches",
        "Sell_Through_Pct",
        "Fill_Rate_Pct",
        "Waste_Rate_Pct",
        "Mean_Freshness",
        "Estimated_Revenue",
        "Estimated_Waste_Cost",
        "Provider_Quality_Score",
        "Supplier_Rank",
        "Supplier_Tier",
    ]
    available = [c for c in columns if c in active.columns]
    summary = active[available].sort_values("Provider_Quality_Score", ascending=False)

    if top_n:
        summary = summary.head(top_n)
    logger.info("Supplier summary: %d active suppliers", len(summary))
    return summary


def expiry_watchlist(inventory: pd.DataFrame, top_n: int = 100) -> pd.DataFrame:
    """Return the operational action list, ordered by urgency then value."""
    watchlist = inventory[
        (inventory["Inventory_Remaining"] > 0) & (inventory["Expiry_Status"] != "Fresh")
    ].copy()

    urgency = {"Expired": 1, "Critical": 2, "Near Expiry": 3, "Fresh": 4}
    watchlist["Urgency_Rank"] = watchlist["Expiry_Status"].map(urgency)
    watchlist["Estimated_Value_At_Risk"] = (
        watchlist["Inventory_Remaining"] * watchlist["Unit_Cost_INR"]
    ).round(2)

    columns = [
        "Food_ID",
        "Category",
        "Temperature_Regime",
        "Expiry_Date_Parsed",
        "Days_To_Expiry",
        "Expiry_Status",
        "Inventory_Remaining",
        "Freshness_Score",
        "Waste_Risk_Score",
        "Waste_Risk_Band",
        "Reorder_Recommendation",
        "Estimated_Value_At_Risk",
        "Urgency_Rank",
    ]
    result = (
        watchlist[[c for c in columns if c in watchlist.columns]]
        .sort_values(
            ["Urgency_Rank", "Estimated_Value_At_Risk"], ascending=[True, False]
        )
        .head(top_n)
    )
    logger.info("Expiry watchlist: %d batches needing action", len(result))
    return result


def abc_xyz_matrix(inventory: pd.DataFrame) -> pd.DataFrame:
    """Return the planning matrix: value crossed with predictability."""
    matrix = (
        inventory.groupby("ABC_XYZ_Class", observed=True)
        .agg(
            Categories=("Category", "nunique"),
            Category_List=("Category", lambda s: ", ".join(sorted(set(s)))),
            Batches=("Food_ID", "count"),
            Units_Held=("Quantity", "sum"),
            Estimated_Revenue=("Estimated_Revenue", "sum"),
            Estimated_Waste_Cost=("Estimated_Waste_Cost", "sum"),
            Avg_Safety_Stock=("Safety_Stock_Estimate", "mean"),
            Planning_Strategy=("Planning_Strategy", "first"),
        )
        .reset_index()
        .sort_values("Estimated_Revenue", ascending=False)
    )
    matrix["Avg_Safety_Stock"] = matrix["Avg_Safety_Stock"].round(1)
    return matrix


def daily_trend(daily_demand: pd.DataFrame) -> pd.DataFrame:
    """Return the daily series with unsupported rolling windows dropped.

    Columns that are entirely null carry no information and clutter a pivot
    table; the fact that they are unsupported is recorded in the KPI catalogue
    rather than repeated as a column of blanks.
    """
    result = daily_demand.copy()
    empty = [
        column
        for column in result.columns
        if column.startswith("Rolling_") and result[column].isna().all()
    ]
    if empty:
        logger.info("Dropping unsupported rolling windows from trend: %s", empty)
        result = result.drop(columns=empty)
    flags = [c for c in result.columns if c.endswith("_Has_Full_Window")]
    return result.drop(columns=flags)


def waste_analysis(inventory: pd.DataFrame) -> pd.DataFrame:
    """Waste split by cause, which is what determines the fix.

    "Never ordered" means buy less. "Ordered but too late" means move stock
    faster. Reporting a single waste number hides which lever to pull.
    """
    inventory = inventory.copy()
    inventory["Waste_Pattern"] = np.select(
        [
            inventory["Is_Dead_Stock"] & inventory["Is_Expired"],
            inventory["Is_Dead_Stock"] & ~inventory["Is_Expired"],
            ~inventory["Is_Dead_Stock"] & inventory["Is_Expired"],
        ],
        [
            "Never ordered, now expired",
            "Never ordered, still in date",
            "Partly sold, expired with stock left",
        ],
        default="Partly sold, still in date",
    )

    summary = (
        inventory.groupby("Waste_Pattern", observed=True)
        .agg(
            Batches=("Food_ID", "count"),
            Units_Remaining=("Inventory_Remaining", "sum"),
            Estimated_Waste_Cost=("Estimated_Waste_Cost", "sum"),
            Estimated_At_Risk=("Estimated_Waste_At_Risk", "sum"),
        )
        .reset_index()
    )
    summary["Pct_Of_Batches"] = _safe_pct(
        summary["Batches"], pd.Series([summary["Batches"].sum()] * len(summary))
    )
    return summary.sort_values("Estimated_Waste_Cost", ascending=False)
