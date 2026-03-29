from __future__ import annotations

from dataclasses import dataclass

from paper_pipeline.extractors import extract_record
from paper_pipeline.models import ExtractedPaper, FieldSynthesis, Paper, StageSummary
from paper_pipeline.utils import (
    extract_keywords,
    localize_tokens,
    normalize_text,
    summarize_keywords_in_chinese,
    unique_preserve_order,
)


@dataclass
class PipelineResult:
    normalized_papers: list[Paper]
    extracted_records: list[ExtractedPaper]
    synthesis: FieldSynthesis


def run_pipeline(
    papers: list[Paper],
    field: str,
    time_range: str,
    focus: list[str],
) -> PipelineResult:
    normalized = normalize_and_deduplicate(papers)
    extracted = [extract_record(paper) for paper in normalized]
    synthesis = synthesize_field(field, time_range, focus, extracted)
    return PipelineResult(normalized, extracted, synthesis)


def normalize_and_deduplicate(papers: list[Paper]) -> list[Paper]:
    ranked = sorted(
        papers,
        key=lambda paper: _paper_score(paper),
        reverse=True,
    )
    chosen: dict[str, Paper] = {}
    for paper in ranked:
        key = _paper_key(paper)
        existing = chosen.get(key)
        if existing is None:
            chosen[key] = _normalize_paper(paper)
            continue
        chosen[key] = _merge_papers(existing, paper)
    return sorted(chosen.values(), key=lambda paper: (paper.year, paper.title.lower()))


def synthesize_field(
    field: str,
    time_range: str,
    focus: list[str],
    records: list[ExtractedPaper],
) -> FieldSynthesis:
    stages = _build_stages(records)
    method_families = localize_tokens(extract_keywords([record.method for record in records], limit=8))
    open_problems = unique_preserve_order(
        [item for record in records for item in record.open_questions if item]
    )[:8]
    watchlist = unique_preserve_order(
        focus
        + localize_tokens(
            extract_keywords(
                [record.problem for record in records] + [record.method for record in records],
                limit=10,
            )
        )
    )[:10]
    problem_tree = unique_preserve_order(
        localize_tokens(extract_keywords([record.problem for record in records], limit=10))
    )
    scope = f"领域={field}；关注点={', '.join(focus) if focus else '通用'}；来源=元数据+摘要"
    return FieldSynthesis(
        field=field,
        scope=scope,
        time_range=time_range,
        stages=stages,
        problem_tree=problem_tree,
        method_families=method_families,
        open_problems=open_problems,
        watchlist=watchlist,
    )


def _normalize_paper(paper: Paper) -> Paper:
    paper.title = paper.title.strip()
    paper.abstract = " ".join(paper.abstract.split())
    paper.venue = paper.venue.strip()
    paper.doi = paper.doi.strip().lower()
    if not paper.arxiv_id:
        paper.arxiv_id = _extract_arxiv_id_from_doi(paper.doi)
    paper.sources = unique_preserve_order(paper.sources)
    return paper


def _paper_key(paper: Paper) -> str:
    if paper.doi:
        return f"doi:{paper.doi.lower()}"
    if paper.arxiv_id:
        return f"arxiv:{paper.arxiv_id.lower()}"
    return f"title:{normalize_text(paper.title)}"


def _paper_score(paper: Paper) -> tuple[int, int, int, int]:
    return (paper.citation_count, len(paper.abstract), len(paper.authors), paper.year)


def _merge_papers(existing: Paper, candidate: Paper) -> Paper:
    base = _normalize_paper(existing)
    incoming = _normalize_paper(candidate)
    merged = Paper(
        title=_prefer_text(base.title, incoming.title),
        year=base.year or incoming.year,
        abstract=_prefer_text(base.abstract, incoming.abstract),
        authors=base.authors if len(base.authors) >= len(incoming.authors) else incoming.authors,
        venue=_prefer_venue(base.venue, incoming.venue),
        url=_prefer_url(base.url, incoming.url),
        citation_count=max(base.citation_count, incoming.citation_count),
        doi=base.doi or incoming.doi,
        arxiv_id=base.arxiv_id or incoming.arxiv_id,
        paper_type=_prefer_paper_type(base.paper_type, incoming.paper_type),
        sources=unique_preserve_order(base.sources + incoming.sources),
    )
    return _normalize_paper(merged)


