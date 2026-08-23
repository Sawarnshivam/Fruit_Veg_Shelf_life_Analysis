"""Order-quantity allocation (assumption A-16).

The single most consequential derivation in the project. ``claims_data.csv``
records *that* an order happened but never *how much* was ordered, while
``food_listings_data.csv`` holds quantity only at the batch level. Without a
declared rule linking the two, Fill Rate, Inventory Turnover, Inventory
Remaining, Estimated Revenue and Estimated Waste Cost are all undefined.

The rule
--------
A batch's ``Quantity`` is divided evenly across every order line raised against
it. Each status then does something different to the stock:

===========  ==========================================================
``Completed``  consumes stock - revenue recognised, units gone
``Pending``    reserves stock - committed but not yet shipped
``Cancelled``  releases stock - the units return to available inventory
===========  ==========================================================

Why even division
-----------------
It is the only rule available that does not invent information. Any weighted
alternative would need an order-size distribution the source does not contain,
so the weights would be fabricated rather than measured.

Its limits are worth stating plainly: batch-level totals are **robust** under
this rule, because allocations always sum back to ``Quantity`` regardless of how
orders are actually distributed. Per-order and per-customer figures are **not** -
they assume every order against a batch is the same size. Comparisons across
categories and suppliers therefore carry far more weight than any single
order-level number, which is why the dashboards lead with the former.

Batches with no orders receive an allocation of zero and retain their full
quantity, which is exactly what dead stock is.
"""

from __future__ import annotations

import pandas as pd

from freshiq.config.settings import FULFILLED_STATUSES, LOST_STATUSES
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def allocate_order_quantities(
    claims: pd.DataFrame, listings: pd.DataFrame
) -> pd.DataFrame:
    """Attach an allocated quantity to every order line.

    Parameters
    ----------
    claims:
        Cleaned order lines, containing ``Food_ID`` and ``Status``.
    listings:
        Cleaned inventory batches, containing ``Food_ID`` and ``Quantity``.

    Returns
    -------
    pd.DataFrame
        ``claims`` plus ``Batch_Quantity``, ``Orders_On_Batch`` and
        ``Allocated_Quantity``.

    """
    result = claims.copy()

    orders_per_batch = result["Food_ID"].value_counts()
    batch_quantity = listings.set_index("Food_ID")["Quantity"]

    result["Orders_On_Batch"] = result["Food_ID"].map(orders_per_batch).astype("Int64")
    result["Batch_Quantity"] = result["Food_ID"].map(batch_quantity).astype("Int64")

    # Even split. Kept as a float: rounding per line would make allocations stop
    # summing to the batch quantity, silently creating or destroying stock.
    result["Allocated_Quantity"] = result["Batch_Quantity"].astype("float64") / result[
        "Orders_On_Batch"
    ].astype("float64")

    status = result["Status"].astype("string")
    result["Quantity_Fulfilled"] = result["Allocated_Quantity"].where(
        status.isin(FULFILLED_STATUSES), 0.0
    )
    result["Quantity_Lost"] = result["Allocated_Quantity"].where(
        status.isin(LOST_STATUSES), 0.0
    )
    result["Quantity_Reserved"] = result["Allocated_Quantity"].where(
        ~status.isin(FULFILLED_STATUSES + LOST_STATUSES), 0.0
    )

    logger.info(
        "Allocated %.0f units across %d order lines (%.0f fulfilled, "
        "%.0f reserved, %.0f released)",
        result["Allocated_Quantity"].sum(),
        len(result),
        result["Quantity_Fulfilled"].sum(),
        result["Quantity_Reserved"].sum(),
        result["Quantity_Lost"].sum(),
    )
    return result


def summarise_batch_demand(claims_allocated: pd.DataFrame) -> pd.DataFrame:
    """Roll allocated order lines up to one row per inventory batch."""
    summary = (
        claims_allocated.groupby("Food_ID", observed=True)
        .agg(
            Order_Count=("Claim_ID", "count"),
            Fulfilled_Order_Count=("Is_Fulfilled", "sum"),
            Cancelled_Order_Count=("Is_Lost", "sum"),
            Pending_Order_Count=("Is_Open", "sum"),
            Quantity_Fulfilled=("Quantity_Fulfilled", "sum"),
            Quantity_Reserved=("Quantity_Reserved", "sum"),
            Quantity_Lost=("Quantity_Lost", "sum"),
            First_Order_Date=("Order_Date", "min"),
            Last_Order_Date=("Order_Date", "max"),
        )
        .reset_index()
    )
    logger.info("Summarised demand for %d batches with orders", len(summary))
    return summary


def verify_allocation_conserves_quantity(
    claims_allocated: pd.DataFrame, listings: pd.DataFrame, tolerance: float = 1e-6
) -> None:
    """Assert that allocations sum back to each batch's quantity.

    The core invariant of A-16. A violation means stock has been created or
    destroyed by the allocation itself, which would corrupt every volume and
    money metric downstream.

    Raises
    ------
    ValueError
        If any batch's allocated total differs from its recorded quantity.

    """
    allocated = claims_allocated.groupby("Food_ID", observed=True)[
        "Allocated_Quantity"
    ].sum()
    expected = listings.set_index("Food_ID")["Quantity"].reindex(allocated.index)

    drift = (allocated - expected).abs()
    offenders = drift[drift > tolerance]
    if not offenders.empty:
        raise ValueError(
            f"Allocation failed to conserve quantity on {len(offenders)} "
            f"batch(es). Worst drift {offenders.max():.6f} units on "
            f"Food_ID {offenders.idxmax()}. Allocations must always sum to the "
            "batch quantity - anything else invents or destroys stock."
        )
    logger.info("Allocation invariant holds across %d batches", len(allocated))
