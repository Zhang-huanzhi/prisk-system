---
task_id: "057"
target_version: "v2.2.0"
title: "PackRegistry、Core/Packs 拆分与 rule-registry.v2 骨架重塑"
status: "Accepted"
branch: "refactor/057-pack-registry-and-core-split"
date: "2026-12-24"
---

# 057：PackRegistry、Core/Packs 拆分与 `rule-registry.v2` 骨架重塑

## 1. 背景与目标

承接 [`v2.2-blueprint.md`](v2.2-blueprint.md)（Task 056）规划的 Batch 1 第一步，当前 `backend/prisk/domain/rules/` 为扁平结构且存在以下耦合：

1. `rule-registry.v1` 缺少机器可读的正交风险语义与技术包归属标签；
2. `engine.py` 按 `code_domain` / `ast_domain` / `workflow_domain` 与 `evaluation_mode` 分支调度，并直接导入 `workflow.collaboration_terminal`；
3. `scoring/gatekeeper.py` 硬编码了 `DeleteModel` / `RemoveField`、`permission_classes` / `AllowAny`、`DEFAULT_PERMISSION_CLASSES` 等 Django/DRF 检查逻辑；
4. `test_architecture_boundaries.py` 硬编码了 `== 36` 条规则与 `== 6` 个收集器组。

本任务目标是在**严格零行为漂移**前提下完成 `rule-registry.v2` Schema 升版与 41 条规则（36 活跃 + 5 draft）三轴打标、建立 `PackManifest` / `PackRegistry` / `CollectorBatchResult` / `GatekeeperHook` 插件契约，将现有规则拆分为 `core/` 与 `packs/{python,workflow,django,drf}/`，并通过 `dummy_pack` 契约测试与升级后的 AST 边界守卫。

## 2. 范围与边界

### 纳入范围

- 升级 [`docs/schemas/rule-metadata.schema.json`](../schemas/rule-metadata.schema.json) 至 `rule-registry.v2`（`classification` 内新增 `quality_attr`、`breaking_impact`、`language`、`pack`、`requires`；`pack` 采用受控正则校验；`rule_family` 保留为 `deprecated` 兼容字段）；
- 更新 [`backend/data/rules/rule-registry.json`](../../backend/data/rules/rule-registry.json) 中全部 36 条活跃规则与 5 条 `draft` 研究项的三轴正交标签；
- 在 `backend/prisk/domain/rules/core/` 建立框架无关内核（`contracts.py`、`base.py`、`pack_registry.py`、`registry.py`、`engine.py`、`catalog.py`、`__init__.py`）；
- 在 `backend/prisk/domain/rules/packs/` 拆分 4 个规则包（`python/`、`workflow/`、`django/`、`drf/`）与唯一注册入口 `packs/__init__.py`，删除旧扁平子模块并保留 `domain/rules/__init__.py` 对外门面；
- 解耦 `backend/prisk/domain/scoring/gatekeeper.py` 为纯 `GatekeeperHook` 执行器，并最小化更新 `scoring/`、`scripts/generate_rules_manual.py` 及 3 处测试中的直接子模块导入；
- 新增 `backend/tests/domain/test_pack_plugin_contract.py`，升级 `backend/tests/domain/test_architecture_boundaries.py` 与 `backend/tests/services/test_rule_registry.py`。

### 不做事项（技术边界）

- 不实现 `stack_detector.py`、`PresetSelector`、`config.snapshot.v3` 与 `legacy_v2_config_digest`（留待 Task 058）；
- 不新增 `fastapi`、`pydantic`、`sqlalchemy`、`alembic` 规则包或扩展 `python_parser.py` AST 摘要（留待 Task 059–060）；
- 不删除或修改 API/前端中的 `rule_family` 字段展示，不迁移 `docs/rules/catalog/{rule_family}/` 目录，不修改 `openapi-v1.json` 或前端 UI（留待 Task 061）；
- 不修改任何现有规则的检测启发式、阈值、权重、`118 / 118` 黄金基准、展示样本 `drf-samples.jsonl.gz` 或已冻结的 `docs/versions/`、`docs/evaluation/`。

## 3. 技术方案与契约设计

### 核心方案

