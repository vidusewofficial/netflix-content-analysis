"""Unit tests for the data-processing functions.

Run from the project root:  python -m unittest discover -s tests -v

The small fixture below is hand-written *test input* that reproduces quirks of
the real file (missing values, padded whitespace, a duration stored in the
rating column, a duplicate row). It is used only to check the code's behaviour
and never feeds any analysis, chart or report.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import analysis as an  # noqa: E402
from src.config import RAW_DATA_FILE, UNKNOWN  # noqa: E402
from src.data_cleaning import clean_dataset, duplicate_summary  # noqa: E402
from src.feature_engineering import engineer_features, explode_column, split_values  # noqa: E402


def make_fixture() -> pd.DataFrame:
    rows = [
        ["s1", "Movie", "Alpha", "Dir A", "Actor 1, Actor 2", "United States, India",
         "September 25, 2021", 2020, "PG-13", "90 min", "Dramas, Comedies", "d"],
        ["s2", "TV Show", "Beta", np.nan, "Actor 2", "India",
         " August 1, 2019", 2019, "TV-MA", "2 Seasons", "International TV Shows, TV Dramas", "d"],
        ["s3", "Movie", "Gamma", "Dir B", np.nan, np.nan,
         "January 5, 2018", 2010, "74 min", np.nan, "Stand-Up Comedy", "d"],
        ["s4", "TV Show", "Delta", np.nan, "Actor 3", "United Kingdom, ",
         np.nan, 2015, np.nan, "1 Season", "British TV Shows", "d"],
        # s5 duplicates s1 in every field except show_id -> must be removed
        ["s5", "Movie", "Alpha", "Dir A", "Actor 1, Actor 2", "United States, India",
         "September 25, 2021", 2020, "PG-13", "90 min", "Dramas, Comedies", "d"],
        # Same title as s1 but different year/type -> must be kept
        ["s6", "TV Show", "Alpha", np.nan, np.nan, "Japan",
         "March 3, 2020", 2021, "TV-14", "3 Seasons", "Anime Series", "d"],
    ]
    cols = ["show_id", "type", "title", "director", "cast", "country", "date_added",
            "release_year", "rating", "duration", "listed_in", "description"]
    return pd.DataFrame(rows, columns=cols)


class CleaningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = make_fixture()
        cls.raw_copy = cls.raw.copy()
        cls.clean, cls.log = clean_dataset(cls.raw)
        cls.df = engineer_features(cls.clean)

    def test_raw_not_mutated(self):
        pd.testing.assert_frame_equal(self.raw, self.raw_copy)

    def test_duplicates(self):
        self.assertEqual(duplicate_summary(self.raw)["duplicate_content_excluding_show_id"], 1)
        self.assertEqual(self.log["duplicates_removed"], 1)
        self.assertNotIn("s5", self.df["show_id"].tolist())
        self.assertEqual((self.df["title"] == "Alpha").sum(), 2)

    def test_misplaced_duration(self):
        row = self.df.set_index("show_id").loc["s3"]
        self.assertEqual(row["duration"], "74 min")
        self.assertEqual(row["rating"], UNKNOWN)
        self.assertEqual(row["movie_duration_min"], 74)

    def test_dates(self):
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(self.df["date_added"]))
        row = self.df.set_index("show_id").loc["s2"]
        self.assertEqual(row["date_added"], pd.Timestamp("2019-08-01"))
        self.assertTrue(pd.isna(self.df.set_index("show_id").loc["s4", "date_added"]))

    def test_unknown_fill(self):
        idx = self.df.set_index("show_id")
        self.assertEqual(idx.loc["s2", "director"], UNKNOWN)
        self.assertTrue(idx.loc["s2", "director_missing"])
        self.assertEqual(idx.loc["s3", "country"], UNKNOWN)

    def test_list_normalisation(self):
        self.assertEqual(self.df.set_index("show_id").loc["s4", "country"], "United Kingdom")

    def test_duration_features(self):
        idx = self.df.set_index("show_id")
        self.assertEqual(idx.loc["s1", "movie_duration_min"], 90)
        self.assertEqual(idx.loc["s2", "seasons"], 2)
        self.assertTrue(pd.isna(idx.loc["s2", "movie_duration_min"]))

    def test_primary_values(self):
        idx = self.df.set_index("show_id")
        self.assertEqual(idx.loc["s1", "primary_country"], "United States")
        self.assertEqual(idx.loc["s1", "country_count"], 2)
        self.assertTrue(idx.loc["s1", "is_coproduction"])
        self.assertEqual(idx.loc["s1", "primary_genre"], "Dramas")

    def test_lag(self):
        self.assertEqual(self.df.set_index("show_id").loc["s3", "years_to_netflix"], 8)


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        clean, _ = clean_dataset(make_fixture())
        cls.df = engineer_features(clean)

    def test_split_values(self):
        self.assertEqual(split_values("a, b ,c"), ["a", "b", "c"])
        self.assertEqual(split_values(UNKNOWN), [])
        self.assertEqual(split_values(np.nan), [])

    def test_type_distribution(self):
        d = an.type_distribution(self.df)
        self.assertEqual(d.loc["Movie", "count"], 2)
        self.assertEqual(d.loc["TV Show", "count"], 3)
        self.assertAlmostEqual(d["percent"].sum(), 100.0, places=1)

    def test_country_counts_exclude_unknown(self):
        s = an.top_countries(self.df, None)
        self.assertEqual(s["India"], 2)
        self.assertNotIn(UNKNOWN, s.index)

    def test_explode(self):
        long = explode_column(self.df, "cast")
        self.assertEqual((long["cast"] == "Actor 2").sum(), 2)

    def test_genre_pairs(self):
        pairs = an.genre_pairs(self.df)
        self.assertIn("Comedies + Dramas", pairs.index)


@unittest.skipUnless(RAW_DATA_FILE.exists(), "raw dataset not downloaded")
class RealDataTests(unittest.TestCase):
    """Sanity checks against the real Kaggle file when it is present."""

    @classmethod
    def setUpClass(cls):
        from src.data_loader import load_raw_data
        cls.raw = load_raw_data()
        clean, cls.log = clean_dataset(cls.raw)
        cls.df = engineer_features(clean)

    def test_schema_and_ids(self):
        self.assertTrue(self.df["show_id"].is_unique)
        self.assertLessEqual(len(self.df), len(self.raw))

    def test_types_valid(self):
        self.assertTrue(set(self.df["type"]).issubset({"Movie", "TV Show"}))

    def test_no_duration_in_rating(self):
        self.assertFalse(self.df["rating"].str.contains(r"\d+ min", regex=True).any())

    def test_every_movie_has_minutes(self):
        movies = self.df[self.df["type"] == "Movie"]
        self.assertEqual(int(movies["movie_duration_min"].isna().sum()),
                         int(movies["duration"].isna().sum()))

    def test_no_whitespace_left(self):
        for col in ("title", "country", "listed_in", "cast", "director"):
            s = self.df[col].astype(str)
            self.assertTrue((s == s.str.strip()).all(), col)

    def test_metrics_consistent(self):
        m = an.key_metrics(self.df)
        self.assertEqual(m["movies"] + m["tv_shows"], m["total_titles"])


if __name__ == "__main__":
    unittest.main()
