"""Chart palette.

A single validated palette, defined once so every figure in the project reads as
one system. The categorical slots are assigned in fixed order and never cycled -
colour follows the entity, not its rank, so a filtered chart never repaints the
series that survive.

The categorical subset used here (slots 1-3) was validated on all pairs: worst
CVD separation ΔE 9.2, worst normal-vision ΔE 24.0, both clear of the floors.
Slot 3 (aqua) sits below 3:1 against the light surface, so any chart using it
ships visible direct labels rather than relying on the fill alone.

Status colours are fixed and never themed. They are never reused as a series
colour, and they always appear with a text label - a status colour must never
carry meaning by hue alone.
"""

from __future__ import annotations

from typing import Final

#: Chart surface and ink. Text always wears ink, never a series colour.
SURFACE: Final[str] = "#fcfcfb"
TEXT_PRIMARY: Final[str] = "#0b0b0b"
TEXT_SECONDARY: Final[str] = "#52514e"
TEXT_MUTED: Final[str] = "#8a8880"
GRID: Final[str] = "#e6e5e1"

#: Categorical slots, assigned in this fixed order.
SERIES: Final[tuple[str, ...]] = ("#2a78d6", "#eb6834", "#1baf7a")

#: Single-hue sequential ramp (blue), light to dark, for magnitude encoding.
SEQUENTIAL: Final[tuple[str, ...]] = (
    "#cde2fb",
    "#b7d3f6",
    "#9ec5f4",
    "#86b6ef",
    "#6da7ec",
    "#5598e7",
    "#3987e5",
    "#2a78d6",
    "#256abf",
    "#1c5cab",
)

#: Reserved status palette. Always paired with a text label.
STATUS: Final[dict[str, str]] = {
    "good": "#0ca30c",
    "warning": "#fab219",
    "serious": "#ec835a",
    "critical": "#d03b3b",
}

#: Expiry status maps onto the status palette by severity, not by hue choice.
EXPIRY_COLOURS: Final[dict[str, str]] = {
    "Fresh": STATUS["good"],
    "Near Expiry": STATUS["warning"],
    "Critical": STATUS["serious"],
    "Expired": STATUS["critical"],
}

WASTE_RISK_COLOURS: Final[dict[str, str]] = {
    "Low": STATUS["good"],
    "Medium": STATUS["warning"],
    "High": STATUS["serious"],
    "Critical": STATUS["critical"],
}


def sequential_step(fraction: float) -> str:
    """Return a sequential ramp step for a 0-1 magnitude."""
    index = int(round(max(0.0, min(1.0, fraction)) * (len(SEQUENTIAL) - 1)))
    return SEQUENTIAL[index]
