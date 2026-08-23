"""Removal of denormalised columns that duplicate a dimension.

``food_listings`` carries ``Provider_Type`` and ``Location``, both of which
Phase 1 measured as identical to the provider dimension on 1,000 of 1,000 rows.
That evidence is what licenses dropping them.

The check is re-run **at execution time** rather than trusting the Phase 1
result. A future extract could introduce drift, and dropping a column that has
started to disagree would destroy the only evidence that anything was wrong.
"""

from __future__ import annotations

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.ingestion.integrity import check_denormalisation_drift
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def drop_if_redundant(
    child: pd.DataFrame,
    child_table: str,
    child_key: str,
    child_attr: str,
    parent: pd.DataFrame,
    parent_key: str,
    parent_attr: str,
    log: TransformationLog,
) -> pd.DataFrame:
    """Drop a denormalised column, but only if it still agrees with its parent.

    Raises
    ------
    ValueError
        If the copies disagree. A mismatch means the source of truth is
        genuinely ambiguous and must be resolved by a human, not by a default.

    """
    result = child.copy()
    drift = check_denormalisation_drift(
        child, child_key, child_attr, parent, parent_key, parent_attr
    )

    if not drift["is_redundant"]:
        raise ValueError(
            f"{child_table}.{child_attr} disagrees with {parent_attr} on "
            f"{drift['mismatch_count']} of {drift['compared_rows']} rows "
            f"({drift['mismatch_pct']:.2f}%). Phase 1 measured zero mismatches, "
            "so the source has changed. Decide which copy is authoritative "
            "before dropping either."
        )

    result = result.drop(columns=[child_attr])
    log.record(
        rule_id="C-06",
        table=child_table,
        column=child_attr,
        rule=f"Drop denormalised copy of {parent_attr}",
        rows_in=len(result),
        rows_affected=len(result),
        note=(
            f"Re-verified at runtime: 0 mismatches over "
            f"{drift['compared_rows']} rows. Sourced via join instead."
        ),
    )
    return result
