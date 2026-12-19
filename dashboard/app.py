"""NETFLIX CONTENT INSIGHTS - interactive Streamlit dashboard.

Run from the project root:

    streamlit run dashboard/app.py

Independent portfolio project built on the public Kaggle "Netflix Movies and
TV Shows" dataset. Not affiliated with or endorsed by Netflix.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import analysis as an  # noqa: E402
from src.config import (  # noqa: E402
    AUDIENCE_ORDER,
    CONTENT_TYPES,
    DATASET_URL,
    MONTH_ORDER,
    PROCESSED_DATA_FILE,
    RAW_DATA_FILE,
    UNKNOWN,
)
from src.data_loader import DatasetNotFoundError, load_processed_data, load_raw_data  # noqa: E402
from src.feature_engineering import explode_column, split_values  # noqa: E402
from src.visualization import (  # noqa: E402
    DASH_SINGLE,
    DASH_TYPE_COLORS,
    NETFLIX_MUTED,
    NETFLIX_RED,
    style_plotly,
)

st.set_page_config(
    page_title="Netflix Content Insights",
    page_icon=":material/movie:",
    layout="wide",
    initial_sidebar_state="expanded",
)

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
ALL = "All"


# ---------------------------------------------------------------------------
# Styling (requested Netflix-inspired look; colours live in .streamlit/config.toml)
# ---------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&display=swap');
.nf-brand {padding: 0.25rem 0 1rem 0; border-bottom: 1px solid #262626; margin-bottom: 0.5rem;}
.nf-brand .word {font-family: 'Bebas Neue', Impact, sans-serif; color: #E50914;
  font-size: 3rem; line-height: 0.9; letter-spacing: 0.04em;}
.nf-brand .sub {font-weight: 700; letter-spacing: 0.08em; font-size: 0.95rem; color: #F5F5F1;}
.nf-tagline {font-weight: 700; font-size: 1.05rem; line-height: 1.35; color: #F5F5F1;
  padding-top: 0.75rem; border-top: 1px solid #262626; margin-top: 0.5rem;}
.nf-tagline span {color: #E50914; font-style: italic;}
.nf-hero {position: relative; overflow: hidden; border-radius: 14px; padding: 1.6rem 2rem 1.4rem;
  background: radial-gradient(120% 140% at 100% 0%, rgba(229,9,20,0.55) 0%, rgba(178,7,16,0.25) 35%,
  rgba(20,20,20,0) 70%), linear-gradient(90deg, #0b0b0b 0%, #181818 100%);
  border: 1px solid #2a2a2a;}
.nf-hero::after {content: ""; position: absolute; right: -60px; top: -40px; width: 420px; height: 260px;
  background: repeating-linear-gradient(115deg, rgba(229,9,20,0.0) 0 18px, rgba(229,9,20,0.18) 18px 20px);
  transform: skewX(-12deg); pointer-events: none;}
.nf-hero .word {font-family: 'Bebas Neue', Impact, sans-serif; color: #E50914; font-size: 3.6rem;
  line-height: 0.85; letter-spacing: 0.03em;}
.nf-hero .title {font-weight: 800; font-size: 2.1rem; color: #F5F5F1; line-height: 1.1;
  letter-spacing: 0.01em;}
.nf-hero .page {font-size: 1.05rem; color: #D6D6D6; margin-top: 0.35rem;}
.nf-hero .bar {width: 96px; height: 4px; background: #E50914; border-radius: 2px; margin-top: 0.7rem;}
.nf-hero .filters {margin-top: 0.6rem; font-size: 0.85rem; color: #B3B3B3;}
.nf-finding {border-left: 3px solid #E50914; padding: 0.15rem 0 0.15rem 0.8rem; margin: 0.2rem 0;}
.nf-callout {background: linear-gradient(135deg, #8A050C 0%, #B20710 60%, #E50914 100%);
  border-radius: 12px; padding: 1rem 1.2rem; color: #fff; font-weight: 600; height: 100%;}
.nf-foot {color: #8c8c8c; font-size: 0.8rem; text-align: center; padding-top: 1rem;}
</style>
"""


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading Netflix catalogue...")
def load_data() -> pd.DataFrame:
    """Processed CSV if present, otherwise clean the raw CSV on the fly."""
    try:
        return load_processed_data()
    except DatasetNotFoundError:
        from src.data_cleaning import clean_dataset
        from src.feature_engineering import engineer_features
        raw = load_raw_data()  # raises DatasetNotFoundError if absent too
        clean, _ = clean_dataset(raw)
        return engineer_features(clean)


@st.cache_data(show_spinner=False)
def long_table(column: str) -> pd.DataFrame:
    """Exploded (title, value) pairs for a multi-value column, computed once."""
    keep = [k for k in ("release_year", "year_added") if k != column]
    return explode_column(load_data(), column, keep=keep)


@st.cache_data(show_spinner=False)
def option_lists() -> tuple[list[str], list[str]]:
    df = load_data()
    countries = an.value_counts_multi(df, "country", top_n=None).index.tolist()
    genres = sorted(an.value_counts_multi(df, "listed_in", top_n=None).index.tolist())
    return countries, genres


def show_missing_data_error(exc: Exception) -> None:
    st.error(
        f"""The Netflix dataset was not found.

1. Download `netflix_titles.csv` from [Kaggle]({DATASET_URL}).
2. Save it as `dataset/raw/netflix_titles.csv` inside the project.
3. Optional: run `python run_pipeline.py` to create `dataset/processed/`.
4. Reload this page.

Details: `{exc}`""",
        title="Dataset missing",
        icon=":material/error:",
    )


