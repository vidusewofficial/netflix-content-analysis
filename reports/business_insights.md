# Business Insights: Netflix Content Analysis

Each insight states the **measured fact** first and then a cautious **interpretation**. Interpretations are hypotheses consistent with the data, not proven causes: the dataset has no viewing, cost or subscriber information.

## 1. Content mix
**Fact.** 6,130 movies (69.6%) vs 2,676 TV shows (30.4%). TV shows' share of yearly additions (years with 50+ additions) ranged from 25.0% (2018) to 41.0% (2016), without a consistent direction.

**Interpretation.** Counting titles understates TV's weight in the catalogue: one TV title can contain many seasons and episodes. Any comparison of investment or viewing time between formats would need episode-level or hours data, which this dataset lacks.

## 2. Catalogue growth
**Fact.** Titles added per year:

| year | titles added |
| --- | --- |
| 2,008 | 2 |
| 2,009 | 2 |
| 2,010 | 1 |
| 2,011 | 13 |
| 2,012 | 3 |
| 2,013 | 11 |
| 2,014 | 24 |
| 2,015 | 82 |
| 2,016 | 429 |
| 2,017 | 1,188 |
| 2,018 | 1,649 |
| 2,019 | 2,015 |
| 2,020 | 1,879 |
| 2,021 | 1,498 |

**Interpretation.** Additions rose sharply to a peak in 2019. This dataset records *current* listings with the date they were added, so titles that were added and later removed are absent. Lower counts for early years therefore partly reflect removals, not only fewer additions.

## 3. Geography
**Fact.** Top 10 countries by titles (co-productions count for each country):

| country | titles |
| --- | --- |
| United States | 3,690 |
| India | 1,046 |
| United Kingdom | 806 |
| Canada | 445 |
| France | 393 |
| Japan | 318 |
| Spain | 232 |
| South Korea | 231 |
| Germany | 226 |
| Mexico | 169 |

16.5% of titles with a known country are co-productions between two or more countries.

**Fact.** Countries (with at least 100 titles) whose catalogue leans most toward TV shows:

| country | Total | Movie | TV Show | TV Show % |
| --- | --- | --- | --- | --- |
| South Korea | 231 | 61 | 170 | 73.6 |
| Japan | 318 | 119 | 199 | 62.6 |
| Australia | 160 | 94 | 66 | 41.2 |
| Mexico | 169 | 111 | 58 | 34.3 |
| United Kingdom | 806 | 534 | 272 | 33.7 |

and most toward movies:

| country | Total | Movie | TV Show | TV Show % |
| --- | --- | --- | --- | --- |
| Hong Kong | 105 | 100 | 5 | 4.8 |
| India | 1,046 | 962 | 84 | 8.0 |
| Nigeria | 103 | 94 | 9 | 8.7 |
| Egypt | 117 | 102 | 15 | 12.8 |
| Germany | 226 | 182 | 44 | 19.5 |

