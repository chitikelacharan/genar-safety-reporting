"""
Claim Validation Module

Validates that AI-generated claims have evidence support and
detects potentially unsupported wording patterns.
"""

import re
from typing import Dict, Any, List
from ..evidence.models import EvidenceStore, GeneratedSection
from ..config import UNSUPPORTED_WORDING_PATTERNS


def validate_claims(
    section: GeneratedSection,
    evidence_store: EvidenceStore,
) -> Dict[str, Any]:
    """
    Validate claims in a generated section.

    Checks:
    1. Claims have valid evidence IDs
    2. Referenced evidence IDs exist in the store
    3. No unsupported wording patterns

    Args:
        section: The generated section to validate.
        evidence_store: The evidence store.

    Returns:
        Claim validation results.
    """
    results = {
        "section_id": section.section_id,
        "total_claims": len(section.claims),
        "claims_with_evidence": 0,
        "claims_without_evidence": 0,
        "invalid_evidence_refs": [],
        "unsupported_wording": [],
        "status": "PASS",
    }

    # Validate claim evidence references
    for claim in section.claims:
        if claim.evidence_ids:
            results["claims_with_evidence"] += 1
            for eid in claim.evidence_ids:
                if evidence_store.get_evidence(eid) is None:
                    results["invalid_evidence_refs"].append({
                        "claim": claim.text,
                        "invalid_id": eid,
                    })
        else:
            results["claims_without_evidence"] += 1

    # Check for unsupported wording in content
    content_lower = section.content.lower()
    for pattern in UNSUPPORTED_WORDING_PATTERNS:
        if pattern.lower() in content_lower:
            # Find the surrounding context
            idx = content_lower.index(pattern.lower())
            start = max(0, idx - 50)
            end = min(len(section.content), idx + len(pattern) + 50)
            context = section.content[start:end]

            results["unsupported_wording"].append({
                "pattern": pattern,
                "context": context.strip(),
                "action": "FLAG_FOR_REVIEW",
            })

    # Determine overall status
    if results["invalid_evidence_refs"]:
        results["status"] = "FAIL"
    elif results["unsupported_wording"]:
        results["status"] = "WARNING"

    return results


def detect_unsupported_statements(text: str) -> List[Dict[str, str]]:
    """
    Detect potentially unsupported statements in generated text.

    These are flagged for human review, not automatically deleted.

    Args:
        text: Generated text to check.

    Returns:
        List of detected unsupported patterns.
    """
    findings = []
    text_lower = text.lower()

    for pattern in UNSUPPORTED_WORDING_PATTERNS:
        if pattern.lower() in text_lower:
            findings.append({
                "pattern": pattern,
                "severity": "WARNING",
                "action": "Flag for human review",
            })

    # Check for invented SOC references
    soc_patterns = [
        r"system organ class",
        r"\bSOC\b",
        r"organ system",
    ]
    for pattern in soc_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            # Allow if it says "not performed"
            if "not performed" in text_lower or "not available" in text_lower:
                continue
            findings.append({
                "pattern": f"SOC reference: {pattern}",
                "severity": "WARNING",
                "action": "Verify SOC is not being inferred",
            })

    # Check for expectedness claims
    expect_patterns = [
        r"labelled",
        r"unlabelled",
        r"expected",
        r"unexpected",
        r"listed in.+label",
    ]
    for pattern in expect_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            if "not evaluated" in text_lower or "not supplied" in text_lower:
                continue
            findings.append({
                "pattern": f"Expectedness reference: {pattern}",
                "severity": "WARNING",
                "action": "Verify expectedness is not being inferred",
            })

    return findings