try:
    DATA = load_data()
except (DatasetNotFoundError, ValueError) as exc:
    st.html(CSS)
    show_missing_data_error(exc)
    st.stop()

COUNTRIES, GENRES = option_lists()
YEAR_MIN, YEAR_MAX = int(DATA["release_year"].min()), int(DATA["release_year"].max())


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
def fmt_int(n: float) -> str:
    return f"{int(n):,}"


def plot(fig: go.Figure, alt: str, height: int = 360, legend: bool = True, key: str | None = None):
    style_plotly(fig, height=height, legend=legend)
    st.plotly_chart(fig, theme=None, config=PLOTLY_CONFIG, alt=alt, key=key)


def card_title(text: str, icon: str, caption: str | None = None) -> None:
    st.markdown(f"#### :red[{icon}] {text}")
    if caption:
        st.caption(caption)


def empty_notice() -> None:
    st.info("No titles match the current filters. Widen the release-year range or change the "
            "content type in the sidebar.", icon=":material/filter_alt_off:")


def filter_by_ids(long: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    return long[long["show_id"].isin(df["show_id"])]


def hbar(series: pd.Series, xlabel: str, color: str = DASH_SINGLE) -> go.Figure:
    s = series.sort_values()
    fig = go.Figure(go.Bar(
        x=s.values, y=s.index.astype(str), orientation="h", marker_color=color,
        text=[f"{v:,}" for v in s.values], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:,} titles<extra></extra>",
    ))
    fig.update_xaxes(title=xlabel, range=[0, s.max() * 1.15 if len(s) else 1])
    fig.update_yaxes(title=None)
    return fig


def type_bars(table: pd.DataFrame, index_name: str, barmode: str = "group",
              orientation: str = "h") -> go.Figure:
    """Grouped/stacked bars with the fixed Movie/TV colours."""
    fig = go.Figure()
    for ctype in CONTENT_TYPES:
        if ctype not in table.columns:
            continue
        if orientation == "h":
            fig.add_bar(y=table.index.astype(str), x=table[ctype], name=ctype, orientation="h",
                        marker_color=DASH_TYPE_COLORS[ctype],
                        hovertemplate=f"%{{y}}<br>{ctype}: %{{x:,}}<extra></extra>")
        else:
            fig.add_bar(x=table.index, y=table[ctype], name=ctype,
                        marker_color=DASH_TYPE_COLORS[ctype],
                        hovertemplate=f"%{{x}}<br>{ctype}: %{{y:,}}<extra></extra>")
    fig.update_layout(barmode=barmode)
    if orientation == "h":
        fig.update_yaxes(title=None, autorange="reversed")
        fig.update_xaxes(title="Titles")
    else:
        fig.update_xaxes(title=index_name)
        fig.update_yaxes(title="Titles")
    return fig


# ---------------------------------------------------------------------------
# Sidebar: brand, navigation, global filters
# ---------------------------------------------------------------------------
st.html(CSS)


def sidebar_filters() -> pd.DataFrame:
    st.markdown("**Global filters**")
    ctype = st.segmented_control(
        "Content type", [ALL, *CONTENT_TYPES], default=ALL, required=True, key="f_type",
        width="stretch",
    )
    years = st.slider("Release year", YEAR_MIN, YEAR_MAX, (YEAR_MIN, YEAR_MAX), key="f_years")
    df = DATA[DATA["release_year"].between(*years)]
    if ctype != ALL:
        df = df[df["type"] == ctype]
    st.caption(f"{len(df):,} of {len(DATA):,} titles selected")
    return df


def describe_filters() -> str:
    t = st.session_state.get("f_type", ALL)
    y = st.session_state.get("f_years", (YEAR_MIN, YEAR_MAX))
    return (f"Showing: {'all content types' if t == ALL else t + 's'} · "
            f"released {y[0]}-{y[1]}")


def hero(page_label: str) -> None:
    st.html(f"""
    <div class="nf-hero">
      <div class="word">NETFLIX</div>
      <div class="title">CONTENT INSIGHTS</div>
      <div class="page">{page_label}</div>
      <div class="bar"></div>
      <div class="filters">{describe_filters()}</div>
    </div>""")


