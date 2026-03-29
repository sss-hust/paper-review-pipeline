from __future__ import annotations

import re

from paper_pipeline.models import Evidence, ExtractedPaper, Paper
from paper_pipeline.utils import (
    localize_tokens,
    select_sentences,
    split_sentences,
    summarize_keywords_in_chinese,
    unique_preserve_order,
)


PROBLEM_PATTERNS = [
    "we study",
    "we address",
    "this paper studies",
    "this work studies",
    "we investigate",
    "we focus on",
]
METHOD_PATTERNS = [
    "we propose",
    "we present",
    "we introduce",
    "we develop",
    "our method",
    "our framework",
    "this survey reviews",
    "this survey analyzes",
]
EVIDENCE_PATTERNS = [
    "experiment",
    "results",
    "benchmark",
    "evaluate",
    "outperform",
    "dataset",
]
LIMITATION_PATTERNS = [
    "however",
    "limited",
    "limitation",
    "future work",
    "challenge",
    "but ",
    "remains",
]

DATASET_HINTS = [
    "nq",
    "natural questions",
    "hotpotqa",
    "triviaqa",
    "ms marco",
    "fever",
    "wiki",
]
METRIC_HINTS = [
    "f1",
    "accuracy",
    "em",
    "exact match",
    "recall",
    "precision",
    "latency",
]


def extract_record(paper: Paper) -> ExtractedPaper:
    sentences = split_sentences(paper.abstract)
    raw_problem = _pick_sentence(sentences, PROBLEM_PATTERNS, fallback=sentences[:1])
    raw_method = _pick_sentence(sentences, METHOD_PATTERNS, fallback=sentences[1:2] or sentences[:1])
    evidence_sentences = select_sentences(sentences, EVIDENCE_PATTERNS)
    limitation_sentences = select_sentences(sentences, LIMITATION_PATTERNS)
    problem = summarize_keywords_in_chinese(
        [raw_problem or paper.title],
        "论文关注的问题主要涉及",
        default="摘要中未明确给出问题定义。",
    )
    motivation = summarize_keywords_in_chinese(
        [sentences[0]] if sentences else [paper.title],
        "研究动机主要集中在",
        default="摘要中未明确给出研究动机。",
    )
    method = summarize_keywords_in_chinese(
        [raw_method or paper.abstract or paper.title],
        "论文采用的方法主要围绕",
        default="摘要中未明确给出方法描述。",
    )
    evidence_summary = summarize_keywords_in_chinese(
        evidence_sentences or [paper.abstract],
        "摘要中的主要证据涉及",
        default="摘要中未明确给出实验或证据描述。",
    )
    limitation_summary = summarize_keywords_in_chinese(
        limitation_sentences or [paper.abstract],
        "当前可见的主要局限集中在",
        default="摘要中未明确给出局限性，可能需要结合全文进一步核实。",
    )

    evidence = Evidence(
        setting=evidence_summary,
        datasets=localize_tokens(_extract_hints(paper.abstract, DATASET_HINTS)),
        metrics=localize_tokens(_extract_hints(paper.abstract, METRIC_HINTS)),
        key_results=[evidence_summary] if evidence_summary else [],
    )

    limitations = [limitation_summary]

    contributions = unique_preserve_order(
        [
            method,
            evidence.setting if evidence.setting != "摘要中未明确给出实验或证据描述。" else "",
        ]
    )

    return ExtractedPaper(
        title=paper.title,
        year=paper.year,
        venue=paper.venue,
        citation_count=paper.citation_count,
        paper_type=paper.paper_type or infer_paper_type(paper),
        problem=problem,
        motivation=motivation,
        method=method,
        assumptions=[],
        evidence=evidence,
        claimed_contributions=contributions,
        limitations=limitations,
        open_questions=[limitation_summary],
        depends_on=[],
        notes="基于标题与摘要的规则抽取结果。",
    )


def infer_paper_type(paper: Paper) -> str:
    title = paper.title.lower()
    venue = paper.venue.lower()
    if "survey" in title or "review" in title:
        return "survey"
    if "benchmark" in title:
        return "benchmark"
    if "system" in title or "demo" in venue:
        return "system"
    if "analysis" in title or "theory" in title:
        return "theory"
    return "method"


def _pick_sentence(sentences: list[str], patterns: list[str], fallback: list[str]) -> str:
    matches = select_sentences(sentences, patterns)
    if matches:
        return matches[0]
    if fallback:
        return fallback[0]
    return ""


def _extract_hints(text: str, hints: list[str]) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    for hint in hints:
        if " " in hint:
            if hint in lowered:
                found.append(hint)
            continue
        if re.search(rf"\b{re.escape(hint)}\b", lowered):
            found.append(hint)
    return unique_preserve_order(found)
