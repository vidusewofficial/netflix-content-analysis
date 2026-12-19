"""Data profiling and cleaning for the Netflix titles dataset.

The cleaning pipeline never modifies the raw file on disk. Every decision is
recorded in a cleaning log (a plain ``dict``) so it can be reported in
``reports/data_quality_report.md``.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .config import UNKNOWN

TEXT_COLUMNS = ["type", "title", "director", "cast", "country", "date_added", "rating",
                "duration", "listed_in", "description"]

_DURATION_PATTERN = re.compile(r"^\s*\d+\s*min\s*$", flags=re.IGNORECASE)


# ---------------------------------------------------------------------------
# Profiling
# ---------------------------------------------------------------------------
def missing_value_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Count and percentage of missing values per column, largest first."""
    summary = pd.DataFrame({
        "missing_count": df.isna().sum(),
        "missing_pct": (df.isna().mean() * 100).round(2),
        "dtype": df.dtypes.astype(str),
    })
    return summary.sort_values("missing_count", ascending=False)


def unique_value_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Number of distinct non-null values per column."""
    return (
        df.nunique(dropna=True)
        .rename("unique_values")
        .to_frame()
        .assign(unique_ratio=lambda t: (t["unique_values"] / len(df)).round(4))
        .sort_values("unique_values", ascending=False)
    )


def duplicate_summary(df: pd.DataFrame) -> dict[str, int]:
    """Duplicate checks at increasing levels of strictness."""
    content_cols = [c for c in df.columns if c != "show_id"]
    return {
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "duplicate_show_ids": int(df["show_id"].duplicated().sum()),
        "duplicate_content_excluding_show_id": int(df.duplicated(subset=content_cols).sum()),
        "duplicate_title_type_year": int(
            df.duplicated(subset=["title", "type", "release_year"]).sum()
        ),
        "duplicate_titles_any": int(df["title"].duplicated().sum()),
    }


def find_misplaced_durations(df: pd.DataFrame) -> pd.DataFrame:
    """Rows where a duration such as '74 min' was entered in ``rating``."""
    mask = df["rating"].fillna("").str.match(_DURATION_PATTERN)
    return df.loc[mask, ["show_id", "type", "title", "rating", "duration"]]


def find_whitespace_issues(df: pd.DataFrame) -> dict[str, int]:
    """Count values with leading/trailing whitespace in each text column."""
    issues = {}
    for col in df.select_dtypes(include=["object", "string"]).columns:
        s = df[col].dropna().astype(str)
        n = int((s != s.str.strip()).sum())
        if n:
            issues[col] = n
    return issues


def profile_dataset(df: pd.DataFrame) -> dict:
    """High-level profile used by notebook 01 and the data quality report."""
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing": missing_value_summary(df)["missing_count"].to_dict(),
        "duplicates": duplicate_summary(df),
        "misplaced_durations": int(len(find_misplaced_durations(df))),
        "whitespace_issues": find_whitespace_issues(df),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1024**2, 2),
    }


# ---------------------------------------------------------------------------
# Cleaning steps
# ---------------------------------------------------------------------------
def _normalise_list_string(value: object) -> object:
    """Strip each item of a comma-separated list and drop empty items.

    ``"United States, India, "`` -> ``"United States, India"``
    """
    if pd.isna(value):
        return np.nan
    parts = [p.strip() for p in str(value).split(",")]
    parts = [p for p in parts if p]
    return ", ".join(parts) if parts else np.nan


def standardise_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace, collapse internal runs of spaces and tidy list fields."""
    df = df.copy()
    for col in TEXT_COLUMNS:
        if col not in df.columns:
            continue
        s = df[col].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
        s = s.replace("", pd.NA)
        df[col] = s.astype(object).where(s.notna(), np.nan)
    for col in ("director", "cast", "country", "listed_in"):
        df[col] = df[col].map(_normalise_list_string)
    return df


def fix_misplaced_durations(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    """Move durations found in ``rating`` into ``duration`` when it is empty."""
    df = df.copy()
    mask = df["rating"].fillna("").str.match(_DURATION_PATTERN) & df["duration"].isna()
    log["misplaced_durations_fixed"] = df.loc[mask, "title"].tolist()
    df.loc[mask, "duration"] = df.loc[mask, "rating"]
    df.loc[mask, "rating"] = np.nan
    return df


def remove_duplicates(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    """Drop genuine duplicates: identical content under a different ``show_id``.

    Titles that merely share a name (remakes, regional versions, a movie and a
    series with the same title) are *not* duplicates and are kept.
    """
    content_cols = [c for c in df.columns if c != "show_id"]
    dup_mask = df.duplicated(subset=content_cols, keep="first")
    log["duplicates_removed"] = int(dup_mask.sum())
    log["duplicate_titles_removed"] = df.loc[dup_mask, "title"].tolist()

    kept = df.loc[~dup_mask].reset_index(drop=True)
    # Report remaining near-duplicates (same title/type/year) for transparency only.
    near = kept.duplicated(subset=["title", "type", "release_year"], keep=False)
    log["near_duplicates_kept"] = sorted(kept.loc[near, "title"].unique().tolist())
    return kept


def parse_date_added(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    """Convert ``date_added`` (e.g. 'September 25, 2021') into ``datetime``."""
    df = df.copy()
    raw = df["date_added"].astype("string").str.strip()
    parsed = pd.to_datetime(raw, format="%B %d, %Y", errors="coerce")
    # Fall back to flexible parsing for any non-standard format.
    fallback = parsed.isna() & raw.notna()
    if fallback.any():
        parsed.loc[fallback] = pd.to_datetime(raw[fallback], errors="coerce", format="mixed")
    log["date_added_missing_after_parse"] = int(parsed.isna().sum())
    log["date_added_unparseable"] = int((parsed.isna() & raw.notna()).sum())
    df["date_added"] = parsed
    return df


def fill_missing_values(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    """Fill categorical gaps with an explicit ``"Unknown"`` label.

    Reasoning:
    * ``director``, ``cast`` and ``country`` are descriptive metadata. Missing
      values are not random (e.g. TV shows rarely list a director) so imputing a
      real name or the modal country would invent facts. An explicit
      ``Unknown`` keeps every title in the catalogue counts while letting
      analyses exclude it where appropriate.
    * ``rating`` is filled with ``Unknown`` for the same reason.
    * ``date_added`` and ``duration`` are left as missing (NaT / NA): they are
      quantitative and cannot be sensibly guessed; analyses that need them
      drop the affected rows explicitly.
    """
    df = df.copy()
    fill_cols = ["director", "cast", "country", "rating"]
    log["filled_with_unknown"] = {c: int(df[c].isna().sum()) for c in fill_cols}
    for col in fill_cols:
        df[f"{col}_missing"] = df[col].isna()
        df[col] = df[col].fillna(UNKNOWN)
    log["duration_missing_after_fix"] = int(df["duration"].isna().sum())
    return df


def clean_dataset(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run the full cleaning pipeline and return ``(clean_df, cleaning_log)``.

    The input DataFrame is never mutated.
    """
    log: dict = {"rows_raw": int(len(raw)), "columns_raw": int(raw.shape[1])}
    log["missing_raw"] = raw.isna().sum().astype(int).to_dict()
    log["whitespace_issues_raw"] = find_whitespace_issues(raw)

    df = standardise_text(raw)
    df = fix_misplaced_durations(df, log)
    df = remove_duplicates(df, log)
    df = parse_date_added(df, log)
    df = fill_missing_values(df, log)
    df["release_year"] = df["release_year"].astype(int)

    log["rows_clean"] = int(len(df))
    return df, log
