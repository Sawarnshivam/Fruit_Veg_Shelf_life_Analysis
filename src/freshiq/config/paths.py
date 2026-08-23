"""Filesystem path registry.

Every path used anywhere in FreshIQ is resolved through this single module so
that the project is relocatable and testable. Nothing else in the codebase is
allowed to hard-code a directory name.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def _project_root() -> Path:
    """Return the repository root (the directory that contains ``src/``).

    Resolved relative to this file rather than to the current working
    directory, so scripts behave identically regardless of where they are
    invoked from.
    """
    return Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class Paths:
    """Immutable registry of project directories and canonical file names."""

    root: Path = field(default_factory=_project_root)

    # -- directories --------------------------------------------------------
    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def raw(self) -> Path:
        """Immutable source-of-truth CSVs. Never written to by the pipeline."""
        return self.data / "raw"

    @property
    def interim(self) -> Path:
        """Cleaned-but-not-yet-enriched datasets."""
        return self.data / "interim"

    @property
    def processed(self) -> Path:
        """Analytics-ready datasets including engineered features."""
        return self.data / "processed"

    @property
    def exports(self) -> Path:
        """Consumption-layer extracts (Power BI / Excel feeds)."""
        return self.data / "exports"

    @property
    def sql(self) -> Path:
        return self.root / "sql"

    @property
    def docs(self) -> Path:
        return self.root / "docs"

    @property
    def diagrams(self) -> Path:
        return self.docs / "diagrams"

    @property
    def reports(self) -> Path:
        return self.root / "reports"

    @property
    def profiling(self) -> Path:
        return self.reports / "profiling"

    @property
    def figures(self) -> Path:
        return self.reports / "figures"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    # -- canonical raw files ------------------------------------------------
    @property
    def raw_providers(self) -> Path:
        return self.raw / "providers_data.csv"

    @property
    def raw_receivers(self) -> Path:
        return self.raw / "receivers_data.csv"

    @property
    def raw_food_listings(self) -> Path:
        return self.raw / "food_listings_data.csv"

    @property
    def raw_claims(self) -> Path:
        return self.raw / "claims_data.csv"

    @property
    def raw_files(self) -> dict[str, Path]:
        """Logical dataset name -> raw CSV path."""
        return {
            "providers": self.raw_providers,
            "receivers": self.raw_receivers,
            "food_listings": self.raw_food_listings,
            "claims": self.raw_claims,
        }

    def ensure_directories(self) -> None:
        """Create every writable output directory if it does not exist.

        Raw data is intentionally excluded: a missing raw directory is a real
        error that should surface loudly rather than be silently created.
        """
        for directory in (
            self.interim,
            self.processed,
            self.exports,
            self.profiling,
            self.figures,
            self.logs,
            self.diagrams,
        ):
            directory.mkdir(parents=True, exist_ok=True)


#: Module-level singleton used throughout the codebase.
PATHS = Paths()
