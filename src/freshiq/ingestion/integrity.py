"""Cross-dataset relationship and referential-integrity checks.

Column profiling looks at one table at a time; this module looks *between*
tables. It answers three separate questions that are often conflated:

1. **Validity** - do all foreign keys resolve to a parent row? (Orphans.)
2. **Coverage** - do all parent rows have at least one child? (Dead records.)
3. **Consistency** - where an attribute is duplicated across tables, does it
   agree? (Denormalisation drift.)

Question 2 is not a data defect - it is a *business* signal. A listing with no
claims is unsold stock; a provider with no listings is an inactive supplier.
Reporting them here means the analytics layer inherits the finding for free.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass
class RelationshipCheck:
    """Outcome of a single parent/child key relationship test."""

    child_table: str
    child_column: str
    parent_table: str
    parent_column: str

    child_row_count: int
    parent_row_count: int

    orphan_count: int  # child keys with no parent  -> integrity defect
    orphan_pct: float
    orphan_examples: list[str]

    childless_parent_count: int  # parent keys never referenced -> business signal
    childless_parent_pct: float

    distinct_child_keys: int
    is_valid: bool
    cardinality: str
    interpretation: str

    def to_dict(self) -> dict[str, Any]:
        """Return the check result as a JSON-serialisable dictionary."""
        return asdict(self)


def _cardinality(child: pd.Series, parent: pd.Series) -> str:
    """Classify the relationship as 1:1 or 1:N from the child side."""
    if child.empty:
        return "undetermined"
    max_children = child.value_counts().max()
    return "1:1" if max_children == 1 else "1:N"


def check_relationship(
    child_frame: pd.DataFrame,
    child_table: str,
    child_column: str,
    parent_frame: pd.DataFrame,
    parent_table: str,
    parent_column: str,
    business_meaning: str = "",
) -> RelationshipCheck:
    """Test one foreign-key relationship between two raw tables."""
    child = child_frame[child_column].astype("string").str.strip()
    parent = parent_frame[parent_column].astype("string").str.strip()

    child_present = child[child != ""]
    parent_set = set(parent[parent != ""])

    orphan_mask = ~child_present.isin(parent_set)
    orphan_count = int(orphan_mask.sum())
    orphan_examples = [str(v) for v in child_present[orphan_mask].unique()[:5]]

    referenced = set(child_present)
    childless = parent[parent != ""][~parent[parent != ""].isin(referenced)]
    childless_count = int(childless.size)

    check = RelationshipCheck(
        child_table=child_table,
        child_column=child_column,
        parent_table=parent_table,
        parent_column=parent_column,
        child_row_count=int(len(child_frame)),
        parent_row_count=int(len(parent_frame)),
        orphan_count=orphan_count,
        orphan_pct=round(100.0 * orphan_count / max(len(child_present), 1), 4),
        orphan_examples=orphan_examples,
        childless_parent_count=childless_count,
        childless_parent_pct=round(
            100.0 * childless_count / max(len(parent_frame), 1), 4
        ),
        distinct_child_keys=int(child_present.nunique()),
        is_valid=(orphan_count == 0),
        cardinality=_cardinality(child_present, parent),
        interpretation=business_meaning,
    )

    logger.info(
        "%s.%s -> %s.%s | orphans=%d | unreferenced parents=%d | %s",
        child_table,
        child_column,
        parent_table,
        parent_column,
        orphan_count,
        childless_count,
        check.cardinality,
    )
    return check


def check_relationships(datasets: Any) -> list[RelationshipCheck]:
    """Run the full referential-integrity suite over the raw model.

    Parameters
    ----------
    datasets:
        A :class:`freshiq.ingestion.loader.RawDatasets` instance.

    """
    return [
        check_relationship(
            datasets.food_listings,
            "food_listings",
            "Provider_ID",
            datasets.providers,
            "providers",
            "Provider_ID",
            "Which supplier put this stock into the network. A provider with no "
            "listings is an onboarded-but-inactive supplier.",
        ),
        check_relationship(
            datasets.claims,
            "claims",
            "Food_ID",
            datasets.food_listings,
            "food_listings",
            "Food_ID",
            "Which inventory batch an order was raised against. A listing with "
            "no claims is unsold stock heading for waste.",
        ),
        check_relationship(
            datasets.claims,
            "claims",
            "Receiver_ID",
            datasets.receivers,
            "receivers",
            "Receiver_ID",
            "Which demand node raised the order. A receiver with no claims is a "
            "dormant customer or dark store.",
        ),
    ]


def check_denormalisation_drift(
    child_frame: pd.DataFrame,
    child_key: str,
    child_attr: str,
    parent_frame: pd.DataFrame,
    parent_key: str,
    parent_attr: str,
) -> dict[str, Any]:
    """Test whether a duplicated attribute agrees across two tables.

    A zero mismatch rate means the child copy is redundant and can be dropped
    in favour of a join - which is exactly the decision the star schema needs.
    """
    merged = child_frame[[child_key, child_attr]].merge(
        parent_frame[[parent_key, parent_attr]].rename(
            columns={parent_key: child_key, parent_attr: "_parent_value"}
        ),
        on=child_key,
        how="left",
    )
    comparable = merged.dropna(subset=["_parent_value"])
    mismatches = int((comparable[child_attr] != comparable["_parent_value"]).sum())

    result = {
        "child": f"{child_attr}",
        "parent": f"{parent_attr}",
        "compared_rows": int(len(comparable)),
        "mismatch_count": mismatches,
        "mismatch_pct": round(100.0 * mismatches / max(len(comparable), 1), 4),
        "is_redundant": mismatches == 0,
        "recommendation": (
            "Redundant copy - drop from the fact table and source from the "
            "dimension via the surrogate key."
            if mismatches == 0
            else "Values disagree - the source of truth must be decided before "
            "either copy is used."
        ),
    }
    logger.info(
        "Drift check %s vs %s: %d mismatches (%.2f%%)",
        child_attr,
        parent_attr,
        mismatches,
        result["mismatch_pct"],
    )
    return result
