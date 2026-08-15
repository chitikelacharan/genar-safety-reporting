"""
Data Normalizer Module

Normalizes raw dataset values: dates, categorical fields,
and identifies case-level vs reaction-level data.
"""

import pandas as pd
from typing import Dict, Any, Tuple


def normalize_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Normalize the raw dataset.

    Performs:
    - Date normalization (YYYYMMDD integers → datetime)
    - Categorical value standardization (lowercase)
    - Unique case and multi-reaction case identification

    Args:
        df: Validated DataFrame.

    Returns:
        Tuple of (normalized DataFrame, normalization summary).
    """
    df = df.copy()
    summary = {"normalizations": []}

    # --- Date normalization ---
    date_int_cols = ["receivedate", "receiptdate", "transmissiondate"]
    for col in date_int_cols:
        if col in df.columns:
            df[col + "_original"] = df[col]
            df[col] = pd.to_datetime(
                df[col].astype(str), format="%Y%m%d", errors="coerce"
            )
            valid = df[col].notna().sum()
            summary["normalizations"].append(
                f"Converted {col} from YYYYMMDD integer to datetime ({valid} valid)"
            )

    # If report_date exists and is already datetime, keep it
    if "report_date" in df.columns:
        df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")

    # --- Categorical normalization ---
    # Normalize the 'serious' column
    if "serious" in df.columns:
        df["serious_normalized"] = df["serious"].str.strip().str.lower()
        summary["normalizations"].append("Normalized 'serious' column to lowercase")

    # Normalize sex
    if "patient_patientsex" in df.columns:
        sex_map = {
            "male": "Male",
            "female": "Female",
        }
        df["patient_patientsex_normalized"] = (
            df["patient_patientsex"]
            .str.strip()
            .str.lower()
            .map(sex_map)
            .fillna("Unknown")
        )
        summary["normalizations"].append("Normalized patient sex values")

    # Normalize country
    for col in ["occurcountry", "primarysource_reportercountry"]:
        if col in df.columns:
            df[col + "_normalized"] = df[col].str.strip().str.title()
            summary["normalizations"].append(f"Normalized {col} to title case")

    # Normalize seriousness criteria columns
    seriousness_cols = [
        "seriousnessdeath", "seriousnesslifethreatening",
        "seriousnesshospitalization", "seriousnessdisabling",
        "seriousnesscongenitalanomali", "seriousnessother"
    ]
    for col in seriousness_cols:
        if col in df.columns:
            df[col + "_normalized"] = df[col].str.strip().str.lower()

    # Normalize fulfillexpeditecriteria
    if "fulfillexpeditecriteria" in df.columns:
        df["fulfillexpeditecriteria_normalized"] = (
            df["fulfillexpeditecriteria"].str.strip().str.lower()
        )

    # --- Case/Reaction identification ---
    case_counts = df.groupby("safetyreportid").size()
    unique_cases = df["safetyreportid"].nunique()
    multi_reaction_cases = int((case_counts > 1).sum())
    single_reaction_cases = int((case_counts == 1).sum())

    summary["case_structure"] = {
        "total_rows": len(df),
        "unique_cases": unique_cases,
        "single_reaction_cases": single_reaction_cases,
        "multi_reaction_cases": multi_reaction_cases,
        "max_reactions_per_case": int(case_counts.max()),
    }

    return df, summary


def get_case_level_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Get case-level DataFrame (one row per unique safetyreportid).
    Uses the first row for each case to preserve case-level attributes.
    """
    return df.drop_duplicates(subset="safetyreportid", keep="first").copy()


def get_reaction_level_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Get reaction-level DataFrame (all rows, one per reaction).
    This is effectively the full dataset since each row represents a reaction.
    """
    return df.copy()
