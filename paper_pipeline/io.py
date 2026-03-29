from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from paper_pipeline.models import ExtractedPaper, FieldSynthesis, Paper


def load_papers(path: str) -> list[Paper]:
    input_path = Path(path)
    suffix = input_path.suffix.lower()
    if suffix == ".json":
        return _load_json(input_path)
    if suffix == ".jsonl":
        return _load_jsonl(input_path)
    if suffix == ".csv":
        return _load_csv(input_path)
    raise ValueError(f"Unsupported input format: {suffix}")


def load_papers_from_dicts(items: list[dict[str, Any]]) -> list[Paper]:
    return [_paper_from_mapping(item) for item in items]


def write_json(path: str, data: Any) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_markdown(path: str, content: str) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def papers_to_dicts(papers: list[Paper]) -> list[dict[str, Any]]:
    return [paper.to_dict() for paper in papers]


def extracted_to_dicts(records: list[ExtractedPaper]) -> list[dict[str, Any]]:
    return [record.to_dict() for record in records]


def synthesis_to_dict(synthesis: FieldSynthesis) -> dict[str, Any]:
    return synthesis.to_dict()


def _load_json(path: Path) -> list[Paper]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("JSON input must be an array of paper objects")
    return [_paper_from_mapping(item) for item in payload]


def _load_jsonl(path: Path) -> list[Paper]:
    papers: list[Paper] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        papers.append(_paper_from_mapping(json.loads(line)))
    return papers


def _load_csv(path: Path) -> list[Paper]:
    papers: list[Paper] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            papers.append(_paper_from_mapping(row))
    return papers


def _paper_from_mapping(item: dict[str, Any]) -> Paper:
    authors = item.get("authors", [])
    if isinstance(authors, str):
        authors = [part.strip() for part in authors.split(";") if part.strip()]
    sources = item.get("sources", [])
    if isinstance(sources, str):
        sources = [sources] if sources.strip() else []
    return Paper(
        title=str(item.get("title", "")).strip(),
        year=int(item.get("year", 0) or 0),
        abstract=str(item.get("abstract", "")).strip(),
        authors=authors,
        venue=str(item.get("venue", "")).strip(),
        url=str(item.get("url", "")).strip(),
        citation_count=int(item.get("citation_count", 0) or 0),
        doi=str(item.get("doi", "")).strip(),
        arxiv_id=str(item.get("arxiv_id", "")).strip(),
        paper_type=str(item.get("paper_type", "")).strip(),
        sources=sources,
    )
