"""
15-Day Alert Analysis Module

Deterministic analysis of expedited/alert cases using Python/Pandas.
Uses the fulfillexpeditecriteria field from the dataset.
"""

import pandas as pd
from typing import Dict, Any, List


def analyze_alerts(case_df: pd.DataFrame, full_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze 15-day alert cases.

    Args:
        case_df: Case-level DataFrame.
        full_df: Full DataFrame (reaction-level).

    Returns:
        Alert analysis results.
    """
    expedite_col = "fulfillexpeditecriteria"

    if expedite_col not in case_df.columns:
        return {
            "available": False,
            "note": "Expedite criteria column not found in dataset",
        }

    # Use normalized column if available
    norm_col = expedite_col + "_normalized"
    if norm_col in case_df.columns:
        expedite_series = case_df[norm_col]
    else:
        expedite_series = case_df[expedite_col].str.strip().str.lower()

    # Count alert cases
    total_cases = len(case_df)
    alert_mask = expedite_series == "yes"
    alert_cases = int(alert_mask.sum())
    non_alert_cases = int((~alert_mask).sum())

    # Alert case details
    alert_df = case_df[alert_mask]

    # Seriousness breakdown of alert cases
    alert_serious = int(
        alert_df["serious"].str.strip().str.lower().eq("serious").sum()
    )

    # Fatal alert cases
    alert_fatal = 0
    if "seriousnessdeath" in alert_df.columns:
        alert_fatal = int(
            alert_df["seriousnessdeath"].str.strip().str.lower().eq("yes").sum()
        )

    # Top reactions in alert cases (using full_df filtered to alert case IDs)
    alert_case_ids = alert_df["safetyreportid"].tolist()
    alert_reactions_df = full_df[full_df["safetyreportid"].isin(alert_case_ids)]

    rxn_col = "patient_reaction_reactionmeddrapt"
    top_alert_reactions = []
    if rxn_col in alert_reactions_df.columns:
        rxn_counts = alert_reactions_df[rxn_col].value_counts().head(15)
        for rxn, count in rxn_counts.items():
            top_alert_reactions.append({
                "reaction": str(rxn),
                "count": int(count),
            })

    # Outcome of alert cases
    outcome_col = "patient_reaction_reactionoutcome"
    alert_outcomes = []
    if outcome_col in alert_reactions_df.columns:
        outcomes_exploded = (
            alert_reactions_df[outcome_col]
            .dropna()
            .str.split(",")
            .explode()
            .str.strip()
            .str.lower()
        )
        outcome_counts = outcomes_exploded.value_counts()
        for outcome, count in outcome_counts.items():
            alert_outcomes.append({
                "outcome": str(outcome),
                "count": int(count),
            })

    # Date range of alert cases
    date_col = "report_date"
    alert_date_range = {}
    if date_col in alert_df.columns:
        dates = pd.to_datetime(alert_df[date_col], errors="coerce")
        if dates.notna().any():
            alert_date_range = {
                "earliest": str(dates.min().date()),
                "latest": str(dates.max().date()),
            }

    # Sample alert case listing (first 20 for the report)
    alert_case_listing = []
    for _, row in alert_df.head(20).iterrows():
        case_entry = {
            "case_id": str(row["safetyreportid"]),
            "serious": str(row.get("serious", "Unknown")),
        }
        if "seriousnessdeath" in row.index:
            case_entry["fatal"] = str(row["seriousnessdeath"]).strip().lower() == "yes"
        if date_col in row.index:
            case_entry["report_date"] = str(row[date_col])[:10] if pd.notna(row[date_col]) else "Unknown"
        if "occurcountry" in row.index:
            case_entry["country"] = str(row["occurcountry"]) if pd.notna(row["occurcountry"]) else "Unknown"
        alert_case_listing.append(case_entry)

    return {
        "available": True,
        "source_field": expedite_col,
        "alert_cases": alert_cases,
        "non_alert_cases": non_alert_cases,
        "alert_percentage": round(alert_cases / total_cases * 100, 1) if total_cases > 0 else 0.0,
        "alert_serious": alert_serious,
        "alert_fatal": alert_fatal,
        "top_alert_reactions": top_alert_reactions,
        "alert_outcomes": alert_outcomes,
        "alert_date_range": alert_date_range,
        "alert_case_sample": alert_case_listing,
        "expectedness_note": (
            "Expectedness was not evaluated in Version 0 because the required "
            "product label/CCDS was not supplied with the exercise dataset."
        ),
    }
