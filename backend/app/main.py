"""
GenAR — AI-Powered Regulatory Safety Reporting System

FastAPI Backend Application

This is the main entry point for the GenAR backend.
It orchestrates the full pipeline:
  Data → Ingestion → Analysis → Evidence → AI → Validation → Report
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import json
import os
import shutil

from .config import get_settings, REPORT_TYPES
from .ingestion.loader import load_dataset
from .ingestion.validator import validate_schema
from .ingestion.normalizer import normalize_dataset, get_case_level_df, get_reaction_level_df
from .analysis.cases import analyze_cases
from .analysis.demographics import analyze_age_groups, analyze_sex, analyze_country, analyze_reporter
from .analysis.reactions import analyze_reactions, analyze_reactions_by_demographics
from .analysis.outcomes import analyze_outcomes
from .analysis.alerts import analyze_alerts
from .analysis.trends import analyze_trends
from .evidence.store import build_evidence_store
from .evidence.traceability import trace_evidence, get_evidence_summary
from .evidence.models import EvidenceStore, GeneratedSection, ReportVersion
from .ai.provider import create_provider
from .ai.generator import generate_all_sections, generate_section
from .ai.prompts import SECTION_PROMPTS, SYSTEM_PROMPT
from .validation.report_validator import validate_report, run_evaluation
from .reports.generator import assemble_report
from .reports.exporters import export_markdown, export_html, export_pdf
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Auto-load default dataset if found at startup."""
    dataset_candidates = [
        Path("data/Bisoprolol_icsr_sample_1068rows.xlsx"),
        Path("../data/Bisoprolol_icsr_sample_1068rows.xlsx"),
        Path("Bisoprolol_icsr_sample_1068rows.xlsx"),
        Path("../Bisoprolol_icsr_sample_1068rows.xlsx"),
    ]
    for candidate in dataset_candidates:
        if candidate.exists():
            try:
                df, metadata = load_dataset(str(candidate))
                state.raw_df = df
                state.dataset_metadata = metadata
                state.validation_result = validate_schema(df)
                norm_df, norm_summary = normalize_dataset(df)
                state.normalized_df = norm_df
                state.normalization_summary = norm_summary
                state.case_df = get_case_level_df(norm_df)
                state.full_df = get_reaction_level_df(norm_df)
                state.dataset_loaded = True
                _run_analysis()
                break
            except Exception:
                pass
    yield


# ─── Application Setup ───

app = FastAPI(
    title="GenAR — AI Safety Reporting System",
    description="AI-powered system for generating evidence-backed PADER safety reports",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Global State ───
# In Version 0, state is held in memory. Version 1 would use a database.

class AppState:
    def __init__(self):
        self.dataset_loaded = False
        self.raw_df = None
        self.normalized_df = None
        self.case_df = None
        self.full_df = None
        self.dataset_metadata = {}
        self.validation_result = {}
        self.normalization_summary = {}
        self.analysis_results = {}
        self.evidence_store = None
        self.generated_sections = []
        self.validation_report = {}
        self.final_report = {}
        self.case_listing = []
        self.evaluation_result = {}

state = AppState()
settings = get_settings()



# ─── Helper Functions ───

def ensure_dataset_loaded():
    """Raise an error if no dataset has been loaded."""
    if not state.dataset_loaded:
        raise HTTPException(status_code=400, detail="No dataset loaded. Upload a dataset first.")


def build_case_listing(full_df, case_df) -> List[Dict]:
    """Build case listing for the case index section."""
    import pandas as pd
    listing = []
    for _, row in case_df.iterrows():
        case_id = str(row["safetyreportid"])
        # Get all reactions for this case
        case_rows = full_df[full_df["safetyreportid"] == row["safetyreportid"]]
        reactions = ", ".join(
            case_rows["patient_reaction_reactionmeddrapt"].dropna().unique()
        )
        # Get outcomes
        outcomes_raw = case_rows["patient_reaction_reactionoutcome"].dropna().str.split(",").explode().str.strip().unique()
        outcomes = ", ".join(outcomes_raw) if len(outcomes_raw) > 0 else "Unknown"

        listing.append({
            "case_id": case_id,
            "reaction": reactions,
            "serious": str(row.get("serious", "Unknown")),
            "report_date": str(row.get("report_date", ""))[:10] if pd.notna(row.get("report_date")) else "Unknown",
            "country": str(row.get("occurcountry", "Unknown")) if pd.notna(row.get("occurcountry")) else "Unknown",
            "outcome": outcomes,
        })
    return listing


# ─── API Endpoints ───

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "GenAR AI Safety Reporting System",
        "version": "1.0.0",
        "dataset_loaded": state.dataset_loaded,
        "llm_available": create_provider(settings.gemini_api_key).is_available,
    }


