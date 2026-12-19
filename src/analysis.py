"""Reusable analytical computations.

Every function takes the cleaned + feature-engineered DataFrame and returns a
tidy ``pandas`` object, so the same logic powers the notebooks, the static
chart generator, the reports and the Streamlit dashboard.

Counting convention for multi-value fields (country, genre, cast, director):
a title is counted once for *each* value it lists. A US/UK co-production
therefore contributes to both countries. Titles with an unknown value are
excluded from those counts and the share of excluded titles is reported where
relevant.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from .config import AUDIENCE_ORDER, CONTENT_TYPES, MONTH_ORDER, UNKNOWN
from .feature_engineering import explode_column, split_values


# ---------------------------------------------------------------------------
# Content overview
# ---------------------------------------------------------------------------
def type_distribution(df: pd.DataFrame) -> pd.DataFrame:
    counts = df["type"].value_counts().reindex(CONTENT_TYPES, fill_value=0)
    return pd.DataFrame({
        "count": counts,
        "percent": (counts / counts.sum() * 100).round(2),
    }).rename_axis("type")


def titles_by_release_year(df: pd.DataFrame, by_type: bool = True) -> pd.DataFrame:
    if by_type:
        return (df.groupby(["release_year", "type"]).size().unstack(fill_value=0)
                .reindex(columns=CONTENT_TYPES, fill_value=0))
    return df.groupby("release_year").size().rename("titles").to_frame()


def titles_added_by_year(df: pd.DataFrame, by_type: bool = True) -> pd.DataFrame:
    dated = df.dropna(subset=["year_added"])
    if by_type:
        out = (dated.groupby(["year_added", "type"]).size().unstack(fill_value=0)
               .reindex(columns=CONTENT_TYPES, fill_value=0))
    else:
        out = dated.groupby("year_added").size().rename("titles").to_frame()
    out.index = out.index.astype(int)
    return out


def titles_added_by_month(df: pd.DataFrame, by_type: bool = False) -> pd.DataFrame:
    dated = df.dropna(subset=["month_name_added"])
    if by_type:
        out = dated.groupby(["month_name_added", "type"]).size().unstack(fill_value=0)
        return out.reindex(index=MONTH_ORDER, columns=CONTENT_TYPES, fill_value=0)
    return (dated.groupby("month_name_added").size().reindex(MONTH_ORDER, fill_value=0)
            .rename("titles").to_frame())


def additions_year_month_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Year x month count matrix of additions (for a heatmap)."""
    dated = df.dropna(subset=["year_added", "month_added"])
    m = dated.pivot_table(index="year_added", columns="month_added", values="show_id",
                          aggfunc="count", fill_value=0)
    m = m.reindex(columns=range(1, 13), fill_value=0)
    m.columns = [MONTH_ORDER[i - 1][:3] for i in m.columns]
    m.index = m.index.astype(int)
    return m


def type_share_over_time(df: pd.DataFrame, by: str = "year_added", min_titles: int = 1) -> pd.DataFrame:
    """Percentage of movies vs TV shows within each year."""
    counts = (df.dropna(subset=[by]).groupby([by, "type"]).size().unstack(fill_value=0)
              .reindex(columns=CONTENT_TYPES, fill_value=0))
    counts = counts[counts.sum(axis=1) >= min_titles]
    share = counts.div(counts.sum(axis=1), axis=0) * 100
    share.index = share.index.astype(int)
    return share.round(2)


# ---------------------------------------------------------------------------
# Multi-value helpers
# ---------------------------------------------------------------------------
def value_counts_multi(df: pd.DataFrame, column: str, top_n: int | None = 10,
                       content_type: str | None = None) -> pd.Series:
    """Counts of each value in a comma-separated column (Unknown excluded)."""
    data = df if content_type is None else df[df["type"] == content_type]
    counter = Counter(v for cell in data[column] for v in split_values(cell))
    s = pd.Series(counter, dtype="int64").sort_values(ascending=False)
    s.index.name = column
    s.name = "titles"
    return s.head(top_n) if top_n else s


