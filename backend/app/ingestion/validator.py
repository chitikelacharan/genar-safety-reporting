"""
Schema Validator Module

Validates dataset schema — checks required/optional columns, data types,
missing values, and produces a validation summary.
"""

import pandas as pd
from typing import Dict, Any, List
from ..config import REQUIRED_COLUMNS, OPTIONAL_COLUMNS


def validate_schema(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Validate the dataset schema against expected column definitions.

    Args:
        df: Raw DataFrame to validate.

    Returns:
        Validation result dict with status, found/missing columns, warnings.

    Raises:
        ValueError: If required columns are missing.
    """
    columns = set(df.columns)

    # Check required columns
    found_required = [c for c in REQUIRED_COLUMNS if c in columns]
    missing_required = [c for c in REQUIRED_COLUMNS if c not in columns]

    # Check optional columns
    found_optional = [c for c in OPTIONAL_COLUMNS if c in columns]
    missing_optional = [c for c in OPTIONAL_COLUMNS if c not in columns]

    # Extra columns not in our definitions
    known_columns = set(REQUIRED_COLUMNS + OPTIONAL_COLUMNS)
    extra_columns = [c for c in df.columns if c not in known_columns]

    # Missing value analysis
    missing_values = {}
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        if null_count > 0:
            missing_values[col] = {
                "null_count": null_count,
                "null_percentage": round(null_count / len(df) * 100, 2),
            }

    # Duplicate row check
    duplicate_rows = int(df.duplicated().sum())

    # Build validation result
    is_valid = len(missing_required) == 0

    warnings = []
    if missing_optional:
        warnings.append(
            f"{len(missing_optional)} optional columns not found: "
            f"{', '.join(missing_optional[:5])}"
            + (f" and {len(missing_optional) - 5} more" if len(missing_optional) > 5 else "")
        )
    if duplicate_rows > 0:
        warnings.append(f"{duplicate_rows} duplicate rows detected")
    if extra_columns:
        warnings.append(
            f"{len(extra_columns)} additional columns found: "
            f"{', '.join(extra_columns[:5])}"
        )

    errors = []
    if missing_required:
        errors.append(
            f"Missing required columns: {', '.join(missing_required)}"
        )

    result = {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "found_required": found_required,
        "missing_required": missing_required,
        "found_optional": found_optional,
        "missing_optional": missing_optional,
        "extra_columns": extra_columns,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "total_columns_found": len(df.columns),
    }

    if not is_valid:
        raise ValueError(
            f"Schema validation failed: {'; '.join(errors)}"
        )

    return result
