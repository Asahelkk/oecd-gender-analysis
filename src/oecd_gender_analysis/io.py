from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

from .config import IndicatorSpec


def _resolve_column(
    df: pd.DataFrame, preferred: str | None, fallbacks: list[str]
) -> str | None:
    col_map = {column.lower().strip(): column for column in df.columns}
    for candidate in ([preferred] if preferred else []) + fallbacks:
        if candidate and candidate.lower().strip() in col_map:
            return col_map[candidate.lower().strip()]
    return None


def _read_csv_resilient(csv_path: Path, skiprows: int = 0) -> pd.DataFrame:
    """Read a CSV, falling back to quote-none for malformed quotes."""
    try:
        return pd.read_csv(
            csv_path,
            sep=None,
            engine="python",
            encoding="utf-8-sig",
            skiprows=skiprows,
        )
    except pd.errors.ParserError:
        return pd.read_csv(
            csv_path,
            sep=",",
            engine="python",
            encoding="utf-8-sig",
            quoting=csv.QUOTE_NONE,
            skiprows=skiprows,
        )


def load_dashboard_csv(
    csv_path: str | Path,
    spec: IndicatorSpec,
    include_countries: list[str] | None = None,
    exclude_countries: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load an OECD export as standardized long and cross-sectional tables."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    df = _read_csv_resilient(path, skiprows=spec.skiprows)
    df.columns = [str(column).strip().strip('"') for column in df.columns]

    country_col = _resolve_column(
        df,
        spec.country_col,
        ["Category", "REF_AREA", "Country", "COUNTRY", "Location", "LOCATION"],
    )
    year_col = _resolve_column(
        df, spec.year_col, ["TIME_PERIOD", "Year", "YEAR", "Time"]
    )

    if not country_col:
        raise ValueError(
            f"Could not resolve country column in {path}. Columns: {list(df.columns)}"
        )

    if spec.filters:
        for column, allowed in spec.filters.items():
            matched_col = _resolve_column(df, column, [])
            if matched_col:
                allowed_list = [allowed] if isinstance(allowed, str) else list(allowed)
                df = df[df[matched_col].isin(allowed_list)]

    df = df.copy()
    df[country_col] = (
        df[country_col]
        .astype("string")
        .str.strip()
        .str.strip('"')
        .replace("", pd.NA)
    )

    if spec.male_col and spec.female_col:
        male_col = _resolve_column(df, spec.male_col, ["Men", "Male"])
        female_col = _resolve_column(df, spec.female_col, ["Women", "Female"])
        if not male_col or not female_col:
            raise ValueError(
                f"Could not resolve male/female columns in {path}. Columns:"
                f" {list(df.columns)}"
            )

        male_vals = pd.to_numeric(
            df[male_col].astype(str).str.strip().str.strip('"'), errors="coerce"
        )
        female_vals = pd.to_numeric(
            df[female_col].astype(str).str.strip().str.strip('"'), errors="coerce"
        )
        obs_col = "_computed_gap"
        if spec.gap_mode == "female_minus_male":
            df[obs_col] = female_vals - male_vals
        else:
            df[obs_col] = male_vals - female_vals
    else:
        obs_col = _resolve_column(
            df,
            spec.obs_col,
            ["Median wage", "OBS_VALUE", "Value", "VALUE", "ObsValue"],
        )
        if not obs_col:
            raise ValueError(
                f"Could not resolve value column in {path}. Columns:"
                f" {list(df.columns)}"
            )
        df[obs_col] = pd.to_numeric(
            df[obs_col].astype(str).str.strip().str.strip('"'), errors="coerce"
        )

    df = df.dropna(subset=[country_col, obs_col])

    if include_countries:
        include_set = {country.strip() for country in include_countries}
        df = df[df[country_col].isin(include_set)]
    if exclude_countries:
        exclude_set = {country.strip() for country in exclude_countries}
        df = df[~df[country_col].isin(exclude_set)]

    year_out_col = f"{spec.out_prefix}_year"
    has_year = bool(spec.has_year_col and year_col is not None)

    if has_year and year_col is not None:
        df[year_col] = pd.to_numeric(df[year_col], errors="coerce")
        df = df.dropna(subset=[year_col])
        df[year_col] = df[year_col].astype(int)

        df_long = (
            df.sort_values([country_col, year_col])[
                [country_col, year_col, obs_col]
            ]
            .rename(
                columns={
                    country_col: "country",
                    year_col: "year",
                    obs_col: spec.value_col,
                }
            )
            .reset_index(drop=True)
        )
        source = (
            df_long[df_long["year"] == int(spec.target_year)]
            if spec.target_year is not None
            else df_long
        )
        df_cross = (
            source.groupby("country", as_index=False)
            .last()[["country", "year", spec.value_col]]
            .rename(columns={"year": year_out_col})
        )
    else:
        df_long = (
            df[[country_col, obs_col]]
            .rename(columns={country_col: "country", obs_col: spec.value_col})
            .assign(year=pd.NA)
            .reset_index(drop=True)
        )
        df_cross = (
            df[[country_col, obs_col]]
            .drop_duplicates(subset=[country_col], keep="last")
            .rename(columns={country_col: "country", obs_col: spec.value_col})
            .assign(**{year_out_col: pd.NA})
            .reset_index(drop=True)
        )

    return df_long, df_cross

def load_timespan_csv(
    csv_path: str | Path,
    indicator: str,
    skiprows: int = 2,
    gap_mode: str = "male_minus_female",
) -> pd.DataFrame:
    """Load an OECD *_timespan.csv file with either OECD or Women/Men columns."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Timespan CSV file not found: {path}")

    df = _read_csv_resilient(path, skiprows=skiprows)
    df.columns = [str(column).strip().strip('"') for column in df.columns]

    span_col = _resolve_column(
        df, None, ["Category", "timespan", "time_span", "period", "TIME_PERIOD"]
    )
    if not span_col:
        raise ValueError(
            f"Could not resolve timespan/Category column in {path}. Columns: {list(df.columns)}"
        )

    oecd_col = _resolve_column(df, None, ["OECD", "value", "mean", "OBS_VALUE"])
    male_col = _resolve_column(df, None, ["Men", "Male"])
    female_col = _resolve_column(df, None, ["Women", "Female"])

    spans = (
        df[span_col]
        .astype("string")
        .str.strip()
        .str.strip('"')
        .replace("", pd.NA)
    )

    if male_col and female_col:
        male_vals = pd.to_numeric(
            df[male_col].astype(str).str.strip().str.strip('"'), errors="coerce"
        )
        female_vals = pd.to_numeric(
            df[female_col].astype(str).str.strip().str.strip('"'), errors="coerce"
        )
        if gap_mode == "female_minus_male":
            values = female_vals - male_vals
        else:
            values = male_vals - female_vals
    elif oecd_col:
        values = pd.to_numeric(
            df[oecd_col].astype(str).str.strip().str.strip('"'), errors="coerce"
        )
    else:
        raise ValueError(
            f"Could not resolve OECD or Women/Men columns in {path}. Columns: {list(df.columns)}"
        )

    out = pd.DataFrame(
        {
            "indicator": indicator,
            "source_file": path.name,
            "value": values,
            "timespan_raw": spans,
        }
    ).dropna(subset=["value", "timespan_raw"])

    return out.reset_index(drop=True)

def merge_cross_sectional(cross_tables: list[pd.DataFrame]) -> pd.DataFrame:
    """Outer-merge indicator tables by country."""
    if not cross_tables:
        return pd.DataFrame(columns=["country"])

    merged = cross_tables[0].copy()
    for table in cross_tables[1:]:
        merged = merged.merge(table, on="country", how="outer")
    return merged.sort_values("country").reset_index(drop=True)
