---
task_id: "056"
target_version: "v2.2.0"
title: "v2.2.0 演进蓝图制定（三轴正交规则体系、Rule Pack 与 FastAPI 全栈）"
status: "Accepted"
branch: "docs/056-v22-blueprint"
date: "2026-12-23"
---

# 056：v2.2.0 演进蓝图制定（三轴正交规则体系、Rule Pack 与 FastAPI 全栈）

## 1. 背景与目标

`v2.1.0` 已围绕 Django / DRF 完成 36 条活跃规则、四模块展示工作台与冻结归档。在规划 `v2.2.0` 向 FastAPI 拼装生态（FastAPI + Pydantic / `pydantic-settings` + SQLAlchemy + Alembic）扩展时，暴露出旧单轴分类 `rule_family` 混杂、`applicability` 缺乏机器可读枚举、默认预设绑死 DRF 全家桶、核心引擎与 `gatekeeper.py` 存在框架硬编码等结构性问题。

本任务目标为制定并落盘可执行的 `v2.2.0` 阶段演进蓝图（[`v2.2-blueprint.md`](v2.2-blueprint.md)），锁定以下契约与规划：

1. **三轴正交规则分类与 36+5 规则完整对账**：明确 `domain` + `quality_attr` + `breaking_impact`、`language` + `pack` + `requires` 与策略执行轴的分工，完成全部 36 条活跃规则与 5 条 `draft` 研究项的 Pack 归属及重叠处置；
2. **声明式 Preset、优先级与 `config_digest` 兼容定义**：给出 `PresetSelector`、4 套既有 DRF 预设精确对账、L1–L5 解析优先级（含 monorepo 依赖扫描）、`config.snapshot.v3` 前向稳定摘要与 `legacy_v2_config_digest` 投影兼容契约；
3. **栈激活 vs PR 上下文状态契约**：明确分离 `excluded_by_stack`、`disabled_rules`、`context_not_established` 与真实静态分析边界，保持 `rule_outcomes` 严格三态；
4. **`PackManifest` 运行时职责、测试标准与 FastAPI 全栈及公开仓实证路线**：定义统一收集器、`GatekeeperHook` 与“零改核心引擎”三级测试标准，规划 `fastapi`、`pydantic`、`sqlalchemy`、`alembic` 4 个新 Pack（约 20 条规则）及公开开源 FastAPI 仓库独立实证方案（与自有项目 dogfooding 物理区分）。

## 2. 范围与边界

### 纳入范围

- 新增活动阶段蓝图：[`docs/tasks/v2.2-blueprint.md`](v2.2-blueprint.md)；
- 新增本任务记录：[`docs/tasks/056-v22-blueprint.md`](056-v22-blueprint.md)；
- 更新活动任务工作区索引：[`docs/tasks/README.md`](README.md)；
- 刷新标准任务模板：[`docs/tasks/_task-template.md`](_task-template.md)（清除 `v1.x` 遗留术语，对齐 `v2.1` 全量校验命令与 `v2.2` 正交规则表/兼容提示）。

### 不做事项（技术边界）

- 不修改任何后端/前端源代码、`rule-registry.json`、OpenAPI 契约、黄金基准或内置 36 条展示样本；
- 不在本任务中创建或修改 `docs/schemas/` 下的 JSON Schema（`rule-registry.v2` Schema 实施留待 `Batch 1 / Task 057`）；
- 不回写已冻结的 `docs/versions/v1.0.0/`–`v2.1.0/` 与 `docs/evaluation/formal-v2.0/`；
- 不执行公开 FastAPI 仓库拉取或实证批跑（留待 `Batch 4 / Task 062`）。

## 3. 技术方案与契约设计

### 核心方案

- **三轴正交与 ID 不可变**：保留 `rule_id` 永不重命名，引入 `quality_attr` 与 `breaking_impact` 拆解旧 `rule_family` 的职责混杂；以单值 `pack` + `requires` 表达机器可读技术归属，并确立 Pack 划分双判据（独立存在性 + 规则成体系度）。
- **现有 36 条规则无损对账**：`python`（12）+ `workflow`（1）+ `django`（12，含 2 条重叠项归入）+ `drf`（11，`requires: ["django"]`）= `36`；`quality_attr` 合计 `security 16 / reliability 11 / compatibility 7 / maintainability 1 / process 1 = 36`；`breaking_impact` 合计 `breaking 10 / none 26 = 36`。
- **前向稳定摘要与零漂移投影**：规划 `config.snapshot.v3` 仅对 `active_packs` 内 `enabled_rules` 集合求哈希，并通过 `legacy_v2_config_digest` 校验 `v2.1.0` 4 套 DRF 预设摘要（`fbac90834798a647`、`1b07a11a578cd126`、`7fa145da8c573a60`、`91adc855f7f30d9e`）。
- **插件化标准与 FastAPI 现代拼装栈覆盖**：定义 `PackManifest` / `CollectorBatchResult` / `GatekeeperHook` 与三级“无需改核心引擎”守卫标准；按真实 FastAPI 分层项目模式规划 `fastapi`（6–7 条）、`pydantic`（4–5 条，含 `pydantic-settings`）、`sqlalchemy`（4–5 条）与 `alembic`（4 条，含 `drop_table`/`drop_column` Gatekeeper）共约 20 条规则，并纳入 monorepo 依赖扫描、同步 `def` 端点、泛型 `response_model=Page[T]`、自定义 `Depends(...)` 与常量 SQL 探活降噪边界。
- **双轨验证隔离**：规划新建 `docs/evaluation/formal-v2.2/` 执行公开开源 FastAPI 仓库独立无偏实证，将自有项目 dogfooding 严格作为独立可用性案例记录，两者不混用统计口径。

