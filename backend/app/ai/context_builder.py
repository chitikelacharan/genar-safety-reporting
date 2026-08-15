"""
Context Builder Module

Builds section-specific evidence packets for the LLM.
Each section receives ONLY the evidence it needs — the raw CSV
is NEVER sent to the LLM.

This is a core component of the context engineering approach:
the LLM receives pre-computed, validated results and generates
controlled narrative from them.
"""

from typing import Dict, Any, List
from ..evidence.models import EvidenceStore
import json


def build_section_context(
    section_name: str,
    analysis_results: Dict[str, Any],
    evidence_store: EvidenceStore,
    case_listing: List[Dict] = None,
) -> str:
    """
    Build a section-specific evidence packet for the LLM.

    Args:
        section_name: The report section to build context for.
        analysis_results: Complete analysis results.
        evidence_store: The evidence store with traceable items.
        case_listing: Optional case listing data for case_index section.

    Returns:
        Formatted context string containing only relevant evidence.
    """
    builders = {
        "reporting_period": _build_reporting_period_context,
        "narrative_summary": _build_narrative_summary_context,
        "summary_analysis": _build_summary_analysis_context,
        "reaction_analysis": _build_reaction_analysis_context,
        "alert_analysis": _build_alert_analysis_context,
        "trend_analysis": _build_trend_analysis_context,
        "history_of_actions": _build_history_of_actions_context,
        "case_index": _build_case_index_context,
    }

    builder = builders.get(section_name)
    if builder is None:
        raise ValueError(f"No context builder for section: {section_name}")

    if section_name == "case_index":
        return builder(analysis_results, evidence_store, case_listing)
    return builder(analysis_results, evidence_store)


# Alias for backward/convenience compatibility
build_context_packet = build_section_context



def _format_evidence_refs(evidence_store: EvidenceStore, metrics: List[str]) -> str:
    """Format evidence references for specific metrics."""
    refs = []
    for item in evidence_store.evidence_items:
        if item.metric in metrics:
            refs.append(f"  [{item.evidence_id}] {item.metric} = {item.value}")
    return "\n".join(refs) if refs else "  No matching evidence items"


def _build_reporting_period_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    trends = results.get("trends", {})
    period = trends.get("reporting_period", {})

    return f"""SECTION: Reporting Period

APPROVED ANALYSIS RESULTS:

Product: Bisoprolol
Report Type: PADER (Periodic Adverse Drug Experience Report)
Reporting Period Start: {period.get('start', 'Not determined')}
Reporting Period End: {period.get('end', 'Not determined')}
Data Cutoff: {period.get('end', 'Not determined')}
Source Field: {period.get('source_field', 'report_date')}
Application Identifier: Not supplied with dataset

EVIDENCE REFERENCES:
{_format_evidence_refs(evidence_store, ['reporting_period_start', 'reporting_period_end'])}

RULES:
1. Use only supplied evidence.
2. Do not invent application identifiers.
3. State that no application identifier was supplied."""


