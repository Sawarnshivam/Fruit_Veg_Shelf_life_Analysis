"""Unit tests for the profiling heuristics.

The profiler's value depends entirely on its findings being trustworthy. A
heuristic that cries wolf on every free-text column trains reviewers to ignore
it, so the false-positive cases below are tested as carefully as the true
positives.
"""

from __future__ import annotations

import pandas as pd
import pytest

from freshiq.ingestion.profiler import (
    _format_signature,
    _is_key_named,
    _looks_numeric,
    _looks_temporal,
    profile_column,
    profile_dataset,
)


class TestFormatSignature:
    """Digits mask to '#', letters to '@', punctuation is preserved."""

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("03-05-2025 05:26", "##-##-#### ##:##"),
            ("3/14/2025 15:17", "#/##/#### ##:##"),
            ("(955)922-5295", "(###)###-####"),
            ("761.042.1570", "###.###.####"),
            ("691-023-0094x856", "###-###-####@###"),
            ("Completed", "@@@@@@@@@"),
        ],
    )
    def test_masks_correctly(self, value: str, expected: str) -> None:
        assert _format_signature(value) == expected

    def test_distinguishes_field_widths(self) -> None:
        """M/D/YYYY and MM/DD/YYYY must not collapse to the same signature."""
        assert _format_signature("3/5/2025") != _format_signature("03/05/2025")


class TestTypeInference:
    def test_integers_are_numeric(self) -> None:
        assert _looks_numeric(pd.Series(["1", "42", "1000"]))

    def test_words_are_not_numeric(self) -> None:
        assert not _looks_numeric(pd.Series(["Completed", "Pending"]))

    @pytest.mark.parametrize(
        "value",
        ["3/17/2025", "03-05-2025 05:26", "2025-03-17", "17.03.2025"],
    )
    def test_date_shapes_are_temporal(self, value: str) -> None:
        assert _looks_temporal(pd.Series([value] * 5))

    def test_bare_integers_are_not_temporal(self) -> None:
        """Guards the classic bug: to_datetime happily coerces IDs to dates."""
        assert not _looks_temporal(pd.Series(["1", "2", "999"]))


class TestKeyNaming:
    @pytest.mark.parametrize(
        "name", ["Food_ID", "Claim_ID", "Provider_ID", "item_code"]
    )
    def test_key_names_detected(self, name: str) -> None:
        assert _is_key_named(name)

    @pytest.mark.parametrize("name", ["Address", "Contact", "City", "Name"])
    def test_attribute_names_rejected(self, name: str) -> None:
        assert not _is_key_named(name)


class TestSignatureFalsePositives:
    """Signature inconsistency must only fire where encoding is really at issue."""

    def test_alphabetic_categorical_not_flagged(self) -> None:
        """'Completed' and 'Pending' differ in length, not in encoding."""
        series = pd.Series(["Completed", "Pending", "Cancelled"] * 20)
        profile = profile_column(series, "Status")
        assert not profile.signature_check_applies

    def test_variable_width_integers_not_flagged(self) -> None:
        """'1' and '1000' differ in width, which is not a defect."""
        series = pd.Series([str(i) for i in range(1, 200)])
        profile = profile_column(series, "Claim_ID")
        assert not profile.signature_check_applies

    def test_real_address_column_not_flagged(self, raw_datasets) -> None:
        """The definitive case: the actual free-text column in the source."""
        profile = profile_column(raw_datasets.providers["Address"], "Address")
        assert profile.format_signature_count > 100  # genuinely unconstrained
        assert not profile.signature_check_applies

    def test_real_contact_column_is_flagged(self, raw_datasets) -> None:
        """The actual phone column: 25 shapes over 1,000 values - a real defect."""
        profile = profile_column(raw_datasets.providers["Contact"], "Contact")
        assert profile.signature_check_applies
        assert profile.format_signature_count == 25

    def test_real_timestamp_column_is_flagged(self, raw_datasets) -> None:
        """The parsing hazard that would silently corrupt every date-based KPI."""
        profile = profile_column(raw_datasets.claims["Timestamp"], "Timestamp")
        assert profile.inferred_type == "temporal"
        assert profile.signature_check_applies

    def test_real_expiry_column_not_flagged(self, raw_datasets) -> None:
        """Single consistent format - must not raise a false alarm."""
        profile = profile_column(
            raw_datasets.food_listings["Expiry_Date"], "Expiry_Date"
        )
        assert profile.inferred_type == "temporal"
        assert profile.format_signature_count == 1
        assert not any("format signature" in o for o in profile.observations)

    def test_templated_phone_numbers_are_flagged(self) -> None:
        """Many values drawn from few shapes - a real encoding inconsistency."""
        series = pd.Series(
            [f"(555)922-{i:04d}" for i in range(100)]
            + [f"555.922.{i:04d}" for i in range(100)]
        )
        profile = profile_column(series, "Contact")
        assert profile.signature_check_applies
        assert profile.format_signature_count == 2
        assert any("format signature" in o for o in profile.observations)


