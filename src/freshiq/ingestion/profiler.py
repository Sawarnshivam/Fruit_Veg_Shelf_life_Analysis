"""Column- and dataset-level data profiling.

The profiler answers, for every column, the questions a data engineer asks
before writing a single cleaning rule:

* What is actually stored here, as opposed to what the column name implies?
* How complete is it (nulls, blanks, sentinel values)?
* How selective is it (candidate key, low-cardinality dimension, free text)?
* What *shapes* does it take (format signatures), and is that shape consistent?
* If it is numeric or temporal, what is the range, and are there outliers?

Format-signature analysis is the key technique: masking digits to ``#`` and
letters to ``@`` turns a thousand messy strings into a handful of patterns,
which exposes mixed date formats and inconsistent phone encodings far more
reliably than eyeballing sample rows.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Strings that look present but mean "missing".
SENTINEL_VALUES: frozenset[str] = frozenset(
    {"", "na", "n/a", "nan", "null", "none", "-", "--", "unknown", "?"}
)

_DIGIT_RE = re.compile(r"\d")
_ALPHA_RE = re.compile(r"[A-Za-z]")


def _format_signature(value: str) -> str:
    """Mask a string into a structural signature.

    ``"03-05-2025 05:26"`` -> ``"##-##-#### ##:##"``
    ``"(955)922-5295"``    -> ``"(###)###-####"``

    Runs of identical mask characters are preserved (not collapsed) so that
    field widths remain visible, which is what distinguishes ``M/D/YYYY`` from
    ``MM/DD/YYYY``.
    """
    masked = _DIGIT_RE.sub("#", value)
    return _ALPHA_RE.sub("@", masked)


def _looks_numeric(series: pd.Series) -> bool:
    """Return True when >=95% of non-blank values parse as numbers."""
    non_blank = series[series.str.strip() != ""]
    if non_blank.empty:
        return False
    parsed = pd.to_numeric(non_blank, errors="coerce")
    return parsed.notna().mean() >= 0.95


#: Date-like shapes: 3/17/2025, 03-05-2025 05:26, 2025-03-17, 17.03.2025 ...
_DATE_LIKE_RE = re.compile(
    r"^\s*\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}"  # a date part
    r"(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?\s*$"  # optional time part
)


def _looks_temporal(series: pd.Series) -> bool:
    """Return True when >=95% of non-blank values have a date-like shape.

    Deliberately shape-based rather than parse-based: ``pd.to_datetime`` will
    happily coerce a bare integer ID into a timestamp, which would misclassify
    every key column in the model as a date.
    """
    non_blank = series[series.str.strip() != ""]
    if non_blank.empty:
        return False
    return float(non_blank.str.match(_DATE_LIKE_RE).mean()) >= 0.95


def _has_digits(series: pd.Series) -> bool:
    """Return True when any value contains a digit."""
    return bool(series.str.contains(r"\d", regex=True, na=False).any())


#: Column names that denote a surrogate/business key rather than an attribute.
_KEY_NAME_RE = re.compile(r"(^|_)(id|key|code|no|num|number)$", re.IGNORECASE)


def _is_key_named(column: str) -> bool:
    """Return True when the column *name* signals a key (``Food_ID``, ``Claim_ID``)."""
    return bool(_KEY_NAME_RE.search(column))


@dataclass
class ColumnProfile:
    """Profiling result for a single column."""

    column: str
    stored_dtype: str
    inferred_type: str

    row_count: int
    null_count: int
    blank_count: int
    sentinel_count: int
    completeness_pct: float

    distinct_count: int
    cardinality_ratio: float
    is_candidate_key: bool
    is_constant: bool

    whitespace_issues: int
    case_variants: int

    min_length: int | None = None
    max_length: int | None = None

    numeric_min: float | None = None
    numeric_max: float | None = None
    numeric_mean: float | None = None
    numeric_std: float | None = None
    numeric_p01: float | None = None
    numeric_p25: float | None = None
    numeric_p50: float | None = None
    numeric_p75: float | None = None
    numeric_p99: float | None = None
    outlier_count_iqr: int | None = None
    negative_count: int | None = None
    zero_count: int | None = None

    top_values: dict[str, int] = field(default_factory=dict)
    format_signatures: dict[str, int] = field(default_factory=dict)
    format_signature_count: int = 0
    #: Signature inconsistency is only a defect for digit-bearing, non-numeric
    #: columns (dates, phone numbers, codes). For free-text and pure-alphabetic
    #: categoricals, differing signatures just reflect differing word lengths.
    signature_check_applies: bool = False

    observations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return the profile as a JSON-serialisable dictionary."""
        return asdict(self)


