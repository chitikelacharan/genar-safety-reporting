# GenAR — AI-Powered Regulatory Safety Reporting System

![GenAR Regulatory Pipeline](architecture.png)

> **"Build an honest, controlled, traceable reporting system — not an LLM that simply receives a CSV and writes a report."**

---

## 1. Project Purpose

The pharmaceutical regulatory reporting process requires transforming high-volume, heterogeneous Individual Case Safety Reports (ICSR) into strictly audited, evidence-backed regulatory periodic safety reports (such as the FDA **Periodic Adverse Drug Experience Report — PADER**).

Traditional workflows suffer from significant manual labor overhead, while naive generative AI approaches ("throw the raw CSV at an LLM and ask for a PADER") introduce severe regulatory risks:
- Mathematical hallucinations and miscounting
- False inferences of drug causality
- Unsupported claims of safety or efficacy
- Failure to distinguish case-level vs. reaction-level granularities
- Inability to trace generated sentences back to source database records.

**GenAR** solves this problem by enforcing a **Deterministic-First, Evidence-Bound AI Pipeline**:
1. All mathematical calculations, aggregations, deduplications, and trend detections are performed strictly by **deterministic Python / Pandas algorithms**.
2. Approved analytical results are structured into an **immutable, cryptographically traceable Evidence Store** (`[E001]`, `[E002]`, ...).
3. The LLM acts purely as a **controlled natural language summarizer**, receiving only isolated section-specific evidence packets governed by strict negative constraints.
4. An automated **Multi-Layered Validation Engine** cross-examines every generated number, percentage, claim reference, and forbidden phrase before human sign-off.
5. A **Human-in-the-Loop Review Dashboard** empowers pharmacovigilance safety officers to inspect evidence lineage, approve, flag, or regenerate draft sections.

---

## 2. Architecture & Data Flow

```mermaid
flowchart TD
    A[Raw ICSR Dataset<br/>Bisoprolol 1,068 rows] --> B[Data Ingestion & Schema Validator]
    B --> C[Data Modeling<br/>Case-Level: 1,024 cases<br/>Reaction-Level: 1,068 rows]
    C --> D[Deterministic Python Analytics Engine]
    D --> E[Traceable Evidence Store<br/>E001 ... E080 with SHA-256 Hash]
    E --> F[Context Engineering Builder<br/>Section-Specific Evidence Packets]
    F --> G[Controlled LLM Engine<br/>Negative Constraints + JSON Claims]
    G --> H[AI Output Validator<br/>Numbers, %, Claims, Guardrails]
    H --> I[Human Review & Oversight<br/>Approve / Flag / Regenerate]
    I --> J[Publication Report Engine<br/>Markdown • HTML • PDF]
```

### Pipeline Stages:
1. **Ingestion & Validation**: Validates mandatory columns (`safetyreportid`, `serious`, `receivedate`, `patient_reaction_reactionmeddrapt`), normalizes dates, handles missing data safely, and calculates the SHA-256 dataset hash.
2. **Case vs. Reaction Modeling**: Separates unique case IDs ($N=1,024$) from multi-reaction records ($N=1,068$, with 41 multi-reaction cases) to prevent duplicate case counting.
3. **Deterministic Analysis**:
   - Seriousness classification (1,023 serious cases, 1 non-serious case, 6 seriousness criteria flags)
   - Age bucketing (`0–17`, `18–30`, `31–45`, `46–60`, `61–75`, `76+`, `Unknown`)
   - Sex & geographical distribution (`occurcountry`)
   - Top MedDRA Preferred Terms (overall & serious)
   - Reaction outcome distribution (exploded records)
   - 15-Day Expedited Alert cases (`fulfillexpeditecriteria`)
   - Auto-derived reporting period (`2024-12-27` to `2025-12-26`) and monthly volume trends.
4. **Evidence Store**: Builds structured `EvidenceItem` objects with lineage metadata (metric name, value, granularity level, source field, calculation method, dataset hash).
5. **Context Engineering**: Builds minimal, section-tailored evidence packets for each report section.
6. **Controlled AI Generation**: The LLM synthesizes neutral, regulatory prose linking claims to Evidence IDs. (Fallback to deterministic template engine if no LLM key is supplied).
7. **Validation & Human Review**: Verifies generated numbers and flags unsupported wording patterns before final report publication.

---

## 3. Deterministic vs. AI Division of Responsibilities

