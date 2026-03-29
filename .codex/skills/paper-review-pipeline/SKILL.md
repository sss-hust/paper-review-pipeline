---
name: paper-review-pipeline
description: This skill should be used when the user wants to build or run a literature review pipeline for a research field, including requests about field evolution, key problems, solution paths, representative papers, or open problems from abstracts, metadata, or PDFs.
---

# Paper Review Pipeline

## Overview

Define the goal as reconstructing how problems evolved in a research field, not as producing a pile of generic summaries.
Clarify scope first, then build the corpus, extract structured evidence, synthesize the evolution, and generate a report. If PDF reading is required, pair this skill with `pdf`. If the output must be `docx` or `pptx`, pair this skill with the matching document skill.

## When To Use

Trigger this skill for requests such as:

- "Help me understand how a research field evolved"
- "Connect the key papers in this direction"
- "Analyze what problems were addressed, how they were solved, and what remains open"
- "Build a literature review pipeline"
- "Turn a batch of abstracts or PDFs into a structured field review"

## Required Inputs

Collect these inputs before producing conclusions. If they are missing, ask first.

- Research topic or field name
- Problem dimensions of interest, such as methods, systems, theory, data, or evaluation
- Time range
- Input sources: keywords, paper list, abstracts, PDFs, BibTeX, or CSV
- Output format: Markdown, `docx`, `pptx`, or an updatable local dataset
- Optimization target: speed first or accuracy first

## Workflow

### Step 1: Define The Review Question

Compress the broad topic into an actionable question. At minimum, define:

- What is in scope
- What is out of scope
- Which four questions must be answered: evolution, core problems, solution paths, open problems
- Who the deliverable is for: quick self-study, lab meeting, formal review, project planning

If the user only gives a vague field name, propose a narrowed definition and get confirmation before proceeding.

### Step 2: Build The Corpus

Optimize for recall first, precision second. Prioritize three paper groups:

- Survey papers to establish the global frame
- Foundational papers to identify the main line
- Recent papers from the last two or three years to expose new branches and open problems

Use at least two retrieval paths:

- Keyword expansion: synonyms, method names, subtopics, benchmarks, notable authors
- Citation expansion: trace backward to foundations and forward to important follow-up work

Do not rely on keyword search alone. It is usually not enough to reconstruct the real evolution chain.

### Step 3: Normalize And Triage

Convert papers into structured objects. At minimum:

- Deduplicate arXiv, conference, and journal variants
- Normalize metadata: title, authors, year, venue, links, citation count, abstract
- Bucket paper type: survey, benchmark, method, theory, system, application
- Filter obviously irrelevant papers
- Mark main-line papers versus side-context papers

Abstracts are enough for an MVP. Read full PDFs only when one of these conditions holds:

- Method details must be checked
- Experimental design and evidence strength must be compared
- Author claims must be verified
- The output requires high-confidence reporting

### Step 4: Extract Structured Evidence

Extract fixed fields per paper. Do not jump directly to free-form summaries. Open `references/extraction-schema.md` when needed.

At minimum, extract:

- `problem`: what the paper tries to solve
- `motivation`: why the problem matters
- `method`: the core mechanism
- `assumptions`: what the method depends on
- `evidence`: experiment type, setup, and key results
- `limitations`: explicit or implicit weaknesses
- `claimed_contributions`: what the authors claim
- `open_questions`: what the paper leaves unresolved
- `depends_on`: which prior work it relies on
- `paper_type`: survey, benchmark, method, theory, system, application

Finish paper-level extraction before producing field-level conclusions.

### Step 5: Synthesize The Evolution

Organize the field as a problem chain, not as a flat year-by-year list. Produce at least four views:

- Timeline view: stages and turning points
- Problem tree view: main problems, subproblems, constraints
- Method evolution view: how families continue, branch, or replace each other
- Open problem view: which bottlenecks persist and why

Treat a problem as "solved" only when evidence converges across signals such as:

- Later papers stop repeatedly attacking the same weakness
- Benchmarks or system metrics improve consistently
- New problems come from side effects of the previous generation rather than the original bottleneck

Do not equate author-stated future work with true open problems.

### Step 6: Generate The Report

The final report must answer:

- How the field developed into its current form
- What the core tension was in each stage
- Which methods genuinely moved the field forward
- Which papers only patched local issues or repackaged ideas
- What remains missing today

Open `references/report-template.md` when a stable output skeleton is needed.

## Quality Bar

Do not deliver until these conditions are met:

- Define scope before giving conclusions
- Support each stage with representative papers
- Make conclusions traceable to papers or paper groups
- Distinguish author claims from synthesized judgment
- Mark evidence gaps, ambiguity, or subjective inference explicitly

## Output Rules

Prefer a structured review over a long generic essay. Use this default shape:

1. Scope definition
2. Stage breakdown
3. Core problems by stage
4. Representative papers and contributions
5. Solution paths and comparative effects
6. Current bottlenecks
7. Open problems
8. Tracking suggestions

All user-facing outputs, summaries, reports, and task lists must be written in Chinese by default unless the user explicitly requests another language.

## Resources

Load these references as needed:

- `references/extraction-schema.md`: paper-level and field-level extraction fields
- `references/report-template.md`: report skeleton and evidence notation

Pairing guidance:

- Use `pdf` when reading or splitting PDFs
- Use `docx` when producing Word output
- Use `pptx` when producing slide output
