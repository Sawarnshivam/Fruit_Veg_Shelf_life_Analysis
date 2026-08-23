"""ABC and XYZ classification.

Two orthogonal questions that are often conflated:

* **ABC** - how much is this worth? Pareto on cumulative revenue contribution.
* **XYZ** - how predictable is it? Coefficient of variation of demand.

Crossing them is what makes the output actionable. An AX item (high value,
stable) should be planned tightly with minimal buffer. An AZ item (high value,
erratic) is where safety stock earns its keep. A CZ item (low value, erratic) is
usually a delisting conversation. Neither classification alone tells you that.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from freshiq.config.settings import SETTINGS
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def classify_abc(
    frame: pd.DataFrame,
    value_column: str,
    group_column: str = "Category",
    output_column: str = "ABC_Class",
) -> pd.DataFrame:
    """Assign ABC classes on cumulative share of ``value_column``.

    Classification runs at the group level rather than the row level: a single
    inventory batch is too granular a unit to call "an A item". The class is
    computed per category and then broadcast back to every batch in it.
    """
    result = frame.copy()

    totals = (
        result.groupby(group_column, observed=True)[value_column]
        .sum()
        .sort_values(ascending=False)
    )
    # Classify on the cumulative share *preceding* each item, so that the item
    # which carries cumulative revenue across the 70% line is itself an A item.
    # Testing the inclusive cumulative instead demotes the single largest
    # contributor whenever it alone exceeds the threshold - which is exactly the
    # item that most needs A treatment.
    cumulative_before = (totals.cumsum() - totals) / totals.sum()

    classes = pd.Series(
        np.select(
            [
                cumulative_before < SETTINGS.abc_a_threshold,
                cumulative_before < SETTINGS.abc_b_threshold,
            ],
            ["A", "B"],
            default="C",
        ),
        index=totals.index,
        name=output_column,
    )

    group_key = result[group_column].astype("string")
    result[output_column] = group_key.map(classes).astype("string")
    result[f"{output_column}_Share_Pct"] = (
        group_key.map(totals / totals.sum() * 100).astype("float64").round(2)
    )

    logger.info("ABC on %s: %s", value_column, classes.value_counts().to_dict())
    return result


def classify_xyz(
    frame: pd.DataFrame,
    daily_demand_by_group: pd.DataFrame,
    group_column: str = "Category",
    output_column: str = "XYZ_Class",
) -> pd.DataFrame:
    """Assign XYZ classes on the coefficient of variation of daily demand.

    CoV (standard deviation / mean) is used rather than raw variance because it
    is scale-free: a category selling 500 units a day and one selling 5 become
    directly comparable on volatility.
    """
    result = frame.copy()

    stats = (
        daily_demand_by_group.groupby(group_column, observed=True)["Quantity_Ordered"]
        .agg(["mean", "std"])
        .fillna(0)
    )
    cov = (stats["std"] / stats["mean"].replace(0, np.nan)).fillna(np.inf)

    classes = pd.Series(
        np.select(
            [cov < SETTINGS.xyz_x_threshold, cov < SETTINGS.xyz_y_threshold],
            ["X", "Y"],
            default="Z",
        ),
        index=cov.index,
        name=output_column,
    )

    group_key = result[group_column].astype("string")
    result[output_column] = group_key.map(classes).astype("string")
    result["Demand_CoV"] = (
        group_key.map(cov.replace(np.inf, np.nan)).astype("float64").round(4)
    )

    logger.info("XYZ: %s", classes.value_counts().to_dict())
    return result


def add_combined_class(frame: pd.DataFrame) -> pd.DataFrame:
    """Cross ABC with XYZ and attach the resulting planning strategy."""
    result = frame.copy()
    result["ABC_XYZ_Class"] = result["ABC_Class"].astype("string") + result[
        "XYZ_Class"
    ].astype("string")

    strategies = {
        "AX": (
            "Plan tightly - high value, predictable. "
            "Minimal buffer, frequent small orders."
        ),
        "AY": "Plan actively - high value, moderate volatility. Moderate buffer.",
        "AZ": (
            "Buffer heavily - high value, erratic. " "This is where safety stock pays."
        ),
        "BX": "Automate - steady mid-value. Reorder-point driven.",
        "BY": "Review monthly - mid value, some volatility.",
        "BZ": "Review case by case - mid value, unpredictable.",
        "CX": (
            "Automate fully - low value, predictable. "
            "Do not spend planner time here."
        ),
        "CY": "Minimise handling - low value, some volatility.",
        "CZ": "Delist candidate - low value and unpredictable.",
    }
    result["Planning_Strategy"] = result["ABC_XYZ_Class"].map(strategies)
    return result
