"""
Unit tests for GenAR Deterministic Analysis Modules
"""
import pytest
from pathlib import Path

from app.ingestion.loader import load_dataset
from app.ingestion.normalizer import normalize_dataset, get_case_level_df, get_reaction_level_df
from app.analysis.cases import analyze_cases
from app.analysis.demographics import analyze_age_groups, analyze_sex, analyze_country, analyze_reporter
from app.analysis.reactions import analyze_reactions
from app.analysis.outcomes import analyze_outcomes
from app.analysis.alerts import analyze_alerts
from app.analysis.trends import analyze_trends

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "Bisoprolol_icsr_sample_1068rows.xlsx"


@pytest.fixture(scope="module")
def prepared_data():
    df, _ = load_dataset(str(DATASET_PATH))
    norm_df, _ = normalize_dataset(df)
    case_df = get_case_level_df(norm_df)
    full_df = get_reaction_level_df(norm_df)
    return case_df, full_df


def test_cases_analysis(prepared_data):
    case_df, full_df = prepared_data
    cases = analyze_cases(case_df, full_df)
    
    assert cases["total_rows"] == 1068
    assert cases["unique_cases"] == 1024
    assert cases["serious_cases"] == 1023
    assert cases["non_serious_cases"] == 1
    assert cases["multi_reaction_cases"] == 41
    assert "Hospitalization" in cases["seriousness_criteria"]
    assert "Death" in cases["seriousness_criteria"]


def test_demographics_analysis(prepared_data):
    case_df, _ = prepared_data
    
    age = analyze_age_groups(case_df)
    assert age["available"] is True
    assert age["known_ages"] == 940
    assert age["unknown_ages"] == 84
    assert len(age["groups"]) == 7  # 6 buckets + Unknown
    
    sex = analyze_sex(case_df)
    assert sex["available"] is True
    categories = {d["category"]: d["count"] for d in sex["distribution"]}
    assert categories["Female"] == 503
    assert categories["Male"] == 493
    assert categories["Unknown"] == 28
    
    country = analyze_country(case_df)
    assert country["available"] is True
    assert country["total_countries"] > 0
    assert "occurcountry" in country["analysis_note"]


def test_reactions_analysis(prepared_data):
    case_df, full_df = prepared_data
    rxn = analyze_reactions(full_df, case_df)
    
    assert rxn["available"] is True
    assert rxn["total_reaction_rows"] == 1068
    assert rxn["unique_reactions"] == 882
    assert rxn["top_reactions"][0]["reaction"] == "Acute kidney injury"
    assert rxn["top_reactions"][0]["count"] == 22
    assert "SOC-level analysis was not performed" in rxn["soc_note"]


def test_outcomes_analysis(prepared_data):
    case_df, full_df = prepared_data
    outcomes = analyze_outcomes(full_df, case_df)
    
    assert outcomes["available"] is True
    assert len(outcomes["distribution"]) > 0
    assert outcomes["fatal_cases_by_seriousness_flag"] == 67


def test_alerts_analysis(prepared_data):
    case_df, full_df = prepared_data
    alerts = analyze_alerts(case_df, full_df)
    
    assert alerts["available"] is True
    assert alerts["alert_cases"] == 1023
    assert "Expectedness was not evaluated" in alerts["expectedness_note"]


def test_trends_analysis(prepared_data):
    case_df, full_df = prepared_data
    trends = analyze_trends(case_df, full_df)
    
    assert trends["available"] is True
    assert trends["reporting_period"]["start"] == "2024-12-27"
    assert trends["reporting_period"]["end"] == "2025-12-26"
    assert len(trends["monthly_cases"]) == 13
    assert "Trend observations are numerical patterns only" in trends["note"]
