"""
Outcome Analysis Module

Deterministic analysis of reaction outcomes using Python/Pandas.
Handles comma-separated outcome values for multi-reaction cases.
"""

import pandas as pd
from typing import Dict, Any
from ..config import OUTCOME_CATEGORIES


def analyze_outcomes(full_df: pd.DataFrame, case_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze reaction outcome distribution.

    Outcomes are stored as comma-separated values per row (for multi-reaction
    cases). This module explodes them into individual outcome records.

    Args:
        full_df: Full DataFrame (reaction-level).
        case_df: Case-level DataFrame.

    Returns:
        Outcome analysis results.
    """
    outcome_col = "patient_reaction_reactionoutcome"

    if outcome_col not in full_df.columns:
        return {
            "available": False,
            "note": "Outcome column not found in dataset",
        }

    # Explode comma-separated outcomes into individual records
    outcomes_exploded = (
        full_df[outcome_col]
        .dropna()
        .str.split(",")
        .explode()
        .str.strip()
        .str.lower()
    )

    total_outcome_records = len(outcomes_exploded)

    # Normalize outcome categories
    def normalize_outcome(val):
        for key, label in OUTCOME_CATEGORIES.items():
            if val == key:
                return label
        return val.title() if val else "Unknown"

    outcomes_normalized = outcomes_exploded.map(normalize_outcome)
    outcome_counts = outcomes_normalized.value_counts()

    distribution = []
    for outcome, count in outcome_counts.items():
        distribution.append({
            "outcome": str(outcome),
            "count": int(count),
            "percentage": round(int(count) / total_outcome_records * 100, 1)
            if total_outcome_records > 0 else 0.0,
            "level": "reaction_outcome",
        })

    # Fatal outcome analysis (case-level)
    fatal_cases = 0
    if "seriousnessdeath" in case_df.columns:
        fatal_cases = int(
            case_df["seriousnessdeath"].str.strip().str.lower().eq("yes").sum()
        )

    # Serious case outcome breakdown
    serious_cases = full_df[full_df["serious"].str.strip().str.lower() == "serious"]
    serious_outcomes_exploded = (
        serious_cases[outcome_col]
        .dropna()
        .str.split(",")
        .explode()
        .str.strip()
        .str.lower()
        .map(normalize_outcome)
    )
    serious_outcome_counts = serious_outcomes_exploded.value_counts()

    serious_distribution = []
    for outcome, count in serious_outcome_counts.items():
        serious_distribution.append({
            "outcome": str(outcome),
            "count": int(count),
        })

    return {
        "available": True,
        "source_field": outcome_col,
        "total_outcome_records": total_outcome_records,
        "distribution": distribution,
        "fatal_cases_by_seriousness_flag": fatal_cases,
        "serious_case_outcomes": serious_distribution,
        "note": (
            "Outcome counts represent individual reaction-outcome records. "
            "One case may have multiple reactions, each with its own outcome."
        ),
    }
