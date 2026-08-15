"""
Integration tests for GenAR FastAPI Backend Endpoints
"""
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "Bisoprolol_icsr_sample_1068rows.xlsx"


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "GenAR AI Safety Reporting System"


def test_prompts_endpoint():
    response = client.get("/api/prompts")
    assert response.status_code == 200
    data = response.json()
    assert "system_prompt" in data
    assert "section_prompts" in data


def test_ingest_and_dashboard_flow():
    # Ingest using file_path parameter
    response = client.post(f"/api/ingest?file_path={DATASET_PATH}")
    assert response.status_code == 200
    ingest_res = response.json()
    assert ingest_res["status"] == "success"
    assert ingest_res["analysis_summary"]["unique_cases"] == 1024
    assert ingest_res["analysis_summary"]["serious_cases"] == 1023

    # Dashboard endpoint
    dash_resp = client.get("/api/dashboard")
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert dash_data["total_cases"] == 1024
    assert dash_data["serious_cases"] == 1023
    assert dash_data["non_serious_cases"] == 1
    assert dash_data["alert_cases"] == 1023
    assert dash_data["top_reaction"] == "Acute kidney injury"

    # Analysis endpoint
    analysis_resp = client.get("/api/analysis")
    assert analysis_resp.status_code == 200
    analysis_data = analysis_resp.json()
    assert "cases" in analysis_data
    assert "demographics" in analysis_data
    assert "reactions" in analysis_data

    # Evidence store endpoint
    ev_resp = client.get("/api/evidence")
    assert ev_resp.status_code == 200
    ev_data = ev_resp.json()
    assert ev_data["total_evidence_items"] > 0

    # Evidence trace endpoint
    trace_resp = client.get("/api/evidence/E002")
    assert trace_resp.status_code == 200
    trace_data = trace_resp.json()
    assert trace_data["value"] == 1024

    # Data explorer endpoint
    data_resp = client.get("/api/data?page=1&page_size=10&view=case")
    assert data_resp.status_code == 200
    cases_view = data_resp.json()
    assert cases_view["total"] == 1024
    assert len(cases_view["data"]) == 10

    # Report generation endpoint
    gen_resp = client.post("/api/report/generate?use_llm=false")
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    assert gen_data["status"] == "success"
    assert gen_data["sections_generated"] == 8

    # Review sections endpoint
    review_resp = client.get("/api/review/sections")
    assert review_resp.status_code == 200
    sections = review_resp.json()
    assert len(sections) == 8

    # Approve section
    appr_resp = client.post(
        f"/api/review/sections/{sections[0]['section_id']}",
        json={"action": "approve", "notes": "Verified against dataset"}
    )
    assert appr_resp.status_code == 200
    assert appr_resp.json()["review_status"] == "approved"

    # Evaluation endpoint
    eval_resp = client.get("/api/evaluation")
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert eval_data["overall_status"] == "PASS"

    # Export endpoints
    for fmt in ["md", "html", "pdf"]:
        export_resp = client.get(f"/api/report/export/{fmt}")
        assert export_resp.status_code == 200