def counts_by_type_multi(df: pd.DataFrame, column: str, top_n: int = 10) -> pd.DataFrame:
    """Top values of a multi-value column split by content type."""
    long = explode_column(df, column)
    table = (long.groupby([column, "type"]).size().unstack(fill_value=0)
             .reindex(columns=CONTENT_TYPES, fill_value=0))
    table["Total"] = table.sum(axis=1)
    table = table.sort_values("Total", ascending=False).head(top_n)
    table["Movie %"] = (table["Movie"] / table["Total"] * 100).round(1)
    return table


def unknown_share(df: pd.DataFrame, column: str) -> float:
    return round(float((df[column] == UNKNOWN).mean() * 100), 2)


# ---------------------------------------------------------------------------
# Geography
# ---------------------------------------------------------------------------
def top_countries(df: pd.DataFrame, top_n: int = 10, content_type: str | None = None) -> pd.Series:
    return value_counts_multi(df, "country", top_n, content_type)


def country_type_table(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    return counts_by_type_multi(df, "country", top_n)


def country_type_concentration(df: pd.DataFrame, min_titles: int = 100) -> pd.DataFrame:
    """Countries ranked by how far their TV-show share departs from the catalogue."""
    table = counts_by_type_multi(df, "country", top_n=10_000)
    table = table[table["Total"] >= min_titles].copy()
    overall_tv = type_distribution(df).loc["TV Show", "percent"]
    table["TV Show %"] = (100 - table["Movie %"]).round(1)
    table["TV % vs catalogue (pp)"] = (table["TV Show %"] - overall_tv).round(1)
    return table.sort_values("TV Show %", ascending=False)


def country_counts_all(df: pd.DataFrame) -> pd.DataFrame:
    """Every country with its title count (for maps)."""
    s = value_counts_multi(df, "country", top_n=None)
    return s.rename_axis("country").reset_index(name="titles")


def coproduction_summary(df: pd.DataFrame) -> dict[str, float]:
    known = df[df["country"] != UNKNOWN]
    return {
        "titles_with_known_country": int(len(known)),
        "coproductions": int(known["is_coproduction"].sum()),
        "coproduction_pct": round(float(known["is_coproduction"].mean() * 100), 2),
        "max_countries_on_one_title": int(known["country_count"].max()) if len(known) else 0,
    }


def country_type_chi_square(df: pd.DataFrame, top_n: int = 10) -> dict:
    """Chi-square test of independence: primary country (top N) vs type.

    Uses ``primary_country`` so each title appears once (independence of
    observations is required by the test). Reports Cramér's V as effect size.
    """
    known = df[df["primary_country"] != UNKNOWN]
    top = known["primary_country"].value_counts().head(top_n).index
    sub = known[known["primary_country"].isin(top)]
    table = pd.crosstab(sub["primary_country"], sub["type"])
    chi2, p, dof, _ = stats.chi2_contingency(table)
    n = table.to_numpy().sum()
    cramers_v = float(np.sqrt(chi2 / (n * (min(table.shape) - 1))))
    return {"chi2": round(float(chi2), 2), "p_value": float(p), "dof": int(dof),
            "n": int(n), "cramers_v": round(cramers_v, 3), "table": table}


# ---------------------------------------------------------------------------
# Genres
# ---------------------------------------------------------------------------
def top_genres(df: pd.DataFrame, top_n: int = 15, content_type: str | None = None) -> pd.Series:
    return value_counts_multi(df, "listed_in", top_n, content_type)


def genre_type_table(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Top genres within each content type (Netflix genre labels are type-specific)."""
    frames = []
    for t in CONTENT_TYPES:
        s = top_genres(df, top_n, t)
        frames.append(pd.DataFrame({"type": t, "genre": s.index, "titles": s.values}))
    return pd.concat(frames, ignore_index=True)


def genre_pairs(df: pd.DataFrame, top_n: int = 15) -> pd.Series:
    """Most frequent pairs of genres listed together on one title."""
    counter: Counter = Counter()
    for cell in df["listed_in"]:
        genres = sorted(set(split_values(cell)))
        counter.update(combinations(genres, 2))
    s = pd.Series({f"{a} + {b}": n for (a, b), n in counter.most_common(top_n)}, name="titles")
    s.index.name = "genre_pair"
    return s


def genre_cooccurrence_matrix(df: pd.DataFrame, top_n: int = 12) -> pd.DataFrame:
    """Symmetric co-occurrence counts for the ``top_n`` genres."""
    top = top_genres(df, top_n).index.tolist()
    m = pd.DataFrame(0, index=top, columns=top, dtype=int)
    for cell in df["listed_in"]:
        g = [x for x in set(split_values(cell)) if x in top]
        for a, b in combinations(g, 2):
            m.loc[a, b] += 1
            m.loc[b, a] += 1
    return m


def genre_by_decade(df: pd.DataFrame, top_n: int = 8, min_decade: int = 1980) -> pd.DataFrame:
    """Share (%) of each top genre among genre tags in each release decade."""
    long = explode_column(df, "listed_in", keep=["release_year"])
    long["decade"] = long["release_year"] // 10 * 10
    long = long[long["decade"] >= min_decade]
    top = long["listed_in"].value_counts().head(top_n).index
    table = pd.crosstab(long["decade"], long["listed_in"], normalize="index") * 100
    out = table[top].round(2)
    out.index = [f"{d}s" for d in out.index]
    return out


def genre_release_year_stats(df: pd.DataFrame, top_n: int = 12) -> pd.DataFrame:
    """Median and IQR of release year per genre."""
    long = explode_column(df, "listed_in", keep=["release_year"])
    top = long["listed_in"].value_counts().head(top_n).index
    long = long[long["listed_in"].isin(top)]
    g = long.groupby("listed_in")["release_year"]
    return pd.DataFrame({
        "titles": g.size(),
        "median_release_year": g.median(),
        "q1": g.quantile(0.25),
        "q3": g.quantile(0.75),
        "oldest": g.min(),
    }).sort_values("median_release_year")


def genre_diversity_by_country(df: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    """Genre variety per country: distinct genres and normalised Shannon entropy.

    Entropy is computed on the distribution of genre tags and normalised by
    log(number of distinct genres in the whole catalogue), giving a 0-1 score
    where higher means the country's catalogue is spread across more genres.
    """
    long = explode_column(df, "country", keep=["listed_in"])
    long["listed_in"] = long["listed_in"].map(split_values)
    long = long.explode("listed_in").dropna(subset=["listed_in"])
    total_genres = long["listed_in"].nunique()
    top = value_counts_multi(df, "country", top_n).index
    rows = []
    for c in top:
        tags = long.loc[long["country"] == c, "listed_in"]
        p = tags.value_counts(normalize=True).to_numpy()
        entropy = float(-(p * np.log(p)).sum())
        rows.append({
            "country": c,
            "titles": int(df["country"].map(lambda v, c=c: c in split_values(v)).sum()),
            "distinct_genres": int(tags.nunique()),
            "top_genre": tags.value_counts().index[0],
            "top_genre_share_%": round(float(p.max() * 100), 1),
            "diversity_index": round(entropy / np.log(total_genres), 3),
        })
    return pd.DataFrame(rows).set_index("country").sort_values("diversity_index", ascending=False)


def country_genre_matrix(df: pd.DataFrame, top_countries_n: int = 10,
                         top_genres_n: int = 10, normalize: bool = True) -> pd.DataFrame:
    """Country x genre table (row-normalised to % of each country's genre tags)."""
    long = explode_column(df, "country", keep=["listed_in"])
    long["listed_in"] = long["listed_in"].map(split_values)
    long = long.explode("listed_in").dropna(subset=["listed_in"])
    countries = value_counts_multi(df, "country", top_countries_n).index
    genres = value_counts_multi(df, "listed_in", top_genres_n).index
    long = long[long["country"].isin(countries)]
    table = pd.crosstab(long["country"], long["listed_in"],
                        normalize="index" if normalize else False)
    table = table.reindex(index=countries, columns=genres, fill_value=0)
    return (table * 100).round(1) if normalize else table


# ---------------------------------------------------------------------------
# Content characteristics
# ---------------------------------------------------------------------------
def movie_duration_stats(df: pd.DataFrame) -> pd.Series:
    d = df["movie_duration_min"].dropna().astype(float)
    return pd.Series({
        "movies": len(d), "mean": d.mean(), "median": d.median(), "std": d.std(),
        "min": d.min(), "q1": d.quantile(0.25), "q3": d.quantile(0.75), "max": d.max(),
        "share_80_120_min_%": ((d >= 80) & (d <= 120)).mean() * 100,
        "skewness": stats.skew(d),
    }).round(2)


def movie_duration_bins(df: pd.DataFrame) -> pd.Series:
    d = df["movie_duration_min"].dropna().astype(float)
    bins = [0, 60, 90, 120, 150, 180, np.inf]
    labels = ["< 60", "60-89", "90-119", "120-149", "150-179", "180+"]
    return pd.cut(d, bins=bins, labels=labels, right=False).value_counts().reindex(labels)


def season_distribution(df: pd.DataFrame) -> pd.DataFrame:
    s = df["seasons"].dropna().astype(int).value_counts().sort_index()
    return pd.DataFrame({"titles": s, "percent": (s / s.sum() * 100).round(2)}).rename_axis("seasons")


def rating_distribution(df: pd.DataFrame, by_type: bool = False) -> pd.DataFrame:
    if by_type:
        t = (pd.crosstab(df["rating"], df["type"]).reindex(columns=CONTENT_TYPES, fill_value=0))
        t["Total"] = t.sum(axis=1)
        return t.sort_values("Total", ascending=False)
    s = df["rating"].value_counts()
    return pd.DataFrame({"titles": s, "percent": (s / s.sum() * 100).round(2)}).rename_axis("rating")


def audience_by_type(df: pd.DataFrame, normalize: bool = True) -> pd.DataFrame:
    t = pd.crosstab(df["audience"], df["type"], normalize="columns" if normalize else False)
    t = t.reindex(index=[a for a in AUDIENCE_ORDER if a in t.index], columns=CONTENT_TYPES)
    return (t * 100).round(2) if normalize else t


def rating_type_chi_square(df: pd.DataFrame) -> dict:
    """Is the audience-band mix independent of content type?"""
    sub = df[~df["audience"].isin(["Not Rated", UNKNOWN])]
    table = pd.crosstab(sub["audience"], sub["type"])
    chi2, p, dof, _ = stats.chi2_contingency(table)
    n = table.to_numpy().sum()
    v = float(np.sqrt(chi2 / (n * (min(table.shape) - 1))))
    return {"chi2": round(float(chi2), 2), "p_value": float(p), "dof": int(dof),
            "n": int(n), "cramers_v": round(v, 3)}


def top_people(df: pd.DataFrame, column: str, top_n: int = 10,
               content_type: str | None = None) -> pd.Series:
    """Most frequent directors or cast members (Unknown excluded)."""
    return value_counts_multi(df, column, top_n, content_type)


def director_summary(df: pd.DataFrame) -> dict:
    s = value_counts_multi(df, "director", top_n=None)
    return {
        "known_directors": int(len(s)),
        "titles_with_director_pct": round(100 - unknown_share(df, "director"), 2),
        "directors_with_one_title_pct": round(float((s == 1).mean() * 100), 2),
        "tv_shows_with_director_pct": round(float(
            (df.loc[df["type"] == "TV Show", "director"] != UNKNOWN).mean() * 100), 2),
    }


def movie_duration_by_country(df: pd.DataFrame, top_n: int = 8) -> tuple[pd.DataFrame, dict]:
    """Movie runtimes for the top primary countries plus a Kruskal-Wallis test.

    Kruskal-Wallis is used because runtimes are not normally distributed.
    """
    movies = df[(df["type"] == "Movie") & df["movie_duration_min"].notna()
                & (df["primary_country"] != UNKNOWN)]
    top = movies["primary_country"].value_counts().head(top_n).index
    sub = movies[movies["primary_country"].isin(top)][["primary_country", "movie_duration_min"]].copy()
    sub["movie_duration_min"] = sub["movie_duration_min"].astype(float)
    groups = [g["movie_duration_min"].to_numpy() for _, g in sub.groupby("primary_country")]
    h, p = stats.kruskal(*groups)
    summary = (sub.groupby("primary_country")["movie_duration_min"]
               .agg(["count", "median", "mean"]).round(1).sort_values("median", ascending=False))
    return summary, {"H": round(float(h), 2), "p_value": float(p), "groups": len(groups)}


# ---------------------------------------------------------------------------
# Time / lag
# ---------------------------------------------------------------------------
def release_to_addition_lag(df: pd.DataFrame) -> pd.DataFrame:
    """Summary of ``years_to_netflix`` by content type."""
    d = df.dropna(subset=["years_to_netflix"]).copy()
    d["years_to_netflix"] = d["years_to_netflix"].astype(float)
    g = d.groupby("type")["years_to_netflix"]
    out = pd.DataFrame({
        "titles": g.size(),
        "median_years": g.median(),
        "mean_years": g.mean().round(2),
        "same_year_%": g.apply(lambda s: (s == 0).mean() * 100).round(2),
        "older_than_10y_%": g.apply(lambda s: (s > 10).mean() * 100).round(2),
        "negative_lag_titles": g.apply(lambda s: int((s < 0).sum())),
    })
    return out


def lag_by_year_added(df: pd.DataFrame) -> pd.DataFrame:
    d = df.dropna(subset=["years_to_netflix", "year_added"]).copy()
    d["years_to_netflix"] = d["years_to_netflix"].astype(float)
    out = d.groupby("year_added")["years_to_netflix"].agg(["count", "median", "mean"]).round(2)
    out.index = out.index.astype(int)
    return out


def release_vs_added_correlation(df: pd.DataFrame) -> dict:
    """Spearman rank correlation between release year and year added."""
    d = df.dropna(subset=["year_added"])
    rho, p = stats.spearmanr(d["release_year"], d["year_added"].astype(int))
    return {"spearman_rho": round(float(rho), 3), "p_value": float(p), "n": int(len(d))}


def lag_type_test(df: pd.DataFrame) -> dict:
    """Mann-Whitney U: do movies and TV shows differ in release-to-addition lag?"""
    d = df.dropna(subset=["years_to_netflix"])
    m = d.loc[d["type"] == "Movie", "years_to_netflix"].astype(float)
    t = d.loc[d["type"] == "TV Show", "years_to_netflix"].astype(float)
    u, p = stats.mannwhitneyu(m, t, alternative="two-sided")
    # Rank-biserial correlation as effect size.
    r = 1 - 2 * u / (len(m) * len(t))
    return {"U": float(u), "p_value": float(p), "rank_biserial": round(float(r), 3),
            "median_movie": float(m.median()), "median_tv": float(t.median())}


# ---------------------------------------------------------------------------
# Headline facts
# ---------------------------------------------------------------------------
def key_metrics(df: pd.DataFrame) -> dict:
    """Headline numbers used by reports and the dashboard."""
    types = type_distribution(df)
    added = titles_added_by_year(df, by_type=False)["titles"]
    countries = value_counts_multi(df, "country", top_n=None)
    genres = value_counts_multi(df, "listed_in", top_n=None)
    known_country_titles = int((df["country"] != UNKNOWN).sum())
    ratings = df.loc[df["rating"] != UNKNOWN, "rating"].value_counts()
    return {
        "total_titles": int(len(df)),
        "movies": int(types.loc["Movie", "count"]),
        "tv_shows": int(types.loc["TV Show", "count"]),
        "movie_pct": float(types.loc["Movie", "percent"]),
        "tv_pct": float(types.loc["TV Show", "percent"]),
        "unique_countries": int(len(countries)),
        "unique_genres": int(len(genres)),
        "release_year_min": int(df["release_year"].min()),
        "release_year_max": int(df["release_year"].max()),
        "added_year_min": int(added.index.min()),
        "added_year_max": int(added.index.max()),
        "peak_added_year": int(added.idxmax()),
        "peak_added_count": int(added.max()),
        "top_country": countries.index[0],
        "top_country_titles": int(countries.iloc[0]),
        "top_country_share_pct": round(float(countries.iloc[0] / known_country_titles * 100), 2),
        "second_country": countries.index[1],
        "second_country_titles": int(countries.iloc[1]),
        "top_genre": genres.index[0],
        "top_genre_titles": int(genres.iloc[0]),
        "top_rating": ratings.index[0],
        "top_rating_pct": round(float(ratings.iloc[0] / len(df) * 100), 2),
        "adult_audience_pct": round(float((df["audience"] == "Adults").mean() * 100), 2),
        "median_movie_minutes": float(df["movie_duration_min"].dropna().median()),
        "one_season_pct": round(float((df["seasons"].dropna() == 1).mean() * 100), 2),
        "median_years_to_netflix": float(df["years_to_netflix"].dropna().median()),
        "country_unknown_pct": unknown_share(df, "country"),
        "director_unknown_pct": unknown_share(df, "director"),
    }
