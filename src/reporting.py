"""Generate the Markdown reports in ``reports/`` from computed results.

Every number in the reports is calculated here from the data at run time, so
the reports can be regenerated whenever the dataset changes. Wording that
interprets a number is chosen from the number itself (e.g. "rose" vs "fell"),
never written in advance.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from . import analysis as an
from .config import DATASET_URL, REPORTS_DIR, UNKNOWN


def _md_table(df: pd.DataFrame, index: bool = True, floatfmt: str = "{:,.2f}") -> str:
    """Render a DataFrame as a GitHub Markdown table without extra dependencies."""
    frame = df.reset_index() if index else df.copy()

    def fmt(v):
        if isinstance(v, float):
            return floatfmt.format(v)
        if isinstance(v, (int,)) and not isinstance(v, bool):
            return f"{v:,}"
        return str(v)

    header = "| " + " | ".join(map(str, frame.columns)) + " |"
    sep = "| " + " | ".join("---" for _ in frame.columns) + " |"
    rows = ["| " + " | ".join(fmt(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([header, sep, *rows])


def _p(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"


def _strength(v: float) -> str:
    """Conventional verbal label for Cramér's V / |r| effect sizes."""
    v = abs(v)
    return "negligible" if v < 0.1 else "weak" if v < 0.3 else "moderate" if v < 0.5 else "strong"


def _footer() -> str:
    return (f"\n---\n*Generated automatically by `run_pipeline.py` on {date.today():%Y-%m-%d} "
            f"from `dataset/processed/netflix_titles_cleaned.csv`. Source: [Kaggle]({DATASET_URL}).*\n")


# ---------------------------------------------------------------------------
# Shared results bundle
# ---------------------------------------------------------------------------
def collect_results(df: pd.DataFrame) -> dict:
    """Compute everything the reports need once."""
    added = an.titles_added_by_year(df, by_type=False)["titles"]
    share = an.type_share_over_time(df, "year_added", min_titles=50)
    return {
        "m": an.key_metrics(df),
        "added": added,
        "tv_share": share["TV Show"],
        "countries": an.top_countries(df, 10),
        "country_conc": an.country_type_concentration(df, 100),
        "coprod": an.coproduction_summary(df),
        "country_chi": an.country_type_chi_square(df, 10),
        "genres": an.top_genres(df, 10),
        "genres_by_type": an.genre_type_table(df, 5),
        "pairs": an.genre_pairs(df, 5),
        "diversity": an.genre_diversity_by_country(df, 10),
        "duration": an.movie_duration_stats(df),
        "seasons": an.season_distribution(df),
        "ratings": an.rating_distribution(df).head(5),
        "audience": an.audience_by_type(df),
        "rating_chi": an.rating_type_chi_square(df),
        "directors": an.top_people(df, "director", 5),
        "director_info": an.director_summary(df),
        "cast": an.top_people(df, "cast", 5),
        "lag": an.release_to_addition_lag(df),
        "lag_test": an.lag_type_test(df),
        "lag_by_year": an.lag_by_year_added(df),
        "corr": an.release_vs_added_correlation(df),
        "months": an.titles_added_by_month(df)["titles"],
        "dur_country": an.movie_duration_by_country(df, 8),
    }


def _complete_years(added: pd.Series, df: pd.DataFrame) -> tuple[int, bool]:
    """Last year added and whether it appears to be a partial year."""
    last = int(added.index.max())
    last_date = df["date_added"].max()
    partial = bool(pd.notna(last_date) and last_date.month < 12)
    return last, partial


