# Data Quality Report: Netflix Titles Dataset

## Source
* Dataset: `netflix_titles.csv` from [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows)
* Raw shape: **8,807 rows x 12 columns**
* Cleaned shape: **8,806 rows x 34 columns** (including engineered features)
* The raw file in `dataset/raw/` is never modified; the cleaned file is written to `dataset/processed/netflix_titles_cleaned.csv`.

## Missing values (raw data)

| index | missing | missing % |
| --- | --- | --- |
| director | 2,634 | 29.91 |
| country | 831 | 9.44 |
| cast | 825 | 9.37 |
| date_added | 10 | 0.11 |
| rating | 4 | 0.05 |
| duration | 3 | 0.03 |
| show_id | 0 | 0.00 |
| type | 0 | 0.00 |
| title | 0 | 0.00 |
| release_year | 0 | 0.00 |
| listed_in | 0 | 0.00 |
| description | 0 | 0.00 |

## Duplicate checks (raw data)

| Check | Count |
| --- | --- |
| Exact duplicate rows | 0 |
| Duplicate `show_id` | 0 |
| Identical content under a different `show_id` | 0 |
| Same title + type + release year | 0 |
| Repeated titles (any type/year) | 0 |

Rows removed as genuine duplicates (identical to another row in every field except `show_id` once whitespace, including non-breaking spaces, is normalised): **1** (Consequences).

Titles that share a name but differ in type, year or other metadata (remakes, regional versions, a film and a series with the same name) are distinct catalogue entries and were kept.

## Other data quality issues found
* **Durations stored in `rating`.** 3 movie(s) had a value such as '74 min' in `rating` and an empty `duration` (Louis C.K. 2017, Louis C.K.: Hilarious, Louis C.K.: Live at the Comedy Store). The value was moved to `duration` and `rating` set to missing.
* **Whitespace.** Leading/trailing spaces found in: `title` (1), `date_added` (88). All text fields were trimmed and list fields re-joined as `a, b, c`.
* **`date_added` format.** Stored as text such as 'September 25, 2021'. Converted to datetime; 10 values remain missing (0 present but unparseable).
* **Release after addition.** 14 titles have a `date_added` year earlier than their `release_year` (12 of them TV shows). For series, `release_year` appears to record the latest season rather than the premiere, which would explain this. The rows are kept but excluded from lag histograms.

## Cleaning decisions

| Column | Decision | Reasoning |
| --- | --- | --- |
| `director`, `cast`, `country` | Missing -> `Unknown`, plus `<col>_missing` flag | Missingness is structural (e.g. TV shows rarely list directors). Imputing a name or the modal country would fabricate facts. `Unknown` keeps titles in totals and is excluded from per-value rankings. |
| `rating` | Missing -> `Unknown` | Too few values to impute reliably; a rating cannot be inferred from other fields. |
| `date_added` | Parsed to datetime; missing left as NaT | Dates cannot be guessed; time-based analyses drop these rows explicitly. |
| `duration` | Split into `duration_value` + unit; `movie_duration_min` and `seasons` | Movies are measured in minutes and TV shows in seasons, so they are kept in separate numeric columns. |
| All text | Trimmed, internal spaces collapsed | Prevents 'India' and 'India ' counting as different values. |
| Duplicates | Drop only rows identical in every field except `show_id` | Same-name titles can be genuinely different works. |

Values filled with `Unknown`:

| index | filled with 'Unknown' |
| --- | --- |
| director | 2,634 |
| cast | 825 |
| country | 831 |
| rating | 7 |

## Engineered features
`duration_value`, `duration_unit`, `movie_duration_min`, `seasons`, `year_added`, `month_added`, `month_name_added`, `weekday_added`, `years_to_netflix`, `release_decade`, `primary_country`, `primary_genre`, `country_count`, `genre_count`, `cast_count`, `director_count`, `is_coproduction`, `audience`, and missing-value flags.

## Limitations
1. **Snapshot data.** The file reflects the catalogue at the time it was scraped. Titles removed before then are absent, which biases counts for early years downward.
2. **Regional availability.** Netflix catalogues differ by country; the dataset does not say where each title is available.
3. **No performance data.** No views, ratings by users, revenue or cost, so popularity and commercial value cannot be assessed.
4. **Multi-value fields.** Country, genre, cast and director are comma-separated lists. Counting each value inflates totals relative to the number of titles; `primary_*` columns use the first listed value, whose order may not reflect importance.
5. **Incomplete metadata.** 29.9% of titles have no director, 9.4% no cast and 9.4% no country.
6. **Genre labels are Netflix categories.** Labels such as 'International Movies' describe origin rather than narrative genre and are type-specific ('Dramas' vs 'TV Dramas').
7. **Duration units.** TV-show duration is in seasons, not episodes or minutes, so movie and TV durations are not comparable.

---
*Generated automatically by `run_pipeline.py` on 2026-12-19 from `dataset/processed/netflix_titles_cleaned.csv`. Source: [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows).*
