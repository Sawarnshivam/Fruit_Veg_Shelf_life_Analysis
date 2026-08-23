"""Cleaning pipeline orchestrator.

Applies every cleaning rule in dependency order and returns analytics-ready
tables plus the audit log that explains exactly how they were produced.

Order matters in three places:

1. Dates are parsed before any rule that compares them.
2. ``food_listings`` is enriched with its category specification before intake
   date is derived, because the derivation needs ``Shelf_Life_Days``.
3. Redundant columns are dropped only after the provider dimension is available
   to verify against.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pandas as pd

from freshiq.cleaning import (
    coercion,
    dates,
    enrichment,
    geography,
    phone,
    redundancy,
    validation,
)
from freshiq.cleaning import text as text_rules
from freshiq.cleaning.audit import TransformationLog
from freshiq.config.paths import PATHS, Paths
from freshiq.ingestion.loader import RawDatasets, load_raw_datasets
from freshiq.utils.date_utils import CLAIM_TS_FORMATS, EXPIRY_FORMATS
from freshiq.utils.io_utils import write_csv
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class CleanedDatasets:
    """Typed container for the cleaned, enriched tables."""

    providers: pd.DataFrame
    receivers: pd.DataFrame
    food_listings: pd.DataFrame
    claims: pd.DataFrame
    log: TransformationLog

    def items(self) -> Iterator[tuple[str, pd.DataFrame]]:
        """Iterate ``(logical_name, frame)``."""
        yield "providers", self.providers
        yield "receivers", self.receivers
        yield "food_listings", self.food_listings
        yield "claims", self.claims

    @property
    def row_counts(self) -> dict[str, int]:
        """Row count per cleaned table."""
        return {name: len(frame) for name, frame in self.items()}


def clean_providers(frame: pd.DataFrame, log: TransformationLog) -> pd.DataFrame:
    """Clean and enrich the supplier dimension."""
    result = coercion.to_integer(frame, "providers", ["Provider_ID"], log)
    result = text_rules.trim_whitespace(
        result, "providers", ["Name", "Type", "City", "Contact"], log
    )
    result = text_rules.collapse_newlines(result, "providers", "Address", log)
    result = phone.normalise_phone_column(result, "providers", "Contact", log)
    result = enrichment.map_provider_archetype(result, "providers", log)
    result = geography.add_geography_hierarchy(result, "providers", "City", log)
    result = coercion.to_category(result, "providers", ["Type", "Sourcing_Model"], log)
    return result


def clean_receivers(frame: pd.DataFrame, log: TransformationLog) -> pd.DataFrame:
    """Clean and enrich the demand-node dimension."""
    result = coercion.to_integer(frame, "receivers", ["Receiver_ID"], log)
    result = text_rules.trim_whitespace(
        result, "receivers", ["Name", "Type", "City", "Contact"], log
    )
    result = phone.normalise_phone_column(result, "receivers", "Contact", log)
    result = enrichment.map_receiver_archetype(result, "receivers", log)

    # Demand-node city is descriptive only - it is deliberately NOT run through
    # the geography hierarchy, because using it as a fulfilment location would
    # imply the cross-city delivery that assumption A-17 rules out.
    result = result.rename(columns={"City": "Stated_City"})
    log.record(
        rule_id="C-12",
        table="receivers",
        column="City",
        rule="Rename City to Stated_City",
        rows_in=len(result),
        rows_affected=len(result),
        assumption_id="A-17",
        note=(
            "Renamed to signal it is descriptive only. Supply-side geography "
            "is authoritative; this column is never a fulfilment location."
        ),
    )
    result = coercion.to_category(
        result, "receivers", ["Type", "Demand_Archetype"], log
    )
    return result


def clean_food_listings(
    frame: pd.DataFrame, providers: pd.DataFrame, log: TransformationLog
) -> pd.DataFrame:
    """Clean and enrich the inventory-batch fact table."""
    result = coercion.to_integer(
        frame, "food_listings", ["Food_ID", "Quantity", "Provider_ID"], log
    )
    result = text_rules.trim_whitespace(
        result,
        "food_listings",
        ["Food_Name", "Provider_Type", "Location", "Food_Type", "Meal_Type"],
        log,
    )
    result = dates.parse_date_column(
        result,
        "food_listings",
        "Expiry_Date",
        EXPIRY_FORMATS,
        log,
        output_column="Expiry_Date_Parsed",
    )
    # Free the ``Expiry_Date`` name for the derived calendar date, keeping the
    # raw string for traceability back to the source file.
    result = result.rename(columns={"Expiry_Date": "Expiry_Date_Raw"})
    log.record(
        rule_id="C-02",
        table="food_listings",
        column="Expiry_Date",
        rule="Rename raw string column to Expiry_Date_Raw",
        rows_in=len(result),
        rows_affected=len(result),
        note=(
            "Raw text retained for traceability; Expiry_Date is now the typed "
            "calendar date derived from it."
        ),
    )
    result = dates.add_date_parts(
        result, "food_listings", "Expiry_Date_Parsed", log, prefix="Expiry"
    )

    # Both denormalised copies are re-verified against the provider dimension
    # before removal; disagreement raises rather than silently dropping.
    result = redundancy.drop_if_redundant(
        result,
        "food_listings",
        "Provider_ID",
        "Provider_Type",
        providers,
        "Provider_ID",
        "Type",
        log,
    )
    result = redundancy.drop_if_redundant(
        result,
        "food_listings",
        "Provider_ID",
        "Location",
        providers,
        "Provider_ID",
        "City",
        log,
    )

    result = enrichment.attach_category_attributes(
        result, "food_listings", "Food_Name", log
    )
    result = enrichment.derive_intake_date(result, "food_listings", log)
    result = coercion.to_category(
        result,
        "food_listings",
        [
            "Food_Name",
            "Category",
            "Department",
            "Temperature_Regime",
            "Food_Type",
            "Meal_Type",
        ],
        log,
    )
    return result


def clean_claims(frame: pd.DataFrame, log: TransformationLog) -> pd.DataFrame:
    """Clean and enrich the order-line fact table."""
    result = coercion.to_integer(
        frame, "claims", ["Claim_ID", "Food_ID", "Receiver_ID"], log
    )
    result = text_rules.trim_whitespace(result, "claims", ["Status"], log)
    result = dates.parse_date_column(
        result,
        "claims",
        "Timestamp",
        CLAIM_TS_FORMATS,
        log,
        output_column="Order_Timestamp",
    )
    result = dates.add_date_parts(
        result, "claims", "Order_Timestamp", log, prefix="Order"
    )
    result = enrichment.add_status_flags(result, "claims", log)
    result = coercion.to_category(result, "claims", ["Status"], log)
    return result


def run_cleaning_pipeline(
    datasets: RawDatasets | None = None, paths: Paths = PATHS
) -> CleanedDatasets:
    """Execute the full cleaning pipeline.

    Returns
    -------
    CleanedDatasets
        The four cleaned tables and the audit log describing every rule applied.

    """
    raw = datasets if datasets is not None else load_raw_datasets(paths)
    expected_rows = raw.row_counts
    log = TransformationLog()

    logger.info("Cleaning providers")
    providers = clean_providers(raw.providers, log)

    logger.info("Cleaning receivers")
    receivers = clean_receivers(raw.receivers, log)

    logger.info("Cleaning food_listings")
    food_listings = clean_food_listings(raw.food_listings, providers, log)

    logger.info("Cleaning claims")
    claims = clean_claims(raw.claims, log)

    logger.info("Applying cross-table business rules")
    claims = validation.flag_post_expiry_orders(claims, food_listings, log)
    food_listings = validation.flag_dead_stock(food_listings, claims, log)
    providers = validation.flag_inactive_masters(
        providers,
        "providers",
        "Provider_ID",
        set(food_listings["Provider_ID"].dropna()),
        "Is_Inactive_Supplier",
        log,
    )
    receivers = validation.flag_inactive_masters(
        receivers,
        "receivers",
        "Receiver_ID",
        set(claims["Receiver_ID"].dropna()),
        "Is_Dormant_Customer",
        log,
    )

    cleaned = CleanedDatasets(
        providers=providers,
        receivers=receivers,
        food_listings=food_listings,
        claims=claims,
        log=log,
    )

    # Post-conditions: cleaning flags and enriches, it never filters.
    validation.assert_row_counts(dict(cleaned.items()), expected_rows)
    log.assert_no_rows_lost()

    logger.info(
        "Cleaning complete: %d rules applied, %d no-op rules, row counts %s",
        log.rules_applied,
        len(log.no_op_rules),
        cleaned.row_counts,
    )
    return cleaned


def write_cleaned_datasets(cleaned: CleanedDatasets, paths: Paths = PATHS) -> None:
    """Persist the cleaned tables and the audit log."""
    for name, frame in cleaned.items():
        write_csv(frame, paths.interim / f"{name}_clean.csv")
    write_csv(
        cleaned.log.to_frame(),
        paths.reports / "cleaning" / "transformation_audit.csv",
    )
