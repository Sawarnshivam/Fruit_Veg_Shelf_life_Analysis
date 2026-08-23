"""Report generation: markdown, Excel and figure outputs."""

from freshiq.reporting.cleaning_report import render_cleaning_report
from freshiq.reporting.profile_report import render_profile_report

__all__ = ["render_profile_report", "render_cleaning_report"]
