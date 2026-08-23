"""KPI engine.

Every KPI in the platform is defined **once**, here, as a declarative
specification rather than as scattered calculation code. The specification
carries the formula, the business justification, the owner and the direction of
"good", so the KPI catalogue in the documentation is generated from the same
objects that compute the numbers. A definition and its documentation cannot
drift apart if they are the same thing.

``supported`` is the load-bearing field. A KPI that the 21-day observation
window cannot honestly produce is still *defined* here - so the catalogue is
complete and the code path exists for when more history arrives - but it is
marked unsupported and returns ``None`` rather than a misleading number.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import numpy as np
import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


class Direction(StrEnum):
    """Whether a higher value is better, worse, or neutral."""

    HIGHER_IS_BETTER = "higher_is_better"
    LOWER_IS_BETTER = "lower_is_better"
    NEUTRAL = "neutral"


class Domain(StrEnum):
    """Which part of the business a KPI belongs to."""

    FINANCIAL = "Financial"
    INVENTORY = "Inventory"
    SHELF_LIFE = "Shelf Life"
    DEMAND = "Demand"
    SUPPLIER = "Supplier"
    WASTE = "Waste"
    CATEGORY = "Category"
    OPERATIONS = "Operations"


@dataclass(frozen=True)
class KPI:
    """A single, fully documented key performance indicator."""

    key: str
    name: str
    domain: Domain
    unit: str
    formula: str
    definition: str
    why_it_matters: str
    owner: str
    direction: Direction
    compute: Callable[[dict[str, pd.DataFrame]], float | None]
    is_estimated: bool = False
    supported: bool = True
    unsupported_reason: str = ""
    target: float | None = None

    @property
    def display_name(self) -> str:
        """Name with the estimate marker where the value is modelled."""
        return f"{self.name} (est.)" if self.is_estimated else self.name


@dataclass
class KPIValue:
    """A computed KPI result."""

    kpi: KPI
    value: float | None
    formatted: str
    status: str

    def to_dict(self) -> dict[str, Any]:
        """Return a flat, serialisable representation."""
        return {
            "key": self.kpi.key,
            "name": self.kpi.name,
            "domain": self.kpi.domain.value,
            "value": self.value,
            "formatted": self.formatted,
            "unit": self.kpi.unit,
            "direction": self.kpi.direction.value,
            "is_estimated": self.kpi.is_estimated,
            "supported": self.kpi.supported,
            "status": self.status,
            "target": self.kpi.target,
        }


def _format(value: float | None, unit: str) -> str:
    """Render a KPI value for display."""
    if value is None:
        return "n/a"
    if unit == "INR":
        return f"₹{value:,.0f}"
    if unit == "%":
        return f"{value:.1f}%"
    if unit == "count":
        return f"{value:,.0f}"
    if unit == "days":
        return f"{value:.1f} d"
    if unit == "score":
        return f"{value:.1f}"
    return f"{value:,.2f}"


def _status(kpi: KPI, value: float | None) -> str:
    """Classify a value against its target, where one exists."""
    if value is None:
        return "unsupported" if not kpi.supported else "no data"
    if kpi.target is None:
        return "informational"
    if kpi.direction is Direction.HIGHER_IS_BETTER:
        return "on target" if value >= kpi.target else "below target"
    if kpi.direction is Direction.LOWER_IS_BETTER:
        return "on target" if value <= kpi.target else "above target"
    return "informational"


def evaluate(kpi: KPI, data: dict[str, pd.DataFrame]) -> KPIValue:
    """Compute one KPI, returning ``None`` where it is not supported."""
    if not kpi.supported:
        return KPIValue(kpi, None, "insufficient history", "unsupported")

    try:
        value = kpi.compute(data)
    except (KeyError, ZeroDivisionError, ValueError) as exc:
        logger.warning("KPI %s could not be computed: %s", kpi.key, exc)
        return KPIValue(kpi, None, "n/a", "error")

    if value is not None and (
        isinstance(value, float) and (np.isnan(value) or np.isinf(value))
    ):
        value = None

    return KPIValue(kpi, value, _format(value, kpi.unit), _status(kpi, value))


@dataclass
class KPIRegistry:
    """The complete catalogue of KPIs."""

    kpis: list[KPI] = field(default_factory=list)

    def register(self, kpi: KPI) -> KPI:
        """Add a KPI, rejecting duplicate keys."""
        if any(existing.key == kpi.key for existing in self.kpis):
            raise ValueError(f"Duplicate KPI key: {kpi.key}")
        self.kpis.append(kpi)
        return kpi

    def by_domain(self, domain: Domain) -> list[KPI]:
        """All KPIs in one domain."""
        return [k for k in self.kpis if k.domain is domain]

    def evaluate_all(self, data: dict[str, pd.DataFrame]) -> list[KPIValue]:
        """Compute every registered KPI."""
        results = [evaluate(kpi, data) for kpi in self.kpis]
        unsupported = [r for r in results if r.status == "unsupported"]
        errors = [r for r in results if r.status == "error"]
        logger.info(
            "Evaluated %d KPIs: %d computed, %d unsupported, %d errored",
            len(results),
            len(results) - len(unsupported) - len(errors),
            len(unsupported),
            len(errors),
        )
        return results

    def to_frame(self, values: list[KPIValue]) -> pd.DataFrame:
        """Return computed KPIs as a DataFrame."""
        return pd.DataFrame([v.to_dict() for v in values])
