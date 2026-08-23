"""Tests for the star schema, the loader and the SQL query library.

The reconciliation test is the important one: it proves the SQL layer and the
Python layer compute the Business Health Score identically. Without it, the
dashboard and the pipeline could drift apart and nobody would notice until
someone compared two reports in a meeting.
"""

from __future__ import annotations

import sqlite3

import pandas as pd
import pytest

from freshiq.config.paths import PATHS
from freshiq.database.query_runner import (
    load_all_queries,
    parse_query_file,
    run_all_queries,
)


class TestSchema:
    def test_all_tables_created(self, database: sqlite3.Connection) -> None:
        tables = {
            row[0]
            for row in database.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        expected = {
            "dim_date",
            "dim_product",
            "dim_location",
            "dim_supplier",
            "dim_customer",
            "dim_order_status",
            "fact_inventory_batch",
            "fact_order_line",
        }
        assert expected <= tables

    def test_all_views_created(self, database: sqlite3.Connection) -> None:
        views = {
            row[0]
            for row in database.execute(
                "SELECT name FROM sqlite_master WHERE type='view'"
            )
        }
        expected = {
            "vw_inventory_health",
            "vw_expiry_watchlist",
            "vw_category_performance",
            "vw_supplier_scorecard",
            "vw_daily_demand",
            "vw_business_health",
        }
        assert expected <= views

    def test_foreign_keys_are_indexed(self, database: sqlite3.Connection) -> None:
        """SQLite does not index foreign keys automatically."""
        indexes = {
            row[0]
            for row in database.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            )
        }
        for expected in ("idx_batch_product", "idx_batch_supplier", "idx_order_batch"):
            assert expected in indexes

    def test_no_foreign_key_violations(self, database: sqlite3.Connection) -> None:
        assert database.execute("PRAGMA foreign_key_check").fetchall() == []


class TestConstraints:
    def test_rejects_fulfilled_exceeding_stock(
        self, database: sqlite3.Connection
    ) -> None:
        """Stock cannot be sold twice."""
        with pytest.raises(sqlite3.IntegrityError):
            database.execute(
                "INSERT INTO fact_inventory_batch "
                "(batch_key, food_id, product_key, supplier_key, location_key, "
                " intake_date_key, expiry_date_key, quantity_units, "
                " quantity_fulfilled, days_to_expiry, inventory_age_days, "
                " expiry_status, is_expired, is_near_expiry, freshness_score, "
                " waste_risk_score) "
                "VALUES (99999, 99999, 1, 1, 1, 20250301, 20250310, 10, 50, "
                "        5, 5, 'Fresh', 0, 0, 50, 50)"
            )
        database.rollback()

    def test_rejects_invalid_expiry_status(self, database: sqlite3.Connection) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            database.execute(
                "INSERT INTO fact_inventory_batch "
                "(batch_key, food_id, product_key, supplier_key, location_key, "
                " intake_date_key, expiry_date_key, quantity_units, "
                " days_to_expiry, inventory_age_days, expiry_status, is_expired, "
                " is_near_expiry, freshness_score, waste_risk_score) "
                "VALUES (99998, 99998, 1, 1, 1, 20250301, 20250310, 10, "
                "        5, 5, 'Slightly Old', 0, 0, 50, 50)"
            )
        database.rollback()

    def test_status_flags_must_be_mutually_exclusive(
        self, database: sqlite3.Connection
    ) -> None:
        """An order cannot be both fulfilled and lost."""
        with pytest.raises(sqlite3.IntegrityError):
            database.execute(
                "INSERT INTO dim_order_status "
                "(status_key, status_name, is_fulfilled, is_lost, is_open) "
                "VALUES (99, 'Impossible', 1, 1, 0)"
            )
        database.rollback()

    def test_rejects_cost_above_price(self, database: sqlite3.Connection) -> None:
        with pytest.raises(sqlite3.IntegrityError):
            database.execute(
                "INSERT INTO dim_product "
                "(product_key, food_name, category, department, "
                " temperature_regime, shelf_life_days, near_expiry_days, "
                " unit_price_inr, unit_cost_inr, gross_margin_pct, is_perishable) "
                "VALUES (99, 'Impossible', 'X', 'Y', 'FRESH', 5, 1, "
                "        10.0, 20.0, 0.2, 1)"
            )
        database.rollback()


