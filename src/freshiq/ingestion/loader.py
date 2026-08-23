"""Load the four raw source datasets.

The loader performs **no** transformation. Its only jobs are to locate the
files, read them as raw strings, and hand back a typed container so that
downstream code never passes bare DataFrames around by positional convention.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pandas as pd

from freshiq.config.paths import PATHS, Paths
from freshiq.utils.io_utils import read_csv
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class RawDatasets:
    """Typed container for the four untouched source tables."""

    providers: pd.DataFrame
    receivers: pd.DataFrame
    food_listings: pd.DataFrame
    claims: pd.DataFrame

    def items(self) -> Iterator[tuple[str, pd.DataFrame]]:
        """Iterate ``(logical_name, frame)`` in dependency order."""
        yield "providers", self.providers
        yield "receivers", self.receivers
        yield "food_listings", self.food_listings
        yield "claims", self.claims

    @property
    def row_counts(self) -> dict[str, int]:
        """Row count per logical dataset name."""
        return {name: len(frame) for name, frame in self.items()}


def load_raw_datasets(paths: Paths = PATHS) -> RawDatasets:
    """Read all four source CSVs from ``data/raw``.

    Every column is read as ``str`` so that the profiler observes the data
    exactly as it appears on disk.
    """
    logger.info("Loading raw datasets from %s", paths.raw)
    frames = {name: read_csv(path) for name, path in paths.raw_files.items()}
    datasets = RawDatasets(**frames)
    logger.info("Loaded raw datasets: %s", datasets.row_counts)
    return datasets
