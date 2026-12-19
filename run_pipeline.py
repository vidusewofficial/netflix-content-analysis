"""End-to-end pipeline: raw CSV -> cleaned data -> charts -> reports.

Usage (from the project root):

    python run_pipeline.py              # everything
    python run_pipeline.py --no-charts  # skip PNG generation
"""
from __future__ import annotations

import argparse
import os
import sys
import time

os.environ.setdefault("MPLBACKEND", "Agg")  # render charts without a display

from src.config import PROCESSED_DATA_FILE, RAW_DATA_FILE, REPORTS_DIR, VISUALIZATIONS_DIR
from src.data_cleaning import clean_dataset
from src.data_loader import (
    DatasetNotFoundError,
    load_raw_data,
    save_cleaning_log,
    save_processed_data,
)
from src.feature_engineering import engineer_features


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-charts", action="store_true", help="skip static chart generation")
    parser.add_argument("--no-reports", action="store_true", help="skip Markdown report generation")
    args = parser.parse_args(argv)

    start = time.perf_counter()
    try:
        raw = load_raw_data()
    except DatasetNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(f"[1/4] Loaded raw data: {raw.shape[0]:,} rows x {raw.shape[1]} columns "
          f"from {RAW_DATA_FILE.name}")

    clean, log = clean_dataset(raw)
    df = engineer_features(clean)
    save_processed_data(df)
    save_cleaning_log(log)
    print(f"[2/4] Cleaned + engineered: {df.shape[0]:,} rows x {df.shape[1]} columns "
          f"-> {PROCESSED_DATA_FILE.relative_to(PROCESSED_DATA_FILE.parents[2])}")

    if not args.no_charts:
        from src.visualization import generate_all_static_charts
        paths = generate_all_static_charts(df)
        print(f"[3/4] Saved {len(paths)} charts -> {VISUALIZATIONS_DIR.name}/")
    else:
        print("[3/4] Charts skipped")

    if not args.no_reports:
        from src.reporting import write_reports
        paths = write_reports(raw, df, log)
        print(f"[4/4] Wrote {len(paths)} reports -> {REPORTS_DIR.name}/")
    else:
        print("[4/4] Reports skipped")

    print(f"Done in {time.perf_counter() - start:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
