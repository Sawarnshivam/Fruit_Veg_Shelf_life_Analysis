"""FreshIQ - Fresh Produce Inventory & Shelf-Life Analytics.

A production-grade analytics platform that reinterprets a food-redistribution
dataset as a quick-commerce fresh-produce supply chain (Flipkart Minutes style).

Layers
------
``freshiq.config``      Central configuration, paths and business constants.
``freshiq.utils``       Cross-cutting concerns: logging, validation, IO helpers.
``freshiq.ingestion``   Raw data loading and data profiling.
``freshiq.cleaning``    Deterministic, auditable cleaning transformations.
``freshiq.features``    Business feature engineering.
``freshiq.analytics``   KPI computation and aggregate/summary tables.
``freshiq.reporting``   Excel / chart / markdown report generation.
"""

__version__ = "0.1.0"
__author__ = "FreshIQ Analytics Engineering"

__all__ = ["__version__", "__author__"]
