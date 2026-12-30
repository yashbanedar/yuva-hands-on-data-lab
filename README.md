# Hands-On Data Lab Implementation — Netflix Movies & TV Shows EDA

**Yuva Internship Program | Task 2**

A practical, executed Jupyter Notebook and Python data science lab demonstrating environment setup, data import & exploration, Pandas data manipulation, data cleaning, multi-chart visualizations (**bar, histogram, line, scatter, box plots & heatmap**), and descriptive statistics on the real-world **Netflix Movies & TV Shows Dataset (`7,787` titles)**.

---

## Key Highlights

- **Environment Verified:** Python `3.13.7`, Pandas `2.3.2`, NumPy `2.3.3`, Matplotlib `3.10.6`, Seaborn `0.13.2`, SciPy `1.16.2`, `ipykernel` + `nbclient` (executed `.ipynb` with saved outputs & inline charts).
- **Data Cleaning (`7,787 × 12` → `7,787 × 29`):** Fixed `114` whitespace anomalies (incl. `88` `date_added` rows), converted `date_added` to `datetime64[ns]`, parsed mixed `duration` strings (`'90 min'` / `'2 Seasons'`) into numeric columns, imputed missing `director` (`2,389`), `cast` (`718`), `country` (`507`), and `rating` (`7`), standardized `UR` → `NR` (`5`), and verified `0` duplicate catalog entries.
- **Pandas Manipulation:** Demonstrated selecting, filtering, sorting, grouping, multi-valued `.explode()`, and relational merging (`pd.merge` with `data/rating_maturity_lookup.csv`).
- **Core Findings:**
  - **Movies vs. TV:** `5,377` Movies (**69.1%**) vs. `2,410` TV Shows (**30.9%**).
  - **Peak Expansion:** **2019** (`2,153` titles added); in 2020, TV additions kept rising (+6.3%) even as movies dipped (-12.4%).
  - **Audience Targeting:** Adults (`TV-MA`, `R`, `NC-17`) lead with **45.3%** of the catalog; Teens follow with **29.8%**.
  - **Runtime & Seasons:** Avg movie runtime is **99.3 min** (median **98**, mode **90**); **66.7%** of TV shows have just **1 season**. Post-2015 movies are significantly shorter (`94.8` vs. `107.7` min, `t = -15.38`, `p = 1.26e-51`).
  - **Global Supply:** **United States** (`3,297`) and **India** (`990`) lead total content; Japan & South Korea skew strongly toward TV series.

---

## Repository Structure

```text
yuva-hands-on-data-lab/
├── data/
│   ├── netflix_titles_raw.csv             # Raw TidyTuesday CSV (7,787 × 12)
│   ├── rating_maturity_lookup.csv         # Reference lookup table for pd.merge()
│   └── netflix_titles_cleaned.csv         # Cleaned & enriched catalog (7,787 × 29)
├── outputs/
│   ├── lab_summary.json                   # Machine-readable metrics & test outputs
│   ├── figures/                           # 6 visualizations (Bar, Hist, Line, Scatter, Box, Heatmap)
│   └── tables/                            # 8 exported CSV summary tables
├── reports/
│   └── Yuva_Hands_On_Data_Lab_Report.docx # Compact Word lab report
├── src/
│   ├── netflix_data_lab.py                # Reproducible end-to-end script
│   ├── build_notebook.py                  # Builds & executes .ipynb via nbclient
│   └── build_report.py                    # Programmatic Word (.docx) generator
├── Netflix_Hands_On_Data_Lab.ipynb        # Executed notebook with outputs & inline charts
├── requirements.txt
├── SUBMISSION_DESCRIPTION.txt             # Ready-to-paste portal description (>300 words)
├── .gitignore
└── README.md
```

## How to Reproduce

```bash
pip install -r requirements.txt
python src/netflix_data_lab.py
python src/build_notebook.py
python src/build_report.py
```

## Dataset Source
Netflix Movies & TV Shows CSV via TidyTuesday: `https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2021/2021-04-20/netflix_titles.csv`.
