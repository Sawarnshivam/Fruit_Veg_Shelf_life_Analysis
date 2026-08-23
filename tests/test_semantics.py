"""Tests for date parsing, referential integrity and the semantic findings.

The date-parsing tests are the most important in the suite. A silent
month/day transposition would shift orders by up to eleven months while leaving
every row count, null count and integrity check perfectly green - the failure
mode that a purely structural test suite cannot catch.
"""

from __future__ import annotations

import pandas as pd

from freshiq.ingestion.integrity import (
    check_denormalisation_drift,
    check_relationship,
    check_relationships,
)
from freshiq.ingestion.semantics import (
    CLAIM_TS_FORMATS,
    EXPIRY_FORMATS,
    parse_datetime_multi,
    run_semantic_profile,
    temporal_coverage,
)


class TestMultiFormatParsing:
    def test_parses_both_observed_shapes(self) -> None:
        series = pd.Series(["03-05-2025 05:26", "3/14/2025 15:17"])
        parsed, matched = parse_datetime_multi(series, CLAIM_TS_FORMATS)
        assert parsed.isna().sum() == 0
        assert list(matched) == ["%m-%d-%Y %H:%M", "%m/%d/%Y %H:%M"]

    def test_reports_unparseable_rather_than_guessing(self) -> None:
        series = pd.Series(["not a date", "03-05-2025 05:26"])
        parsed, _ = parse_datetime_multi(series, CLAIM_TS_FORMATS)
        assert parsed.isna().sum() == 1

    def test_month_first_interpretation(self) -> None:
        """03-05-2025 is 5 March, not 3 May."""
        parsed, _ = parse_datetime_multi(
            pd.Series(["03-05-2025 05:26"]), CLAIM_TS_FORMATS
        )
        assert parsed.iloc[0].month == 3
        assert parsed.iloc[0].day == 5


class TestRealDataParsing:
    def test_every_claim_timestamp_parses(self, raw_datasets) -> None:
        parsed, _ = parse_datetime_multi(
            raw_datasets.claims["Timestamp"], CLAIM_TS_FORMATS
        )
        assert parsed.isna().sum() == 0

    def test_every_expiry_date_parses(self, raw_datasets) -> None:
        parsed, _ = parse_datetime_multi(
            raw_datasets.food_listings["Expiry_Date"], EXPIRY_FORMATS
        )
        assert parsed.isna().sum() == 0

    def test_month_first_is_the_only_consistent_reading(self, raw_datasets) -> None:
        """Proves the assumption instead of trusting it.

        Component 1 never exceeds 12 while component 2 does, so component 1
        cannot be the day. Any day-first reading would be arithmetically
        impossible.
        """
        parts = raw_datasets.claims["Timestamp"].str.extract(
            r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})"
        )
        first = parts[0].astype(int)
        second = parts[1].astype(int)
        assert first.max() <= 12, "component 1 could be a day - reading is ambiguous"
        assert (second > 12).sum() > 0, "no evidence forcing month-first"

    def test_observation_window_is_21_days(self, raw_datasets) -> None:
        """Pins the SEM-01 limitation that constrains every time-series KPI."""
        coverage, _ = temporal_coverage(raw_datasets.food_listings, raw_datasets.claims)
        assert coverage["claims"]["span_days"] == 21
        assert coverage["claims"]["distinct_days"] == 21

    def test_format_mix_matches_documentation(self, raw_datasets) -> None:
        coverage, _ = temporal_coverage(raw_datasets.food_listings, raw_datasets.claims)
        assert coverage["claims"]["format_mix"] == {
            "%m-%d-%Y %H:%M": 567,
            "%m/%d/%Y %H:%M": 433,
        }


