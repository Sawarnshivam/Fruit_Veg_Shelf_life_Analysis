"""Tests for the KPI engine, catalogue and summary tables.

The catalogue-integrity tests matter as much as the arithmetic ones. A KPI with
no owner, no justification, or a money value not marked as modelled is a
documentation defect that becomes a credibility problem the moment someone acts
on the number.
"""

from __future__ import annotations

import pytest

from freshiq.analytics.catalogue import build_registry
from freshiq.analytics.kpi import KPI, Direction, Domain, KPIRegistry
from freshiq.analytics.summaries import (
    abc_xyz_matrix,
    category_summary,
    daily_trend,
    expiry_watchlist,
    waste_analysis,
)


class TestRegistry:
    def test_catalogue_meets_the_brief(self) -> None:
        assert len(build_registry().kpis) >= 50

    def test_keys_are_unique(self) -> None:
        keys = [k.key for k in build_registry().kpis]
        assert len(keys) == len(set(keys))

    def test_rejects_duplicate_keys(self) -> None:
        registry = KPIRegistry()
        kpi = KPI(
            "dup",
            "Dup",
            Domain.FINANCIAL,
            "INR",
            "x",
            "d",
            "w",
            "o",
            Direction.HIGHER_IS_BETTER,
            lambda d: 1.0,
        )
        registry.register(kpi)
        with pytest.raises(ValueError, match="Duplicate KPI key"):
            registry.register(kpi)

    def test_every_domain_is_covered(self) -> None:
        registry = build_registry()
        for domain in Domain:
            assert registry.by_domain(domain), f"no KPIs for {domain.value}"


class TestCatalogueIntegrity:
    """A KPI is a contract, not just a formula."""

    def test_every_kpi_names_an_owner(self) -> None:
        for kpi in build_registry().kpis:
            assert kpi.owner, f"{kpi.key} has no owner"

    def test_every_kpi_justifies_itself(self) -> None:
        for kpi in build_registry().kpis:
            assert len(kpi.why_it_matters) > 20, f"{kpi.key} lacks a justification"

    def test_every_kpi_has_a_formula(self) -> None:
        for kpi in build_registry().kpis:
            assert kpi.formula, f"{kpi.key} has no formula"

    def test_monetary_kpis_are_marked_estimated(self) -> None:
        """The source has no price data, so no rupee figure is measured."""
        for kpi in build_registry().kpis:
            if kpi.unit == "INR":
                assert (
                    kpi.is_estimated
                ), f"{kpi.key} reports currency but is not flagged as modelled"

    def test_unsupported_kpis_explain_themselves(self) -> None:
        for kpi in build_registry().kpis:
            if not kpi.supported:
                assert (
                    kpi.unsupported_reason
                ), f"{kpi.key} is unsupported without saying why"

    def test_time_series_kpis_beyond_the_window_are_unsupported(self) -> None:
        """Guards against a 21-day dataset publishing a 30-day or seasonal claim."""
        registry = build_registry()
        by_key = {k.key: k for k in registry.kpis}
        for key in ("rolling_30d_demand", "demand_growth_pct", "seasonality_index"):
            assert not by_key[key].supported, f"{key} must not be published"


class TestEvaluation:
    def test_no_kpi_errors(self, analytics) -> None:
        errored = [v.kpi.key for v in analytics.kpi_values if v.status == "error"]
        assert not errored, f"KPIs failed to compute: {errored}"

    def test_unsupported_return_none(self, analytics) -> None:
        for value in analytics.kpi_values:
            if not value.kpi.supported:
                assert value.value is None
                assert value.formatted == "insufficient history"

    def test_percentages_are_in_range(self, analytics) -> None:
        for value in analytics.kpi_values:
            if value.kpi.unit == "%" and value.value is not None:
                assert 0 <= value.value <= 1000, f"{value.kpi.key} = {value.value}"

    def test_scores_are_bounded(self, analytics) -> None:
        for value in analytics.kpi_values:
            if value.kpi.unit == "score" and value.value is not None:
                assert 0 <= value.value <= 100, f"{value.kpi.key} = {value.value}"

    def test_counts_are_non_negative(self, analytics) -> None:
        for value in analytics.kpi_values:
            if value.kpi.unit == "count" and value.value is not None:
                assert value.value >= 0, f"{value.kpi.key} = {value.value}"

    def test_key_values_match_the_pipeline(self, analytics, feature_datasets) -> None:
        """KPIs must agree with the features they are computed from."""
        assert analytics.kpi("post_expiry_order_count").value == 38
        assert analytics.kpi("dead_stock_batches").value == 353
        assert analytics.kpi("business_health_score").value == pytest.approx(
            feature_datasets.health["Business_Health_Score"], abs=0.01
        )

    def test_status_reflects_target(self, analytics) -> None:
        for value in analytics.kpi_values:
            if value.kpi.target is None or value.value is None:
                continue
            if value.kpi.direction is Direction.HIGHER_IS_BETTER:
                expected = (
                    "on target" if value.value >= value.kpi.target else "below target"
                )
            elif value.kpi.direction is Direction.LOWER_IS_BETTER:
                expected = (
                    "on target" if value.value <= value.kpi.target else "above target"
                )
            else:
                continue
            assert value.status == expected, f"{value.kpi.key}: {value.status}"

    def test_formatting_carries_the_unit(self, analytics) -> None:
        for value in analytics.kpi_values:
            if value.value is None:
                continue
            if value.kpi.unit == "INR":
                assert value.formatted.startswith("₹")
            elif value.kpi.unit == "%":
                assert value.formatted.endswith("%")