def kpi_row(df: pd.DataFrame) -> None:
    n = len(df)
    movies = int((df["type"] == "Movie").sum())
    shows = int((df["type"] == "TV Show").sum())
    countries = an.value_counts_multi(df, "country", top_n=None)
    with st.container(horizontal=True):
        st.metric("Total titles", fmt_int(n), icon=":material/movie:", border=True)
        st.metric(f"Movies ({movies / n * 100:.1f}%)" if n else "Movies", fmt_int(movies),
                  icon=":material/theaters:", border=True)
        st.metric(f"TV shows ({shows / n * 100:.1f}%)" if n else "TV shows", fmt_int(shows),
                  icon=":material/tv:", border=True)
        st.metric("Countries", fmt_int(len(countries)), icon=":material/public:", border=True,
                  help="Distinct countries listed on at least one title (co-productions count "
                       "every country).")
        span = f"{int(df['release_year'].min())} - {int(df['release_year'].max())}" if n else "-"
        st.metric("Release year range", span, icon=":material/calendar_month:", border=True)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_overview() -> None:
    df = FILTERED
    hero("Explore the stories behind the data")
    kpi_row(df)
    if df.empty:
        empty_notice()
        return

    c1, c2 = st.columns([2, 3])
    with c1, st.container(border=True, height="stretch"):
        card_title("Movies vs TV shows", ":material/donut_large:")
        dist = an.type_distribution(df)
        dist = dist[dist["count"] > 0]
        fig = go.Figure(go.Pie(
            labels=dist.index, values=dist["count"], hole=0.62, sort=False,
            marker={"colors": [DASH_TYPE_COLORS[t] for t in dist.index],
                    "line": {"color": "#141414", "width": 3}},
            textinfo="label+percent", textfont={"size": 13},
            hovertemplate="%{label}: %{value:,} titles (%{percent})<extra></extra>",
        ))
        lead = dist["percent"].idxmax()
        fig.add_annotation(text=f"<b>{dist.loc[lead, 'percent']:.1f}%</b><br>{lead}s",
                           showarrow=False, font={"size": 20})
        plot(fig, f"{lead}s make up {dist.loc[lead, 'percent']:.1f}% of selected titles",
             height=330, legend=False)
    with c2, st.container(border=True, height="stretch"):
        card_title("Content addition trend", ":material/trending_up:",
                   "Titles added to Netflix per year (by date added)")
        t = an.titles_added_by_year(df)
        fig = go.Figure()
        fig.add_bar(x=t.index, y=t.sum(axis=1), name="Total titles", marker_color=DASH_SINGLE,
                    hovertemplate="%{x}: %{y:,} titles added<extra></extra>")
        if "Movie" in t and t["Movie"].sum():
            fig.add_scatter(x=t.index, y=t["Movie"], name="Movies", mode="lines+markers",
                            line={"color": "#F5F5F1", "width": 2},
                            marker={"size": 8, "color": "#F5F5F1",
                                    "line": {"color": "#141414", "width": 2}},
                            hovertemplate="%{x}: %{y:,} movies added<extra></extra>")
        fig.update_xaxes(title="Year added", dtick=1 if len(t) <= 16 else 2)
        fig.update_yaxes(title="Titles added")
        plot(fig, "Titles added to Netflix per year", height=330)

    c1, c2, c3 = st.columns(3)
    with c1, st.container(border=True, height="stretch"):
        card_title("Top 10 countries", ":material/location_on:")
        plot(hbar(an.top_countries(df, 10), "Titles"), "Top 10 countries by title count",
             height=380, legend=False)
    with c2, st.container(border=True, height="stretch"):
        card_title("Most popular genres", ":material/star:", "By catalogue count")
        plot(hbar(an.top_genres(df, 10), "Titles"), "Top 10 genres by title count",
             height=380, legend=False)
    with c3, st.container(border=True, height="stretch"):
        card_title("Content rating distribution", ":material/shield:")
        r = an.rating_distribution(df)
        top = r.head(5)
        other = r.iloc[5:]["titles"].sum()
        s = pd.concat([top["titles"], pd.Series({"Other": other})]) if other else top["titles"]
        pct = s / s.sum() * 100
        fig = go.Figure(go.Bar(x=s.index, y=pct, marker_color=DASH_SINGLE,
                               text=[f"{p:.1f}%" for p in pct], textposition="outside",
                               cliponaxis=False,
                               customdata=s.values,
                               hovertemplate="%{x}: %{customdata:,} titles (%{y:.1f}%)<extra></extra>"))
        fig.update_yaxes(title="Share of titles", ticksuffix="%", range=[0, pct.max() * 1.2])
        fig.update_xaxes(title=None)
        plot(fig, "Share of titles by maturity rating", height=380, legend=False)

    findings_strip(df)


def findings_strip(df: pd.DataFrame) -> None:
    with st.container(border=True):
        card_title("Key findings", ":material/lightbulb:", "Measured on the current selection")
        cols = st.columns([1, 1, 1, 1, 1.2])
        countries = an.top_countries(df, 1)
        known = int((df["country"] != UNKNOWN).sum())
        genres = an.top_genres(df, 2)
        rating = df.loc[df["rating"] != UNKNOWN, "rating"].value_counts()
        added = an.titles_added_by_year(df, by_type=False)["titles"]
        items = [
            (":material/insights:",
             f"Additions peaked in **{int(added.idxmax())}** with **{int(added.max()):,}** titles."
             if len(added) else "No dated additions in this selection."),
            (":material/public:",
             f"**{countries.index[0]}** is the largest contributor, on "
             f"**{countries.iloc[0] / known * 100:.1f}%** of titles with a known country."
             if len(countries) and known else "No country data in this selection."),
            (":material/theaters:",
             f"**{genres.index[0]}**" + (f" and **{genres.index[1]}**" if len(genres) > 1 else "")
             + " are the most common genre labels." if len(genres) else "No genre data."),
            (":material/shield:",
             f"**{rating.index[0]}** is the most common rating "
             f"(**{rating.iloc[0] / len(df) * 100:.1f}%** of titles)." if len(rating) else
             "No rating data."),
        ]
        for col, (icon, text) in zip(cols, items):
            with col:
                st.markdown(f"### :red[{icon}]")
                st.markdown(text)
        with cols[4]:
            n_countries = len(an.value_counts_multi(df, "country", top_n=None))
            n_genres = len(an.value_counts_multi(df, "listed_in", top_n=None))
            movie_pct = (df["type"] == "Movie").mean() * 100
            st.html(f"""<div class="nf-callout">{len(df):,} titles: {movie_pct:.0f}% movies,
            {100 - movie_pct:.0f}% TV shows, from {n_countries} countries across {n_genres}
            genre labels.</div>""")