- **`rule-registry.v2` 三轴正交模型**：`classification` 内新增 `quality_attr`、`breaking_impact`、`language`、`pack`（正则 `^[a-z][a-z0-9_]*$`）、`requires`（字符串去重数组）；保留 `rule_family` 并标注 `deprecated: true`。
- **真·零反向依赖内核**：`core/` 全文件（含函数内延迟导入）对 `packs/` 严格 **0 import**，由 `domain/rules/__init__.py` 作为装配根创建 `DEFAULT_PACK_REGISTRY` 与 `DEFAULT_RULE_REGISTRY`。
- **统一收集器与 `smell_trace` 语义无损迁移**：所有规则包统一实现 `PackCollectorFn -> CollectorBatchResult`（承载 `findings`、`gaps`、`traces`、`workflow_terminals`、`summary_flags`）。原 `engine.py` 对 `smell_trace` 规则强制 `unsupported_structure_details` 缺口原因的逻辑下沉至 `packs/python/manifest.py` 适配层，使 `core/engine.py` 彻底无框架/模式分支。
- **Gatekeeper 插件化**：原硬编码的 3 项结构检查迁入 `packs/django/manifest.py`（`DeleteModel`/`RemoveField`、`DEFAULT_PERMISSION_CLASSES`）与 `packs/drf/manifest.py`（`permission_classes`/`AllowAny`）对应的 `GatekeeperHook` 实现；`scoring/gatekeeper.py` 仅遍历注册表 hooks。
- **`packs/python/` 边界声明**：`code.global_mutable_state` 保留读取 `domain/ast/framework_bases.py` 声明式属性集与 `core/base.py` 的 `is_migrations_path`，确保 `packs/python/` 对 `packs/django/` 严格 0 import 且检测行为零漂移。

### 契约与兼容性

- **Schema、API 与契约**：`rule-metadata.schema.json` 与 `rule-registry.json` 升版至 `rule-registry.v2`；`RuleSpec` 新增 `quality_attr` / `breaking_impact` / `language` / `pack` / `requires` 并保留 `rule_family`；`prisk.rules.v2`、`config.snapshot.v2`、FastAPI `/api/v1`、`docs/schemas/openapi-v1.json` 及前端类型保持不变。
- **评分、预设与指纹**：`exp_saturation_v1`（`k=12`）、4 套 DRF 预设权重与 `config_digest`（`fbac90834798a647`、`1b07a11a578cd126`、`7fa145da8c573a60`、`91adc855f7f30d9e`）保持零漂移。
- **历史与样本兼容**：`backend/data/samples/drf-samples.jsonl.gz`、`docs/versions/` 与 `docs/evaluation/` 零改动。

## 4. 交付物与改动清单

### 改动文件

- **Schema 与规则登记册资产**：
  - [`docs/schemas/rule-metadata.schema.json`](../schemas/rule-metadata.schema.json)：升版至 `rule-registry.v2`，`classification` 内新增 `quality_attr`、`breaking_impact`、`language`、`pack`（正则 `^[a-z][a-z0-9_]*$`）、`requires`；`rule_family` 保留并标注 `deprecated: true`；
  - [`backend/data/rules/rule-registry.json`](../../backend/data/rules/rule-registry.json)：升版至 `rule-registry.v2`，补齐全部 36 活跃 + 5 draft 规则的三轴正交标签（`python 12 / workflow 1 / django 12 / drf 11`，`security 16 / reliability 11 / compatibility 7 / maintainability 1 / process 1`，`breaking 10 / none 26`）；
  - [`docs/rules/README.md`](../rules/README.md)：同步 `backend/scripts/generate_rules_manual.py` 重生成（仅更新拓扑包序与第 5 节绑定路径说明）。
- **源码实现（`backend/prisk/domain/`）**：
  - 新增 `backend/prisk/domain/rules/core/`（`__init__.py`、`contracts.py`、`base.py`、`pack_registry.py`、`registry.py`、`engine.py`、`catalog.py`）：真·零 `packs` 依赖内核，提供 `PackManifest`、`CollectorBatchResult`、`PackCollectorSpec`、`GatekeeperHook`、`PackRegistry`（DAG 校验与传递闭包）、`RuleRegistry`（JSON 双射与 `pack`/`requires` 校验）及无分支 `core/engine.py`；
  - 新增 `backend/prisk/domain/rules/packs/`（`__init__.py`、`python/{__init__,quality,security,manifest}.py`、`workflow/{__init__,test_collaboration,manifest}.py`、`django/{__init__,models,migrations,signals,urls,settings,manifest}.py`、`drf/{__init__,api,serializers,auth,manifest}.py`）；
  - 删除 `backend/prisk/domain/rules/` 下 14 个旧扁平模块（`api.py`、`auth.py`、`base.py`、`catalog.py`、`code.py`、`code_security.py`、`config.py`、`data.py`、`django_migration_rules.py`、`drf_api_rules.py`、`drf_auth_rules.py`、`engine.py`、`registry.py`、`workflow.py`）；
  - 更新 [`backend/prisk/domain/rules/__init__.py`](../../backend/prisk/domain/rules/__init__.py) 为唯一对外门面与默认装配根；
  - 解耦 [`backend/prisk/domain/scoring/gatekeeper.py`](../../backend/prisk/domain/scoring/gatekeeper.py) 为纯 `GatekeeperHook` 执行器（移除全部硬编码框架/规则字面量），并同步更新 `scoring/{config,report_export,scorer}.py` 与 `backend/scripts/generate_rules_manual.py` 导入路径。