@app.post("/api/ingest")
async def ingest_dataset(file: UploadFile = File(None), file_path: str = None):
    """
    Ingest and process a safety dataset.

    Upload a file or provide a path to an existing file.
    Performs: loading → validation → normalization → initial analysis.
    """
    try:
        # Determine the file path
        if file:
            # Save uploaded file temporarily
            data_dir = Path("data")
            data_dir.mkdir(exist_ok=True)
            save_path = data_dir / file.filename
            with open(save_path, "wb") as f:
                content = await file.read()
                f.write(content)
            dataset_path = str(save_path)
        elif file_path:
            dataset_path = file_path
        else:
            # Try default path
            dataset_path = settings.dataset_path
            if not Path(dataset_path).exists():
                # Try common locations
                alt_paths = [
                    "Bisoprolol_icsr_sample_1068rows.xlsx",
                    "../Bisoprolol_icsr_sample_1068rows.xlsx",
                    "data/Bisoprolol_icsr_sample_1068rows.xlsx",
                ]
                for alt in alt_paths:
                    if Path(alt).exists():
                        dataset_path = alt
                        break

        # Step 1: Load
        df, metadata = load_dataset(dataset_path)
        state.raw_df = df
        state.dataset_metadata = metadata

        # Step 2: Validate schema
        validation = validate_schema(df)
        state.validation_result = validation

        # Step 3: Normalize
        normalized_df, norm_summary = normalize_dataset(df)
        state.normalized_df = normalized_df
        state.normalization_summary = norm_summary

        # Step 4: Create case-level and reaction-level DataFrames
        state.case_df = get_case_level_df(normalized_df)
        state.full_df = get_reaction_level_df(normalized_df)

        state.dataset_loaded = True

        # Step 5: Run all analyses
        _run_analysis()

        return {
            "status": "success",
            "message": "Dataset loaded and analyzed successfully",
            "metadata": metadata,
            "validation": validation,
            "normalization": norm_summary,
            "analysis_summary": {
                "total_rows": state.analysis_results.get("cases", {}).get("total_rows"),
                "unique_cases": state.analysis_results.get("cases", {}).get("unique_cases"),
                "serious_cases": state.analysis_results.get("cases", {}).get("serious_cases"),
                "non_serious_cases": state.analysis_results.get("cases", {}).get("non_serious_cases"),
            },
        }

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


def _run_analysis():
    """Run all deterministic analyses."""
    case_df = state.case_df
    full_df = state.full_df

    # Case analysis
    cases = analyze_cases(case_df, full_df)

    # Demographics
    age_groups = analyze_age_groups(case_df)
    sex = analyze_sex(case_df)
    country = analyze_country(case_df)
    reporter = analyze_reporter(case_df)

    # Reactions
    reactions = analyze_reactions(full_df, case_df)
    reactions_by_demo = analyze_reactions_by_demographics(full_df, case_df)

    # Outcomes
    outcomes = analyze_outcomes(full_df, case_df)

    # Alerts
    alerts = analyze_alerts(case_df, full_df)

    # Trends
    trends = analyze_trends(case_df, full_df)

    state.analysis_results = {
        "cases": cases,
        "demographics": {
            "age_groups": age_groups,
            "sex": sex,
            "country": country,
            "reporter": reporter,
        },
        "reactions": reactions,
        "reactions_by_demographics": reactions_by_demo,
        "outcomes": outcomes,
        "alerts": alerts,
        "trends": trends,
    }

    # Build evidence store
    state.evidence_store = build_evidence_store(
        state.analysis_results,
        state.dataset_metadata,
    )

    # Build case listing
    state.case_listing = build_case_listing(state.full_df, state.case_df)

    # Run evaluation
    state.evaluation_result = run_evaluation(state.analysis_results)


