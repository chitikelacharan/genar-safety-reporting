"""
Unit tests for Report Generation, Context Engineering, and Exporters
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
from app.evidence.models import ReportVersion
from app.ai.context_builder import build_context_packet
from app.ai.generator import generate_all_sections
from app.reports.generator import assemble_report
from app.reports.exporters import export_markdown, export_html, export_pdf

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "Bisoprolol_icsr_sample_1068rows.xlsx"


@pytest.fixture(scope="module")
def pipeline_data(tmp_path_factory):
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
    
    # Case listing
    listing = []
    for _, row in case_df.head(20).iterrows():
        case_rows = full_df[full_df["safetyreportid"] == row["safetyreportid"]]
        rxns = ", ".join(case_rows["patient_reaction_reactionmeddrapt"].dropna().unique())
        listing.append({
            "case_id": str(row["safetyreportid"]),
            "reaction": rxns,
            "serious": str(row.get("serious", "Unknown")),
            "report_date": str(row.get("report_date", ""))[:10],
            "country": str(row.get("occurcountry", "Unknown")),
            "outcome": "Unknown",
        })

    tmp_dir = tmp_path_factory.mktemp("report_outputs")
    return analysis_results, store, listing, tmp_dir


def test_context_builder(pipeline_data):
    analysis_results, store, _, _ = pipeline_data
    packet = build_context_packet("narrative_summary", analysis_results, store)
    
    assert "SECTION: Narrative Summary and Analysis" in packet
    assert "RULES:" in packet
    assert "1024" in packet
    assert "1023" in packet


def test_report_generation_and_assembly(pipeline_data):
    analysis_results, store, listing, tmp_dir = pipeline_data
    
    sections = generate_all_sections(analysis_results, store, provider=None, case_listing=listing)
    assert len(sections) == 8
    
    version_info = ReportVersion(
        dataset_hash=store.dataset_hash,
        model="deterministic",
        report_version="1.0",
    )
    report = assemble_report(sections, store, version_info)
    
    assert report["title"] == "Periodic Adverse Drug Experience Report (PADER)"
    assert "1024" in report["content"] or "1,024" in report["content"]
    assert "SOC-level analysis was not performed" in report["content"]
    assert "No history-of-actions information was supplied" in report["content"]
    
    # Test exporters
    md_file = export_markdown(report, str(tmp_dir / "report.md"))
    html_file = export_html(report, str(tmp_dir / "report.html"))
    pdf_file = export_pdf(report, str(tmp_dir / "report.pdf"))
    
    assert Path(md_file).exists()
    assert Path(html_file).exists()
    assert Path(pdf_file).exists()
    assert Path(pdf_file).stat().st_size > 1000
