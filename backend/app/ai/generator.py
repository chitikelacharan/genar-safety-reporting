"""
Report Section Generator Module

Generates individual PADER report sections using the LLM.
Each section receives a specific evidence packet through the context builder.

The generator orchestrates:
1. Context building (section-specific evidence packet)
2. Prompt assembly (system prompt + section prompt + context)
3. LLM generation
4. Response parsing
5. Section creation with claim references

If no LLM is available, falls back to deterministic template-based generation.
"""

from typing import Dict, Any, List, Optional
from ..evidence.models import EvidenceStore, GeneratedSection, GeneratedClaim
from .context_builder import build_section_context
from .prompts import get_section_prompt, get_system_prompt, SECTION_PROMPTS
from .provider import GeminiProvider
from datetime import datetime
import json


def generate_section(
    section_name: str,
    analysis_results: Dict[str, Any],
    evidence_store: EvidenceStore,
    provider: Optional[GeminiProvider] = None,
    case_listing: List[Dict] = None,
) -> GeneratedSection:
    """
    Generate a single report section.

    If an LLM provider is available, uses AI generation with evidence-based
    context. Otherwise, falls back to deterministic template generation.

    Args:
        section_name: Name of the section to generate.
        analysis_results: Complete analysis results.
        evidence_store: The evidence store.
        provider: Optional LLM provider.
        case_listing: Optional case listing data for case_index section.

    Returns:
        GeneratedSection with content, claims, and metadata.
    """
    # Build section-specific context
    context = build_section_context(
        section_name, analysis_results, evidence_store, case_listing
    )

    # Get section prompt template
    section_config = get_section_prompt(section_name)

    if provider and provider.is_available:
        return _generate_with_llm(
            section_name, section_config, context, provider
        )
    else:
        return _generate_deterministic(
            section_name, analysis_results, evidence_store, case_listing
        )


def _generate_with_llm(
    section_name: str,
    section_config: dict,
    context: str,
    provider: GeminiProvider,
) -> GeneratedSection:
    """Generate a section using the LLM."""
    system_prompt = get_system_prompt()
    user_prompt = f"{section_config['instruction']}\n\n---\n\nEVIDENCE PACKET:\n\n{context}"

    try:
        result = provider.generate(system_prompt, user_prompt)

        claims = [
            GeneratedClaim(text=c["text"], evidence_ids=c.get("evidence_ids", []))
            for c in result.get("claims", [])
        ]

        return GeneratedSection(
            section_id=section_name,
            section_name=_section_display_name(section_name),
            content=result.get("section_content", ""),
            claims=claims,
            warnings=result.get("warnings", []),
            validation_status="pending",
            review_status="pending",
            generated_at=datetime.now().isoformat(),
        )

    except Exception as e:
        # On LLM failure, fall back to deterministic
        section = _generate_deterministic(
            section_name, {}, None, None
        )
        section.warnings.append(f"LLM generation failed: {str(e)}. Used deterministic fallback.")
        return section


def _generate_deterministic(
    section_name: str,
    analysis_results: Dict[str, Any],
    evidence_store: Optional[EvidenceStore],
    case_listing: Optional[List[Dict]],
) -> GeneratedSection:
    """
    Generate a section using deterministic templates (no LLM).
    This is the fallback when no API key is available.
    """
    generators = {
        "reporting_period": _det_reporting_period,
        "narrative_summary": _det_narrative_summary,
        "summary_analysis": _det_summary_analysis,
        "reaction_analysis": _det_reaction_analysis,
        "alert_analysis": _det_alert_analysis,
        "trend_analysis": _det_trend_analysis,
        "history_of_actions": _det_history_of_actions,
        "case_index": _det_case_index,
    }

    gen = generators.get(section_name, _det_default)
    content, claims = gen(analysis_results, evidence_store, case_listing)

    return GeneratedSection(
        section_id=section_name,
        section_name=_section_display_name(section_name),
        content=content,
        claims=claims,
        warnings=["Generated using deterministic template (no LLM)"],
        validation_status="pending",
        review_status="pending",
        generated_at=datetime.now().isoformat(),
    )


def _section_display_name(section_name: str) -> str:
    """Convert section_name to display format."""
    names = {
        "reporting_period": "1. Reporting Period",
        "narrative_summary": "2. Narrative Summary and Analysis",
        "summary_analysis": "3. Summary Analysis of Cases",
        "reaction_analysis": "4. Reaction / Adverse Event Analysis",
        "alert_analysis": "5. Serious Cases / 15-Day Alerts",
        "trend_analysis": "6. Trends and Important Observations",
        "history_of_actions": "7. History of Actions",
        "case_index": "8. Case Index / Listing",
    }
    return names.get(section_name, section_name.replace("_", " ").title())


