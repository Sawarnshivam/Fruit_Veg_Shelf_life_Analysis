"""Render the SQL query library as a browsable markdown catalogue."""

from __future__ import annotations

from datetime import datetime

from freshiq.database.query_runner import QueryResult
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def render_query_catalogue(results: list[QueryResult]) -> str:
    """Assemble the query catalogue, including live result previews."""
    logger.info("Rendering catalogue for %d queries", len(results))
    succeeded = [r for r in results if r.succeeded]

    out: list[str] = [
        "# FreshIQ - SQL Query Catalogue",
        "",
        "> **Generated artefact.** Produced by `scripts/05_run_sql_queries.py`. "
        "Every query below was executed against `data/freshiq.db` at generation "
        "time, and the previews are real output - nothing here is untested.",
        "",
        f"- **Generated:** {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"- **Queries:** {len(results)} ({len(succeeded)} executing cleanly)",
        "",
        "---",
        "",
        "## Index",
        "",
        "| # | Query | Business question | Rows |",
        "|---:|---|---|---:|",
    ]
    for index, result in enumerate(results, start=1):
        status = "" if result.succeeded else " ⚠️ FAILED"
        out.append(
            f"| {index} | [`{result.query.name}`](#{result.query.name.replace('_', '-')}) "
            f"| {result.query.question}{status} | {result.row_count} |"
        )

    current_file = None
    for result in results:
        if result.query.source_file != current_file:
            current_file = result.query.source_file
            title = current_file.replace(".sql", "").replace("_", " ").title()
            out += ["", "---", "", f"## {title}", ""]

        out += [
            f"### {result.query.name}",
            "",
            f"**Question.** {result.query.question}",
            "",
            "```sql",
            result.query.sql,
            "```",
            "",
        ]

        if not result.succeeded:
            out += [f"> ⚠️ **Failed:** `{result.error}`", ""]
            continue

        out.append(
            f"**Result:** {result.row_count} row(s), "
            f"{len(result.columns)} column(s)."
        )
        out.append("")
        if result.preview is not None and not result.preview.empty:
            out += [
                result.preview.to_markdown(index=False),
                "",
            ]

    return "\n".join(out)
