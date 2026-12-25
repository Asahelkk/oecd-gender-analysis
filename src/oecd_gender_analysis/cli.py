from __future__ import annotations

import argparse
from pathlib import Path

from .config import AnalysisConfig
from .pipeline import run_pipeline


def main() -> None:
    """Parse command-line arguments and run the analysis pipeline."""
    parser = argparse.ArgumentParser(
        description="OECD Gender Equality CSV analysis pipeline."
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--processed-dir", type=Path, default=Path("data/processed")
    )
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument(
        "--with-timespan",
        action="store_true",
        help="Also summarize and forecast *_timespan.csv OECD means into processed/timeseries/.",
    )
    parser.add_argument("--forecast-horizon", type=int, default=3)
    args = parser.parse_args()

    config = AnalysisConfig.default_config()
    config.raw_dir = args.raw_dir
    config.processed_dir = args.processed_dir
    config.alpha = args.alpha

    _, _, report = run_pipeline(
                            config, 
                            with_timespan=args.with_timespan,
                            forecast_horizon=args.forecast_horizon
                            )
    print(report)
