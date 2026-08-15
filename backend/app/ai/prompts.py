"""
AI Prompt Templates Module

Section-specific prompt templates for controlled LLM generation.
Each section receives only the evidence it needs — never the raw CSV.

IMPORTANT: The LLM is used only for:
- Controlled interpretation and summarization
- Selecting useful observations
- Generating neutral regulatory-style prose
- Generating individual report sections

The LLM is NOT used for:
- Counting, deduplication, percentages, grouping
- Any primary statistical computation
"""

# Global system prompt — sent with every LLM call
SYSTEM_PROMPT = """You are generating one section of a pharmaceutical safety reporting document (PADER — Periodic Adverse Drug Experience Report).

You MUST use only the evidence supplied in the context packet below.

You MUST NOT:
- Invent numbers or statistics
- Calculate numbers yourself — all numbers are pre-computed and supplied
- Invent patient information or case narratives
- Infer causality between the drug and adverse events
- Invent safety signals or claim events are "confirmed signals"
- Invent regulatory actions or labeling changes
- Infer expectedness (labelled/unlabelled) — no product label was supplied
- Infer System Organ Class (SOC) — the dataset does not contain SOC data
- Invent missing data or fill gaps with assumptions
- State that the product is "safe" or "unsafe"
- Use phrases like "no safety concerns" unless evidence explicitly supports it

If information is unavailable, explicitly state that it is unavailable or outside Version 0 scope.

Use neutral, factual, regulatory-style language throughout.

Every numerical statement must correspond to an approved evidence item. Reference evidence IDs in square brackets (e.g., [E001]) after each major numerical claim.

Do not turn a numerical observation into a medical conclusion.

Your output MUST be valid JSON with this structure:
{
  "section_content": "The markdown-formatted section text",
  "claims": [
    {"text": "The specific claim text", "evidence_ids": ["E001"]}
  ],
  "warnings": ["Any concerns about the evidence or generation"]
}
"""


# Section-specific prompt templates
SECTION_PROMPTS = {
    "reporting_period": {
        "instruction": """Generate the "Reporting Period" section of a PADER report.

Include:
- Product name
- Report type (PADER)
- Reporting period (start and end dates)
- Data cutoff date
- Note that no application identifier was supplied with the dataset

Use the supplied evidence to fill in all values. Do not invent dates or identifiers.""",
        "required_evidence": ["reporting_period", "report_metadata"],
    },

    "narrative_summary": {
        "instruction": """Generate the "Narrative Summary and Analysis" section of a PADER report.

This is the main analytical section. Summarize:
- Total cases received during the reporting period
- Serious vs non-serious case breakdown
- 15-day alert cases
- Major reported reactions (top 5-10)
- Most common serious reactions
- Key demographic patterns (age, sex)
- Geographic distribution
- Outcome overview
- Supported numerical observations from trend analysis

Write 3-5 paragraphs of regulatory-style narrative. Reference evidence IDs for every numerical claim.

Do NOT make safety conclusions. Present the data objectively.""",
        "required_evidence": [
            "case_counts", "demographics", "reactions",
            "outcomes", "alerts", "trends"
        ],
    },

    "summary_analysis": {
        "instruction": """Generate the "Summary Analysis of Cases" section of a PADER report.

Present a structured tabular summary covering:
- Total cases, serious/non-serious breakdown
- Age group distribution (use the supplied age buckets)
- Sex distribution
- Country distribution (top countries)
- Top reported reactions
- Seriousness criteria breakdown
- Outcome distribution
- Reporter type if available
- Product indication if available

Use markdown tables where appropriate. Reference evidence IDs.
Only include fields that are supported by the supplied data.""",
        "required_evidence": [
            "case_counts", "demographics", "reactions",
            "outcomes", "reporter",
        ],
    },

    "reaction_analysis": {
        "instruction": """Generate the "Reaction / Adverse Event Analysis" section of a PADER report.

Include:
- Most common reactions overall (from reaction-level analysis)
- Most common serious reactions
- Note the distinction between reaction counts and case counts
- Any notable patterns in reactions over time (from trend data)
- Reactions by sex if available

IMPORTANT: State explicitly that SOC-level analysis was not performed because
the supplied dataset does not contain a System Organ Class field.

Do NOT invent SOC groupings. Do NOT classify reactions into organ systems.""",
        "required_evidence": ["reactions", "trends"],
    },

    "alert_analysis": {
        "instruction": """Generate the "Serious Cases / 15-Day Alerts" section of a PADER report.

Include:
- Total number of cases meeting expedite criteria
- Seriousness breakdown of alert cases
- Fatal cases among alerts
- Top reactions in alert cases
- Outcome distribution for alert cases
- Date range of alert cases
- Sample case listing (case IDs, key details)

State explicitly that expectedness was not evaluated because
no product label/CCDS was supplied with the dataset.

Do NOT invent case narratives. Present only supplied data.""",
        "required_evidence": ["alerts", "case_counts"],
    },

    "trend_analysis": {
        "instruction": """Generate the "Trends and Important Observations" section of a PADER report.

Present:
- Monthly case volume trends
- Monthly serious vs non-serious patterns
- Any notable changes in reporting volume
- Country distribution changes if notable

CRITICAL: Present only numerical observations. A trend in reporting
does NOT equal a safety signal.

GOOD example: "Reports of Reaction X increased from 12 in January to 31 in March."
BAD example: "Reaction X is a confirmed emerging safety signal."

Use neutral language. Do not claim trends indicate drug risk changes.""",
        "required_evidence": ["trends"],
    },

    "history_of_actions": {
        "instruction": """Generate the "History of Actions" section of a PADER report.

IMPORTANT: No history-of-actions information was supplied for this exercise.

You must state:
"No history-of-actions information was supplied for this exercise. No labeling changes, regulatory communications, safety studies, risk minimization measures, or regulatory decisions are available for inclusion in this section."

Do NOT invent any regulatory actions, labeling changes, or safety measures.""",
        "required_evidence": [],
    },

    "case_index": {
        "instruction": """Generate a "Case Index / Listing" section for a PADER report.

Create a markdown table listing cases with:
- Case ID (safetyreportid)
- Reaction(s)
- Seriousness
- Reporting date
- Country
- Outcome

This listing allows aggregate information to be traced back to individual cases.
Include the first 50 cases from the supplied case listing data.

Do NOT invent case details. Use only supplied data.""",
        "required_evidence": ["case_listing"],
    },
}


def get_section_prompt(section_name: str) -> dict:
    """Get the prompt template for a specific section."""
    if section_name not in SECTION_PROMPTS:
        raise ValueError(f"Unknown section: {section_name}. Available: {list(SECTION_PROMPTS.keys())}")
    return SECTION_PROMPTS[section_name]


def get_system_prompt() -> str:
    """Get the global system prompt."""
    return SYSTEM_PROMPT
