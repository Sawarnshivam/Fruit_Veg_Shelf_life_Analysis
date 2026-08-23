"""Feature engineering pipeline orchestrator.

Assembles every engineered feature in dependency order. The ordering is not
arbitrary - several features are inputs to later ones:

1. Allocation must run first: nearly every volume and money feature depends on
   ``Quantity_Fulfilled``.
2. Inventory position before shelf life, because waste risk needs the unsold
   share.
3. Financials before ABC, because ABC classifies on revenue.
4. Supplier scoring after financials, because it aggregates them.
5. Business health last, because it consumes the supplier scores.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pandas as pd

from freshiq.cleaning.pipeline import CleanedDatasets
from freshiq.config.paths import PATHS, Paths
from freshiq.features import (
    allocation,
    classification,
    demand,
    financial,
    health,
    inventory,
    replenishment,
    shelf_life,
    supplier,
)
from freshiq.utils.io_utils import write_csv, write_json
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class FeatureDatasets:
    """Analytics-ready tables with every engineered feature attached."""

    inventory: pd.DataFrame
    orders: pd.DataFrame
    suppliers: pd.DataFrame
    customers: pd.DataFrame
    daily_demand: pd.DataFrame
    category_daily_demand: pd.DataFrame
    health: dict[str, Any]

    def items(self) -> Iterator[tuple[str, pd.DataFrame]]:
        """Iterate ``(logical_name, frame)``."""
        yield "inventory", self.inventory
        yield "orders", self.orders
        yield "suppliers", self.suppliers
        yield "customers", self.customers
        yield "daily_demand", self.daily_demand
        yield "category_daily_demand", self.category_daily_demand

    @property
    def row_counts(self) -> dict[str, int]:
        """Row count per feature table."""
        return {name: len(frame) for name, frame in self.items()}


def _category_daily_demand(
    orders: pd.DataFrame, listings: pd.DataFrame
) -> pd.DataFrame:
    """Build a gap-filled daily demand series per category.

    Gap filling matters: a category with no orders on a given day must show
    zero, not be absent. Without it the XYZ coefficient of variation is computed
    only over active days and understates volatility, which would make erratic
    categories look stable and lead to under-buffering exactly where buffer is
    needed most.
    """
    joined = orders.merge(listings[["Food_ID", "Category"]], on="Food_ID", how="left")
    grouped = (
        joined.groupby(["Category", "Order_Date"], observed=True)
        .agg(Quantity_Ordered=("Allocated_Quantity", "sum"))
        .reset_index()
    )

    categories = listings["Category"].dropna().unique()
    date_range = pd.date_range(
        grouped["Order_Date"].min(), grouped["Order_Date"].max(), freq="D"
    )
    scaffold = pd.MultiIndex.from_product(
        [categories, date_range], names=["Category", "Order_Date"]
    ).to_frame(index=False)

    return scaffold.merge(grouped, on=["Category", "Order_Date"], how="left").fillna(
        {"Quantity_Ordered": 0.0}
    )


def run_feature_pipeline(cleaned: CleanedDatasets) -> FeatureDatasets:
    """Execute the full feature engineering pipeline."""
    logger.info("Allocating order quantities (A-16)")
    orders = allocation.allocate_order_quantities(cleaned.claims, cleaned.food_listings)
    allocation.verify_allocation_conserves_quantity(orders, cleaned.food_listings)
    orders = demand.add_day_part_seasonality(orders)
    batch_demand = allocation.summarise_batch_demand(orders)

    logger.info("Deriving inventory position")
    listings = cleaned.food_listings.drop(columns=["Order_Count"], errors="ignore")
    listings = inventory.add_inventory_features(listings, batch_demand)

    logger.info("Deriving shelf-life features")
    listings = shelf_life.add_shelf_life_features(listings)
    listings = shelf_life.add_waste_risk_score(listings)

    logger.info("Deriving demand rates")
    listings = demand.add_batch_demand_rates(listings)

    logger.info("Deriving estimated financials (modelled - A-04/A-05)")
    listings = financial.add_financial_features(listings)
    listings = financial.add_category_contribution(listings)

    logger.info("Classifying ABC / XYZ")
    category_daily = _category_daily_demand(orders, listings)
    listings = classification.classify_abc(listings, "Estimated_Revenue")
    listings = classification.classify_xyz(listings, category_daily)
    listings = classification.add_combined_class(listings)

    logger.info("Deriving replenishment recommendations")
    demand_stats = (
        category_daily.groupby("Category", observed=True)["Quantity_Ordered"]
        .agg(["mean", "std"])
        .fillna(0)
    )
    listings = replenishment.add_replenishment_features(listings, demand_stats)

    logger.info("Scoring suppliers")
    suppliers = supplier.build_supplier_metrics(listings, cleaned.providers)

    logger.info("Building daily demand series")
    daily = demand.build_daily_demand(orders)
    daily = demand.add_rolling_demand(daily)

    logger.info("Computing Business Health Score")
    health_summary = health.compute_business_health(listings, suppliers)

    features = FeatureDatasets(
        inventory=listings,
        orders=orders,
        suppliers=suppliers,
        customers=cleaned.receivers,
        daily_demand=daily,
        category_daily_demand=category_daily,
        health=health_summary,
    )

    if len(features.inventory) != len(cleaned.food_listings):
        raise ValueError(
            f"Feature engineering changed the inventory row count from "
            f"{len(cleaned.food_listings)} to {len(features.inventory)}. "
            "Features enrich; they never filter."
        )

    logger.info("Feature engineering complete: %s", features.row_counts)
    return features


def write_feature_datasets(features: FeatureDatasets, paths: Paths = PATHS) -> None:
    """Persist the feature tables and the health summary."""
    for name, frame in features.items():
        write_csv(frame, paths.processed / f"{name}_features.csv")
    write_json(features.health, paths.processed / "business_health.json")
