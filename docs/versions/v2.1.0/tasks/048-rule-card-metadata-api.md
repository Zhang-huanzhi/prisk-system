---
task_id: "048"
target_version: "v2.1.0"
title: "后端规则卡片全量元数据接口扩展（含 v2.1 蓝图与归档规范完善）"
status: "Accepted"
branch: "feat/048-rule-card-metadata-api"
date: "2026-12-16"
---

# 048：后端规则卡片全量元数据接口扩展（含 v2.1 蓝图与归档规范完善）

## 1. 背景与目标

`v2.0.0` 已完成全栈工程内核与 36 条活跃规则的闭环归档。面向毕业设计《后端代码变更风险分析与审查系统设计与实现》的展示面升级，`v2.1.0` 需要将系统内已沉淀的规则卡片（问题背景、触发/不触发条件、判定特征、OWASP/CWE 依据、分类限制与实证验证记录）在前端独立知识库与详情抽屉中完整呈现。

此前 `RuleSpec` 与 `GET /api/v1/rules/catalog` 仅暴露了摘要字段（如将 `limitations` 拼接为单段文本，未输出 `rationale`、`definition.trigger_features`、`non_trigger`、`basis.kind`、`validation_obligation`、`applicability`、`target_layer` 及 4 套场景预设分布），且缺少单条规则查询端点。

本任务目标如下：
1. **单一数据源向 API 全量贯通**：在 `RuleSpec` / `RuleRegistry` 中无损承载 `rule-registry.json` 的全部规则卡片结构化字段，向后兼容地扩展 `GET /api/v1/rules/catalog` 与 `GET /api/v1/samples` 规则目录载荷，并新增 `GET /api/v1/rules/{rule_id}` 单条规则详情接口；
2. **前后端强类型契约零漂移**：重新导出 `docs/schemas/openapi-v1.json` 与 `frontend/src/types/generated/openapi.ts`，同步补齐前端类型别名与 `fetchRuleDetail` 客户端封装；
3. **落盘 `v2.1` 演进蓝图并完善归档规范**：将 `v2.1` 展示面演进蓝图写入 `docs/tasks/v2.1-blueprint.md`，并在 `docs/standards/` 与 `docs/tasks/README.md` 中明确活动阶段蓝图暂存路径以及自 `v2.1.0` 起收工归档任务随本版本同步冻结的规则。

## 2. 范围与边界

### 纳入范围

- **后端领域层**：扩展 `backend/prisk/domain/rules/registry.py`（新增 6 个只读元数据 dataclass、`RuleSpec` 结构化字段与 `to_rule_entry`）、`catalog.py`（`enriched_rule_detail` 与 `presets` 参数透传）及 `__init__.py` 导出；
- **后端 API 与服务层**：扩展 `backend/prisk/adapters/api/schemas.py`（新增规则卡片嵌套 Pydantic 模型与 `RuleDetailResponse`）、`routers/config.py`（扩展 `/api/v1/rules/catalog`、新增 `/api/v1/rules/{rule_id}`）与 `services/sample_service.py`（样本目录透传 `PRESETS`）；
- **前后端契约同步**：刷新 `docs/schemas/openapi-v1.json`、`frontend/src/types/generated/openapi.ts`，更新 `frontend/src/types/audit.ts` 与 `frontend/src/lib/api.ts`；
- **自动化测试**：扩展 `backend/tests/api/test_fastapi_routes.py` 与 `backend/tests/services/test_rule_registry.py`；
- **文档与规范**：新增 `docs/tasks/v2.1-blueprint.md` 与本任务记录，同步更新 `docs/tasks/README.md`、`docs/standards/{branching-and-tasks,document-structure,development-process}.md` 与 `docs/README.md`。

### 不做事项（技术边界）

- 不修改任何规则检测器逻辑、三态引擎判定语义、评分公式、`rule-registry.json` 正文或内置体验样本包；
- 不在本任务中改动前端页面 UI 组件（系统介绍页、独立规则知识库界面与完整规则卡片渲染留待后续 `Task 049–052`）；
- 不回写已冻结的历史归档目录 `docs/versions/v1.0.0/`–`v2.0.0/`。

## 3. 技术方案与契约设计

### 核心方案

- **领域层结构化承载（零外层依赖）**：
  - 在 `prisk/domain/rules/registry.py` 中新增 `RuleTriggerFeatureSpec`、`RuleRationaleSpec`、`RuleDefinitionSpec`、`RuleBasisSpec`、`RuleLimitationsSpec`、`RuleValidationObligationSpec`，在 `RuleRegistry.__init__` 阶段直接从 `rule-registry.json` 无损解析。
  - `domain/rules` 保持对 `domain/scoring`、`services`、`adapters` 的零反向依赖；各规则在 4 套场景预设中的启用状态与权重（`preset_membership`）通过外部参数 `presets` 在应用/API 边界注入。
- **REST API 向后兼容扩展与单条详情端点**：
  - `GET /api/v1/rules/catalog` 与 `GET /api/v1/samples` 的每条规则保留原有 20 个字段（包括扁平 `limitations: str`），新增 `version`、`owner`、`applicability`、`target_layer`、`evidence_types`、`rationale`、`definition`、`basis`、`limitations_detail`、`validation_obligation`、`preset_membership`。
  - 新增 `GET /api/v1/rules/{rule_id}`（`response_model=RuleDetailResponse`）；查询未知或非活跃规则时返回统一 `404` 错误结构（`error.code == "rule_not_found"`）。
