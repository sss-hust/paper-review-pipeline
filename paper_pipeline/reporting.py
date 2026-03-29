from __future__ import annotations

from paper_pipeline.models import ExtractedPaper, FieldSynthesis


def render_report(
    field: str,
    scope: str,
    time_range: str,
    focus: list[str],
    records: list[ExtractedPaper],
    synthesis: FieldSynthesis,
) -> str:
    lines: list[str] = []
    lines.append(f"# {field} 领域综述报告")
    lines.append("")
    lines.append("## 1. 研究范围定义")
    lines.append("")
    lines.append(f"- 主题：{field}")
    lines.append(f"- 范围：{scope}")
    lines.append(f"- 时间范围：{time_range}")
    lines.append(f"- 关注点：{', '.join(focus) if focus else '未指定'}")
    lines.append(f"- 语料规模：{len(records)} 篇论文")
    lines.append("")
    lines.append("## 2. 阶段概览")
    lines.append("")
    lines.append("| 阶段 | 时间 | 核心问题 | 代表论文 |")
    lines.append("| --- | --- | --- | --- |")
    for stage in synthesis.stages:
        reps = "; ".join(stage.representative_papers[:3])
        lines.append(f"| {stage.name} | {stage.years} | {stage.core_problem} | {reps} |")
    lines.append("")
    lines.append("## 3. 各阶段展开")
    lines.append("")
    for stage in synthesis.stages:
        lines.append(f"### {stage.name}")
        lines.append("")
        lines.append(f"- 核心问题：{stage.core_problem}")
        lines.append(f"- 代表论文：{', '.join(stage.representative_papers)}")
        lines.append(f"- 主导方法：{', '.join(stage.dominant_methods) if stage.dominant_methods else '当前信号不足'}")
        lines.append(f"- 阶段意义：{stage.why_it_mattered}")
        lines.append(f"- 遗留局限：{', '.join(stage.limitations_left) if stage.limitations_left else '当前未抽取到明确局限'}")
        lines.append("")
    lines.append("## 4. 主要方法主线")
    lines.append("")
    for item in synthesis.method_families:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## 5. 当前瓶颈")
    lines.append("")
    for item in synthesis.open_problems[:5]:
        lines.append(f"- {item}")
    if not synthesis.open_problems:
        lines.append("- 当前摘要中未抽取到稳定的未解问题信号。")
    lines.append("")
    lines.append("## 6. 后续跟踪建议")
    lines.append("")
    for item in synthesis.watchlist:
        lines.append(f"- {item}")
    if not synthesis.watchlist:
        lines.append("- 当前未生成跟踪建议。")
    lines.append("")
    lines.append("## 7. 证据说明")
    lines.append("")
    lines.append("- 当前原型主要基于标题和摘要生成。")
    lines.append("- 论文级抽取结果见 `extracted_records.json`。")
    lines.append("- 若用于高风险或正式研究结论，仍应补充全文核查。")
    return "\n".join(lines)
