"""
Case Analysis Module

Deterministic case-level analysis using Python/Pandas.
Calculates total cases, seriousness breakdown, and case structure.
"""

import pandas as pd
from typing import Dict, Any, List
from ..config import SERIOUSNESS_CRITERIA


def analyze_cases(case_df: pd.DataFrame, full_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Perform case-level analysis.

    All calculations are deterministic — no LLM involvement.

    Args:
        case_df: Case-level DataFrame (one row per unique safetyreportid).
        full_df: Full DataFrame (all rows including multi-reaction rows).

    Returns:
        Dict with case analysis results.
    """
    total_rows = len(full_df)
    unique_cases = len(case_df)

    # Seriousness analysis (case-level)
    serious_mask = case_df["serious"].str.strip().str.lower() == "serious"
    serious_cases = int(serious_mask.sum())
    non_serious_cases = int((~serious_mask).sum())
    serious_percentage = round(serious_cases / unique_cases * 100, 1) if unique_cases > 0 else 0.0
    non_serious_percentage = round(non_serious_cases / unique_cases * 100, 1) if unique_cases > 0 else 0.0

    # Multi-reaction case analysis
    reaction_counts = full_df.groupby("safetyreportid").size()
    multi_reaction_cases = int((reaction_counts > 1).sum())
    single_reaction_cases = int((reaction_counts == 1).sum())

    # Seriousness criteria breakdown (case-level, NOT mutually exclusive)
    seriousness_criteria = {}
    for col, label in SERIOUSNESS_CRITERIA.items():
        if col in case_df.columns:
            col_normalized = col + "_normalized" if col + "_normalized" in case_df.columns else col
            yes_count = int(
                case_df[col_normalized].str.strip().str.lower().eq("yes").sum()
            )
            seriousness_criteria[label] = {
                "count": yes_count,
                "percentage": round(yes_count / unique_cases * 100, 1) if unique_cases > 0 else 0.0,
                "source_field": col,
            }

    return {
        "total_rows": total_rows,
        "unique_cases": unique_cases,
        "serious_cases": serious_cases,
        "non_serious_cases": non_serious_cases,
        "serious_percentage": serious_percentage,
        "non_serious_percentage": non_serious_percentage,
        "multi_reaction_cases": multi_reaction_cases,
        "single_reaction_cases": single_reaction_cases,
        "max_reactions_per_case": int(reaction_counts.max()) if len(reaction_counts) > 0 else 0,
        "seriousness_criteria": seriousness_criteria,
    }
