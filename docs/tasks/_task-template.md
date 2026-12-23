---
task_id: "NNN"
target_version: "vX.Y.Z"
title: "任务标题"
status: "In Progress"
branch: "<type>/NNN-short-name"
date: "YYYY-MM-DD"
---

# NNN：任务标题

## 1. 背景与目标

说明本任务承接的阶段入口（如 `v2.2-blueprint.md`）、前序任务遗留项或待解决的具体问题，明确本任务完成后要达成的核心工程或研究目标。

## 2. 范围与边界

### 纳入范围

- 列出本任务实际落地的事项（如具体规则 ID、Rule Pack、功能模块、实验协议或文档资产）。

### 不做事项（技术边界）

- 列出与本任务相邻但明确排除的**技术或业务边界**（如不做跨文件调用图/污点追踪、不扫描第三方已安装包、不改变既有预设阈值等）。

## 3. 技术方案与契约设计

### 核心方案

按任务类型侧重说明关键设计与实现机制：

- **规则与 Rule Pack 任务**：说明 AST/Diff 比较单位、触发与排除闭集，以及三态引擎（`Hit` / `NotFound` / `Unanalyzed` 及其原因码：`context_not_established`、`missing_framework_context`、`unsupported_structure_details`、`path_classification_unavailable`、`prior_stage_unavailable`）的判定边界；若涉及栈激活，区分 `excluded_by_stack` 与 `Unanalyzed`。
- **系统架构与工作台任务**：说明模块分层职责、数据流转链路、状态管理或接口/类型契约设计。
- **实验评估与文档规范任务**：说明抽样与物理隔离协议（区分公开开源仓实证与展示样本/dogfooding）、文档重构逻辑或规范对齐原则。

### 契约与兼容性

说明对系统既有稳定契约的影响（纯文档任务简述“仅涉及文档与规范，不改变运行时代码、契约与样本”即可）：

- **Schema、API 与契约**：`prisk.*.v2`（及 `v2.2` 演进项如 `rule-registry.v2` / `config.snapshot.v3` / `pack_resolution`）、CLI 参数、FastAPI `/api/v1`、OpenAPI 与前端生成类型是否变更；
- **评分、预设与指纹**：`exp_saturation_v1`（`k=12`）标尺、权重（`0–5`）、Gatekeeper 条件及预设 `config_digest`（`legacy_v2_digest`）是否零漂移；
- **历史与样本兼容**：内置展示样本（`backend/data/samples/drf-samples.jsonl.gz`）及已冻结的 `docs/versions/`、`docs/evaluation/` 是否保持不变。

## 4. 交付物与改动清单

### 改动文件

- **源码实现**：按 `backend/prisk/{domain,services,adapters,evaluation,cli}/` 与 `frontend/src/` 分类列出新增或修改路径及职责（无则删去此项）；
- **规则与数据资产**：列出 `backend/data/rules/rule-registry.json`、`docs/rules/catalog/`、自动生成的 `docs/rules/README.md`、`docs/schemas/` 或样本包更新（无则删去此项）；
- **测试与文档**：列出新增或更新的测试模块与工程文档路径。

### 规则生命周期变更（可选）

> 若本任务新增运行时规则、调整归属 Pack 或变更 `lifecycle` / 默认权重，保留下表；否则直接删除本小节。（`rule-registry.v2` 落地前可暂附旧 `rule_family` 说明。）

| 规则 ID (`rule_id`) | `pack` | `domain` | `quality_attr` / `breaking_impact` | 生命周期 (`before → after`) | 默认权重 | 备注（如 Gatekeeper / 参数） |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `<domain.rule_name>` | `python` / `django` / `drf` / `fastapi` / ... | `<domain>` | `security` / `none` 等 | `draft → implemented` | `0–5` | 补充说明 |

## 5. 验证与验收

### 验收要点

- 列出本任务达成目标的核心验收断言（如正反例与边界用例、三态输出与 `Unanalyzed` 原因码准确性、登记册/卡片/手册一致性、预设指纹零漂移；新增 Rule Pack 时核验核心引擎文件 0 行 diff 门禁）。

### 执行检查

按实际涉及范围填写执行结果；未涉及的检查项注明跳过原因：

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | |
| 前端 OpenAPI 类型校验 | `npm --prefix frontend run check:types` | |
| 前端 ESLint | `npm --prefix frontend run lint` | |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | |
| 前端生产构建 | `npm --prefix frontend run build` | |
| 空白与格式检查 | `git diff --check` | |

## 6. 已知限制与残余风险

客观记录本任务完成后仍存在的边界或待演进事项，供后续任务衔接与论文有效性威胁分析（Threats to Validity）参考：

- **静态分析边界**：如跨文件继承/调用图、动态属性、别名传递等按三态诚实记为 `Unanalyzed` 或已知漏报的场景；
- **工程管线限制**：如仅分析已提交本地 Git 三点 Diff、依赖扫描深度限制或特定自动化验证尚未纳入 CI；
- **后续演进事项**：如已覆盖闭集黄金基准，但公开开源仓实证（`validated`）或误报收敛留待后续任务。
