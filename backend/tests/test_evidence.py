"""
Unit tests for GenAR Evidence Store and Traceability
"""
import pytest
from pathlib import Path

from app.ingestion.loader import load_dataset
from app.ingestion.normalizer import normalize_dataset, get_case_level_df, get_reaction_level_df
from app.analysis.cases import analyze_cases
from app.analysis.demographics import analyze_age_groups, analyze_sex, analyze_country, analyze_reporter
from app.analysis.reactions import analyze_reactions, analyze_reactions_by_demographics
from app.analysis.outcomes import analyze_outcomes
from app.analysis.alerts import analyze_alerts
from app.analysis.trends import analyze_trends
from app.evidence.store import build_evidence_store
from app.evidence.traceability import trace_evidence, get_evidence_summary

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "Bisoprolol_icsr_sample_1068rows.xlsx"


@pytest.fixture(scope="module")
def evidence_store():
    df, meta = load_dataset(str(DATASET_PATH))
    norm_df, _ = normalize_dataset(df)
    case_df = get_case_level_df(norm_df)
    full_df = get_reaction_level_df(norm_df)

    analysis_results = {
        "cases": analyze_cases(case_df, full_df),
        "demographics": {
            "age_groups": analyze_age_groups(case_df),
            "sex": analyze_sex(case_df),
            "country": analyze_country(case_df),
            "reporter": analyze_reporter(case_df),
        },
        "reactions": analyze_reactions(full_df, case_df),
        "reactions_by_demographics": analyze_reactions_by_demographics(full_df, case_df),
        "outcomes": analyze_outcomes(full_df, case_df),
        "alerts": analyze_alerts(case_df, full_df),
        "trends": analyze_trends(case_df, full_df),
    }

    return build_evidence_store(analysis_results, meta)


def test_evidence_store_creation(evidence_store):
    assert evidence_store is not None
    assert len(evidence_store.evidence_items) > 0
    assert evidence_store.analysis_version == "1.0"
    assert evidence_store.report_metadata["product"] == "Bisoprolol"
    assert evidence_store.report_metadata["unique_cases"] == 1024


def test_evidence_id_format(evidence_store):
    for item in evidence_store.evidence_items:
        assert item.evidence_id.startswith("E")
        assert len(item.evidence_id) >= 4  # e.g., E001


def test_case_evidence_traceability(evidence_store):
    # E002 should be total_unique_cases = 1024
    item = trace_evidence(evidence_store, "E002")
    assert item is not None
    assert item["metric"] == "total_unique_cases"
    assert item["value"] == 1024
    assert item["level"] == "case"
    assert item["source_field"] == "safetyreportid"


def test_evidence_summary(evidence_store):
    summary = get_evidence_summary(evidence_store)
    assert "total_evidence_items" in summary
    assert summary["total_evidence_items"] == len(evidence_store.evidence_items)
    assert "report_metadata" in summary
    assert "metrics" in summary
    assert summary["metrics"]["total_unique_cases"] == 1024
