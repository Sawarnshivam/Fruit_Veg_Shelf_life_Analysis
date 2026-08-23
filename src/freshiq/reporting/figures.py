"""Chart generation.

Every figure follows the same rules so the set reads as one system:

* The data's job picks the form. Magnitude comparisons are bars, change over
  time is a line, polarity is a scatter with reference lines.
* Colour is assigned by job: a single sequential hue for magnitude, the reserved
  status palette for state, fixed categorical slots for identity.
* **Never a dual axis.** Two measures on different scales get two charts or a
  scatter, never two y-scales on one plot - that is the single most misleading
  thing a chart can do, because the crossover point is an artefact of the
  scaling choice rather than anything in the data.
* Text wears ink colours; grid and axes stay recessive; labels are selective
  rather than printed on every point.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless rendering - no display needed

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from freshiq.reporting import palette  # noqa: E402
from freshiq.utils.logging_utils import get_logger  # noqa: E402

logger = get_logger(__name__)

FIGURE_DPI = 150


def _style_axes(ax: plt.Axes, title: str, subtitle: str = "") -> None:
    """Apply the shared chart styling: recessive frame, ink text."""
    ax.set_facecolor(palette.SURFACE)
    ax.figure.set_facecolor(palette.SURFACE)

    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(palette.GRID)
        ax.spines[spine].set_linewidth(1)

    ax.tick_params(colors=palette.TEXT_SECONDARY, labelsize=9, length=0)
    ax.grid(axis="both", color=palette.GRID, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)

    ax.set_title(
        title,
        color=palette.TEXT_PRIMARY,
        fontsize=13,
        fontweight="bold",
        loc="left",
        pad=30 if subtitle else 12,
    )
    if subtitle:
        # Sits in the gap opened by the title pad, so the two never collide.
        ax.text(
            0.0,
            1.015,
            subtitle,
            transform=ax.transAxes,
            color=palette.TEXT_SECONDARY,
            fontsize=9.5,
            va="bottom",
        )


def _save(fig: plt.Figure, path: Path) -> Path:
    """Write a figure and close it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=FIGURE_DPI, bbox_inches="tight", facecolor=palette.SURFACE)
    plt.close(fig)
    logger.info("Wrote figure %s", path.name)
    return path


def waste_by_category(summary: pd.DataFrame, output: Path) -> Path:
    """Horizontal bars: estimated waste cost per category.

    Magnitude comparison across a nominal dimension, so bars, sorted by value.
    One sequential hue - the categories are not identities to track across
    charts, they are magnitudes being ranked, so shading by value carries more
    information than eight arbitrary hues would.
    """
    data = summary.sort_values("Estimated_Waste_Cost")
    peak = data["Estimated_Waste_Cost"].max()
    colours = [
        palette.sequential_step(value / peak) for value in data["Estimated_Waste_Cost"]
    ]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars = ax.barh(
        data["Category"],
        data["Estimated_Waste_Cost"],
        color=colours,
        height=0.66,
    )
    # Direct labels on every bar: only ten categories, and the value is the point.
    for bar, value in zip(bars, data["Estimated_Waste_Cost"], strict=True):
        ax.text(
            bar.get_width() + peak * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"₹{value:,.0f}",
            va="center",
            fontsize=9,
            color=palette.TEXT_SECONDARY,
        )

    _style_axes(
        ax,
        "Where waste is concentrated",
        "Estimated waste cost by category — modelled from the price master (A-04/A-05)",
    )
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(
        "Estimated waste cost (₹)", color=palette.TEXT_SECONDARY, fontsize=9.5
    )
    ax.set_xlim(0, peak * 1.18)
    return _save(fig, output)


def expiry_status_breakdown(inventory: pd.DataFrame, output: Path) -> Path:
    """Bars in the reserved status palette, each with its label.

    Status is a state, not an identity, so it uses the status palette. Every bar
    carries a text label, because a status colour must never be the only thing
    communicating severity.
    """
    order = ["Fresh", "Near Expiry", "Critical", "Expired"]
    counts = inventory["Expiry_Status"].value_counts().reindex(order, fill_value=0)

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(
        counts.index,
        counts.to_numpy(),
        color=[palette.EXPIRY_COLOURS[s] for s in counts.index],
        width=0.62,
    )
    for bar, value in zip(bars, counts.to_numpy(), strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + counts.max() * 0.02,
            f"{value:,}",
            ha="center",
            fontsize=10,
            fontweight="bold",
            color=palette.TEXT_PRIMARY,
        )

    _style_axes(
        ax,
        "Stock by expiry state",
        f"{counts['Expired']:,} batches already expired · "
        f"{counts['Critical']:,} need action within 24 hours",
    )
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Batches", color=palette.TEXT_SECONDARY, fontsize=9.5)
    ax.set_ylim(0, counts.max() * 1.12)
    return _save(fig, output)


