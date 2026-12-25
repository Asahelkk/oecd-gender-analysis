from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_NON_COUNTRIES: list[str] = [
    "OECD",
    "OECDE",
    "EU27_2020",
    "EU27",
    "EA19",
    "EA20",
    "G7",
    "G20",
    "WORLD",
]


@dataclass(frozen=True)
class IndicatorSpec:
    """Configuration for a single OECD CSV export."""

    name: str
    filename: str
    value_col: str
    out_prefix: str
    has_year_col: bool = False
    target_year: int | None = None
    country_col: str = "REF_AREA"
    year_col: str | None = "TIME_PERIOD"
    obs_col: str = "OBS_VALUE"
    male_col: str | None = None
    female_col: str | None = None
    gap_mode: str | None = None
    skiprows: int = 0
    filters: dict[str, str | list[str]] = field(default_factory=dict)


@dataclass
class AnalysisConfig:
    """Pipeline configuration for OECD Gender Equality CSV exports."""

    raw_dir: Path = Path("data/raw")
    processed_dir: Path = Path("data/processed")
    alpha: float = 0.05
    include_countries: list[str] | None = None
    exclude_countries: list[str] = field(
        default_factory=lambda: list(DEFAULT_NON_COUNTRIES)
    )
    indicators: dict[str, IndicatorSpec] = field(default_factory=dict)

    @classmethod
    def default_config(cls) -> "AnalysisConfig":
        """Create the default configuration for the bundled OECD exports."""
        specs = {
            "wage_gap": IndicatorSpec(
                name="gender_wage_gap_ft",
                filename="gender_wage_gap.csv",
                value_col="gender_wage_gap_ft",
                out_prefix="wage",
                country_col="Country",
                obs_col="Median wage",
                skiprows=2,
            ),
            "tertiary_gap": IndicatorSpec(
                name="tertiary_attainment_gap_25_34",
                filename="tertiary_attainment_gap_25_34.csv",
                value_col="tertiary_attainment_gap_25_34",
                out_prefix="edu",
                country_col="Country",
                male_col="Men",
                female_col="Women",
                skiprows=2,
            ),
            "coding_gap": IndicatorSpec(
                name="youth_coding_gap_16_24",
                filename="youth_coding_gap_16_24.csv",
                value_col="youth_coding_gap_16_24",
                out_prefix="coding",
                country_col="Country",
                male_col="Men",
                female_col="Women",
                skiprows=2,
            ),
            "stem_share": IndicatorSpec(
                name="women_stem_share_pct",
                filename="women_stem_graduates_pct.csv",
                value_col="women_stem_share_pct",
                out_prefix="stem",
                country_col="Country",
                obs_col="Tertiary education",
                skiprows=2,
            ),
            "lfp_gap": IndicatorSpec(
                name="lfp_gap_15_74",
                filename="lfp_gap_15_74.csv",
                value_col="lfp_gap_15_74",
                out_prefix="lfp",
                country_col="Country",
                male_col="Men",
                female_col="Women",
                skiprows=2,
            ),
            "part_time_gap": IndicatorSpec(
                name="part_time_gap_15_64",
                filename="part_time_gap_15_64.csv",
                value_col="part_time_gap_15_64",
                out_prefix="part_time",
                country_col="Country",
                male_col="Men",
                female_col="Women",
                skiprows=2,
            ),
        }
        return cls(indicators=specs)
