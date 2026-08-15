# GenAR Version 1 System Design & Future Evolution

## 1. Executive Summary

GenAR Version 0 establishes the fundamental pipeline for deterministic safety analytics, evidence store generation, controlled LLM reasoning, claim validation, and human review for PADER regulatory reports.

Version 1 evolves this foundation into a multi-format, multi-regulatory jurisdiction platform supporting **PADER (FDA)**, **PSUR / PBRER (EMA / ICH E2C(R2))**, **DSUR (ICH E2F)**, and **CSR (Clinical Study Reports)** through configuration-driven modular architecture.

---

## 2. Key Capabilities in Version 1

```
                                  ┌────────────────────────┐
                                  │ Configuration Registry │
                                  │ (YAML Report Schemas)  │
                                  └───────────┬────────────┘
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    ▼                         ▼                         ▼
         ┌─────────────────────┐   ┌─────────────────────┐   ┌─────────────────────┐
         │     FDA PADER       │   │    EMA/ICH PSUR     │   │     ICH DSUR        │
         │  (Post-Marketing)   │   │  (Benefit-Risk)     │   │   (Development)     │
         └─────────────────────┘   └─────────────────────┘   └─────────────────────┘
```

### 1. Section Dependency DAG (Directed Acyclic Graph)
- Implement dynamic dependency resolution where downstream sections (e.g., *Benefit-Risk Assessment*) depend on the outputs and approved evidence of upstream analytical sections (e.g., *Reaction Analysis*, *Exposure Data*).
- Automatic cache invalidation: Re-running or flagging an upstream section automatically flags downstream dependent sections for review.

### 2. Multi-Format Configuration Architecture
- Define report schemas via declarative YAML files:
```yaml
report_type: PSUR
regulatory_framework: ICH_E2C_R2
sections:
  executive_summary:
    required_analyses: [case_counts, exposure_estimates, benefit_risk]
    llm_prompt_template: prompts/psur_executive_summary.j2
  cumulative_reactions:
    required_analyses: [reactions, serious_reactions, soc_stratification]
    validation_rules: [strict_number_match, soc_consistency]
```

### 3. CCDS / Product Label Ingestion & Automated Expectedness
- Ingest approved Company Core Data Sheet (CCDS) or USPI (US Package Insert) in structured format.
- Deterministic Expectedness Matcher:
  - Exact & fuzzy MedDRA PT matching against labelled terms.
  - Automatically classify reactions as **Labelled (Expected)** or **Unlabelled (Unexpected)** without relying on LLM hallucination.

### 4. MedDRA SOC Hierarchy Integration
- Integrate official MedDRA dictionary lookups (PT → HLT → HLGT → SOC) for full System Organ Class tabulations required in PSUR/PBRER submissions.

### 5. Multi-User Audit Trail & 21 CFR Part 11 Compliance
- SQLite / PostgreSQL persistent database storage with cryptographic audit logging.
- Role-Based Access Control (RBAC): Author, Reviewer, Medical Director, Qualified Person for Pharmacovigilance (QPPV).
- Electronic signatures with timestamping and version freeze.

### 6. Interactive Claim-to-Case Drill Down UI
- Click any claim in the generated narrative to view the exact Evidence ID, mathematical formula, source column, and drill down to inspect individual anonymized case rows.
