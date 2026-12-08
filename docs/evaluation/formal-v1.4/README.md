# v1.4.0 正式实证评估资产说明 (`docs/evaluation/formal-v1.4/`)

本目录承载 `v1.4.0`（规模型实证打靶与权重校准）的有效性验证方案、评估协议、永久隔离清单、端到端闭集黄金验证报告以及 76 条 / 152 条隔离真实 PR 实证产物。本目录与 `v1.0.0` 调研集及 [`pilot-v1.1/`](../pilot-v1.1/README.md) 先导试点保持严格物理隔离，并已随 [`docs/versions/v1.4.0/`](../../versions/v1.4.0/README.md) 里程碑一并冻结。

## 目录内容

| 文件 | 用途 | 状态 |
| :--- | :--- | :---: |
| [`ADR-0002`](../../adr/0002-v14-pragmatic-validation-plan.md) | 现行架构决策：四步务实有效性验证闭环、暂不做 GitHub 弱标签、锁定双层外部对照仓 `saleor/saleor`（非 DRF 退避）与 `DefectDojo/django-DefectDojo`（真实 DRF 迁移） | `Accepted`（Task 033） |
| [`validation-strategy.md`](validation-strategy.md) | `v1.4.0` 有效性验证方案总纲：四步闭环、规则举证责任分层与落地节奏 | 已对齐 `ADR-0002`（Task 033） |
| [`protocol.md`](protocol.md) | 正式实证评估基础协议：136 条物理隔离红线、NetBox 双轨与双外部对照仓抽样口径、`analyze_branches` 执行规范 | 已对齐 `ADR-0002`（Task 033） |
| [`golden-benchmark-report.md`](golden-benchmark-report.md) / [`.json`](golden-benchmark-report.json) | 24 条研究规则端到端闭集黄金验证报告（79 用例走完整 `analyze_branches` 管线，逐条核验 `Hit / NotFound / Unanalyzed`、Gatekeeper 与阈值参数） | 已实跑固化（Task 033 / 038 刷新） |
| [`runs/v1.4-formal/empirical-health-report.md`](runs/v1.4-formal/empirical-health-report.md) / [`.json`](runs/v1.4-formal/empirical-health-report.json) | 76 条四轨隔离真实 PR（NetBox 随机 36 + 靶向 12 + Saleor 12 + DefectDojo 16）三态分布、高噪候选与预设初跑体检报告 | 已实跑固化（Task 034，Batch 1 冻结） |
| [`runs/v1.4-formal/hit-slices-review.md`](runs/v1.4-formal/hit-slices-review.md) | 24 条研究规则在 76 条真实 PR 中触发的全部 552 条 `Hit` 代码切片透明审阅清单 | 已实跑固化（Task 034，Batch 1 冻结） |
| [`runs/v1.4-formal/calibration-report.md`](runs/v1.4-formal/calibration-report.md) / [`.json`](runs/v1.4-formal/calibration-report.json) | 76 条真实 PR 离线重算的校准前后预设对比、高噪治理减噪量化、四组队列分层表现与 Gatekeeper 单刀消融报告 | 已实跑固化（Task 035，Batch 1 冻结） |
| [`runs/v1.4-formal-scaleup/system-evaluation-report.md`](runs/v1.4-formal-scaleup/system-evaluation-report.md) & [`distribution-audit.md`](runs/v1.4-formal-scaleup/distribution-audit.md) | 扩样至 **152 条** 隔离真实 PR（NetBox 104 + DefectDojo 28 + Saleor 20）的分布形态、Batch 1 vs Batch 2 样本外盲测、权重消融/±1 扰动敏感性与客观不足评估报告 | 已实跑固化（Task 037 / 038 刷新） |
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

# 3. 校验四轨正式数据集与永久排除清单零重叠、跨轨无重复且含合法 SHA/track
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli check-isolation `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-a.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-b.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/saleor-external.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/defectdojo-external.jsonl `
  --require-track

# 4. 基于 analyze_branches 批跑隔离真实 PR（支持断点续跑）并生成体检报告与 Hit 切片审阅清单
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli run-batch `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-a.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-b.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/saleor-external.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/defectdojo-external.jsonl `
  --preset balanced `
  --output docs/evaluation/formal-v1.4/runs/v1.4-formal/reports.jsonl

backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli aggregate `
  --reports docs/evaluation/formal-v1.4/runs/v1.4-formal/reports.jsonl `
  --preset legacy_baseline --preset balanced --preset security_focus --preset framework_upgrade --preset daily_review `
  --json-output docs/evaluation/formal-v1.4/runs/v1.4-formal/empirical-health-report.json `
  --markdown-output docs/evaluation/formal-v1.4/runs/v1.4-formal/empirical-health-report.md `
  --hit-slices-output docs/evaluation/formal-v1.4/runs/v1.4-formal/hit-slices-review.md

# 5. 基于固化 reports.jsonl 离线复现校准前后对比、降噪统计与 Gatekeeper 单刀消融报告
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli calibration-report `
  --reports docs/evaluation/formal-v1.4/runs/v1.4-formal/reports.jsonl `
  --json-output docs/evaluation/formal-v1.4/runs/v1.4-formal/calibration-report.json `
  --markdown-output docs/evaluation/formal-v1.4/runs/v1.4-formal/calibration-report.md

# 6. 基于 152 条扩样全集运行分布形态、样本外稳定性、权重消融与 ±1 扰动敏感性审计
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli distribution-audit `
  --reports docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/reports-152.jsonl `
  --batch1-reports docs/evaluation/formal-v1.4/runs/v1.4-formal/reports.jsonl `
  --json-output docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/distribution-audit.json `
  --markdown-output docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/distribution-audit.md
```

> 注：Task `037` 已在严格物理隔离下将正式实证样本扩至 **152 条**（Batch 1 76 条 + 全新盲测 Batch 2 76 条，含 NetBox 104 条），Task `038` 修复两处误报并刷新黄金集（`79 / 79`）与 152 条离线评估报告。本目录产物已随 `v1.4.0` 归档冻结。