### 契约与兼容性

- **阶段 Schema 与接口**：本任务仅输出设计蓝图，不改变任何运行时代码、API 路径、OpenAPI 契约或 `prisk.*.v2` 数据 Schema；
- **评分与权重基线**：36 条活跃规则、4 套 DRF 预设权重与 `config_digest` 保持 `v2.1.0` 原貌；
- **历史快照兼容**：已冻结的 `docs/versions/` 与 `docs/evaluation/` 目录零改动。

## 4. 交付物与改动清单

### 改动文件

- **文档资产**：
  - [`docs/tasks/v2.2-blueprint.md`](v2.2-blueprint.md)：`v2.2.0` 完整演进蓝图（含架构图、36+5 规则完整对账表、Preset 选择器与摘要兼容定义、4 层状态契约、`PackManifest` 契约与测试标准、FastAPI 全栈 4 包规划、公开仓实证与分批路线）；
  - [`docs/tasks/056-v22-blueprint.md`](056-v22-blueprint.md)：本任务记录；
  - [`docs/tasks/_task-template.md`](_task-template.md)：清除 `v1.x` 遗留引用（`v1.2-entry.md`、`stage03`–`stage08`、`Stage04`、`unsupported_stage04_details`、`maximum_points=10`、`backend/data/demo/`、`unavailable`），对齐 `AGENTS.md` 全量校验命令表，并预留 `v2.2` 正交规则列与兼容检查提示；
  - [`docs/tasks/README.md`](README.md)：登记活动阶段蓝图与 `Task 056`，更新下一个未使用编号为 **`057`**。

## 5. 验证与验收

### 验收要点

- 蓝图完整覆盖 4 项核心契约（36 条现有规则 Pack 映射对账、Preset 选择器/优先级/`config_digest` 兼容、栈激活 vs 上下文状态契约、`PackManifest` 职责与零改核心引擎测试标准）；
- 全部数值对账（`12+1+12+11=36`、`16+11+7+1+1=36`、`10+26=36`、4 套预设数量 `36/18/16/20` 与 16 位 `config_digest`）均与当前仓库代码及 `rule-registry.json` 一致；
- 蓝图清晰区分公开开源 FastAPI 仓库独立实证与自有项目 dogfooding，且不含目标私有项目的本地绝对路径或敏感信息；
- 蓝图 `v2.2-blueprint.md` 明确补充“先验定权、不拟合目标分布、仅排查高噪/塌缩/误伤”口径；
- `_task-template.md` 保持六节结构简洁一致，无 `v1.x` 遗留术语（`stage0x` / `Stage04` / `maximum_points` / `backend/data/demo/` / `v1.2-entry.md`），且含完整校验命令表；
- 本次新增/修改 Markdown 文档内相对链接零断链，`git diff --check` 零空白错误。

### 执行检查

| 验证项 | 执行命令 / 校验方式 | 结果 |
| :--- | :--- | :--- |
| 蓝图 36+5 规则表与登记册核对 | 本地 Python 核对脚本（对比 `backend/data/rules/rule-registry.json`） | 通过（`36 / 36` 活跃规则逐字段零差异，`5 / 5` `draft` 齐全；`security 16 / reliability 11 / compatibility 7 / maintainability 1 / process 1`；`breaking 10 / none 26`；`34 validated / 2 implemented`；`gatekeeper = 3`） |
| 相对路径链接校验 | 本地 Python 链接检查（覆盖 `v2.2-blueprint.md`、`056-v22-blueprint.md`、`docs/tasks/README.md`、`_task-template.md`） | 通过（`34 / 34` 零断链） |
| 模板 `v1.x` 遗留词扫描 | 本地 Python 检查（`stage0[0-9]\|Stage04\|v1\.2-entry\|maximum_points\|data/demo\|\bunavailable\b`） | 通过（`0` 命中） |
| 私有路径与敏感词检查 | 本地 Python 扫描 | 通过（`0` 命中本地绝对路径或敏感配置字段） |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 空白与格式检查 | `git diff --check` | 通过（`0` 错误） |

> 本任务为纯文档蓝图制定，未修改任何后端/前端源代码、Schema 或样本数据，因此跳过后端单元测试、`golden-bench`、前端 Node 单测及前端 `lint / typecheck / build`。

## 6. 已知限制与残余风险

- **实证仓库待开工核实**：`docs/evaluation/formal-v2.2/` 拟采用的公开开源 FastAPI 仓库名单与具体抽样配额将在 `Task 062` 启动时按当时活跃度、依赖栈完整度与 PR 规模正式锁定。
- **规则明细待实施阶段细化**：`v2.2-blueprint.md` 中新增 4 个 Pack 的约 20 条规则当前为设计规格，精确 AST 触发闭集、误报排除边界与黄金用例将在 `Task 059` / `Task 060` 落地并同步生成规则卡片。
- **任务编号占位**：后续 `Task 057`–`063` 为规划编号，实际开工时以 [`docs/tasks/README.md`](README.md) 最新可用编号为准。