# === Deterministic template generators ===

def _det_reporting_period(results, evidence_store, case_listing):
    trends = results.get("trends", {})
    period = trends.get("reporting_period", {})

    content = f"""## 1. Reporting Period

| Field | Value |
|-------|-------|
| **Product** | Bisoprolol |
| **Report Type** | PADER (Periodic Adverse Drug Experience Report) |
| **Reporting Period** | {period.get('start', 'N/A')} to {period.get('end', 'N/A')} |
| **Data Cutoff** | {period.get('end', 'N/A')} |
| **Application Identifier** | Not supplied with dataset |

*The reporting period was automatically determined from the dataset's {period.get('source_field', 'date')} field.*
"""
    claims = [
        GeneratedClaim(text=f"Reporting period: {period.get('start')} to {period.get('end')}", evidence_ids=["E001"]),
    ]
    return content, claims


def _det_narrative_summary(results, evidence_store, case_listing):
    cases = results.get("cases", {})
    demographics = results.get("demographics", {})
    reactions = results.get("reactions", {})
    outcomes = results.get("outcomes", {})
    alerts = results.get("alerts", {})
    trends = results.get("trends", {})
    period = trends.get("reporting_period", {})

    top_rxns = reactions.get("top_reactions", [])[:5]
    rxn_list = ", ".join(f"{r['reaction']} ({r['count']})" for r in top_rxns)

    age_data = demographics.get("age_groups", {})
    age_summary = ""
    if age_data.get("available"):
        groups = age_data.get("groups", [])
        largest = max(groups, key=lambda g: g['count']) if groups else None
        if largest:
            age_summary = f"The largest age group was {largest['group']} with {largest['count']} cases ({largest['percentage']}%)."

    sex_data = demographics.get("sex", {})
    sex_summary = ""
    if sex_data.get("available"):
        dist = sex_data.get("distribution", [])
        sex_summary = ", ".join(f"{s['category']}: {s['count']} ({s['percentage']}%)" for s in dist)

    country_data = demographics.get("country", {})
    country_summary = ""
    if country_data.get("available"):
        top_countries = country_data.get("distribution", [])[:3]
        country_summary = ", ".join(f"{c['country']} ({c['count']})" for c in top_countries)

    content = f"""## 2. Narrative Summary and Analysis

During the reporting period ({period.get('start', 'N/A')} to {period.get('end', 'N/A')}), a total of **{cases.get('unique_cases')}** unique cases were received for Bisoprolol, comprising **{cases.get('total_rows')}** individual reaction records. [E002] Of these, **{cases.get('serious_cases')}** cases ({cases.get('serious_percentage')}%) were classified as serious and **{cases.get('non_serious_cases')}** case ({cases.get('non_serious_percentage')}%) was classified as non-serious. [E003][E004] A total of **{alerts.get('alert_cases', 'N/A')}** cases met the criteria for expedited reporting (15-day alerts). [E005]

The most frequently reported reactions were: {rxn_list}. These counts represent individual reaction-level records; one case may report multiple reactions. [E006] SOC-level analysis was not performed because the supplied dataset does not contain a System Organ Class field.

Regarding demographics, {age_summary} [E007] The sex distribution was: {sex_summary}. [E008] The top reporting countries were: {country_summary}. [E009] Country analysis uses the occurrence country field (`occurcountry`); the reporter country field is also available but was not merged to avoid ambiguity.

Among the seriousness criteria (which are not mutually exclusive), hospitalization was reported in {cases.get('seriousness_criteria', {}).get('Hospitalization', {}).get('count', 'N/A')} cases, life-threatening events in {cases.get('seriousness_criteria', {}).get('Life-threatening', {}).get('count', 'N/A')} cases, and death in {cases.get('seriousness_criteria', {}).get('Death', {}).get('count', 'N/A')} cases. Fatal outcomes were recorded for {outcomes.get('fatal_cases_by_seriousness_flag', 'N/A')} cases based on the seriousness death flag.

Expectedness was not evaluated in Version 0 because the required product label/CCDS was not supplied with the exercise dataset. No history-of-actions information was supplied for this exercise.
"""

    claims = [
        GeneratedClaim(text=f"{cases.get('unique_cases')} unique cases received", evidence_ids=["E002"]),
        GeneratedClaim(text=f"{cases.get('serious_cases')} serious cases", evidence_ids=["E003"]),
        GeneratedClaim(text=f"{cases.get('non_serious_cases')} non-serious case", evidence_ids=["E004"]),
    ]
    return content, claims


