"""
Demographics Analysis Module

Deterministic analysis of age groups, sex distribution, and country distribution.
All calculations use Python/Pandas only.
"""

import pandas as pd
from typing import Dict, Any, List
from ..config import AGE_BINS, AGE_LABELS


def analyze_age_groups(case_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze age distribution using configurable buckets.

    Uses patient_patientonsetage (numeric age) as the starter guide
    specifies the coarse age-group field is mostly blank.

    Args:
        case_df: Case-level DataFrame.

    Returns:
        Age analysis results.
    """
    total_cases = len(case_df)
    age_col = "patient_patientonsetage"

    if age_col not in case_df.columns:
        return {
            "available": False,
            "note": "Age column not found in dataset",
            "groups": [],
        }

    # Convert to numeric, coercing errors
    ages = pd.to_numeric(case_df[age_col], errors="coerce")
    known_ages = int(ages.notna().sum())
    unknown_ages = int(ages.isna().sum())

    # Create age groups using configurable bins
    age_groups = pd.cut(ages, bins=AGE_BINS, labels=AGE_LABELS, right=True)

    groups = []
    for label in AGE_LABELS:
        count = int((age_groups == label).sum())
        groups.append({
            "group": label,
            "count": count,
            "percentage": round(count / total_cases * 100, 1) if total_cases > 0 else 0.0,
        })

    # Add unknown group
    groups.append({
        "group": "Unknown",
        "count": unknown_ages,
        "percentage": round(unknown_ages / total_cases * 100, 1) if total_cases > 0 else 0.0,
    })

    return {
        "available": True,
        "source_field": age_col,
        "known_ages": known_ages,
        "unknown_ages": unknown_ages,
        "min_age": float(ages.min()) if known_ages > 0 else None,
        "max_age": float(ages.max()) if known_ages > 0 else None,
        "mean_age": round(float(ages.mean()), 1) if known_ages > 0 else None,
        "median_age": round(float(ages.median()), 1) if known_ages > 0 else None,
        "groups": groups,
        "bins_used": list(zip(AGE_BINS[:-1], AGE_BINS[1:])),
    }


def analyze_sex(case_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze sex distribution at case level.

    Args:
        case_df: Case-level DataFrame.

    Returns:
        Sex analysis results.
    """
    total_cases = len(case_df)
    sex_col = "patient_patientsex"

    if sex_col not in case_df.columns:
        return {
            "available": False,
            "note": "Sex column not found in dataset",
            "distribution": [],
        }

    # Use normalized column if available
    norm_col = sex_col + "_normalized"
    if norm_col in case_df.columns:
        sex_series = case_df[norm_col]
    else:
        sex_series = case_df[sex_col].fillna("Unknown").str.strip().str.title()

    distribution = []
    for category in ["Female", "Male", "Unknown"]:
        count = int((sex_series == category).sum())
        distribution.append({
            "category": category,
            "count": count,
            "percentage": round(count / total_cases * 100, 1) if total_cases > 0 else 0.0,
        })

    return {
        "available": True,
        "source_field": sex_col,
        "distribution": distribution,
    }


def analyze_country(case_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze country distribution at case level.

    Uses occurcountry as the primary field (where the event occurred).
    This choice is documented as the challenge notes occurcountry and
    primarysource_reportercountry are usually the same but can differ.

    Args:
        case_df: Case-level DataFrame.

    Returns:
        Country analysis results.
    """
    total_cases = len(case_df)

    # Use occurcountry as primary, documented choice
    primary_col = "occurcountry"
    secondary_col = "primarysource_reportercountry"

    if primary_col not in case_df.columns:
        if secondary_col in case_df.columns:
            primary_col = secondary_col
        else:
            return {
                "available": False,
                "note": "No country column found in dataset",
                "distribution": [],
            }

    # Use normalized column if available
    norm_col = primary_col + "_normalized"
    if norm_col in case_df.columns:
        country_series = case_df[norm_col]
    else:
        country_series = case_df[primary_col].fillna("Unknown").str.strip().str.title()

    # Replace NaN-derived values
    country_series = country_series.fillna("Unknown")

    # Count and sort
    counts = country_series.value_counts()

    distribution = []
    for country, count in counts.items():
        distribution.append({
            "country": str(country),
            "count": int(count),
            "percentage": round(int(count) / total_cases * 100, 1) if total_cases > 0 else 0.0,
        })

    return {
        "available": True,
        "source_field": primary_col,
        "analysis_note": (
            f"Country analysis uses '{primary_col}' (occurrence country). "
            f"'{secondary_col}' is also available but not used as the primary "
            f"field to avoid silent merging."
        ),
        "total_countries": len(counts),
        "distribution": distribution,
    }


def analyze_reporter(case_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze reporter qualification distribution at case level.

    Args:
        case_df: Case-level DataFrame.

    Returns:
        Reporter analysis results.
    """
    total_cases = len(case_df)
    qual_col = "primarysource_qualification"

    if qual_col not in case_df.columns:
        return {
            "available": False,
            "note": "Reporter qualification column not found",
            "distribution": [],
        }

    qual_series = case_df[qual_col].fillna("Unknown").str.strip().str.title()
    counts = qual_series.value_counts()

    distribution = []
    for qual, count in counts.items():
        distribution.append({
            "qualification": str(qual),
            "count": int(count),
            "percentage": round(int(count) / total_cases * 100, 1) if total_cases > 0 else 0.0,
        })

    return {
        "available": True,
        "source_field": qual_col,
        "distribution": distribution,
    }
