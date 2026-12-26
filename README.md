# OECD Gender Analysis

This project analyzes OECD gender equality indicators for countries and
produces a merged dataset, descriptive statistics, hypothesis-test results,
and a written report. It also includes a Jupyter notebook for exploratory
visualizations.

## Included indicators

The pipeline combines six latest-available OECD exports:

- Gender wage gap
- Tertiary education attainment gap
- Youth coding gap
- Share of women among STEM graduates
- Labour force participation gap
- Part-time employment gap

The raw files are expected in `data/raw/`. The default configuration uses:

```text
gender_wage_gap.csv
gender_wage_gap_timespan.csv
lfp_gap_15_74.csv
lfp_gap_15_74_timespan.csv
part_time_gap_15_64.csv
part_time_gap_15_64_timespan.csv
tertiary_attainment_gap_25_34.csv
tertiary_attainment_gap_25_34_timespan.csv
women_stem_graduates_pct.csv
women_stem_graduates_pct_timespan.csv
youth_coding_gap_16_24.csv
youth_coding_gap_16_24_timespan.csv
```

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/) for dependency and environment management

The project dependencies are declared in `pyproject.toml`.

## Setup

From the project root:

```bash
uv sync
```

This creates or updates the project environment and installs the dependencies
from `uv.lock`.

## Run the analysis

Run the default pipeline:

```bash
uv run oecd-gender-analysis
```

The command reads files from `data/raw/`, writes results to
`data/processed/`, and prints the analysis report to the terminal.

You can override the input and output directories and the significance level:

```bash
uv run oecd-gender-analysis \
  --raw-dir data/raw \
  --processed-dir data/processed \
  --alpha 0.05
```

Run `uv run oecd-gender-analysis --help` for the complete command-line
reference.

## Outputs

The pipeline creates these files in `data/processed/`:

- `oecd_gender_analysis_ready.csv` - merged, cleaned data with derived
  classification columns
- `descriptive_statistics.csv` - summary statistics for the numeric
  indicators
- `analysis_report.txt` - descriptive findings, hypothesis-test results,
  significance decisions, and recommendations

The pipeline also prints the report to standard output.

### Generated figures

Running the visualization notebook creates PNG charts in `data/figures/`:

- `histograms.png` - distributions of the six analysis variables
- `hypothesis_correlations.png` - correlation panels for H1, H2, and H3
- `latest_vs_long_run.png` - long-run and latest-year absolute gap sizes
- `h1_scatter.png` - college-gap and pay-gap scatter plot
- `h2_groups.png` - coding-gap groups and women's STEM-share distributions
- `h3_stacked.png` - workforce-gap and part-time-gap category shares

The notebook creates `data/figures/` automatically if it does not exist.

### Timeseries outputs

The main pipeline does not create timeseries files unless you enable the
optional timespan workflow:

```bash
uv run oecd-gender-analysis --with-timespan
```

This reads the `*_timespan.csv` files in `data/raw/` and writes these files to
`data/processed/timeseries/`:

- `timespan_means_long.csv` - parsed timespan observations for each indicator
- `timespan_means_summary.csv` - span counts, year ranges, mean-of-means,
  and latest value for each indicator
- `timespan_means_forecasts.csv` - flat, drift, and damped forecasts for
  indicators with at least two observations

The forecast file is omitted when no indicator has enough observations to
produce a forecast.

## Input format

The default raw files are OECD dashboard-style CSV exports with two metadata
rows, followed by a header and one row per country. The default configuration
skips those two metadata rows.

For each configured indicator, the parser expects:

- A country column. `Category` is used by the bundled exports; supported
  fallbacks include `REF_AREA`, `Country`, `COUNTRY`, `Location`, and
  `LOCATION`.
- A value column:
  - `Women` and `Men` for gender-gap indicators. The pipeline calculates
    men minus women.
  - `Median wage` for the gender wage-gap indicator.
  - `Tertiary education` for the women's STEM-share indicator.

The parser also recognizes common fallback names for year and value columns,
including `TIME_PERIOD`, `Year`, `OBS_VALUE`, and `Value`. If a file has a
different layout, add or update its `IndicatorSpec` in
`src/oecd_gender_analysis/config.py` so the parser uses the correct column
names and `skiprows` value.

