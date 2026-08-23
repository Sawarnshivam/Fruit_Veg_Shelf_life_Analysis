"""Business-context enrichment.

The source describes *what happened* but carries almost nothing about what any
of it is worth. This module attaches the commercial context: what category an
item belongs to, how long it keeps, what it sells for, and what an order status
means operationally.

Every value added here originates in ``freshiq.config.settings`` under a
numbered assumption. Nothing is invented inline, and every monetary output is
prefixed ``Estimated_`` so no consumer can mistake a modelled rupee for a
measured one.
"""

from __future__ import annotations

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.config.settings import (
    CATEGORY_SPECS,
    FULFILLED_STATUSES,
    LOST_STATUSES,
    PROVIDER_TYPE_MAP,
    RECEIVER_TYPE_MAP,
)
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def attach_category_attributes(
    frame: pd.DataFrame, table: str, column: str, log: TransformationLog
) -> pd.DataFrame:
    """Join the category specification onto each inventory batch.

    Raises
    ------
    ValueError
        If the source contains a category absent from ``CATEGORY_SPECS``. An
        unmapped category would silently produce null prices and shelf lives,
        quietly excluding those rows from every financial and expiry metric.

    """
    result = frame.copy()
    values = result[column].astype("string")

    unmapped = sorted(set(values.dropna()) - set(CATEGORY_SPECS))
    if unmapped:
        raise ValueError(
            f"{table}.{column} contains categories with no specification: "
            f"{unmapped}. Add them to CATEGORY_SPECS (assumption A-01) - "
            "leaving them unmapped would drop them from every priced metric."
        )

    spec_frame = pd.DataFrame(
        [
            {
                column: name,
                "Category": spec.category,
                "Department": spec.department,
                "Temperature_Regime": spec.temperature_regime,
                "Shelf_Life_Days": spec.shelf_life_days,
                "Near_Expiry_Days": spec.near_expiry_days,
                "Unit_Price_INR": spec.unit_price_inr,
                "Unit_Cost_INR": spec.unit_cost_inr,
                "Gross_Margin_Pct": spec.gross_margin_pct,
                "Is_Perishable": spec.is_perishable,
            }
            for name, spec in CATEGORY_SPECS.items()
        ]
    )

    result = result.merge(spec_frame, on=column, how="left", validate="many_to_one")

    log.record(
        rule_id="C-07",
        table=table,
        column=column,
        rule="Join category taxonomy, shelf life and price master",
        rows_in=len(result),
        rows_affected=len(result),
        assumption_id="A-01, A-02, A-04, A-05",
        note=(
            f"{len(CATEGORY_SPECS)} categories mapped to department, "
            "temperature regime, shelf life and price"
        ),
    )
    return result


def derive_intake_date(
    frame: pd.DataFrame, table: str, log: TransformationLog
) -> pd.DataFrame:
    """Derive goods-receipt date as expiry minus category shelf life.

    The source has no intake date, so inventory age would otherwise have no
    anchor. Deriving it from shelf life makes that one assumption (A-02) the
    single lever controlling the entire age family - age, days on hand and
    freshness all move together and can be challenged in one place.
    """
    result = frame.copy()
    result["Intake_Date"] = result["Expiry_Date_Parsed"] - pd.to_timedelta(
        result["Shelf_Life_Days"], unit="D"
    )

    log.record(
        rule_id="C-08",
        table=table,
        column="Intake_Date",
        rule="Derive Intake_Date = Expiry_Date - Shelf_Life_Days",
        rows_in=len(result),
        rows_affected=len(result),
        assumption_id="A-02b",
        note=(
            f"Range {result['Intake_Date'].min().date()} to "
            f"{result['Intake_Date'].max().date()}. Derived, not observed."
        ),
    )
    return result


def map_archetype(
    frame: pd.DataFrame,
    table: str,
    column: str,
    mapping: dict[str, str],
    output_column: str,
    assumption_id: str,
    log: TransformationLog,
) -> pd.DataFrame:
    """Translate a raw type value into its quick-commerce archetype."""
    result = frame.copy()
    values = result[column].astype("string")

    unmapped = sorted(set(values.dropna()) - set(mapping))
    if unmapped:
        raise ValueError(
            f"{table}.{column} contains unmapped types: {unmapped}. "
            f"Extend the mapping ({assumption_id})."
        )

    result[output_column] = values.map(mapping).astype("string")
    log.record(
        rule_id="C-09",
        table=table,
        column=column,
        rule=f"Map to {output_column}",
        rows_in=len(result),
        rows_affected=len(result),
        assumption_id=assumption_id,
        note=f"{len(mapping)} archetypes: {', '.join(sorted(set(mapping.values())))}",
    )
    return result


def map_provider_archetype(
    frame: pd.DataFrame, table: str, log: TransformationLog
) -> pd.DataFrame:
    """Map supplier ``Type`` to its sourcing model."""
    return map_archetype(
        frame, table, "Type", PROVIDER_TYPE_MAP, "Sourcing_Model", "A-06", log
    )


def map_receiver_archetype(
    frame: pd.DataFrame, table: str, log: TransformationLog
) -> pd.DataFrame:
    """Map demand-node ``Type`` to its demand archetype."""
    return map_archetype(
        frame, table, "Type", RECEIVER_TYPE_MAP, "Demand_Archetype", "A-06", log
    )


def add_status_flags(
    frame: pd.DataFrame, table: str, log: TransformationLog
) -> pd.DataFrame:
    """Expand order ``Status`` into explicit lifecycle booleans.

    Defining "fulfilled" once, here, means a later decision to reclassify
    ``Pending`` changes one constant rather than every downstream metric.
    """
    result = frame.copy()
    status = result["Status"].astype("string")

    result["Is_Fulfilled"] = status.isin(FULFILLED_STATUSES)
    result["Is_Lost"] = status.isin(LOST_STATUSES)
    result["Is_Open"] = ~(result["Is_Fulfilled"] | result["Is_Lost"])

    counts = {
        "fulfilled": int(result["Is_Fulfilled"].sum()),
        "lost": int(result["Is_Lost"].sum()),
        "open": int(result["Is_Open"].sum()),
    }
    log.record(
        rule_id="C-10",
        table=table,
        column="Status",
        rule="Derive Is_Fulfilled / Is_Lost / Is_Open",
        rows_in=len(result),
        rows_affected=len(result),
        assumption_id="A-06",
        note=(
            f"{counts['fulfilled']} fulfilled, {counts['lost']} lost, "
            f"{counts['open']} open"
        ),
    )
    return result