def page_geography() -> None:
    df = FILTERED
    hero("Where Netflix content comes from")
    if df.empty:
        empty_notice()
        return
    long = filter_by_ids(long_table("country"), df)
    counts = long["country"].value_counts()

    with st.container(border=True):
        card_title("Global content map", ":material/map:",
                   "Titles per country; co-productions count for every listed country. "
                   f"{an.unknown_share(df, 'country'):.1f}% of selected titles list no country.")
        cdf = counts.rename_axis("country").reset_index(name="titles")
        fig = px.choropleth(cdf, locations="country", locationmode="country names", color="titles",
                            color_continuous_scale=["#3a0a0d", "#8A050C", "#E50914", "#FF8A8F"],
                            hover_name="country", hover_data={"country": False, "titles": ":,"})
        fig.update_geos(bgcolor="rgba(0,0,0,0)", showframe=False, showcoastlines=False,
                        showcountries=True, countrycolor="#333", landcolor="#262626",
                        showland=True, projection_type="natural earth",
                        projection_rotation={"lon": 0, "lat": 0}, center={"lon": 0, "lat": 15},
                        lataxis_range=[-58, 85], lonaxis_range=[-180, 180], fitbounds=False)
        fig.update_layout(coloraxis_colorbar={"title": "Titles", "tickfont": {"color": NETFLIX_MUTED}})
        plot(fig, "World map of Netflix titles by country", height=440, legend=False)
        st.caption("Historical names in the data (e.g. 'West Germany', 'Soviet Union') may not "
                   "appear on the modern map; they are still counted in the tables.")

    c1, c2 = st.columns(2)
    with c1, st.container(border=True, height="stretch"):
        card_title("Top producing countries", ":material/leaderboard:",
                   "Movies and TV shows per country")
        n = st.segmented_control("Countries shown", [10, 15, 20], default=10, required=True,
                                 key="geo_topn")
        table = (long.groupby(["country", "type"]).size().unstack(fill_value=0)
                 .reindex(columns=CONTENT_TYPES, fill_value=0))
        table = table.loc[table.sum(axis=1).sort_values(ascending=False).index[:n]]
        plot(type_bars(table, "Country", barmode="stack"), f"Top {n} countries by titles",
             height=max(380, n * 26))
    with c2, st.container(border=True, height="stretch"):
        card_title("Compare countries", ":material/compare_arrows:",
                   "Share of each country's titles that are TV shows")
        default = counts.index[:5].tolist()
        chosen = st.multiselect("Countries to compare", COUNTRIES, default=default,
                                key="geo_compare", max_selections=12)
        if chosen:
            sub = long[long["country"].isin(chosen)]
            t = (sub.groupby(["country", "type"]).size().unstack(fill_value=0)
                 .reindex(index=chosen, columns=CONTENT_TYPES, fill_value=0))
            pct = t.div(t.sum(axis=1).replace(0, 1), axis=0) * 100
            fig = go.Figure()
            for ctype in CONTENT_TYPES:
                fig.add_bar(y=pct.index, x=pct[ctype], name=ctype, orientation="h",
                            marker_color=DASH_TYPE_COLORS[ctype], customdata=t[ctype],
                            text=[f"{v:.0f}%" if v >= 6 else "" for v in pct[ctype]],
                            textposition="inside", insidetextanchor="middle",
                            hovertemplate=f"%{{y}}<br>{ctype}: %{{customdata:,}} "
                                          f"(%{{x:.1f}}%)<extra></extra>")
            fig.update_layout(barmode="stack")
            fig.update_xaxes(title="Share of the country's titles", ticksuffix="%", range=[0, 100])
            fig.update_yaxes(autorange="reversed", title=None)
            plot(fig, "Movie vs TV share for selected countries", height=max(300, len(chosen) * 42))
        else:
            st.info("Pick at least one country.", icon=":material/info:")

    with st.container(border=True):
        card_title("Country deep dive", ":material/travel_explore:")
        country = st.selectbox("Country", COUNTRIES, index=0, key="geo_country")
        ids = long.loc[long["country"] == country, "show_id"]
        cdf = df[df["show_id"].isin(ids)]
        if cdf.empty:
            st.info(f"No selected titles list {country}.", icon=":material/info:")
            return
        with st.container(horizontal=True):
            st.metric("Titles", fmt_int(len(cdf)), border=True)
            st.metric("Movies", fmt_int((cdf["type"] == "Movie").sum()), border=True)
            st.metric("TV shows", fmt_int((cdf["type"] == "TV Show").sum()), border=True)
            st.metric("Co-productions", f"{cdf['is_coproduction'].mean() * 100:.1f}%", border=True,
                      help="Share of this country's titles that list more than one country.")
        d1, d2 = st.columns(2)
        with d1:
            plot(hbar(an.top_genres(cdf, 10), "Titles"), f"Top genres for {country}",
                 height=360, legend=False)
        with d2:
            t = an.titles_added_by_year(cdf)
            plot(type_bars(t, "Year added", barmode="stack", orientation="v"),
                 f"Titles from {country} added per year", height=360)


