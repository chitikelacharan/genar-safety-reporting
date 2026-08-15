"""
Unit tests for GenAR Data Ingestion Layer
"""
import pytest
from pathlib import Path
import pandas as pd

from app.ingestion.loader import load_dataset
from app.ingestion.validator import validate_schema
from app.ingestion.normalizer import normalize_dataset, get_case_level_df, get_reaction_level_df

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "Bisoprolol_icsr_sample_1068rows.xlsx"


def test_load_dataset_success():
    df, metadata = load_dataset(str(DATASET_PATH))
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1068
    assert metadata["total_rows"] == 1068
    assert metadata["total_columns"] == 67
    assert len(metadata["dataset_hash"]) > 0


def test_load_dataset_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_dataset("non_existent_file.xlsx")


def test_validate_schema_valid():
    df, _ = load_dataset(str(DATASET_PATH))
    res = validate_schema(df)
    assert res["is_valid"] is True
    assert len(res["missing_required"]) == 0
    assert "safetyreportid" in res["found_required"]
    assert "serious" in res["found_required"]
    assert "receivedate" in res["found_required"]
    assert "patient_reaction_reactionmeddrapt" in res["found_required"]


def test_validate_schema_missing_required():
    df = pd.DataFrame({"some_col": [1, 2, 3]})
    with pytest.raises(ValueError):
        validate_schema(df)


def test_normalize_dataset_and_case_deduplication():
    df, _ = load_dataset(str(DATASET_PATH))
    norm_df, summary = normalize_dataset(df)
    
    assert summary["case_structure"]["total_rows"] == 1068
    assert summary["case_structure"]["unique_cases"] == 1024
    assert summary["case_structure"]["multi_reaction_cases"] == 41
    assert summary["case_structure"]["single_reaction_cases"] == 983
    
    case_df = get_case_level_df(norm_df)
    assert len(case_df) == 1024
    
    reaction_df = get_reaction_level_df(norm_df)
    assert len(reaction_df) == 1068