def fill_rate_vs_waste(summary: pd.DataFrame, output: Path) -> Path:
    """Plot the central trade-off as a quadrant scatter.

    Fill rate and waste rate pull in opposite directions, so they belong on one
    plot with reference lines rather than as two bar charts side by side - the
    question is which categories manage *both*, and only a scatter answers that.

    Deliberately NOT a dual-axis line chart, which is how this comparison is
    usually drawn and is always misleading.
    """
    fig, ax = plt.subplots(figsize=(9, 6.5))

    fill_median = summary["Fill_Rate_Pct"].median()
    waste = summary["Estimated_Waste_Cost"] / summary["Units_Held"]

    ax.scatter(
        summary["Fill_Rate_Pct"],
        waste,
        s=summary["Estimated_Revenue"] / summary["Estimated_Revenue"].max() * 420 + 60,
        color=palette.SERIES[0],
        alpha=0.75,
        edgecolor=palette.SURFACE,
        linewidth=2,  # surface ring on overlap
        zorder=3,
    )
    # Direct labels: ten points, all named. A legend would be worse here.
    ordered = summary.sort_values("Fill_Rate_Pct").reset_index(drop=True)
    for position, row in ordered.iterrows():
        # Alternate above/below so neighbouring points do not overwrite labels.
        offset = 14 if position % 2 == 0 else -20
        ax.annotate(
            row["Category"],
            (row["Fill_Rate_Pct"], row["Estimated_Waste_Cost"] / row["Units_Held"]),
            textcoords="offset points",
            xytext=(0, offset),
            ha="center",
            fontsize=8.5,
            color=palette.TEXT_SECONDARY,
        )

    ax.axvline(fill_median, color=palette.GRID, linewidth=1.5, linestyle="--", zorder=1)
    ax.axhline(
        waste.median(), color=palette.GRID, linewidth=1.5, linestyle="--", zorder=1
    )

    _style_axes(
        ax,
        "The trade-off every category has to manage",
        "Bubble size = estimated revenue · dashed lines = median · "
        "bottom-right is best: high service with low waste",
    )
    # Direction lives on the axes rather than in corner callouts, which kept
    # landing in whichever corner was empty instead of the one they described.
    ax.set_xlabel(
        "Fill rate (%)  →  better service",
        color=palette.TEXT_SECONDARY,
        fontsize=9.5,
    )
    ax.set_ylabel(
        "Estimated waste cost per unit held (₹)  →  worse",
        color=palette.TEXT_SECONDARY,
        fontsize=9.5,
    )
    return _save(fig, output)


def daily_demand_trend(daily: pd.DataFrame, output: Path) -> Path:
    """Daily demand with its 7-day rolling average.

    Two series on one shared y-axis - both are units, so one axis is correct and
    a second would be indefensible. The rolling line deliberately starts on day
    seven rather than being back-filled: a partial average shown under a 7-day
    label would misrepresent the start of the series.
    """
    fig, ax = plt.subplots(figsize=(10, 5.5))

    ax.plot(
        daily["Order_Date"],
        daily["Quantity_Ordered"],
        color=palette.SERIES[0],
        linewidth=2,
        marker="o",
        markersize=4.5,
        label="Daily units ordered",
        zorder=2,
    )
    if (
        "Rolling_7D_Demand" in daily.columns
        and daily["Rolling_7D_Demand"].notna().any()
    ):
        ax.plot(
            daily["Order_Date"],
            daily["Rolling_7D_Demand"],
            color=palette.SERIES[1],
            linewidth=2.5,
            label="7-day rolling average",
            zorder=3,
        )

    _style_axes(
        ax,
        "Daily demand across the observation window",
        "21 days of history — too short for 30-day, month-on-month or seasonal "
        "analysis, which is why none is shown",
    )
    ax.set_ylabel("Units ordered", color=palette.TEXT_SECONDARY, fontsize=9.5)
    ax.grid(axis="x", visible=False)

    # Clear of the rotated date labels below the axis.
    legend = ax.legend(
        frameon=False,
        fontsize=9.5,
        loc="upper left",
        bbox_to_anchor=(0, -0.26),
        ncol=2,
    )
    for text in legend.get_texts():
        text.set_color(palette.TEXT_SECONDARY)

    fig.autofmt_xdate(rotation=45, ha="right")
    return _save(fig, output)