def page_genres() -> None:
    df = FILTERED
    hero("What kinds of stories fill the catalogue")
    if df.empty:
        empty_notice()
        return
    long = filter_by_ids(long_table("listed_in"), df)

    c1, c2 = st.columns(2)
    with c1, st.container(border=True, height="stretch"):
        card_title("Most popular genres", ":material/star:",
                   "Titles carrying each genre label (a title can have up to three)")
        n = st.slider("Genres shown", 5, 30, 15, key="genre_topn")
        plot(hbar(long["listed_in"].value_counts().head(n), "Titles"), f"Top {n} genres",
             height=max(380, n * 24), legend=False)
    with c2, st.container(border=True, height="stretch"):
        card_title("Genre distribution", ":material/donut_small:",
                   "Share of all genre labels; smaller genres grouped as Other")
        vc = long["listed_in"].value_counts()
        top = vc.head(10)
        s = pd.concat([top, pd.Series({"Other": vc.iloc[10:].sum()})]) if len(vc) > 10 else top
        colors = ["#4a4a4a" if g == "Other" else DASH_SINGLE for g in s.index]
        fig = go.Figure(go.Treemap(
            labels=s.index, parents=[""] * len(s), values=s.values, sort=True,
            marker={"colors": colors, "line": {"color": "#141414", "width": 3}},
            texttemplate="%{label}<br>%{percentRoot:.1%}",
            hovertemplate="%{label}: %{value:,} labels (%{percentRoot:.1%})<extra></extra>",
        ))
        plot(fig, "Genre share treemap", height=max(380, n * 24) + 60, legend=False)

    with st.container(border=True):
        card_title("Genre comparison by content type", ":material/compare:",
                   "Netflix genre labels are type-specific (e.g. 'Dramas' vs 'TV Dramas')")
        cols = st.columns(2)
        for col, ctype in zip(cols, CONTENT_TYPES):
            with col:
                st.markdown(f"**{ctype}s**")
                s = long.loc[long["type"] == ctype, "listed_in"].value_counts().head(10)
                if s.empty:
                    st.caption(f"No {ctype.lower()}s in the current selection.")
                else:
                    plot(hbar(s, "Titles", DASH_TYPE_COLORS[ctype]), f"Top {ctype} genres",
                         height=360, legend=False, key=f"genre_type_{ctype}")

    with st.container(border=True):
        card_title("Genre trends", ":material/show_chart:",
                   "Titles per release year for the genres you choose")
        default = long["listed_in"].value_counts().head(3).index.tolist()
        picked = st.multiselect("Genres", GENRES, default=default, key="genre_pick",
                                max_selections=5)
        start = st.slider("From release year", YEAR_MIN, YEAR_MAX, max(YEAR_MIN, 1990),
                          key="genre_from")
        if picked:
            sub = long[long["listed_in"].isin(picked) & (long["release_year"] >= start)]
            t = (sub.groupby(["release_year", "listed_in"]).size().unstack(fill_value=0)
                 .reindex(columns=picked, fill_value=0))
            palette = [NETFLIX_RED, "#F6A5AB", "#B3B3B3", "#FFB020", "#5DA9E9"]
            fig = go.Figure()
            for g, color in zip(picked, palette):
                fig.add_scatter(x=t.index, y=t[g], name=g, mode="lines",
                                line={"color": color, "width": 2.5},
                                hovertemplate=f"{g}<br>%{{x}}: %{{y:,}} titles<extra></extra>")
            fig.update_xaxes(title="Release year")
            fig.update_yaxes(title="Titles")
            plot(fig, "Titles per release year for selected genres", height=380)
        else:
            st.info("Pick at least one genre.", icon=":material/info:")

    with st.container(border=True):
        card_title("Genre combinations", ":material/join:", "Pairs of labels on the same title")
        plot(hbar(an.genre_pairs(df, 12), "Titles"), "Most common genre pairs", height=420,
             legend=False)