class TestLoadedData:
    def test_row_counts(self, database: sqlite3.Connection) -> None:
        counts = {
            table: database.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in (
                "dim_product",
                "dim_supplier",
                "dim_customer",
                "dim_order_status",
                "fact_inventory_batch",
                "fact_order_line",
            )
        }
        assert counts["dim_product"] == 10
        assert counts["dim_supplier"] == 1000
        assert counts["dim_customer"] == 1000
        assert counts["dim_order_status"] == 3
        assert counts["fact_inventory_batch"] == 1000
        assert counts["fact_order_line"] == 1000

    def test_date_dimension_is_contiguous(self, database: sqlite3.Connection) -> None:
        """Gaps in the date dimension would break gap-filled demand series."""
        dates = pd.read_sql_query(
            "SELECT full_date FROM dim_date ORDER BY full_date", database
        )
        parsed = pd.to_datetime(dates["full_date"])
        assert (parsed.diff().dropna() == pd.Timedelta(days=1)).all()

    def test_observation_window_flag_marks_21_days(
        self, database: sqlite3.Connection
    ) -> None:
        """Makes the SEM-01 limitation structural rather than editorial."""
        count = database.execute(
            "SELECT COUNT(*) FROM dim_date WHERE is_in_observation_window = 1"
        ).fetchone()[0]
        assert count == 21

    def test_inactive_suppliers_have_null_score(
        self, database: sqlite3.Connection
    ) -> None:
        """NULL, not zero - they have no outcomes to be judged on."""
        bad = database.execute(
            "SELECT COUNT(*) FROM dim_supplier "
            "WHERE is_inactive = 1 AND quality_score IS NOT NULL"
        ).fetchone()[0]
        assert bad == 0

    def test_post_expiry_orders_retained(self, database: sqlite3.Connection) -> None:
        count = database.execute(
            "SELECT COUNT(*) FROM fact_order_line WHERE is_post_expiry_order = 1"
        ).fetchone()[0]
        assert count == 38

    def test_customers_carry_no_location_key(
        self, database: sqlite3.Connection
    ) -> None:
        """Demand-side geography must not exist - it would imply cross-city delivery."""
        columns = {
            row[1] for row in database.execute("PRAGMA table_info(dim_customer)")
        }
        assert "location_key" not in columns
        assert "stated_city" in columns


class TestViewsReconcileWithPython:
    def test_business_health_matches_python(
        self, database: sqlite3.Connection, feature_datasets
    ) -> None:
        """The SQL and Python implementations must never disagree.

        Two independent implementations of the same KPI is exactly how a
        dashboard and a report end up quoting different numbers in a meeting.
        """
        sql_result = pd.read_sql_query(
            "SELECT * FROM vw_business_health", database
        ).iloc[0]
        python_result = feature_datasets.health

        assert sql_result["business_health_score"] == pytest.approx(
            python_result["Business_Health_Score"], abs=0.01
        )
        assert sql_result["fill_rate_pct"] == pytest.approx(
            python_result["Component_Fill_Rate"], abs=0.01
        )
        assert sql_result["waste_rate_pct"] == pytest.approx(
            python_result["Component_Waste_Rate"], abs=0.01
        )

    def test_category_revenue_matches_python(
        self, database: sqlite3.Connection, feature_datasets
    ) -> None:
        sql_total = pd.read_sql_query(
            "SELECT SUM(estimated_revenue) AS total FROM vw_category_performance",
            database,
        )["total"].iloc[0]
        python_total = feature_datasets.inventory["Estimated_Revenue"].sum()
        assert sql_total == pytest.approx(python_total, rel=1e-6)

    def test_daily_demand_view_has_21_days(self, database: sqlite3.Connection) -> None:
        count = pd.read_sql_query(
            "SELECT COUNT(*) AS n FROM vw_daily_demand", database
        )["n"].iloc[0]
        assert count == 21


class TestQueryLibrary:
    def test_parses_every_query(self) -> None:
        queries = load_all_queries(PATHS.sql / "queries")
        assert len(queries) >= 50, f"only {len(queries)} queries found"

    def test_every_query_has_a_business_question(self) -> None:
        """SQL without a stated question is a snippet, not a deliverable."""
        for query in load_all_queries(PATHS.sql / "queries"):
            assert query.question, f"{query.name} has no @question"

    def test_query_names_are_unique(self) -> None:
        names = [q.name for q in load_all_queries(PATHS.sql / "queries")]
        assert len(names) == len(set(names))

    def test_every_query_executes(self, database: sqlite3.Connection) -> None:
        """No query ships without having been run."""
        results = run_all_queries(database, PATHS.sql / "queries")
        failures = [(r.query.name, r.error) for r in results if not r.succeeded]
        assert not failures, f"queries failed: {failures}"

    def test_no_query_returns_empty(self, database: sqlite3.Connection) -> None:
        """An empty result usually means a filter is wrong, not that data is absent."""
        results = run_all_queries(database, PATHS.sql / "queries")
        empty = [r.query.name for r in results if r.succeeded and r.row_count == 0]
        assert not empty, f"queries returned no rows: {empty}"

    def test_data_quality_monitor_reports_no_violations(
        self, database: sqlite3.Connection
    ) -> None:
        """The self-check query must come back clean after every load."""
        queries = {q.name: q for q in load_all_queries(PATHS.sql / "queries")}
        frame = pd.read_sql_query(queries["data_quality_monitor"].sql, database)
        violations = frame[frame["violation_count"] > 0]
        assert violations.empty, f"integrity violations: {violations.to_dict()}"

    def test_parses_markers_correctly(self, tmp_path) -> None:
        path = tmp_path / "sample.sql"
        path.write_text(
            "-- @query: first\n-- @question: What?\nSELECT 1;\n"
            "-- @query: second\n-- @question: Why?\nSELECT 2;\n"
        )
        queries = parse_query_file(path)
        assert [q.name for q in queries] == ["first", "second"]
        assert queries[0].question == "What?"
        assert "SELECT 1" in queries[0].sql
        assert "@question" not in queries[0].sql
