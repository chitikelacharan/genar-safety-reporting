"""
Trend Analysis Module

Deterministic time-based analysis using Python/Pandas.
Automatically determines reporting period from the data.

IMPORTANT: Trends are numerical observations, NOT safety signals.
The system presents data patterns without making causal claims.
"""

import pandas as pd
from typing import Dict, Any, List


def analyze_trends(case_df: pd.DataFrame, full_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze temporal trends in the safety data.

    Automatically determines the reporting period from the dataset's
    date fields — never manually entered.

    Args:
        case_df: Case-level DataFrame.
        full_df: Full DataFrame (reaction-level).

    Returns:
        Trend analysis results.
    """
    # Determine reporting period from data
    date_col = "report_date"
    if date_col not in case_df.columns:
        # Fallback to receivedate
        date_col = "receivedate"

    if date_col not in case_df.columns:
        return {
            "available": False,
            "note": "No suitable date column found for trend analysis",
        }

    dates = pd.to_datetime(case_df[date_col], errors="coerce")
    valid_dates = dates.dropna()

    if len(valid_dates) == 0:
        return {
            "available": False,
            "note": "No valid dates found in the dataset",
        }

    reporting_period = {
        "start": str(valid_dates.min().date()),
        "end": str(valid_dates.max().date()),
        "source_field": date_col,
        "determined_from": "data (automatically calculated)",
    }

    # Monthly case volume
    case_df_copy = case_df.copy()
    case_df_copy["_date"] = dates
    case_df_copy["_month"] = case_df_copy["_date"].dt.to_period("M")

    monthly_cases = case_df_copy.groupby("_month").agg(
        total=("safetyreportid", "count"),
        serious=("serious", lambda x: int((x.str.strip().str.lower() == "serious").sum())),
        non_serious=("serious", lambda x: int((x.str.strip().str.lower() != "serious").sum())),
    ).reset_index()

    monthly_data = []
    for _, row in monthly_cases.iterrows():
        monthly_data.append({
            "month": str(row["_month"]),
            "total": int(row["total"]),
            "serious": int(row["serious"]),
            "non_serious": int(row["non_serious"]),
        })

    # Monthly reaction counts
    full_df_copy = full_df.copy()
    full_df_copy["_date"] = pd.to_datetime(full_df_copy[date_col], errors="coerce")
    full_df_copy["_month"] = full_df_copy["_date"].dt.to_period("M")

    rxn_col = "patient_reaction_reactionmeddrapt"
    monthly_reactions = []
    if rxn_col in full_df_copy.columns:
        monthly_rxn = full_df_copy.groupby("_month")[rxn_col].count().reset_index()
        for _, row in monthly_rxn.iterrows():
            monthly_reactions.append({
                "month": str(row["_month"]),
                "reaction_count": int(row[rxn_col]),
            })

    # Top reactions per month (top 5 each month)
    top_reactions_by_month = {}
    if rxn_col in full_df_copy.columns:
        for month, group in full_df_copy.groupby("_month"):
            top = group[rxn_col].value_counts().head(5)
            top_reactions_by_month[str(month)] = [
                {"reaction": str(r), "count": int(c)} for r, c in top.items()
            ]

    # Country distribution changes over time
    country_col = "occurcountry"
    country_trends = {}
    if country_col in case_df_copy.columns:
        for month, group in case_df_copy.groupby("_month"):
            country_counts = group[country_col].value_counts().head(5)
            country_trends[str(month)] = [
                {"country": str(c), "count": int(n)} for c, n in country_counts.items()
            ]

    # Numerical observations (not safety signal claims)
    observations = _generate_trend_observations(monthly_data)

    return {
        "available": True,
        "reporting_period": reporting_period,
        "monthly_cases": monthly_data,
        "monthly_reactions": monthly_reactions,
        "top_reactions_by_month": top_reactions_by_month,
        "country_trends": country_trends,
        "observations": observations,
        "note": (
            "Trend observations are numerical patterns only. "
            "They do NOT represent confirmed safety signals. "
            "A trend in reporting volume may reflect changes in "
            "reporting behavior, not necessarily changes in risk."
        ),
    }


def _generate_trend_observations(monthly_data: List[Dict]) -> List[str]:
    """
    Generate factual numerical observations about trends.
    These are descriptive statements, not causal claims.
    """
    if len(monthly_data) < 2:
        return []

    observations = []

    # Find peak and trough months
    if monthly_data:
        peak = max(monthly_data, key=lambda x: x["total"])
        trough = min(monthly_data, key=lambda x: x["total"])

        observations.append(
            f"The highest monthly case volume was {peak['total']} cases "
            f"in {peak['month']}."
        )
        observations.append(
            f"The lowest monthly case volume was {trough['total']} cases "
            f"in {trough['month']}."
        )

    # Calculate average
    avg_cases = sum(m["total"] for m in monthly_data) / len(monthly_data)
    observations.append(
        f"The average monthly case volume was {avg_cases:.1f} cases."
    )

    # Compare first half vs second half
    mid = len(monthly_data) // 2
    first_half_avg = sum(m["total"] for m in monthly_data[:mid]) / mid if mid > 0 else 0
    second_half_avg = sum(m["total"] for m in monthly_data[mid:]) / (len(monthly_data) - mid) if (len(monthly_data) - mid) > 0 else 0

    if first_half_avg > 0:
        change_pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100
        direction = "increased" if change_pct > 0 else "decreased"
        observations.append(
            f"Average monthly cases {direction} by {abs(change_pct):.1f}% "
            f"from the first half ({first_half_avg:.1f}) to the second half "
            f"({second_half_avg:.1f}) of the reporting period."
        )

    return observations
