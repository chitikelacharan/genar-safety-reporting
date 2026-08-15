"""
Data Loader Module

Handles loading of CSV and XLSX safety data files.
Returns raw DataFrame with loading metadata.
"""

import pandas as pd
from pathlib import Path
from typing import Tuple, Dict, Any
import hashlib


def load_dataset(file_path: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Load a safety dataset from CSV or XLSX file.

    Args:
        file_path: Path to the dataset file.

    Returns:
        Tuple of (DataFrame, metadata dict).

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file format is not supported.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    suffix = path.suffix.lower()

    if suffix == ".csv":
        df = pd.read_csv(file_path)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    else:
        raise ValueError(
            f"Unsupported file format: {suffix}. "
            f"Supported formats: .csv, .xlsx, .xls"
        )

    # Calculate dataset hash for versioning
    with open(file_path, "rb") as f:
        dataset_hash = hashlib.sha256(f.read()).hexdigest()[:16]

    metadata = {
        "file_path": str(path.absolute()),
        "file_name": path.name,
        "file_format": suffix,
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "columns": list(df.columns),
        "dataset_hash": dataset_hash,
    }

    return df, metadata
