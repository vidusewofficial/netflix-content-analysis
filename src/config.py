"""Central project configuration: paths and shared constants.

All paths are resolved relative to the repository root with ``pathlib`` so the
project runs unchanged on any machine, notebook kernel or Streamlit Cloud.
"""
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]

DATASET_DIR: Path = PROJECT_ROOT / "dataset"
RAW_DATA_DIR: Path = DATASET_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATASET_DIR / "processed"

RAW_DATA_FILE: Path = RAW_DATA_DIR / "netflix_titles.csv"
PROCESSED_DATA_FILE: Path = PROCESSED_DATA_DIR / "netflix_titles_cleaned.csv"
CLEANING_LOG_FILE: Path = PROCESSED_DATA_DIR / "cleaning_log.json"

VISUALIZATIONS_DIR: Path = PROJECT_ROOT / "visualizations"
REPORTS_DIR: Path = PROJECT_ROOT / "reports"

DATASET_URL: str = "https://www.kaggle.com/datasets/shivamb/netflix-shows"

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
EXPECTED_COLUMNS: list[str] = [
    "show_id",
    "type",
    "title",
    "director",
    "cast",
    "country",
    "date_added",
    "release_year",
    "rating",
    "duration",
    "listed_in",
    "description",
]

# Columns that hold comma-separated lists of values.
MULTI_VALUE_COLUMNS: list[str] = ["director", "cast", "country", "listed_in"]

# Placeholder used for missing categorical information after cleaning.
UNKNOWN: str = "Unknown"

# ---------------------------------------------------------------------------
# Domain mappings
# ---------------------------------------------------------------------------
# Netflix maturity ratings grouped into audience bands. Grouping follows the
# US TV Parental Guidelines and MPAA definitions.
RATING_AUDIENCE_MAP: dict[str, str] = {
    "TV-Y": "Kids",
    "TV-Y7": "Kids",
    "TV-Y7-FV": "Kids",
    "TV-G": "Kids",
    "G": "Kids",
    "TV-PG": "Older Kids",
    "PG": "Older Kids",
    "PG-13": "Teens",
    "TV-14": "Teens",
    "R": "Adults",
    "NC-17": "Adults",
    "TV-MA": "Adults",
    "NR": "Not Rated",
    "UR": "Not Rated",
}

AUDIENCE_ORDER: list[str] = ["Kids", "Older Kids", "Teens", "Adults", "Not Rated", UNKNOWN]

MONTH_ORDER: list[str] = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

CONTENT_TYPES: list[str] = ["Movie", "TV Show"]
