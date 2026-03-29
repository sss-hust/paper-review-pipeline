# Extraction Schema

Convert papers into structured records before writing any field summary.

## Paper-Level Record

Recommended fields:

```json
{
  "title": "",
  "year": 0,
  "venue": "",
  "paper_type": "survey|benchmark|method|theory|system|application",
  "problem": "",
  "motivation": "",
  "method": "",
  "assumptions": [],
  "evidence": {
    "setting": "",
    "datasets": [],
    "metrics": [],
    "key_results": []
  },
  "claimed_contributions": [],
  "limitations": [],
  "open_questions": [],
  "depends_on": [],
  "notes": ""
}
```

## Field-Level Synthesis Record

Recommended fields:

```json
{
  "field": "",
  "scope": "",
  "time_range": "",
  "stages": [
    {
      "name": "",
      "years": "",
      "core_problem": "",
      "representative_papers": [],
      "dominant_methods": [],
      "why_it_mattered": "",
      "limitations_left": []
    }
  ],
  "problem_tree": [],
  "method_families": [],
  "open_problems": [],
  "watchlist": []
}
```

## Extraction Rules

- Fill `problem`, `method`, and `limitations` from paper evidence before making larger claims.
- Treat `claimed_contributions` as author claims, not as established fact.
- Prefer evidence-backed weaknesses in `limitations`, not generic lines like "more research is needed".
- Put only truly required predecessor work in `depends_on`.
- Leave uncertain fields empty or mark them as uncertain. Do not invent content.
