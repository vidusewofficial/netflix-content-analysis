# Netflix Content Analysis

**An end-to-end data science project exploring 8,806 Netflix movies and TV shows: what the catalogue contains, where it comes from, how it is rated and how it grew.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-analysis-150458?logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-interactive-3F4F75?logo=plotly&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)

Explore the interactive Netflix Content Analysis dashboard:
https://netflix-content-analysis-vidusew.streamlit.app/
![Dashboard overview](dashboard/screenshots/overview.png)

---

## Contents
- [Project overview](#project-overview)
- [Business problem](#business-problem)
- [Objectives](#objectives)
- [Dataset](#dataset)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Data cleaning methodology](#data-cleaning-methodology)
- [Analytical questions](#analytical-questions)
- [Key findings](#key-findings)
- [Visualizations](#visualizations)
- [Interactive dashboard](#interactive-dashboard)
- [Installation](#installation)
- [How to run](#how-to-run)
- [Limitations](#limitations)
- [Future improvements](#future-improvements)

---

## Project overview
This project takes the public Netflix titles dataset from raw CSV to business-ready insight:

1. **Data understanding:** profiling of schema, completeness, duplicates and data-quality issues.
2. **Cleaning and feature engineering:** a documented, tested, reproducible pipeline (22 engineered features).
3. **Exploratory analysis:** 23 analytical questions, each with a calculation, a chart and an interpretation.
4. **Advanced analysis:** cross-dimensional investigations with chi-square, Kruskal-Wallis, Mann-Whitney U and Spearman tests, reported with effect sizes.
5. **Reporting:** auto-generated executive summary, business insights and data quality reports.
6. **Interactive dashboard:** a Netflix-styled Streamlit app with seven sections and working filters.

## Business problem
A streaming catalogue is a portfolio. Content strategists need to know what the portfolio is made of before deciding what to add: which formats, markets, genres and audiences it covers, and how its composition has shifted. This project answers those **composition questions** from the public catalogue listing. It deliberately stops short of claims about popularity or revenue, which the data cannot support.

## Objectives
- Quantify the movie / TV-show mix and how it changed over time.
- Map the geographic sources of content and how they differ by format.
- Describe the genre landscape, genre combinations and genre diversity by country.
- Characterise formats (movie runtime, TV seasons) and maturity ratings.
- Measure how quickly titles reach Netflix after release.
- Deliver the results as reproducible notebooks, reports and an interactive dashboard.

## Dataset
| | |
| --- | --- |
| Source | [Netflix Movies and TV Shows (Kaggle, Shivam Bansal)](https://www.kaggle.com/datasets/shivamb/netflix-shows) |
| File | `dataset/raw/netflix_titles.csv` |
| Size | 8,807 rows x 12 columns (raw); 8,806 rows x 34 columns (processed) |
| Coverage | Release years 1925-2021; titles added January 2008 to September 2021 |
| Columns | `show_id`, `type`, `title`, `director`, `cast`, `country`, `date_added`, `release_year`, `rating`, `duration`, `listed_in`, `description` |

## Technology stack
| Purpose | Tools |
| --- | --- |
| Data processing | Python, pandas, NumPy |
| Statistics | SciPy (chi-square, Kruskal-Wallis, Mann-Whitney U, Spearman) |
| Static charts | Matplotlib, Seaborn |
| Interactive charts | Plotly |
| Dashboard | Streamlit |
| Analysis environment | Jupyter Notebook |
| Testing | `unittest` (standard library) |

## Project structure
```
netflix-content-analysis/
├── dataset/
│   ├── raw/netflix_titles.csv              # original Kaggle file (never modified)
│   └── processed/
│       ├── netflix_titles_cleaned.csv      # cleaned + engineered data
│       └── cleaning_log.json               # every cleaning decision, machine-readable
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_exploratory_data_analysis.ipynb
│   └── 04_advanced_analysis.ipynb
├── src/
│   ├── config.py                # paths (pathlib) and constants
│   ├── data_loader.py           # loading, schema validation, saving
│   ├── data_cleaning.py         # profiling + cleaning pipeline
│   ├── feature_engineering.py   # derived columns, multi-value helpers
│   ├── analysis.py              # all calculations and statistical tests
│   ├── visualization.py         # 33 static charts + Plotly dark theme
│   └── reporting.py             # Markdown report generator
├── visualizations/              # 33 PNG charts
├── dashboard/
│   ├── app.py                   # Streamlit app
│   └── screenshots/             # real screenshots of the running app
├── reports/
│   ├── executive_summary.md
│   ├── business_insights.md
│   └── data_quality_report.md
├── tests/test_pipeline.py       # 20 unit + real-data tests
├── .streamlit/config.toml       # dashboard theme
├── run_pipeline.py              # one-command rebuild of data, charts and reports
├── requirements.txt
└── README.md
```

## Data cleaning methodology
Full detail is in [`reports/data_quality_report.md`](reports/data_quality_report.md) and notebook 02.

| Issue found | Scale | Treatment | Reasoning |
| --- | --- | --- | --- |
| Missing `director` | 2,634 (29.9%) | `Unknown` + flag | Structural: 91.4% of TV shows lack a director. Imputing names would invent facts |
| Missing `cast` / `country` | 825 / 831 | `Unknown` + flag | Kept in totals, excluded from per-value rankings |
| Missing `rating` | 4 (+3 after repair) | `Unknown` | Cannot be inferred |
| Missing `date_added` | 10 | Left as missing date | Dropped only in time-based analyses |
| Runtime stored in `rating` | 3 titles | Moved to `duration` | Column shift in the source data |
| Hidden duplicate | 1 ("Consequences") | Removed | Identical except a trailing non-breaking space and a new `show_id` |
| Whitespace / trailing commas | 89 values, 5 country lists | Trimmed and normalised | Prevents "India" vs "India " splitting counts |
| Text dates, mixed duration units | all rows | Parsed to datetime; `movie_duration_min` and `seasons` | Minutes and seasons are not comparable |

**Engineered features:** `movie_duration_min`, `seasons`, `year_added`, `month_added`, `weekday_added`, `years_to_netflix`, `release_decade`, `primary_country`, `primary_genre`, `country_count`, `genre_count`, `cast_count`, `director_count`, `is_coproduction`, `audience` (rating band), plus missing-value flags.

**Counting rule:** for comma-separated fields, a title counts once for each listed country, genre or person. Statistical tests use `primary_*` columns so each title is one observation.

## Analytical questions
**Content overview:** (1) total titles, (2-3) movie vs TV split, (4) titles by release year, (5) additions over time.
**Geography:** (6) top 10 countries, (7) country-wise movie/TV split, (8) production concentration, (9) countries skewed to TV or movies.
**Genres:** (10) most common genres, (11) genres by type, (12) genre combinations, (13) genres vs release year.
**Content characteristics:** (14) movie durations, (15) TV seasons, (16) rating distribution, (17) ratings by type, (18) directors, (19) cast.
**Time:** (20) release trends, (21) additions by year and month, (22) release-to-addition lag, (23) movie vs TV evolution.
**Advanced:** country x genre, country x type (chi-square), rating comparisons, runtime by country (Kruskal-Wallis) and decade, season distribution by country, release year vs date added (Spearman, Mann-Whitney), genre co-occurrence, genre diversity (Shannon index).

## Key findings
All numbers come from the analysis outputs in the notebooks and reports.

| # | Finding |
| --- | --- |
| 1 | **Movie-led catalogue:** 6,130 movies (69.6%) vs 2,676 TV shows (30.4%). |
| 2 | **Rapid growth, peak in 2019:** additions went from 82 (2015) to 429 (2016) to a peak of **2,015 in 2019**, then 1,879 in 2020 and 1,498 in 2021 (data ends September 2021). |
| 3 | **No steady shift toward TV:** TV's share of yearly additions moved between 25.0% (2018) and 41.0% (2016), ending at 33.7% in 2021. |
| 4 | **US-centred, long tail:** the US appears on 3,690 titles (46.3% of titles with a known country), then India (1,046) and the UK (806). 122 countries in total; the top 10 hold 75.5% of country tags. |
| 5 | **Country and format are linked:** South Korea (74% TV) and Japan (63% TV) are TV-led; India (8%) and Hong Kong (5%) are almost all film. Chi-square p < 0.001, Cramér's V = 0.34 (moderate). |
| 6 | **Genres:** International Movies (2,751), Dramas (2,426) and Comedies (1,674) lead. The top pairing is Dramas + International Movies (1,482). |
| 7 | **Mature skew:** TV-MA (36.4%) and TV-14 (24.5%) cover 61% of titles. Kids' content is 17.4% of TV shows vs 7.2% of movies (V = 0.15, weak). |
| 8 | **Formats:** median movie 98 min (64.2% run 80-120 min). **67.0% of TV shows have a single season**. Indian films run longest (median 127 min vs 93 for the US). |
| 9 | **Recent titles dominate:** 70.6% were released in 2015 or later. Median release-to-addition gap is 0 years for TV and 2 for movies, and 51.7% of TV shows were added in their release year. |
| 10 | **Genre diversity:** broadest in the US (0.86), Canada (0.83) and UK (0.81); narrowest among top producers in India (0.60). |
| 11 | **Friday releases:** 28% of additions (2,497) happened on a Friday. |

**Read with care:** these describe the catalogue as listed, not what subscribers watch. See [Limitations](#limitations).

## Visualizations
33 charts are generated into [`visualizations/`](visualizations/). A selection:

| | |
| --- | --- |
| ![Type distribution](visualizations/01_type_distribution.png) | ![Additions by year](visualizations/23_additions_by_type_year.png) |
| ![Top countries](visualizations/04_top_countries.png) | ![Country TV share](visualizations/07_country_tv_share.png) |
| ![Genres by type](visualizations/09_genres_by_type.png) | ![Country x genre](visualizations/25_country_genre_heatmap.png) |
| ![Movie duration](visualizations/13_movie_duration.png) | ![Release lag](visualizations/22_release_to_added_lag.png) |

<details>
<summary>All 33 charts</summary>

| File | Question |
| --- | --- |
| `01_type_distribution` | Movie vs TV split |
| `02_release_year_distribution` | Titles by release year |
| `03_additions_by_year` | Titles added per year |
| `04_top_countries` | Top 10 countries |
| `05_country_type_split` | Movie/TV by country |
| `06_country_concentration` | Pareto of country concentration |
| `07_country_tv_share` | TV share vs catalogue average |
| `08_top_genres` | Top 15 genres |
| `09_genres_by_type` | Genres for movies vs TV |
| `10_genre_pairs` | Genre combinations |
| `11_genre_by_decade` | Genre mix by release decade |
| `12_genre_release_year` | Release-year spread per genre |
| `13_movie_duration` | Movie runtime histogram |
| `14_tv_seasons` | Seasons per TV show |
| `15_rating_distribution` | Rating distribution |
| `16_rating_by_type` | Ratings: movies vs TV |
| `17_top_directors` | Top directors |
| `18_top_cast` | Top cast members |
| `19_release_trend_by_type` | Release trend by type |
| `20_additions_by_month` | Additions by month |
| `21_additions_heatmap` | Year x month additions |
| `22_release_to_added_lag` | Release-to-addition gap |
| `23_additions_by_type_year` | Additions by type per year |
| `24_type_share_over_time` | TV share of additions |
| `25_country_genre_heatmap` | Country x genre |
| `26_country_type_share` | Country x type (chi-square) |
| `27_audience_by_type` | Audience bands by type |
| `28_duration_by_country` | Runtime by country (Kruskal-Wallis) |
| `29_duration_by_decade` | Runtime by release decade |
| `30_genre_cooccurrence` | Genre co-occurrence matrix |
| `31_lag_by_year_added` | Age of titles when added |
| `32_release_vs_added` | Release year vs year added |
| `33_genre_diversity` | Genre diversity by country |
</details>

## Interactive dashboard
**NETFLIX CONTENT INSIGHTS** is a dark, Netflix-inspired Streamlit app with seven sections:

| Section | What it shows |
| --- | --- |
| Overview | KPI cards, movie/TV donut, addition trend, top countries, genres and ratings, key findings |
| Geographical insights | World choropleth, top producers (10/15/20), multi-country comparison, single-country deep dive |
| Genre analysis | Genre ranking and treemap, movie vs TV genres, genre trends by release year, genre pairs |
| Content characteristics | Runtime histogram, season distribution, rating distribution and comparison, audience bands |
| Release trends | Release-year trend, yearly and monthly additions, TV share of additions, monthly heatmap |
| Explore titles | Search by title, cast, director or description, with country, genre and rating filters; CSV download |
| Key findings | Live findings for the current filters, labelled **Measured** vs **Interpretation** |

Global sidebar filters (content type, release-year range) apply to every section.

### Screenshots
These are real screenshots of the running app.

| | |
| --- | --- |
| ![Overview](dashboard/screenshots/overview.png) | ![Geography](dashboard/screenshots/geography.png) |
| ![Genres](dashboard/screenshots/genres.png) | ![Characteristics](dashboard/screenshots/characteristics.png) |
| ![Trends](dashboard/screenshots/trends.png) | ![Explore](dashboard/screenshots/explore.png) |
| ![Findings](dashboard/screenshots/findings.png) | |

## Installation
Requires Python 3.10 or newer.

```bash
git clone <your-repository-url>
cd netflix-content-analysis

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

The raw dataset is included in `dataset/raw/`. If it is missing, download `netflix_titles.csv` from [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows) and place it there.

## How to run
All commands run from the project root.

```bash
# 1. Rebuild the processed data, 33 charts and 3 reports (about 15 seconds)
python run_pipeline.py

# 2. Run the tests
python -m unittest discover -s tests -v

# 3. Open the notebooks
jupyter notebook notebooks/

# 4. Launch the dashboard
streamlit run dashboard/app.py
```

The dashboard reads `dataset/processed/netflix_titles_cleaned.csv`. If that file is absent it cleans the raw CSV on the fly. If both are absent it shows download instructions instead of crashing.

## Limitations
1. **Snapshot data:** the file lists titles available when it was collected (up to September 2021). Titles removed earlier are missing, so early-year counts are understated and 2021 is a partial year.
2. **No performance data:** there are no views, user ratings, revenue or costs, so nothing here measures popularity or success.
3. **Regional catalogues:** availability varies by country and is not recorded.
4. **Multi-value fields:** country and genre counts double-count co-productions and multi-genre titles. The order of listed values may not reflect importance.
5. **Incomplete metadata:** 29.9% of titles have no director, 9.4% no country and 9.4% no cast.
6. **TV release years** appear to reflect the latest season for some series (12 TV shows were "added before release"), which understates TV lags.
7. **Genre labels are Netflix categories:** 'International Movies' describes origin, and labels differ between movies and TV.
8. **Association, not causation:** statistical tests show differences beyond chance. With n > 6,000 tiny effects are significant, so effect sizes are reported.

## Future improvements
- Join IMDb or TMDB data to add audience ratings, budgets and episode counts.
- Compare several catalogue snapshots to measure additions *and* removals.
- Apply NLP to `description` (TF-IDF or embeddings) for topic clustering and a content-based recommender.
- Map historical country names (e.g. West Germany, Soviet Union) onto modern ISO codes for the choropleth.
- Add CI (GitHub Actions) to run the tests and pipeline on every push.

---
*Independent portfolio project built on a public dataset. Not affiliated with or endorsed by Netflix.*
