from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .analysis import (
    classify_and_prepare_variables,
    run_descriptive_analysis,
    test_h1_education_and_wage_gap,
    test_h2_coding_gap_and_stem_share,
    test_h3_lfp_tier_and_part_time_tier,
)
from .config import AnalysisConfig
from .io import load_dashboard_csv, load_timespan_csv, merge_cross_sectional
from .reporting import format_report

_SPAN_RE = re.compile(r"(\d{4})(?:\s*(?:[-–—/]|to)\s*(\d{4}))?")

def _parse_span(raw: object) -> tuple[float, float, float]:
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return (np.nan, np.nan, np.nan)
    match = _SPAN_RE.search(str(raw).strip())
    if not match:
        return (np.nan, np.nan, np.nan)
    start = float(match.group(1))
    end = float(match.group(2)) if match.group(2) else start
    return (start, end, (start + end) / 2.0)


def _run_timespan_means(config: AnalysisConfig, horizon: int = 3, damping: float = 0.85) -> None:
    """Summarize and project *_timespan.csv OECD means without altering H1-H3 sample sizes."""
    frames: list[pd.DataFrame] = []
    for key, spec in config.indicators.items():
        base = spec.filename.removesuffix(".csv")
        span_path = config.raw_dir / f"{base}_timespan.csv"
        if not span_path.exists():
            continue

        df = load_timespan_csv(
            span_path,
            indicator=key,
            skiprows=2,
            gap_mode=getattr(spec, "gap_mode", "male_minus_female"),
        )
        if df.empty:
            continue

        sub = df[["indicator", "source_file", "value", "timespan_raw"]].copy()
        sub["value"] = pd.to_numeric(sub["value"], errors="coerce")
        sub["timespan_raw"] = sub["timespan_raw"].astype(str)
        sub = sub.dropna(subset=["value"])

        parsed = sub["timespan_raw"].map(_parse_span)
        sub["start_year"] = [p[0] for p in parsed]
        sub["end_year"] = [p[1] for p in parsed]
        sub["mid_year"] = [p[2] for p in parsed]
        sub = sub.dropna(subset=["start_year", "end_year", "mid_year"])
        frames.append(sub)

    if not frames:
        return

    long_df = pd.concat(frames, ignore_index=True).sort_values(
        ["indicator", "end_year", "start_year"]
    )
    ts_dir = config.processed_dir / "timeseries"
    ts_dir.mkdir(parents=True, exist_ok=True)
    long_df.to_csv(ts_dir / "timespan_means_long.csv", index=False)

    summaries, forecasts = [], []
    for ind, grp in long_df.groupby("indicator", sort=True):
        grp = grp.dropna(subset=["end_year"]).sort_values(
            ["end_year", "start_year"]
        )
        vals = grp["value"].to_numpy(dtype=float)
        ends = grp["end_year"].to_numpy(dtype=int)
        summaries.append(
            {
                "indicator": ind,
                "n_spans": len(vals),
                "min_start_year": int(grp["start_year"].min()),
                "max_end_year": int(ends[-1]),
                "mean_of_means": float(np.mean(vals)),
                "latest_value": float(vals[-1]),
                "latest_timespan": str(grp["timespan_raw"].iloc[-1]),
            }
        )
        if len(vals) >= 2:
            drift = float(np.mean(np.diff(vals)))
            lvl, tr = float(vals[-1]), drift
            for h in range(1, horizon + 1):
                tr *= damping
                lvl += tr
                forecasts.append(
                    {
                        "indicator": ind,
                        "anchor_end_year": int(ends[-1]),
                        "horizon": h,
                        "naive_flat": float(vals[-1]),
                        "drift_forecast": float(vals[-1] + h * drift),
                        "damped_forecast": float(lvl),
                    }
                )

    pd.DataFrame(summaries).to_csv(
        ts_dir / "timespan_means_summary.csv", index=False
    )
    if forecasts:
        pd.DataFrame(forecasts).to_csv(
            ts_dir / "timespan_means_forecasts.csv", index=False
        )

def run_pipeline(
    config: AnalysisConfig,
    with_timespan: bool = False,
    forecast_horizon: int = 3,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Run the complete OECD gender analysis workflow."""
    config.raw_dir.mkdir(parents=True, exist_ok=True)
    config.processed_dir.mkdir(parents=True, exist_ok=True)

    cross_tables: list[pd.DataFrame] = []
    for key, spec in config.indicators.items():
        csv_path = config.raw_dir / spec.filename
        if not csv_path.exists():
            print(f"[WARN] Skipping {key}: {csv_path} not found")
            continue
        _, df_cross = load_dashboard_csv(
            csv_path=csv_path,
            spec=spec,
            include_countries=config.include_countries,
            exclude_countries=config.exclude_countries,
        )
        cross_tables.append(df_cross)

    if not cross_tables:
        raise RuntimeError(f"No CSV files found in {config.raw_dir}")

    merged = merge_cross_sectional(cross_tables)
    prepared = classify_and_prepare_variables(merged)
    prepared.to_csv(
        config.processed_dir / "oecd_gender_analysis_ready.csv", index=False
    )

    numeric_cols = [
        spec.value_col
        for spec in config.indicators.values()
        if spec.value_col in prepared.columns
    ]
    desc_df = run_descriptive_analysis(prepared, numeric_cols)
    desc_df.to_csv(
        config.processed_dir / "descriptive_statistics.csv", index=False
    )

    h1 = test_h1_education_and_wage_gap(prepared)
    h2 = test_h2_coding_gap_and_stem_share(prepared)
    h3 = test_h3_lfp_tier_and_part_time_tier(prepared)

    report = format_report(desc_df, h1, h2, h3, alpha=config.alpha)
    (config.processed_dir / "analysis_report.txt").write_text(
        report, encoding="utf-8"
    )

    if with_timespan:
        _run_timespan_means(config, horizon=forecast_horizon)

    return prepared, desc_df, report
