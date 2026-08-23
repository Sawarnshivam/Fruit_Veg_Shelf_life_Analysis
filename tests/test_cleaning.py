"""Tests for the cleaning pipeline.

Two families of test live here. The first pins behaviour that must hold for any
input - no rows lost, no silent overwrites, deterministic derivations. The
second pins the specific numbers measured in Phase 1, so that a change in the
source data or a regression in the rules surfaces as a failing test rather than
as a quietly different dashboard.
"""

from __future__ import annotations

import pandas as pd
import pytest

from freshiq.cleaning import geography, phone, text
from freshiq.cleaning.audit import TransformationLog
from freshiq.cleaning.coercion import to_integer
from freshiq.cleaning.dates import add_date_parts
from freshiq.cleaning.enrichment import attach_category_attributes
from freshiq.cleaning.redundancy import drop_if_redundant
from freshiq.cleaning.validation import assert_row_counts


@pytest.fixture
def log() -> TransformationLog:
    return TransformationLog()


class TestAuditLog:
    def test_records_zero_effect_rules(self, log: TransformationLog) -> None:
        """A check that found nothing must still appear in the log."""
        log.record("C-03", "providers", "Trim whitespace", 1000, 0)
        assert log.rules_applied == 1
        assert log.no_op_rules == ["C-03"]

    def test_defaults_rows_out_to_rows_in(self, log: TransformationLog) -> None:
        record = log.record("C-01", "claims", "Coerce", 1000, 1000)
        assert record.rows_out == 1000
        assert not record.changed_row_count

    def test_detects_row_loss(self, log: TransformationLog) -> None:
        log.record("X-99", "claims", "Bad filter", 1000, 10, rows_out=990)
        with pytest.raises(ValueError, match="changed row counts"):
            log.assert_no_rows_lost()

    def test_empty_log_produces_typed_frame(self) -> None:
        frame = TransformationLog().to_frame()
        assert frame.empty
        assert "rule_id" in frame.columns


class TestPhoneNormalisation:
    @pytest.mark.parametrize(
        ("raw", "digits", "extension", "valid"),
        [
            ("(955)922-5295", "9559225295", None, True),
            ("761.042.1570", "7610421570", None, True),
            ("691-023-0094x856", "6910230094", "856", True),
            ("+1-234-567-8900x123", "12345678900", "123", True),
            ("9876543210", "9876543210", None, True),
        ],
    )
    def test_observed_formats(self, raw, digits, extension, valid) -> None:
        assert phone.normalise_phone(raw) == (digits, extension, valid)

    def test_leading_minus_is_a_formatting_artefact(self) -> None:
        """42 supplier contacts start with '-'. A negative phone is meaningless."""
        digits, _, valid = phone.normalise_phone("-1299")
        assert digits == "1299"
        assert not valid  # too short to be a real number

    def test_blank_is_invalid_not_an_error(self) -> None:
        assert phone.normalise_phone("") == (None, None, False)
        assert phone.normalise_phone(None) == (None, None, False)


class TestGeography:
    def test_is_deterministic_across_calls(self) -> None:
        assert geography.assign_geography("New Jessica") == geography.assign_geography(
            "New Jessica"
        )

    def test_is_stable_across_processes(self) -> None:
        """Pins a known city to a known zone.

        Guards the specific bug of using Python's salted ``hash()``, which would
        reassign cities on every run and silently change every regional number.
        """
        assert geography.assign_geography("New Jessica") == (
            "East",
            "East-Z3",
            "DS-East-Z3-01",
        )

    def test_is_case_and_whitespace_insensitive(self) -> None:
        assert geography.assign_geography("  new JESSICA ") == (
            geography.assign_geography("New Jessica")
        )

    def test_hierarchy_is_consistent(self) -> None:
        region, zone, store = geography.assign_geography("Lake Regina")
        assert zone.startswith(region)
        assert store.startswith(f"DS-{zone}")


class TestCoercion:
    def test_refuses_to_null_out_bad_keys(self, log: TransformationLog) -> None:
        """A key that will not parse must stop the pipeline, not become NaN."""
        frame = pd.DataFrame({"Food_ID": ["1", "2", "not-an-id"]})
        with pytest.raises(ValueError, match="not.*integers"):
            to_integer(frame, "t", ["Food_ID"], log)

    def test_coerces_valid_integers(self, log: TransformationLog) -> None:
        frame = pd.DataFrame({"Food_ID": ["1", "2", "3"]})
        assert to_integer(frame, "t", ["Food_ID"], log)["Food_ID"].tolist() == [1, 2, 3]


class TestTextRules:
    def test_preserves_original_address(self, log: TransformationLog) -> None:
        frame = pd.DataFrame({"Address": ["74347 Christopher Ext\nAndreamouth, OK"]})
        result = text.collapse_newlines(frame, "t", "Address", log)
        assert "\n" not in result["Address"].iloc[0]
        assert "\n" in result["Address_Original"].iloc[0]


class TestDateParts:
    def test_refuses_to_overwrite_existing_column(self, log: TransformationLog) -> None:
        """Guards the silent-clobber bug found during development."""
        frame = pd.DataFrame(
            {
                "Expiry_Date_Parsed": pd.to_datetime(["2025-03-17"]),
                "Expiry_Date": ["3/17/2025"],
            }
        )
        with pytest.raises(ValueError, match="would overwrite"):
            add_date_parts(frame, "t", "Expiry_Date_Parsed", log, prefix="Expiry")


