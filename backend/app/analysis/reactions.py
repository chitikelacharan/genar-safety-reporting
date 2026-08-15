"""
Reaction Analysis Module

Deterministic analysis of adverse reactions using Python/Pandas.
Operates at the REACTION level (not case level) since one case may
have multiple reactions.

IMPORTANT: SOC-level analysis is NOT performed because the supplied
dataset does not contain a System Organ Class field.
"""

import pandas as pd
from typing import Dict, Any, List


def analyze_reactions(
    full_df: pd.DataFrame,
    case_df: pd.DataFrame,
    top_n: int = 25
) -> Dict[str, Any]:
    """
    Analyze reaction distribution at the reaction level.

    Args:
        full_df: Full DataFrame (reaction-level).
        case_df: Case-level DataFrame.
        top_n: Number of top reactions to include.

    Returns:
        Reaction analysis results.
    """
    rxn_col = "patient_reaction_reactionmeddrapt"

    if rxn_col not in full_df.columns:
        return {
            "available": False,
            "note": "Reaction column not found in dataset",
        }

    # Total reaction records
    total_reaction_rows = int(full_df[rxn_col].notna().sum())
    unique_reactions = int(full_df[rxn_col].nunique())

    # Top reactions overall (reaction-level counts)
    reaction_counts = full_df[rxn_col].value_counts()
    top_reactions = []
    for rxn, count in reaction_counts.head(top_n).items():
        top_reactions.append({
            "reaction": str(rxn),
            "count": int(count),
            "percentage": round(int(count) / total_reaction_rows * 100, 1)
            if total_reaction_rows > 0 else 0.0,
            "level": "reaction",
        })

    # Top SERIOUS reactions (filter to serious cases first)
    serious_df = full_df[full_df["serious"].str.strip().str.lower() == "serious"]
    serious_rxn_counts = serious_df[rxn_col].value_counts()
    top_serious_reactions = []
    for rxn, count in serious_rxn_counts.head(top_n).items():
        top_serious_reactions.append({
            "reaction": str(rxn),
            "count": int(count),
            "percentage": round(int(count) / len(serious_df) * 100, 1)
            if len(serious_df) > 0 else 0.0,
            "level": "reaction",
        })

    return {
        "available": True,
        "source_field": rxn_col,
        "total_reaction_rows": total_reaction_rows,
        "unique_reactions": unique_reactions,
        "note_reaction_vs_case": (
            "Reaction counts represent individual reaction records, not unique cases. "
            "One case may report multiple reactions."
        ),
        "soc_note": (
            "SOC-level analysis was not performed because the supplied dataset "
            "does not contain a System Organ Class field."
        ),
        "top_reactions": top_reactions,
        "top_serious_reactions": top_serious_reactions,
    }


def analyze_reactions_by_demographics(
    full_df: pd.DataFrame,
    case_df: pd.DataFrame,
    top_n: int = 10,
) -> Dict[str, Any]:
    """
    Analyze reaction distribution by demographics (age group, sex).

    Args:
        full_df: Full DataFrame.
        case_df: Case-level DataFrame.
        top_n: Number of top reactions per demographic group.

    Returns:
        Reactions by demographics.
    """
    rxn_col = "patient_reaction_reactionmeddrapt"
    results = {}

    # Reactions by sex
    if "patient_patientsex_normalized" in full_df.columns:
        by_sex = {}
        for sex in ["Male", "Female", "Unknown"]:
            sex_df = full_df[full_df["patient_patientsex_normalized"] == sex]
            if len(sex_df) > 0:
                top = sex_df[rxn_col].value_counts().head(top_n)
                by_sex[sex] = [
                    {"reaction": str(r), "count": int(c)}
                    for r, c in top.items()
                ]
        results["by_sex"] = by_sex

    return results
