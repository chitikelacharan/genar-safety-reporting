"""
Evidence Store Builder

Creates traceable evidence objects from deterministic analysis results.
Each important metric gets a unique evidence ID for claim traceability.
"""

from typing import Dict, Any, List
from .models import EvidenceItem, EvidenceStore
from datetime import datetime


def build_evidence_store(
    analysis_results: Dict[str, Any],
    dataset_metadata: Dict[str, Any],
) -> EvidenceStore:
    """
    Build a complete evidence store from analysis results.

    Converts all important analysis metrics into EvidenceItem objects
    with unique IDs, source fields, and computation methods.

    Args:
        analysis_results: Combined results from all analysis modules.
        dataset_metadata: Metadata from the data loader.

    Returns:
        Complete EvidenceStore with all traceable evidence items.
    """
    evidence_items = []
    evidence_counter = 1

    def add_evidence(metric, value, level, source_field, method, description="", case_ids=None):
        nonlocal evidence_counter
        eid = f"E{evidence_counter:03d}"
        evidence_counter += 1
        evidence_items.append(EvidenceItem(
            evidence_id=eid,
            metric=metric,
            value=value,
            level=level,
            source_field=source_field,
            method=method,
            description=description,
            supporting_case_ids=case_ids,
        ))
        return eid

    # === Case Analysis Evidence ===
    cases = analysis_results.get("cases", {})
    add_evidence(
        "total_rows", cases.get("total_rows"),
        "dataset", "all_columns", "row_count",
        "Total number of rows in the dataset"
    )
    add_evidence(
        "total_unique_cases", cases.get("unique_cases"),
        "case", "safetyreportid", "unique_count",
        "Number of unique safety report IDs"
    )
    add_evidence(
        "serious_cases", cases.get("serious_cases"),
        "case", "serious", "filtered_count",
        "Number of cases classified as serious"
    )
    add_evidence(
        "non_serious_cases", cases.get("non_serious_cases"),
        "case", "serious", "filtered_count",
        "Number of cases classified as non-serious"
    )
    add_evidence(
        "serious_percentage", cases.get("serious_percentage"),
        "case", "serious", "percentage_calculation",
        "Percentage of serious cases"
    )
    add_evidence(
        "non_serious_percentage", cases.get("non_serious_percentage"),
        "case", "serious", "percentage_calculation",
        "Percentage of non-serious cases"
    )
    add_evidence(
        "multi_reaction_cases", cases.get("multi_reaction_cases"),
        "case", "safetyreportid", "grouped_count",
        "Number of cases with more than one reaction"
    )

    # Seriousness criteria
    for label, data in cases.get("seriousness_criteria", {}).items():
        add_evidence(
            f"seriousness_{label.lower().replace(' ', '_')}",
            data.get("count"),
            "case", data.get("source_field", ""),
            "filtered_count",
            f"Cases with seriousness criteria: {label}"
        )

    # === Demographics Evidence ===
    demographics = analysis_results.get("demographics", {})

    # Age groups
    age_data = demographics.get("age_groups", {})
    if age_data.get("available"):
        for group in age_data.get("groups", []):
            add_evidence(
                f"age_group_{group['group'].replace('+', 'plus').replace('-', '_')}",
                group["count"],
                "case", age_data.get("source_field", "patient_patientonsetage"),
                "bucketed_count",
                f"Cases in age group {group['group']}: {group['count']} ({group['percentage']}%)"
            )

    # Sex distribution
    sex_data = demographics.get("sex", {})
    if sex_data.get("available"):
        for entry in sex_data.get("distribution", []):
            add_evidence(
                f"sex_{entry['category'].lower()}",
                entry["count"],
                "case", sex_data.get("source_field", "patient_patientsex"),
                "filtered_count",
                f"{entry['category']} cases: {entry['count']} ({entry['percentage']}%)"
            )

    # Country distribution
    country_data = demographics.get("country", {})
    if country_data.get("available"):
        for i, entry in enumerate(country_data.get("distribution", [])[:15]):
            add_evidence(
                f"country_{entry['country'].lower().replace(' ', '_')}",
                entry["count"],
                "case",
                country_data.get("source_field", "occurcountry"),
                "filtered_count",
                f"Cases from {entry['country']}: {entry['count']} ({entry['percentage']}%)"
            )

    # === Reaction Evidence ===
    reactions = analysis_results.get("reactions", {})
    if reactions.get("available"):
        add_evidence(
            "total_reaction_rows", reactions.get("total_reaction_rows"),
            "reaction", reactions.get("source_field", ""),
            "count",
            "Total reaction records in the dataset"
        )
        add_evidence(
            "unique_reactions", reactions.get("unique_reactions"),
            "reaction", reactions.get("source_field", ""),
            "unique_count",
            "Number of unique reaction terms"
        )

        for i, rxn in enumerate(reactions.get("top_reactions", [])[:15]):
            add_evidence(
                f"top_reaction_{i+1}",
                rxn["count"],
                "reaction", reactions.get("source_field", ""),
                "frequency_count",
                f"Reaction '{rxn['reaction']}': {rxn['count']} occurrences ({rxn['percentage']}%)"
            )

        for i, rxn in enumerate(reactions.get("top_serious_reactions", [])[:10]):
            add_evidence(
                f"top_serious_reaction_{i+1}",
                rxn["count"],
                "reaction", reactions.get("source_field", ""),
                "frequency_count",
                f"Serious reaction '{rxn['reaction']}': {rxn['count']} occurrences"
            )

    # === Outcome Evidence ===
    outcomes = analysis_results.get("outcomes", {})
    if outcomes.get("available"):
        for entry in outcomes.get("distribution", []):
            add_evidence(
                f"outcome_{entry['outcome'].lower().replace('/', '_').replace(' ', '_')}",
                entry["count"],
                "reaction_outcome", outcomes.get("source_field", ""),
                "exploded_count",
                f"Outcome '{entry['outcome']}': {entry['count']} ({entry['percentage']}%)"
            )
        add_evidence(
            "fatal_cases_by_flag", outcomes.get("fatal_cases_by_seriousness_flag"),
            "case", "seriousnessdeath",
            "filtered_count",
            "Fatal cases identified via seriousness death flag"
        )

    # === Alert Evidence ===
    alerts = analysis_results.get("alerts", {})
    if alerts.get("available"):
        add_evidence(
            "alert_cases", alerts.get("alert_cases"),
            "case", alerts.get("source_field", "fulfillexpeditecriteria"),
            "filtered_count",
            "Cases meeting expedite criteria (15-day alerts)"
        )
        add_evidence(
            "alert_fatal", alerts.get("alert_fatal"),
            "case", "seriousnessdeath",
            "filtered_count",
            "Fatal cases among 15-day alert cases"
        )

    # === Trend Evidence ===
    trends = analysis_results.get("trends", {})
    if trends.get("available"):
        period = trends.get("reporting_period", {})
        add_evidence(
            "reporting_period_start", period.get("start"),
            "dataset", period.get("source_field", "report_date"),
            "min_date",
            "Start of reporting period (auto-determined)"
        )
        add_evidence(
            "reporting_period_end", period.get("end"),
            "dataset", period.get("source_field", "report_date"),
            "max_date",
            "End of reporting period (auto-determined)"
        )

        for obs in trends.get("observations", []):
            add_evidence(
                f"trend_observation_{evidence_counter}",
                obs,
                "dataset", period.get("source_field", "report_date"),
                "computed_trend",
                obs
            )

    # Build the complete store
    report_metadata = {
        "product": "Bisoprolol",
        "report_type": "PADER",
        "reporting_period": trends.get("reporting_period", {}),
        "dataset_file": dataset_metadata.get("file_name", ""),
        "total_rows": cases.get("total_rows"),
        "unique_cases": cases.get("unique_cases"),
    }

    return EvidenceStore(
        report_metadata=report_metadata,
        evidence_items=evidence_items,
        dataset_hash=dataset_metadata.get("dataset_hash", ""),
        analysis_version="1.0",
        generated_at=datetime.now().isoformat(),
    )