class TestSummaries:
    def test_category_summary_covers_all_categories(self, feature_datasets) -> None:
        summary = category_summary(feature_datasets.inventory)
        assert len(summary) == feature_datasets.inventory["Category"].nunique()

    def test_category_summary_units_reconcile(self, feature_datasets) -> None:
        summary = category_summary(feature_datasets.inventory)
        assert (
            summary["Units_Held"].sum() == feature_datasets.inventory["Quantity"].sum()
        )

    def test_watchlist_excludes_fresh_stock(self, feature_datasets) -> None:
        watchlist = expiry_watchlist(feature_datasets.inventory)
        assert (watchlist["Expiry_Status"] != "Fresh").all()

    def test_watchlist_is_ordered_by_urgency(self, feature_datasets) -> None:
        watchlist = expiry_watchlist(feature_datasets.inventory)
        assert watchlist["Urgency_Rank"].is_monotonic_increasing

    def test_daily_trend_drops_unsupported_windows(self, feature_datasets) -> None:
        """An all-null column carries no information and clutters a pivot."""
        trend = daily_trend(feature_datasets.daily_demand)
        assert "Rolling_30D_Demand" not in trend.columns
        assert "Rolling_7D_Demand" in trend.columns
        assert not [c for c in trend.columns if c.endswith("_Has_Full_Window")]

    def test_waste_analysis_partitions_all_batches(self, feature_datasets) -> None:
        analysis = waste_analysis(feature_datasets.inventory)
        assert analysis["Batches"].sum() == len(feature_datasets.inventory)

    def test_abc_xyz_matrix_covers_all_batches(self, feature_datasets) -> None:
        matrix = abc_xyz_matrix(feature_datasets.inventory)
        assert matrix["Batches"].sum() == len(feature_datasets.inventory)


class TestExcelExport:
    def test_workbook_builds(self, analytics, tmp_path) -> None:
        import openpyxl

        from freshiq.reporting.excel_export import build_workbook

        target = tmp_path / "test.xlsx"
        build_workbook(analytics.kpi_values, analytics.tables, target)

        workbook = openpyxl.load_workbook(target)
        assert "KPI Dashboard" in workbook.sheetnames
        for name in analytics.tables:
            assert name[:31] in workbook.sheetnames

    def test_dashboard_marks_estimated_values(self, analytics, tmp_path) -> None:
        """A modelled rupee must never appear without its marker."""
        import openpyxl

        from freshiq.reporting.excel_export import build_workbook

        target = tmp_path / "test.xlsx"
        build_workbook(analytics.kpi_values, analytics.tables, target)

        sheet = openpyxl.load_workbook(target)["KPI Dashboard"]
        # min_col == max_col, so each row tuple holds exactly one cell.
        labels = {
            row[0].value
            for row in sheet.iter_rows(min_col=2, max_col=2)
            if row[0].value
        }
        assert "Total Estimated Revenue (est.)" in labels


class TestFigures:
    def test_all_figures_render(self, feature_datasets, tmp_path) -> None:
        from freshiq.reporting.figures import generate_all

        paths = generate_all(
            feature_datasets.inventory,
            category_summary(feature_datasets.inventory),
            feature_datasets.suppliers,
            feature_datasets.daily_demand,
            tmp_path,
        )
        assert len(paths) == 6
        for path in paths:
            assert path.exists()
            assert path.stat().st_size > 5_000  # not a blank canvas

    def test_palette_has_no_duplicate_series_colours(self) -> None:
        from freshiq.reporting import palette

        assert len(set(palette.SERIES)) == len(palette.SERIES)

    def test_status_colours_are_not_reused_as_series(self) -> None:
        """A status colour must never impersonate a data series."""
        from freshiq.reporting import palette

        assert not set(palette.STATUS.values()) & set(palette.SERIES)
