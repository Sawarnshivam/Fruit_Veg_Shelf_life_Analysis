"""Derived geography hierarchy.

Profiling found two geography problems that make the raw columns unusable for
reporting:

* Supplier city has 963 distinct values across 1,000 suppliers - roughly one
  city per supplier, so grouping by it returns one row per supplier.
* Demand-node city overlaps supplier city on only 5.7% of records. Read
  literally, 94.3% of orders cross a city boundary, which is impossible in a
  ten-minute delivery model.

The resolution (assumption A-17) treats the **supply side as authoritative** and
derives a Dark Store / Zone / Region hierarchy from supplier city. Demand-node
city is kept as a descriptive attribute and never used as a fulfilment location.

The assignment is a structural convenience for reporting, not a claim about real
catchments - `docs/05_assumptions.md` L-04 states this explicitly.

**Determinism matters here.** Python's built-in ``hash()`` is salted per process,
so using it would silently reassign cities to zones on every run and change
every regional number between executions. ``hashlib`` is stable across
processes, machines and Python versions.
"""

from __future__ import annotations

import hashlib

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Regions of the operating footprint.
REGIONS: tuple[str, ...] = ("North", "South", "East", "West")

#: Zones per region, giving 4 x 4 = 16 zones.
ZONES_PER_REGION: int = 4

#: Dark stores per zone, giving 64 catchments across 963 cities - roughly 15
#: cities per dark store, which is a reportable grain.
STORES_PER_ZONE: int = 4


def _stable_hash(value: str) -> int:
    """Return a process-stable integer hash of a string."""
    digest = hashlib.md5(value.strip().lower().encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def assign_geography(city: str) -> tuple[str, str, str]:
    """Map a city deterministically to (region, zone, dark store)."""
    key = _stable_hash(city)

    region = REGIONS[key % len(REGIONS)]
    zone_index = (key // len(REGIONS)) % ZONES_PER_REGION
    store_index = (key // (len(REGIONS) * ZONES_PER_REGION)) % STORES_PER_ZONE

    zone = f"{region}-Z{zone_index + 1}"
    dark_store = f"DS-{zone}-{store_index + 1:02d}"
    return region, zone, dark_store


def add_geography_hierarchy(
    frame: pd.DataFrame, table: str, column: str, log: TransformationLog
) -> pd.DataFrame:
    """Attach Region / Zone / Dark_Store derived from a city column."""
    result = frame.copy()
    assignments = (
        result[column].astype("string").fillna("UNKNOWN").map(assign_geography)
    )

    result["Region"] = pd.array([a[0] for a in assignments], dtype="string")
    result["Zone"] = pd.array([a[1] for a in assignments], dtype="string")
    result["Dark_Store"] = pd.array([a[2] for a in assignments], dtype="string")

    log.record(
        rule_id="C-12",
        table=table,
        column=column,
        rule="Derive Region / Zone / Dark_Store hierarchy",
        rows_in=len(result),
        rows_affected=len(result),
        assumption_id="A-17",
        note=(
            f"{result[column].nunique()} cities mapped to "
            f"{result['Dark_Store'].nunique()} dark stores, "
            f"{result['Zone'].nunique()} zones, {result['Region'].nunique()} "
            "regions. Deterministic (hashlib), reproducible across runs."
        ),
    )
    return result