def _prefer_text(left: str, right: str) -> str:
    left_value = left.strip()
    right_value = right.strip()
    if not left_value:
        return right_value
    if not right_value:
        return left_value
    return left_value if len(left_value) >= len(right_value) else right_value


def _prefer_venue(left: str, right: str) -> str:
    left_value = left.strip()
    right_value = right.strip()
    if not left_value:
        return right_value
    if not right_value:
        return left_value
    left_penalty = 1 if "arxiv" in left_value.lower() else 0
    right_penalty = 1 if "arxiv" in right_value.lower() else 0
    left_score = (left_penalty == 0, len(left_value))
    right_score = (right_penalty == 0, len(right_value))
    return left_value if left_score >= right_score else right_value


def _prefer_url(left: str, right: str) -> str:
    left_value = left.strip()
    right_value = right.strip()
    if not left_value:
        return right_value
    if not right_value:
        return left_value
    left_score = ("doi.org" in left_value, "arxiv.org" in left_value, len(left_value))
    right_score = ("doi.org" in right_value, "arxiv.org" in right_value, len(right_value))
    return left_value if left_score >= right_score else right_value


def _prefer_paper_type(left: str, right: str) -> str:
    priority = {
        "survey": 4,
        "benchmark": 3,
        "system": 2,
        "theory": 2,
        "application": 1,
        "method": 1,
        "": 0,
    }
    return left if priority.get(left, 0) >= priority.get(right, 0) else right


def _extract_arxiv_id_from_doi(doi: str) -> str:
    prefix = "10.48550/arxiv."
    lowered = doi.strip().lower()
    if not lowered.startswith(prefix):
        return ""
    return lowered[len(prefix):]


def _build_stages(records: list[ExtractedPaper]) -> list[StageSummary]:
    if not records:
        return []
    ordered = sorted(records, key=lambda record: (record.year, record.title.lower()))
    years = sorted({record.year for record in ordered if record.year})
    if not years:
        years = [0]
    boundaries = _year_boundaries(years)
    buckets: list[list[ExtractedPaper]] = [[], [], []]
    for record in ordered:
        idx = _stage_index(record.year, boundaries)
        buckets[idx].append(record)
    stages: list[StageSummary] = []
    labels = ["基础阶段", "扩展阶段", "前沿阶段"]
    for label, bucket in zip(labels, buckets):
        if not bucket:
            continue
        bucket_years = sorted(record.year for record in bucket)
        stages.append(
            StageSummary(
                name=label,
                years=f"{bucket_years[0]}-{bucket_years[-1]}",
                core_problem=_core_problem(bucket),
                representative_papers=_representative_papers(bucket),
                dominant_methods=localize_tokens(extract_keywords([record.method for record in bucket], limit=5)),
                why_it_mattered=_why_it_mattered(bucket),
                limitations_left=_limitations(bucket),
            )
        )
    return stages


def _year_boundaries(years: list[int]) -> tuple[int, int]:
    if len(years) == 1:
        return years[0], years[0]
    first = years[len(years) // 3]
    second = years[(len(years) * 2) // 3]
    return first, second


def _stage_index(year: int, boundaries: tuple[int, int]) -> int:
    first, second = boundaries
    if year <= first:
        return 0
    if year <= second:
        return 1
    return 2


def _core_problem(bucket: list[ExtractedPaper]) -> str:
    return summarize_keywords_in_chinese(
        [record.problem for record in bucket if record.problem],
        "这一阶段的核心问题涉及",
        default="当前阶段未能稳定抽取出清晰的问题定义。",
    )


def _representative_papers(bucket: list[ExtractedPaper]) -> list[str]:
    ranked = sorted(
        bucket,
        key=lambda record: (record.citation_count, record.year, record.title.lower()),
        reverse=True,
    )
    return [f"{record.title} ({record.year})" for record in ranked[:3]]


def _why_it_mattered(bucket: list[ExtractedPaper]) -> str:
    return summarize_keywords_in_chinese(
        [record.problem for record in bucket] + [record.method for record in bucket],
        "这一阶段的研究重心主要集中在",
        limit=6,
        default="当前证据不足，无法稳定概括这一阶段的推进意义。",
    )


def _limitations(bucket: list[ExtractedPaper]) -> list[str]:
    items = [item for record in bucket for item in record.limitations]
    return unique_preserve_order(items)[:3]
