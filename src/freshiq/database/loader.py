"""Load engineered features into the star schema.

Surrogate keys are generated here rather than reusing the natural keys from the
source. It costs an extra mapping step but it is what lets the model survive a
source that renumbers its IDs, and it keeps the fact tables narrow.

Dimensions load before facts, and the load runs inside a single transaction:
a foreign-key violation halfway through must roll the whole thing back rather
than leave a half-populated model that still answers queries.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import pandas as pd

from freshiq.features.pipeline import FeatureDatasets
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass
class DatabaseLoader:
    """Populate a SQLite star schema from the feature datasets."""

    connection: sqlite3.Connection

    def _insert(self, table: str, frame: pd.DataFrame) -> int:
        """Insert a frame and return the row count written."""
        frame.to_sql(table, self.connection, if_exists="append", index=False)
        logger.info("Loaded %-22s %5d rows", table, len(frame))
        return len(frame)

    # -- dimensions ---------------------------------------------------------

    def load_dim_date(self, features: FeatureDatasets) -> pd.DataFrame:
        """Build and load a contiguous date dimension.

        The range spans every date the model references - intake, expiry and
        order dates - so no fact can point at a missing date row. It is
        generated as a continuous series, which is what makes zero-activity
        days visible in the daily demand view.
        """
        candidates = pd.concat(
            [
                pd.to_datetime(features.inventory["Intake_Date"]),
                pd.to_datetime(features.inventory["Expiry_Date_Parsed"]),
                pd.to_datetime(features.orders["Order_Date"]),
            ]
        ).dropna()

        dates = pd.date_range(
            candidates.min().normalize(), candidates.max().normalize(), freq="D"
        )
        observed = pd.to_datetime(features.orders["Order_Date"])
        window = (observed.min().normalize(), observed.max().normalize())

        frame = pd.DataFrame({"full_date": dates})
        frame["date_key"] = frame["full_date"].dt.strftime("%Y%m%d").astype(int)
        frame["day_of_week"] = frame["full_date"].dt.dayofweek
        frame["day_name"] = frame["full_date"].dt.day_name()
        frame["day_of_month"] = frame["full_date"].dt.day
        frame["week_of_year"] = frame["full_date"].dt.isocalendar().week.astype(int)
        frame["month_number"] = frame["full_date"].dt.month
        frame["month_name"] = frame["full_date"].dt.month_name()
        frame["quarter"] = frame["full_date"].dt.quarter
        frame["year"] = frame["full_date"].dt.year
        frame["is_weekend"] = (frame["day_of_week"] >= 5).astype(int)
        # Marks the 21 days SEM-01 constrains every time-series metric to.
        frame["is_in_observation_window"] = (
            frame["full_date"].between(*window).astype(int)
        )
        frame["full_date"] = frame["full_date"].dt.strftime("%Y-%m-%d")

        columns = [
            "date_key",
            "full_date",
            "day_of_week",
            "day_name",
            "day_of_month",
            "week_of_year",
            "month_number",
            "month_name",
            "quarter",
            "year",
            "is_weekend",
            "is_in_observation_window",
        ]
        self._insert("dim_date", frame[columns])
        return frame

    def load_dim_product(self, features: FeatureDatasets) -> pd.DataFrame:
        """Load the product dimension from the category specification."""
        source = (
            features.inventory[
                [
                    "Food_Name",
                    "Category",
                    "Department",
                    "Temperature_Regime",
                    "Shelf_Life_Days",
                    "Near_Expiry_Days",
                    "Unit_Price_INR",
                    "Unit_Cost_INR",
                    "Gross_Margin_Pct",
                    "Is_Perishable",
                ]
            ]
            .drop_duplicates(subset=["Food_Name"])
            .sort_values("Food_Name")
            .reset_index(drop=True)
        )
        frame = pd.DataFrame(
            {
                "product_key": range(1, len(source) + 1),
                "food_name": source["Food_Name"].astype(str),
                "category": source["Category"].astype(str),
                "department": source["Department"].astype(str),
                "temperature_regime": source["Temperature_Regime"].astype(str),
                "shelf_life_days": source["Shelf_Life_Days"].astype(int),
                "near_expiry_days": source["Near_Expiry_Days"].astype(int),
                "unit_price_inr": source["Unit_Price_INR"].astype(float),
                "unit_cost_inr": source["Unit_Cost_INR"].astype(float),
                "gross_margin_pct": source["Gross_Margin_Pct"].astype(float),
                "is_perishable": source["Is_Perishable"].astype(int),
            }
        )
        self._insert("dim_product", frame)
        return frame

    def load_dim_location(self, features: FeatureDatasets) -> pd.DataFrame:
        """Load the derived geography dimension (A-17)."""
        source = (
            features.suppliers[["City", "Dark_Store", "Zone", "Region"]]
            .dropna(subset=["City"])
            .drop_duplicates(subset=["City"])
            .sort_values("City")
            .reset_index(drop=True)
        )
        frame = pd.DataFrame(
            {
                "location_key": range(1, len(source) + 1),
                "city": source["City"].astype(str),
                "dark_store": source["Dark_Store"].astype(str),
                "zone": source["Zone"].astype(str),
                "region": source["Region"].astype(str),
            }
        )
        self._insert("dim_location", frame)
        return frame

    def load_dim_supplier(
        self, features: FeatureDatasets, locations: pd.DataFrame
    ) -> pd.DataFrame:
        """Load the supplier dimension, linked to geography."""
        source = features.suppliers.sort_values("Provider_ID").reset_index(drop=True)
        location_map = dict(
            zip(locations["city"], locations["location_key"], strict=True)
        )

        frame = pd.DataFrame(
            {
                "supplier_key": range(1, len(source) + 1),
                "provider_id": source["Provider_ID"].astype(int),
                "supplier_name": source["Name"].astype(str),
                "supplier_type": source["Type"].astype(str),
                "sourcing_model": source["Sourcing_Model"].astype(str),
                "city": source["City"].astype(str),
                "location_key": source["City"].astype(str).map(location_map),
                "contact_normalised": source["Contact_Normalised"].astype("string"),
                "is_contact_valid": source["Is_Contact_Valid"].astype(int),
                "is_inactive": source["Is_Inactive_Supplier"].astype(int),
                # NULL, not zero: an unlisted supplier has no outcomes to score.
                "quality_score": source["Provider_Quality_Score"],
                "supplier_rank": source["Supplier_Rank"],
                "supplier_tier": source["Supplier_Tier"].astype("string"),
            }
        )
        self._insert("dim_supplier", frame)
        return frame

    def load_dim_customer(self, features: FeatureDatasets) -> pd.DataFrame:
        """Load the customer dimension. Deliberately carries no location key."""
        source = features.customers.sort_values("Receiver_ID").reset_index(drop=True)
        frame = pd.DataFrame(
            {
                "customer_key": range(1, len(source) + 1),
                "receiver_id": source["Receiver_ID"].astype(int),
                "customer_name": source["Name"].astype(str),
                "customer_type": source["Type"].astype(str),
                "demand_archetype": source["Demand_Archetype"].astype(str),
                "stated_city": source["Stated_City"].astype(str),
                "is_dormant": source["Is_Dormant_Customer"].astype(int),
            }
        )
        self._insert("dim_customer", frame)
        return frame

    def load_dim_order_status(self) -> pd.DataFrame:
        """Load the three-row order status dimension."""
        frame = pd.DataFrame(
            [
                (1, "Completed", 1, 0, 0),
                (2, "Cancelled", 0, 1, 0),
                (3, "Pending", 0, 0, 1),
            ],
            columns=["status_key", "status_name", "is_fulfilled", "is_lost", "is_open"],
        )
        self._insert("dim_order_status", frame)
        return frame

    # -- facts --------------------------------------------------------------

    def load_fact_inventory_batch(
        self,
        features: FeatureDatasets,
        products: pd.DataFrame,
        suppliers: pd.DataFrame,
        locations: pd.DataFrame,
    ) -> pd.DataFrame:
        """Load the inventory batch fact table."""
        source = features.inventory.sort_values("Food_ID").reset_index(drop=True)

        product_map = dict(
            zip(products["food_name"], products["product_key"], strict=True)
        )
        supplier_map = dict(
            zip(suppliers["provider_id"], suppliers["supplier_key"], strict=True)
        )
        location_map = dict(
            zip(locations["city"], locations["location_key"], strict=True)
        )
        supplier_city = dict(
            zip(suppliers["provider_id"], suppliers["city"], strict=True)
        )

        provider_id = source["Provider_ID"].astype(int)

        frame = pd.DataFrame(
            {
                "batch_key": range(1, len(source) + 1),
                "food_id": source["Food_ID"].astype(int),
                "product_key": source["Food_Name"].astype(str).map(product_map),
                "supplier_key": provider_id.map(supplier_map),
                "location_key": provider_id.map(supplier_city).map(location_map),
                "intake_date_key": pd.to_datetime(source["Intake_Date"])
                .dt.strftime("%Y%m%d")
                .astype(int),
                "expiry_date_key": pd.to_datetime(source["Expiry_Date_Parsed"])
                .dt.strftime("%Y%m%d")
                .astype(int),
                "quantity_units": source["Quantity"].astype(int),
                "quantity_fulfilled": source["Quantity_Fulfilled"].astype(float),
                "quantity_reserved": source["Quantity_Reserved"].astype(float),
                "quantity_lost": source["Quantity_Lost"].astype(float),
                "inventory_remaining": source["Inventory_Remaining"].astype(float),
                "available_to_promise": source["Available_To_Promise"].astype(float),
                "order_count": source["Order_Count"].astype(int),
                "fulfilled_order_count": source["Fulfilled_Order_Count"].astype(int),
                "cancelled_order_count": source["Cancelled_Order_Count"].astype(int),
                "pending_order_count": source["Pending_Order_Count"].astype(int),
                "days_to_expiry": source["Days_To_Expiry"].astype(int),
                "inventory_age_days": source["Inventory_Age_Days"].astype(int),
                "expiry_status": source["Expiry_Status"].astype(str),
                "is_expired": source["Is_Expired"].astype(int),
                "is_near_expiry": source["Is_Near_Expiry"].astype(int),
                "freshness_score": source["Freshness_Score"].astype(float),
                "waste_risk_score": source["Waste_Risk_Score"].astype(float),
                "waste_risk_band": source["Waste_Risk_Band"].astype("string"),
                "inventory_utilisation_pct": source["Inventory_Utilisation_Pct"].astype(
                    float
                ),
                "inventory_turnover": source["Inventory_Turnover"].astype(float),
                "sell_through_rate": source["Sell_Through_Rate"].astype(float),
                "claim_rate": source["Claim_Rate"].astype(float),
                "fill_rate": source["Fill_Rate"].astype(float),
                "demand_score": source["Demand_Score"].astype(float),
                "abc_class": source["ABC_Class"].astype("string"),
                "xyz_class": source["XYZ_Class"].astype("string"),
                "abc_xyz_class": source["ABC_XYZ_Class"].astype("string"),
                "movement_class": source["Movement_Class"].astype("string"),
                "is_dead_stock": source["Is_Dead_Stock"].astype(int),
                "safety_stock_estimate": source["Safety_Stock_Estimate"].astype(float),
                "reorder_point": source["Reorder_Point"].astype(float),
                "reorder_recommendation": source["Reorder_Recommendation"].astype(str),
                "requires_action": source["Requires_Action"].astype(int),
                "estimated_revenue": source["Estimated_Revenue"].astype(float),
                "estimated_inventory_value": source["Estimated_Inventory_Value"].astype(
                    float
                ),
                "estimated_gross_profit": source["Estimated_Gross_Profit"].astype(
                    float
                ),
                "estimated_waste_cost": source["Estimated_Waste_Cost"].astype(float),
                "estimated_waste_at_risk": source["Estimated_Waste_At_Risk"].astype(
                    float
                ),
                "estimated_lost_revenue": source["Estimated_Lost_Revenue"].astype(
                    float
                ),
            }
        )
        self._insert("fact_inventory_batch", frame)
        return frame

    def load_fact_order_line(
        self,
        features: FeatureDatasets,
        batches: pd.DataFrame,
        customers: pd.DataFrame,
    ) -> pd.DataFrame:
        """Load the order line fact table."""
        source = features.orders.sort_values("Claim_ID").reset_index(drop=True)

        batch_map = dict(zip(batches["food_id"], batches["batch_key"], strict=True))
        customer_map = dict(
            zip(customers["receiver_id"], customers["customer_key"], strict=True)
        )
        status_map = {"Completed": 1, "Cancelled": 2, "Pending": 3}

        unit_price = dict(
            zip(
                features.inventory["Food_ID"],
                features.inventory["Unit_Price_INR"],
                strict=True,
            )
        )
        price = source["Food_ID"].map(unit_price).astype(float)

        frame = pd.DataFrame(
            {
                "order_line_key": range(1, len(source) + 1),
                "claim_id": source["Claim_ID"].astype(int),
                "batch_key": source["Food_ID"].astype(int).map(batch_map),
                "customer_key": source["Receiver_ID"].astype(int).map(customer_map),
                "status_key": source["Status"].astype(str).map(status_map),
                "order_date_key": pd.to_datetime(source["Order_Date"])
                .dt.strftime("%Y%m%d")
                .astype(int),
                "order_timestamp": pd.to_datetime(
                    source["Order_Timestamp"]
                ).dt.strftime("%Y-%m-%d %H:%M:%S"),
                "order_hour": source["Order_Hour"].astype(int),
                "order_day_part": source["Order_Day_Part"].astype("string"),
                "allocated_quantity": source["Allocated_Quantity"].astype(float),
                "quantity_fulfilled": source["Quantity_Fulfilled"].astype(float),
                "quantity_lost": source["Quantity_Lost"].astype(float),
                "quantity_reserved": source["Quantity_Reserved"].astype(float),
                "days_to_expiry_at_order": source["Days_To_Expiry_At_Order"].astype(
                    "Int64"
                ),
                "is_post_expiry_order": source["Is_Post_Expiry_Order"].astype(int),
                "estimated_line_revenue": (
                    source["Quantity_Fulfilled"].astype(float) * price
                ).round(2),
                "estimated_lost_revenue": (
                    source["Quantity_Lost"].astype(float) * price
                ).round(2),
            }
        )
        self._insert("fact_order_line", frame)
        return frame

    def load_all(self, features: FeatureDatasets) -> dict[str, int]:
        """Load every dimension and fact inside one transaction."""
        self.load_dim_date(features)
        products = self.load_dim_product(features)
        locations = self.load_dim_location(features)
        suppliers = self.load_dim_supplier(features, locations)
        customers = self.load_dim_customer(features)
        self.load_dim_order_status()

        batches = self.load_fact_inventory_batch(
            features, products, suppliers, locations
        )
        self.load_fact_order_line(features, batches, customers)

        self.connection.commit()

        counts = {}
        cursor = self.connection.cursor()
        for table in (
            "dim_date",
            "dim_product",
            "dim_location",
            "dim_supplier",
            "dim_customer",
            "dim_order_status",
            "fact_inventory_batch",
            "fact_order_line",
        ):
            counts[table] = cursor.execute(
                f"SELECT COUNT(*) FROM {table}"  # noqa: S608 - fixed table list
            ).fetchone()[0]
        return counts