class TestReferentialIntegrity:
    def test_detects_orphans(self) -> None:
        child = pd.DataFrame({"fk": ["1", "2", "99"]})
        parent = pd.DataFrame({"pk": ["1", "2", "3"]})
        check = check_relationship(child, "c", "fk", parent, "p", "pk")
        assert check.orphan_count == 1
        assert not check.is_valid
        assert check.orphan_examples == ["99"]

    def test_distinguishes_childless_parents_from_orphans(self) -> None:
        """An unreferenced parent is a business signal, not an integrity defect."""
        child = pd.DataFrame({"fk": ["1", "1"]})
        parent = pd.DataFrame({"pk": ["1", "2", "3"]})
        check = check_relationship(child, "c", "fk", parent, "p", "pk")
        assert check.is_valid
        assert check.orphan_count == 0
        assert check.childless_parent_count == 2

    def test_classifies_cardinality(self) -> None:
        parent = pd.DataFrame({"pk": ["1", "2"]})
        one_to_one = check_relationship(
            pd.DataFrame({"fk": ["1", "2"]}), "c", "fk", parent, "p", "pk"
        )
        one_to_many = check_relationship(
            pd.DataFrame({"fk": ["1", "1", "2"]}), "c", "fk", parent, "p", "pk"
        )
        assert one_to_one.cardinality == "1:1"
        assert one_to_many.cardinality == "1:N"

    def test_real_model_has_no_orphans(self, raw_datasets) -> None:
        for check in check_relationships(raw_datasets):
            assert check.orphan_count == 0, f"{check.child_table}.{check.child_column}"

    def test_real_model_dead_record_counts(self, raw_datasets) -> None:
        """Pins the core business finding: a third of everything is inactive."""
        by_child = {
            (c.child_table, c.child_column): c
            for c in check_relationships(raw_datasets)
        }
        assert by_child[("food_listings", "Provider_ID")].childless_parent_count == 363
        assert by_child[("claims", "Food_ID")].childless_parent_count == 353
        assert by_child[("claims", "Receiver_ID")].childless_parent_count == 376


class TestDenormalisationDrift:
    def test_identical_copies_are_reported_redundant(self, raw_datasets) -> None:
        """This is the evidence that licenses dropping the column in the star."""
        result = check_denormalisation_drift(
            raw_datasets.food_listings,
            "Provider_ID",
            "Provider_Type",
            raw_datasets.providers,
            "Provider_ID",
            "Type",
        )
        assert result["mismatch_count"] == 0
        assert result["compared_rows"] == 1000
        assert result["is_redundant"]

    def test_location_equals_provider_city(self, raw_datasets) -> None:
        result = check_denormalisation_drift(
            raw_datasets.food_listings,
            "Provider_ID",
            "Location",
            raw_datasets.providers,
            "Provider_ID",
            "City",
        )
        assert result["mismatch_count"] == 0
        assert result["is_redundant"]

    def test_disagreement_is_not_reported_redundant(self) -> None:
        child = pd.DataFrame({"k": ["1", "2"], "attr": ["A", "B"]})
        parent = pd.DataFrame({"k": ["1", "2"], "attr": ["A", "Z"]})
        result = check_denormalisation_drift(child, "k", "attr", parent, "k", "attr")
        assert result["mismatch_count"] == 1
        assert not result["is_redundant"]


class TestSemanticFindings:
    def test_expected_findings_are_raised(self, raw_datasets) -> None:
        codes = {f["code"] for f in run_semantic_profile(raw_datasets)["findings"]}
        assert {
            "SEM-01",
            "SEM-02",
            "SEM-04",
            "SEM-05",
            "SEM-06",
            "SEM-07",
            "SEM-08",
            "SEM-09",
        } <= codes

    def test_post_expiry_orders_are_counted_not_dropped(self, raw_datasets) -> None:
        findings = run_semantic_profile(raw_datasets)["findings"]
        sem04 = next(f for f in findings if f["code"] == "SEM-04")
        assert sem04["metric"]["violation_count"] == 38
        assert sem04["metric"]["max_days_past_expiry"] == 5

    def test_unclaimed_listing_count(self, raw_datasets) -> None:
        findings = run_semantic_profile(raw_datasets)["findings"]
        sem05 = next(f for f in findings if f["code"] == "SEM-05")
        assert sem05["metric"]["unclaimed_listings"] == 353

    def test_severity_ordering_puts_critical_first(self, raw_datasets) -> None:
        findings = run_semantic_profile(raw_datasets)["findings"]
        assert findings[0]["severity"] == "CRITICAL"
