# Prisk v2.2 公开 FastAPI 开源仓实证与真实项目试跑资产（`formal-v2.2`）

本目录保存 Task `063` 与 Task `064` 针对 Prisk `v2.2.0`（三轴正交规则体系、`PackManifest` 插件化骨架、零配置栈探测与 `fastapi`/`pydantic`/`sqlalchemy`/`alembic` 4 个新规则包共 21 条规则）的独立实证评估资产，与已冻结的 [`formal-v2.0/`](../formal-v2.0/README.md)（DRF 3 仓 240 PR）、[`formal-v1.4/`](../formal-v1.4/README.md) 及 [`pilot-v1.1/`](../pilot-v1.1/README.md) 保持严格物理隔离。

> **三轨物理隔离声明**：本目录内的 **① 首轮双仓收敛实证（`runs/v2.2-public-fastapi/`，120 PR）**、**② 第三仓零介入样本外盲测固化快照（`runs/v2.2-mealie-heldout/`，120 PR）与最终三仓统一评估（`runs/v2.2-public-3repo-240/`，240 PR）**、以及 **③ 自有 Monorepo 试跑案例（`dogfooding/eiheizone-case-study.md`，30 提交）**在存储路径与统计口径上严格物理隔离，互不混用；自有项目报告经严格脱敏，零本机绝对路径与私有凭据。

## 目录结构

- [`protocol.md`](protocol.md)：三仓选型核验依据、时间窗、双轨抽样参数、零介入盲测协议、四层状态守恒与定向增强规范。
- `datasets/`：三个公开开源 FastAPI 全栈仓库按确定性种子抽取的 **240 条** 隔离已合并 PR（`180` 无偏随机 + `60` 靶向，与 DRF `formal-v2.0` 严格对称）：
  - `Netflix/dispatch`（45 随机 + 15 靶向 = 60 PR）
  - `polarsource/polar`（45 随机 + 15 靶向 = 60 PR）
  - `mealie-recipes/mealie`（90 随机 + 30 靶向 = 120 PR）
- `runs/v2.2-public-fastapi/`（Task `063` 双仓 120 PR 收敛复验基线）：
  - `reports-120-v22.jsonl`、`hit-slices-review.md`、`rare-rules-existence-probe.json`、`v22-empirical-report.{md,json}`。
- `runs/v2.2-mealie-heldout/`（Task `064` **零介入样本外盲测永久固化快照**，未修改 063 任何规则代码直接运行）：
  - `reports-120-mealie-blind.jsonl`、`hit-slices-mealie-blind.md`、`v22-mealie-blind-report.{md,json}`。
- `runs/v2.2-public-3repo-240/`（Task `064` 最终 **3 仓 240 PR 统一实证报告**，含 5 项通用增强后的盲测前后对照与 25 笔三仓稀缺规则探针）：
  - `reports-240-v22.jsonl`、`hit-slices-review-240.md`、`rare-rules-existence-probe.json`、`v22-empirical-report-240.{md,json}`。
- `dogfooding/`：
  - [`eiheizone-case-study.md`](dogfooding/eiheizone-case-study.md) & [`eiheizone-summary.json`](dogfooding/eiheizone-summary.json)：自有 FastAPI Monorepo 真实开发场景只读试跑与脱敏结构化摘要（独立于公开 240 PR 统计）。
