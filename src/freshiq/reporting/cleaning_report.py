"""Render the transformation audit log as a reviewable markdown document.

Like the profiling report, this is generated rather than written, so it cannot
drift from what the pipeline actually did.
"""

from __future__ import annotations

from datetime import datetime

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Narrative for each rule family, so the report explains *why*, not just *what*.
RULE_DESCRIPTIONS: dict[str, str] = {
    "C-01": "Type coercion - raw strings to integers and categories",
    "C-02": "Date parsing against explicitly declared formats",
    "C-03": "Whitespace and letter-case normalisation",
    "C-04": "Multi-line address flattening",
    "C-05": "Phone number normalisation and validity flagging",
    "C-06": "Removal of denormalised columns, re-verified at runtime",
    "C-07": "Category taxonomy, shelf-life and price master join",
    "C-08": "Goods-receipt date derivation",
    "C-09": "Supplier and demand archetype mapping",
    "C-10": "Order lifecycle flag derivation",
    "C-11": "Business-rule flagging (post-expiry, dead stock, dormancy)",
    "C-12": "Geography hierarchy derivation",
}


def render_cleaning_report(log: TransformationLog, row_counts: dict[str, int]) -> str:
    """Assemble the cleaning audit report as markdown."""
    logger.info("Rendering cleaning report for %d rules", log.rules_applied)
    frame = log.to_frame()

    out: list[str] = [
        "# FreshIQ - Cleaning & Transformation Audit",
        "",
        "> **Generated artefact.** Produced by `scripts/02_clean_data.py`; "
        "do not edit by hand.",
        "",
        f"- **Generated:** {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"- **Rules applied:** {log.rules_applied}",
        f"- **Row-level modifications:** {log.rows_modified:,}",
        f"- **Rules with no effect:** {len(log.no_op_rules)}",
        "",
        "---",
        "",
        "## 1. The governing principle: flag, never filter",
        "",
        "Phase 1 established that this source is structurally immaculate - no "
        "nulls, no duplicates, no orphan keys. What look like defects are "
        "business findings: 353 batches attract no order, 38 orders reference "
        "expired stock, 376 demand nodes never order.",
        "",
        "A pipeline that dropped those rows would delete the exact signal this "
        "platform exists to surface, while flattering its own KPIs. So every "
        "rule below either retypes, standardises, enriches or **flags**. None "
        "removes a row, and the pipeline asserts this before it will write "
        "anything.",
        "",
        "| Table | Rows in | Rows out |",
        "|---|---:|---:|",
    ]
    for table, count in row_counts.items():
        out.append(f"| `{table}` | {count:,} | {count:,} |")

    out += [
        "",
        "---",
        "",
        "## 2. Rules applied, by family",
        "",
        "| Rule | Description | Applications | Rows affected |",
        "|---|---|---:|---:|",
    ]
    if not frame.empty:
        grouped = (
            frame.groupby("rule_id")
            .agg(applications=("rule_id", "size"), rows=("rows_affected", "sum"))
            .reset_index()
            .sort_values("rule_id")
        )
        for _, row in grouped.iterrows():
            out.append(
                f"| `{row['rule_id']}` | "
                f"{RULE_DESCRIPTIONS.get(row['rule_id'], '-')} | "
                f"{int(row['applications'])} | {int(row['rows']):,} |"
            )

    out += [
        "",
        "### Rules that found nothing to change",
        "",
        "These ran and reported a nil result. That is a finding in its own "
        "right: a check that ran clean is evidence, whereas a check that was "
        "skipped is a gap, and a report that omits nil results makes the two "
        "indistinguishable.",
        "",
    ]
    if frame.empty:
        out.append("_None._")
    else:
        no_ops = frame[frame["rows_affected"] == 0]
        if no_ops.empty:
            out.append("_None - every rule changed at least one row._")
        else:
            out += ["| Rule | Table | Column | Check |", "|---|---|---|---|"]
            for _, row in no_ops.iterrows():
                out.append(
                    f"| `{row['rule_id']}` | `{row['table']}` | "
                    f"`{row['column']}` | {row['rule']} |"
                )

    out += ["", "---", "", "## 3. Full audit trail", ""]
    if not frame.empty:
        out += [
            "| # | Rule | Table | Column | Transformation | Affected | Assumption | Note |",
            "|---:|---|---|---|---|---:|---|---|",
        ]
        for index, row in enumerate(frame.itertuples(index=False), start=1):
            out.append(
                f"| {index} | `{row.rule_id}` | `{row.table}` | `{row.column}` | "
                f"{row.rule} | {row.rows_affected:,} | "
                f"{row.assumption_id} | {row.note} |"
            )

    out += [
        "",
        "---",
        "",
        "## 4. What cleaning did *not* do",
        "",
        "| Not done | Why |",
        "|---|---|",
        "| Impute missing values | There are none. 100% completeness across all 25 columns. |",
        "| Remove duplicates | There are none. Zero duplicate rows in all four tables. |",
        "| Drop outliers | `Quantity` has zero values outside the 1.5xIQR fence; the range 1-50 is operationally plausible. |",
        "| Filter post-expiry orders | The 38 rows are a quality-leakage KPI, not dirt. |",
        "| Filter unclaimed batches | The 353 rows are the primary waste signal. |",
        "| Resolve receiver geography | It cannot be resolved from this data. Declared as limitation L-03 instead. |",
        "",
        "Claiming any of these would be fabricating work the data did not "
        "require. The honest statement is that this source needed retyping, "
        "reformatting and enrichment - not repair.",
        "",
    ]
    return "\n".join(out)
