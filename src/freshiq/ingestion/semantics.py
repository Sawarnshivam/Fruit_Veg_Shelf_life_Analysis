"""Semantic (business-rule) profiling.

Structural profiling proves the data is *well-formed*. This module asks the
harder question: is it **fit for the analytical purpose**?

Three families of check live here:

``temporal_coverage``
    How much history exists, and which time-series techniques it can actually
    support. A 21-day window cannot carry a 30-day rolling average or any
    seasonality claim, and saying so up front is more valuable than silently
    producing a chart that is mostly nulls.

``business_rule_violations``
    Domain contradictions that are structurally legal but operationally
    impossible - an order placed against stock that had already expired.

``measurability_gaps``
    Measures the brief requires that the source simply does not contain. Naming
    these converts a hidden fabrication into a declared, reviewable assumption.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import pandas as pd

from freshiq.utils.date_utils import (
    CLAIM_TS_FORMATS,
    EXPIRY_FORMATS,
    parse_datetime_multi,
)
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Re-exported so that existing callers importing date handling from the
#: semantic layer keep working; the definitions live in ``utils.date_utils``.
__all__ = [
    "CLAIM_TS_FORMATS",
    "EXPIRY_FORMATS",
    "parse_datetime_multi",
    "temporal_coverage",
    "business_rule_violations",
    "measurability_gaps",
    "run_semantic_profile",
]


@dataclass
class Finding:
    """One semantic finding, severity-graded for triage."""

    code: str
    severity: str  # CRITICAL | HIGH | MEDIUM | INFO
    title: str
    detail: str
    metric: dict[str, Any]
    implication: str
    resolution: str

    def to_dict(self) -> dict[str, Any]:
        """Return the finding as a JSON-serialisable dictionary."""
        return asdict(self)


def temporal_coverage(
    listings: pd.DataFrame, claims: pd.DataFrame
) -> tuple[dict[str, Any], list[Finding]]:
    """Measure the observable time window and what analytics it can support."""
    expiry, expiry_fmt = parse_datetime_multi(listings["Expiry_Date"], EXPIRY_FORMATS)
    claim_ts, claim_fmt = parse_datetime_multi(claims["Timestamp"], CLAIM_TS_FORMATS)

    claim_days = claim_ts.dt.normalize()
    claim_span = int((claim_days.max() - claim_days.min()).days) + 1
    expiry_span = int((expiry.max() - expiry.min()).days) + 1

    coverage = {
        "claims": {
            "min": claim_ts.min(),
            "max": claim_ts.max(),
            "span_days": claim_span,
            "distinct_days": int(claim_days.nunique()),
            "unparsed": int(claim_ts.isna().sum()),
            "format_mix": {str(k): int(v) for k, v in claim_fmt.value_counts().items()},
        },
        "expiry": {
            "min": expiry.min(),
            "max": expiry.max(),
            "span_days": expiry_span,
            "distinct_days": int(expiry.dt.normalize().nunique()),
            "unparsed": int(expiry.isna().sum()),
            "format_mix": {
                str(k): int(v) for k, v in expiry_fmt.value_counts().items()
            },
        },
    }

    findings: list[Finding] = []

    if claim_span < 60:
        findings.append(
            Finding(
                code="SEM-01",
                severity="CRITICAL",
                title="Observation window too short for the requested time-series metrics",
                detail=(
                    f"Order activity spans only {claim_span} calendar days "
                    f"({claim_days.min().date()} to {claim_days.max().date()}), "
                    f"across {coverage['claims']['distinct_days']} distinct days. "
                    "Expiry dates span "
                    f"{expiry_span} days "
                    f"({expiry.min().date()} to {expiry.max().date()})."
                ),
                metric={
                    "claim_span_days": claim_span,
                    "expiry_span_days": expiry_span,
                },
                implication=(
                    "A 30-day rolling demand metric would be undefined for most of "
                    "the series, and month-over-month, year-over-year and "
                    "seasonality indicators are not computable at all. Publishing "
                    "them anyway would present noise as trend."
                ),
                resolution=(
                    "Scope time-series KPIs to what the window supports: daily and "
                    "3/7-day rolling demand only. Build the 14/30-day windows into "
                    "the code path so they populate when more history arrives, but "
                    "surface them as 'insufficient history' rather than as zero. "
                    "Seasonality is reported as a documented limitation, not a chart."
                ),
            )
        )

    if coverage["claims"]["format_mix"] and len(coverage["claims"]["format_mix"]) > 1:
        findings.append(
            Finding(
                code="SEM-02",
                severity="HIGH",
                title="Order timestamps arrive in mixed date formats",
                detail=(
                    "claims.Timestamp mixes "
                    + ", ".join(
                        f"{fmt} ({n} rows)"
                        for fmt, n in coverage["claims"]["format_mix"].items()
                    )
                    + "."
                ),
                metric=coverage["claims"]["format_mix"],
                implication=(
                    "Any loader that relies on type inference will parse part of "
                    "the column as month-first and part as day-first, silently "
                    "relocating orders by up to eleven months."
                ),
                resolution=(
                    "Parse against an explicit ordered format list and assert a "
                    "zero unparsed count. Both observed formats are month-first, "
                    "confirmed by the presence of values with a day component "
                    "above 12 in the second position."
                ),
            )
        )

    if coverage["claims"]["unparsed"] or coverage["expiry"]["unparsed"]:
        findings.append(
            Finding(
                code="SEM-03",
                severity="CRITICAL",
                title="Unparseable date values remain after explicit parsing",
                detail=(
                    f"{coverage['claims']['unparsed']} claim timestamps and "
                    f"{coverage['expiry']['unparsed']} expiry dates did not match "
                    "any declared format."
                ),
                metric={
                    "claims_unparsed": coverage["claims"]["unparsed"],
                    "expiry_unparsed": coverage["expiry"]["unparsed"],
                },
                implication="Rows would be dropped or defaulted, biasing every date-based KPI.",
                resolution="Extend the format list until the unparsed count is zero.",
            )
        )

    return coverage, findings


def business_rule_violations(
    listings: pd.DataFrame, claims: pd.DataFrame
) -> list[Finding]:
    """Detect operationally impossible combinations across the fact tables."""
    expiry, _ = parse_datetime_multi(listings["Expiry_Date"], EXPIRY_FORMATS)
    claim_ts, _ = parse_datetime_multi(claims["Timestamp"], CLAIM_TS_FORMATS)

    listings_dated = listings.assign(_expiry=expiry)
    claims_dated = claims.assign(_ts=claim_ts)

    joined = claims_dated.merge(
        listings_dated[["Food_ID", "_expiry", "Quantity", "Food_Name"]],
        on="Food_ID",
        how="left",
    )
    days_to_expiry = (joined["_expiry"] - joined["_ts"].dt.normalize()).dt.days

    findings: list[Finding] = []

    expired_mask = days_to_expiry < 0
    expired_n = int(expired_mask.sum())
    if expired_n:
        by_status = joined.loc[expired_mask, "Status"].value_counts().to_dict()
        findings.append(
            Finding(
                code="SEM-04",
                severity="HIGH",
                title="Orders raised against stock that had already expired",
                detail=(
                    f"{expired_n} of {len(joined)} orders "
                    f"({100 * expired_n / len(joined):.1f}%) carry a timestamp after "
                    "the expiry date of the batch they reference, by up to "
                    f"{int(-days_to_expiry.min())} days. Status split: {by_status}."
                ),
                metric={
                    "violation_count": expired_n,
                    "violation_pct": round(100 * expired_n / len(joined), 2),
                    "max_days_past_expiry": int(-days_to_expiry.min()),
                    "by_status": by_status,
                },
                implication=(
                    "Either expired stock is reaching customers - a food-safety and "
                    "quality-cost exposure - or the two date columns are recorded "
                    "against different clocks. Both readings change the waste and "
                    "quality KPIs materially, so the ambiguity cannot be ignored."
                ),
                resolution=(
                    "Retain the rows, flag them with an explicit "
                    "`Is_Post_Expiry_Order` indicator, and exclude them from "
                    "freshness-at-fulfilment averages while reporting them as a "
                    "named quality-leakage KPI. Never silently drop them: the count "
                    "is itself the business finding."
                ),
            )
        )

    unclaimed = ~listings["Food_ID"].isin(claims["Food_ID"])
    unclaimed_n = int(unclaimed.sum())
    if unclaimed_n:
        wasted_units = pd.to_numeric(
            listings.loc[unclaimed, "Quantity"], errors="coerce"
        ).sum()
        findings.append(
            Finding(
                code="SEM-05",
                severity="INFO",
                title="A third of inventory batches attract no order at all",
                detail=(
                    f"{unclaimed_n} of {len(listings)} listings "
                    f"({100 * unclaimed_n / len(listings):.1f}%) are never "
                    f"referenced by any claim, representing {int(wasted_units):,} "
                    "units of unsold stock."
                ),
                metric={
                    "unclaimed_listings": unclaimed_n,
                    "unclaimed_pct": round(100 * unclaimed_n / len(listings), 2),
                    "unclaimed_units": int(wasted_units),
                },
                implication=(
                    "This is not a data defect - it is the core business problem "
                    "the platform exists to measure. It becomes the denominator of "
                    "the waste rate and the primary driver of Estimated Waste Cost."
                ),
                resolution=(
                    "Model as dead stock rather than as missing data. Every one of "
                    "these rows is a real observation of demand failure."
                ),
            )
        )

    return findings


def measurability_gaps(listings: pd.DataFrame, claims: pd.DataFrame) -> list[Finding]:
    """Name the measures the brief needs that the source cannot supply."""
    return [
        Finding(
            code="SEM-06",
            severity="CRITICAL",
            title="Orders carry no quantity - fulfilled volume is not directly observable",
            detail=(
                "claims_data.csv records that an order happened "
                f"({len(claims)} rows) but not how much was ordered. "
                "food_listings_data.csv holds Quantity at the batch level only."
            ),
            metric={
                "claims_columns": list(claims.columns),
                "has_claim_quantity": False,
            },
            implication=(
                "Fill Rate, Inventory Turnover, Inventory Remaining, Revenue and "
                "Waste Cost all require a fulfilled quantity. Without an explicit "
                "allocation rule, every one of those KPIs is undefined."
            ),
            resolution=(
                "Adopt a declared allocation rule: batch Quantity is divided evenly "
                "across the claims raised against that batch, with completed claims "
                "consuming stock and cancelled claims releasing it. The rule is "
                "implemented in one place, versioned as assumption A-16, and shown "
                "on the dashboard so no consumer mistakes it for a measured value."
            ),
        ),
        Finding(
            code="SEM-07",
            severity="CRITICAL",
            title="No price, cost or margin data exists in the source",
            detail=(
                "None of the four tables carries a monetary column, yet the brief "
                "requires Estimated Revenue, Estimated Waste Cost and Estimated "
                "Lost Revenue."
            ),
            metric={"monetary_columns_found": 0},
            implication=(
                "Every financial KPI is a modelled figure, not a measured one. "
                "Presenting modelled rupees as actuals would be the single most "
                "damaging error this project could make."
            ),
            resolution=(
                "Maintain an explicit, externally-visible price master keyed on "
                "category (freshiq.config.settings.CATEGORY_SPECS, assumptions "
                "A-04/A-05). Prefix every derived monetary field with 'Estimated' "
                "and repeat the caveat in the dashboard footer."
            ),
        ),
        Finding(
            code="SEM-08",
            severity="HIGH",
            title="No intake date - inventory age and days-on-hand are not directly observable",
            detail=(
                "food_listings_data.csv records Expiry_Date but no goods-receipt or "
                "listing date, so the age of a batch cannot be measured."
            ),
            metric={"has_intake_date": False},
            implication=(
                "Inventory Age, Days on Hand and Freshness Score have no anchor."
            ),
            resolution=(
                "Derive intake as Expiry_Date minus the category shelf life "
                "(assumption A-02), which makes shelf life the single lever "
                "controlling the whole age family and keeps it reviewable."
            ),
        ),
        Finding(
            code="SEM-09",
            severity="HIGH",
            title="Geography does not reconcile between supply and demand",
            detail=(
                "Provider city and listing location agree on every row, but "
                "receiver cities overlap provider cities on only a small fraction "
                "of records, and cities are near-unique across the master data."
            ),
            metric={"note": "quantified in the relationship section"},
            implication=(
                "Orders appear to be fulfilled across cities, which is impossible "
                "in a ten-minute delivery model, and city is too granular to group "
                "on (roughly one city per supplier)."
            ),
            resolution=(
                "Treat the supply side as the geographic source of truth and derive "
                "a Dark Store / Zone / Region hierarchy from provider city via a "
                "deterministic hash-based assignment (assumption A-17). Receiver "
                "city is retained as a descriptive attribute only and is never used "
                "as a fulfilment location."
            ),
        ),
    ]


def run_semantic_profile(datasets: Any) -> dict[str, Any]:
    """Execute the full semantic profile and return a serialisable payload."""
    coverage, temporal_findings = temporal_coverage(
        datasets.food_listings, datasets.claims
    )
    findings = (
        temporal_findings
        + business_rule_violations(datasets.food_listings, datasets.claims)
        + measurability_gaps(datasets.food_listings, datasets.claims)
    )

    order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "INFO": 3}
    findings.sort(key=lambda f: order.get(f.severity, 9))

    for finding in findings:
        logger.info("[%s] %s - %s", finding.severity, finding.code, finding.title)

    return {
        "temporal_coverage": coverage,
        "findings": [f.to_dict() for f in findings],
        "severity_counts": {
            sev: sum(1 for f in findings if f.severity == sev)
            for sev in ("CRITICAL", "HIGH", "MEDIUM", "INFO")
        },
    }
