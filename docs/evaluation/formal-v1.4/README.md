# v1.4.0 正式实证评估资产说明 (`docs/evaluation/formal-v1.4/`)

本目录承载 `v1.4.0`（规模型实证打靶与权重校准）的有效性验证方案、评估协议、永久隔离清单、端到端闭集黄金验证报告及后续真实 PR 样本与汇总产物。本目录与 `v1.0.0` 调研集及 [`pilot-v1.1/`](../pilot-v1.1/README.md) 先导试点保持严格物理隔离。

## 目录内容

| 文件 | 用途 | 状态 |
| :--- | :--- | :---: |
| [`ADR-0002`](../../adr/0002-v14-pragmatic-validation-plan.md) | 现行架构决策：四步务实有效性验证闭环、暂不做 GitHub 弱标签、锁定双层外部对照仓 `saleor/saleor`（非 DRF 退避）与 `DefectDojo/django-DefectDojo`（真实 DRF 迁移） | `Accepted`（Task 033） |
| [`validation-strategy.md`](validation-strategy.md) | `v1.4.0` 有效性验证方案总纲：四步闭环、规则举证责任分层与落地节奏 | 已对齐 `ADR-0002`（Task 033） |
| [`protocol.md`](protocol.md) | 正式实证评估基础协议：136 条物理隔离红线、NetBox 双轨与双外部对照仓抽样口径、`analyze_branches` 执行规范 | 已对齐 `ADR-0002`（Task 033） |
| [`golden-benchmark-report.md`](golden-benchmark-report.md) / [`.json`](golden-benchmark-report.json) | 24 条研究规则端到端闭集黄金验证报告（走完整 `analyze_branches` 管线，逐条核验 `Hit / NotFound / Unanalyzed`、Gatekeeper 与阈值参数） | 已实跑固化（Task 033） |
| [`annotation-guide.md`](annotation-guide.md) | 真实 `Hit` 切片透明审阅与四值归类格式参考（`prisk.eval.annotation.v1`） | 辅助参考（Task 033 对齐） |
| [`exclusion-list.json`](exclusion-list.json) | 机器可读的永久排除清单：合并导出 `v1.0.0`（120 条）与 `v1.1.0`（16 条）共 136 个 NetBox PR 编号及源 SHA-256 指纹 | 已同步生成（Task 031） |

## 常用 CLI 命令

所有命令在仓库根目录通过 `backend/.venv/Scripts/python.exe`（设置 `PYTHONPATH=backend`）运行：

```powershell
$env:PYTHONPATH = "backend"

# 1. 一键运行 24 条研究规则端到端闭集黄金验证集并刷新报告
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench `
  --json-output docs/evaluation/formal-v1.4/golden-benchmark-report.json `
  --markdown-output docs/evaluation/formal-v1.4/golden-benchmark-report.md

# 2. 校验 exclusion-list.json 与 v1.0.0/v1.1.0 源清单严格同步（136 条，交叉重叠 0）
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli sync-exclusion --check

# 3. 校验任意正式数据集 JSONL / 清单与永久排除清单零重叠、无重复且含合法 SHA
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli check-isolation path/to/formal-track-a.jsonl --require-track
```

> 注：Task `033` 已完成四步务实方案定案、24 条规则三方规范对齐以及端到端闭集黄金验证集；下一步 Task `034` 将 `eval_cli` 聚合与对比入口直接适配 `analyze_branches` 的 `stage08.branch-report.v1`，并在 NetBox、`saleor/saleor` 与 `DefectDojo/django-DefectDojo` 上开展隔离真实 PR 采跑与 `Hit` 切片体检。
