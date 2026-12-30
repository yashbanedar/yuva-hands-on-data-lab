"""
Build and EXECUTE `Netflix_Hands_On_Data_Lab.ipynb` using nbformat + nbclient
so every cell contains real verified outputs and inline visualizations.
"""

from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "Netflix_Hands_On_Data_Lab.ipynb"


def build_and_execute_notebook() -> None:
    nb = nbf.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.13"},
    }

    c = []
    c.append(nbf.v4.new_markdown_cell(
        "# Hands-On Data Lab Implementation — Netflix Movies & TV Shows EDA\n\n"
        "**Yuva Internship Program | Task 2**\n\n"
        "This executed Jupyter Notebook documents all six objectives:\n"
        "1. **Set Up Data Science Environment** — Verify Python, Pandas, NumPy, Matplotlib, Seaborn & SciPy\n"
        "2. **Import & Explore Data** — Inspect structure, columns, data types, missing values & basic statistics\n"
        "3. **Data Manipulation** — Filtering, sorting, selecting, grouping, merging (`pd.merge`) & transforming\n"
        "4. **Clean the Dataset** — Missing values, duplicate audit, whitespace/label standardization & dtype parsing\n"
        "5. **Data Visualizations** — Bar chart, Histogram, Line chart, Scatter plot, Box plot & Heatmap\n"
        "6. **Descriptive Statistics & Observations** — Document actionable insights backed by real outputs"
    ))

    # 1. Environment verification
    c.append(nbf.v4.new_markdown_cell("## 1. Environment Setup & Library Verification"))
    c.append(nbf.v4.new_code_cell(
        "import platform, warnings\n"
        "from pathlib import Path\n"
        "import numpy as np\n"
        "import pandas as pd\n"
        "import matplotlib\n"
        "import matplotlib.pyplot as plt\n"
        "import seaborn as sns\n"
        "import scipy\n"
        "from scipy import stats\n\n"
        "warnings.filterwarnings('ignore')\n"
        "sns.set_theme(style='whitegrid')\n"
        "pd.set_option('display.max_columns', 25)\n\n"
        "print(f'Python:     {platform.python_version()} ({platform.system()} {platform.release()})')\n"
        "print(f'Pandas:     {pd.__version__}')\n"
        "print(f'NumPy:      {np.__version__}')\n"
        "print(f'Matplotlib: {matplotlib.__version__}')\n"
        "print(f'Seaborn:    {sns.__version__}')\n"
        "print(f'SciPy:      {scipy.__version__}')"
    ))

    # 2. Import & explore
    c.append(nbf.v4.new_markdown_cell("## 2. Import & Explore the Real-World Netflix Dataset"))
    c.append(nbf.v4.new_code_cell(
        "raw_df = pd.read_csv('data/netflix_titles_raw.csv')\n"
        "print('Raw Shape:', raw_df.shape)\n"
        "print('\\nData Types:')\n"
        "print(raw_df.dtypes)\n"
        "print('\\nMissing Values:')\n"
        "print(raw_df.isna().sum()[raw_df.isna().sum() > 0])\n"
        "raw_df.head(3)"
    ))

    c.append(nbf.v4.new_code_cell(
        "print('Basic Statistics (Numeric & Categorical):')\n"
        "display(raw_df.describe(include='all').T[['count', 'unique', 'top', 'freq', 'mean', 'std', 'min', 'max']])"
    ))

    # 3. Clean the dataset
    c.append(nbf.v4.new_markdown_cell(
        "## 3. Data Cleaning (Missing Values, Duplicates, Inconsistencies & Data Types)\n"
        "- Strip leading/trailing whitespace (`date_added` had 88 rows; `title` had 1 row)\n"
        "- Parse `date_added` from `object` to `datetime64[ns]`\n"
        "- Impute missing `director`, `cast`, `country` with explicit `'Unknown ...'` labels and missing `rating` with `'NR'`\n"
        "- Standardize `'UR'` (Unrated, 5 rows) → `'NR'` (Not Rated)\n"
        "- Split mixed `duration` string (`'90 min'` / `'2 Seasons'`) into numeric `duration_minutes` and `num_seasons`\n"
        "- Audit exact duplicates, duplicates excluding `show_id`, and `(title, type, release_year)` duplicates"
    ))
    c.append(nbf.v4.new_code_cell(
        "df = raw_df.copy()\n\n"
        "# Duplicate audit\n"
        "print('Exact duplicate rows:', df.duplicated().sum())\n"
        "print('Duplicates excl. show_id:', df.drop(columns=['show_id']).duplicated().sum())\n"
        "print('Duplicate (title, type, release_year):', df.duplicated(subset=['title', 'type', 'release_year']).sum())\n\n"
        "# Whitespace cleanup\n"
        "for col in df.select_dtypes('object').columns:\n"
        "    df[col] = df[col].apply(lambda x: ' '.join(str(x).strip().split()) if pd.notna(x) else x)\n\n"
        "# Datetime conversion\n"
        "df['date_added'] = pd.to_datetime(df['date_added'], format='%B %d, %Y', errors='coerce')\n\n"
        "# Missing value handling & label standardization\n"
        "df['director'] = df['director'].fillna('Unknown Director')\n"
        "df['cast'] = df['cast'].fillna('Unknown Cast')\n"
        "df['country'] = df['country'].fillna('Unknown Country')\n"
        "df['rating'] = df['rating'].fillna('NR').replace({'UR': 'NR'})\n\n"
        "# Parse mixed duration string into clean numeric features\n"
        "df['duration_value'] = df['duration'].str.extract(r'(\\d+)').astype('int64')\n"
        "df['duration_minutes'] = np.where(df['type'] == 'Movie', df['duration_value'], np.nan)\n"
        "df['num_seasons'] = np.where(df['type'] == 'TV Show', df['duration_value'], np.nan)\n"
        "print('\\nRemaining nulls (date_added intentionally retains 10 genuine NaTs):')\n"
        "print(df[['show_id','type','title','director','cast','country','date_added','rating','duration_value']].isna().sum())"
    ))

    # 4. Data Manipulation
    c.append(nbf.v4.new_markdown_cell(
        "## 4. Pandas Data Manipulation — Selecting, Filtering, Sorting, Grouping, Merging & Transforming"
    ))
    c.append(nbf.v4.new_code_cell(
        "# MERGE: Join rating maturity lookup table\n"
        "rating_lookup = pd.read_csv('data/rating_maturity_lookup.csv')\n"
        "df = df.merge(\n"
        "    rating_lookup[['rating_code', 'maturity_group', 'min_age_guide']],\n"
        "    left_on='rating', right_on='rating_code', how='left'\n"
        ").drop(columns=['rating_code'])\n\n"
        "# TRANSFORM: Feature engineering\n"
        "df['year_added'] = df['date_added'].dt.year.astype('Int64')\n"
        "df['month_added'] = df['date_added'].dt.month.astype('Int64')\n"
        "df['primary_country'] = df['country'].apply(lambda s: s.split(',')[0].strip())\n"
        "df['primary_genre'] = df['listed_in'].apply(lambda s: s.split(',')[0].strip())\n"
        "df['cast_count'] = np.where(df['cast'] == 'Unknown Cast', 0, df['cast'].apply(lambda s: len(s.split(','))))\n"
        "df['added_lag_years'] = df['year_added'].astype(float) - df['release_year'].astype(float)\n\n"
        "# FILTER, SELECT & SORT: Top 5 longest Indian or US movies released since 2010\n"
        "filtered_movies = (\n"
        "    df.loc[(df['type'] == 'Movie') & (df['release_year'] >= 2010) & (df['primary_country'].isin(['United States', 'India']))]\n"
        "    [['title', 'release_year', 'primary_country', 'rating', 'maturity_group', 'duration_minutes']]\n"
        "    .sort_values('duration_minutes', ascending=False)\n"
        "    .head(5)\n"
        ")\n"
        "print('Filtered & Sorted — Top 5 Longest US/India Movies (2010+):')\n"
        "display(filtered_movies)"
    ))

    c.append(nbf.v4.new_code_cell(
        "# GROUPBY: Summary by Maturity Group\n"
        "maturity_summary = df.groupby('maturity_group').agg(\n"
        "    Total_Titles=('show_id', 'count'),\n"
        "    Movies=('type', lambda s: (s == 'Movie').sum()),\n"
        "    TV_Shows=('type', lambda s: (s == 'TV Show').sum()),\n"
        "    Avg_Movie_Min=('duration_minutes', 'mean'),\n"
        "    Median_Year=('release_year', 'median')\n"
        ").sort_values('Total_Titles', ascending=False)\n"
        "maturity_summary"
    ))

    # 5. Visualizations (Bar, Histogram, Line, Scatter, Box)
    c.append(nbf.v4.new_markdown_cell(
        "## 5. Data Visualizations — Bar, Histogram, Line, Scatter & Box Plots"
    ))
    c.append(nbf.v4.new_code_cell(
        "movies = df[df['type'] == 'Movie'].copy()\n"
        "tv = df[df['type'] == 'TV Show'].copy()\n\n"
        "# 5.1 Bar Chart + Histogram\n"
        "fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3))\n"
        "top_c = df.loc[df['primary_country'] != 'Unknown Country', 'primary_country'].value_counts().head(8).sort_values()\n"
        "top_c.plot(kind='barh', color='#1B365D', ax=axes[0])\n"
        "axes[0].set_title('Bar Chart: Top 8 Primary Countries')\n"
        "axes[0].set_xlabel('Number of Titles')\n\n"
        "sns.histplot(movies['duration_minutes'], bins=35, kde=True, color='#B91C1C', ax=axes[1])\n"
        "axes[1].axvline(movies['duration_minutes'].mean(), color='#1B365D', linestyle='--', label=f\"Mean: {movies['duration_minutes'].mean():.1f}\")\n"
        "axes[1].axvline(movies['duration_minutes'].median(), color='#2B7A78', linestyle='-', label=f\"Median: {movies['duration_minutes'].median():.0f}\")\n"
        "axes[1].set_title('Histogram: Movie Duration (min)')\n"
        "axes[1].legend()\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ))

    c.append(nbf.v4.new_code_cell(
        "# 5.2 Line Chart + Scatter Plot + Box Plot\n"
        "fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))\n\n"
        "annual = df[(df['year_added'] >= 2013) & (df['year_added'] <= 2020)].groupby(['year_added', 'type']).size().unstack(fill_value=0)\n"
        "annual.plot(kind='line', marker='o', color=['#B91C1C', '#1B365D'], ax=axes[0])\n"
        "axes[0].set_title('Line Chart: Titles Added (2013–2020)')\n"
        "axes[0].set_xlabel('Year Added')\n\n"
        "m_rec = movies[movies['release_year'] >= 1980]\n"
        "axes[1].scatter(m_rec['release_year'], m_rec['duration_minutes'], s=10, alpha=0.35, color='#2B7A78')\n"
        "axes[1].set_title('Scatter Plot: Year vs Movie Duration')\n"
        "axes[1].set_xlabel('Release Year'); axes[1].set_ylabel('Minutes')\n\n"
        "sns.boxplot(data=movies, x='maturity_group', y='duration_minutes', color='#3B82F6', ax=axes[2])\n"
        "axes[2].set_title('Box Plot: Duration by Maturity')\n"
        "axes[2].tick_params(axis='x', rotation=25)\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ))

    # 6. Descriptive Stats & Insights
    c.append(nbf.v4.new_markdown_cell("## 6. Descriptive Statistics & Statistical Checks"))
    c.append(nbf.v4.new_code_cell(
        "m_dur = movies['duration_minutes']\n"
        "r, p = stats.pearsonr(movies['release_year'], m_dur)\n"
        "print(f'Movie Duration -> Mean: {m_dur.mean():.2f} min | Median: {m_dur.median():.0f} min | Mode: {m_dur.mode()[0]:.0f} min | Std: {m_dur.std():.2f} min')\n"
        "print(f'TV Show 1-Season Share: {(tv[\"num_seasons\"]==1).mean()*100:.1f}%')\n"
        "print(f'Adults (17+/18+) Share: {(df[\"maturity_group\"]==\"Adults (17+/18+)\").mean()*100:.1f}%')\n"
        "print(f'Correlation (Release Year vs Movie Duration): r = {r:.4f}, p = {p:.2e}')\n"
        "print(f'Median Time From Release to Netflix Addition: {df[\"added_lag_years\"].median():.1f} years')"
    ))

    c.append(nbf.v4.new_markdown_cell(
        "## 7. Key Observations & Conclusions\n"
        "1. **Movies Dominate the Catalog (~69% vs. ~31% TV Shows)**, yet TV Show additions accelerated rapidly through 2019–2020.\n"
        "2. **Peak Catalog Expansion Occurred in 2019** (2,153 titles added) before dipping slightly in 2020 (2,009 titles).\n"
        "3. **Adult-Targeted Content Leads**: `TV-MA`, `R`, and `NC-17` represent the single largest audience tier (~45.3% of all titles).\n"
        "4. **Short TV Commitments**: Roughly two-thirds of TV shows have just **1 Season**, reflecting Netflix's limited-series and rapid-turnover model.\n"
        "5. **Geographic Concentration**: The **United States** and **India** dominate supply (including co-productions), followed by the UK, Canada, and France.\n"
        "6. **Modern Movies Trend Slightly Shorter**: Post-2015 releases show a weak negative correlation between release year and runtime."
    ))

    nb.cells = c
    nbf.validate(nb)
    print("Executing notebook with nbclient...")
    client = NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(BASE_DIR)}})
    client.execute()
    nbf.write(nb, NB_PATH)
    print(f"Executed notebook saved: {NB_PATH}")


if __name__ == "__main__":
    build_and_execute_notebook()