- **文档与归档规范完善**：
  - 活动阶段的迭代蓝图（如 `docs/tasks/v2.1-blueprint.md`）在开发期暂存于 `docs/tasks/`，里程碑收工时迁入 `docs/versions/<version>/` 根目录；
  - 遵守“已冻结版本目录不回写”原则（`Task 047` 作为最后一条历史衔接任务留待 `v2.1.0` 收工时迁入 `docs/versions/v2.1.0/tasks/`），并确立新规：自 `v2.1.0` 起，收工归档任务记录本身在收工分支中一并迁入对应 `docs/versions/<version>/tasks/` 同步冻结。

### 契约与兼容性

- **API 与 Schema 兼容**：`/api/v1/rules/catalog` 与 `/api/v1/samples` 仅执行向后兼容的字段增量扩展，既有字段名称与语义保持不变；新增 `GET /api/v1/rules/{rule_id}` 使 `/api/v1` 稳定端点增至 13 个。
- **评分与样本基线**：规则数量（36 条活跃规则）、4 套预设权重与指纹、黄金基准及 `prisk.*.v2` 报告 Schema 均保持完全不变。
- **规则手册零漂移**：`RuleSpec` 既有属性全部保留，`generate_rules_manual.py --check` 继续保持零漂移。

## 4. 交付物与改动清单

### 改动文件

- **后端源码**：
  - [`backend/prisk/domain/rules/registry.py`](../../backend/prisk/domain/rules/registry.py)：新增 6 个规则卡片元数据 dataclass，扩展 `RuleSpec`、`RuleRegistry.to_catalog` 与 `to_rule_entry`；
  - [`backend/prisk/domain/rules/catalog.py`](../../backend/prisk/domain/rules/catalog.py)、[`backend/prisk/domain/rules/__init__.py`](../../backend/prisk/domain/rules/__init__.py)：新增 `enriched_rule_detail` 与 `presets` 透传并导出；
  - [`backend/prisk/adapters/api/schemas.py`](../../backend/prisk/adapters/api/schemas.py)：新增规则卡片 Pydantic v2 嵌套模型、`RuleDetailResponse` 及 `RuleCatalogItemModel` 扩展；
  - [`backend/prisk/adapters/api/routers/config.py`](../../backend/prisk/adapters/api/routers/config.py)：扩展 `GET /api/v1/rules/catalog` 并新增 `GET /api/v1/rules/{rule_id}`；
  - [`backend/prisk/services/sample_service.py`](../../backend/prisk/services/sample_service.py)：样本规则目录同步透传 `presets=PRESETS`。
- **前后端契约与前端客户端**：
  - [`docs/schemas/openapi-v1.json`](../schemas/openapi-v1.json)：重新导出的 OpenAPI 3.1 契约；
  - [`frontend/src/types/generated/openapi.ts`](../../frontend/src/types/generated/openapi.ts)：重新生成的前端强类型定义；
  - [`frontend/src/types/audit.ts`](../../frontend/src/types/audit.ts)、[`frontend/src/lib/api.ts`](../../frontend/src/lib/api.ts)：新增规则卡片强类型别名与 `fetchRuleDetail`。
- **测试与文档**：
  - [`backend/tests/api/test_fastapi_routes.py`](../../backend/tests/api/test_fastapi_routes.py)、[`backend/tests/services/test_rule_registry.py`](../../backend/tests/services/test_rule_registry.py)：补充全量规则卡片字段、单条详情 `200`/`404` 与 `RuleSpec` 无损一致性测试；
  - [`docs/tasks/v2.1-blueprint.md`](v2.1-blueprint.md)、[`docs/tasks/048-rule-card-metadata-api.md`](048-rule-card-metadata-api.md)；
  - [`docs/tasks/README.md`](README.md)、[`docs/README.md`](../README.md)、[`docs/standards/branching-and-tasks.md`](../standards/branching-and-tasks.md)、[`docs/standards/document-structure.md`](../standards/document-structure.md)、[`docs/standards/development-process.md`](../standards/development-process.md)。

## 5. 验证与验收

### 验收要点

- `DEFAULT_RULE_REGISTRY` 全部 36 条活跃规则的 `RuleSpec` 与 `rule-registry.json` 中的 `rationale`、`definition`、`basis`、`limitations_detail`、`validation_obligation` 逐项无损一致；
- `GET /api/v1/rules/catalog` 与 `GET /api/v1/rules/{rule_id}` 返回完整规则卡片字段与 4 套 `preset_membership`，未知规则返回统一 `404`（`rule_not_found`）；
- OpenAPI 契约、自动生成规则手册、后端单元测试、黄金基准及前端类型/Lint/构建全量通过。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`261 / 261 OK`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118` 用例 `100%` 通过） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白与格式检查 | `git diff --check` | 通过 |

## 6. 已知限制与残余风险

- `docs/rules/catalog/*.md` 中的 Markdown 正文构造样例（如正反例文字叙述）仍作为研究卡片原文保存在文档目录，在线 API 当前优先暴露 `rule-registry.json` 中经过 Schema 校验的结构化元数据；后续若在 `Task 050` 展示卡片时需要内嵌精简代码示例，可按需进一步扩展。
- `v2.1-blueprint.md` 中 `Task 049–052` 仅为粗粒度阶段规划，具体前端组件拆分与交互细节将在对应任务开工时逐项细化。
