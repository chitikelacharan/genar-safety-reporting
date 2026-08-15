"""
GenAR Configuration Module

Centralized configuration using environment variables and sensible defaults.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LLM Configuration
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    llm_model: str = Field(default="gemini-2.0-flash", alias="LLM_MODEL")

    # Dataset Configuration
    dataset_path: str = Field(
        default="../data/Bisoprolol_icsr_sample_1068rows.xlsx",
        alias="DATASET_PATH"
    )

    # Server Configuration
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    debug: bool = Field(default=True, alias="DEBUG")

    # Report Output
    report_output_dir: str = Field(
        default="../generated_reports",
        alias="REPORT_OUTPUT_DIR"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


# Age group configuration — easily adjustable
AGE_BINS = [0, 17, 30, 45, 60, 75, 200]
AGE_LABELS = ["0-17", "18-30", "31-45", "46-60", "61-75", "76+"]

# Required columns — the system will fail if these are missing
REQUIRED_COLUMNS = [
    "safetyreportid",
    "serious",
    "receivedate",
    "patient_reaction_reactionmeddrapt",
]

# Optional columns — missing ones won't crash the system
OPTIONAL_COLUMNS = [
    "safetyreportversion",
    "primarysourcecountry",
    "occurcountry",
    "transmissiondate",
    "reporttype",
    "seriousnessdeath",
    "seriousnesslifethreatening",
    "seriousnesshospitalization",
    "seriousnessdisabling",
    "seriousnesscongenitalanomali",
    "seriousnessother",
    "receiptdate",
    "fulfillexpeditecriteria",
    "companynumb",
    "primarysource_reportercountry",
    "primarysource_qualification",
    "sender_sendertype",
    "sender_senderorganization",
    "receiver_receivertype",
    "receiver_receiverorganization",
    "patient_patientonsetage",
    "patient_patientonsetageunit",
    "patient_patientsex",
    "patient_reaction_reactionmeddraversionpt",
    "patient_reaction_reactionoutcome",
    "patient_drug_drugcharacterization",
    "patient_drug_medicinalproduct",
    "patient_drug_drugindication",
    "patient_drug_actiondrug",
    "patient_drug_activesubstance_activesubstancename",
    "patient_summary_narrativeincludeclinical",
    "drugs",
    "report_date",
    "patient_patientweight",
    "patient_patientagegroup",
    "duplicate",
    "authoritynumb",
]

# Seriousness criteria columns
SERIOUSNESS_CRITERIA = {
    "seriousnessdeath": "Death",
    "seriousnesslifethreatening": "Life-threatening",
    "seriousnesshospitalization": "Hospitalization",
    "seriousnessdisabling": "Disability",
    "seriousnesscongenitalanomali": "Congenital anomaly",
    "seriousnessother": "Other medically important",
}

# Outcome categories (for normalization)
OUTCOME_CATEGORIES = {
    "recovered/resolved": "Recovered/Resolved",
    "recovering/resolving": "Recovering/Resolving",
    "not recovered/not resolved/ongoing": "Not Recovered/Not Resolved",
    "recovered/resolved with sequelae": "Recovered with Sequelae",
    "fatal": "Fatal",
    "unknown": "Unknown",
}

# Unsupported wording patterns to flag in AI output
UNSUPPORTED_WORDING_PATTERNS = [
    "confirmed safety signal",
    "proven",
    "caused by",
    "definitely caused",
    "no safety concerns",
    "safe",
    "unsafe",
    "established causal",
    "causal relationship confirmed",
    "no risk",
]

# Report type configuration — supports future expansion
REPORT_TYPES = {
    "PADER": {
        "name": "Periodic Adverse Drug Experience Report",
        "sections": [
            "reporting_period",
            "narrative_summary",
            "summary_analysis",
            "reaction_analysis",
            "alert_analysis",
            "trend_analysis",
            "history_of_actions",
            "case_index",
        ],
    }
}


def get_settings() -> Settings:
    """Get application settings singleton."""
    return Settings()