def _det_summary_analysis(results, evidence_store, case_listing):
    cases = results.get("cases", {})
    demographics = results.get("demographics", {})
    reactions = results.get("reactions", {})
    outcomes = results.get("outcomes", {})

    # Age table
    age_rows = ""
    age_data = demographics.get("age_groups", {})
    if age_data.get("available"):
        for g in age_data.get("groups", []):
            age_rows += f"| {g['group']} | {g['count']} | {g['percentage']}% |\n"

    # Sex table
    sex_rows = ""
    sex_data = demographics.get("sex", {})
    if sex_data.get("available"):
        for s in sex_data.get("distribution", []):
            sex_rows += f"| {s['category']} | {s['count']} | {s['percentage']}% |\n"

    # Country table (top 15)
    country_rows = ""
    country_data = demographics.get("country", {})
    if country_data.get("available"):
        for c in country_data.get("distribution", [])[:15]:
            country_rows += f"| {c['country']} | {c['count']} | {c['percentage']}% |\n"

    # Reaction table (top 15)
    rxn_rows = ""
    for r in reactions.get("top_reactions", [])[:15]:
        rxn_rows += f"| {r['reaction']} | {r['count']} | {r['percentage']}% |\n"

    # Outcome table
    outcome_rows = ""
    for o in outcomes.get("distribution", []):
        outcome_rows += f"| {o['outcome']} | {o['count']} | {o['percentage']}% |\n"

    # Seriousness criteria table
    seriousness_rows = ""
    for label, data in cases.get("seriousness_criteria", {}).items():
        seriousness_rows += f"| {label} | {data['count']} | {data['percentage']}% |\n"

    # Reporter table
    reporter_rows = ""
    reporter = demographics.get("reporter", {})
    if reporter.get("available"):
        for r in reporter.get("distribution", []):
            reporter_rows += f"| {r['qualification']} | {r['count']} | {r['percentage']}% |\n"

    content = f"""## 3. Summary Analysis of Cases

### Case Overview

| Metric | Count | Percentage |
|--------|-------|------------|
| Total unique cases | {cases.get('unique_cases')} | 100% |
| Serious cases | {cases.get('serious_cases')} | {cases.get('serious_percentage')}% |
| Non-serious cases | {cases.get('non_serious_cases')} | {cases.get('non_serious_percentage')}% |

### Seriousness Criteria (Not Mutually Exclusive)

| Criterion | Count | Percentage |
|-----------|-------|------------|
{seriousness_rows}
### Age Distribution

| Age Group | Count | Percentage |
|-----------|-------|------------|
{age_rows}
### Sex Distribution

| Sex | Count | Percentage |
|-----|-------|------------|
{sex_rows}
### Country Distribution

| Country | Count | Percentage |
|---------|-------|------------|
{country_rows}
### Top Reactions (Reaction-Level)

| Reaction (MedDRA PT) | Count | Percentage |
|----------------------|-------|------------|
{rxn_rows}
*Note: Reaction counts represent individual reaction records, not unique cases.*

### Outcome Distribution (Reaction-Level)

| Outcome | Count | Percentage |
|---------|-------|------------|
{outcome_rows}
*Note: Outcomes are counted per reaction record, exploded from comma-separated values.*

### Reporter Qualification

| Qualification | Count | Percentage |
|--------------|-------|------------|
{reporter_rows}"""

    claims = [
        GeneratedClaim(text=f"Total unique cases: {cases.get('unique_cases')}", evidence_ids=["E002"]),
    ]
    return content, claims


def _det_reaction_analysis(results, evidence_store, case_listing):
    reactions = results.get("reactions", {})

    rxn_rows = ""
    for r in reactions.get("top_reactions", [])[:25]:
        rxn_rows += f"| {r['reaction']} | {r['count']} | {r['percentage']}% |\n"

    serious_rows = ""
    for r in reactions.get("top_serious_reactions", [])[:15]:
        serious_rows += f"| {r['reaction']} | {r['count']} |\n"

    content = f"""## 4. Reaction / Adverse Event Analysis

A total of **{reactions.get('total_reaction_rows')}** reaction records were reported across **{reactions.get('unique_reactions')}** unique MedDRA Preferred Terms. Note that reaction counts represent individual reaction records; one case may report multiple reactions.

**SOC-level analysis was not performed because the supplied dataset does not contain a System Organ Class field.** MedDRA System Organ Class groupings were not inferred or invented.

### Top 25 Reported Reactions

| Reaction (MedDRA PT) | Count | Percentage |
|----------------------|-------|------------|
{rxn_rows}
### Top 15 Serious Reactions

| Reaction (MedDRA PT) | Count |
|----------------------|-------|
{serious_rows}"""

    claims = [
        GeneratedClaim(text=f"{reactions.get('total_reaction_rows')} reaction records", evidence_ids=[]),
    ]
    return content, claims


