# GenAR Prompt Design & Context Engineering

## 1. Design Philosophy

In regulatory safety reporting, hallucinations and speculative statements carry significant compliance risks. Therefore, GenAR employs a **Controlled Evidence-Bounded Prompting Framework**:

1. **Deterministic Isolation**: Python/Pandas conducts 100% of mathematical and statistical processing.
2. **Narrow Context Scope**: Instead of dumping tabular data into LLM context, section-specific packets supply only pre-computed, approved metrics.
3. **Structured Claim Linking**: The model must return structured JSON containing specific claim statements mapped to Evidence IDs (e.g., `[E001]`).
4. **Explicit Negative Constraints**: Disclaimers and boundaries are enforced via instructions (e.g. `TREND ≠ SAFETY SIGNAL`, `Expectedness Not Evaluated`, `SOC Not Inferred`).

---

## 2. Global System Prompt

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

Do not turn a numerical observation into a medical conclusion.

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

## 3. Section Context Engineering Matrix

| Report Section | Context Inputs | Evidence Items | Negative Constraints |
|----------------|----------------|----------------|----------------------|
| **1. Reporting Period** | Start Date, End Date, Product | `reporting_period_start`, `reporting_period_end` | Do not invent application numbers |
| **2. Narrative Summary** | Case counts, demographics, top 10 reactions, outcomes, trend summary | `total_unique_cases`, `serious_cases`, `non_serious_cases`, `top_reaction_1..10`, `outcome_*` | No safety signal conclusions |
| **3. Summary Analysis** | Age group table, sex distribution, country distribution, reporter qualifications | `age_group_*`, `sex_*`, `country_*`, `reporter_*` | Use only dataset-supported fields |
| **4. Reaction Analysis** | Reaction frequency, serious reactions, sex breakdown | `unique_reactions`, `top_reaction_*`, `top_serious_reaction_*` | Explicit SOC disclaimer required |
| **5. 15-Day Alerts** | Expedited criteria counts, seriousness, outcomes, sample case IDs | `alert_cases`, `alert_fatal`, `seriousness_*` | Explicit Expectedness disclaimer required |
| **6. Trends** | Monthly volume, monthly reactions, geographic variations | `trend_observation_*` | `TREND != SAFETY SIGNAL` strict rule |
| **7. History of Actions** | Static declaration of absence | None | Do not invent regulatory actions |
| **8. Case Index** | Structured case listing records (50 rows) | `case_listing` records | No fabricated case narratives |
