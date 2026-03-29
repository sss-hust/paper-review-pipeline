# 协作说明

## 分支策略

- `main`：始终保持可运行
- `feature/*`：新功能开发
- `fix/*`：缺陷修复
- `docs/*`：文档与 skill 文案更新

## 提交流程

1. 从 `main` 拉最新代码
2. 创建功能分支
3. 完成代码、skill、文档改动
4. 本地验证核心命令可运行
5. 提交 PR
6. 通过 review 后合并

## 提交范围

建议提交以下内容：

- `paper_pipeline/` 代码
- `.codex/skills/paper-review-pipeline/` skill 定义
- `examples/` 示例输入
- `README.md` 与相关文档

不要提交以下内容：

- `runs/`、`outputs/`、`reports/` 等运行产物
- 临时日志和缓存
- 私有 API key
- 本地 IDE 或虚拟环境文件

## Commit 建议

建议使用简短、可读的前缀：

- `feat:`
- `fix:`
- `docs:`
- `refactor:`
- `chore:`

示例：

```text
feat: 增加 arxiv 检索源
docs: 更新 skill 输出语言约束
fix: 修复 arxiv DOI 归一化逻辑
```

## 最低验证

提交前至少做一次本地验证：

```powershell
python -m paper_pipeline run `
  --input examples/demo-rag-papers.json `
  --output runs/smoke-test `
  --field "检索增强生成" `
  --focus 方法 系统 评测 `
  --time-range 2020-2025
```

如果改动了在线检索，再补一次：

```powershell
python -m paper_pipeline search `
  --query "retrieval augmented generation" `
  --output runs/search-smoke-test `
  --field "检索增强生成" `
  --providers openalex arxiv `
  --limit 10 `
  --from-year 2020 `
  --to-year 2025 `
  --focus 方法 系统
```
