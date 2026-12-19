# Executive Summary: Netflix Content Analysis

## Project
This project analyses the public Netflix titles dataset ([Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows)) to describe what the catalogue contains, where the content comes from, how it is classified and how it has grown. The work covers data quality assessment, cleaning, feature engineering, exploratory and statistical analysis, 33 static charts and an interactive Streamlit dashboard.

## Objectives
1. Profile and clean the raw catalogue data, documenting every decision.
2. Quantify the catalogue's composition by type, country, genre, rating and duration.
3. Describe how additions to the catalogue changed over time.
4. Test whether observed differences (e.g. between countries or content types) are statistically meaningful, without inferring causes.
5. Package the findings in reproducible notebooks, reports and a dashboard.

## Catalogue at a glance

| Metric | Value |
| --- | --- |
| Titles (after cleaning) | 8,806 |
| Movies | 6,130 (69.6%) |
| TV shows | 2,676 (30.4%) |
| Distinct countries | 122 |
| Distinct genre labels | 42 |
| Release years covered | 1925-2021 |
| Years titles were added | 2008-2021 |

## Major findings
1. **Movies dominate.** 69.6% of titles are movies and 30.4% are TV shows.
2. **Additions scaled up quickly and peaked in 2019.** Annual additions first exceeded 100 titles in 2016 and reached 2,015 in 2019. The data for 2021 ends in September, so that year is partial.
3. **TV shows' share of yearly additions has no steady trend.** Across years with at least 50 additions it ranged from 25.0% (2018) to 41.0% (2016) and was 33.7% in 2021.
4. **Production is concentrated.** United States is listed on 3,690 titles (46.3% of titles with a known country), followed by India (1,046).
5. **Country and content type are associated.** A chi-square test on the top 10 primary countries gives p < 0.001 with Cramér's V = 0.34 (moderate association). South Korea (74% TV) and Japan (63%) lean strongly toward TV shows, while Hong Kong (5% TV) is almost entirely movies.
6. **'International Movies' is the most common genre label** (2,751 titles), reflecting the large share of non-US content.
7. **Mature content leads.** 'TV-MA' is the most common rating (36.4% of titles) and 45.5% of titles are rated for adults.
8. **Typical formats.** The median movie runs 98 minutes (64.2% run 80-120 minutes); 67.0% of TV shows have a single season.
9. **Most titles are recent when added.** The median gap between release and addition is 2 year(s) for movies and 0 for TV shows; 52% of TV shows and 30% of movies were added in their release year.

## Conclusions
The catalogue in this snapshot is movie-led, internationally sourced but anchored by a few large producing countries, skewed toward mature ratings, and dominated by recent releases. The dataset describes what is *listed*, not what is *watched*: it contains no viewing, revenue or regional-availability data, so it supports statements about catalogue composition, not about popularity or commercial performance.

See [business_insights.md](business_insights.md) for detail and [data_quality_report.md](data_quality_report.md) for cleaning decisions and limitations.

---
*Generated automatically by `run_pipeline.py` on 2026-12-19 from `dataset/processed/netflix_titles_cleaned.csv`. Source: [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows).*
