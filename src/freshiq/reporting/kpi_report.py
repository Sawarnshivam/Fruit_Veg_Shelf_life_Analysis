"""Render the KPI catalogue as documentation.

Generated from the same objects that compute the values, so a KPI's definition
and its documentation cannot drift apart - they are the same thing.
"""

from __future__ import annotations

from datetime import datetime

from freshiq.analytics.kpi import KPIValue
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def render_kpi_catalogue(values: list[KPIValue]) -> str:
    """Assemble the KPI catalogue document."""
    logger.info("Rendering KPI catalogue for %d indicators", len(values))
    supported = [v for v in values if v.kpi.supported]
    unsupported = [v for v in values if not v.kpi.supported]
    estimated = [v for v in values if v.kpi.is_estimated]

    out: list[str] = [
        "# FreshIQ - KPI Catalogue",
        "",
        "> **Generated artefact.** Produced by `scripts/06_run_analytics.py` from "
        "`freshiq.analytics.catalogue`. The definitions below are the same objects "
        "that compute the values, so documentation and calculation cannot drift.",
        "",
        f"- **Generated:** {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"- **Indicators defined:** {len(values)}",
        f"- **Computed:** {len(supported)}",
        f"- **Declared unsupported:** {len(unsupported)}",
        f"- **Modelled (estimated) values:** {len(estimated)}",
        "",
        "---",
        "",
        "## How to read this",
        "",
        "**`(est.)` means modelled, not measured.** The source data contains no "
        "price, cost or margin column, so every monetary KPI is derived from the "
        "price master in `freshiq.config.settings` under assumptions A-04 and "
        "A-05. Relative comparisons between categories and suppliers are "
        "trustworthy, because a proportional error in the price master cancels "
        "out of any ranking. Absolute rupee totals are only as good as that price "
        "master.",
        "",
        "**Unsupported KPIs are defined but not published.** The observation "
        "window spans 21 days. Rather than quietly returning a partial figure "
        "under a full label, these return no value and state why. The code path "
        "exists and will populate if longer history arrives.",
        "",
        "**Every KPI names an owner.** A metric nobody owns is a metric nobody "
        "acts on.",
        "",
        "---",
        "",
    ]

    if unsupported:
        out += [
            "## Declared unsupported",
            "",
            "| KPI | Why not published |",
            "|---|---|",
        ]
        for value in unsupported:
            out.append(f"| **{value.kpi.name}** | {value.kpi.unsupported_reason} |")
        out += ["", "---", ""]

    current_domain = None
    for value in values:
        if value.kpi.domain.value != current_domain:
            current_domain = value.kpi.domain.value
            out += ["", f"## {current_domain}", ""]

        target = (
            f" · target {value.kpi.target:g}{value.kpi.unit if value.kpi.unit != 'count' else ''}"
            if value.kpi.target is not None
            else ""
        )
        out += [
            f"### {value.kpi.display_name}",
            "",
            f"**Current value:** `{value.formatted}` " f"({value.status}{target})",
            "",
            "| | |",
            "|---|---|",
            f"| **Formula** | `{value.kpi.formula}` |",
            f"| **Definition** | {value.kpi.definition} |",
            f"| **Why it matters** | {value.kpi.why_it_matters} |",
            f"| **Owner** | {value.kpi.owner} |",
            f"| **Direction** | {value.kpi.direction.value.replace('_', ' ')} |",
            f"| **Modelled?** | {'Yes - see A-04/A-05' if value.kpi.is_estimated else 'No, measured'} |",
            "",
        ]

    return "\n".join(out)
