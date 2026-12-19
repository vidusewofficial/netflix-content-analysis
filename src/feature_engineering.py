"""Derived columns built on top of the cleaned dataset."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import RATING_AUDIENCE_MAP, UNKNOWN


def split_values(value: object) -> list[str]:
    """Split a comma-separated field into a clean list (``Unknown`` -> ``[]``)."""
    if pd.isna(value) or value == UNKNOWN:
        return []
    return [v.strip() for v in str(value).split(",") if v.strip()]


def _first_or_unknown(value: object) -> str:
    items = split_values(value)
    return items[0] if items else UNKNOWN


def add_duration_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extract numeric duration, minutes for movies and seasons for TV shows."""
    df = df.copy()
    extracted = df["duration"].astype("string").str.extract(r"(?P<value>\d+)\s*(?P<unit>\w+)")
    df["duration_value"] = pd.to_numeric(extracted["value"], errors="coerce").astype("Int64")
    unit = extracted["unit"].str.lower()
    df["duration_unit"] = np.select(
        [unit.eq("min"), unit.str.startswith("season", na=False)],
        ["minutes", "seasons"],
        default=None,
    )
    is_movie = df["type"].eq("Movie") & df["duration_unit"].eq("minutes")
    is_show = df["type"].eq("TV Show") & df["duration_unit"].eq("seasons")
    df["movie_duration_min"] = df["duration_value"].where(is_movie).astype("Int64")
    df["seasons"] = df["duration_value"].where(is_show).astype("Int64")
    return df


def add_date_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calendar features from ``date_added`` and the release-to-addition lag."""
    df = df.copy()
    added = df["date_added"]
    df["year_added"] = added.dt.year.astype("Int64")
    df["month_added"] = added.dt.month.astype("Int64")
    df["month_name_added"] = added.dt.month_name()
    df["weekday_added"] = added.dt.day_name()
    # Years between original release and arrival on Netflix. Negative values
    # mean the title was listed before its recorded release year (data quirk).
    df["years_to_netflix"] = (df["year_added"] - df["release_year"]).astype("Int64")
    df["release_decade"] = (df["release_year"] // 10 * 10).astype(int).astype(str) + "s"
    return df


def add_multi_value_features(df: pd.DataFrame) -> pd.DataFrame:
    """Primary values and counts for the comma-separated columns."""
    df = df.copy()
    df["primary_country"] = df["country"].map(_first_or_unknown)
    df["primary_genre"] = df["listed_in"].map(_first_or_unknown)
    df["country_count"] = df["country"].map(lambda v: len(split_values(v)))
    df["genre_count"] = df["listed_in"].map(lambda v: len(split_values(v)))
    df["cast_count"] = df["cast"].map(lambda v: len(split_values(v)))
    df["director_count"] = df["director"].map(lambda v: len(split_values(v)))
    df["is_coproduction"] = df["country_count"] > 1
    return df


def add_rating_features(df: pd.DataFrame) -> pd.DataFrame:
    """Map maturity ratings to audience bands."""
    df = df.copy()
    df["audience"] = df["rating"].map(RATING_AUDIENCE_MAP).fillna(UNKNOWN)
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Apply every feature step in order."""
    df = add_duration_features(df)
    df = add_date_features(df)
    df = add_multi_value_features(df)
    df = add_rating_features(df)
    return df


def explode_column(df: pd.DataFrame, column: str, keep: list[str] | None = None) -> pd.DataFrame:
    """Long format: one row per (title, value) for a multi-value column.

    Titles with no known value are dropped, so counts reflect *known* entries
    only. ``keep`` lists extra columns to carry along.
    """
    keep = keep or []
    cols = list(dict.fromkeys(["show_id", "type", "title", *keep, column]))
    long = df[cols].copy()
    long[column] = long[column].map(split_values)
    long = long.explode(column).dropna(subset=[column])
    return long.reset_index(drop=True)
