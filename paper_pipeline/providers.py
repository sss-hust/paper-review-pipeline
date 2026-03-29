from __future__ import annotations

from dataclasses import dataclass, replace
import json
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


OPENALEX_WORKS_URL = "https://api.openalex.org/works"
ARXIV_QUERY_URL = "https://export.arxiv.org/api/query"
SEMANTIC_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
ARXIV_NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}
SUPPORTED_PROVIDERS = ("openalex", "arxiv", "semantic")


@dataclass
class SearchParams:
    query: str
    limit: int = 50
    from_year: int | None = None
    to_year: int | None = None
    openalex_api_key: str = ""
    semantic_api_key: str = ""
    mailto: str = ""


def search_providers(
    providers: list[str],
    params: SearchParams,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, str]]:
    results: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, str] = {}
    provider_count = max(len(providers), 1)
    base_limit = max(params.limit // provider_count, 1)
    remainder = max(params.limit % provider_count, 0)
    for index, provider in enumerate(providers):
        normalized = normalize_provider_name(provider)
        provider_limit = base_limit + (1 if index < remainder else 0)
        provider_params = replace(params, limit=provider_limit)
        try:
            results[normalized] = search_provider(normalized, provider_params)
        except RuntimeError as exc:
            results[normalized] = []
            errors[normalized] = str(exc)
    return results, errors


def search_provider(provider: str, params: SearchParams) -> list[dict[str, Any]]:
    normalized = normalize_provider_name(provider)
    if normalized == "openalex":
        return search_openalex(params)
    if normalized == "arxiv":
        return search_arxiv(params)
    if normalized == "semantic":
        return search_semantic(params)
    raise ValueError(f"Unsupported provider: {provider}")


def normalize_provider_name(name: str) -> str:
    normalized = name.strip().lower()
    aliases = {
        "semanticscholar": "semantic",
        "semantic-scholar": "semantic",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized not in SUPPORTED_PROVIDERS:
        raise ValueError(f"Unsupported provider: {name}")
    return normalized


def search_openalex(params: SearchParams) -> list[dict[str, Any]]:
    per_page = min(max(params.limit, 1), 100)
    cursor = "*"
    remaining = params.limit
    results: list[dict[str, Any]] = []

    while remaining > 0:
        batch_size = min(remaining, per_page)
        payload = _fetch_openalex_page(params, batch_size, cursor)
        works = payload.get("results", [])
        for work in works:
            paper = _map_openalex_work(work)
            if paper["title"] and paper["year"]:
                results.append(paper)
                remaining -= 1
                if remaining == 0:
                    break
        cursor = payload.get("meta", {}).get("next_cursor")
        if not works or not cursor:
            break
    return results


def search_arxiv(params: SearchParams) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    remaining = params.limit
    start = 0
    while remaining > 0:
        batch_size = min(remaining, 100)
        payload = _fetch_arxiv_page(params, start, batch_size)
        entries = payload.findall("atom:entry", ARXIV_NAMESPACES)
        if not entries:
            break
        for entry in entries:
            paper = _map_arxiv_entry(entry)
            if not paper["title"] or not paper["year"]:
                continue
            if not _within_year_range(paper["year"], params):
                continue
            results.append(paper)
            remaining -= 1
            if remaining == 0:
                break
        if len(entries) < batch_size:
            break
        start += batch_size
        if remaining > 0:
            time.sleep(3)
    return results


def search_semantic(params: SearchParams) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    remaining = params.limit
    offset = 0
    while remaining > 0:
        batch_size = min(max(remaining, 20), 100)
        payload = _fetch_semantic_page(params, offset, batch_size)
        entries = payload.get("data", [])
        if not entries:
            break
        for item in entries:
            paper = _map_semantic_paper(item)
            if not paper["title"] or not paper["year"]:
                continue
            if not _within_year_range(paper["year"], params):
                continue
            results.append(paper)
            remaining -= 1
            if remaining == 0:
                break
        if len(entries) < batch_size:
            break
        offset += batch_size
        if remaining > 0:
            time.sleep(1)
    return results


def _fetch_openalex_page(params: SearchParams, per_page: int, cursor: str) -> dict[str, Any]:
    query: dict[str, str] = {
        "search": params.query,
        "per-page": str(per_page),
        "cursor": cursor,
        "select": ",".join(
            [
                "id",
                "display_name",
                "publication_year",
                "publication_date",
                "primary_location",
                "authorships",
                "cited_by_count",
                "doi",
                "ids",
                "type",
                "abstract_inverted_index",
            ]
        ),
    }
    filters: list[str] = []
    if params.from_year is not None:
        filters.append(f"from_publication_date:{params.from_year}-01-01")
    if params.to_year is not None:
        filters.append(f"to_publication_date:{params.to_year}-12-31")
    if filters:
        query["filter"] = ",".join(filters)
    if params.mailto:
        query["mailto"] = params.mailto
    if params.openalex_api_key:
        query["api_key"] = params.openalex_api_key

    request = Request(
        f"{OPENALEX_WORKS_URL}?{urlencode(query)}",
        headers={"User-Agent": _user_agent(params.mailto)},
    )
    return _request_json(request, "OpenAlex")


def _fetch_arxiv_page(params: SearchParams, start: int, max_results: int) -> ET.Element:
    query = {
        "search_query": _build_arxiv_query(params.query),
        "start": str(start),
        "max_results": str(max_results),
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    request = Request(
        f"{ARXIV_QUERY_URL}?{urlencode(query)}",
        headers={"User-Agent": _user_agent(params.mailto)},
    )
    try:
        with urlopen(request, timeout=30) as response:
            return ET.fromstring(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"arXiv HTTP error {exc.code}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"arXiv request failed: {exc.reason}") from exc


def _fetch_semantic_page(params: SearchParams, offset: int, limit: int) -> dict[str, Any]:
    query = {
        "query": params.query,
        "offset": str(offset),
        "limit": str(limit),
        "fields": ",".join(
            [
                "title",
                "abstract",
                "year",
                "authors",
                "venue",
                "url",
                "citationCount",
                "externalIds",
                "publicationTypes",
            ]
        ),
    }
    headers = {"User-Agent": _user_agent(params.mailto)}
    if params.semantic_api_key:
        headers["x-api-key"] = params.semantic_api_key
    request = Request(
        f"{SEMANTIC_SEARCH_URL}?{urlencode(query)}",
        headers=headers,
    )
    return _request_json(request, "Semantic Scholar")


def _request_json(request: Request, provider_name: str) -> dict[str, Any]:
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{provider_name} HTTP error {exc.code}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"{provider_name} request failed: {exc.reason}") from exc


def _map_openalex_work(work: dict[str, Any]) -> dict[str, Any]:
    primary_location = work.get("primary_location") or {}
    source = primary_location.get("source") or {}
    authorships = work.get("authorships") or []
    ids = work.get("ids") or {}
    return {
        "title": (work.get("display_name") or "").strip(),
        "year": work.get("publication_year") or 0,
        "abstract": _decode_abstract(work.get("abstract_inverted_index")),
        "authors": _extract_openalex_authors(authorships),
        "venue": (source.get("display_name") or "").strip(),
        "url": (primary_location.get("landing_page_url") or ids.get("openalex") or "").strip(),
        "citation_count": work.get("cited_by_count") or 0,
        "doi": _normalize_doi(work.get("doi") or ids.get("doi") or ""),
        "arxiv_id": _extract_arxiv_id(ids.get("arxiv") or ""),
        "paper_type": _map_openalex_type(work.get("type") or ""),
        "sources": ["openalex"],
    }


def _map_arxiv_entry(entry: ET.Element) -> dict[str, Any]:
    title = _xml_text(entry.find("atom:title", ARXIV_NAMESPACES))
    summary = _xml_text(entry.find("atom:summary", ARXIV_NAMESPACES))
    entry_id = _xml_text(entry.find("atom:id", ARXIV_NAMESPACES))
    published = _xml_text(entry.find("atom:published", ARXIV_NAMESPACES))
    doi = _xml_text(entry.find("arxiv:doi", ARXIV_NAMESPACES))
    return {
        "title": title,
        "year": int(published[:4]) if len(published) >= 4 and published[:4].isdigit() else 0,
        "abstract": summary,
        "authors": [_xml_text(node) for node in entry.findall("atom:author/atom:name", ARXIV_NAMESPACES) if _xml_text(node)],
        "venue": "arXiv",
        "url": entry_id,
        "citation_count": 0,
        "doi": _normalize_doi(doi),
        "arxiv_id": _extract_arxiv_id(entry_id),
        "paper_type": _infer_paper_type_from_text(title),
        "sources": ["arxiv"],
    }


def _map_semantic_paper(item: dict[str, Any]) -> dict[str, Any]:
    external_ids = item.get("externalIds") or {}
    publication_types = item.get("publicationTypes") or []
    return {
        "title": (item.get("title") or "").strip(),
        "year": item.get("year") or 0,
        "abstract": (item.get("abstract") or "").strip(),
        "authors": _extract_semantic_authors(item.get("authors") or []),
        "venue": (item.get("venue") or "").strip(),
        "url": (item.get("url") or "").strip(),
        "citation_count": item.get("citationCount") or 0,
        "doi": _normalize_doi(external_ids.get("DOI") or ""),
        "arxiv_id": _extract_arxiv_id(external_ids.get("ArXiv") or ""),
        "paper_type": _map_semantic_type(publication_types, item.get("title") or ""),
        "sources": ["semantic"],
    }


def _decode_abstract(index: dict[str, list[int]] | None) -> str:
    if not index:
        return ""
    positions: dict[int, str] = {}
    for token, entries in index.items():
        for pos in entries:
            positions[pos] = token
    return " ".join(token for _, token in sorted(positions.items()))


def _extract_openalex_authors(authorships: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for authorship in authorships:
        author = authorship.get("author") or {}
        name = (author.get("display_name") or "").strip()
        if name:
            names.append(name)
    return names


def _extract_semantic_authors(authors: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for author in authors:
        name = (author.get("name") or "").strip()
        if name:
            names.append(name)
    return names


def _normalize_doi(value: str) -> str:
    normalized = value.strip()
    return normalized.removeprefix("https://doi.org/")


def _extract_arxiv_id(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        return ""
    return normalized.rstrip("/").split("/")[-1]


def _map_openalex_type(value: str) -> str:
    if value in {"review", "meta-analysis"}:
        return "survey"
    if value in {"dataset", "reference-entry"}:
        return "benchmark"
    if value in {"paratext", "editorial"}:
        return "application"
    return "method"


def _map_semantic_type(values: list[str], title: str) -> str:
    lowered_values = {value.lower() for value in values}
    if "review" in lowered_values:
        return "survey"
    if "systematicreview" in lowered_values:
        return "survey"
    return _infer_paper_type_from_text(title)


def _infer_paper_type_from_text(text: str) -> str:
    lowered = text.lower()
    if "survey" in lowered or "review" in lowered:
        return "survey"
    if "benchmark" in lowered:
        return "benchmark"
    if "system" in lowered:
        return "system"
    return "method"


def _build_arxiv_query(query: str) -> str:
    tokens = [token.strip() for token in query.split() if token.strip()]
    if not tokens:
        return "all:*"
    return " AND ".join(f"all:{token}" for token in tokens)


def _within_year_range(year: int, params: SearchParams) -> bool:
    if params.from_year is not None and year < params.from_year:
        return False
    if params.to_year is not None and year > params.to_year:
        return False
    return True


def _xml_text(node: ET.Element | None) -> str:
    if node is None or node.text is None:
        return ""
    return " ".join(node.text.split())


def _user_agent(mailto: str) -> str:
    if mailto:
        return f"paper-pipeline-prototype/0.1 ({mailto})"
    return "paper-pipeline-prototype/0.1"