def _build_narrative_summary_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    cases = results.get("cases", {})
    demographics = results.get("demographics", {})
    reactions = results.get("reactions", {})
    outcomes = results.get("outcomes", {})
    alerts = results.get("alerts", {})
    trends = results.get("trends", {})
    period = trends.get("reporting_period", {})

    # Build compact age summary
    age_summary = ""
    age_data = demographics.get("age_groups", {})
    if age_data.get("available"):
        groups = age_data.get("groups", [])
        age_summary = "\n".join(
            f"  {g['group']}: {g['count']} ({g['percentage']}%)" for g in groups
        )

    # Build compact sex summary
    sex_summary = ""
    sex_data = demographics.get("sex", {})
    if sex_data.get("available"):
        sex_summary = "\n".join(
            f"  {s['category']}: {s['count']} ({s['percentage']}%)"
            for s in sex_data.get("distribution", [])
        )

    # Build compact country summary (top 10)
    country_summary = ""
    country_data = demographics.get("country", {})
    if country_data.get("available"):
        country_summary = "\n".join(
            f"  {c['country']}: {c['count']} ({c['percentage']}%)"
            for c in country_data.get("distribution", [])[:10]
        )

    # Top reactions (top 10)
    top_rxn = "\n".join(
        f"  {r['reaction']}: {r['count']} ({r['percentage']}%)"
        for r in reactions.get("top_reactions", [])[:10]
    )

    # Top serious reactions (top 10)
    top_serious = "\n".join(
        f"  {r['reaction']}: {r['count']}"
        for r in reactions.get("top_serious_reactions", [])[:10]
    )

    # Outcome summary
    outcome_summary = "\n".join(
        f"  {o['outcome']}: {o['count']} ({o['percentage']}%)"
        for o in outcomes.get("distribution", [])
    )

    # Trend observations
    trend_obs = "\n".join(
        f"  - {obs}" for obs in trends.get("observations", [])
    )

    return f"""SECTION: Narrative Summary and Analysis

REPORTING PERIOD: {period.get('start', 'N/A')} to {period.get('end', 'N/A')}

APPROVED ANALYSIS RESULTS:

Total unique cases: {cases.get('unique_cases')}
Total rows (reaction records): {cases.get('total_rows')}
Serious cases: {cases.get('serious_cases')} ({cases.get('serious_percentage')}%)
Non-serious cases: {cases.get('non_serious_cases')} ({cases.get('non_serious_percentage')}%)
Multi-reaction cases: {cases.get('multi_reaction_cases')}
Alert cases (expedite criteria): {alerts.get('alert_cases', 'N/A')}
Fatal cases (seriousness death flag): {outcomes.get('fatal_cases_by_seriousness_flag', 'N/A')}

SERIOUSNESS CRITERIA (not mutually exclusive):
{json.dumps(cases.get('seriousness_criteria', {}), indent=2)}

TOP 10 REACTIONS (reaction-level counts):
{top_rxn}

TOP 10 SERIOUS REACTIONS:
{top_serious}

AGE DISTRIBUTION (case-level):
{age_summary}

SEX DISTRIBUTION (case-level):
{sex_summary}

COUNTRY DISTRIBUTION (case-level, top 10):
{country_summary}

OUTCOMES (reaction-level, exploded):
{outcome_summary}

TREND OBSERVATIONS:
{trend_obs}

EVIDENCE REFERENCES:
{_format_evidence_refs(evidence_store, [
    'total_unique_cases', 'serious_cases', 'non_serious_cases',
    'serious_percentage', 'alert_cases'
])}

RULES:
1. Use only supplied evidence.
2. Do not invent facts or numbers.
3. Do not perform arithmetic — all numbers are pre-computed.
4. Do not infer causality.
5. Do not infer expectedness.
6. Do not infer SOC.
7. Do not invent regulatory actions.
8. Use neutral regulatory language.
9. Reference evidence IDs [EXXX] for major numerical claims."""


def _build_summary_analysis_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    cases = results.get("cases", {})
    demographics = results.get("demographics", {})
    reactions = results.get("reactions", {})
    outcomes = results.get("outcomes", {})
    reporter = demographics.get("reporter", {})

    return f"""SECTION: Summary Analysis of Cases

APPROVED DATA FOR TABLES:

CASE OVERVIEW:
  Total cases: {cases.get('unique_cases')}
  Serious: {cases.get('serious_cases')} ({cases.get('serious_percentage')}%)
  Non-serious: {cases.get('non_serious_cases')} ({cases.get('non_serious_percentage')}%)

AGE GROUPS:
{json.dumps(demographics.get('age_groups', {}).get('groups', []), indent=2)}

SEX DISTRIBUTION:
{json.dumps(demographics.get('sex', {}).get('distribution', []), indent=2)}

COUNTRY DISTRIBUTION (all):
{json.dumps(demographics.get('country', {}).get('distribution', []), indent=2)}

TOP REACTIONS:
{json.dumps(reactions.get('top_reactions', [])[:15], indent=2)}

SERIOUSNESS CRITERIA:
{json.dumps(cases.get('seriousness_criteria', {}), indent=2)}

OUTCOMES:
{json.dumps(outcomes.get('distribution', []), indent=2)}

REPORTER QUALIFICATION:
{json.dumps(reporter.get('distribution', []), indent=2)}

RULES:
1. Present data in markdown tables.
2. Only include fields supported by supplied data.
3. Reference evidence IDs.
4. Do not add fields not present in the data."""


