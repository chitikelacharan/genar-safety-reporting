# GenAR Version 1 — Modular Architecture & Regulatory Expansion Design

## 1. Vision & Architectural Evolution

GenAR Version 0 demonstrates a working, end-to-end prototype for PADER generation with deterministic Python analytics, traceable evidence objects, controlled LLM summarization, claim validation, and human review.

Version 1 scales this prototype into an enterprise pharmacovigilance intelligence platform supporting multiple regulatory report archetypes (**PADER**, **PSUR / PBRER**, **DSUR**, and **CSR**).

---

## 2. Core Architectural Upgrades

### A. Modular Analytics Pipeline
```
               ┌─────────────────────────────────────────┐
               │         Data Ingestion & Store          │
               └────────────────────┬────────────────────┘
                                    │
       ┌────────────────────────────┼────────────────────────────┐
       ▼                            ▼                            ▼
┌──────────────┐             ┌──────────────┐             ┌──────────────┐
│ Case Stats   │             │ MedDRA SOC   │             │ CCDS Label   │
│ (Core ICSR)  │             │ Hierarchy    │             │ Matcher      │
└──────┬───────┘             └──────┬───────┘             └──────┬───────┘
       │                            │                            │
       └────────────────────────────┼────────────────────────────┘
                                    │
                                    ▼
               ┌─────────────────────────────────────────┐
               │    Unified Traceable Evidence Store     │
               └────────────────────┬────────────────────┘
                                    │
                                    ▼
               ┌─────────────────────────────────────────┐
               │     DAG Section Dependency Engine       │
               └─────────────────────────────────────────┘
```

### B. Configuration-Driven Report Templates
```yaml
report_type: PSUR
version: "1.0"
jurisdiction: EMA_ICH_E2C_R2
sections:
  - id: executive_summary
    title: "1. Executive Summary"
    dependencies: [cases_summary, reaction_analysis, benefit_risk]
    context_template: templates/psur_executive.j2
  - id: summary_tabulations
    title: "2. Summary Tabulations of Serious Adverse Events"
    dependencies: [meddra_soc_rollup, exposure_data]
    format: tables
```

### C. MedDRA & CCDS Integration
1. **MedDRA API Integration**: Dynamic lookup converting Preferred Terms (PT) into Primary System Organ Class (SOC) groupings.
2. **Deterministic Label Matching**: Ingestion of CCDS/USPI documents to classify adverse events as *Labelled (Expected)* or *Unlabelled (Unexpected)* without statistical guesswork.

### D. Multi-Turn Human Review & Section Regeneration
- Fine-grained prompt parameter tuning per section.
- Diff viewer showing revisions between generated draft versions.
- Granular reviewer audit trails (who approved what sentence and when).

---

## 3. Implementation Roadmap

| Milestone | Deliverables | Target |
|-----------|--------------|--------|
| **Phase 1: Config Engine** | YAML schema parser, Section DAG resolver | Sprint 1 |
| **Phase 2: Regulatory Expansion** | PSUR and DSUR prompt & table templates | Sprint 2 |
| **Phase 3: Knowledge Connectors** | MedDRA MSSO hierarchy & CCDS parser | Sprint 3 |
| **Phase 4: Compliance & Security** | 21 CFR Part 11 audit logging & RBAC | Sprint 4 |