The pipeline excludes common aggregate regions such as `OECD`, `EU27`, `G7`,
and `WORLD`. It skips a missing raw file with a warning, but raises an error
when no configured input files are found.

## Explore the notebook

Start Jupyter from the project root:

```bash
uv run jupyter notebook
```

Open `notebooks/gender_analysis_visualizations.ipynb`. The notebook loads
`data/processed/oecd_gender_analysis_ready.csv`; if that file is missing, it
runs the analysis pipeline using `data/raw/` to build it.

The notebook also loads `data/processed/timeseries/timespan_means_long.csv`
when it exists. Timeseries data is optional, so the notebook can still run
without it.

The notebook provides exploratory plots and statistical views. It saves the
generated PNG charts to `data/figures/` and uses the same project environment
as the command-line pipeline.

## Project structure

```text
.
├── data
│   ├── figures
│   ├── processed
│   └── raw
│       ├── gender_wage_gap.csv
│       ├── gender_wage_gap_timespan.csv
│       ├── lfp_gap_15_74.csv
│       ├── lfp_gap_15_74_timespan.csv
│       ├── part_time_gap_15_64.csv
│       ├── part_time_gap_15_64_timespan.csv
│       ├── tertiary_attainment_gap_25_34.csv
│       ├── tertiary_attainment_gap_25_34_timespan.csv
│       ├── women_stem_graduates_pct.csv
│       ├── women_stem_graduates_pct_timespan.csv
│       ├── youth_coding_gap_16_24.csv
│       └── youth_coding_gap_16_24_timespan.csv
├── notebooks
│   └── gender_analysis_visualizations.ipynb
├── src
│   └── oecd_gender_analysis
│       ├── __init__.py
│       ├── __main__.py
│       ├── analysis.py
│       ├── cli.py
│       ├── config.py
│       ├── io.py
│       ├── pipeline.py
│       └── reporting.py
├── .gitignore
├── README.md
├── pyproject.toml
└── uv.lock
```

## Architecture

The implementation uses focused modules under `src/oecd_gender_analysis/`:

- `config.py` defines `IndicatorSpec` and `AnalysisConfig`.
- `io.py` loads, normalizes, and merges raw CSV exports.
- `analysis.py` derives classifications, calculates descriptive statistics,
  and runs the three hypothesis tests.
- `reporting.py` formats recommendations and the text report.
- `pipeline.py` coordinates the complete workflow.
- `cli.py` parses command-line arguments and invokes the pipeline.
- `__init__.py` exposes the supported public API.

The package entry point delegates to `cli.main()` through `__main__.py`.

## Troubleshooting

### `uv` is not found

Install uv, then verify it is available:

```bash
uv --version
```

### No CSV files are found

Confirm that the raw files exist under `data/raw/`, or pass the correct
directory with `--raw-dir`.

### A raw file cannot be parsed

Check that the file contains the expected metadata rows, header names, and
country values. Update the matching `IndicatorSpec` in
`src/oecd_gender_analysis/config.py` if the source export layout has changed.

### The notebook cannot find the processed CSV

Run `uv run oecd-gender-analysis` from the project root first, and then restart
the notebook kernel if it was already running.

## Question and hypotheses
Do gender gaps in education and skills line up with gaps in pay and work across 41 countries?
1. College completion gap vs full-time pay gap (Pearson)
2. Youth coding gap groups vs women's STEM share (Welch t-test)
3. Workforce gap vs part-time gap (chi-square)

## Data
Source: OECD gender dashboard (latest available value per country). Extracted: 2026-12-21.
All gaps are men minus women (negative = women ahead). Reference years differ by indicator.
| Measure | Unit | Countries | Missing |
| --- | --- | --- | --- |
| Pay gap | %, positive = men earn more | 41 | 0 |
| College gap 25-34 | points | 41 | 0 |
| Youth coding gap 16-24 | points | 28 | 13 |
| Women's STEM share | % | 41 | 0 |
| Workforce gap 15-74 | points | 38 | 3 |
| Part-time gap 15-64 | points | 41 | 0 |

## Check your run
H1: n = 41, r = -0.011, p = 0.946. 
H2: 14 vs 14, t = -1.83, p = 0.079.
H3: n = 38, chi2 = 0.085, p = 0.770.