def _det_alert_analysis(results, evidence_store, case_listing):
    alerts = results.get("alerts", {})

    rxn_rows = ""
    for r in alerts.get("top_alert_reactions", [])[:15]:
        rxn_rows += f"| {r['reaction']} | {r['count']} |\n"

    outcome_rows = ""
    for o in alerts.get("alert_outcomes", []):
        outcome_rows += f"| {o['outcome']} | {o['count']} |\n"

    date_range = alerts.get("alert_date_range", {})

    content = f"""## 5. Serious Cases / 15-Day Alerts

A total of **{alerts.get('alert_cases')}** cases ({alerts.get('alert_percentage')}%) met the expedited reporting criteria (15-day alerts). Of these, **{alerts.get('alert_serious')}** were classified as serious, and **{alerts.get('alert_fatal')}** were associated with a fatal outcome based on the seriousness death flag.

Alert cases were received between {date_range.get('earliest', 'N/A')} and {date_range.get('latest', 'N/A')}.

**Expectedness was not evaluated** in Version 0 because the required product label/CCDS was not supplied with the exercise dataset.

### Top Reactions in Alert Cases

| Reaction | Count |
|----------|-------|
{rxn_rows}
### Outcome Distribution for Alert Cases

| Outcome | Count |
|---------|-------|
{outcome_rows}"""

    claims = [
        GeneratedClaim(text=f"{alerts.get('alert_cases')} alert cases", evidence_ids=[]),
    ]
    return content, claims


def _det_trend_analysis(results, evidence_store, case_listing):
    trends = results.get("trends", {})
    monthly = trends.get("monthly_cases", [])

    monthly_rows = ""
    for m in monthly:
        monthly_rows += f"| {m['month']} | {m['total']} | {m['serious']} | {m['non_serious']} |\n"

    observations = trends.get("observations", [])
    obs_text = "\n".join(f"- {obs}" for obs in observations)

    content = f"""## 6. Trends and Important Observations

### Monthly Case Volume

| Month | Total | Serious | Non-Serious |
|-------|-------|---------|-------------|
{monthly_rows}
### Observations

{obs_text}

*Note: {trends.get('note', 'Trend observations are numerical patterns only and do not represent confirmed safety signals.')}*
"""

    claims = [GeneratedClaim(text=obs, evidence_ids=[]) for obs in observations]
    return content, claims


def _det_history_of_actions(results, evidence_store, case_listing):
    content = """## 7. History of Actions

No history-of-actions information was supplied for this exercise. No labeling changes, regulatory communications, safety studies, risk minimization measures, or regulatory decisions are available for inclusion in this section.
"""
    return content, []


def _det_case_index(results, evidence_store, case_listing):
    case_listing = case_listing or []

    rows = ""
    for c in case_listing[:50]:
        rows += (
            f"| {c.get('case_id', '')} | {c.get('reaction', '')} | "
            f"{c.get('serious', '')} | {c.get('report_date', '')} | "
            f"{c.get('country', '')} | {c.get('outcome', '')} |\n"
        )

    content = f"""## 8. Case Index / Listing

The following table lists individual cases to allow aggregate information to be traced back to individual reports.

| Case ID | Reaction | Seriousness | Report Date | Country | Outcome |
|---------|----------|-------------|-------------|---------|---------|
{rows}
*Showing first 50 of {len(case_listing)} cases.*
"""
    return content, []


def _det_default(results, evidence_store, case_listing):
    return "Section content not available.", []


def generate_all_sections(
    analysis_results: Dict[str, Any],
    evidence_store: EvidenceStore,
    provider: Optional[GeminiProvider] = None,
    case_listing: List[Dict] = None,
) -> List[GeneratedSection]:
    """
    Generate all report sections.

    Args:
        analysis_results: Complete analysis results.
        evidence_store: The evidence store.
        provider: Optional LLM provider.
        case_listing: Optional case listing data.

    Returns:
        List of GeneratedSection objects.
    """
    section_order = [
        "reporting_period",
        "narrative_summary",
        "summary_analysis",
        "reaction_analysis",
        "alert_analysis",
        "trend_analysis",
        "history_of_actions",
        "case_index",
    ]

    sections = []
    for section_name in section_order:
        section = generate_section(
            section_name, analysis_results, evidence_store, provider, case_listing
        )
        sections.append(section)

    return sections