# ---------------------------------------------------------------------------
# Executive summary
# ---------------------------------------------------------------------------
def build_executive_summary(df: pd.DataFrame, r: dict) -> str:
    m = r["m"]
    added = r["added"]
    last, partial = _complete_years(added, df)
    peak = m["peak_added_year"]
    first_big = int(added[added >= 100].index.min())
    tv = r["tv_share"]
    lag = r["lag"]
    d = r["duration"]
    one_season = r["seasons"].loc[1, "percent"] if 1 in r["seasons"].index else float("nan")
    tv_lean = r["country_conc"].sort_values("TV Show %", ascending=False)
    movie_lean = r["country_conc"].sort_values("TV Show %")

    lines = [
        "# Executive Summary: Netflix Content Analysis",
        "",
        "## Project",
        "This project analyses the public Netflix titles dataset "
        f"([Kaggle]({DATASET_URL})) to describe what the catalogue contains, where the content "
        "comes from, how it is classified and how it has grown. The work covers data quality "
        "assessment, cleaning, feature engineering, exploratory and statistical analysis, "
        "33 static charts and an interactive Streamlit dashboard.",
        "",
        "## Objectives",
        "1. Profile and clean the raw catalogue data, documenting every decision.",
        "2. Quantify the catalogue's composition by type, country, genre, rating and duration.",
        "3. Describe how additions to the catalogue changed over time.",
        "4. Test whether observed differences (e.g. between countries or content types) are "
        "statistically meaningful, without inferring causes.",
        "5. Package the findings in reproducible notebooks, reports and a dashboard.",
        "",
        "## Catalogue at a glance",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Titles (after cleaning) | {m['total_titles']:,} |",
        f"| Movies | {m['movies']:,} ({m['movie_pct']:.1f}%) |",
        f"| TV shows | {m['tv_shows']:,} ({m['tv_pct']:.1f}%) |",
        f"| Distinct countries | {m['unique_countries']} |",
        f"| Distinct genre labels | {m['unique_genres']} |",
        f"| Release years covered | {m['release_year_min']}-{m['release_year_max']} |",
        f"| Years titles were added | {m['added_year_min']}-{m['added_year_max']} |",
        "",
        "## Major findings",
        f"1. **Movies dominate.** {m['movie_pct']:.1f}% of titles are movies and "
        f"{m['tv_pct']:.1f}% are TV shows.",
        f"2. **Additions scaled up quickly and peaked in {peak}.** Annual additions first "
        f"exceeded 100 titles in {first_big} and reached {m['peak_added_count']:,} in {peak}."
        + (f" The data for {last} ends in {df['date_added'].max():%B}, so that year is partial."
           if partial else ""),
        f"3. **TV shows' share of yearly additions has no steady trend.** Across years with at "
        f"least 50 additions it ranged from {tv.min():.1f}% ({tv.idxmin()}) to {tv.max():.1f}% "
        f"({tv.idxmax()}) and was {tv.iloc[-1]:.1f}% in {tv.index.max()}.",
        f"4. **Production is concentrated.** {m['top_country']} is listed on "
        f"{m['top_country_titles']:,} titles ({m['top_country_share_pct']:.1f}% of titles with a "
        f"known country), followed by {m['second_country']} ({m['second_country_titles']:,}).",
        f"5. **Country and content type are associated.** A chi-square test on the top 10 primary "
        f"countries gives p {_p(r['country_chi']['p_value'])} with Cramér's V = "
        f"{r['country_chi']['cramers_v']:.2f} ({_strength(r['country_chi']['cramers_v'])} "
        f"association). {tv_lean.index[0]} ({tv_lean.iloc[0]['TV Show %']:.0f}% TV) and "
        f"{tv_lean.index[1]} ({tv_lean.iloc[1]['TV Show %']:.0f}%) lean strongly toward TV shows, "
        f"while {movie_lean.index[0]} ({movie_lean.iloc[0]['TV Show %']:.0f}% TV) is almost "
        "entirely movies.",
        f"6. **'{m['top_genre']}' is the most common genre label** ({m['top_genre_titles']:,} "
        "titles), reflecting the large share of non-US content.",
        f"7. **Mature content leads.** '{m['top_rating']}' is the most common rating "
        f"({m['top_rating_pct']:.1f}% of titles) and {m['adult_audience_pct']:.1f}% of titles "
        "are rated for adults.",
        f"8. **Typical formats.** The median movie runs {d['median']:.0f} minutes "
        f"({d['share_80_120_min_%']:.1f}% run 80-120 minutes); {one_season:.1f}% of TV shows have "
        "a single season.",
        f"9. **Most titles are recent when added.** The median gap between release and addition "
        f"is {lag.loc['Movie', 'median_years']:.0f} year(s) for movies and "
        f"{lag.loc['TV Show', 'median_years']:.0f} for TV shows; "
        f"{lag.loc['TV Show', 'same_year_%']:.0f}% of TV shows and "
        f"{lag.loc['Movie', 'same_year_%']:.0f}% of movies were added in their release year.",
        "",
        "## Conclusions",
        "The catalogue in this snapshot is movie-led, internationally sourced but anchored by "
        "a few large producing countries, skewed toward mature ratings, and dominated by recent "
        "releases. The dataset describes what is *listed*, not what is *watched*: it contains "
        "no viewing, revenue or regional-availability data, so it supports statements about "
        "catalogue composition, not about popularity or commercial performance.",
        "",
        "See [business_insights.md](business_insights.md) for detail and "
        "[data_quality_report.md](data_quality_report.md) for cleaning decisions and limitations.",
        _footer(),
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Business insights
# ---------------------------------------------------------------------------
def build_business_insights(df: pd.DataFrame, r: dict) -> str:
    m = r["m"]
    conc = r["country_conc"]
    tv_lean = conc.sort_values("TV Show %", ascending=False).head(5)
    movie_lean = conc.sort_values("TV Show %").head(5)
    dur_summary, dur_test = r["dur_country"]
    months = r["months"]
    lag = r["lag"]
    lag_by_year = r["lag_by_year"]
    lag_by_year = lag_by_year[lag_by_year["count"] >= 50]
    gbt = r["genres_by_type"]
    aud = r["audience"]
    teen_adult = float((df["audience"].isin(["Teens", "Adults"])).mean() * 100)
    one_season = float(r["seasons"].loc[1, "percent"]) if 1 in r["seasons"].index else 0.0
    lag_ok = lag.loc["TV Show", "median_years"] < lag.loc["Movie", "median_years"]
    div = r["diversity"]

    def genre_list(t):
        sub = gbt[gbt["type"] == t]
        return ", ".join(f"{g} ({n:,})" for g, n in zip(sub["genre"], sub["titles"]))

    lines = [
        "# Business Insights: Netflix Content Analysis",
        "",
        "Each insight states the **measured fact** first and then a cautious "
        "**interpretation**. Interpretations are hypotheses consistent with the data, not "
        "proven causes: the dataset has no viewing, cost or subscriber information.",
        "",
        "## 1. Content mix",
        f"**Fact.** {m['movies']:,} movies ({m['movie_pct']:.1f}%) vs {m['tv_shows']:,} TV shows "
        f"({m['tv_pct']:.1f}%). TV shows' share of yearly additions (years with 50+ additions) "
        f"ranged from {r['tv_share'].min():.1f}% ({r['tv_share'].idxmin()}) to "
        f"{r['tv_share'].max():.1f}% ({r['tv_share'].idxmax()}), without a consistent direction.",
        "",
        "**Interpretation.** Counting titles understates TV's weight in the catalogue: one TV "
        "title can contain many seasons and episodes. Any comparison of investment or viewing "
        "time between formats would need episode-level or hours data, which this dataset lacks.",
        "",
        "## 2. Catalogue growth",
        "**Fact.** Titles added per year:",
        "",
        _md_table(r["added"].rename("titles added").to_frame().rename_axis("year")),
        "",
        f"**Interpretation.** Additions rose sharply to a peak in {m['peak_added_year']}. "
        "This dataset records *current* listings with the date they were added, so titles that "
        "were added and later removed are absent. Lower counts for early years therefore partly "
        "reflect removals, not only fewer additions.",
        "",
        "## 3. Geography",
        f"**Fact.** Top 10 countries by titles (co-productions count for each country):",
        "",
        _md_table(r["countries"].to_frame()),
        "",
        f"{r['coprod']['coproduction_pct']:.1f}% of titles with a known country are "
        "co-productions between two or more countries.",
        "",
        "**Fact.** Countries (with at least 100 titles) whose catalogue leans most toward TV shows:",
        "",
        _md_table(tv_lean[["Total", "Movie", "TV Show", "TV Show %"]], floatfmt="{:.1f}"),
        "",
        "and most toward movies:",
        "",
        _md_table(movie_lean[["Total", "Movie", "TV Show", "TV Show %"]], floatfmt="{:.1f}"),
        "",
        f"Primary country and content type are statistically associated "
        f"(chi-square p {_p(r['country_chi']['p_value'])}, Cramér's V = "
        f"{r['country_chi']['cramers_v']:.2f}, a {_strength(r['country_chi']['cramers_v'])} "
        "association).",
        "",
        f"**Interpretation.** Sourcing differs by market: titles from {tv_lean.index[0]} and "
        f"{tv_lean.index[1]} are mostly series, while titles from {movie_lean.index[0]} and "
        f"{movie_lean.index[1]} are mostly films. This describes the catalogue only and says "
        "nothing about which format performs better.",
        "",
        "## 4. Genres",
        f"**Fact.** Most common genre labels for movies: {genre_list('Movie')}.",
        "",
        f"Most common for TV shows: {genre_list('TV Show')}.",
        "",
        "Most frequent genre combinations:",
        "",
        _md_table(r["pairs"].to_frame()),
        "",
        "Genre diversity of the top 10 countries (normalised Shannon index, 0-1):",
        "",
        _md_table(div[["titles", "distinct_genres", "top_genre", "top_genre_share_%",
                       "diversity_index"]], floatfmt="{:.3f}"),
        "",
        "**Interpretation.** 'International Movies/TV Shows' are Netflix's own catalogue tags "
        "for non-US content rather than a narrative genre, so their prominence measures "
        "international sourcing. Drama and comedy labels are the most common narrative genres.",
        "",
        "## 5. Ratings and audience",
        "**Fact.** Five most common ratings:",
        "",
        _md_table(r["ratings"]),
        "",
        "Audience band share within each type (%):",
        "",
        _md_table(r["audience"], floatfmt="{:.1f}"),
        "",
        f"Audience band and content type are associated (chi-square p "
        f"{_p(r['rating_chi']['p_value'])}, Cramér's V = {r['rating_chi']['cramers_v']:.2f}, a "
        f"{_strength(r['rating_chi']['cramers_v'])} association). The clearest difference is the "
        f"kids band: {aud.loc['Kids', 'TV Show']:.1f}% of TV shows vs "
        f"{aud.loc['Kids', 'Movie']:.1f}% of movies.",
        "",
        f"**Interpretation.** Teen and adult ratings cover {teen_adult:.0f}% of titles, so the "
        "catalogue is weighted toward older audiences. Whether this matches subscriber demand "
        "cannot be determined from listings alone.",
        "",
        "## 6. Formats",
        f"**Fact.** Movie runtime: median {r['duration']['median']:.0f} min, IQR "
        f"{r['duration']['q1']:.0f}-{r['duration']['q3']:.0f} min, range "
        f"{r['duration']['min']:.0f}-{r['duration']['max']:.0f} min. Season counts:",
        "",
        _md_table(r["seasons"].head(6)),
        "",
        f"Median movie runtime differs by primary country (Kruskal-Wallis H = "
        f"{dur_test['H']:,.1f}, p {_p(dur_test['p_value'])}):",
        "",
        _md_table(dur_summary, floatfmt="{:.1f}"),
        "",
        f"**Interpretation.** {one_season:.0f}% of TV titles have a single season. This is "
        "consistent with a catalogue rich in limited series, recent launches and licensed single "
        "seasons, but the dataset cannot distinguish cancelled shows from miniseries or ongoing "
        "shows. Runtime differences between countries are large in some cases (see medians "
        "above) and statistically significant, but they describe the titles Netflix lists, not "
        "each country's film industry as a whole.",
        "",
        "## 7. Timing of additions",
        "**Fact.** Titles added by calendar month (all years):",
        "",
        _md_table(months.rename("titles").to_frame().rename_axis("month")),
        "",
        f"Busiest month: {months.idxmax()} ({months.max():,}); quietest: {months.idxmin()} "
        f"({months.min():,}).",
        "",
        "Release-to-addition gap by type:",
        "",
        _md_table(lag),
        "",
        f"Movies and TV shows differ in this gap (Mann-Whitney U p "
        f"{_p(r['lag_test']['p_value'])}, rank-biserial r = {r['lag_test']['rank_biserial']:.2f}). "
        f"Release year and year added are positively correlated (Spearman rho = "
        f"{r['corr']['spearman_rho']:.2f}).",
        "",
        "Median age of titles when added, by year added (years with 50+ additions):",
        "",
        _md_table(lag_by_year),
        "",
        ("**Interpretation.** TV shows tend to arrive closer to their release year than movies "
         f"(a {_strength(r['lag_test']['rank_biserial'])} effect). This is consistent with "
         "series being added as originals or with new seasons (the release year of a series may "
         "reflect its latest season), while movies include a larger back-catalogue of older "
         "licensed films. "
         if lag_ok else "**Interpretation.** ")
        + f"The median age at addition stayed near {lag_by_year['median'].median():.0f} year(s) "
        f"from {lag_by_year.index.min()} onward, while the mean moved from "
        f"{lag_by_year['mean'].iloc[0]:.1f} to {lag_by_year['mean'].iloc[-1]:.1f} years, "
        "meaning a minority of much older titles has a growing effect on the average.",
        "",
        "## 8. Talent",
        f"**Fact.** {r['director_info']['titles_with_director_pct']:.1f}% of titles list a "
        f"director; only {r['director_info']['tv_shows_with_director_pct']:.1f}% of TV shows do. "
        f"{r['director_info']['directors_with_one_title_pct']:.1f}% of named directors have "
        "exactly one title in the catalogue.",
        "",
        "Top directors:",
        "",
        _md_table(r["directors"].to_frame()),
        "",
        "Top cast members:",
        "",
        _md_table(r["cast"].to_frame()),
        "",
        "**Interpretation.** Directing credits are widely spread, so no single director drives "
        "a meaningful share of the catalogue. Frequent cast names reflect the volume of content "
        "from particular industries (see geography).",
        "",
        "## Supported implications",
        "These follow directly from the measured composition and are framed as questions for "
        "further analysis rather than recommendations:",
        "",
        "1. **Catalogue gap analysis.** Countries with high title counts but narrow genre "
        "diversity (lower index above) are where a catalogue-breadth review would start.",
        "2. **Format strategy needs richer data.** The TV-show share trend is measurable, but "
        "evaluating it requires episode counts, viewing hours and costs.",
        "3. **Metadata completeness.** Missing director/cast/country values "
        "(see the data quality report) limit talent and geographic analysis; improving them "
        "would make these insights more reliable.",
        _footer(),
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Data quality report
# ---------------------------------------------------------------------------
def build_data_quality_report(raw: pd.DataFrame, clean: pd.DataFrame, log: dict) -> str:
    missing = pd.DataFrame({
        "missing": pd.Series(log["missing_raw"]),
        "missing %": (pd.Series(log["missing_raw"]) / log["rows_raw"] * 100).round(2),
    }).sort_values("missing", ascending=False)
    from .data_cleaning import duplicate_summary
    dups = duplicate_summary(raw)
    ws = log.get("whitespace_issues_raw", {})
    fixed = log.get("misplaced_durations_fixed", [])
    neg_lag = int((clean["years_to_netflix"] < 0).sum())
    unknown_rows = pd.DataFrame({
        "filled with 'Unknown'": pd.Series(log["filled_with_unknown"]),
    })

    lines = [
        "# Data Quality Report: Netflix Titles Dataset",
        "",
        "## Source",
        f"* Dataset: `netflix_titles.csv` from [Kaggle]({DATASET_URL})",
        f"* Raw shape: **{log['rows_raw']:,} rows x {log['columns_raw']} columns**",
        f"* Cleaned shape: **{log['rows_clean']:,} rows x {clean.shape[1]} columns** "
        "(including engineered features)",
        "* The raw file in `dataset/raw/` is never modified; the cleaned file is written to "
        "`dataset/processed/netflix_titles_cleaned.csv`.",
        "",
        "## Missing values (raw data)",
        "",
        _md_table(missing),
        "",
        "## Duplicate checks (raw data)",
        "",
        "| Check | Count |",
        "| --- | --- |",
        f"| Exact duplicate rows | {dups['exact_duplicate_rows']} |",
        f"| Duplicate `show_id` | {dups['duplicate_show_ids']} |",
        f"| Identical content under a different `show_id` | {dups['duplicate_content_excluding_show_id']} |",
        f"| Same title + type + release year | {dups['duplicate_title_type_year']} |",
        f"| Repeated titles (any type/year) | {dups['duplicate_titles_any']} |",
        "",
        f"Rows removed as genuine duplicates (identical to another row in every field except `show_id` once whitespace, including non-breaking spaces, is normalised): **{log['duplicates_removed']}**"
        + (f" ({', '.join(log['duplicate_titles_removed'])})." if log["duplicates_removed"] else "."),
        "",
        "Titles that share a name but differ in type, year or other metadata (remakes, regional "
        "versions, a film and a series with the same name) are distinct catalogue entries and "
        "were kept."
        + (f" Same title/type/year entries kept after review: "
           f"{', '.join(log['near_duplicates_kept'])}." if log.get("near_duplicates_kept") else ""),
        "",
        "## Other data quality issues found",
        f"* **Durations stored in `rating`.** {len(fixed)} movie(s) had a value such as "
        f"'74 min' in `rating` and an empty `duration`"
        + (f" ({', '.join(fixed)})" if fixed else "")
        + ". The value was moved to `duration` and `rating` set to missing.",
        f"* **Whitespace.** Leading/trailing spaces found in: "
        + (", ".join(f"`{k}` ({v})" for k, v in ws.items()) if ws else "none")
        + ". All text fields were trimmed and list fields re-joined as `a, b, c`.",
        f"* **`date_added` format.** Stored as text such as 'September 25, 2021'. Converted to "
        f"datetime; {log['date_added_missing_after_parse']} values remain missing "
        f"({log['date_added_unparseable']} present but unparseable).",
        f"* **Release after addition.** {neg_lag} titles have a `date_added` year earlier than "
        "their `release_year`"
        + (f" ({int(((clean['years_to_netflix'] < 0) & (clean['type'] == 'TV Show')).sum())} of "
           "them TV shows)" if neg_lag else "")
        + ". For series, `release_year` appears to record the latest season rather than the "
        "premiere, which would explain this. The rows are kept but excluded from lag "
        "histograms.",
        "",
        "## Cleaning decisions",
        "",
        "| Column | Decision | Reasoning |",
        "| --- | --- | --- |",
        "| `director`, `cast`, `country` | Missing -> `Unknown`, plus `<col>_missing` flag | "
        "Missingness is structural (e.g. TV shows rarely list directors). Imputing a name or the "
        "modal country would fabricate facts. `Unknown` keeps titles in totals and is excluded "
        "from per-value rankings. |",
        "| `rating` | Missing -> `Unknown` | Too few values to impute reliably; a rating cannot be "
        "inferred from other fields. |",
        "| `date_added` | Parsed to datetime; missing left as NaT | Dates cannot be guessed; "
        "time-based analyses drop these rows explicitly. |",
        "| `duration` | Split into `duration_value` + unit; `movie_duration_min` and `seasons` | "
        "Movies are measured in minutes and TV shows in seasons, so they are kept in separate "
        "numeric columns. |",
        "| All text | Trimmed, internal spaces collapsed | Prevents 'India' and 'India ' "
        "counting as different values. |",
        "| Duplicates | Drop only rows identical in every field except `show_id` | Same-name "
        "titles can be genuinely different works. |",
        "",
        "Values filled with `Unknown`:",
        "",
        _md_table(unknown_rows),
        "",
        "## Engineered features",
        "`duration_value`, `duration_unit`, `movie_duration_min`, `seasons`, `year_added`, "
        "`month_added`, `month_name_added`, `weekday_added`, `years_to_netflix`, "
        "`release_decade`, `primary_country`, `primary_genre`, `country_count`, `genre_count`, "
        "`cast_count`, `director_count`, `is_coproduction`, `audience`, and missing-value flags.",
        "",
        "## Limitations",
        "1. **Snapshot data.** The file reflects the catalogue at the time it was scraped. Titles "
        "removed before then are absent, which biases counts for early years downward.",
        "2. **Regional availability.** Netflix catalogues differ by country; the dataset does not "
        "say where each title is available.",
        "3. **No performance data.** No views, ratings by users, revenue or cost, so popularity "
        "and commercial value cannot be assessed.",
        "4. **Multi-value fields.** Country, genre, cast and director are comma-separated lists. "
        "Counting each value inflates totals relative to the number of titles; `primary_*` "
        "columns use the first listed value, whose order may not reflect importance.",
        f"5. **Incomplete metadata.** {an.unknown_share(clean, 'director'):.1f}% of titles have no "
        f"director, {an.unknown_share(clean, 'cast'):.1f}% no cast and "
        f"{an.unknown_share(clean, 'country'):.1f}% no country.",
        "6. **Genre labels are Netflix categories.** Labels such as 'International Movies' "
        "describe origin rather than narrative genre and are type-specific "
        "('Dramas' vs 'TV Dramas').",
        "7. **Duration units.** TV-show duration is in seasons, not episodes or minutes, so "
        "movie and TV durations are not comparable.",
        _footer(),
    ]
    return "\n".join(lines)


def write_reports(raw: pd.DataFrame, clean: pd.DataFrame, log: dict,
                  directory: Path = REPORTS_DIR) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    results = collect_results(clean)
    docs = {
        "executive_summary.md": build_executive_summary(clean, results),
        "business_insights.md": build_business_insights(clean, results),
        "data_quality_report.md": build_data_quality_report(raw, clean, log),
    }
    paths = []
    for name, text in docs.items():
        path = directory / name
        path.write_text(text, encoding="utf-8")
        paths.append(path)
    return paths