@app.get("/api/analysis")
async def get_analysis():
    """Get complete analysis results."""
    ensure_dataset_loaded()
    return state.analysis_results


@app.get("/api/evidence")
async def get_evidence():
    """Get the complete evidence store."""
    ensure_dataset_loaded()
    return get_evidence_summary(state.evidence_store)


@app.get("/api/evidence/{evidence_id}")
async def get_evidence_item(evidence_id: str):
    """Trace a specific evidence item."""
    ensure_dataset_loaded()
    result = trace_evidence(state.evidence_store, evidence_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Evidence {evidence_id} not found")
    return result


@app.get("/api/dashboard")
async def get_dashboard():
    """Get dashboard summary metrics."""
    ensure_dataset_loaded()

    cases = state.analysis_results.get("cases", {})
    trends = state.analysis_results.get("trends", {})
    alerts = state.analysis_results.get("alerts", {})
    reactions = state.analysis_results.get("reactions", {})

    top_reaction = "N/A"
    if reactions.get("top_reactions"):
        top_reaction = reactions["top_reactions"][0]["reaction"]

    return {
        "reporting_period": trends.get("reporting_period", {}),
        "total_cases": cases.get("unique_cases", 0),
        "serious_cases": cases.get("serious_cases", 0),
        "non_serious_cases": cases.get("non_serious_cases", 0),
        "alert_cases": alerts.get("alert_cases", 0),
        "top_reaction": top_reaction,
        "total_rows": cases.get("total_rows", 0),
        "multi_reaction_cases": cases.get("multi_reaction_cases", 0),
        "serious_percentage": cases.get("serious_percentage", 0),
        "report_generated": bool(state.final_report),
    }


@app.get("/api/data")
async def get_data(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    search: str = Query(None),
    serious_only: bool = Query(False),
    view: str = Query("case"),  # "case" or "reaction"
):
    """Data explorer endpoint with search, filter, and pagination."""
    ensure_dataset_loaded()

    if view == "case":
        df = state.case_df.copy()
    else:
        df = state.full_df.copy()

    # Apply search filter
    if search:
        search_lower = search.lower()
        mask = df.apply(
            lambda row: any(
                search_lower in str(val).lower()
                for val in row.values
            ), axis=1
        )
        df = df[mask]

    # Apply serious filter
    if serious_only:
        df = df[df["serious"].str.strip().str.lower() == "serious"]

    total = len(df)
    total_pages = (total + page_size - 1) // page_size

    # Paginate
    start = (page - 1) * page_size
    end = start + page_size
    page_df = df.iloc[start:end]

    # Select key columns for display
    display_cols = [
        "safetyreportid", "serious", "report_date",
        "occurcountry", "patient_patientsex",
        "patient_patientonsetage", "patient_reaction_reactionmeddrapt",
        "patient_reaction_reactionoutcome",
    ]
    available_cols = [c for c in display_cols if c in page_df.columns]
    page_data = page_df[available_cols].fillna("").to_dict(orient="records")

    # Convert dates to strings
    for row in page_data:
        for k, v in row.items():
            if hasattr(v, 'isoformat'):
                row[k] = str(v)[:10]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "view": view,
        "data": page_data,
    }