| Responsibility | Executed By | Rationale & Mechanism |
|---|---|---|
| **Case Deduplication & Counting** | **Python / Pandas** | Exact mathematical certainty (`1,068 rows != 1,068 cases`). |
| **Percentages & Rate Calculations** | **Python / Pandas** | Zero-tolerance arithmetic; avoids LLM division hallucinations. |
| **Age Bucketing & Demographics** | **Python / Pandas** | Clean bucketing of numeric `patient_patientonsetage` into standard brackets. |
| **MedDRA PT Frequency Ranking** | **Python / Pandas** | Deterministic frequency counts and ranking of adverse events. |
| **15-Day Alert Identification** | **Python / Pandas** | Filtering records matching `fulfillexpeditecriteria`. |
| **Date Boundaries & Monthly Trends** | **Python / Pandas** | Min/max calculation on `receivedate` / `report_date` timestamps. |
| **Evidence ID Allocation** | **Python Engine** | Assigns `[E001]`, `[E002]`, etc., for every critical metric. |
| **Controlled Prose & Summarization** | **LLM (or Template Fallback)** | Translates pre-computed metrics into objective regulatory narrative. |
| **Section Structuring** | **LLM (or Template Fallback)** | Organizes observations into standard PADER report sections. |
| **Number & Claim Validation** | **Python Engine** | Regex extraction and exact verification against Evidence Store. |
| **Regulatory Sign-Off** | **Human Reviewer** | Review, approve, flag, add notes, and export final reports. |

---

## 4. Context Engineering

The raw dataset CSV/XLSX is **NEVER** provided to the LLM. Instead, the Context Builder constructs section-specific evidence packets containing only the approved metrics needed for that specific section.

### Example Context Packet (`Narrative Summary and Analysis`):

```text
SECTION: Narrative Summary and Analysis

REPORTING PERIOD: 2024-12-27 to 2025-12-26

APPROVED ANALYSIS RESULTS:
Total unique cases: 1024
Total rows (reaction records): 1068
Serious cases: 1023 (99.9%)
Non-serious cases: 1 (0.1%)
Multi-reaction cases: 41
Alert cases (expedite criteria): 1023
Fatal cases (seriousness death flag): 67

SERIOUSNESS CRITERIA (not mutually exclusive):
- Hospitalization: 642 cases
- Medically Important / Other: 382 cases
- Death: 67 cases
- Life Threatening: 35 cases
- Disability: 23 cases
- Congenital Anomaly: 2 cases

TOP 10 REACTIONS (reaction-level counts):
- Acute kidney injury: 22 (2.1%)
- Cardiac failure: 12 (1.1%)
- Dyspnoea: 7 (0.7%)
- Hypotension: 6 (0.6%)
...

EVIDENCE REFERENCES:
  [E002] total_unique_cases = 1024
  [E003] serious_cases = 1023
  [E004] non_serious_cases = 1
  [E005] serious_percentage = 99.9
  [E006] alert_cases = 1023

RULES:
1. Use only supplied evidence.
2. Do not invent facts or numbers.
3. Do not perform arithmetic — all numbers are pre-computed.
4. Do not infer causality.
5. Do not infer expectedness.
6. Do not infer SOC.
7. Do not invent regulatory actions.
8. Use neutral regulatory language.
9. Reference evidence IDs [EXXX] for major numerical claims.
```

---

## 5. Prompt Design

The system enforces prompt templates located in [`prompts/`](prompts/).

### Global System Prompt:
```text
You are generating one section of a pharmaceutical safety reporting document (PADER — Periodic Adverse Drug Experience Report).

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

Your output MUST be valid JSON with this structure:
{
  "section_content": "The markdown-formatted section text",
  "claims": [
    {"text": "The specific claim text", "evidence_ids": ["E001"]}
  ],
  "warnings": ["Any concerns about the evidence or generation"]
}
```

---

## 6. Grounding & Evidence Traceability

Every generated claim connects through an unbroken chain of evidence:

$$\text{Report Statement} \longrightarrow \text{Evidence ID [EXXX]} \longrightarrow \text{Metric Name} \longrightarrow \text{Source Column} \longrightarrow \text{Case ID / Calculation}$$

### Example Trace:
1. **Report Claim**: *"During the reporting period, 1,024 unique cases were received. [E002]"*
2. **Evidence Item `[E002]`**:
   - `metric`: `total_unique_cases`
   - `value`: `1024`
   - `level`: `case`
   - `source_field`: `safetyreportid`
   - `method`: `unique_count`
   - `dataset_hash`: `da4f5342f0d4cf58...`

---

## 7. Human Review Workflow

```
Draft Sections Generated
           │
           ▼
Automated Numerical & Guardrail Validation
           │
     ┌─────┴────────────────┐
     ▼                      ▼
[PASS: Ready]       [WARNING / FAIL]
     │                      │
     └──────────┬───────────┘
                ▼
     Human Review Dashboard
     ├─ Inspect Evidence Lineage
     ├─ Reviewer Notes & Comments
     ├─ Section Regeneration
     ├─ Approve / Flag Actions
                │
                ▼
     Assembled PADER Report
     (Markdown, HTML, PDF)
```

---

## 8. Automated Evaluation Framework

GenAR includes an automated 17-point evaluation framework executable via CLI (`evaluate.py`) or the Web UI:

