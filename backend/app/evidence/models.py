"""
Evidence Data Models

Pydantic models for evidence objects, providing structured
traceability from analysis results to report claims.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime


class EvidenceItem(BaseModel):
    """
    A single evidence item linking an analysis result to its source.

    Every important metric in the report should have a corresponding
    EvidenceItem that traces the claim back to its source data.
    """
    evidence_id: str = Field(description="Unique evidence identifier, e.g. E001")
    metric: str = Field(description="What is being measured, e.g. total_unique_cases")
    value: Any = Field(description="The computed value")
    level: str = Field(description="case or reaction level analysis")
    source_field: str = Field(description="Dataset column(s) used")
    method: str = Field(description="How the value was computed, e.g. unique_count")
    description: str = Field(default="", description="Human-readable description")
    supporting_case_ids: Optional[List[str]] = Field(
        default=None,
        description="List of safetyreportid values supporting this metric"
    )


class EvidenceStore(BaseModel):
    """
    Complete evidence store containing all analysis results
    with traceability metadata.
    """
    report_metadata: dict = Field(default_factory=dict)
    evidence_items: List[EvidenceItem] = Field(default_factory=list)
    dataset_hash: str = ""
    analysis_version: str = "1.0"
    generated_at: str = Field(
        default_factory=lambda: datetime.now().isoformat()
    )

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceItem]:
        """Look up an evidence item by ID."""
        for item in self.evidence_items:
            if item.evidence_id == evidence_id:
                return item
        return None

    def get_evidence_by_metric(self, metric: str) -> List[EvidenceItem]:
        """Look up evidence items by metric name."""
        return [e for e in self.evidence_items if e.metric == metric]


class GeneratedClaim(BaseModel):
    """A claim in the generated report text, linked to evidence."""
    text: str = Field(description="The claim text")
    evidence_ids: List[str] = Field(
        default_factory=list,
        description="Evidence IDs supporting this claim"
    )


# Alias for convenience
ClaimReference = GeneratedClaim



class GeneratedSection(BaseModel):
    """A generated report section with claim traceability."""
    section_id: str
    section_name: str
    content: str = ""
    claims: List[GeneratedClaim] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    validation_status: str = "pending"  # pending, passed, failed, flagged
    review_status: str = "pending"  # pending, approved, flagged, regenerated
    reviewer_notes: str = ""
    generated_at: str = Field(
        default_factory=lambda: datetime.now().isoformat()
    )


class ReportVersion(BaseModel):
    """Versioning metadata for reproducibility."""
    dataset_hash: str = ""
    analysis_version: str = "1.0"
    prompt_version: str = "1.0"
    model: str = ""
    generated_at: str = Field(
        default_factory=lambda: datetime.now().isoformat()
    )
    report_version: str = "1.0"
