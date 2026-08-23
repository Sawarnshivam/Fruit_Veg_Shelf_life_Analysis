"""Transformation audit log.

Every cleaning rule records what it did to which table and column, how many
rows it touched, and which assumption (if any) authorised it. The log is the
answer to the only question that matters when someone challenges a number on a
dashboard: *what exactly happened to this data between the CSV and the chart?*

One rule is non-obvious and deliberate: **rules that affect zero rows still
log**. "We checked for whitespace defects and found none" is a finding. Omitting
it makes a check that ran indistinguishable from a check that never existed,
which is exactly the ambiguity an audit log exists to remove.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class TransformationRecord:
    """One applied cleaning rule."""

    rule_id: str
    table: str
    column: str
    rule: str
    rows_in: int
    rows_affected: int
    rows_out: int
    assumption_id: str
    note: str

    @property
    def changed_row_count(self) -> bool:
        """True when the rule added or removed rows.

        In this pipeline it should always be False: cleaning flags and enriches,
        it never filters.
        """
        return self.rows_in != self.rows_out

    def to_dict(self) -> dict[str, Any]:
        """Return the record as a plain dictionary."""
        return asdict(self)


@dataclass
class TransformationLog:
    """Ordered collection of applied transformations."""

    records: list[TransformationRecord] = field(default_factory=list)

    def record(
        self,
        rule_id: str,
        table: str,
        rule: str,
        rows_in: int,
        rows_affected: int,
        rows_out: int | None = None,
        column: str = "-",
        assumption_id: str = "-",
        note: str = "",
    ) -> TransformationRecord:
        """Append a transformation record and log it.

        ``rows_out`` defaults to ``rows_in`` because the overwhelming majority
        of rules here transform in place. A rule that genuinely changes the row
        count must say so explicitly, which makes such a change impossible to
        introduce by accident.
        """
        entry = TransformationRecord(
            rule_id=rule_id,
            table=table,
            column=column,
            rule=rule,
            rows_in=rows_in,
            rows_affected=rows_affected,
            rows_out=rows_in if rows_out is None else rows_out,
            assumption_id=assumption_id,
            note=note,
        )
        self.records.append(entry)

        logger.info(
            "%s | %-14s | %-22s | %4d/%4d rows affected%s",
            entry.rule_id,
            entry.table,
            entry.column,
            entry.rows_affected,
            entry.rows_in,
            f" | {entry.assumption_id}" if entry.assumption_id != "-" else "",
        )
        if entry.changed_row_count:
            logger.warning(
                "%s changed the row count of %s from %d to %d. Cleaning in this "
                "pipeline must never drop rows - the 'defects' in this dataset "
                "are business findings.",
                entry.rule_id,
                entry.table,
                entry.rows_in,
                entry.rows_out,
            )
        return entry

    def to_frame(self) -> pd.DataFrame:
        """Return the log as a DataFrame for export."""
        if not self.records:
            return pd.DataFrame(
                columns=[
                    "rule_id",
                    "table",
                    "column",
                    "rule",
                    "rows_in",
                    "rows_affected",
                    "rows_out",
                    "assumption_id",
                    "note",
                ]
            )
        return pd.DataFrame([r.to_dict() for r in self.records])

    @property
    def rules_applied(self) -> int:
        """Number of rules recorded."""
        return len(self.records)

    @property
    def rows_modified(self) -> int:
        """Total row-level modifications across all rules."""
        return sum(r.rows_affected for r in self.records)

    @property
    def no_op_rules(self) -> list[str]:
        """Rules that ran but found nothing to change.

        Surfaced explicitly: a clean result is evidence, not silence.
        """
        return [r.rule_id for r in self.records if r.rows_affected == 0]

    def assert_no_rows_lost(self) -> None:
        """Raise if any rule changed a table's row count.

        Raises
        ------
        ValueError
            If any recorded rule added or removed rows.

        """
        offenders = [r for r in self.records if r.changed_row_count]
        if offenders:
            detail = ", ".join(
                f"{r.rule_id} on {r.table} ({r.rows_in} -> {r.rows_out})"
                for r in offenders
            )
            raise ValueError(f"Cleaning rules changed row counts: {detail}")