def _profile_numeric(series: pd.Series, profile: ColumnProfile) -> None:
    """Attach numeric statistics and IQR-based outlier counts in place."""
    values = pd.to_numeric(series[series.str.strip() != ""], errors="coerce").dropna()
    if values.empty:
        return

    q1, q3 = values.quantile(0.25), values.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr

    profile.numeric_min = float(values.min())
    profile.numeric_max = float(values.max())
    profile.numeric_mean = round(float(values.mean()), 4)
    profile.numeric_std = (
        round(float(values.std(ddof=1)), 4) if len(values) > 1 else 0.0
    )
    profile.numeric_p01 = float(values.quantile(0.01))
    profile.numeric_p25 = float(q1)
    profile.numeric_p50 = float(values.quantile(0.50))
    profile.numeric_p75 = float(q3)
    profile.numeric_p99 = float(values.quantile(0.99))
    profile.outlier_count_iqr = int(((values < lower) | (values > upper)).sum())
    profile.negative_count = int((values < 0).sum())
    profile.zero_count = int((values == 0).sum())


def _derive_observations(profile: ColumnProfile) -> list[str]:
    """Translate raw statistics into reviewer-facing findings.

    This is what separates a profile from a table of numbers: each observation
    is phrased as something a person can act on.
    """
    notes: list[str] = []

    if profile.completeness_pct < 100.0:
        notes.append(
            f"Incomplete: {100 - profile.completeness_pct:.2f}% missing "
            f"({profile.null_count} null, {profile.blank_count} blank, "
            f"{profile.sentinel_count} sentinel)."
        )
    if profile.is_constant:
        notes.append("Single distinct value - carries no analytical signal.")
    if profile.is_candidate_key:
        if _is_key_named(profile.column):
            notes.append(
                "Unique and complete, and named as a key - suitable primary key."
            )
        else:
            notes.append(
                "Unique and complete, so a *syntactic* candidate key - but this is "
                "a descriptive attribute that happens to be unique at this row "
                "count, not a stable identifier. Do not key on it."
            )
    if profile.whitespace_issues:
        notes.append(
            f"{profile.whitespace_issues} values carry leading/trailing whitespace."
        )
    if profile.case_variants:
        notes.append(
            f"{profile.case_variants} values differ only by letter case - "
            "needs case folding before grouping."
        )
    if profile.format_signature_count > 1 and profile.signature_check_applies:
        notes.append(
            f"{profile.format_signature_count} distinct format signatures - "
            "inconsistent encoding, parse explicitly rather than by inference."
        )
    if profile.negative_count:
        notes.append(f"{profile.negative_count} negative values.")
    if profile.outlier_count_iqr:
        notes.append(f"{profile.outlier_count_iqr} values outside the 1.5xIQR fence.")
    if (
        profile.inferred_type in {"categorical", "identifier/free-text"}
        and not _is_key_named(profile.column)
        and profile.distinct_count > 50
        and profile.cardinality_ratio > 0.05
    ):
        notes.append(
            f"High cardinality ({profile.distinct_count} distinct over "
            f"{profile.row_count} rows = {profile.cardinality_ratio:.1%}) - "
            "unusable as a report grouping without a roll-up hierarchy."
        )
    return notes