def page_characteristics() -> None:
    df = FILTERED
    hero("Runtime, seasons and maturity ratings")
    if df.empty:
        empty_notice()
        return
    movies = df["movie_duration_min"].dropna().astype(float)
    seasons = df["seasons"].dropna().astype(int)

    c1, c2 = st.columns(2)
    with c1, st.container(border=True, height="stretch"):
        card_title("Movie duration distribution", ":material/schedule:")
        if movies.empty:
            st.caption("No movies in the current selection.")
        else:
            with st.container(horizontal=True):
                st.metric("Median", f"{movies.median():.0f} min", border=True)
                st.metric("Average", f"{movies.mean():.0f} min", border=True)
                st.metric("80-120 min", f"{movies.between(80, 120).mean() * 100:.0f}%",
                          border=True)
            fig = go.Figure(go.Histogram(x=movies, xbins={"size": 5}, marker_color=DASH_TYPE_COLORS["Movie"],
                                         marker_line={"color": "#141414", "width": 1},
                                         hovertemplate="%{x} min: %{y:,} movies<extra></extra>"))
            fig.add_vline(x=movies.median(), line_dash="dash", line_color="#F5F5F1",
                          annotation_text=f"median {movies.median():.0f} min",
                          annotation_font_color="#F5F5F1")
            fig.update_xaxes(title="Duration (minutes)")
            fig.update_yaxes(title="Movies")
            plot(fig, "Histogram of movie durations", height=340, legend=False)
    with c2, st.container(border=True, height="stretch"):
        card_title("TV show season distribution", ":material/video_library:")
        if seasons.empty:
            st.caption("No TV shows in the current selection.")
        else:
            with st.container(horizontal=True):
                st.metric("Single season", f"{(seasons == 1).mean() * 100:.0f}%", border=True)
                st.metric("3+ seasons", f"{(seasons >= 3).mean() * 100:.0f}%", border=True)
                st.metric("Longest", f"{seasons.max()} seasons", border=True)
            vc = seasons.value_counts().sort_index()
            fig = go.Figure(go.Bar(x=vc.index.astype(str), y=vc.values,
                                   marker_color=DASH_TYPE_COLORS["TV Show"],
                                   text=[f"{v:,}" for v in vc.values], textposition="outside",
                                   cliponaxis=False,
                                   hovertemplate="%{x} season(s): %{y:,} shows<extra></extra>"))
            fig.update_xaxes(title="Seasons", type="category")
            fig.update_yaxes(title="TV shows")
            plot(fig, "TV shows by number of seasons", height=340, legend=False)

    c1, c2 = st.columns(2)
    with c1, st.container(border=True, height="stretch"):
        card_title("Content rating distribution", ":material/shield:")
        r = an.rating_distribution(df)
        fig = go.Figure(go.Bar(x=r.index, y=r["titles"], marker_color=DASH_SINGLE,
                               customdata=r["percent"],
                               hovertemplate="%{x}: %{y:,} titles (%{customdata:.1f}%)<extra></extra>"))
        fig.update_xaxes(title="Rating")
        fig.update_yaxes(title="Titles")
        plot(fig, "Titles per maturity rating", height=360, legend=False)
    with c2, st.container(border=True, height="stretch"):
        card_title("Rating comparison by type", ":material/balance:",
                   "Share of each type's titles; bars of one colour sum to 100%")
        t = an.rating_distribution(df, by_type=True)
        t = t[t["Total"] >= 10]
        pct = t[CONTENT_TYPES].div(t[CONTENT_TYPES].sum().replace(0, 1), axis=1) * 100
        fig = go.Figure()
        for ctype in CONTENT_TYPES:
            if t[ctype].sum():
                fig.add_bar(x=pct.index, y=pct[ctype], name=ctype,
                            marker_color=DASH_TYPE_COLORS[ctype], customdata=t[ctype],
                            hovertemplate=f"%{{x}} · {ctype}: %{{customdata:,}} "
                                          f"(%{{y:.1f}}%)<extra></extra>")
        fig.update_layout(barmode="group")
        fig.update_xaxes(title="Rating")
        fig.update_yaxes(title="Share within type", ticksuffix="%")
        plot(fig, "Rating mix of movies vs TV shows", height=360)

    with st.container(border=True):
        card_title("Target audience", ":material/family_restroom:",
                   "Ratings grouped into audience bands")
        a = an.audience_by_type(df, normalize=False)
        a = a.reindex([x for x in AUDIENCE_ORDER if x in a.index])
        fig = go.Figure()
        shades = {"Kids": "#FBD5D7", "Older Kids": "#F28B91", "Teens": "#E50914",
                  "Adults": "#8A050C", "Not Rated": "#6b6b6b", UNKNOWN: "#444444"}
        totals = a.sum()
        for band in a.index:
            vals = a.loc[band] / totals.replace(0, 1) * 100
            fig.add_bar(y=a.columns, x=vals, name=band, orientation="h",
                        marker_color=shades.get(band, "#777"), customdata=a.loc[band],
                        text=[f"{v:.0f}%" if v >= 5 else "" for v in vals],
                        textposition="inside", insidetextanchor="middle",
                        hovertemplate=f"%{{y}} · {band}: %{{customdata:,}} (%{{x:.1f}}%)<extra></extra>")
        fig.update_layout(barmode="stack")
        fig.update_xaxes(title="Share of titles", ticksuffix="%", range=[0, 100])
        fig.update_yaxes(title=None)
        plot(fig, "Audience band share by content type", height=260)