- **测试与文档**：
  - 新增 [`backend/tests/domain/test_pack_plugin_contract.py`](../../backend/tests/domain/test_pack_plugin_contract.py)（`dummy_pack` 端到端插件契约测试）；
  - 升级 [`backend/tests/domain/test_architecture_boundaries.py`](../../backend/tests/domain/test_architecture_boundaries.py)（新增 `core → packs` 0 import、未声明跨包 0 import、`core/engine.py` 与 `scoring/gatekeeper.py` 零框架/规则字面量守卫，并以不变量替代 `== 36` / `== 6`）；
  - 更新 [`backend/tests/services/test_rule_registry.py`](../../backend/tests/services/test_rule_registry.py) 与 5 处测试子模块导入（`test_alignment_contracts.py`、`test_workflow_rule.py`、`test_evaluation_metrics.py`、`test_framework_rules_drf.py`、`test_routing_and_code_rules.py`）；
  - 新增本任务记录 [`docs/tasks/057-pack-registry-and-core-split.md`](057-pack-registry-and-core-split.md)，更新 [`docs/tasks/README.md`](README.md)、[`docs/schemas/README.md`](../schemas/README.md)（同步 `rule-registry.v2` 说明）与 [`docs/tasks/v2.2-blueprint.md`](v2.2-blueprint.md)（修复已删除 `engine.py` 失效链接）。

## 5. 验证与验收

### 验收要点

- `rule-registry.v2` 覆盖全部 36 活跃 + 5 draft 规则，正交合计与 `v2.2-blueprint.md §3` 严格一致；
- `test_pack_plugin_contract.py` 通过 `dummy_pack` 端到端契约测试（DAG 无环与传递闭包、`RuleRegistry` 双射与归属校验、`core.engine.evaluate_rules` 三态输出、`GatekeeperHook` 启停、4 套 DRF 预设 `config_digest` 零漂移）；
- `test_architecture_boundaries.py` 通过 `core → packs` 0 import、未声明跨包 0 import、`core/engine.py` 与 `scoring/gatekeeper.py` 零框架/规则字面量守卫；
- `118 / 118` 黄金基准、前后端全套测试与构建零回归，4 套 DRF 预设 `config_digest` 零漂移。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`Ran 277 tests`, `OK`，含 `test_pack_plugin_contract`、`test_architecture_boundaries`、`test_rule_registry` 与 `GoldenBenchmarkTests`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`118 / 118`，`pass_rate: 1.0`，`code_smell 40/40`、`backend_contract 54/54`、`breaking_impact 24/24`） |
| 4 套 DRF 预设指纹核验 | `build_config_snapshot({"preset": p})["config_digest"]` | 通过（`balanced=fbac90834798a647`、`security_focus=1b07a11a578cd126`、`release_migration=7fa145da8c573a60`、`daily_review=91adc855f7f30d9e`） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | 通过（`17 / 17`） |
| 前端 OpenAPI 类型校验 | `npm --prefix frontend run check:types` | 通过（`Frontend OpenAPI TypeScript contract OK`） |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（`0` 错误） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过（`0` 错误） |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 static prerender 成功） |
| 空白与格式检查 | `git diff --check` | 通过（`0` 错误） |
| 冻结与未改边界核验 | `git diff --stat -- docs/versions docs/evaluation docs/schemas/openapi-v1.json frontend backend/data/samples` | 通过（空输出，零改动） |

## 6. 已知限制与残余风险

- `test_pack_plugin_contract.py` 中涉及 `pyproject.toml` 自动探测与 `PresetSelector` / `excluded_by_stack` 的断言依赖 Task 058 落地的 `stack_detector.py` 与 `PresetSelector`，将在 Task 058 中补齐；
- `rule_family` 仍作为 `deprecated` 字段保留在 Schema、API、前端与 `docs/rules/catalog/` 目录结构中，将在 Task 061 统一切换；
- `docs/rules/rule-card-template.md` 中既有 `规则阵营` 与旧原因码示例留待后续文档刷新任务一并整理。
