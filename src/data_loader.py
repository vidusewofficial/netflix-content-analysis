"""Loading and validating the raw and processed Netflix datasets."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import (
    CLEANING_LOG_FILE,
    DATASET_URL,
    EXPECTED_COLUMNS,
    PROCESSED_DATA_FILE,
    RAW_DATA_FILE,
)


# Only truly empty fields are missing. pandas' default NA strings ("NA",
# "NaN", "null", ...) could otherwise turn legitimate titles into NaN.
_READ_KW = {"keep_default_na": False, "na_values": [""]}


class DatasetNotFoundError(FileNotFoundError):
    """Raised when a required dataset file is not available on disk."""


def _missing_raw_message(path: Path) -> str:
    return (
        f"Raw dataset not found at: {path}\n"
        f"Download 'netflix_titles.csv' from {DATASET_URL} and place it in "
        f"'dataset/raw/'."
    )


def validate_schema(df: pd.DataFrame, expected: list[str] | None = None) -> None:
    """Raise ``ValueError`` if any expected column is absent."""
    expected = expected or EXPECTED_COLUMNS
    missing = [col for col in expected if col not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing expected columns: {missing}")


def load_raw_data(path: Path | str = RAW_DATA_FILE) -> pd.DataFrame:
    """Load the untouched Kaggle CSV.

    Every column is read as text (``release_year`` aside) so that no
    information is silently coerced before inspection.
    """
    path = Path(path)
    if not path.exists():
        raise DatasetNotFoundError(_missing_raw_message(path))
    try:
        df = pd.read_csv(path, **_READ_KW)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin-1", **_READ_KW)
    validate_schema(df)
    return df


def load_processed_data(path: Path | str = PROCESSED_DATA_FILE) -> pd.DataFrame:
    """Load the cleaned dataset produced by :func:`src.data_cleaning.clean_dataset`."""
    path = Path(path)
    if not path.exists():
        raise DatasetNotFoundError(
            f"Processed dataset not found at: {path}\n"
            "Run `python run_pipeline.py` (or notebook 02) to create it."
        )
    df = pd.read_csv(path, parse_dates=["date_added"], low_memory=False, **_READ_KW)
    for col in ("year_added", "month_added", "movie_duration_min", "seasons"):
        if col in df.columns:
            df[col] = df[col].astype("Int64")
    return df


def save_processed_data(df: pd.DataFrame, path: Path | str = PROCESSED_DATA_FILE) -> Path:
    """Persist the cleaned dataset, creating the folder if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def save_cleaning_log(log: dict, path: Path | str = CLEANING_LOG_FILE) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(log, indent=2, default=str), encoding="utf-8")
    return path


def load_cleaning_log(path: Path | str = CLEANING_LOG_FILE) -> dict:
    path = Path(path)
    if not path.exists():
        raise DatasetNotFoundError(f"Cleaning log not found at: {path}")
    return json.loads(path.read_text(encoding="utf-8"))