def page_trends() -> None:
    df = FILTERED
    hero("How the catalogue grew over time")
    if df.empty:
        empty_notice()
        return
    c1, c2 = st.columns(2)
    with c1, st.container(border=True, height="stretch"):
        card_title("Titles released by year", ":material/history:",
                   "Original release year of titles in the catalogue")
        t = an.titles_by_release_year(df)
        start = st.slider("From", YEAR_MIN, YEAR_MAX, max(YEAR_MIN, 1980), key="trend_from")
        t = t[t.index >= start]
        fig = go.Figure()
        for ctype in CONTENT_TYPES:
            if t[ctype].sum():
                fig.add_scatter(x=t.index, y=t[ctype], name=ctype, mode="lines",
                                line={"color": DASH_TYPE_COLORS[ctype], "width": 2.5},
                                hovertemplate=f"%{{x}}: %{{y:,}} {ctype.lower()}s<extra></extra>")
        fig.update_xaxes(title="Release year")
        fig.update_yaxes(title="Titles")
        plot(fig, "Titles by release year and type", height=360)
    with c2, st.container(border=True, height="stretch"):
        card_title("Content additions by year", ":material/add_circle:",
                   "Titles added to Netflix each year, by type")
        t = an.titles_added_by_year(df)
        plot(type_bars(t, "Year added", barmode="stack", orientation="v"),
             "Titles added per year by type", height=430)

    c1, c2 = st.columns(2)
    with c1, st.container(border=True, height="stretch"):
        card_title("Content additions by month", ":material/calendar_month:",
                   "All years combined")
        m = an.titles_added_by_month(df, by_type=True)
        m.index = [x[:3] for x in m.index]
        plot(type_bars(m, "Month added", barmode="stack", orientation="v"),
             "Titles added by calendar month", height=360)
    with c2, st.container(border=True, height="stretch"):
        card_title("Movie vs TV show share of additions", ":material/percent:",
                   "Years with at least 20 additions")
        share = an.type_share_over_time(df, "year_added", min_titles=20)
        if share.empty:
            st.caption("Not enough dated additions in this selection.")
        else:
            fig = go.Figure()
            for ctype in CONTENT_TYPES:
                fig.add_scatter(x=share.index, y=share[ctype], name=ctype, mode="lines+markers",
                                line={"color": DASH_TYPE_COLORS[ctype], "width": 2.5},
                                marker={"size": 8},
                                hovertemplate=f"%{{x}}: %{{y:.1f}}% {ctype.lower()}s<extra></extra>")
            fig.update_xaxes(title="Year added", dtick=1)
            fig.update_yaxes(title="Share of additions", ticksuffix="%", range=[0, 100])
            plot(fig, "Share of additions by type per year", height=360)

    with st.container(border=True):
        card_title("Monthly additions heatmap", ":material/grid_on:")
        h = an.additions_year_month_matrix(df)
        if h.empty:
            st.caption("No dated additions in this selection.")
        else:
            fig = go.Figure(go.Heatmap(
                z=h.values, x=h.columns, y=h.index.astype(str),
                colorscale=[[0, "#1a1a1a"], [0.3, "#5c0409"], [0.7, "#B20710"], [1, "#FF4D55"]],
                hovertemplate="%{x} %{y}: %{z:,} titles<extra></extra>",
                colorbar={"title": "Titles", "tickfont": {"color": NETFLIX_MUTED}},
            ))
            fig.update_yaxes(title="Year added", autorange="reversed", type="category")
            fig.update_xaxes(title="Month added")
            plot(fig, "Heatmap of titles added per month and year", height=max(320, len(h) * 26),
                 legend=False)


def page_explore() -> None:
    hero("Search and filter the full title list")
    base = FILTERED
    with st.container(border=True):
        st.caption("Content type and release year come from the sidebar filters.")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            query = st.text_input("Search", placeholder="Title, cast, director or description",
                                  key="ex_query", width=380)
            country = st.selectbox("Country", [ALL, *COUNTRIES], key="ex_country", width=220)
            genre = st.selectbox("Genre", [ALL, *GENRES], key="ex_genre", width=240)
            rating = st.selectbox("Rating", [ALL, *sorted(base["rating"].unique())],
                                  key="ex_rating", width=140)
    df = base
    if query:
        q = query.strip()
        hay = (df["title"] + " " + df["cast"] + " " + df["director"] + " "
               + df["description"].fillna(""))
        df = df.loc[hay.str.contains(q, case=False, regex=False).astype(bool)]
    if country != ALL:
        df = df.loc[df["country"].map(lambda v: country in split_values(v)).astype(bool)]
    if genre != ALL:
        df = df.loc[df["listed_in"].map(lambda v: genre in split_values(v)).astype(bool)]
    if rating != ALL:
        df = df.loc[df["rating"] == rating]

    st.markdown(f"**{len(df):,}** matching titles")
    if df.empty:
        st.info("No titles match. Try a shorter search or clear a filter.",
                icon=":material/search_off:")
        return
    cols = ["title", "type", "release_year", "date_added", "country", "listed_in", "rating",
            "duration", "director", "cast", "description"]
    view = df[cols].sort_values(["date_added", "title"], ascending=[False, True])
    st.dataframe(
        view, hide_index=True, height=560, key="ex_table",
        alt="Table of Netflix titles matching the filters",
        column_config={
            "title": st.column_config.TextColumn("Title", width="medium", pinned=True),
            "type": st.column_config.TextColumn("Type", width="small"),
            "release_year": st.column_config.NumberColumn("Released", format="%d", width="small"),
            "date_added": st.column_config.DateColumn("Added", format="YYYY-MM-DD", width=100),
            "country": st.column_config.TextColumn("Country"),
            "listed_in": st.column_config.TextColumn("Genres"),
            "rating": st.column_config.TextColumn("Rating", width="small"),
            "duration": st.column_config.TextColumn("Duration", width="small"),
            "director": st.column_config.TextColumn("Director"),
            "cast": st.column_config.TextColumn("Cast"),
            "description": st.column_config.TextColumn("Description", width="large"),
        },
    )
    st.download_button("Download results as CSV", view.to_csv(index=False).encode("utf-8"),
                       file_name="netflix_titles_filtered.csv", mime="text/csv",
                       icon=":material/download:")


