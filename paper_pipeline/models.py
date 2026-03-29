from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Paper:
    title: str
    year: int
    abstract: str
    authors: list[str] = field(default_factory=list)
    venue: str = ""
    url: str = ""
    citation_count: int = 0
    doi: str = ""
    arxiv_id: str = ""
    paper_type: str = ""
    sources: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Evidence:
    setting: str = ""
    datasets: list[str] = field(default_factory=list)
    metrics: list[str] = field(default_factory=list)
    key_results: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ExtractedPaper:
    title: str
    year: int
    venue: str
    citation_count: int
    paper_type: str
    problem: str
    motivation: str
    method: str
    assumptions: list[str]
    evidence: Evidence
    claimed_contributions: list[str]
    limitations: list[str]
    open_questions: list[str]
    depends_on: list[str]
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["evidence"] = self.evidence.to_dict()
        return payload


@dataclass
class StageSummary:
    name: str
    years: str
    core_problem: str
    representative_papers: list[str]
    dominant_methods: list[str]
    why_it_mattered: str
    limitations_left: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FieldSynthesis:
    field: str
    scope: str
    time_range: str
    stages: list[StageSummary]
    problem_tree: list[str]
    method_families: list[str]
    open_problems: list[str]
    watchlist: list[str]

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["stages"] = [stage.to_dict() for stage in self.stages]
        return payload
