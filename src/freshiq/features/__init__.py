"""FreshIQ feature engineering layer.

Turns cleaned tables into analytics-ready features: inventory position,
shelf-life and freshness, demand rates and rolling windows, ABC/XYZ
classification, replenishment recommendations, estimated financials, supplier
quality and the composite Business Health Score.
"""

from freshiq.features.pipeline import (
    FeatureDatasets,
    run_feature_pipeline,
    write_feature_datasets,
)

__all__ = ["FeatureDatasets", "run_feature_pipeline", "write_feature_datasets"]