def page_findings() -> None:
    df = FILTERED
    hero("Automatically calculated findings")
    if df.empty:
        empty_notice()
        return
    st.caption("**Measured facts** are computed live from the current selection. "
               "**Interpretations** are cautious readings of those facts; the dataset has no "
               "viewing, revenue or regional-availability data, so it cannot show causes.")

    n = len(df)
    types = an.type_distribution(df)
    added = an.titles_added_by_year(df, by_type=False)["titles"]
    countries = an.top_countries(df, 3)
    known_country = int((df["country"] != UNKNOWN).sum())
    genres = an.top_genres(df, 3)
    ratings = df.loc[df["rating"] != UNKNOWN, "rating"].value_counts()
    adults = (df["audience"] == "Adults").mean() * 100
    movies = df["movie_duration_min"].dropna().astype(float)
    seasons = df["seasons"].dropna()
    lag = df["years_to_netflix"].dropna().astype(float)
    lag = lag[lag >= 0]
    coprod = df.loc[df["country"] != UNKNOWN, "is_coproduction"].mean() * 100 if known_country else 0
    last_date = df["date_added"].max()

    findings: list[tuple[str, str, str | None]] = []
    findings.append((
        "Content mix",
        f"{n:,} titles: {types.loc['Movie', 'count']:,} movies ({types.loc['Movie', 'percent']:.1f}%) "
        f"and {types.loc['TV Show', 'count']:,} TV shows ({types.loc['TV Show', 'percent']:.1f}%).",
        "Title counts understate TV's weight: one TV title can hold many seasons and episodes."
        if types.loc["TV Show", "count"] else None,
    ))
    if len(added):
        partial = pd.notna(last_date) and last_date.month < 12 and int(added.index.max()) == last_date.year
        findings.append((
            "Catalogue growth",
            f"Additions peaked in {int(added.idxmax())} ({int(added.max()):,} titles). "
            f"Dated additions span {int(added.index.min())}-{int(added.index.max())}"
            + (f"; the last year is partial (data ends {last_date:%B %Y})." if partial else "."),
            "The data lists titles available when it was collected, so titles removed earlier "
            "are missing and early-year counts are understated.",
        ))
    if len(countries) and known_country:
        findings.append((
            "Geography",
            "Top producers: " + ", ".join(
                f"{c} ({v:,}, {v / known_country * 100:.1f}%)" for c, v in countries.items())
            + f". {coprod:.1f}% of titles with a known country are co-productions.",
            "Production is concentrated in a few markets, with a long tail of countries "
            "contributing small numbers of titles.",
        ))
    if len(genres):
        findings.append((
            "Genres",
            "Most common labels: " + ", ".join(f"{g} ({v:,})" for g, v in genres.items()) + ".",
            "'International' labels are Netflix tags for non-US origin, so their prominence "
            "reflects global sourcing rather than a narrative genre."
            if any("International" in g for g in genres.index) else None,
        ))
    if len(ratings):
        findings.append((
            "Ratings",
            f"Most common rating: {ratings.index[0]} ({ratings.iloc[0] / n * 100:.1f}%). "
            f"{adults:.1f}% of titles are rated for adults (TV-MA, R, NC-17).",
            "The catalogue leans toward mature audiences; whether this matches demand cannot "
            "be judged from listings alone.",
        ))
    if len(movies):
        findings.append((
            "Movie length",
            f"Median movie runtime {movies.median():.0f} min; "
            f"{movies.between(80, 120).mean() * 100:.1f}% run 80-120 min.",
            None,
        ))
    if len(seasons):
        findings.append((
            "TV seasons",
            f"{(seasons == 1).mean() * 100:.1f}% of TV shows have one season; "
            f"{(seasons >= 3).mean() * 100:.1f}% have three or more.",
            "Single-season titles include miniseries, new launches and cancelled shows; the "
            "data cannot tell these apart.",
        ))
    if len(lag):
        by_type = df.dropna(subset=["years_to_netflix"]).groupby("type")["years_to_netflix"].median()
        findings.append((
            "Time to Netflix",
            f"Median gap between release and addition: {lag.median():.0f} year(s) overall ("
            + ", ".join(f"{t.lower()}s {v:.0f}" for t, v in by_type.items()) + ")"
            + f". {(lag == 0).mean() * 100:.1f}% were added in their release year.",
            None,
        ))

    for i in range(0, len(findings), 2):
        cols = st.columns(2)
        for col, (title, fact, interp) in zip(cols, findings[i:i + 2]):
            with col, st.container(border=True, height="stretch"):
                st.markdown(f"#### {title}")
                st.markdown(":red-badge[:material/straighten: Measured]")
                st.markdown(fact)
                if interp:
                    st.markdown(":gray-badge[:material/psychology: Interpretation]")
                    st.markdown(f"*{interp}*")


# ---------------------------------------------------------------------------
# Navigation + app shell
# ---------------------------------------------------------------------------
PAGES = [
    st.Page(page_overview, title="Overview", icon=":material/home:", default=True,
            url_path="overview"),
    st.Page(page_geography, title="Geographical insights", icon=":material/public:",
            url_path="geography"),
    st.Page(page_genres, title="Genre analysis", icon=":material/play_arrow:", url_path="genres"),
    st.Page(page_characteristics, title="Content characteristics", icon=":material/bar_chart:",
            url_path="characteristics"),
    st.Page(page_trends, title="Release trends", icon=":material/calendar_month:",
            url_path="trends"),
    st.Page(page_explore, title="Explore titles", icon=":material/search:", url_path="explore"),
    st.Page(page_findings, title="Key findings", icon=":material/lightbulb:", url_path="findings"),
]
current = st.navigation(PAGES, position="hidden")

with st.sidebar:
    st.html('<div class="nf-brand"><div class="word">NETFLIX</div>'
            '<div class="sub">CONTENT INSIGHTS</div></div>')
    for page in PAGES:
        st.page_link(page, width="stretch")
    st.divider()
    FILTERED = sidebar_filters()
    st.html('<div class="nf-tagline">Discover.<br>Analyze.<br>Explore <span>Netflix.</span></div>')

current.run()

st.html('<div class="nf-foot">Independent portfolio project using the public Kaggle '
        '"Netflix Movies and TV Shows" dataset. Not affiliated with Netflix.</div>')