Primary country and content type are statistically associated (chi-square p < 0.001, Cramér's V = 0.34, a moderate association).

**Interpretation.** Sourcing differs by market: titles from South Korea and Japan are mostly series, while titles from Hong Kong and India are mostly films. This describes the catalogue only and says nothing about which format performs better.

## 4. Genres
**Fact.** Most common genre labels for movies: International Movies (2,751), Dramas (2,426), Comedies (1,674), Documentaries (869), Action & Adventure (859).

Most common for TV shows: International TV Shows (1,351), TV Dramas (763), TV Comedies (581), Crime TV Shows (470), Kids' TV (451).

Most frequent genre combinations:

| genre_pair | titles |
| --- | --- |
| Dramas + International Movies | 1,482 |
| Comedies + International Movies | 804 |
| Dramas + Independent Movies | 588 |
| International TV Shows + TV Dramas | 514 |
| Comedies + Dramas | 502 |

Genre diversity of the top 10 countries (normalised Shannon index, 0-1):

| country | titles | distinct_genres | top_genre | top_genre_share_% | diversity_index |
| --- | --- | --- | --- | --- | --- |
| United States | 3,690 | 42 | Dramas | 12.300 | 0.861 |
| Canada | 445 | 37 | Comedies | 10.700 | 0.832 |
| United Kingdom | 806 | 37 | British TV Shows | 12.600 | 0.814 |
| Germany | 226 | 32 | International Movies | 18.400 | 0.750 |
| Mexico | 169 | 31 | International Movies | 17.100 | 0.745 |
| Spain | 232 | 32 | International Movies | 23.700 | 0.727 |
| France | 393 | 35 | International Movies | 22.600 | 0.717 |
| Japan | 318 | 35 | International TV Shows | 20.600 | 0.715 |
| South Korea | 231 | 29 | International TV Shows | 24.100 | 0.657 |
| India | 1,046 | 35 | International Movies | 30.800 | 0.598 |

**Interpretation.** 'International Movies/TV Shows' are Netflix's own catalogue tags for non-US content rather than a narrative genre, so their prominence measures international sourcing. Drama and comedy labels are the most common narrative genres.

## 5. Ratings and audience
**Fact.** Five most common ratings:

| rating | titles | percent |
| --- | --- | --- |
| TV-MA | 3,206 | 36.41 |
| TV-14 | 2,160 | 24.53 |
| TV-PG | 863 | 9.80 |
| R | 799 | 9.07 |
| PG-13 | 490 | 5.56 |

Audience band share within each type (%):

| audience | Movie | TV Show |
| --- | --- | --- |
| Kids | 7.2 | 17.4 |
| Older Kids | 13.5 | 12.1 |
| Teens | 31.3 | 27.4 |
| Adults | 46.7 | 42.9 |
| Not Rated | 1.3 | 0.2 |
| Unknown | 0.1 | 0.1 |

Audience band and content type are associated (chi-square p < 0.001, Cramér's V = 0.15, a weak association). The clearest difference is the kids band: 17.4% of TV shows vs 7.2% of movies.

**Interpretation.** Teen and adult ratings cover 76% of titles, so the catalogue is weighted toward older audiences. Whether this matches subscriber demand cannot be determined from listings alone.

## 6. Formats
**Fact.** Movie runtime: median 98 min, IQR 87-114 min, range 3-312 min. Season counts:

| seasons | titles | percent |
| --- | --- | --- |
| 1 | 1,793 | 67.00 |
| 2 | 425 | 15.88 |
| 3 | 199 | 7.44 |
| 4 | 95 | 3.55 |
| 5 | 65 | 2.43 |
| 6 | 33 | 1.23 |

Median movie runtime differs by primary country (Kruskal-Wallis H = 1,120.1, p < 0.001):

| primary_country | count | median | mean |
| --- | --- | --- | --- |
| India | 927 | 127.0 | 126.5 |
| Nigeria | 87 | 105.0 | 106.7 |
| Spain | 129 | 101.0 | 101.8 |
| Egypt | 98 | 101.0 | 108.1 |
| United Kingdom | 382 | 97.0 | 95.4 |
| France | 149 | 96.0 | 97.1 |
| United States | 2,364 | 93.0 | 92.0 |
| Canada | 187 | 91.0 | 87.7 |

**Interpretation.** 67% of TV titles have a single season. This is consistent with a catalogue rich in limited series, recent launches and licensed single seasons, but the dataset cannot distinguish cancelled shows from miniseries or ongoing shows. Runtime differences between countries are large in some cases (see medians above) and statistically significant, but they describe the titles Netflix lists, not each country's film industry as a whole.

## 7. Timing of additions
**Fact.** Titles added by calendar month (all years):

| month | titles |
| --- | --- |
| January | 738 |
| February | 563 |
| March | 742 |
| April | 764 |
| May | 632 |
| June | 728 |
| July | 827 |
| August | 755 |
| September | 770 |
| October | 759 |
| November | 705 |
| December | 813 |

Busiest month: July (827); quietest: February (563).

Release-to-addition gap by type:

| type | titles | median_years | mean_years | same_year_% | older_than_10y_% | negative_lag_titles |
| --- | --- | --- | --- | --- | --- | --- |
| Movie | 6,130 | 2.00 | 5.73 | 30.38 | 17.54 | 2 |
| TV Show | 2,666 | 0.00 | 2.30 | 51.73 | 4.88 | 12 |

Movies and TV shows differ in this gap (Mann-Whitney U p < 0.001, rank-biserial r = -0.28). Release year and year added are positively correlated (Spearman rho = 0.37).

Median age of titles when added, by year added (years with 50+ additions):

| year_added | count | median | mean |
| --- | --- | --- | --- |
| 2,015 | 82 | 0.00 | 1.34 |
| 2,016 | 429 | 1.00 | 2.94 |
| 2,017 | 1,188 | 1.00 | 3.94 |
| 2,018 | 1,649 | 1.00 | 4.12 |
| 2,019 | 2,015 | 1.00 | 5.27 |
| 2,020 | 1,879 | 1.00 | 4.68 |
| 2,021 | 1,498 | 1.00 | 5.75 |

**Interpretation.** TV shows tend to arrive closer to their release year than movies (a weak effect). This is consistent with series being added as originals or with new seasons (the release year of a series may reflect its latest season), while movies include a larger back-catalogue of older licensed films. The median age at addition stayed near 1 year(s) from 2015 onward, while the mean moved from 1.3 to 5.8 years, meaning a minority of much older titles has a growing effect on the average.

## 8. Talent
**Fact.** 70.1% of titles list a director; only 8.6% of TV shows do. 79.5% of named directors have exactly one title in the catalogue.

Top directors:

| director | titles |
| --- | --- |
| Rajiv Chilaka | 22 |
| Jan Suter | 21 |
| Raúl Campos | 19 |
| Suhas Kadav | 16 |
| Marcus Raboy | 16 |

Top cast members:

| cast | titles |
| --- | --- |
| Anupam Kher | 43 |
| Shah Rukh Khan | 35 |
| Julie Tejwani | 33 |
| Naseeruddin Shah | 32 |
| Takahiro Sakurai | 32 |

**Interpretation.** Directing credits are widely spread, so no single director drives a meaningful share of the catalogue. Frequent cast names reflect the volume of content from particular industries (see geography).

## Supported implications
These follow directly from the measured composition and are framed as questions for further analysis rather than recommendations:

1. **Catalogue gap analysis.** Countries with high title counts but narrow genre diversity (lower index above) are where a catalogue-breadth review would start.
2. **Format strategy needs richer data.** The TV-show share trend is measurable, but evaluating it requires episode counts, viewing hours and costs.
3. **Metadata completeness.** Missing director/cast/country values (see the data quality report) limit talent and geographic analysis; improving them would make these insights more reliable.

---
*Generated automatically by `run_pipeline.py` on 2026-12-19 from `dataset/processed/netflix_titles_cleaned.csv`. Source: [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows).*
