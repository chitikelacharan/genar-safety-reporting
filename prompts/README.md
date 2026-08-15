# GenAR AI Prompt Engineering & Context Architecture

This directory contains the complete specification of system prompts, section instructions, and context engineering templates used by the GenAR Safety Reporting System.

## Fundamental Design Principle

> **"Build an honest, controlled, traceable reporting system — not an LLM that simply receives a CSV and writes a report."**

The LLM is strictly constrained:
1. **Never receives raw dataset tables.**
2. **Never calculates statistics, counts, or percentages.**
3. **Only receives isolated, section-specific evidence packets** containing deterministic pre-computed metrics.
4. **Must reference Evidence IDs (`[E001]`, `[E002]`, etc.)** for all numerical statements.
5. **Forbidden negative constraints** prevent hallucination of causality, safety signals, SOC classifications, expectedness/labelling status, and regulatory history.

## Directory Structure

| File | Section | Purpose |
|------|---------|---------|
| [`system_prompt.txt`](system_prompt.txt) | Global System Instruction | Mandatory guardrails, output JSON format, negative constraints |
| [`narrative_summary.txt`](narrative_summary.txt) | Section 2 | Executive analytical summary grounded in evidence items |
| [`summary_analysis.txt`](summary_analysis.txt) | Section 3 | Tabular case breakdowns by demographics, seriousness, outcomes |
| [`reaction_analysis.txt`](reaction_analysis.txt) | Section 4 | MedDRA PT frequency analysis + explicit SOC disclaimer |
| [`alert_analysis.txt`](alert_analysis.txt) | Section 5 | Expedited 15-day alert case reviews + expectedness disclaimer |
| [`trend_analysis.txt`](trend_analysis.txt) | Section 6 | Monthly volume trends with strict `TREND ≠ SAFETY SIGNAL` rule |
| [`history_of_actions.txt`](history_of_actions.txt) | Section 7 | Factual statement noting absence of historical actions in dataset |
| [`case_index.txt`](case_index.txt) | Section 8 | Granular listing for aggregate-to-individual case traceability |

## Context Packet Flow

```
Deterministic Analysis (Python/Pandas)
            │
            ▼
Evidence Store (E001...E080)
            │
            ▼
Context Builder (Filtered Evidence per Section)
            │
            ▼
LLM Generation (System Prompt + Section Prompt + Context Packet)
            │
            ▼
AI Output Validator (Numbers, Percentages, Claims, Guardrails)
```
