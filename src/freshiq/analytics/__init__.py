"""FreshIQ analytics layer: KPI engine, catalogue and summary tables."""

from freshiq.analytics.catalogue import build_registry
from freshiq.analytics.kpi import KPI, Direction, Domain, KPIRegistry, KPIValue
from freshiq.analytics.pipeline import AnalyticsResult, run_analytics, write_analytics

__all__ = [
    "KPI",
    "KPIRegistry",
    "KPIValue",
    "Domain",
    "Direction",
    "build_registry",
    "AnalyticsResult",
    "run_analytics",
    "write_analytics",
]
