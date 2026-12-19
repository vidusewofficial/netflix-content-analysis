"""Chart builders.

* Static, publication-style charts (Matplotlib / Seaborn) used by the
  notebooks and saved as PNG files in ``visualizations/``. They use a light
  background for analytical clarity.
* Interactive Plotly helpers styled with the dark, Netflix-inspired identity
  used by the Streamlit dashboard.

Colour roles are fixed: a content type always keeps the same colour in every
chart, whatever the filter or ranking.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

from . import analysis as an
from .config import CONTENT_TYPES, MONTH_ORDER, UNKNOWN, VISUALIZATIONS_DIR

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NETFLIX_RED = "#E50914"
NETFLIX_DARK_RED = "#B20710"
NETFLIX_BLACK = "#141414"
NETFLIX_CARD = "#1F1F1F"
NETFLIX_WHITE = "#F5F5F1"
NETFLIX_MUTED = "#B3B3B3"

# Static (light background) charts
STATIC_TYPE_COLORS = {"Movie": NETFLIX_RED, "TV Show": "#221F1F"}
STATIC_SINGLE = NETFLIX_DARK_RED
STATIC_TEXT = "#222222"
STATIC_MUTED = "#6B6B6B"

# Dashboard (dark background) charts
DASH_TYPE_COLORS = {"Movie": NETFLIX_RED, "TV Show": "#F6A5AB"}
DASH_SINGLE = NETFLIX_RED


# ---------------------------------------------------------------------------
# Static chart helpers
# ---------------------------------------------------------------------------
def set_static_style() -> None:
    """Consistent Matplotlib/Seaborn defaults for every saved figure."""
    sns.set_theme(style="white", context="notebook")
    plt.rcParams.update({
        "figure.figsize": (11, 6),
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.family": "sans-serif",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 26,
        "axes.labelsize": 11,
        "axes.labelcolor": STATIC_TEXT,
        "axes.edgecolor": "#CCCCCC",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": "#E6E6E6",
        "grid.linewidth": 0.8,
        "xtick.color": STATIC_MUTED,
        "ytick.color": STATIC_MUTED,
        "legend.frameon": False,
    })


def _truncated_reds(low: float = 0.25):
    """'Reds' without its near-white end, so small values stay visible on white."""
    from matplotlib.colors import LinearSegmentedColormap
    base = plt.get_cmap("Reds")
    return LinearSegmentedColormap.from_list("reds_trunc", base(np.linspace(low, 1, 256)))


def save_figure(fig: plt.Figure, name: str, directory: Path = VISUALIZATIONS_DIR) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.png"
    fig.savefig(path, facecolor="white")
    return path


def _subtitle(ax: plt.Axes, text: str) -> None:
    ax.annotate(text, xy=(0, 1), xycoords="axes fraction", xytext=(0, 6),
                textcoords="offset points", fontsize=10, color=STATIC_MUTED, va="bottom")


def _thousands(ax: plt.Axes, axis: str = "y") -> None:
    fmt = mticker.FuncFormatter(lambda v, _: f"{v:,.0f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _hbar(series: pd.Series, title: str, xlabel: str, subtitle: str | None = None,
          color: str = STATIC_SINGLE, figsize=(10, 6), fmt: str = "{:,.0f}") -> plt.Figure:
    """Horizontal bar chart, largest at the top, values labelled at bar ends."""
    s = series.sort_values()
    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.barh(s.index.astype(str), s.values, color=color, height=0.7)
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.bar_label(bars, labels=[fmt.format(v) for v in s.values], padding=4, fontsize=9,
                 color=STATIC_TEXT)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("")
    ax.set_title(title)
    if subtitle:
        _subtitle(ax, subtitle)
    ax.set_xlim(0, s.max() * 1.12)
    if fmt == "{:,.0f}":
        _thousands(ax, "x")
    fig.tight_layout()
    return fig


def _type_legend(ax: plt.Axes, **kw) -> None:
    handles = [plt.Rectangle((0, 0), 1, 1, color=STATIC_TYPE_COLORS[t]) for t in CONTENT_TYPES]
    ax.legend(handles, CONTENT_TYPES, **({"loc": "upper left"} | kw))


# ---------------------------------------------------------------------------
# Static charts: content overview
# ---------------------------------------------------------------------------
def plot_type_distribution(df: pd.DataFrame) -> plt.Figure:
    dist = an.type_distribution(df)
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(dist.index, dist["count"], color=[STATIC_TYPE_COLORS[t] for t in dist.index],
                  width=0.55)
    ax.bar_label(bars, labels=[f"{c:,}\n({p:.1f}%)" for c, p in zip(dist["count"], dist["percent"])],
                 padding=4, fontsize=11, color=STATIC_TEXT)
    ax.set_title("Movies vs TV shows in the Netflix catalogue")
    _subtitle(ax, f"{len(df):,} titles in total")
    ax.set_ylabel("Number of titles")
    ax.set_xlabel("Content type")
    ax.set_ylim(0, dist["count"].max() * 1.2)
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_release_year_distribution(df: pd.DataFrame, since: int = 1980) -> plt.Figure:
    counts = an.titles_by_release_year(df, by_type=False)["titles"]
    older = int(counts[counts.index < since].sum())
    counts = counts[counts.index >= since]
    fig, ax = plt.subplots()
    ax.bar(counts.index, counts.values, color=STATIC_SINGLE, width=0.8)
    ax.set_title("Netflix titles by original release year")
    _subtitle(ax, f"Release years {since}-{counts.index.max()}; "
                  f"{older:,} titles released before {since} not shown")
    ax.set_xlabel("Release year")
    ax.set_ylabel("Number of titles")
    peak = counts.idxmax()
    ax.annotate(f"Peak: {peak}\n{counts.max():,} titles", xy=(peak, counts.max()),
                xytext=(peak - 14, counts.max() * 0.9), fontsize=10, color=STATIC_TEXT,
                arrowprops={"arrowstyle": "-", "color": STATIC_MUTED})
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_additions_by_year(df: pd.DataFrame) -> plt.Figure:
    counts = an.titles_added_by_year(df, by_type=False)["titles"]
    fig, ax = plt.subplots()
    bars = ax.bar(counts.index, counts.values, color=STATIC_SINGLE, width=0.75)
    ax.bar_label(bars, labels=[f"{v:,}" if v >= 100 else "" for v in counts.values],
                 padding=3, fontsize=9, color=STATIC_TEXT)
    ax.set_title("Titles added to Netflix per year")
    _subtitle(ax, f"Based on date_added; {int(df['date_added'].isna().sum())} titles "
                  "without a date are excluded")
    ax.set_xlabel("Year added")
    ax.set_ylabel("Titles added")
    ax.set_xticks(counts.index)
    ax.tick_params(axis="x", rotation=45)
    _thousands(ax)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Static charts: geography
# ---------------------------------------------------------------------------
def plot_top_countries(df: pd.DataFrame, top_n: int = 10) -> plt.Figure:
    s = an.top_countries(df, top_n)
    return _hbar(s, f"Top {top_n} countries by number of Netflix titles", "Number of titles",
                 subtitle=f"Co-productions count for every listed country; "
                          f"{an.unknown_share(df, 'country'):.1f}% of titles have no country")


def plot_country_type_split(df: pd.DataFrame, top_n: int = 10) -> plt.Figure:
    t = an.country_type_table(df, top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    y = np.arange(len(t))
    h = 0.38
    for i, ctype in enumerate(CONTENT_TYPES):
        bars = ax.barh(y + (i - 0.5) * h, t[ctype], height=h - 0.03,
                       color=STATIC_TYPE_COLORS[ctype], label=ctype)
        ax.bar_label(bars, labels=[f"{v:,}" for v in t[ctype]], padding=3, fontsize=8.5,
                     color=STATIC_TEXT)
    ax.set_yticks(y, t.index)
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Number of titles")
    ax.set_title(f"Movies and TV shows for the top {top_n} countries")
    ax.legend(loc="lower right")
    _thousands(ax, "x")
    fig.tight_layout()
    return fig


def plot_country_concentration(df: pd.DataFrame, top_n: int = 20) -> plt.Figure:
    s = an.top_countries(df, None)
    cum = (s.cumsum() / s.sum() * 100).head(top_n)
    fig, ax = plt.subplots()
    ax.bar(range(1, len(cum) + 1), (s.head(top_n) / s.sum() * 100).values, color=STATIC_SINGLE,
           width=0.7, label="Share of country tags")
    ax.plot(range(1, len(cum) + 1), cum.values, color=STATIC_TEXT, marker="o", lw=2, ms=5,
            label="Cumulative share")
    for k in (1, 5, 10):
        ax.annotate(f"Top {k}: {cum.iloc[k - 1]:.1f}%", xy=(k, cum.iloc[k - 1]),
                    xytext=(10, -14) if k == 1 else (-10, 10), textcoords="offset points",
                    ha="left" if k == 1 else "right", fontsize=10,
                    fontweight="bold", color=STATIC_TEXT)
    ax.set_xticks(range(1, len(cum) + 1), cum.index, rotation=60, ha="right")
    ax.set_ylim(0, 105)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_ylabel("Share of all country tags")
    ax.set_xlabel("")
    ax.set_title("How concentrated is Netflix content production by country?")
    _subtitle(ax, f"{len(s)} distinct countries appear in the catalogue")
    ax.legend(loc="center right")
    fig.tight_layout()
    return fig


def plot_country_tv_share(df: pd.DataFrame, min_titles: int = 100) -> plt.Figure:
    t = an.country_type_concentration(df, min_titles)
    diff = t["TV % vs catalogue (pp)"].sort_values()
    overall_tv = an.type_distribution(df).loc["TV Show", "percent"]
    colors = [STATIC_TYPE_COLORS["TV Show"] if v > 0 else STATIC_TYPE_COLORS["Movie"]
              for v in diff.values]
    fig, ax = plt.subplots(figsize=(10, max(6, len(diff) * 0.32)))
    bars = ax.barh(diff.index, diff.values, color=colors, height=0.7)
    ax.bar_label(bars, labels=[f"{t.loc[c, 'TV Show %']:.0f}% TV" for c in diff.index],
                 padding=3, fontsize=8.5, color=STATIC_TEXT)
    ax.axvline(0, color=STATIC_TEXT, lw=1)
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(f"TV-show share minus catalogue average ({overall_tv:.1f}%), percentage points")
    ax.set_title("Which countries lean towards TV shows or movies?")
    _subtitle(ax, f"Countries with at least {min_titles} titles; right = more TV than average, "
                  "left = more movies")
    lim = diff.abs().max() * 1.25
    ax.set_xlim(-lim, lim)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Static charts: genres
# ---------------------------------------------------------------------------
def plot_top_genres(df: pd.DataFrame, top_n: int = 15) -> plt.Figure:
    return _hbar(an.top_genres(df, top_n), f"Top {top_n} Netflix genre labels",
                 "Number of titles", subtitle="A title can carry up to three genre labels",
                 figsize=(10, 7))


def plot_genres_by_type(df: pd.DataFrame, top_n: int = 10) -> plt.Figure:
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    for ax, ctype in zip(axes, CONTENT_TYPES):
        s = an.top_genres(df, top_n, ctype).sort_values()
        bars = ax.barh(s.index, s.values, color=STATIC_TYPE_COLORS[ctype], height=0.7)
        ax.bar_label(bars, labels=[f"{v:,}" for v in s.values], padding=3, fontsize=9)
        ax.set_title(f"Top {top_n} genres: {ctype}s", fontsize=13)
        ax.grid(axis="x")
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Number of titles")
        ax.set_xlim(0, s.max() * 1.15)
    fig.suptitle("Genre distribution by content type", x=0.01, ha="left", fontsize=15,
                 fontweight="bold")
    fig.tight_layout()
    return fig


def plot_genre_pairs(df: pd.DataFrame, top_n: int = 15) -> plt.Figure:
    return _hbar(an.genre_pairs(df, top_n), f"Top {top_n} genre combinations",
                 "Titles listing both genres", subtitle="Pairs of genre labels on the same title",
                 figsize=(10, 7))


def plot_genre_by_decade(df: pd.DataFrame, top_n: int = 8) -> plt.Figure:
    t = an.genre_by_decade(df, top_n)
    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.heatmap(t.T, annot=True, fmt=".1f", cmap="Reds", linewidths=1, linecolor="white",
                cbar_kws={"label": "% of genre labels in the decade"}, ax=ax)
    ax.set_title("Genre mix by release decade (% of genre labels)")
    ax.set_xlabel("Release decade")
    ax.set_ylabel("")
    ax.grid(False)
    fig.tight_layout()
    return fig


def plot_genre_release_year_box(df: pd.DataFrame, top_n: int = 12, since: int = 1990) -> plt.Figure:
    from .feature_engineering import explode_column
    long = explode_column(df, "listed_in", keep=["release_year"])
    order = an.genre_release_year_stats(df, top_n).index.tolist()
    long = long[long["listed_in"].isin(order)]
    fig, ax = plt.subplots(figsize=(11, 7))
    sns.boxplot(data=long, y="listed_in", x="release_year", order=order, color="#F2B8BB",
                fliersize=1.5, linewidth=1, ax=ax,
                medianprops={"color": NETFLIX_DARK_RED, "linewidth": 2})
    ax.set_xlim(since, long["release_year"].max() + 1)
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Release year")
    ax.set_ylabel("")
    ax.set_title("Release-year spread of the most common genres")
    _subtitle(ax, f"Ordered by median release year; x-axis cut at {since}")
    fig.tight_layout()
    return fig


def plot_genre_cooccurrence(df: pd.DataFrame, top_n: int = 12) -> plt.Figure:
    m = an.genre_cooccurrence_matrix(df, top_n)
    mask = np.triu(np.ones_like(m, dtype=bool))
    fig, ax = plt.subplots(figsize=(11, 9))
    sns.heatmap(m, mask=mask, annot=True, fmt="d", cmap="Reds", linewidths=1,
                linecolor="white", cbar_kws={"label": "Titles sharing both genres"}, ax=ax)
    ax.set_title(f"Genre co-occurrence among the top {top_n} genres")
    ax.grid(False)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Static charts: content characteristics
# ---------------------------------------------------------------------------
def plot_movie_duration(df: pd.DataFrame) -> plt.Figure:
    d = df["movie_duration_min"].dropna().astype(float)
    fig, ax = plt.subplots()
    ax.hist(d, bins=np.arange(0, d.max() + 10, 5), color=STATIC_SINGLE, edgecolor="white",
            linewidth=0.6)
    med = d.median()
    ax.axvline(med, color=STATIC_TEXT, ls="--", lw=1.5)
    ax.text(med + 3, ax.get_ylim()[1] * 0.92, f"Median {med:.0f} min", fontsize=10,
            color=STATIC_TEXT)
    ax.set_title("Distribution of movie durations")
    _subtitle(ax, f"{len(d):,} movies; 5-minute bins")
    ax.set_xlabel("Duration (minutes)")
    ax.set_ylabel("Number of movies")
    ax.set_xlim(0, min(d.max() + 10, 260))
    fig.tight_layout()
    return fig


def plot_tv_seasons(df: pd.DataFrame) -> plt.Figure:
    s = an.season_distribution(df)
    fig, ax = plt.subplots()
    bars = ax.bar(s.index.astype(str), s["titles"], color=STATIC_TYPE_COLORS["TV Show"], width=0.7)
    ax.bar_label(bars, labels=[f"{c:,}\n{p:.1f}%" if p >= 1 else f"{c}" for c, p in
                               zip(s["titles"], s["percent"])], padding=3, fontsize=9)
    ax.set_title("Number of seasons per TV show")
    _subtitle(ax, f"{int(s['titles'].sum()):,} TV shows")
    ax.set_xlabel("Seasons")
    ax.set_ylabel("Number of TV shows")
    ax.set_ylim(0, s["titles"].max() * 1.18)
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_rating_distribution(df: pd.DataFrame) -> plt.Figure:
    r = an.rating_distribution(df)
    fig, ax = plt.subplots()
    bars = ax.bar(r.index, r["titles"], color=STATIC_SINGLE, width=0.7)
    ax.bar_label(bars, labels=[f"{p:.1f}%" if p >= 0.5 else "" for p in r["percent"]],
                 padding=3, fontsize=9)
    ax.set_title("Content maturity rating distribution")
    ax.set_xlabel("Rating")
    ax.set_ylabel("Number of titles")
    ax.tick_params(axis="x", rotation=45)
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_rating_by_type(df: pd.DataFrame, min_titles: int = 20) -> plt.Figure:
    t = an.rating_distribution(df, by_type=True)
    t = t[(t["Total"] >= min_titles) & (t.index != UNKNOWN)]
    pct = t[CONTENT_TYPES].div(t[CONTENT_TYPES].sum(), axis=1) * 100
    x = np.arange(len(pct))
    w = 0.4
    fig, ax = plt.subplots(figsize=(12, 6))
    for i, ctype in enumerate(CONTENT_TYPES):
        ax.bar(x + (i - 0.5) * w, pct[ctype], width=w - 0.03, color=STATIC_TYPE_COLORS[ctype],
               label=ctype)
    ax.set_xticks(x, pct.index)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_ylabel("Share of titles within each type")
    ax.set_xlabel("Rating")
    ax.set_title("Rating mix: movies vs TV shows")
    _subtitle(ax, f"Ratings with at least {min_titles} titles; bars sum to ~100% within each type")
    ax.legend()
    fig.tight_layout()
    return fig


def plot_audience_by_type(df: pd.DataFrame) -> plt.Figure:
    t = an.audience_by_type(df)
    t = t.loc[[a for a in t.index if a != UNKNOWN]]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    left = np.zeros(len(CONTENT_TYPES))
    shades = ["#FBD5D7", "#F28B91", "#E50914", "#8A050C", "#BDBDBD"]
    for band, color in zip(t.index, shades):
        vals = t.loc[band, CONTENT_TYPES].to_numpy(dtype=float)
        ax.barh(CONTENT_TYPES, vals, left=left, color=color, edgecolor="white", linewidth=2,
                label=band, height=0.55)
        for j, v in enumerate(vals):
            if v >= 4:
                ax.text(left[j] + v / 2, j, f"{v:.0f}%", ha="center", va="center", fontsize=10,
                        color="white" if band in ("Teens", "Adults") else STATIC_TEXT)
        left += vals
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.grid(False)
    ax.set_title("Target audience by content type")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    return fig


def plot_top_people(df: pd.DataFrame, column: str, top_n: int = 10) -> plt.Figure:
    label = {"director": "directors", "cast": "cast members"}[column]
    s = an.top_people(df, column, top_n)
    return _hbar(s, f"Top {top_n} {label} by number of Netflix titles", "Number of titles",
                 subtitle=f"Each name in the comma-separated '{column}' field counted separately; "
                          f"{an.unknown_share(df, column):.1f}% of titles list no {column}")


# ---------------------------------------------------------------------------
# Static charts: time
# ---------------------------------------------------------------------------
def plot_release_trend_by_type(df: pd.DataFrame, since: int = 1980) -> plt.Figure:
    t = an.titles_by_release_year(df)
    t = t[t.index >= since]
    fig, ax = plt.subplots()
    for ctype in CONTENT_TYPES:
        ax.plot(t.index, t[ctype], color=STATIC_TYPE_COLORS[ctype], lw=2, label=ctype)
        ax.text(t.index[-1] + 0.5, t[ctype].iloc[-1], ctype, va="center", fontsize=10,
                color=STATIC_TEXT)
    ax.set_title("Titles by release year: movies vs TV shows")
    _subtitle(ax, f"Release years {since}-{t.index.max()}")
    ax.set_xlabel("Release year")
    ax.set_ylabel("Number of titles")
    ax.legend()
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_additions_by_type_year(df: pd.DataFrame) -> plt.Figure:
    t = an.titles_added_by_year(df)
    fig, ax = plt.subplots()
    bottom = np.zeros(len(t))
    for ctype in CONTENT_TYPES:
        ax.bar(t.index, t[ctype], bottom=bottom, color=STATIC_TYPE_COLORS[ctype],
               edgecolor="white", linewidth=1, label=ctype, width=0.75)
        bottom += t[ctype].to_numpy()
    ax.set_xticks(t.index)
    ax.tick_params(axis="x", rotation=45)
    ax.set_title("Titles added per year: movies vs TV shows")
    ax.set_xlabel("Year added")
    ax.set_ylabel("Titles added")
    ax.legend()
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_type_share_over_time(df: pd.DataFrame, min_titles: int = 50) -> plt.Figure:
    share = an.type_share_over_time(df, "year_added", min_titles)
    fig, ax = plt.subplots()
    ax.plot(share.index, share["TV Show"], color=STATIC_TYPE_COLORS["TV Show"], lw=2.2,
            marker="o", ms=6)
    for x, y in share["TV Show"].items():
        ax.annotate(f"{y:.0f}%", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=9)
    ax.set_ylim(0, max(60, share["TV Show"].max() + 10))
    ax.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_xticks(share.index)
    ax.set_title("TV shows as a share of titles added each year")
    _subtitle(ax, f"Years with at least {min_titles} additions; the remainder are movies")
    ax.set_xlabel("Year added")
    ax.set_ylabel("TV-show share of additions")
    fig.tight_layout()
    return fig


def plot_additions_by_month(df: pd.DataFrame) -> plt.Figure:
    m = an.titles_added_by_month(df)["titles"]
    fig, ax = plt.subplots()
    bars = ax.bar([x[:3] for x in m.index], m.values, color=STATIC_SINGLE, width=0.7)
    ax.bar_label(bars, labels=[f"{v:,}" for v in m.values], padding=3, fontsize=9)
    ax.axhline(m.mean(), color=STATIC_TEXT, ls="--", lw=1)
    ax.text(11.4, m.mean(), " avg", va="center", fontsize=9, color=STATIC_TEXT)
    ax.set_title("Titles added by calendar month (all years combined)")
    ax.set_xlabel("Month added")
    ax.set_ylabel("Titles added")
    ax.set_ylim(0, m.max() * 1.15)
    _thousands(ax)
    fig.tight_layout()
    return fig


def plot_additions_heatmap(df: pd.DataFrame, since: int = 2015) -> plt.Figure:
    m = an.additions_year_month_matrix(df)
    m = m[m.index >= since]
    fig, ax = plt.subplots(figsize=(12, 5))
    sns.heatmap(m, annot=True, fmt="d", cmap="Reds", linewidths=1, linecolor="white",
                cbar_kws={"label": "Titles added"}, ax=ax)
    ax.set_title(f"Monthly additions heatmap ({since} onwards)")
    ax.set_xlabel("Month added")
    ax.set_ylabel("Year added")
    ax.grid(False)
    fig.tight_layout()
    return fig


def plot_release_to_added_lag(df: pd.DataFrame, clip: int = 30) -> plt.Figure:
    d = df.dropna(subset=["years_to_netflix"])
    neg = int((d["years_to_netflix"] < 0).sum())
    d = d[d["years_to_netflix"] >= 0]
    lag = d["years_to_netflix"].astype(int).clip(upper=clip)
    pct = (pd.crosstab(lag, d["type"], normalize="columns") * 100).reindex(
        index=range(clip + 1), columns=CONTENT_TYPES, fill_value=0)
    fig, ax = plt.subplots()
    w = 0.42
    for i, ctype in enumerate(CONTENT_TYPES):
        ax.bar(pct.index + (i - 0.5) * w, pct[ctype], width=w - 0.04,
               color=STATIC_TYPE_COLORS[ctype], label=ctype)
    ax.set_title("Years between original release and arrival on Netflix")
    _subtitle(ax, f"Share of each type's titles; {clip}+ years grouped in the last bar; "
                  f"{neg} titles with a negative lag (data quirk) excluded")
    ax.set_xlabel("Years from release to Netflix addition")
    ax.set_ylabel("Share of titles within type")
    ax.yaxis.set_major_formatter(mticker.PercentFormatter())
    ticks = list(range(0, clip + 1, 5))
    ax.set_xticks(ticks, [*map(str, ticks[:-1]), f"{clip}+"])
    ax.legend(loc="upper right")
    fig.tight_layout()
    return fig


def plot_lag_by_year_added(df: pd.DataFrame, min_titles: int = 50) -> plt.Figure:
    t = an.lag_by_year_added(df)
    t = t[t["count"] >= min_titles]
    fig, ax = plt.subplots()
    ax.plot(t.index, t["median"], color=STATIC_SINGLE, lw=2.2, marker="o", label="Median")
    ax.plot(t.index, t["mean"], color=STATIC_MUTED, lw=1.5, ls="--", marker="o", ms=4,
            label="Mean")
    ax.set_xticks(t.index)
    ax.set_title("Age of content at the time Netflix added it")
    _subtitle(ax, f"Years since release, by year added (years with at least {min_titles} additions)")
    ax.set_xlabel("Year added")
    ax.set_ylabel("Years since original release")
    ax.legend()
    fig.tight_layout()
    return fig


def plot_release_vs_added(df: pd.DataFrame, since: int = 1990) -> plt.Figure:
    d = df.dropna(subset=["year_added"])
    d = d[d["release_year"] >= since]
    counts = d.groupby(["release_year", "year_added"]).size().reset_index(name="n")
    fig, ax = plt.subplots(figsize=(11, 6.5))
    sc = ax.scatter(counts["release_year"], counts["year_added"].astype(int), s=counts["n"] * 1.2,
                    c=counts["n"], cmap=_truncated_reds(), edgecolor="white", linewidth=0.5,
                    alpha=0.9)
    lo, hi = int(d["year_added"].min()), int(d["year_added"].max())
    ax.plot([lo, hi], [lo, hi], color=STATIC_MUTED, ls="--", lw=1)
    ax.annotate("added in release year", xy=(lo + 1, lo + 1), xytext=(lo - 8, lo + 0.3),
                fontsize=9, color=STATIC_MUTED, arrowprops={"arrowstyle": "-", "color": STATIC_MUTED})
    ax.set_ylim(lo - 0.7, hi + 0.7)
    ax.yaxis.set_major_locator(mticker.MultipleLocator(1))
    fig.colorbar(sc, ax=ax, label="Titles")
    ax.set_xlabel("Release year")
    ax.set_ylabel("Year added to Netflix")
    ax.grid(axis="both")
    ax.set_title("Release year vs year added")
    _subtitle(ax, f"Bubble size = number of titles; release years {since}+")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Static charts: advanced
# ---------------------------------------------------------------------------
def plot_country_genre_heatmap(df: pd.DataFrame) -> plt.Figure:
    m = an.country_genre_matrix(df, 10, 10)
    fig, ax = plt.subplots(figsize=(13, 6.5))
    sns.heatmap(m, annot=True, fmt=".1f", cmap="Reds", linewidths=1, linecolor="white",
                cbar_kws={"label": "% of the country's genre labels"}, ax=ax)
    ax.set_title("Genre mix of the top 10 countries (% of each country's genre labels)")
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="x", rotation=35)
    plt.setp(ax.get_xticklabels(), ha="right")
    ax.grid(False)
    fig.tight_layout()
    return fig


def plot_country_type_share(df: pd.DataFrame, top_n: int = 10) -> plt.Figure:
    res = an.country_type_chi_square(df, top_n)
    t = res["table"]
    pct = t.div(t.sum(axis=1), axis=0).mul(100).sort_values("Movie")
    fig, ax = plt.subplots(figsize=(10, 6))
    left = np.zeros(len(pct))
    for ctype in CONTENT_TYPES:
        ax.barh(pct.index, pct[ctype], left=left, color=STATIC_TYPE_COLORS[ctype], label=ctype,
                edgecolor="white", linewidth=2, height=0.7)
        for j, v in enumerate(pct[ctype]):
            ax.text(left[j] + v / 2, j, f"{v:.0f}%", ha="center", va="center", color="white",
                    fontsize=9)
        left += pct[ctype].to_numpy()
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.grid(False)
    ax.set_title("Content-type mix by primary country")
    _subtitle(ax, f"Chi-square = {res['chi2']:,.0f}, p {'< 0.001' if res['p_value'] < 0.001 else '= ' + format(res['p_value'], '.3f')}, "
                  f"Cramér's V = {res['cramers_v']:.2f} (n = {res['n']:,})")
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout()
    return fig


def plot_duration_by_country(df: pd.DataFrame, top_n: int = 8) -> plt.Figure:
    summary, test = an.movie_duration_by_country(df, top_n)
    movies = df[(df["type"] == "Movie") & df["primary_country"].isin(summary.index)].copy()
    movies["movie_duration_min"] = movies["movie_duration_min"].astype(float)
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.boxplot(data=movies, x="movie_duration_min", y="primary_country", order=summary.index,
                color="#F2B8BB", fliersize=1.5, linewidth=1, ax=ax,
                medianprops={"color": NETFLIX_DARK_RED, "linewidth": 2})
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Movie duration (minutes)")
    ax.set_ylabel("")
    ax.set_title(f"Movie duration by primary country (top {top_n})")
    p = "< 0.001" if test["p_value"] < 0.001 else f"= {test['p_value']:.3f}"
    _subtitle(ax, f"Ordered by median; Kruskal-Wallis H = {test['H']:,.1f}, p {p}")
    fig.tight_layout()
    return fig


def plot_duration_by_decade(df: pd.DataFrame, since: int = 1970) -> plt.Figure:
    movies = df[(df["type"] == "Movie") & df["movie_duration_min"].notna()
                & (df["release_year"] >= since)].copy()
    movies["movie_duration_min"] = movies["movie_duration_min"].astype(float)
    order = sorted(movies["release_decade"].unique())
    fig, ax = plt.subplots()
    sns.boxplot(data=movies, x="release_decade", y="movie_duration_min", order=order,
                color="#F2B8BB", fliersize=1.5, linewidth=1, ax=ax,
                medianprops={"color": NETFLIX_DARK_RED, "linewidth": 2})
    counts = movies["release_decade"].value_counts()
    ax.set_xticks(range(len(order)), [f"{d}\n(n={counts[d]:,})" for d in order])
    ax.set_xlabel("Release decade")
    ax.set_ylabel("Duration (minutes)")
    ax.set_title("Movie duration by release decade")
    fig.tight_layout()
    return fig


def plot_genre_diversity(df: pd.DataFrame, top_n: int = 15) -> plt.Figure:
    d = an.genre_diversity_by_country(df, top_n)["diversity_index"]
    return _hbar(d, f"Genre diversity of the top {top_n} producing countries",
                 "Normalised Shannon diversity index (0-1)",
                 subtitle="Higher = genre labels spread more evenly across more genres",
                 fmt="{:.2f}")


# ---------------------------------------------------------------------------
# Batch generation
# ---------------------------------------------------------------------------
STATIC_CHARTS: dict[str, callable] = {
    "01_type_distribution": plot_type_distribution,
    "02_release_year_distribution": plot_release_year_distribution,
    "03_additions_by_year": plot_additions_by_year,
    "04_top_countries": plot_top_countries,
    "05_country_type_split": plot_country_type_split,
    "06_country_concentration": plot_country_concentration,
    "07_country_tv_share": plot_country_tv_share,
    "08_top_genres": plot_top_genres,
    "09_genres_by_type": plot_genres_by_type,
    "10_genre_pairs": plot_genre_pairs,
    "11_genre_by_decade": plot_genre_by_decade,
    "12_genre_release_year": plot_genre_release_year_box,
    "13_movie_duration": plot_movie_duration,
    "14_tv_seasons": plot_tv_seasons,
    "15_rating_distribution": plot_rating_distribution,
    "16_rating_by_type": plot_rating_by_type,
    "17_top_directors": lambda df: plot_top_people(df, "director"),
    "18_top_cast": lambda df: plot_top_people(df, "cast"),
    "19_release_trend_by_type": plot_release_trend_by_type,
    "20_additions_by_month": plot_additions_by_month,
    "21_additions_heatmap": plot_additions_heatmap,
    "22_release_to_added_lag": plot_release_to_added_lag,
    "23_additions_by_type_year": plot_additions_by_type_year,
    "24_type_share_over_time": plot_type_share_over_time,
    "25_country_genre_heatmap": plot_country_genre_heatmap,
    "26_country_type_share": plot_country_type_share,
    "27_audience_by_type": plot_audience_by_type,
    "28_duration_by_country": plot_duration_by_country,
    "29_duration_by_decade": plot_duration_by_decade,
    "30_genre_cooccurrence": plot_genre_cooccurrence,
    "31_lag_by_year_added": plot_lag_by_year_added,
    "32_release_vs_added": plot_release_vs_added,
    "33_genre_diversity": plot_genre_diversity,
}


def generate_all_static_charts(df: pd.DataFrame, directory: Path = VISUALIZATIONS_DIR) -> list[Path]:
    """Render and save every static chart; returns the written paths."""
    set_static_style()
    paths = []
    for name, func in STATIC_CHARTS.items():
        fig = func(df)
        paths.append(save_figure(fig, name, directory))
        plt.close(fig)
    return paths


# ---------------------------------------------------------------------------
# Plotly (dashboard) helpers
# ---------------------------------------------------------------------------
PLOTLY_FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def style_plotly(fig, height: int = 360, legend: bool = True):
    """Apply the dark Netflix-inspired look to a Plotly figure."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": PLOTLY_FONT, "color": NETFLIX_WHITE, "size": 13},
        margin={"l": 8, "r": 24, "t": 36, "b": 8, "pad": 4},
        showlegend=legend,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1,
                "bgcolor": "rgba(0,0,0,0)", "title": None},
        hoverlabel={"bgcolor": NETFLIX_CARD, "bordercolor": NETFLIX_RED,
                    "font": {"color": NETFLIX_WHITE, "family": PLOTLY_FONT}},
        bargap=0.25,
    )
    axis = {"automargin": True, "gridcolor": "rgba(255,255,255,0.08)", "zeroline": False,
            "linecolor": "rgba(255,255,255,0.2)", "tickfont": {"color": NETFLIX_MUTED},
            "title": {"font": {"color": NETFLIX_MUTED, "size": 12}}}
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def month_labels() -> list[str]:
    return [m[:3] for m in MONTH_ORDER]
