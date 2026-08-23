"""FreshIQ cleaning layer.

Deterministic, auditable transformations that turn the raw extract into
analytics-ready tables. Every rule logs what it did; no rule ever drops a row.
"""

from freshiq.cleaning.audit import TransformationLog, TransformationRecord
from freshiq.cleaning.pipeline import (
    CleanedDatasets,
    run_cleaning_pipeline,
    write_cleaned_datasets,
)

__all__ = [
    "TransformationLog",
    "TransformationRecord",
    "CleanedDatasets",
    "run_cleaning_pipeline",
    "write_cleaned_datasets",
]
