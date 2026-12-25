from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm


def run_descriptive_analysis(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Calculate descriptive statistics for the requested numeric columns."""
    rows: list[dict[str, float | int | str]] = []
    n_total = len(df)

    for col in cols:
        if col not in df.columns:
            rows.append({"variable": col, "n_valid": 0, "n_missing": n_total})
            continue

        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(series) > 0:
            q25, q75 = np.percentile(series, [25, 75])
            iqr = float(q75 - q25)
            mean_val = float(series.mean())
            median_val = float(series.median())
            min_val = float(series.min())
            max_val = float(series.max())
        else:
            iqr = mean_val = median_val = min_val = max_val = np.nan

        sd_val = float(series.std(ddof=1)) if len(series) > 1 else np.nan
        skew_val = float(series.skew()) if len(series) > 2 else np.nan
        _, shapiro_p = (
            stats.shapiro(series) if 3 <= len(series) <= 5000 else (np.nan, np.nan)
        )

        rows.append(
            {
                "variable": col,
                "n_valid": int(len(series)),
                "n_missing": int(n_total - len(series)),
                "mean": mean_val,
                "sd": sd_val,
                "median": median_val,
                "iqr": iqr,
                "min": min_val,
                "max": max_val,
                "skew": skew_val,
                "shapiro_p": (
                    float(shapiro_p) if not np.isnan(shapiro_p) else np.nan
                ),
            }
        )

    return pd.DataFrame(rows)


def _median_tier(
    series: pd.Series, above_label: str, below_label: str
) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    median = numeric.median()
    result = pd.Series(index=series.index, dtype="object")
    valid = numeric.notna()
    result.loc[valid & (numeric > median)] = above_label
    result.loc[valid & (numeric <= median)] = below_label
    return result


def classify_and_prepare_variables(df: pd.DataFrame) -> pd.DataFrame:
    """Add median-tier classifications used by the hypothesis tests."""
    out = df.copy()
    if "youth_coding_gap_16_24" in out.columns:
        out["coding_gap_group"] = _median_tier(
            out["youth_coding_gap_16_24"], "High Gap", "Low Gap"
        )
    if "lfp_gap_15_74" in out.columns:
        out["lfp_gap_tier"] = _median_tier(
            out["lfp_gap_15_74"],
            "Above Median LFP Gap",
            "Below/At Median LFP Gap",
        )
    if "part_time_gap_15_64" in out.columns:
        out["part_time_gap_tier"] = _median_tier(
            out["part_time_gap_15_64"],
            "Above Median Part-Time Gap",
            "Below/At Median Part-Time Gap",
        )
    return out


def test_h1_education_and_wage_gap(df: pd.DataFrame) -> dict[str, object]:
    """Test the relationship between education and wage gaps."""
    cols = ["tertiary_attainment_gap_25_34", "gender_wage_gap_ft"]
    if not all(col in df.columns for col in cols):
        return {"status": "SKIPPED", "reason": f"Missing required columns: {cols}"}
    sub = df[cols].dropna()
    if len(sub) < 3:
        return {"status": "INSUFFICIENT_DATA", "n": int(len(sub))}

    x = pd.to_numeric(sub["tertiary_attainment_gap_25_34"], errors="coerce")
    y = pd.to_numeric(sub["gender_wage_gap_ft"], errors="coerce")
    r, p_r = stats.pearsonr(x, y)
    rho, p_rho = stats.spearmanr(x, y)
    model = sm.OLS(y, sm.add_constant(x)).fit()

    return {
        "status": "OK",
        "n": int(len(sub)),
        "pearson_r": float(r),
        "pearson_p_two_tailed": float(p_r),
        "spearman_rho": float(rho),
        "spearman_p_two_tailed": float(p_rho),
        "ols_intercept": float(model.params.iloc[0]),
        "ols_slope": float(model.params.iloc[1]),
        "ols_p_value": float(model.pvalues.iloc[1]),
        "ols_r_squared": float(model.rsquared),
    }


def test_h2_coding_gap_and_stem_share(df: pd.DataFrame) -> dict[str, object]:
    """Compare STEM graduate share across coding-gap tiers."""
    cols = ["coding_gap_group", "women_stem_share_pct"]
    if not all(col in df.columns for col in cols):
        return {"status": "SKIPPED", "reason": f"Missing required columns: {cols}"}
    sub = df[cols].dropna()
    high_group = pd.to_numeric(
        sub.loc[sub["coding_gap_group"] == "High Gap", "women_stem_share_pct"],
        errors="coerce",
    ).dropna()
    low_group = pd.to_numeric(
        sub.loc[sub["coding_gap_group"] == "Low Gap", "women_stem_share_pct"],
        errors="coerce",
    ).dropna()

    if len(high_group) < 2 or len(low_group) < 2:
        return {
            "status": "INSUFFICIENT_DATA",
            "n_high_gap": int(len(high_group)),
            "n_low_gap": int(len(low_group)),
        }

    t_stat, t_p = stats.ttest_ind(high_group, low_group, equal_var=False)
    u_stat, u_p = stats.mannwhitneyu(
        high_group, low_group, alternative="two-sided"
    )
    denom = len(high_group) + len(low_group) - 2
    pooled_var = (
        (len(high_group) - 1) * high_group.var(ddof=1)
        + (len(low_group) - 1) * low_group.var(ddof=1)
    ) / denom
    pooled_sd = np.sqrt(pooled_var)
    cohens_d = (
        float((high_group.mean() - low_group.mean()) / pooled_sd)
        if pooled_sd > 0
        else np.nan
    )

    return {
        "status": "OK",
        "n_high_gap": int(len(high_group)),
        "n_low_gap": int(len(low_group)),
        "mean_high_gap": float(high_group.mean()),
        "mean_low_gap": float(low_group.mean()),
        "median_high_gap": float(high_group.median()),
        "median_low_gap": float(low_group.median()),
        "welch_t": float(t_stat),
        "welch_p_two_tailed": float(t_p),
        "cohens_d": cohens_d,
        "mann_whitney_u": float(u_stat),
        "mann_whitney_p_two_tailed": float(u_p),
    }


def test_h3_lfp_tier_and_part_time_tier(df: pd.DataFrame) -> dict[str, object]:
    """Test association between labour-force and part-time gap tiers."""
    cols = ["lfp_gap_tier", "part_time_gap_tier"]
    if not all(col in df.columns for col in cols):
        return {"status": "SKIPPED", "reason": f"Missing required columns: {cols}"}
    sub = df[cols].dropna()
    if len(sub) < 2:
        return {"status": "INSUFFICIENT_DATA", "n": int(len(sub))}

    table = pd.crosstab(sub["lfp_gap_tier"], sub["part_time_gap_tier"])
    if table.shape[0] < 2 or table.shape[1] < 2:
        return {
            "status": "INSUFFICIENT_DATA",
            "n": int(len(sub)),
            "contingency_table": table,
        }

    chi2, p_chi2, dof, expected = stats.chi2_contingency(table)
    n_obs = float(table.to_numpy().sum())
    min_dim = min(table.shape[0] - 1, table.shape[1] - 1)
    cramers_v = (
        float(np.sqrt(chi2 / (n_obs * min_dim)))
        if (n_obs * min_dim) > 0
        else np.nan
    )
    fisher_odds, fisher_p = (
        stats.fisher_exact(table.to_numpy()) if table.shape == (2, 2) else (np.nan, np.nan)
    )

    return {
        "status": "OK",
        "n": int(n_obs),
        "contingency_table": table,
        "min_expected_count": float(expected.min()),
        "chi2": float(chi2),
        "dof": int(dof),
        "chi2_p_value": float(p_chi2),
        "cramers_v": cramers_v,
        "fisher_odds_ratio": (
            float(fisher_odds) if not np.isnan(fisher_odds) else None
        ),
        "fisher_p_value": float(fisher_p) if not np.isnan(fisher_p) else None,
    }
