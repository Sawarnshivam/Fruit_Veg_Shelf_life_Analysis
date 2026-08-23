"""Business-rule validation and flagging.

The governing principle of this pipeline: **flag, never filter.**

Phase 1 established that this dataset's apparent defects are business findings.
353 batches attract no order (dead stock), 38 orders reference already-expired
stock (quality leakage), 376 demand nodes never order (dormant customers). A
pipeline that dropped them would delete precisely the signal the platform
exists to surface, while making its own KPIs look better.

So every rule here adds a boolean or a measure. None removes a row.
"""

from __future__ import annotations

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def flag_post_expiry_orders(
    claims: pd.DataFrame,
    listings: pd.DataFrame,
    log: TransformationLog,
) -> pd.DataFrame:
    """Flag orders placed after the referenced batch had expired.

    Phase 1 measured 38 such orders, up to 5 days past expiry. Two readings are
    possible - expired stock reaching customers, or the two date columns being
    recorded against different clocks - and the data cannot distinguish them.
    Both readings matter, so the rows are retained, flagged, and reported as a
    named quality-leakage KPI rather than silently removed.
    """
    result = claims.copy()

    expiry_lookup = listings.set_index("Food_ID")["Expiry_Date_Parsed"]
    batch_expiry = result["Food_ID"].map(expiry_lookup)
    order_day = result["Order_Timestamp"].dt.normalize()

    result["Batch_Expiry_Date"] = batch_expiry
    result["Days_To_Expiry_At_Order"] = (batch_expiry - order_day).dt.days
    result["Is_Post_Expiry_Order"] = result["Days_To_Expiry_At_Order"] < 0

    flagged = int(result["Is_Post_Expiry_Order"].sum())
    worst = result["Days_To_Expiry_At_Order"].min()

    log.record(
        rule_id="C-11",
        table="claims",
        column="Is_Post_Expiry_Order",
        rule="Flag orders raised against already-expired stock",
        rows_in=len(result),
        rows_affected=flagged,
        assumption_id="SEM-04",
        note=(
            f"{flagged} orders up to {int(-worst)} days past expiry. Retained "
            "and flagged - the count is the business finding."
        ),
    )
    return result


def flag_dead_stock(
    listings: pd.DataFrame, claims: pd.DataFrame, log: TransformationLog
) -> pd.DataFrame:
    """Flag inventory batches that attracted no order."""
    result = listings.copy()
    ordered = set(claims["Food_ID"].dropna())

    result["Order_Count"] = (
        result["Food_ID"]
        .map(claims["Food_ID"].value_counts())
        .fillna(0)
        .astype("Int64")
    )
    result["Is_Dead_Stock"] = ~result["Food_ID"].isin(ordered)

    flagged = int(result["Is_Dead_Stock"].sum())
    units = int(result.loc[result["Is_Dead_Stock"], "Quantity"].sum())

    log.record(
        rule_id="C-11",
        table="food_listings",
        column="Is_Dead_Stock",
        rule="Flag batches with no orders against them",
        rows_in=len(result),
        rows_affected=flagged,
        assumption_id="SEM-05",
        note=(
            f"{flagged} batches ({100 * flagged / len(result):.1f}%) holding "
            f"{units:,} units. The core waste signal, not a data defect."
        ),
    )
    return result


def flag_inactive_masters(
    frame: pd.DataFrame,
    table: str,
    key_column: str,
    referenced_keys: set,
    flag_name: str,
    log: TransformationLog,
) -> pd.DataFrame:
    """Flag master-data rows never referenced by a fact table."""
    result = frame.copy()
    result[flag_name] = ~result[key_column].isin(referenced_keys)
    flagged = int(result[flag_name].sum())

    log.record(
        rule_id="C-11",
        table=table,
        column=flag_name,
        rule=f"Flag unreferenced {table} records",
        rows_in=len(result),
        rows_affected=flagged,
        note=(
            f"{flagged} of {len(result)} "
            f"({100 * flagged / len(result):.1f}%) never referenced"
        ),
    )
    return result


def assert_row_counts(
    frames: dict[str, pd.DataFrame], expected: dict[str, int]
) -> None:
    """Verify that cleaning preserved every input row.

    Raises
    ------
    ValueError
        If any table's row count changed.

    """
    problems = [
        f"{name}: expected {expected[name]}, got {len(frame)}"
        for name, frame in frames.items()
        if len(frame) != expected.get(name)
    ]
    if problems:
        raise ValueError(
            "Cleaning changed row counts, which this pipeline forbids - "
            "findings are flagged, never filtered. " + "; ".join(problems)
        )
    logger.info("Row-count check passed: %s", {k: len(v) for k, v in frames.items()})