```text
GENAR EVALUATION SCORECARD
============================================================
Total Row Count (1,068)        PASS
Unique Case Count (1,024)      PASS
Serious Case Count (1,023)     PASS
Non-Serious Case Count (1)     PASS
Age Analysis (7 Buckets)       PASS
Sex Analysis (M/F/Unk)         PASS
Country Analysis (occurcountry)PASS
Reaction Analysis (MedDRA PT)  PASS
SOC Not Invented (Explicit)    PASS
Outcome Analysis (Exploded)    PASS
Alert Analysis (15-Day Exped)  PASS
Expectedness Not Invented      PASS
Trend Analysis (13 Months)     PASS
Reporting Period Auto-Derived  PASS
Evidence Grounding (80 Items)  PASS
Number Validation Engine       PASS
Claim Traceability Validator   PASS
============================================================
OVERALL STATUS: PASS (17 / 17 Passed)
============================================================
```

---

## 9. Known Limitations (Version 0 Scope)

1. **System Organ Class (SOC)**: The supplied Bisoprolol dataset contains MedDRA Preferred Terms (PT) but does not include SOC hierarchy. GenAR explicitly disclaims SOC rather than hallucinating groupings.
2. **Expectedness**: The Company Core Data Sheet (CCDS) was not supplied. Expectedness is explicitly marked as *Not Evaluated in Version 0*.
3. **History of Actions**: No regulatory history was provided; the report states this fact factually.
4. **State Storage**: Version 0 utilizes in-memory state with JSON caching suitable for prototype evaluation.

---

## 10. Version 1 Evolution Roadmap

See [`version1/design.md`](version1/design.md) and [`docs/version1-design.md`](docs/version1-design.md) for full architectural specifications:
- **Section Dependency DAG**: Dynamic recalculation and invalidation cascades.
- **Config-Driven Report Types**: Declarative YAML templates for **PSUR / PBRER (ICH E2C(R2))**, **DSUR (ICH E2F)**, and **CSR**.
- **MedDRA MSSO API Integration**: Automatic PT $\rightarrow$ HLT $\rightarrow$ HLGT $\rightarrow$ SOC mapping.
- **Deterministic CCDS Matcher**: Automatic Labelled vs. Unlabelled classification against product package inserts.
- **21 CFR Part 11 Compliance**: Audit trails, electronic signatures, and role-based access control.

---

## 11. Quick Start & Execution Guide

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Pip packages: `fastapi`, `uvicorn`, `pandas`, `openpyxl`, `reportlab`, `pytest`, `pydantic`

### Installation
```bash
# Navigate to backend directory
cd backend

# Install dependencies
pip install -r requirements.txt
```

### Running the System
```bash
# Start the FastAPI Server & Interactive Dashboard
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open your browser and navigate to **`http://localhost:8000/`** to view the full interactive dashboard.

### Running Automated Evaluation
```bash
# Run standalone 17-point evaluation CLI
python evaluate.py
```

### Running the Test Suite
```bash
# Run complete pytest test suite (25 tests)
cd backend
pytest -v
```

---

## 12. Generated Report Outputs

Pre-generated reports using the Bisoprolol dataset are stored in [`generated_reports/`](generated_reports/):
- [`generated_reports/report_output.md`](generated_reports/report_output.md) — Publication-grade Markdown PADER report
- [`generated_reports/report_output.html`](generated_reports/report_output.html) — Styled HTML document with dark theme
- [`generated_reports/report_output.pdf`](generated_reports/report_output.pdf) — Professional PDF document generated via ReportLab
- [`generated_reports/evidence_store.json`](generated_reports/evidence_store.json) — Complete JSON dump of the 80 traceable evidence items.

---

## 13. Acceptance Checklist Compliance

- [x] Dataset loads dynamically
- [x] Schema validation works
- [x] 1,068 rows detected dynamically
- [x] 1,024 unique cases detected dynamically
- [x] Case/reaction distinction implemented
- [x] Serious cases calculated (1,023)
- [x] Non-serious cases calculated (1)
- [x] Age groups calculated (7 brackets)
- [x] Sex distribution calculated
- [x] Country distribution calculated
- [x] Top reactions calculated
- [x] Serious reactions calculated
- [x] Outcomes calculated
- [x] Trends calculated
- [x] 15-day alerts analyzed
- [x] Expectedness not invented (explicit disclaimer)
- [x] SOC not invented (explicit disclaimer)
- [x] History of Actions not invented (explicit disclaimer)
- [x] Reporting period derived from data (2024-12-27 to 2025-12-26)
- [x] Evidence objects created with unique IDs [E001...E080]
- [x] Section-specific context packets created
- [x] Raw CSV is NOT sent directly to LLM
- [x] Section-specific prompts exist
- [x] LLM generates controlled narrative
- [x] Generated numbers are validated
- [x] Unsupported claims are flagged
- [x] Human review workflow implemented
- [x] Sections can be approved / flagged / regenerated
- [x] Report is generated in Markdown, HTML, and PDF
- [x] Case index generated
- [x] Automated tests exist (25 passing unit & integration tests)
- [x] README is complete
- [x] Architecture diagram exists (`architecture.png`)
- [x] Prompt documentation exists (`prompts/`)
- [x] Version 1 design exists (`version1/design.md`)
- [x] Application runs end-to-end
- [x] Final submission package excludes `.env`, `venv/`, `__pycache__/`, and raw dataset CSV.
