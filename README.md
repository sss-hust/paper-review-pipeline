# 论文综述流水线原型

这是一个面向“快速了解某一研究方向发展历程”的本地原型仓库，目标不是堆砌摘要，而是围绕以下问题生成结构化综述：

- 这个方向是如何演进到今天的
- 每个阶段的核心问题是什么
- 这些问题分别是怎么被解决的
- 还有哪些问题没有真正解决

仓库同时包含两部分：

- `paper_pipeline/`：可运行的论文检索与综述流水线
- `.codex/skills/paper-review-pipeline/`：配套的 workspace skill

## 当前能力

- 支持从 `json`、`jsonl`、`csv` 导入论文元数据
- 支持在线检索 `OpenAlex`、`arXiv`、`Semantic Scholar`
- 支持多源聚合、去重、结构化抽取与阶段总结
- 默认生成中文中间产物与中文报告
- 支持把 skill 与代码放在同一仓库中共同演进

## 当前边界

- 暂不读取 PDF 全文
- 暂不依赖外部 LLM
- 抽取质量仍依赖元数据与摘要质量
- `Semantic Scholar` 公共接口容易触发 `429`

## 目录结构

```text
paper-review-pipeline/
├─ .codex/
│  └─ skills/
│     └─ paper-review-pipeline/
├─ examples/
├─ paper_pipeline/
└─ README.md
```

## 环境要求

- Python 3.11 或更高
- 当前核心流水线仅依赖 Python 标准库

## 快速开始

在仓库根目录运行本地数据流水线：

```powershell
python -m paper_pipeline run `
  --input examples/demo-rag-papers.json `
  --output runs/demo-zh `
  --field "检索增强生成" `
  --focus 方法 系统 评测 `
  --time-range 2020-2025
```

在线检索并直接生成综述：

```powershell
python -m paper_pipeline search `
  --query "retrieval augmented generation" `
  --output runs/rag-online `
  --field "检索增强生成" `
  --providers openalex arxiv semantic `
  --limit 30 `
  --from-year 2020 `
  --to-year 2025 `
  --focus 方法 系统 评测
```

## 典型输出

输出目录通常会包含：

- `openalex_results.json`
- `arxiv_results.json`
- `semantic_results.json`
- `provider_errors.json`
- `search_results.json`
- `normalized_papers.json`
- `extracted_records.json`
- `synthesis.json`
- `report.md`

这些文件属于运行产物，默认不纳入 Git 版本控制。

## Skill 说明

`paper-review-pipeline` skill 位于：

- `.codex/skills/paper-review-pipeline/SKILL.md`

如果你在这个项目目录内启动 Codex，它会把这套 skill 视为当前 workspace skill。

## 协作建议

- `main` 分支只保留可运行版本
- 新功能走独立分支
- 通过 PR 合并代码与 skill 改动
- 运行产物、缓存和私有 API key 不要提交

更具体的协作约定见：

- `CONTRIBUTING.md`
