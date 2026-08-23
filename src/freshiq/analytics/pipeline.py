"""Analytics pipeline: evaluate KPIs, build summaries, export everything."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from freshiq.analytics.catalogue import build_registry
from freshiq.analytics.kpi import KPIValue
from freshiq.analytics.summaries import (
    abc_xyz_matrix,
    category_summary,
    daily_trend,
    expiry_watchlist,
    supplier_summary,
    waste_analysis,
)
from freshiq.config.paths import PATHS, Paths
from freshiq.features.pipeline import FeatureDatasets
from freshiq.utils.io_utils import write_csv, write_json
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class AnalyticsResult:
    """Everything the analytics layer produces."""

    kpi_values: list[KPIValue]
    tables: dict[str, pd.DataFrame]

    @property
    def kpi_frame(self) -> pd.DataFrame:
        """KPI results as a DataFrame."""
        return pd.DataFrame([v.to_dict() for v in self.kpi_values])

    def kpi(self, key: str) -> KPIValue:
        """Look up one KPI result by key."""
        for value in self.kpi_values:
            if value.kpi.key == key:
                return value
        raise KeyError(f"Unknown KPI: {key}")


def run_analytics(features: FeatureDatasets) -> AnalyticsResult:
    """Evaluate the KPI catalogue and build every summary table."""
    data = {
        "inventory": features.inventory,
        "orders": features.orders,
        "suppliers": features.suppliers,
        "customers": features.customers,
        "daily_demand": features.daily_demand,
        "health": features.health,
    }

    registry = build_registry()
    kpi_values = registry.evaluate_all(data)

    tables = {
        "Category Summary": category_summary(features.inventory),
        "Supplier Scorecard": supplier_summary(features.suppliers, top_n=250),
        "Expiry Watchlist": expiry_watchlist(features.inventory, top_n=200),
        "ABC XYZ Matrix": abc_xyz_matrix(features.inventory),
        "Waste Analysis": waste_analysis(features.inventory),
        "Daily Demand": daily_trend(features.daily_demand),
    }

    logger.info(
        "Analytics complete: %d KPIs, %d summary tables",
        len(kpi_values),
        len(tables),
    )
    return AnalyticsResult(kpi_values=kpi_values, tables=tables)


def write_analytics(result: AnalyticsResult, paths: Paths = PATHS) -> None:
    """Persist KPI results and summary tables."""
    write_csv(result.kpi_frame, paths.exports / "kpi_values.csv")
    write_json(
        {v.kpi.key: v.to_dict() for v in result.kpi_values},
        paths.exports / "kpi_values.json",
    )
    for name, frame in result.tables.items():
        slug = name.lower().replace(" ", "_")
        write_csv(frame, paths.exports / f"{slug}.csv")
