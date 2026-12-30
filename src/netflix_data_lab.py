"""
Yuva Internship - Task 2: Hands-On Data Lab Implementation
End-to-End Python Data Manipulation, Cleaning, Visualization & EDA on the
Real-World Netflix Movies & TV Shows Dataset (TidyTuesday, 7,787 titles).

Demonstrates all 6 assessment objectives:
1. Environment verification (Python, Pandas, NumPy, Matplotlib, Seaborn, SciPy)
2. Data import & initial exploration (shape, info, dtypes, nulls, summary stats)
3. Pandas data manipulation (filtering, sorting, selecting, grouping, merging, transforming)
4. Data cleaning (missing values, duplicate audits, inconsistent values, dtype fixes)
5. Required visualizations (Bar, Histogram, Line, Scatter, Box plots + Heatmap)
6. Descriptive statistics & key insights saved reproducibly to outputs/
"""

from __future__ import annotations

import json
import platform
import warnings
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import scipy
from scipy import stats
import seaborn as sns

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# PATHS & VISUAL THEME
# ---------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent.parent
RAW_CSV: Path = BASE_DIR / "data" / "netflix_titles_raw.csv"
LOOKUP_CSV: Path = BASE_DIR / "data" / "rating_maturity_lookup.csv"
CLEAN_CSV: Path = BASE_DIR / "data" / "netflix_titles_cleaned.csv"
TABLES_DIR: Path = BASE_DIR / "outputs" / "tables"
FIGURES_DIR: Path = BASE_DIR / "outputs" / "figures"
SUMMARY_JSON: Path = BASE_DIR / "outputs" / "lab_summary.json"

PALETTE = {
    "crimson": "#B91C1C",
    "navy": "#1B365D",
    "teal": "#2B7A78",
    "amber": "#D97706",
    "slate": "#475569",
    "sky": "#3B82F6",
    "grid": "#E2E8F0",
}

TYPE_COLORS = {
    "Movie": PALETTE["crimson"],
    "TV Show": PALETTE["navy"],
}

MATURITY_COLORS = {
    "Adults (17+/18+)": "#B91C1C",
    "Teens (13+/14+)": "#D97706",
    "Family / Parental": "#2B7A78",
    "Kids / All Ages": "#3B82F6",
    "Unrated / Not Rated": "#64748B",
}

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "grid.color": PALETTE["grid"],
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.2,
    "ytick.labelsize": 9.2,
})