class TestEnrichment:
    def test_unmapped_category_raises(self, log: TransformationLog) -> None:
        """An unmapped category would silently drop rows from priced metrics."""
        frame = pd.DataFrame({"Food_Name": ["Fruits", "Quinoa"]})
        with pytest.raises(ValueError, match="no specification"):
            attach_category_attributes(frame, "t", "Food_Name", log)


class TestRedundancy:
    def test_refuses_to_drop_a_drifting_column(self, log: TransformationLog) -> None:
        """If the copies ever disagree, dropping one destroys the evidence."""
        child = pd.DataFrame({"k": [1, 2], "attr": ["A", "B"]})
        parent = pd.DataFrame({"k": [1, 2], "attr": ["A", "Z"]})
        with pytest.raises(ValueError, match="disagrees"):
            drop_if_redundant(child, "c", "k", "attr", parent, "k", "attr", log)


class TestRowCountAssertion:
    def test_raises_when_rows_lost(self) -> None:
        frames = {"claims": pd.DataFrame({"a": [1, 2]})}
        with pytest.raises(ValueError, match="flagged, never filtered"):
            assert_row_counts(frames, {"claims": 3})


class TestCleanedOutput:
    """Regression tests pinning the cleaned output to Phase 1 measurements."""

    def test_no_rows_lost(self, cleaned_datasets) -> None:
        assert cleaned_datasets.row_counts == {
            "providers": 1000,
            "receivers": 1000,
            "food_listings": 1000,
            "claims": 1000,
        }

    def test_no_rule_changed_a_row_count(self, cleaned_datasets) -> None:
        cleaned_datasets.log.assert_no_rows_lost()

    def test_all_dates_parsed(self, cleaned_datasets) -> None:
        assert cleaned_datasets.claims["Order_Timestamp"].isna().sum() == 0
        assert cleaned_datasets.food_listings["Expiry_Date_Parsed"].isna().sum() == 0

    def test_post_expiry_orders_flagged_not_dropped(self, cleaned_datasets) -> None:
        claims = cleaned_datasets.claims
        assert len(claims) == 1000
        assert int(claims["Is_Post_Expiry_Order"].sum()) == 38
        assert int(-claims["Days_To_Expiry_At_Order"].min()) == 5

    def test_dead_stock_flagged(self, cleaned_datasets) -> None:
        assert int(cleaned_datasets.food_listings["Is_Dead_Stock"].sum()) == 353

    def test_inactive_masters_flagged(self, cleaned_datasets) -> None:
        assert int(cleaned_datasets.providers["Is_Inactive_Supplier"].sum()) == 363
        assert int(cleaned_datasets.receivers["Is_Dormant_Customer"].sum()) == 376

    def test_status_flags_partition_the_orders(self, cleaned_datasets) -> None:
        claims = cleaned_datasets.claims
        assert int(claims["Is_Fulfilled"].sum()) == 339
        assert int(claims["Is_Lost"].sum()) == 336
        assert int(claims["Is_Open"].sum()) == 325
        # Every order falls into exactly one bucket.
        total = claims[["Is_Fulfilled", "Is_Lost", "Is_Open"]].sum(axis=1)
        assert (total == 1).all()

    def test_redundant_columns_removed(self, cleaned_datasets) -> None:
        columns = cleaned_datasets.food_listings.columns
        assert "Provider_Type" not in columns
        assert "Location" not in columns

    def test_raw_expiry_string_preserved(self, cleaned_datasets) -> None:
        listings = cleaned_datasets.food_listings
        assert listings["Expiry_Date_Raw"].dtype == "str"
        assert str(listings["Expiry_Date"].dtype).startswith("datetime64")

    def test_category_attributes_attached(self, cleaned_datasets) -> None:
        listings = cleaned_datasets.food_listings
        for column in (
            "Category",
            "Department",
            "Temperature_Regime",
            "Shelf_Life_Days",
            "Unit_Price_INR",
            "Unit_Cost_INR",
        ):
            assert column in listings.columns
            assert listings[column].isna().sum() == 0

    def test_intake_date_derived_from_shelf_life(self, cleaned_datasets) -> None:
        listings = cleaned_datasets.food_listings
        delta = (listings["Expiry_Date_Parsed"] - listings["Intake_Date"]).dt.days
        assert (delta == listings["Shelf_Life_Days"]).all()

    def test_receiver_city_renamed_to_signal_it_is_descriptive(
        self, cleaned_datasets
    ) -> None:
        assert "Stated_City" in cleaned_datasets.receivers.columns
        assert "City" not in cleaned_datasets.receivers.columns

    def test_geography_only_on_the_supply_side(self, cleaned_datasets) -> None:
        """Demand-side geography must not exist - it would imply cross-city delivery."""
        assert "Dark_Store" in cleaned_datasets.providers.columns
        assert "Dark_Store" not in cleaned_datasets.receivers.columns

    def test_audit_log_covers_every_rule_family(self, cleaned_datasets) -> None:
        applied = set(cleaned_datasets.log.to_frame()["rule_id"])
        expected = {f"C-{n:02d}" for n in range(1, 13)}
        assert expected <= applied, f"missing rule families: {expected - applied}"

    def test_pipeline_is_reproducible(self, raw_datasets) -> None:
        """Two runs over the same input must produce identical geography."""
        from freshiq.cleaning.pipeline import run_cleaning_pipeline

        first = run_cleaning_pipeline(raw_datasets)
        second = run_cleaning_pipeline(raw_datasets)
        pd.testing.assert_series_equal(
            first.providers["Dark_Store"], second.providers["Dark_Store"]
        )