@app.post("/api/report/generate")
async def generate_report(use_llm: bool = Query(False)):
    """
    Generate the complete PADER report.

    Args:
        use_llm: Whether to use the LLM for generation.
                 Defaults to False (deterministic generation).
    """
    ensure_dataset_loaded()

    try:
        # Create LLM provider if requested
        provider = None
        model_name = "deterministic"
        if use_llm:
            provider = create_provider(settings.gemini_api_key, settings.llm_model)
            if provider.is_available:
                model_name = settings.llm_model
            else:
                provider = None

        # Generate all sections
        sections = generate_all_sections(
            state.analysis_results,
            state.evidence_store,
            provider,
            state.case_listing,
        )
        state.generated_sections = sections

        # Validate all sections
        state.validation_report = validate_report(sections, state.evidence_store)

        # Assemble the report
        version_info = ReportVersion(
            dataset_hash=state.evidence_store.dataset_hash,
            model=model_name,
            report_version="1.0",
        )
        state.final_report = assemble_report(sections, state.evidence_store, version_info)

        # Save report files
        output_dir = Path(settings.report_output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        md_path = export_markdown(state.final_report, str(output_dir / "report_output.md"))
        html_path = export_html(state.final_report, str(output_dir / "report_output.html"))
        pdf_path = export_pdf(state.final_report, str(output_dir / "report_output.pdf"))

        # Also save evidence store JSON
        with open(output_dir / "evidence_store.json", "w", encoding="utf-8") as f:
            json.dump(get_evidence_summary(state.evidence_store), f, indent=2)

        return {
            "status": "success",
            "message": "Report generated successfully",
            "model_used": model_name,
            "sections_generated": len(sections),
            "validation": state.validation_report,
            "files": {
                "markdown": md_path,
                "html": html_path,
                "pdf": pdf_path,
                "evidence_store": str(output_dir / "evidence_store.json"),
            },
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")


@app.get("/api/report")
async def get_report():
    """Get the generated report content."""
    if not state.final_report:
        raise HTTPException(status_code=404, detail="No report generated yet")
    return state.final_report


@app.get("/api/report/export/{format}")
async def export_report(format: str):
    """Export the report in the specified format."""
    if not state.final_report:
        raise HTTPException(status_code=404, detail="No report generated yet")

    output_dir = Path(settings.report_output_dir)

    if format == "md" or format == "markdown":
        path = output_dir / "report_output.md"
        if path.exists():
            return FileResponse(str(path), media_type="text/markdown", filename="report_output.md")
    elif format == "html":
        path = output_dir / "report_output.html"
        if path.exists():
            return FileResponse(str(path), media_type="text/html", filename="report_output.html")
    elif format == "pdf":
        path = output_dir / "report_output.pdf"
        if path.exists():
            return FileResponse(str(path), media_type="application/pdf", filename="report_output.pdf")
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")

    raise HTTPException(status_code=404, detail="Report file not found")


# ─── Review Endpoints ───

@app.get("/api/review/sections")
async def get_review_sections():
    """Get all sections with their review status."""
    if not state.generated_sections:
        raise HTTPException(status_code=404, detail="No sections generated yet")

    return [
        {
            "section_id": s.section_id,
            "section_name": s.section_name,
            "content": s.content,
            "validation_status": s.validation_status,
            "review_status": s.review_status,
            "reviewer_notes": s.reviewer_notes,
            "warnings": s.warnings,
            "claims_count": len(s.claims),
            "generated_at": s.generated_at,
        }
        for s in state.generated_sections
    ]


class ReviewAction(BaseModel):
    action: str  # "approve" or "flag"
    notes: str = ""


@app.post("/api/review/sections/{section_id}")
async def review_section(section_id: str, review: ReviewAction):
    """Approve or flag a section."""
    section = _find_section(section_id)

    if review.action == "approve":
        section.review_status = "approved"
    elif review.action == "flag":
        section.review_status = "flagged"
    else:
        raise HTTPException(status_code=400, detail=f"Invalid action: {review.action}")

    section.reviewer_notes = review.notes

    return {
        "status": "success",
        "section_id": section_id,
        "review_status": section.review_status,
    }


@app.post("/api/review/sections/{section_id}/regenerate")
async def regenerate_section(section_id: str, use_llm: bool = Query(False)):
    """Regenerate a specific section."""
    ensure_dataset_loaded()
    section = _find_section(section_id)

    provider = None
    if use_llm:
        provider = create_provider(settings.gemini_api_key, settings.llm_model)
        if not provider.is_available:
            provider = None

    new_section = generate_section(
        section_id,
        state.analysis_results,
        state.evidence_store,
        provider,
        state.case_listing,
    )

    # Replace in the list
    for i, s in enumerate(state.generated_sections):
        if s.section_id == section_id:
            new_section.review_status = "regenerated"
            state.generated_sections[i] = new_section
            break

    # Re-validate
    state.validation_report = validate_report(
        state.generated_sections, state.evidence_store
    )

    return {
        "status": "success",
        "section_id": section_id,
        "content": new_section.content,
        "validation_status": new_section.validation_status,
    }


def _find_section(section_id: str) -> GeneratedSection:
    """Find a section by ID."""
    for s in state.generated_sections:
        if s.section_id == section_id:
            return s
    raise HTTPException(status_code=404, detail=f"Section {section_id} not found")


# ─── Evaluation Endpoint ───

@app.get("/api/evaluation")
async def get_evaluation():
    """Get the automated evaluation results."""
    ensure_dataset_loaded()
    return state.evaluation_result


# ─── Prompt Documentation Endpoint ───

@app.get("/api/prompts")
async def get_prompts():
    """Get all prompt templates (for documentation/transparency)."""
    return {
        "system_prompt": SYSTEM_PROMPT,
        "section_prompts": {
            name: config["instruction"]
            for name, config in SECTION_PROMPTS.items()
        },
    }


@app.get("/api/case/{case_id}")
async def get_case_detail(case_id: str):
    """Get detailed information for a specific case."""
    ensure_dataset_loaded()

    case_rows = state.full_df[state.full_df["safetyreportid"].astype(str) == case_id]
    if len(case_rows) == 0:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

    first_row = case_rows.iloc[0]

    reactions = case_rows["patient_reaction_reactionmeddrapt"].dropna().tolist()
    outcomes_raw = case_rows["patient_reaction_reactionoutcome"].dropna().str.split(",").explode().str.strip().unique().tolist()

    return {
        "case_id": case_id,
        "serious": str(first_row.get("serious", "Unknown")),
        "report_date": str(first_row.get("report_date", ""))[:10],
        "country": str(first_row.get("occurcountry", "Unknown")),
        "sex": str(first_row.get("patient_patientsex", "Unknown")),
        "age": str(first_row.get("patient_patientonsetage", "Unknown")),
        "reactions": reactions,
        "outcomes": outcomes_raw,
        "reaction_count": len(reactions),
        "seriousness_criteria": {
            "death": str(first_row.get("seriousnessdeath", "Unknown")),
            "life_threatening": str(first_row.get("seriousnesslifethreatening", "Unknown")),
            "hospitalization": str(first_row.get("seriousnesshospitalization", "Unknown")),
            "disabling": str(first_row.get("seriousnessdisabling", "Unknown")),
            "congenital_anomaly": str(first_row.get("seriousnesscongenitalanomali", "Unknown")),
            "other": str(first_row.get("seriousnessother", "Unknown")),
        },
        "expedite_criteria": str(first_row.get("fulfillexpeditecriteria", "Unknown")),
        "reporter_qualification": str(first_row.get("primarysource_qualification", "Unknown")),
    }


# ─── Mount Frontend Static Files ───
from fastapi.staticfiles import StaticFiles

frontend_candidates = [
    Path(__file__).resolve().parent.parent.parent / "frontend",
    Path("frontend"),
    Path("../frontend"),
]

for fc in frontend_candidates:
    if fc.exists() and (fc / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(fc), html=True), name="frontend")
        break


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)


