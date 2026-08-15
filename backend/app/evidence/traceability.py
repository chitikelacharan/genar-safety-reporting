"""
Evidence Traceability Module

Provides lookup and tracing capabilities for evidence items.
Allows tracing from a claim in the report back to the source data.
"""

from typing import Dict, Any, List, Optional
from .models import EvidenceStore, EvidenceItem


def trace_evidence(
    evidence_store: EvidenceStore,
    evidence_id: str
) -> Optional[Dict[str, Any]]:
    """
    Trace an evidence item back to its source.

    Args:
        evidence_store: The complete evidence store.
        evidence_id: The evidence ID to trace (e.g., "E001").

    Returns:
        Trace result dict with evidence details, or None if not found.
    """
    item = evidence_store.get_evidence(evidence_id)
    if item is None:
        return None

    return {
        "evidence_id": item.evidence_id,
        "metric": item.metric,
        "value": item.value,
        "level": item.level,
        "source_field": item.source_field,
        "method": item.method,
        "description": item.description,
        "supporting_case_count": (
            len(item.supporting_case_ids) if item.supporting_case_ids else None
        ),
        "dataset_hash": evidence_store.dataset_hash,
        "analysis_version": evidence_store.analysis_version,
    }


def get_evidence_summary(evidence_store: EvidenceStore) -> Dict[str, Any]:
    """
    Get a summary of all evidence items organized by category.

    Returns:
        Summary dict with evidence items grouped by level.
    """
    by_level = {}
    for item in evidence_store.evidence_items:
        if item.level not in by_level:
            by_level[item.level] = []
        by_level[item.level].append({
            "evidence_id": item.evidence_id,
            "metric": item.metric,
            "value": item.value,
            "method": item.method,
            "description": item.description,
        })

    return {
        "total_evidence_items": len(evidence_store.evidence_items),
        "report_metadata": evidence_store.report_metadata,
        "by_level": by_level,
        "metrics": {item.metric: item.value for item in evidence_store.evidence_items},
        "dataset_hash": evidence_store.dataset_hash,
        "analysis_version": evidence_store.analysis_version,
        "generated_at": evidence_store.generated_at,
    }


def validate_evidence_reference(
    evidence_store: EvidenceStore,
    evidence_ids: List[str]
) -> Dict[str, Any]:
    """
    Validate that a list of evidence IDs all exist in the store.

    Args:
        evidence_store: The evidence store.
        evidence_ids: List of evidence IDs to validate.

    Returns:
        Validation result.
    """
    valid = []
    invalid = []

    for eid in evidence_ids:
        if evidence_store.get_evidence(eid):
            valid.append(eid)
        else:
            invalid.append(eid)

    return {
        "all_valid": len(invalid) == 0,
        "valid_ids": valid,
        "invalid_ids": invalid,
    }
