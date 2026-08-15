# GenAR System Architecture

## Overview

The GenAR system is designed for automated, trustworthy, and regulatory-grade safety reporting. It transforms raw pharmaceutical ICSR (Individual Case Safety Report) datasets into verified PADER-style reports using a strict **Deterministic Python + Grounded AI** pipeline.

```
                         ┌─────────────────────────┐
                         │   ICSR Safety Dataset   │
                         │    (CSV/XLSX Input)     │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │  Data Ingestion Layer   │
                         │  • Schema Detection     │
                         │  • Mandatory Validation │
                         │  • Normalization        │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │ Case / Reaction Modeling│
                         │ • Case DF (1,024 cases) │
                         │ • Reaction DF(1,068 rows)│
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │  Deterministic Analysis │
                         │  (Pure Python + Pandas) │
                         │  • Deduplication/Counts │
                         │  • Seriousness Criteria │
                         │  • Bucketed Age/Sex/Geo │
                         │  • Reactions & Outcomes │
                         │  • 15-Day Alert Flags   │
                         │  • Monthly Trends       │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │     Evidence Store      │
                         │  • Structured E001..E080│
                         │  • Traceability Metadata│
                         │  • Dataset SHA256 Hash  │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │     Context Builder     │
                         │  • Section-specific PKT │
                         │  • Strict Exclusions    │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │  Controlled LLM Engine  │
                         │  • Section Prompts      │
                         │  • JSON Structured Out  │
                         │  • Fallback to Determin.│
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │   AI Output Validator   │
                         │  • Exact Number Match   │
                         │  • % Tolerance Checking │
                         │  • Evidence ID Linking  │
                         │  • Unsupported Term Flg │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │  Human Review Workflow  │
                         │  • Approve / Flag / Note│
                         │  • Section Regeneration │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │   Final Report Engine   │
                         │  • PADER Markdown       │
                         │  • Styled HTML Document │
                         │  • ReportLab PDF Export │
                         └─────────────────────────┘
```

## Architectural Components

### 1. Data Ingestion & Case Modeling
- Detects dataset schema, ensures mandatory columns (`safetyreportid`, `serious`, `receivedate`, `patient_reaction_reactionmeddrapt`).
- Distinguishes **Case-Level** (`safetyreportid` unique records = 1,024) from **Reaction-Level** (all reaction records = 1,068).
- Multi-reaction cases (41 cases with >1 reaction) are maintained accurately without duplicate case over-counting.

### 2. Deterministic Analytics Engine
- All math, aggregation, date ranges, grouping, and percentages are computed in deterministic Python code.
- Age is bucketed into standard regulatory age groups (`0–17`, `18–30`, `31–45`, `46–60`, `61–75`, `76+`, `Unknown`).
- Geographic analysis uses `occurcountry` consistently.
- 15-day alert cases are determined dynamically via `fulfillexpeditecriteria`.
- Reporting period start (`2024-12-27`) and end (`2025-12-26`) are auto-calculated from data timestamps.

### 3. Traceable Evidence Store
- Generates granular `EvidenceItem` objects with unique IDs (`E001`, `E002`, ...).
- Stores the metric name, computed value, granularity level (dataset/case/reaction/outcome), source column, and calculation method.

### 4. Context Engineering & LLM Control
- The raw dataset is NEVER sent to the LLM.
- Each section prompt receives only the pre-computed metrics it requires.
- Negative constraints explicitly prevent hallucination of:
  - System Organ Class (SOC) (not present in raw data)
  - Expectedness / Labelled status (CCDS not supplied)
  - History of Actions (not supplied)
  - Drug causality or safety signal declarations.

### 5. Multi-Layered Validation Engine
- **Number Validator**: Extracts every numeric token and verifies against known evidence values.
- **Percentage Validator**: Matches percentage tokens within 0.5% tolerance.
- **Claim Validator**: Ensures claim sentences reference valid evidence IDs.
- **Unsupported Wording Detector**: Flags forbidden subjective/unsupported terminology (`safe`, `unsafe`, `proven`, `confirmed safety signal`, `caused by`, `no safety concerns`).

### 6. Human Review & Assembly
- Reviewers can inspect section validation status, review claims, approve, flag, add notes, and trigger section regeneration.
- Exporters build publication-ready Markdown, HTML, and PDF documents.
