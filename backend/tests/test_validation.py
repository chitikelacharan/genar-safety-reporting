"""
Unit tests for GenAR Validation Layer (Numerical, Claims, Report Validator, Evaluation)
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
from app.evidence.models import GeneratedSection, ClaimReference
from app.validation.numerical import validate_numbers, validate_percentages
from app.validation.claims import validate_claims, detect_unsupported_statements
from app.validation.report_validator import validate_report, run_evaluation

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "Bisoprolol_icsr_sample_1068rows.xlsx"


@pytest.fixture(scope="module")
def prepared_environment():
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

    store = build_evidence_store(analysis_results, meta)
    return analysis_results, store


def test_validate_numbers_matching(prepared_environment):
    _, store = prepared_environment
    sample_text = "During the reporting period, 1,024 cases were evaluated. 1,023 cases were classified as serious."
    result = validate_numbers(sample_text, store)
    
    assert result["status"] == "PASS"
    assert result["matched"] >= 2


def test_validate_percentages(prepared_environment):
    _, store = prepared_environment
    sample_text = "Serious cases represented 99.9% of all unique safety reports, while non-serious cases accounted for 0.1%."
    result = validate_percentages(sample_text, store)
    
    assert result["total_percentages_found"] >= 2
    assert result["validated"] >= 1


def test_validate_claims_valid(prepared_environment):
    _, store = prepared_environment
    section = GeneratedSection(
        section_id="test_sec",
        section_name="Test Section",
        content="There are 1,024 cases in total.",
        claims=[ClaimReference(text="1,024 cases in total", evidence_ids=["E002"])],
    )
    result = validate_claims(section, store)
    assert result["status"] == "PASS"
    assert result["claims_with_evidence"] == 1
    assert len(result["invalid_evidence_refs"]) == 0


def test_detect_unsupported_statements():
    unsupported_text = "The product is proven safe and there are no safety concerns identified."
    findings = detect_unsupported_statements(unsupported_text)
    assert len(findings) > 0
    patterns = [f["pattern"] for f in findings]
    assert any("safe" in p or "proven" in p or "no safety concerns" in p for p in patterns)


def test_evaluation_framework_pass(prepared_environment):
    analysis_results, _ = prepared_environment
    eval_res = run_evaluation(analysis_results)
    
    assert eval_res["overall_status"] == "PASS"
    assert eval_res["passed"] == eval_res["total_checks"]
    assert eval_res["failed"] == 0
