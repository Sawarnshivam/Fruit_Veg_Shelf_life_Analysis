"""Tests for the feature engineering layer.

The allocation invariant and the rolling-window honesty tests are the important
ones. Allocation underpins every volume and money figure in the project, and the
rolling-window behaviour is what stops a 21-day dataset from silently claiming a
30-day trend.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from freshiq.config.settings import SETTINGS
from freshiq.features import classification, demand, health, replenishment
from freshiq.features.allocation import (
    allocate_order_quantities,
    verify_allocation_conserves_quantity,
)


class TestAllocation:
    def test_allocation_sums_to_batch_quantity(self, feature_datasets) -> None:
        """The core A-16 invariant: allocation never creates or destroys stock."""
        allocated = feature_datasets.orders.groupby("Food_ID", observed=True)[
            "Allocated_Quantity"
        ].sum()
        expected = feature_datasets.inventory.set_index("Food_ID")["Quantity"].reindex(
            allocated.index
        )
        np.testing.assert_allclose(allocated.values, expected.values, rtol=1e-9)

    def test_status_split_is_exhaustive(self, feature_datasets) -> None:
        """Every allocated unit lands in exactly one of the three buckets."""
        orders = feature_datasets.orders
        total = (
            orders["Quantity_Fulfilled"]
            + orders["Quantity_Reserved"]
            + orders["Quantity_Lost"]
        )
        np.testing.assert_allclose(
            total.values, orders["Allocated_Quantity"].values, rtol=1e-9
        )

    def test_detects_a_broken_allocation(self) -> None:
        claims = pd.DataFrame(
            {
                "Claim_ID": [1, 2],
                "Food_ID": [1, 1],
                "Status": ["Completed", "Completed"],
                "Allocated_Quantity": [5.0, 5.0],
            }
        )
        listings = pd.DataFrame({"Food_ID": [1], "Quantity": [50]})
        with pytest.raises(ValueError, match="conserve quantity"):
            verify_allocation_conserves_quantity(claims, listings)

    def test_even_split_across_orders(self) -> None:
        claims = pd.DataFrame(
            {
                "Claim_ID": [1, 2, 3, 4],
                "Food_ID": [1, 1, 1, 1],
                "Status": ["Completed", "Completed", "Cancelled", "Pending"],
            }
        )
        listings = pd.DataFrame({"Food_ID": [1], "Quantity": [40]})
        result = allocate_order_quantities(claims, listings)
        assert result["Allocated_Quantity"].tolist() == [10.0, 10.0, 10.0, 10.0]
        assert result["Quantity_Fulfilled"].sum() == 20.0
        assert result["Quantity_Lost"].sum() == 10.0
        assert result["Quantity_Reserved"].sum() == 10.0


class TestRollingWindowHonesty:
    """The 21-day window must never masquerade as a longer one."""

    def test_30_day_window_is_not_computed(self, feature_datasets) -> None:
        daily = feature_datasets.daily_demand
        assert not daily["Rolling_30D_Has_Full_Window"].iloc[0]
        assert daily["Rolling_30D_Demand"].notna().sum() == 0

    def test_7_day_window_is_computed(self, feature_datasets) -> None:
        daily = feature_datasets.daily_demand
        assert daily["Rolling_7D_Has_Full_Window"].iloc[0]
        assert daily["Rolling_7D_Demand"].notna().sum() == 15

    def test_short_series_returns_na_not_zero(self) -> None:
        """Zero would read as 'no demand'; NA reads as 'we do not know'."""
        daily = pd.DataFrame(
            {
                "Order_Date": pd.date_range("2025-03-01", periods=5),
                "Quantity_Ordered": [10.0] * 5,
            }
        )
        result = demand.add_rolling_demand(daily, windows=(3, 30))
        assert result["Rolling_3D_Demand"].notna().any()
        assert result["Rolling_30D_Demand"].isna().all()
        assert not result["Rolling_30D_Has_Full_Window"].iloc[0]

    def test_daily_series_has_no_calendar_gaps(self, feature_datasets) -> None:
        """Missing days would inflate rolling means by averaging across gaps."""
        dates = feature_datasets.daily_demand["Order_Date"]
        assert (dates.diff().dropna() == pd.Timedelta(days=1)).all()


class TestShelfLife:
    def test_freshness_is_bounded(self, feature_datasets) -> None:
        freshness = feature_datasets.inventory["Freshness_Score"]
        assert freshness.between(0, 100).all()

    def test_expired_batches_have_zero_freshness(self, feature_datasets) -> None:
        expired = feature_datasets.inventory.query("Is_Expired")
        assert (expired["Freshness_Score"] == 0).all()

    def test_expiry_status_matches_days_to_expiry(self, feature_datasets) -> None:
        listings = feature_datasets.inventory
        assert (
            listings.query("Expiry_Status == 'Expired'")["Days_To_Expiry"] < 0
        ).all()
        assert (listings.query("Expiry_Status == 'Fresh'")["Days_To_Expiry"] >= 0).all()

    def test_waste_risk_is_bounded(self, feature_datasets) -> None:
        assert feature_datasets.inventory["Waste_Risk_Score"].between(0, 100).all()


class TestInventory:
    def test_remaining_plus_fulfilled_equals_quantity(self, feature_datasets) -> None:
        listings = feature_datasets.inventory
        total = listings["Inventory_Remaining"] + listings["Quantity_Fulfilled"]
        np.testing.assert_allclose(total.values, listings["Quantity"].values, rtol=1e-9)

    def test_dead_stock_retains_full_quantity(self, feature_datasets) -> None:
        dead = feature_datasets.inventory.query("Is_Dead_Stock")
        assert (dead["Quantity_Fulfilled"] == 0).all()
        np.testing.assert_allclose(
            dead["Inventory_Remaining"].values, dead["Quantity"].values
        )

    def test_no_negative_inventory(self, feature_datasets) -> None:
        listings = feature_datasets.inventory
        assert (listings["Inventory_Remaining"] >= 0).all()
        assert (listings["Available_To_Promise"] >= 0).all()


class TestFinancials:
    def test_every_money_column_is_labelled_estimated(self, feature_datasets) -> None:
        """No modelled rupee may reach a consumer without the prefix."""
        money_terms = ("Revenue", "Cost", "Profit", "Value_Leak")
        for column in feature_datasets.inventory.columns:
            if any(term in column for term in money_terms) and "INR" not in column:
                assert column.startswith(
                    "Estimated_"
                ), f"{column} carries money but is not marked Estimated_"

    def test_revenue_matches_fulfilled_times_price(self, feature_datasets) -> None:
        listings = feature_datasets.inventory
        # Estimated_Revenue is rounded to paise on purpose, so the comparison
        # rounds too rather than the feature loosening its precision.
        expected = (listings["Quantity_Fulfilled"] * listings["Unit_Price_INR"]).round(
            2
        )
        np.testing.assert_allclose(
            listings["Estimated_Revenue"].values, expected.values, rtol=1e-9
        )

    def test_waste_cost_only_on_expired_batches(self, feature_datasets) -> None:
        """Unsold stock still in date is at risk, not yet wasted."""
        not_expired = feature_datasets.inventory.query("not Is_Expired")
        assert (not_expired["Estimated_Waste_Cost"] == 0).all()

    def test_category_contribution_sums_to_100(self, feature_datasets) -> None:
        shares = (
            feature_datasets.inventory[["Category", "Category_Contribution_Pct"]]
            .drop_duplicates()["Category_Contribution_Pct"]
            .sum()
        )
        assert shares == pytest.approx(100.0, abs=0.1)


class TestClassification:
    def test_abc_classes_are_valid(self, feature_datasets) -> None:
        assert set(feature_datasets.inventory["ABC_Class"]) <= {"A", "B", "C"}

    def test_xyz_classes_are_valid(self, feature_datasets) -> None:
        assert set(feature_datasets.inventory["XYZ_Class"]) <= {"X", "Y", "Z"}

    def test_every_batch_gets_a_planning_strategy(self, feature_datasets) -> None:
        assert feature_datasets.inventory["Planning_Strategy"].notna().all()

    def test_abc_follows_revenue_ranking(self) -> None:
        """The top-revenue group must never be classed below a smaller one."""
        frame = pd.DataFrame(
            {
                "Category": ["Big", "Mid", "Small"],
                "Estimated_Revenue": [800.0, 150.0, 50.0],
            }
        )
        result = classification.classify_abc(frame, "Estimated_Revenue")
        classes = dict(zip(result["Category"], result["ABC_Class"], strict=True))
        assert classes["Big"] == "A"
        assert classes["Small"] == "C"


class TestReplenishment:
    def test_safety_stock_never_exceeds_shelf_life_capacity(
        self, feature_datasets
    ) -> None:
        """The fresh-produce adjustment: buffer cannot outlive the product."""
        listings = feature_datasets.inventory
        cap = listings["Daily_Demand_Mean"] * listings["Shelf_Life_Days"]
        assert (listings["Safety_Stock_Estimate"] <= cap + 1e-6).all()

    def test_expired_stock_is_written_off_not_reordered(self, feature_datasets) -> None:
        expired = feature_datasets.inventory.query("Is_Expired")
        assert (expired["Reorder_Recommendation"] == "Write off - expired").all()

    def test_safety_stock_is_non_negative(self, feature_datasets) -> None:
        assert (feature_datasets.inventory["Safety_Stock_Estimate"] >= 0).all()

    def test_shelf_life_cap_actually_binds(self) -> None:
        """A 2-day product with volatile demand must be capped, not buffered."""
        listings = pd.DataFrame(
            {
                "Category": ["Salad"],
                "Temperature_Regime": ["CHILLED"],
                "Shelf_Life_Days": [2],
                "Is_Expired": [False],
                "Is_Near_Expiry": [False],
                "Is_Slow_Moving": [False],
                "Inventory_Remaining": [10.0],
                "Available_To_Promise": [10.0],
            }
        )
        stats = pd.DataFrame({"mean": [10.0], "std": [50.0]}, index=["Salad"])
        result = replenishment.add_replenishment_features(listings, stats)
        assert result["Safety_Stock_Capped_By_Shelf_Life"].iloc[0]
        assert result["Safety_Stock_Estimate"].iloc[0] == 20.0  # 10/day x 2 days


class TestSupplierScoring:
    def test_scores_are_bounded(self, feature_datasets) -> None:
        scores = feature_datasets.suppliers["Provider_Quality_Score"].dropna()
        assert scores.between(0, 100).all()

    def test_inactive_suppliers_have_no_score(self, feature_datasets) -> None:
        """A supplier who never listed anything cannot be scored on outcomes."""
        inactive = feature_datasets.suppliers.query("Is_Inactive_Supplier")
        assert inactive["Provider_Quality_Score"].isna().all()

    def test_active_suppliers_all_scored(self, feature_datasets) -> None:
        active = feature_datasets.suppliers.query("not Is_Inactive_Supplier")
        assert active["Provider_Quality_Score"].notna().all()
        assert len(active) == 637


class TestBusinessHealth:
    def test_score_is_bounded(self, feature_datasets) -> None:
        assert 0 <= feature_datasets.health["Business_Health_Score"] <= 100

    def test_weights_sum_to_one(self) -> None:
        assert sum(SETTINGS.health_weights.values()) == pytest.approx(1.0)

    def test_band_thresholds(self) -> None:
        assert health.band_for(95) == "Healthy"
        assert health.band_for(70) == "Acceptable"
        assert health.band_for(55) == "Under pressure"
        assert health.band_for(10) == "Critical"

    def test_cannot_be_gamed_by_starving_the_shelf(self) -> None:
        """Zero waste bought with zero fill rate must not score well.

        This is the whole reason the score is a composite. A single waste metric
        would rate this scenario perfect.
        """
        listings = pd.DataFrame(
            {
                "Order_Count": [10],
                "Fulfilled_Order_Count": [0],  # nothing fulfilled
                "Quantity": [100],
                "Inventory_Remaining": [0],
                "Is_Expired": [False],  # nothing wasted
                "Freshness_Score": [100.0],
            }
        )
        suppliers = pd.DataFrame({"Provider_Quality_Score": [100.0]})
        result = health.compute_business_health(listings, suppliers)
        assert result["Component_Waste_Rate"] == 0.0
        assert result["Component_Fill_Rate"] == 0.0
        assert result["Business_Health_Score"] < 75


class TestFeaturePipeline:
    def test_no_rows_added_or_lost(self, feature_datasets, cleaned_datasets) -> None:
        assert len(feature_datasets.inventory) == len(cleaned_datasets.food_listings)
        assert len(feature_datasets.orders) == len(cleaned_datasets.claims)

    def test_all_required_features_present(self, feature_datasets) -> None:
        """Every feature named in the brief must exist."""
        required = {
            "Inventory_Remaining",
            "Inventory_Utilisation_Pct",
            "Claim_Rate",
            "Fill_Rate",
            "Demand_Score",
            "Inventory_Turnover",
            "Is_Near_Expiry",
            "Expiry_Status",
            "Inventory_Age_Days",
            "Days_To_Expiry",
            "Waste_Risk_Score",
            "Freshness_Score",
            "Category_Contribution_Pct",
            "ABC_Class",
            "XYZ_Class",
            "Is_Fast_Moving",
            "Is_Slow_Moving",
            "Reorder_Recommendation",
            "Safety_Stock_Estimate",
            "Estimated_Revenue",
            "Estimated_Waste_Cost",
            "Estimated_Lost_Revenue",
        }
        missing = required - set(feature_datasets.inventory.columns)
        assert not missing, f"missing features: {sorted(missing)}"

    def test_supplier_quality_score_present(self, feature_datasets) -> None:
        assert "Provider_Quality_Score" in feature_datasets.suppliers.columns