def abc_xyz_heatmap(inventory: pd.DataFrame, output: Path) -> Path:
    """ABC x XYZ planning matrix as a single-hue heatmap.

    Continuous magnitude across two ordered dimensions, so a sequential ramp -
    one hue, light to dark. Never a rainbow: a rainbow implies categories where
    this has an ordering.
    """
    matrix = (
        inventory.pivot_table(
            index="ABC_Class",
            columns="XYZ_Class",
            values="Estimated_Revenue",
            aggfunc="sum",
            observed=True,
        )
        .reindex(index=["A", "B", "C"], columns=["X", "Y", "Z"])
        .fillna(0)
    )

    fig, ax = plt.subplots(figsize=(7, 5.5))
    image = ax.imshow(
        matrix.to_numpy(),
        cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
            "freshiq_blue", palette.SEQUENTIAL
        ),
        aspect="auto",
    )

    peak = matrix.to_numpy().max()
    for row in range(matrix.shape[0]):
        for column in range(matrix.shape[1]):
            value = matrix.to_numpy()[row, column]
            # Ink flips to white only where the fill is dark enough to need it.
            ax.text(
                column,
                row,
                f"₹{value:,.0f}" if value else "—",
                ha="center",
                va="center",
                fontsize=10,
                color="#ffffff" if value > peak * 0.6 else palette.TEXT_PRIMARY,
                fontweight="bold" if value else "400",
            )

    ax.set_xticks(range(len(matrix.columns)), matrix.columns)
    ax.set_yticks(range(len(matrix.index)), matrix.index)
    _style_axes(
        ax,
        "Planning matrix: value against predictability",
        "A/B/C = revenue contribution · X/Y/Z = demand stability · "
        "AZ is where safety stock earns its cost",
    )
    ax.grid(visible=False)

    bar = fig.colorbar(image, ax=ax, shrink=0.75)
    bar.set_label("Estimated revenue (₹)", color=palette.TEXT_SECONDARY, fontsize=9)
    bar.ax.tick_params(colors=palette.TEXT_SECONDARY, labelsize=8)
    bar.outline.set_visible(False)
    return _save(fig, output)


def supplier_quality_distribution(suppliers: pd.DataFrame, output: Path) -> Path:
    """Distribution of supplier quality scores.

    A histogram rather than a mean, because the shape is the finding: a single
    average hides whether the supply base is uniformly mediocre or splits into
    strong and weak groups, and those need completely different responses.
    """
    scores = suppliers["Provider_Quality_Score"].dropna()

    fig, ax = plt.subplots(figsize=(9, 5.5))
    counts, bins, patches = ax.hist(
        scores, bins=24, color=palette.SERIES[0], edgecolor=palette.SURFACE, linewidth=1
    )

    mean_score = scores.mean()
    ax.axvline(mean_score, color=palette.SERIES[1], linewidth=2.5, zorder=3)
    ax.text(
        mean_score,
        counts.max() * 0.95,
        f"  mean {mean_score:.1f}",
        color=palette.SERIES[1],
        fontsize=9.5,
        fontweight="bold",
        va="top",
    )

    _style_axes(
        ax,
        "How supplier quality is distributed",
        f"{len(scores):,} active suppliers scored on sell-through, waste, "
        "fulfilment and freshness",
    )
    ax.set_xlabel("Provider quality score", color=palette.TEXT_SECONDARY, fontsize=9.5)
    ax.set_ylabel("Suppliers", color=palette.TEXT_SECONDARY, fontsize=9.5)
    ax.grid(axis="x", visible=False)
    return _save(fig, output)


def generate_all(
    inventory: pd.DataFrame,
    summary: pd.DataFrame,
    suppliers: pd.DataFrame,
    daily: pd.DataFrame,
    output_dir: Path,
) -> list[Path]:
    """Generate the full figure set."""
    logger.info("Generating figures into %s", output_dir)
    return [
        expiry_status_breakdown(inventory, output_dir / "expiry_status.png"),
        waste_by_category(summary, output_dir / "waste_by_category.png"),
        fill_rate_vs_waste(summary, output_dir / "fill_rate_vs_waste.png"),
        daily_demand_trend(daily, output_dir / "daily_demand_trend.png"),
        abc_xyz_heatmap(inventory, output_dir / "abc_xyz_matrix.png"),
        supplier_quality_distribution(suppliers, output_dir / "supplier_quality.png"),
    ]
