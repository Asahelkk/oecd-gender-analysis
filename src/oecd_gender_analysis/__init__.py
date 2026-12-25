"""Public API for the OECD gender analysis package."""

from .analysis import (
    classify_and_prepare_variables,
    run_descriptive_analysis,
    test_h1_education_and_wage_gap,
    test_h2_coding_gap_and_stem_share,
    test_h3_lfp_tier_and_part_time_tier,
)
from .config import AnalysisConfig, IndicatorSpec
from .io import load_dashboard_csv, merge_cross_sectional
from .pipeline import run_pipeline
from .reporting import format_report, generate_recommendations

__all__ = [
    "AnalysisConfig",
    "IndicatorSpec",
    "classify_and_prepare_variables",
    "format_report",
    "generate_recommendations",
    "load_dashboard_csv",
    "merge_cross_sectional",
    "run_descriptive_analysis",
    "run_pipeline",
    "test_h1_education_and_wage_gap",
    "test_h2_coding_gap_and_stem_share",
    "test_h3_lfp_tier_and_part_time_tier",
]