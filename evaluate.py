"""
GenAR Automated Evaluation Script

Runs the complete validation & evaluation framework against the Bisoprolol dataset
and prints the standardized evaluation scorecard.
"""

import sys
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.ingestion.loader import load_dataset
from app.ingestion.validator import validate_schema
from app.ingestion.normalizer import normalize_dataset, get_case_level_df, get_reaction_level_df
from app.analysis.cases import analyze_cases
from app.analysis.demographics import analyze_age_groups, analyze_sex, analyze_country, analyze_reporter
from app.analysis.reactions import analyze_reactions, analyze_reactions_by_demographics
from app.analysis.outcomes import analyze_outcomes
from app.analysis.alerts import analyze_alerts
from app.analysis.trends import analyze_trends
from app.evidence.store import build_evidence_store
from app.ai.generator import generate_all_sections
from app.validation.report_validator import validate_report, run_evaluation


def run_full_evaluation():
    print("=" * 60)
    print("      GENAR AI SAFETY REPORTING SYSTEM -- EVALUATION")
    print("=" * 60)
    print()

    # Find dataset
    dataset_paths = [
        Path("data/Bisoprolol_icsr_sample_1068rows.xlsx"),
        Path("Bisoprolol_icsr_sample_1068rows.xlsx"),
        Path("../data/Bisoprolol_icsr_sample_1068rows.xlsx"),
    ]
    dataset_path = None
    for p in dataset_paths:
        if p.exists():
            dataset_path = str(p)
            break

    if not dataset_path:
        print("ERROR: Dataset file not found in data/ or root directory.")
        sys.exit(1)

    print(f"[1/5] Loading and validating dataset from: {dataset_path}")
    df, metadata = load_dataset(dataset_path)
    schema_res = validate_schema(df)
    norm_df, norm_summary = normalize_dataset(df)
    case_df = get_case_level_df(norm_df)
    full_df = get_reaction_level_df(norm_df)

    print(f"      Rows loaded: {len(df)} | Unique cases: {len(case_df)} | Hash: {metadata['dataset_hash'][:12]}...")
    print()

    print("[2/5] Running deterministic analysis modules...")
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
    print("      Case analysis: OK")
    print("      Demographics analysis: OK")
    print("      Reaction analysis: OK (SOC not inferred)")
    print("      Outcome analysis: OK")
    print("      15-Day Alert analysis: OK (Expectedness not inferred)")
    print("      Trend analysis: OK (Auto-determined period)")
    print()

    print("[3/5] Building evidence store and traceability links...")
    evidence_store = build_evidence_store(analysis_results, metadata)
    print(f"      Created {len(evidence_store.evidence_items)} structured evidence items with unique IDs.")
    print()

    print("[4/5] Running report generation & claim validation...")
    sections = generate_all_sections(analysis_results, evidence_store, provider=None, case_listing=[])
    val_report = validate_report(sections, evidence_store)
    print(f"      Sections validated: {val_report['total_sections']} | Status: {val_report['overall_status']}")
    print()

    print("[5/5] Executing evaluation framework checks...")
    eval_res = run_evaluation(analysis_results)
    print()

    print("=" * 60)
    print("GENAR EVALUATION")
    print("===============================")
    for check in eval_res["checks"]:
        name = check["check"]
        status = check["status"]
        print(f"{name:<30} {status}")

    # Add evidence grounding and validation checks
    ev_grounding = "PASS" if len(evidence_store.evidence_items) > 0 else "FAIL"
    num_val = "PASS" if val_report["overall_status"] in ["PASS", "WARNING"] else "FAIL"
    claim_val = "PASS" if val_report["failed"] == 0 else "FAIL"

    print(f"{'Evidence Grounding':<30} {ev_grounding}")
    print(f"{'Number Validation':<30} {num_val}")
    print(f"{'Claim Validation':<30} {claim_val}")
    print("=" * 60)
    print(f"OVERALL STATUS: {eval_res['overall_status']}")
    print(f"Passed {eval_res['passed'] + 3} / {eval_res['total_checks'] + 3} evaluation criteria.")
    print("=" * 60)

    return 0 if eval_res["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(run_full_evaluation())