def _build_reaction_analysis_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    reactions = results.get("reactions", {})
    trends = results.get("trends", {})

    return f"""SECTION: Reaction / Adverse Event Analysis

REACTION DATA:
  Total reaction rows: {reactions.get('total_reaction_rows')}
  Unique reactions: {reactions.get('unique_reactions')}
  SOC note: {reactions.get('soc_note', '')}
  Reaction vs case note: {reactions.get('note_reaction_vs_case', '')}

TOP 25 REACTIONS:
{json.dumps(reactions.get('top_reactions', []), indent=2)}

TOP 15 SERIOUS REACTIONS:
{json.dumps(reactions.get('top_serious_reactions', [])[:15], indent=2)}

REACTIONS BY SEX (top 10 each):
{json.dumps(results.get('reactions_by_demographics', {}).get('by_sex', {}), indent=2)}

TOP REACTIONS BY MONTH (top 5 per month):
{json.dumps(dict(list(trends.get('top_reactions_by_month', {}).items())[:6]), indent=2)}

RULES:
1. State that SOC analysis was NOT performed.
2. Do not invent SOC groupings.
3. Distinguish reaction counts from case counts.
4. Reference evidence IDs."""


def _build_alert_analysis_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    alerts = results.get("alerts", {})
    cases = results.get("cases", {})

    return f"""SECTION: Serious Cases / 15-Day Alerts

ALERT DATA:
  Alert cases: {alerts.get('alert_cases')}
  Alert percentage: {alerts.get('alert_percentage')}%
  Alert serious: {alerts.get('alert_serious')}
  Alert fatal: {alerts.get('alert_fatal')}
  Date range: {json.dumps(alerts.get('alert_date_range', {}))}
  
  Total cases: {cases.get('unique_cases')}
  Serious cases: {cases.get('serious_cases')}

TOP ALERT REACTIONS:
{json.dumps(alerts.get('top_alert_reactions', []), indent=2)}

ALERT OUTCOMES:
{json.dumps(alerts.get('alert_outcomes', []), indent=2)}

SAMPLE ALERT CASES:
{json.dumps(alerts.get('alert_case_sample', []), indent=2)}

EXPECTEDNESS NOTE:
{alerts.get('expectedness_note', '')}

RULES:
1. State that expectedness was NOT evaluated.
2. Do not invent case narratives.
3. Reference evidence IDs.
4. Present data objectively."""


def _build_trend_analysis_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    trends = results.get("trends", {})

    return f"""SECTION: Trends and Important Observations

MONTHLY CASE DATA:
{json.dumps(trends.get('monthly_cases', []), indent=2)}

MONTHLY REACTION COUNTS:
{json.dumps(trends.get('monthly_reactions', []), indent=2)}

COUNTRY TRENDS (top 5 per month, first 6 months):
{json.dumps(dict(list(trends.get('country_trends', {}).items())[:6]), indent=2)}

COMPUTED OBSERVATIONS:
{json.dumps(trends.get('observations', []), indent=2)}

TREND NOTE:
{trends.get('note', '')}

RULES:
1. Present ONLY numerical observations.
2. TREND ≠ SAFETY SIGNAL.
3. Do not claim trends indicate drug risk changes.
4. Use language like "reporting volume increased" not "risk increased".
5. Reference evidence IDs."""


def _build_history_of_actions_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore
) -> str:
    return """SECTION: History of Actions

DATA AVAILABLE: None

No history-of-actions information was supplied for this exercise.

RULES:
1. State that no information was supplied.
2. Do NOT invent regulatory actions.
3. Do NOT invent labeling changes.
4. Do NOT invent safety studies."""


def _build_case_index_context(
    results: Dict[str, Any],
    evidence_store: EvidenceStore,
    case_listing: List[Dict] = None,
) -> str:
    if case_listing is None:
        case_listing = []

    return f"""SECTION: Case Index / Listing

CASE DATA (first 50 cases):
{json.dumps(case_listing[:50], indent=2)}

RULES:
1. Create a markdown table with columns: Case ID, Reaction, Seriousness, Report Date, Country, Outcome
2. Use only supplied data.
3. Do not invent case details."""
