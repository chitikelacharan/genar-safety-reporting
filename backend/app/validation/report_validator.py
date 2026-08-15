"""
Report Validator Module

Orchestrates full report validation across all sections.
Runs numerical validation, claim validation, and produces
a comprehensive validation report.
"""

from typing import Dict, Any, List
from ..evidence.models import EvidenceStore, GeneratedSection
from .numerical import validate_numbers, validate_percentages
from .claims import validate_claims, detect_unsupported_statements


def validate_report(
    sections: List[GeneratedSection],
    evidence_store: EvidenceStore,
) -> Dict[str, Any]:
    """
    Validate an entire generated report.

    Runs all validation checks across all sections:
    - Numerical validation
    - Percentage validation
    - Claim validation
    - Unsupported wording detection

    Args:
        sections: List of generated sections.
        evidence_store: The evidence store.

    Returns:
        Comprehensive validation report.
    """
    section_results = []
    overall_status = "PASS"

    for section in sections:
        # Run all validators
        num_result = validate_numbers(section.content, evidence_store)
        pct_result = validate_percentages(section.content, evidence_store)
        claim_result = validate_claims(section, evidence_store)
        unsupported = detect_unsupported_statements(section.content)

        # Determine section status
        section_status = "PASS"
        if num_result["status"] == "FAIL" or claim_result["status"] == "FAIL":
            section_status = "FAIL"
            overall_status = "FAIL"
        elif unsupported or claim_result["status"] == "WARNING":
            section_status = "WARNING"
            if overall_status == "PASS":
                overall_status = "WARNING"

        # Update section validation status
        section.validation_status = section_status

        section_results.append({
            "section_id": section.section_id,
            "section_name": section.section_name,
            "status": section_status,
            "numerical_validation": num_result,
            "percentage_validation": pct_result,
            "claim_validation": claim_result,
            "unsupported_wording": unsupported,
        })

    return {
        "overall_status": overall_status,
        "total_sections": len(sections),
        "passed": sum(1 for r in section_results if r["status"] == "PASS"),
        "warnings": sum(1 for r in section_results if r["status"] == "WARNING"),
        "failed": sum(1 for r in section_results if r["status"] == "FAIL"),
        "sections": section_results,
    }


def run_evaluation(
    analysis_results: Dict[str, Any],
    expected_values: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    Run the automated evaluation framework.

    Tests analysis accuracy against expected values.

    Args:
        analysis_results: The actual analysis results.
        expected_values: Expected values for validation.

    Returns:
        Evaluation results with PASS/FAIL for each check.
    """
    if expected_values is None:
        # Default expected values from the challenge specification
        expected_values = {
            "total_rows": 1068,
            "unique_cases": 1024,
            "serious_cases": 1023,
            "non_serious_cases": 1,
        }

    checks = []
    cases = analysis_results.get("cases", {})

    # Case count accuracy
    checks.append(_check(
        "Total Row Count",
        cases.get("total_rows"),
        expected_values.get("total_rows"),
    ))
    checks.append(_check(
        "Unique Case Count",
        cases.get("unique_cases"),
        expected_values.get("unique_cases"),
    ))
    checks.append(_check(
        "Serious Case Count",
        cases.get("serious_cases"),
        expected_values.get("serious_cases"),
    ))
    checks.append(_check(
        "Non-Serious Case Count",
        cases.get("non_serious_cases"),
        expected_values.get("non_serious_cases"),
    ))

    # Demographics checks
    demographics = analysis_results.get("demographics", {})
    checks.append(_check_exists("Age Analysis", demographics.get("age_groups", {}).get("available")))
    checks.append(_check_exists("Sex Analysis", demographics.get("sex", {}).get("available")))
    checks.append(_check_exists("Country Analysis", demographics.get("country", {}).get("available")))

    # Reaction checks
    reactions = analysis_results.get("reactions", {})
    checks.append(_check_exists("Reaction Analysis", reactions.get("available")))
    checks.append(_check_exists(
        "SOC Not Invented",
        "not performed" in reactions.get("soc_note", "").lower() if reactions.get("soc_note") else False
    ))

    # Outcome checks
    outcomes = analysis_results.get("outcomes", {})
    checks.append(_check_exists("Outcome Analysis", outcomes.get("available")))

    # Alert checks
    alerts = analysis_results.get("alerts", {})
    checks.append(_check_exists("Alert Analysis", alerts.get("available")))
    checks.append(_check_exists(
        "Expectedness Not Invented",
        "not evaluated" in alerts.get("expectedness_note", "").lower() if alerts.get("expectedness_note") else False
    ))

    # Trend checks
    trends = analysis_results.get("trends", {})
    checks.append(_check_exists("Trend Analysis", trends.get("available")))
    checks.append(_check_exists(
        "Reporting Period Auto-Determined",
        "auto" in trends.get("reporting_period", {}).get("determined_from", "").lower()
        if trends.get("reporting_period") else False
    ))

    # Overall
    all_passed = all(c["status"] == "PASS" for c in checks)

    return {
        "overall_status": "PASS" if all_passed else "FAIL",
        "total_checks": len(checks),
        "passed": sum(1 for c in checks if c["status"] == "PASS"),
        "failed": sum(1 for c in checks if c["status"] == "FAIL"),
        "checks": checks,
    }


def _check(name: str, actual, expected) -> Dict[str, Any]:
    """Check if actual matches expected."""
    passed = actual == expected
    return {
        "check": name,
        "status": "PASS" if passed else "FAIL",
        "actual": actual,
        "expected": expected,
    }


def _check_exists(name: str, condition: bool) -> Dict[str, Any]:
    """Check if a condition is true."""
    return {
        "check": name,
        "status": "PASS" if condition else "FAIL",
        "result": condition,
    }
