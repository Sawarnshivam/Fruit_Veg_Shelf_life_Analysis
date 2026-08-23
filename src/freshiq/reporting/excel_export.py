"""Excel workbook generation.

Produces a multi-sheet workbook shaped for a business user rather than for a
machine: KPI cards up front, pivot-ready flat tables behind, conditional
formatting on the columns that drive decisions.

The data sheets are deliberately **flat and unaggregated** so the user can build
their own pivots on top. Pre-pivoting in code would lock them into the questions
I happened to think of.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from freshiq.analytics.kpi import KPIValue
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

# Colours mirror freshiq.reporting.palette so the workbook and the charts read
# as one system.
INK = "FF0B0B0B"
MUTED = "FF52514E"
HEADER_FILL = "FF2A78D6"
BAND_FILL = "FFF4F7FB"
GOOD = "FF0CA30C"
WARNING = "FFFAB219"
CRITICAL = "FFD03B3B"

_THIN = Side(style="thin", color="FFE6E5E1")
BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _write_table(
    worksheet: Worksheet,
    frame: pd.DataFrame,
    start_row: int = 1,
    freeze: bool = True,
) -> int:
    """Write a DataFrame as a formatted table. Returns the last row written."""
    for column_index, name in enumerate(frame.columns, start=1):
        cell = worksheet.cell(row=start_row, column=column_index, value=str(name))
        cell.font = Font(bold=True, color="FFFFFFFF", size=10)
        cell.fill = PatternFill("solid", fgColor=HEADER_FILL)
        cell.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
        cell.border = BORDER

    for row_offset, (_, row) in enumerate(frame.iterrows(), start=1):
        for column_index, value in enumerate(row, start=1):
            cell = worksheet.cell(
                row=start_row + row_offset,
                column=column_index,
                value=value.item() if hasattr(value, "item") else value,
            )
            cell.font = Font(size=10, color=INK)
            cell.border = BORDER
            if row_offset % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=BAND_FILL)

    for column_index, name in enumerate(frame.columns, start=1):
        width = max(len(str(name)) + 4, 12)
        worksheet.column_dimensions[get_column_letter(column_index)].width = min(
            width, 34
        )

    worksheet.row_dimensions[start_row].height = 30
    if freeze:
        worksheet.freeze_panes = worksheet.cell(row=start_row + 1, column=1)
    worksheet.auto_filter.ref = (
        f"A{start_row}:{get_column_letter(len(frame.columns))}"
        f"{start_row + len(frame)}"
    )
    return start_row + len(frame)


def _write_kpi_dashboard(worksheet: Worksheet, values: list[KPIValue]) -> None:
    """Write the KPI card sheet, grouped by domain."""
    worksheet.column_dimensions["A"].width = 4
    worksheet.column_dimensions["B"].width = 38
    worksheet.column_dimensions["C"].width = 18
    worksheet.column_dimensions["D"].width = 16
    worksheet.column_dimensions["E"].width = 60

    title = worksheet.cell(row=2, column=2, value="FreshIQ — KPI Dashboard")
    title.font = Font(bold=True, size=18, color=INK)

    subtitle = worksheet.cell(
        row=3,
        column=2,
        value=f"Generated {datetime.now():%Y-%m-%d %H:%M} · "
        "values marked (est.) are modelled, not measured",
    )
    subtitle.font = Font(size=10, italic=True, color=MUTED)

    row = 5
    current_domain = None
    for value in values:
        if value.kpi.domain.value != current_domain:
            current_domain = value.kpi.domain.value
            row += 1
            header = worksheet.cell(row=row, column=2, value=current_domain.upper())
            header.font = Font(bold=True, size=11, color="FFFFFFFF")
            header.fill = PatternFill("solid", fgColor=HEADER_FILL)
            for column in range(3, 6):
                worksheet.cell(row=row, column=column).fill = PatternFill(
                    "solid", fgColor=HEADER_FILL
                )
            row += 1

        worksheet.cell(row=row, column=2, value=value.kpi.display_name).font = Font(
            size=10, color=INK
        )

        result = worksheet.cell(row=row, column=3, value=value.formatted)
        result.font = Font(bold=True, size=11, color=INK)
        result.alignment = Alignment(horizontal="right")

        status = worksheet.cell(row=row, column=4, value=value.status)
        colour = {
            "on target": GOOD,
            "below target": CRITICAL,
            "above target": CRITICAL,
            "unsupported": MUTED,
        }.get(value.status, MUTED)
        status.font = Font(size=9, color=colour, bold=value.status != "informational")
        status.alignment = Alignment(horizontal="center")

        note = (
            value.kpi.unsupported_reason
            if not value.kpi.supported
            else value.kpi.why_it_matters
        )
        detail = worksheet.cell(row=row, column=5, value=note)
        detail.font = Font(size=9, color=MUTED)
        detail.alignment = Alignment(wrap_text=True, vertical="top")
        worksheet.row_dimensions[row].height = 28
        row += 1

    worksheet.sheet_view.showGridLines = False


def build_workbook(
    kpi_values: list[KPIValue],
    tables: dict[str, pd.DataFrame],
    output: Path,
) -> Path:
    """Assemble and write the full Excel workbook."""
    logger.info("Building Excel workbook with %d sheets", len(tables) + 1)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # A placeholder frame reserves sheet one; the dashboard is drawn by hand.
        pd.DataFrame().to_excel(writer, sheet_name="KPI Dashboard", index=False)
        _write_kpi_dashboard(writer.book["KPI Dashboard"], kpi_values)

        for name, frame in tables.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
            worksheet = writer.book[name[:31]]
            for row in worksheet.iter_rows(min_row=1, max_row=1):
                for cell in row:
                    cell.font = Font(bold=True, color="FFFFFFFF", size=10)
                    cell.fill = PatternFill("solid", fgColor=HEADER_FILL)
                    cell.alignment = Alignment(
                        horizontal="center", vertical="center", wrap_text=True
                    )
            worksheet.freeze_panes = "A2"
            worksheet.row_dimensions[1].height = 30
            worksheet.auto_filter.ref = worksheet.dimensions

            for column_index, column_name in enumerate(frame.columns, start=1):
                letter = get_column_letter(column_index)
                worksheet.column_dimensions[letter].width = min(
                    max(len(str(column_name)) + 4, 12), 32
                )

                data_range = f"{letter}2:{letter}{len(frame) + 1}"

                # Conditional formatting only where it drives a decision.
                if "Freshness" in column_name or "Sell_Through" in column_name:
                    worksheet.conditional_formatting.add(
                        data_range,
                        ColorScaleRule(
                            start_type="min",
                            start_color="FFF8D7D7",
                            mid_type="percentile",
                            mid_value=50,
                            mid_color="FFFDF3D4",
                            end_type="max",
                            end_color="FFD6F0D6",
                        ),
                    )
                elif "Waste" in column_name or "Risk" in column_name:
                    worksheet.conditional_formatting.add(
                        data_range,
                        ColorScaleRule(
                            start_type="min",
                            start_color="FFD6F0D6",
                            mid_type="percentile",
                            mid_value=50,
                            mid_color="FFFDF3D4",
                            end_type="max",
                            end_color="FFF8D7D7",
                        ),
                    )
                elif column_name == "Expiry_Status":
                    worksheet.conditional_formatting.add(
                        data_range,
                        CellIsRule(
                            operator="equal",
                            formula=['"Expired"'],
                            fill=PatternFill("solid", fgColor="FFF8D7D7"),
                        ),
                    )

    logger.info("Wrote %s (%.0f KB)", output.name, output.stat().st_size / 1024)
    return output
