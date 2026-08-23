"""Business configuration for FreshIQ.

Every constant in this module is a **business assumption**. The source data
carries no price, cost, shelf-life or geography-hierarchy information, so those
dimensions must be supplied externally. They are centralised here (rather than
scattered through the code) so that a business user can challenge, tune and
version them without touching a single line of logic.

Assumption identifiers (``A-xx``) are cross-referenced in
``docs/05_assumptions.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Final

# ---------------------------------------------------------------------------
# A-01 :: SKU taxonomy
# ---------------------------------------------------------------------------
# The raw ``Food_Name`` column holds ten generic food classes, not SKUs. In a
# quick-commerce context these are read as *merchandising categories*. Each is
# assigned to a temperature regime, because temperature regime - not food type -
# is what actually drives shelf life, wastage and replenishment cadence.
#
# Regimes:  FRESH   = ambient-perishable, 1-5 day life  (fruit, veg)
#           CHILLED = 0-4 degC cold chain, 2-8 day life (dairy, meat, seafood)
#           AMBIENT = dry grocery, 3-12 month life      (rice, pasta)


@dataclass(frozen=True)
class CategorySpec:
    """Merchandising and supply-chain profile for one produce category."""

    category: str
    department: str
    temperature_regime: str
    shelf_life_days: int  # A-02: total saleable life from intake
    near_expiry_days: int  # A-03: markdown trigger window
    unit_price_inr: float  # A-04: average selling price per unit
    gross_margin_pct: float  # A-05: category gross margin
    is_perishable: bool

    @property
    def unit_cost_inr(self) -> float:
        """Return landed cost per unit implied by ASP and gross margin."""
        return round(self.unit_price_inr * (1.0 - self.gross_margin_pct), 2)


#: Food_Name (raw) -> category specification.
CATEGORY_SPECS: Final[dict[str, CategorySpec]] = {
    "Fruits": CategorySpec(
        "Fresh Fruits", "Fruits & Vegetables", "FRESH", 5, 2, 60.0, 0.22, True
    ),
    "Vegetables": CategorySpec(
        "Fresh Vegetables", "Fruits & Vegetables", "FRESH", 4, 1, 35.0, 0.25, True
    ),
    "Salad": CategorySpec(
        "Cut & Ready-to-Eat", "Fruits & Vegetables", "CHILLED", 2, 1, 45.0, 0.35, True
    ),
    "Dairy": CategorySpec(
        "Dairy & Chilled", "Dairy & Eggs", "CHILLED", 7, 2, 55.0, 0.18, True
    ),
    "Bread": CategorySpec("Bakery", "Bakery", "FRESH", 3, 1, 40.0, 0.30, True),
    "Chicken": CategorySpec(
        "Poultry", "Meat & Seafood", "CHILLED", 2, 1, 180.0, 0.20, True
    ),
    "Fish": CategorySpec(
        "Seafood", "Meat & Seafood", "CHILLED", 2, 1, 220.0, 0.24, True
    ),
    "Soup": CategorySpec(
        "Ready-to-Cook", "Packaged Fresh", "CHILLED", 5, 2, 70.0, 0.32, True
    ),
    "Rice": CategorySpec(
        "Staples - Rice", "Staples", "AMBIENT", 180, 30, 65.0, 0.12, False
    ),
    "Pasta": CategorySpec(
        "Staples - Pasta", "Staples", "AMBIENT", 270, 45, 90.0, 0.15, False
    ),
}


# ---------------------------------------------------------------------------
# A-06 :: Controlled vocabularies
# ---------------------------------------------------------------------------
#: Canonical claim (order) statuses found in ``claims_data.csv``.
CLAIM_STATUSES: Final[tuple[str, ...]] = ("Completed", "Pending", "Cancelled")

#: Statuses that represent realised demand (revenue recognised).
FULFILLED_STATUSES: Final[tuple[str, ...]] = ("Completed",)

#: Statuses that represent lost demand (revenue forgone).
LOST_STATUSES: Final[tuple[str, ...]] = ("Cancelled",)

#: Supplier archetypes, mapped to the quick-commerce sourcing model.
PROVIDER_TYPE_MAP: Final[dict[str, str]] = {
    "Supermarket": "Modern Trade Partner",
    "Grocery Store": "Local Kirana Partner",
    "Restaurant": "Prepared-Food Vendor",
    "Catering Service": "Bulk Kitchen Vendor",
}

#: Demand-side archetypes, mapped to the quick-commerce demand model.
RECEIVER_TYPE_MAP: Final[dict[str, str]] = {
    "NGO": "Institutional Bulk Buyer",
    "Charity": "Community Bulk Buyer",
    "Shelter": "Dark Store Replenishment",
    "Individual": "Retail Consumer",
}


# ---------------------------------------------------------------------------
# Analytical thresholds
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Settings:
    """Tunable analytical parameters. Frozen: change here, rerun the pipeline."""

    # A-07: the reporting "today". The dataset is a fixed historical extract, so
    # an anchored as-of date keeps every run reproducible. It is set to the last
    # observed claim date rather than the wall clock.
    as_of_date: date = date(2025, 3, 21)

    # A-08: ABC classification cut-offs on cumulative revenue contribution.
    abc_a_threshold: float = 0.70
    abc_b_threshold: float = 0.90

    # A-09: XYZ classification cut-offs on coefficient of variation of demand.
    xyz_x_threshold: float = 0.50
    xyz_y_threshold: float = 1.00

    # A-10: service-level target used for safety-stock (z-score for 95%).
    service_level_z: float = 1.65
    target_fill_rate: float = 0.95

    # A-11: replenishment lead time in days, by temperature regime.
    lead_time_days: dict[str, int] = field(
        default_factory=lambda: {"FRESH": 1, "CHILLED": 1, "AMBIENT": 3}
    )

    # A-12: rolling demand windows (days).
    rolling_windows: tuple[int, ...] = (3, 7, 14, 30)

    # A-13: movement classification - claims per listing over the window.
    fast_moving_min_claims: int = 2
    slow_moving_max_claims: int = 0

    # A-14: currency and locale for all monetary reporting.
    currency: str = "INR"
    currency_symbol: str = "₹"

    # A-15: Business Health Score component weights (must sum to 1.0).
    health_weights: dict[str, float] = field(
        default_factory=lambda: {
            "fill_rate": 0.30,
            "waste_rate_inverse": 0.30,
            "freshness": 0.20,
            "supplier_quality": 0.20,
        }
    )

    def __post_init__(self) -> None:
        """Validate that the health-score weights form a proper weighting."""
        total = round(sum(self.health_weights.values()), 6)
        if total != 1.0:
            raise ValueError(
                f"health_weights must sum to 1.0, got {total}. "
                "Business Health Score would be un-interpretable."
            )


#: Module-level singleton used throughout the codebase.
SETTINGS = Settings()
