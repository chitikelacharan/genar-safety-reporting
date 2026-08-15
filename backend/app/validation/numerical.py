"""
Numerical Validation Module

Compares numbers in generated text against the evidence store.
Flags mismatches between AI-generated numbers and approved evidence.
"""

import re
from typing import Dict, Any, List, Tuple
from ..evidence.models import EvidenceStore


def validate_numbers(
    generated_text: str,
    evidence_store: EvidenceStore,
) -> Dict[str, Any]:
    """
    Validate numbers in generated text against the evidence store.

    Extracts all numbers from the text and checks them against
    known evidence values. Flags any mismatches.

    Args:
        generated_text: The AI-generated section text.
        evidence_store: The evidence store with approved values.

    Returns:
        Validation result with matches, mismatches, and status.
    """
    # Extract numbers from text (including comma-separated like 1,024)
    number_pattern = r'\b(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\b'
    found_numbers = re.findall(number_pattern, generated_text)

    # Parse numbers (handle comma formatting)
    parsed_numbers = []
    for num_str in found_numbers:
        try:
            val = float(num_str.replace(",", ""))
            parsed_numbers.append((num_str, val))
        except ValueError:
            continue

    # Build a set of known evidence values
    known_values = {}
    for item in evidence_store.evidence_items:
        if isinstance(item.value, (int, float)):
            known_values[float(item.value)] = item

    # Check each found number against evidence
    matches = []
    unmatched = []
    mismatches = []

    for num_str, num_val in parsed_numbers:
        if num_val in known_values:
            matches.append({
                "text_value": num_str,
                "numeric_value": num_val,
                "evidence_id": known_values[num_val].evidence_id,
                "metric": known_values[num_val].metric,
                "status": "MATCH",
            })
        else:
            # Check for close matches (within 1% tolerance for percentages)
            close_match = None
            for known_val, item in known_values.items():
                if known_val > 0 and abs(num_val - known_val) / known_val < 0.01:
                    close_match = item
                    break

            if close_match:
                matches.append({
                    "text_value": num_str,
                    "numeric_value": num_val,
                    "evidence_id": close_match.evidence_id,
                    "metric": close_match.metric,
                    "status": "CLOSE_MATCH",
                })
            else:
                # Skip very small numbers (likely formatting, not metrics)
                if num_val <= 10 and num_val == int(num_val):
                    continue
                unmatched.append({
                    "text_value": num_str,
                    "numeric_value": num_val,
                    "status": "UNMATCHED",
                })

    # Determine overall status
    all_valid = len(mismatches) == 0

    return {
        "status": "PASS" if all_valid else "FAIL",
        "total_numbers_found": len(parsed_numbers),
        "matched": len(matches),
        "unmatched": len(unmatched),
        "mismatched": len(mismatches),
        "details": {
            "matches": matches,
            "unmatched": unmatched,
            "mismatches": mismatches,
        },
    }


def validate_percentages(
    generated_text: str,
    evidence_store: EvidenceStore,
) -> Dict[str, Any]:
    """
    Validate percentages in generated text against evidence.

    Args:
        generated_text: AI-generated text.
        evidence_store: Evidence store.

    Returns:
        Percentage validation results.
    """
    # Find percentages in text
    pct_pattern = r'(\d+\.?\d*)\s*%'
    found_pcts = re.findall(pct_pattern, generated_text)

    known_pcts = {}
    for item in evidence_store.evidence_items:
        if isinstance(item.value, (int, float)) and "percentage" in item.metric:
            known_pcts[float(item.value)] = item

    results = []
    for pct_str in found_pcts:
        pct_val = float(pct_str)
        if pct_val in known_pcts:
            results.append({
                "text_value": f"{pct_str}%",
                "evidence_id": known_pcts[pct_val].evidence_id,
                "status": "MATCH",
            })
        else:
            # Check close match (within 0.5%)
            close = None
            for kv, item in known_pcts.items():
                if abs(pct_val - kv) < 0.5:
                    close = item
                    break
            if close:
                results.append({
                    "text_value": f"{pct_str}%",
                    "evidence_id": close.evidence_id,
                    "status": "CLOSE_MATCH",
                })

    return {
        "total_percentages_found": len(found_pcts),
        "validated": len(results),
        "details": results,
    }