def profile_column(
    series: pd.Series,
    column: str,
    top_n: int = 10,
    max_signatures: int = 10,
) -> ColumnProfile:
    """Profile one column held as raw strings."""
    row_count = len(series)
    as_str = series.astype("string")

    null_count = int(as_str.isna().sum())
    filled = as_str.fillna("")

    blank_count = int(((filled.str.strip() == "") & as_str.notna()).sum())
    sentinel_count = int(filled.str.strip().str.lower().isin(SENTINEL_VALUES).sum())
    missing_total = null_count + max(sentinel_count - blank_count, 0) + blank_count
    completeness = (
        round(100.0 * (row_count - missing_total) / row_count, 4) if row_count else 0.0
    )

    present = filled[filled.str.strip() != ""]
    distinct_count = int(present.nunique())
    cardinality_ratio = round(distinct_count / row_count, 6) if row_count else 0.0

    whitespace_issues = int((present != present.str.strip()).sum())
    stripped = present.str.strip()
    case_variants = int(stripped.nunique() - stripped.str.lower().nunique())

    if _looks_numeric(present):
        inferred = "numeric"
    elif _looks_temporal(present):
        inferred = "temporal"
    elif distinct_count > 0.9 * max(row_count, 1):
        inferred = "identifier/free-text"
    else:
        inferred = "categorical"

    profile = ColumnProfile(
        column=column,
        stored_dtype=str(series.dtype),
        inferred_type=inferred,
        row_count=row_count,
        null_count=null_count,
        blank_count=blank_count,
        sentinel_count=sentinel_count,
        completeness_pct=completeness,
        distinct_count=distinct_count,
        cardinality_ratio=cardinality_ratio,
        is_candidate_key=(distinct_count == row_count and missing_total == 0),
        is_constant=(distinct_count <= 1),
        whitespace_issues=whitespace_issues,
        case_variants=case_variants,
    )

    if not present.empty:
        lengths = present.str.len()
        profile.min_length = int(lengths.min())
        profile.max_length = int(lengths.max())
        profile.top_values = {
            str(k): int(v) for k, v in present.value_counts().head(top_n).items()
        }
        signatures = present.map(_format_signature).value_counts()
        profile.format_signature_count = int(signatures.size)
        profile.format_signatures = {
            str(k): int(v) for k, v in signatures.head(max_signatures).items()
        }
        # A signature mismatch is only meaningful when values are *templated*:
        # many distinct values drawn from few shapes (phone numbers, dates,
        # codes). Free prose yields nearly as many shapes as values, so the
        # signature count carries no information there.
        is_templated = profile.format_signature_count <= max(
            5, 0.10 * max(distinct_count, 1)
        )
        # Numbers are excluded outright: "1" and "1000" differ in signature
        # only because integers have variable width, which is not a defect.
        profile.signature_check_applies = (
            inferred != "numeric"
            and _has_digits(present)
            and (inferred == "temporal" or is_templated)
        )

    if inferred == "numeric":
        _profile_numeric(present, profile)

    profile.observations = _derive_observations(profile)
    return profile


@dataclass
class DatasetProfile:
    """Profiling result for a whole table."""

    dataset: str
    row_count: int
    column_count: int
    memory_bytes: int
    duplicate_row_count: int
    fully_null_row_count: int
    columns: list[ColumnProfile]

    @property
    def candidate_keys(self) -> list[str]:
        """Columns that are unique and complete across every row."""
        return [c.column for c in self.columns if c.is_candidate_key]

    @property
    def issue_count(self) -> int:
        """Total number of narrative observations raised across all columns."""
        return sum(len(c.observations) for c in self.columns)

    def to_dict(self) -> dict[str, Any]:
        """Return the dataset profile as a JSON-serialisable dictionary."""
        payload = {
            "dataset": self.dataset,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "memory_bytes": self.memory_bytes,
            "duplicate_row_count": self.duplicate_row_count,
            "fully_null_row_count": self.fully_null_row_count,
            "candidate_keys": self.candidate_keys,
            "columns": [c.to_dict() for c in self.columns],
        }
        return payload


def profile_dataset(frame: pd.DataFrame, dataset: str) -> DatasetProfile:
    """Profile every column of ``frame`` plus table-level characteristics."""
    logger.info("Profiling %s (%d x %d)", dataset, frame.shape[0], frame.shape[1])

    normalised = frame.astype("string").fillna("")
    fully_null = int(
        (normalised.apply(lambda s: s.str.strip()) == "").all(axis=1).sum()
    )

    profile = DatasetProfile(
        dataset=dataset,
        row_count=int(frame.shape[0]),
        column_count=int(frame.shape[1]),
        memory_bytes=int(frame.memory_usage(deep=True).sum()),
        duplicate_row_count=int(frame.duplicated().sum()),
        fully_null_row_count=fully_null,
        columns=[profile_column(frame[c], c) for c in frame.columns],
    )
    logger.info(
        "Profiled %s: %d candidate key(s), %d observation(s)",
        dataset,
        len(profile.candidate_keys),
        profile.issue_count,
    )
    return profile