class TestColumnProfile:
    def test_detects_candidate_key(self) -> None:
        profile = profile_column(pd.Series(["1", "2", "3"]), "Food_ID")
        assert profile.is_candidate_key
        assert any("suitable primary key" in o for o in profile.observations)

    def test_unique_attribute_is_not_recommended_as_key(self) -> None:
        """Unique-by-accident columns must not be advertised as primary keys."""
        profile = profile_column(pd.Series(["a St", "b Rd", "c Ave"]), "Address")
        assert profile.is_candidate_key  # syntactically unique
        assert any("Do not key on it" in o for o in profile.observations)

    def test_counts_blanks_and_sentinels(self) -> None:
        profile = profile_column(pd.Series(["x", "", "  ", "N/A", "y"]), "Col")
        assert profile.blank_count == 2
        assert profile.completeness_pct < 100.0

    def test_detects_constant_column(self) -> None:
        profile = profile_column(pd.Series(["X"] * 50), "Flag")
        assert profile.is_constant
        assert any("no analytical signal" in o for o in profile.observations)

    def test_numeric_statistics_and_outliers(self) -> None:
        profile = profile_column(
            pd.Series([str(i) for i in range(1, 101)] + ["9999"]), "Qty"
        )
        assert profile.numeric_min == 1.0
        assert profile.numeric_max == 9999.0
        assert profile.outlier_count_iqr == 1


class TestDatasetProfile:
    def test_counts_duplicate_rows(self) -> None:
        frame = pd.DataFrame({"a": ["1", "1", "2"], "b": ["x", "x", "y"]})
        assert profile_dataset(frame, "t").duplicate_row_count == 1


class TestAgainstRealSource:
    """Regression tests pinning the measured characteristics of the real data.

    If a future data refresh changes any of these, the pipeline's documented
    findings are stale and these tests are the alarm.
    """

    def test_all_tables_have_expected_shape(self, raw_datasets) -> None:
        assert raw_datasets.row_counts == {
            "providers": 1000,
            "receivers": 1000,
            "food_listings": 1000,
            "claims": 1000,
        }

    def test_source_has_no_missing_values(self, raw_datasets) -> None:
        for name, frame in raw_datasets.items():
            profile = profile_dataset(frame, name)
            for column in profile.columns:
                assert column.completeness_pct == 100.0, f"{name}.{column.column}"

    def test_source_has_no_duplicate_rows(self, raw_datasets) -> None:
        for name, frame in raw_datasets.items():
            assert profile_dataset(frame, name).duplicate_row_count == 0, name

    def test_every_table_has_a_usable_primary_key(self, raw_datasets) -> None:
        expected = {
            "providers": "Provider_ID",
            "receivers": "Receiver_ID",
            "food_listings": "Food_ID",
            "claims": "Claim_ID",
        }
        for name, frame in raw_datasets.items():
            assert expected[name] in profile_dataset(frame, name).candidate_keys
