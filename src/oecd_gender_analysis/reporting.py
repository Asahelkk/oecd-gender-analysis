from __future__ import annotations

import pandas as pd


def generate_recommendations(
    h1: dict[str, object],
    h2: dict[str, object],
    h3: dict[str, object],
    alpha: float = 0.05,
) -> list[str]:
    """Generate policy recommendations from completed hypothesis tests."""
    recommendations: list[str] = []

    if h1.get("status") == "OK":
        p1 = float(h1["pearson_p_two_tailed"])
        r1 = float(h1["pearson_r"])
        if p1 < alpha and r1 < 0:
            recommendations.append(
                "H1 supported: Higher female tertiary attainment advantage aligns "
                "with a narrower wage gap; pair education access with pay "
                "transparency and equal-pay enforcement."
            )
        else:
            recommendations.append(
                f"H1 not supported at alpha={alpha:.2f}: Education gap alone "
                "does not show a significant linear link to the wage gap; "
                "evaluate occupational sorting and part-time work effects."
            )

    if h2.get("status") == "OK":
        p2 = float(h2["welch_p_two_tailed"])
        diff2 = float(h2["mean_high_gap"]) - float(h2["mean_low_gap"])
        if p2 < alpha and diff2 < 0:
            recommendations.append(
                "H2 supported: Wider youth coding gap aligns with lower female "
                "STEM graduate share; strengthen early digital/computing access "
                "and inclusive STEM pathways."
            )
        else:
            recommendations.append(
                f"H2 not supported at alpha={alpha:.2f}: Youth coding gap tiers "
                "do not show a significant difference in female STEM graduate "
                "share in this sample."
            )

    if h3.get("status") == "OK":
        p3 = float(h3["chi2_p_value"])
        if p3 < alpha:
            recommendations.append(
                "H3 supported: LFP gap tier and part-time gap tier are associated; "
                "expand affordable care services, balanced parental leave, and "
                "quality flexible work arrangements."
            )
        else:
            recommendations.append(
                f"H3 not supported at alpha={alpha:.2f}: LFP gap tiers and "
                "part-time gap tiers appear independent in this cross-section."
            )

    return recommendations


def format_report(
    desc_df: pd.DataFrame,
    h1: dict[str, object],
    h2: dict[str, object],
    h3: dict[str, object],
    alpha: float = 0.05,
) -> str:
    """Format descriptive statistics, tests, and recommendations as text."""
    h3_summary = {
        key: value for key, value in h3.items() if key != "contingency_table"
    }
    lines = [
        "=== OECD GENDER EQUALITY ANALYSIS REPORT ===",
        "",
        "1. DESCRIPTIVE STATISTICS",
        desc_df.to_string(index=False) if not desc_df.empty else "No rows.",
        "",
        "2. HYPOTHESIS TESTS",
        f"H1: {h1}",
        f"H2: {h2}",
        f"H3: {h3_summary}",
    ]
    if isinstance(h3.get("contingency_table"), pd.DataFrame):
        lines.append("H3 Contingency Table:")
        lines.append(h3["contingency_table"].to_string())

    lines.extend(["", "3. RECOMMENDATIONS"])
    for index, recommendation in enumerate(
        generate_recommendations(h1, h2, h3, alpha=alpha), start=1
    ):
        lines.append(f"  {index}. {recommendation}")

    return "\n".join(lines)