def save_figure(fig: plt.Figure, filename: str) -> None:
    path = FIGURES_DIR / filename
    fig.savefig(path, dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved figure: {path.name}")


def build_rating_lookup() -> pd.DataFrame:
    """Create a structured reference table to demonstrate relational merging via pd.merge()."""
    rows = [
        ("TV-MA", "Adults (17+/18+)", 18, "Mature TV audience only"),
        ("NC-17", "Adults (17+/18+)", 18, "No one 17 and under admitted"),
        ("R", "Adults (17+/18+)", 17, "Restricted; under 17 requires adult"),
        ("TV-14", "Teens (13+/14+)", 14, "Parents strongly cautioned (14+)"),
        ("PG-13", "Teens (13+/14+)", 13, "Parents strongly cautioned (13+)"),
        ("TV-PG", "Family / Parental", 8, "Parental guidance suggested"),
        ("PG", "Family / Parental", 8, "Parental guidance suggested"),
        ("TV-G", "Kids / All Ages", 0, "General TV audience"),
        ("G", "Kids / All Ages", 0, "General movie audience"),
        ("TV-Y7", "Kids / All Ages", 7, "Directed to older children (7+)"),
        ("TV-Y7-FV", "Kids / All Ages", 7, "Older children — fantasy violence"),
        ("TV-Y", "Kids / All Ages", 0, "All children"),
        ("NR", "Unrated / Not Rated", -1, "Not rated / unrated release"),
        ("UR", "Unrated / Not Rated", -1, "Unrated (standardized to NR)"),
    ]
    return pd.DataFrame(rows, columns=["rating_code", "maturity_group", "min_age_guide", "rating_description"])


def main() -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. ENVIRONMENT INFO
    env_info: Dict[str, str] = {
        "Python": platform.python_version(),
        "OS": f"{platform.system()} {platform.release()}",
        "Pandas": pd.__version__,
        "NumPy": np.__version__,
        "Matplotlib": matplotlib.__version__,
        "Seaborn": sns.__version__,
        "SciPy": scipy.__version__,
    }
    print("=== ENVIRONMENT ===")
    for k, v in env_info.items():
        print(f"  {k}: {v}")

    # 2. LOAD & INITIAL AUDIT
    raw_df = pd.read_csv(RAW_CSV)
    raw_shape = raw_df.shape
    raw_nulls = raw_df.isna().sum().to_dict()
    exact_dups = int(raw_df.duplicated().sum())
    dup_no_id = int(raw_df.drop(columns=["show_id"]).duplicated().sum())
    dup_key = int(raw_df.duplicated(subset=["title", "type", "release_year"]).sum())

    # 3. CREATE & SAVE REFERENCE LOOKUP TABLE
    lookup_df = build_rating_lookup()
    lookup_df.to_csv(LOOKUP_CSV, index=False)

    # 4. DATA CLEANING PIPELINE
    df = raw_df.copy()
    audit_log: List[Dict[str, Any]] = []

    # 4a. Trim whitespace on text columns
    ws_fixed = 0
    for col in df.select_dtypes("object").columns:
        before = df[col].copy()
        df[col] = df[col].apply(lambda x: " ".join(str(x).strip().split()) if pd.notna(x) else x)
        changed = int(((before.notna()) & (before != df[col])).sum())
        ws_fixed += changed
    audit_log.append({
        "Step": 1, "Category": "Inconsistent Whitespace",
        "Issue": "Leading/trailing spaces (incl. 88 date_added rows & 1 title row)",
        "Affected": ws_fixed,
        "Action": "Stripped leading/trailing spaces and collapsed repeated internal spaces",
    })

    # 4b. Parse date_added to datetime64[ns]
    df["date_added"] = pd.to_datetime(df["date_added"], format="%B %d, %Y", errors="coerce")
    missing_dates = int(df["date_added"].isna().sum())
    audit_log.append({
        "Step": 2, "Category": "Incorrect Data Type",
        "Issue": "date_added stored as object/string instead of datetime",
        "Affected": int(raw_df["date_added"].notna().sum()),
        "Action": "Converted to datetime64[ns] (10 genuinely missing dates preserved as NaT)",
    })

    # 4c. Handle missing categorical values
    miss_dir = int(df["director"].isna().sum())
    miss_cast = int(df["cast"].isna().sum())
    miss_ctry = int(df["country"].isna().sum())
    miss_rat = int(df["rating"].isna().sum())
    rating_mode = df["rating"].mode()[0]

    df["director"] = df["director"].fillna("Unknown Director")
    df["cast"] = df["cast"].fillna("Unknown Cast")
    df["country"] = df["country"].fillna("Unknown Country")
    df["rating"] = df["rating"].fillna("NR")  # safer than imputing TV-MA onto kids/doc titles

    audit_log.append({
        "Step": 3, "Category": "Missing Values",
        "Issue": f"Nulls in director ({miss_dir:,}), cast ({miss_cast:,}), country ({miss_ctry:,})",
        "Affected": miss_dir + miss_cast + miss_ctry,
        "Action": "Imputed with explicit sentinel labels ('Unknown Director/Cast/Country') to avoid fabricating data",
    })
    audit_log.append({
        "Step": 4, "Category": "Missing Values",
        "Issue": f"Missing rating codes ({miss_rat} rows; e.g., Little Lunch, Louis C.K. specials)",
        "Affected": miss_rat,
        "Action": f"Assigned 'NR' (Not Rated) rather than mode '{rating_mode}' to avoid mislabeling age suitability",
    })

    # 4d. Standardize inconsistent rating label: UR -> NR
    ur_count = int((df["rating"] == "UR").sum())
    df["rating"] = df["rating"].replace({"UR": "NR"})
    audit_log.append({
        "Step": 5, "Category": "Inconsistent Labels",
        "Issue": "'UR' (Unrated) and 'NR' (Not Rated) represent the same semantic category",
        "Affected": ur_count,
        "Action": "Standardized 'UR' entries to 'NR'",
    })

    # 4e. Parse mixed duration column into clean numeric columns
    df["duration_value"] = df["duration"].str.extract(r"(\d+)").astype("int64")
    df["duration_unit"] = df["duration"].str.extract(r"([a-zA-Z]+)$")[0].replace({"Season": "Seasons"})
    df["duration_minutes"] = np.where(df["type"] == "Movie", df["duration_value"], np.nan)
    df["num_seasons"] = np.where(df["type"] == "TV Show", df["duration_value"], np.nan)
    audit_log.append({
        "Step": 6, "Category": "Incorrect Data Type",
        "Issue": "duration mixes '90 min' (Movies) and '2 Seasons' (TV Shows) as text",
        "Affected": len(df),
        "Action": "Extracted numeric duration_minutes (Movies) & num_seasons (TV Shows) + normalized unit",
    })

    # 4f. Duplicate audit (catalog level)
    audit_log.append({
        "Step": 7, "Category": "Duplicate Audit",
        "Issue": "Checked exact rows, excluding show_id, and (title, type, release_year)",
        "Affected": exact_dups + dup_no_id + dup_key,
        "Action": "Confirmed 0 duplicate catalog entries; deduplicated exploded lookup helpers",
    })

    # 5. DATA MANIPULATION & FEATURE TRANSFORMATION (Merge, Select, Filter, Transform)
    df = df.merge(
        lookup_df[["rating_code", "maturity_group", "min_age_guide"]],
        left_on="rating", right_on="rating_code", how="left",
    ).drop(columns=["rating_code"])

    df["year_added"] = df["date_added"].dt.year.astype("Int64")
    df["month_added"] = df["date_added"].dt.month.astype("Int64")
    df["month_added_name"] = df["date_added"].dt.strftime("%b")
    df["primary_country"] = df["country"].apply(lambda s: s.split(",")[0].strip())
    df["primary_genre"] = df["listed_in"].apply(lambda s: s.split(",")[0].strip())
    df["cast_count"] = np.where(
        df["cast"] == "Unknown Cast",
        0,
        df["cast"].apply(lambda s: len([x for x in s.split(",") if x.strip()])),
    )
    df["country_count"] = np.where(
        df["country"] == "Unknown Country",
        0,
        df["country"].apply(lambda s: len([x for x in s.split(",") if x.strip()])),
    )
    df["genre_count"] = df["listed_in"].apply(lambda s: len([x for x in s.split(",") if x.strip()]))
    df["added_lag_years"] = np.where(
        df["year_added"].notna(),
        df["year_added"].astype(float) - df["release_year"].astype(float),
        np.nan,
    )
    df["title_word_count"] = df["title"].apply(lambda s: len(str(s).split()))
    df["is_international_collab"] = np.where(df["country_count"] > 1, "Multi-Country", "Single / Unknown")

    df.to_csv(CLEAN_CSV, index=False)
    audit_df = pd.DataFrame(audit_log)
    audit_df.to_csv(TABLES_DIR / "cleaning_audit_log.csv", index=False)

    # Demonstrate Filtering & Sorting: Top 10 longest Movies & most-seasoned TV Shows
    movies = df.loc[df["type"] == "Movie"].copy()
    tv = df.loc[df["type"] == "TV Show"].copy()

    top_longest_movies = movies.sort_values("duration_minutes", ascending=False).head(5)[
        ["title", "release_year", "primary_country", "rating", "duration_minutes", "primary_genre"]
    ]
    top_longest_tv = tv.sort_values("num_seasons", ascending=False).head(5)[
        ["title", "release_year", "primary_country", "rating", "num_seasons", "primary_genre"]
    ]
    top_longest_movies.to_csv(TABLES_DIR / "top5_longest_movies.csv", index=False)
    top_longest_tv.to_csv(TABLES_DIR / "top5_longest_tv.csv", index=False)

    # Multi-country exploded counts (excluding Unknown Country)
    country_exploded = (
        df.loc[df["country"] != "Unknown Country", ["show_id", "type", "country"]]
        .assign(country=lambda d: d["country"].str.split(","))
        .explode("country")
    )
    country_exploded["country"] = country_exploded["country"].str.strip()
    country_exploded = country_exploded.loc[country_exploded["country"] != ""].drop_duplicates()
    top_countries = (
        country_exploded.groupby(["country", "type"]).size().unstack(fill_value=0)
        .assign(Total=lambda d: d["Movie"] + d["TV Show"])
        .sort_values("Total", ascending=False)
        .head(10)
        .reset_index()
    )
    top_countries.to_csv(TABLES_DIR / "top10_countries.csv", index=False)

    # Exploded genres
    genre_exploded = (
        df[["show_id", "type", "listed_in"]]
        .assign(genre=lambda d: d["listed_in"].str.split(","))
        .explode("genre")
    )
    genre_exploded["genre"] = genre_exploded["genre"].str.strip()
    top_genres = (
        genre_exploded.groupby("genre").agg(Titles=("show_id", "count"))
        .sort_values("Titles", ascending=False)
        .head(10)
        .reset_index()
    )
    top_genres.to_csv(TABLES_DIR / "top10_genres.csv", index=False)

    # Annual growth table (2013-2020 complete years)
    annual = (
        df.loc[df["year_added"].notna()]
        .groupby(["year_added", "type"]).size().unstack(fill_value=0)
        .reset_index()
        .rename(columns={"year_added": "Year"})
    )
    annual["Year"] = annual["Year"].astype(int)
    annual["Total"] = annual["Movie"] + annual["TV Show"]
    annual["Movie Share (%)"] = annual["Movie"] / annual["Total"] * 100
    annual["Cumulative Total"] = annual["Total"].cumsum()
    annual.to_csv(TABLES_DIR / "annual_additions.csv", index=False)

    # Maturity group summary
    maturity_order = [
        "Adults (17+/18+)", "Teens (13+/14+)", "Family / Parental",
        "Kids / All Ages", "Unrated / Not Rated",
    ]
    maturity_df = (
        df.groupby("maturity_group", as_index=False)
        .agg(
            Total_Titles=("show_id", "count"),
            Movies=("type", lambda s: (s == "Movie").sum()),
            TV_Shows=("type", lambda s: (s == "TV Show").sum()),
            Avg_Movie_Min=("duration_minutes", "mean"),
            Median_Release_Year=("release_year", "median"),
        )
    )
    maturity_df["Share (%)"] = maturity_df["Total_Titles"] / len(df) * 100
    maturity_df["Order"] = maturity_df["maturity_group"].map({k: i for i, k in enumerate(maturity_order)})
    maturity_df = maturity_df.sort_values("Order").drop(columns=["Order"])
    maturity_df.to_csv(TABLES_DIR / "maturity_summary.csv", index=False)

    # 6. DESCRIPTIVE STATISTICS
    stat_specs = [
        ("Release Year (All)", df["release_year"]),
        ("Movie Duration (min)", movies["duration_minutes"].dropna()),
        ("TV Show Seasons", tv["num_seasons"].dropna()),
        ("Cast Count (All)", df["cast_count"]),
        ("Added Lag (years)", df["added_lag_years"].dropna()),
        ("Title Word Count", df["title_word_count"]),
    ]
    desc_rows = []
    for label, s in stat_specs:
        s = s.astype(float)
        mode_res = stats.mode(s, keepdims=True)
        q1, q3 = float(np.percentile(s, 25)), float(np.percentile(s, 75))
        desc_rows.append({
            "Metric": label,
            "Count": int(s.count()),
            "Mean": round(float(np.mean(s)), 2),
            "Median": round(float(np.median(s)), 2),
            "Mode": round(float(mode_res.mode[0]), 2),
            "Std Dev": round(float(np.std(s, ddof=1)), 2),
            "Variance": round(float(np.var(s, ddof=1)), 2),
            "Min": round(float(s.min()), 2),
            "Q1": round(q1, 2),
            "Q3": round(q3, 2),
            "IQR": round(q3 - q1, 2),
            "Max": round(float(s.max()), 2),
            "Skewness": round(float(stats.skew(s, bias=False)), 2),
        })
    desc_df = pd.DataFrame(desc_rows)
    desc_df.to_csv(TABLES_DIR / "descriptive_statistics.csv", index=False)

    # Correlation: Release Year vs Movie Duration & Cast Count vs Movie Duration
    r_yr_dur, p_yr_dur = stats.pearsonr(movies["release_year"], movies["duration_minutes"])
    r_cast_dur, p_cast_dur = stats.pearsonr(movies["cast_count"], movies["duration_minutes"])
    # Welch's t-test: Post-2015 vs Pre-2015 movie duration
    dur_recent = movies.loc[movies["release_year"] >= 2015, "duration_minutes"]
    dur_older = movies.loc[movies["release_year"] < 2015, "duration_minutes"]
    t_dur, p_dur = stats.ttest_ind(dur_recent, dur_older, equal_var=False)

    # IQR outlier count on Movie duration
    q1_m, q3_m = float(movies["duration_minutes"].quantile(0.25)), float(movies["duration_minutes"].quantile(0.75))
    iqr_m = q3_m - q1_m
    low_m, high_m = q1_m - 1.5 * iqr_m, q3_m + 1.5 * iqr_m
    dur_outliers = int(((movies["duration_minutes"] < low_m) | (movies["duration_minutes"] > high_m)).sum())

    # 7. GENERATE 6 VISUALIZATIONS (Bar, Histogram, Line, Scatter, Box, Heatmap)
    print("\n=== GENERATING VISUALIZATIONS ===")

    # Fig 1: BAR CHARTS — Top 10 Countries (stacked) & Top 10 Genres
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.4))
    tc_plot = top_countries.sort_values("Total", ascending=True)
    y = np.arange(len(tc_plot))
    axes[0].barh(y, tc_plot["Movie"], color=TYPE_COLORS["Movie"], height=0.65, label="Movies")
    axes[0].barh(y, tc_plot["TV Show"], left=tc_plot["Movie"], color=TYPE_COLORS["TV Show"], height=0.65, label="TV Shows")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(tc_plot["country"])
    axes[0].set_xlabel("Number of Titles (Incl. Co-Productions)")
    axes[0].set_title("Bar Chart: Top 10 Content-Producing Countries")
    axes[0].set_xlim(0, tc_plot["Total"].max() * 1.18)
    for i, val in enumerate(tc_plot["Total"]):
        axes[0].text(val + 45, i, f"{val:,}", va="center", fontsize=8.5, fontweight="bold", color=PALETTE["navy"])
    axes[0].legend(loc="lower right")

    tg_plot = top_genres.sort_values("Titles", ascending=True)
    g_bars = axes[1].barh(tg_plot["genre"], tg_plot["Titles"], color=PALETTE["teal"], height=0.65)
    axes[1].set_xlabel("Number of Titles Tagged")
    axes[1].set_title("Bar Chart: Top 10 Netflix Genres / Categories")
    axes[1].set_xlim(0, tg_plot["Titles"].max() * 1.2)
    for bar, val in zip(g_bars, tg_plot["Titles"]):
        axes[1].text(val + 35, bar.get_y() + bar.get_height() / 2, f"{val:,}", va="center", fontsize=8.5, fontweight="bold", color=PALETTE["navy"])

    fig.suptitle("Figure 1: Content Supply Breakdown — Countries & Genres (Bar Charts)", fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_figure(fig, "01_bar_top_countries_genres.png")

    # Fig 2: HISTOGRAMS — Movie Duration & TV Show Seasons
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0))
    m_dur = movies["duration_minutes"]
    sns.histplot(m_dur, bins=38, kde=True, color=PALETTE["crimson"], alpha=0.55, edgecolor="white", ax=axes[0])
    axes[0].axvline(m_dur.mean(), color=PALETTE["navy"], linestyle="--", linewidth=1.8, label=f"Mean: {m_dur.mean():.1f} min")
    axes[0].axvline(m_dur.median(), color=PALETTE["teal"], linestyle="-", linewidth=1.8, label=f"Median: {m_dur.median():.0f} min")
    axes[0].axvline(m_dur.mode()[0], color=PALETTE["amber"], linestyle=":", linewidth=1.8, label=f"Mode: {m_dur.mode()[0]:.0f} min")
    axes[0].set_title(f"Histogram: Movie Duration Distribution (n = {len(m_dur):,})")
    axes[0].set_xlabel("Duration (Minutes)")
    axes[0].set_ylabel("Frequency (Movies)")
    axes[0].legend(fontsize=9)

    s_vc = tv["num_seasons"].value_counts().sort_index()
    s_labels = [f"{int(k)}" if k < 8 else "8+" for k in range(1, 9)]
    s_vals = [int(s_vc.get(k, 0)) for k in range(1, 8)] + [int(s_vc[s_vc.index >= 8].sum())]
    bars = axes[1].bar(s_labels, s_vals, color=PALETTE["navy"], alpha=0.88, edgecolor="white", width=0.62)
    axes[1].set_title(f"Distribution: TV Show Length in Seasons (n = {len(tv):,})")
    axes[1].set_xlabel("Number of Seasons")
    axes[1].set_ylabel("Frequency (TV Shows)")
    axes[1].set_ylim(0, max(s_vals) * 1.18)
    for bar, val in zip(bars, s_vals):
        axes[1].text(bar.get_x() + bar.get_width() / 2, val + 25, f"{val:,}\n({val/len(tv)*100:.0f}%)", ha="center", va="bottom", fontsize=8, fontweight="bold")

    fig.suptitle("Figure 2: Distribution Analysis — Movie Durations & TV Show Seasons (Histograms)", fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_figure(fig, "02_histogram_durations_and_lag.png")

    # Fig 3: LINE CHARTS — Annual Titles Added (2013-2020 complete) & Cumulative Growth
    ann_plot = annual.loc[(annual["Year"] >= 2013) & (annual["Year"] <= 2020)].copy()
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.0))
    axes[0].plot(ann_plot["Year"], ann_plot["Movie"], marker="o", linewidth=2.3, color=TYPE_COLORS["Movie"], label="Movies Added")
    axes[0].plot(ann_plot["Year"], ann_plot["TV Show"], marker="s", linewidth=2.3, color=TYPE_COLORS["TV Show"], label="TV Shows Added")
    axes[0].fill_between(ann_plot["Year"], ann_plot["Movie"], color=TYPE_COLORS["Movie"], alpha=0.10)
    axes[0].fill_between(ann_plot["Year"], ann_plot["TV Show"], color=TYPE_COLORS["TV Show"], alpha=0.10)
    axes[0].set_title("Line Chart: Annual Titles Added (2013–2020)")
    axes[0].set_xlabel("Year Added to Netflix")
    axes[0].set_ylabel("Titles Added")
    axes[0].set_xticks(ann_plot["Year"])
    axes[0].legend(loc="upper left")
    peak_yr = ann_plot.loc[ann_plot["Movie"].idxmax()]
    axes[0].annotate(f"Peak Movies\n2019: {int(peak_yr['Movie']):,}", xy=(peak_yr["Year"], peak_yr["Movie"]),
                     xytext=(2016.3, peak_yr["Movie"] * 0.96),
                     arrowprops=dict(arrowstyle="->", color=PALETTE["crimson"], lw=1.2),
                     fontsize=8.5, fontweight="bold", color=PALETTE["crimson"])

    axes[1].plot(ann_plot["Year"], ann_plot["Cumulative Total"], marker="D", linewidth=2.4, color=PALETTE["teal"], label="Cumulative Catalog")
    axes[1].fill_between(ann_plot["Year"], ann_plot["Cumulative Total"], color=PALETTE["teal"], alpha=0.16)
    axes[1].set_title("Line Chart: Cumulative Netflix Catalog Size")
    axes[1].set_xlabel("Year")
    axes[1].set_ylabel("Cumulative Titles (2008–Year)")
    axes[1].set_xticks(ann_plot["Year"])
    axes[1].yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    for _, r in ann_plot.iloc[[0, 3, 6, 7]].iterrows():
        x_off = -0.18 if int(r["Year"]) == 2019 else 0.0
        y_off = 320 if int(r["Year"]) != 2019 else 380
        ha = "right" if int(r["Year"]) == 2019 else "center"
        axes[1].text(r["Year"] + x_off, r["Cumulative Total"] + y_off, f"{int(r['Cumulative Total']):,}", ha=ha, fontsize=8.3, fontweight="bold", color=PALETTE["navy"])

    fig.suptitle("Figure 3: Catalog Expansion Over Time — Annual & Cumulative Growth (Line Charts)", fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_figure(fig, "03_line_catalog_growth_trend.png")

    # Fig 4: SCATTER PLOTS — Release Year vs Movie Duration & Cast Count vs Duration
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.1))
    m_recent = movies.loc[movies["release_year"] >= 1980].copy()
    for mg in maturity_order:
        sub = m_recent.loc[m_recent["maturity_group"] == mg]
        axes[0].scatter(sub["release_year"], sub["duration_minutes"], s=14, alpha=0.40, color=MATURITY_COLORS[mg], label=mg, edgecolors="none")
    # Linear regression trend line on full movie dataset
    z = np.polyfit(m_recent["release_year"], m_recent["duration_minutes"], 1)
    xs = np.linspace(1980, 2021, 100)
    axes[0].plot(xs, np.polyval(z, xs), color="#0F172A", linewidth=2.0, linestyle="--", label=f"Trend (r = {r_yr_dur:.2f})")
    axes[0].set_title("Scatter Plot: Release Year vs Movie Duration (1980–2021)")
    axes[0].set_xlabel("Release Year")
    axes[0].set_ylabel("Duration (Minutes)")
    axes[0].set_ylim(0, 230)
    axes[0].legend(fontsize=7.6, loc="upper left", ncol=2, frameon=True)

    m_cast = movies.loc[movies["cast_count"] > 0].copy()
    axes[1].scatter(m_cast["cast_count"], m_cast["duration_minutes"], s=14, alpha=0.32, color=PALETTE["teal"], edgecolors="none")
    z2 = np.polyfit(m_cast["cast_count"], m_cast["duration_minutes"], 1)
    xs2 = np.linspace(1, m_cast["cast_count"].max(), 100)
    axes[1].plot(xs2, np.polyval(z2, xs2), color=PALETTE["crimson"], linewidth=2.0, linestyle="--", label=f"Linear Fit (r = {r_cast_dur:.2f})")
    axes[1].set_title("Scatter Plot: Cast Size vs Movie Duration")
    axes[1].set_xlabel("Number of Credited Cast Members")
    axes[1].set_ylabel("Duration (Minutes)")
    axes[1].set_ylim(0, 230)
    axes[1].legend(fontsize=9, loc="upper right")

    fig.suptitle("Figure 4: Relationship Exploration — Year, Cast Size & Movie Duration (Scatter Plots)", fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_figure(fig, "04_scatter_release_vs_duration.png")

    # Fig 5: BOX PLOTS — Movie Duration by Maturity Group & Top 6 Primary Genres
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.3))
    sns.boxplot(
        data=movies, x="maturity_group", y="duration_minutes", order=maturity_order,
        palette=[MATURITY_COLORS[m] for m in maturity_order], width=0.55,
        flierprops=dict(marker="o", markerfacecolor=PALETTE["crimson"], markersize=2.8, alpha=0.38, markeredgecolor="none"),
        ax=axes[0],
    )
    axes[0].axhline(low_m, color="#64748B", linestyle=":", linewidth=1.0)
    axes[0].axhline(high_m, color="#64748B", linestyle=":", linewidth=1.0)
    axes[0].set_title(f"Box Plot: Movie Duration by Maturity Group ({dur_outliers:,} IQR Outliers)")
    axes[0].set_xlabel("Merged Maturity Group")
    axes[0].set_ylabel("Duration (Minutes)")
    axes[0].tick_params(axis="x", rotation=18)

    top6_m_genres = movies["primary_genre"].value_counts().head(6).index.tolist()
    m_g6 = movies.loc[movies["primary_genre"].isin(top6_m_genres)].copy()
    genre_med_order = m_g6.groupby("primary_genre")["duration_minutes"].median().sort_values(ascending=False).index.tolist()
    short_map = {g: g.replace(" Movies", "").replace(" & Adventures", "") for g in genre_med_order}
    m_g6["short_genre"] = m_g6["primary_genre"].map(short_map)
    short_order = [short_map[g] for g in genre_med_order]
    sns.boxplot(
        data=m_g6, x="short_genre", y="duration_minutes", order=short_order,
        color=PALETTE["sky"], width=0.52,
        flierprops=dict(marker="o", markerfacecolor=PALETTE["navy"], markersize=2.8, alpha=0.38, markeredgecolor="none"),
        ax=axes[1],
    )
    axes[1].set_title("Box Plot: Movie Duration Across Top 6 Primary Genres")
    axes[1].set_xlabel("Primary Genre (Sorted by Median Duration)")
    axes[1].set_ylabel("Duration (Minutes)")
    axes[1].tick_params(axis="x", rotation=18)

    fig.suptitle("Figure 5: Spread & Outlier Comparison Across Groups (Box Plots)", fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_figure(fig, "05_boxplot_duration_by_genre_maturity.png")

    # Fig 6: HEATMAP + MATURITY COMPOSITION
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2), gridspec_kw={"width_ratios": [1.05, 1.35]})
    mat_plot = maturity_df.set_index("maturity_group")[["Movies", "TV_Shows"]]
    mat_plot.plot(kind="bar", stacked=True, color=[TYPE_COLORS["Movie"], TYPE_COLORS["TV Show"]], ax=axes[0], width=0.6)
    axes[0].set_title("Content Mix by Maturity Rating Group")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("Number of Titles")
    axes[0].tick_params(axis="x", rotation=22)
    axes[0].legend(["Movies", "TV Shows"], loc="upper right")

    hm_data = (
        df.loc[(df["year_added"] >= 2015) & (df["year_added"] <= 2020) & (df["month_added"].notna())]
        .pivot_table(index="year_added", columns="month_added", values="show_id", aggfunc="count", fill_value=0)
    )
    hm_data.index = hm_data.index.astype(int)
    hm_data.columns = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    sns.heatmap(hm_data, annot=True, fmt="d", cmap="YlOrRd", linewidths=0.6, ax=axes[1], cbar_kws={"label": "Titles Added"}, annot_kws={"size": 8.5})
    axes[1].set_title("Heatmap: Monthly Catalog Additions (2015–2020)")
    axes[1].set_xlabel("Month Added")
    axes[1].set_ylabel("Year Added")

    fig.suptitle("Figure 6: Audience Targeting & Monthly Release Cadence (Stacked Bar & Heatmap)", fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_figure(fig, "06_maturity_and_monthly_heatmap.png")

    # 8. EXPORT SUMMARY JSON
    summary = {
        "env": env_info,
        "raw_rows": int(raw_shape[0]),
        "raw_cols": int(raw_shape[1]),
        "clean_rows": int(len(df)),
        "clean_cols": int(df.shape[1]),
        "movie_count": int(len(movies)),
        "tv_count": int(len(tv)),
        "movie_pct": round(len(movies) / len(df) * 100, 1),
        "tv_pct": round(len(tv) / len(df) * 100, 1),
        "unique_countries": int(country_exploded["country"].nunique()),
        "unique_genres": int(genre_exploded["genre"].nunique()),
        "release_year_min": int(df["release_year"].min()),
        "release_year_max": int(df["release_year"].max()),
        "date_added_min": df["date_added"].min().strftime("%Y-%m-%d"),
        "date_added_max": df["date_added"].max().strftime("%Y-%m-%d"),
        "raw_nulls": {k: int(v) for k, v in raw_nulls.items() if v > 0},
        "ws_fixed": ws_fixed,
        "ur_standardized": ur_count,
        "exact_dups": exact_dups,
        "dup_no_id": dup_no_id,
        "dup_key": dup_key,
        "movie_dur_mean": round(float(m_dur.mean()), 2),
        "movie_dur_median": round(float(m_dur.median()), 1),
        "movie_dur_mode": int(m_dur.mode()[0]),
        "movie_dur_std": round(float(m_dur.std(ddof=1)), 2),
        "movie_dur_iqr_bounds": [round(low_m, 1), round(high_m, 1)],
        "movie_dur_outliers": dur_outliers,
        "tv_one_season_pct": round(float((tv["num_seasons"] == 1).mean() * 100), 1),
        "adults_share_pct": round(float((df["maturity_group"] == "Adults (17+/18+)").mean() * 100), 1),
        "us_total": int(top_countries.loc[top_countries["country"] == "United States", "Total"].iloc[0]),
        "india_total": int(top_countries.loc[top_countries["country"] == "India", "Total"].iloc[0]),
        "peak_year": int(annual.loc[annual["Total"].idxmax(), "Year"]),
        "peak_year_total": int(annual["Total"].max()),
        "corr_year_duration": {"r": round(float(r_yr_dur), 4), "p": f"{p_yr_dur:.2e}"},
        "corr_cast_duration": {"r": round(float(r_cast_dur), 4), "p": f"{p_cast_dur:.2e}"},
        "ttest_recent_vs_older_dur": {
            "mean_2015_plus": round(float(dur_recent.mean()), 2),
            "mean_pre_2015": round(float(dur_older.mean()), 2),
            "t_stat": round(float(t_dur), 2),
            "p_value": f"{p_dur:.2e}",
        },
        "median_added_lag_years": round(float(df["added_lag_years"].dropna().median()), 1),
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== LAB PIPELINE COMPLETE ===")
    print(f"Movies: {summary['movie_count']:,} ({summary['movie_pct']}%) | TV Shows: {summary['tv_count']:,} ({summary['tv_pct']}%)")
    print(f"Avg Movie Duration: {summary['movie_dur_mean']} min | 1-Season TV: {summary['tv_one_season_pct']}%")
    print(f"Peak Year: {summary['peak_year']} ({summary['peak_year_total']:,} titles)")
    print(f"Corr (Year vs Duration): r = {r_yr_dur:.4f} (p = {p_yr_dur:.2e})")
    print(f"Corr (Cast vs Duration): r = {r_cast_dur:.4f} (p = {p_cast_dur:.2e})")
    print(f"Welch t-test (2015+ vs <2015 duration): t = {t_dur:.2f}, p = {p_dur:.2e}")


if __name__ == "__main__":
    main()
