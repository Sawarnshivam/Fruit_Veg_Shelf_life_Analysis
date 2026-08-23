"""Estimated financial features.

**Every figure in this module is modelled, not measured.** The source contains
no price, cost or margin data (finding SEM-07), so all monetary values derive
from the price master in ``config.settings`` under assumptions A-04 and A-05.

The ``Estimated_`` prefix is mandatory and applied without exception. It carries
through to the SQL views, the Excel workbook and the DAX measures, so that no
consumer anywhere in the stack can mistake a modelled rupee for a recorded one.

What this means in practice: the **relative** comparison between categories and
suppliers is trustworthy, because a proportional error in the price master
cancels out of any ranking. The **absolute** rupee totals are only as good as
the price master itself. The dashboards therefore lead with contribution share
and ranking, and treat headline totals as indicative.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def add_financial_features(listings: pd.DataFrame) -> pd.DataFrame:
    """Derive estimated revenue, waste cost and lost revenue per batch."""
    result = listings.copy()

    # Revenue realised on units actually fulfilled.
    result["Estimated_Revenue"] = (
        result["Quantity_Fulfilled"] * result["Unit_Price_INR"]
    ).round(2)

    # Cost of the stock brought in, whether or not it sold.
    result["Estimated_Inventory_Value"] = (
        result["Quantity"] * result["Unit_Cost_INR"]
    ).round(2)

    result["Estimated_Gross_Profit"] = (
        result["Quantity_Fulfilled"]
        * (result["Unit_Price_INR"] - result["Unit_Cost_INR"])
    ).round(2)

    # Waste is realised only once a batch has expired. Unsold stock on a batch
    # that is still in date is *at risk*, not yet lost - conflating the two
    # would overstate waste by counting stock that may still sell.
    result["Estimated_Waste_Cost"] = np.where(
        result["Is_Expired"],
        result["Inventory_Remaining"] * result["Unit_Cost_INR"],
        0.0,
    ).round(2)

    result["Estimated_Waste_At_Risk"] = np.where(
        (~result["Is_Expired"]) & result["Is_Near_Expiry"],
        result["Inventory_Remaining"] * result["Unit_Cost_INR"],
        0.0,
    ).round(2)

    # Revenue forgone on cancelled orders - demand the network saw and failed
    # to convert.
    result["Estimated_Lost_Revenue"] = (
        result["Quantity_Lost"] * result["Unit_Price_INR"]
    ).round(2)

    # The full cost of a batch going wrong: the stock written off plus the
    # margin never earned on it.
    result["Estimated_Total_Value_Leak"] = (
        result["Estimated_Waste_Cost"] + result["Estimated_Lost_Revenue"]
    ).round(2)

    result["Estimated_Margin_Pct"] = (
        (
            result["Estimated_Gross_Profit"]
            / result["Estimated_Revenue"].replace(0, np.nan)
        )
        * 100
    ).round(2)

    logger.info(
        "Estimated: revenue %.0f | waste cost %.0f | lost revenue %.0f "
        "| at risk %.0f (all modelled, A-04/A-05)",
        result["Estimated_Revenue"].sum(),
        result["Estimated_Waste_Cost"].sum(),
        result["Estimated_Lost_Revenue"].sum(),
        result["Estimated_Waste_At_Risk"].sum(),
    )
    return result


def add_category_contribution(
    frame: pd.DataFrame, value_column: str = "Estimated_Revenue"
) -> pd.DataFrame:
    """Add each category's share of the total, and its running cumulative share."""
    result = frame.copy()

    totals = result.groupby("Category", observed=True)[value_column].sum()
    grand_total = totals.sum()
    category = result["Category"].astype("string")

    result["Category_Contribution_Pct"] = (
        category.map(totals / grand_total * 100).astype("float64")
    ).round(2)

    ranked = totals.sort_values(ascending=False)
    result["Category_Cumulative_Pct"] = (
        category.map(ranked.cumsum() / grand_total * 100).astype("float64")
    ).round(2)
    result["Category_Rank"] = (
        category.map(pd.Series(range(1, len(ranked) + 1), index=ranked.index))
    ).astype("Int64")

    return result
