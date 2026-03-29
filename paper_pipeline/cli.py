from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from paper_pipeline.io import (
    extracted_to_dicts,
    load_papers,
    load_papers_from_dicts,
    papers_to_dicts,
    synthesis_to_dict,
    write_json,
    write_markdown,
)
from paper_pipeline.models import Paper
from paper_pipeline.pipeline import run_pipeline
from paper_pipeline.providers import SearchParams, normalize_provider_name, search_providers
from paper_pipeline.reporting import render_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="论文综述流水线原型")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="运行本地文件流水线")
    run_parser.add_argument("--input", required=True, help="输入文件：json、jsonl 或 csv")
    run_parser.add_argument("--output", required=True, help="输出目录")
    run_parser.add_argument("--field", required=True, help="领域名称")
    run_parser.add_argument("--scope", default="", help="可选的范围说明")
    run_parser.add_argument("--focus", nargs="*", default=[], help="关注维度")
    run_parser.add_argument("--time-range", default="unspecified", help="时间范围标签")

    search_parser = subparsers.add_parser("search", help="在线检索论文并运行流水线")
    search_parser.add_argument("--query", required=True, help="检索词")
    search_parser.add_argument("--output", required=True, help="输出目录")
    search_parser.add_argument("--field", required=True, help="领域名称")
    search_parser.add_argument("--provider", default="openalex", help="单个检索源，兼容旧参数")
    search_parser.add_argument("--providers", nargs="+", default=None, help="多个检索源：openalex arxiv semantic")
    search_parser.add_argument("--limit", type=int, default=50, help="最多抓取的论文数")
    search_parser.add_argument("--from-year", type=int, default=None, help="起始年份")
    search_parser.add_argument("--to-year", type=int, default=None, help="结束年份")
    search_parser.add_argument("--scope", default="", help="可选的范围说明")
    search_parser.add_argument("--focus", nargs="*", default=[], help="关注维度")
    search_parser.add_argument("--time-range", default="unspecified", help="时间范围标签")
    search_parser.add_argument("--api-key", default="", help="兼容旧参数，等价于 Semantic Scholar API key")
    search_parser.add_argument("--openalex-api-key", default="", help="OpenAlex API key")
    search_parser.add_argument("--semantic-api-key", default="", help="Semantic Scholar API key")
    search_parser.add_argument("--mailto", default="", help="联系邮箱，用于礼貌访问公共接口")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return run_command(args)
    if args.command == "search":
        return search_command(args)
    parser.error(f"Unknown command: {args.command}")
    return 2


def run_command(args: argparse.Namespace) -> int:
    papers = load_papers(args.input)
    return write_pipeline_outputs(
        papers=papers,
        output_dir=Path(args.output),
        field=args.field,
        scope=args.scope,
        focus=args.focus,
        time_range=args.time_range,
    )


def search_command(args: argparse.Namespace) -> int:
    providers = args.providers or [args.provider]
    normalized_providers = [normalize_provider_name(provider) for provider in providers]
    params = SearchParams(
        query=args.query,
        limit=args.limit,
        from_year=args.from_year,
        to_year=args.to_year,
        openalex_api_key=args.openalex_api_key,
        semantic_api_key=args.semantic_api_key or args.api_key,
        mailto=args.mailto,
    )
    raw_results_by_provider, provider_errors = search_providers(normalized_providers, params)
    merged_raw_results = _flatten_results(raw_results_by_provider)
    papers = load_papers_from_dicts(merged_raw_results)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    for provider_name, provider_results in raw_results_by_provider.items():
        write_json(output_dir / f"{provider_name}_results.json", provider_results)
    if provider_errors:
        write_json(output_dir / "provider_errors.json", provider_errors)
        for provider_name, message in provider_errors.items():
            print(f"检索源告警 [{provider_name}]：{message}")
    write_json(output_dir / "search_results.json", merged_raw_results)
    return write_pipeline_outputs(
        papers=papers,
        output_dir=output_dir,
        field=args.field,
        scope=args.scope or _build_search_scope(normalized_providers, args),
        focus=args.focus,
        time_range=_resolve_time_range(args),
    )


def write_pipeline_outputs(
    papers: list[Paper],
    output_dir: Path,
    field: str,
    scope: str,
    focus: list[str],
    time_range: str,
) -> int:
    result = run_pipeline(
        papers=papers,
        field=field,
        time_range=time_range,
        focus=focus,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "normalized_papers.json", papers_to_dicts(result.normalized_papers))
    write_json(output_dir / "extracted_records.json", extracted_to_dicts(result.extracted_records))
    write_json(output_dir / "synthesis.json", synthesis_to_dict(result.synthesis))
    report = render_report(
        field=field,
        scope=scope or result.synthesis.scope,
        time_range=time_range,
        focus=focus,
        records=result.extracted_records,
        synthesis=result.synthesis,
    )
    write_markdown(output_dir / "report.md", report)
    print(f"已将流水线产物写入 {output_dir}")
    return 0


def _flatten_results(raw_results_by_provider: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for provider_results in raw_results_by_provider.values():
        merged.extend(provider_results)
    return merged


def _build_search_scope(providers: list[str], args: argparse.Namespace) -> str:
    provider_text = ", ".join(providers)
    year_text = _resolve_time_range(args)
    return f"在线检索来源={provider_text}；检索词={args.query}；年份范围={year_text}"


def _resolve_time_range(args: argparse.Namespace) -> str:
    if args.time_range != "unspecified":
        return args.time_range
    if args.from_year is not None or args.to_year is not None:
        start = str(args.from_year) if args.from_year is not None else "不限"
        end = str(args.to_year) if args.to_year is not None else "不限"
        return f"{start}-{end}"
    return "未指定"
