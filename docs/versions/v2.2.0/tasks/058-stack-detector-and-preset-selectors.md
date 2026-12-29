---
task_id: "058"
target_version: "v2.2.0"
title: "零配置栈探测器、声明式 PresetSelector 与 config.snapshot.v3 双轨兼容"
status: "Accepted"
branch: "feat/058-stack-detector-and-preset-selectors"
date: "2026-12-24"
---

# 058：零配置栈探测器、声明式 `PresetSelector` 与 `config.snapshot.v3` 双轨兼容

## 1. 背景与目标

承接 [`v2.2-blueprint.md`](v2.2-blueprint.md)（Task 056）规划的 Batch 1 第二步及 [Task 057](057-pack-registry-and-core-split.md) 预留的插件契约断言。当前 `PackRegistry` 与 `core/` / `packs/` 拆分已落地，但运行时配置与分析管线仍假设单一重框架全量 36 规则启用，并采用哈希全量 `RULE_IDS` 的 `config.snapshot.v2`。

本任务目标为完成按栈路由与前向稳定配置快照闭环：

1. 实现框架无关的零配置栈探测器 `core/stack_detector.py`（支持 monorepo 根及深度 ≤ 2 依赖清单扫描、无清单时变更 Python 文件 `import_markers` 兜底与运行时未覆盖依赖 `detected_unsupported_deps` 披露）；
2. 将 4 套预设重塑为声明式 `PresetSelector`，按 `domain` / `quality_attr` / `breaking_impact` + 既有校准补入与严重度默认权重在 `active_packs` 池内筛选；
3. 升级 `config.snapshot.v3`（仅哈希 `active_packs` 内 `enabled_rules` 及其权重/参数），并提供 `legacy_v2_config_digest` 投影校验 `v2.1.0` 4 套 DRF 预设指纹零漂移；
4. 在 `analyze_branches`、`prisk check`、FastAPI `/api/v1`、报告导出、`sample_service` 与 `golden_benchmark` 中贯通 L1–L5 解析优先级、Tier 1 `rules_rerun`（`cache_key` 不含 `packs_digest`）与四层数量守恒；
5. 补齐 `test_pack_plugin_contract.py` 预留断言并扩展 `test_architecture_boundaries.py` 零框架字面量守卫。

## 2. 范围与边界

### 纳入范围

- 新增只读 `list_files(sha, max_depth=2)`（`adapters/git_client.py`）；
- 新增框架无关 `domain/rules/core/stack_detector.py` 并在 `core/__init__.py`、`domain/rules/__init__.py` 导出；
- 扩展 `adapters/project_config.py` 解析 `.prisk.toml [packs]` / `pyproject.toml [tool.prisk.packs]`（仅 `enabled = [...]`）；
- 改造 `domain/scoring/config.py` 落地 `PresetSelector`、`V2_1_BASELINE_36_IDS`、`V2_1_BASELINE_PACKS`、`config.snapshot.v3` 与 `legacy_v2_config_digest`；
- 接通 `services/analysis_service.py`、`domain/scoring/report_export.py`、`cli/check_cli.py`、`adapters/api/schemas.py`、`services/sample_service.py`、`evaluation/golden_benchmark.py`；
- 同步刷新 `docs/schemas/openapi-v1.json`、`frontend/src/types/generated/openapi.ts` 与 `docs/rules/README.md`；
- 新增 `backend/tests/domain/test_stack_detector.py`，补齐并更新相关后端测试与蓝图 §4.4③ 表述。

### 不做事项（技术边界）

- 不新增 `fastapi`、`pydantic`、`sqlalchemy`、`alembic` 规则包或扩展 `python_parser.py` AST 摘要（留待 Task 059–060）；
- 不修改任何前端业务组件 UI、筛选器或工作台展示逻辑（留待 Task 061）；
- 不修改现有规则的检测启发式、权重、`118 / 118` DRF 黄金基准结果、`drf-samples.jsonl.gz` 或已冻结的 `docs/versions/`、`docs/evaluation/`；
- 不将 dev/test/lint/docs 可选依赖分组与 `requirements-dev*.txt` 计入 `detected_unsupported_deps`。

## 3. 技术方案与契约设计

### 核心方案

- **L1–L5 解析优先级**：L1 `resolve_active_packs`（① CLI `--pack` / API `packs` → ② `.prisk.toml [packs].enabled` / `pyproject.toml [tool.prisk.packs].enabled` → ③ `head` 快照根及深度 ≤ 2 运行时依赖清单 → ④ 无任何清单时扫描变更 Python 文件 `import_markers` → ⑤ `always_on`），一律合并 `always_on` 并执行 `requires` 传递闭包；L2 `PresetSelector(pool)`；L3 `--config` JSON 规则校验（越界报错）；L4 `--enable-rule` / `--disable-rule` 增量覆写（强开未激活包规则返回 HTTP `400` / exit `2`）；L5 权重 `0..5` 与阈值 `0 <= medium < high <= 100`。
- **缓存键与 Tier 1 策略**：`cache_key` 保持不含 `packs_digest`；将 `active_packs` 变动纳入 `rules_config_changed`，使切换 `--pack` 或 `[packs].enabled` 命中缓存并走 Tier 1 `rules_rerun` 复用 Diff & AST 快照（同步修正 [`v2.2-blueprint.md`](v2.2-blueprint.md) §4.4③）。
- **四层状态守恒**：区分 `excluded_by_stack`（不进入 `rule_outcomes`、不计入 `Unanalyzed`）、`disabled_rules`（仅 `active_packs` 内被预设/用户禁用，细分为 `excluded_by_preset` 与 `disabled_by_user`）、`context_not_established` 与真实静态分析边界；严格满足 `len(active_packs_rules) == len(enabled) + len(disabled)`、`len(all_registry_active_rules) == len(active_packs_rules) + len(excluded_by_stack)`、`len(rule_outcomes) == len(enabled)`。
- **双轨配置摘要**：`config.snapshot.v3` 仅对有效集合（`schema_version`、`active_packs`、`enabled_rules`、仅启用键 `rule_weights`、`thresholds`、仅启用含参键 `rule_thresholds`）求 SHA-256 前 16 位；`legacy_v2_config_digest` 将基线子集严格投影回 `config.snapshot.v2` 与 36 条基线键集，保持与 `v2.1.0` 4 套预设指纹逐字一致。

### 契约与兼容性

- **Schema、API 与契约**：配置快照升版至 `config.snapshot.v3`；`AuditConfigRequest` 新增可选 `packs` / `enable_rules` / `disable_rules`；`ConfigSnapshotModel` 与 `ReportSummaryModel` 新增 `pack_resolution`、`active_packs`、`legacy_v2_digest` 等字段，同步更新 [`openapi-v1.json`](../schemas/openapi-v1.json) 与 [`openapi.ts`](../../frontend/src/types/generated/openapi.ts)；
- **评分、预设与指纹**：`exp_saturation_v1`（`k=12`）标尺与 4 套 DRF 预设权重不变；
  - `balanced`：v3=`a009894310afb40c`，`legacy_v2_digest`=`fbac90834798a647`（`36 / 36`）
  - `security_focus`：v3=`842bd56ba9108e37`，`legacy_v2_digest`=`1b07a11a578cd126`（`18 / 36`）
  - `release_migration`：v3=`22e8de7f400786bb`，`legacy_v2_digest`=`7fa145da8c573a60`（`16 / 36`）
  - `daily_review`：v3=`999b5a93e0f71549`，`legacy_v2_digest`=`91adc855f7f30d9e`（`20 / 36`）
- **历史与样本兼容**：`sample_service.py` 与既有 36 条 `golden_benchmark.py` 用例显式声明 `V2_1_BASELINE_PACKS`，`drf-samples.jsonl.gz`、`docs/versions/` 与 `docs/evaluation/` 零改动。

## 4. 交付物与改动清单

### 改动文件

- **源码实现（`backend/prisk/`）**：
  - [`adapters/git_client.py`](../../backend/prisk/adapters/git_client.py)：新增 `list_files(repo, sha, max_depth=2)` 与 `LocalGitProvider.list_files`（基于 `git ls-tree -r --name-only -z`）；
  - [`domain/rules/core/stack_detector.py`](../../backend/prisk/domain/rules/core/stack_detector.py)（新增）：框架无关 L1 栈探测器、`PackResolution`、`normalize_package_name`、`resolve_active_packs`（含 monorepo 深度 ≤ 2、运行时依赖解析、`import_markers` 兜底）；
  - [`domain/rules/core/__init__.py`](../../backend/prisk/domain/rules/core/__init__.py)、[`domain/rules/__init__.py`](../../backend/prisk/domain/rules/__init__.py)：导出栈探测契约与来源常量；
  - [`adapters/project_config.py`](../../backend/prisk/adapters/project_config.py)：新增 `ProjectPacksConfig`、`ProjectConfig`、`parse_project_toml`、`load_project_config`（解析并校验 `[packs].enabled`），保留 `load_project_framework_config` 兼容；
  - [`domain/scoring/config.py`](../../backend/prisk/domain/scoring/config.py)、[`domain/scoring/__init__.py`](../../backend/prisk/domain/scoring/__init__.py)：实现 `PresetSelector`、`PRESET_SELECTORS`、`select_preset_config`、`V2_1_BASELINE_36_IDS`、`V2_1_BASELINE_PACKS`、`config.snapshot.v3` 与 `legacy_v2_config_digest`；
  - [`services/analysis_service.py`](../../backend/prisk/services/analysis_service.py)：接通 `load_project_config`、L1 `resolve_active_packs`、L2–L5 配置标准化、`pack_resolution` 报告字段与 Tier 1 `active_packs` 变更重跑；
  - [`domain/scoring/report_export.py`](../../backend/prisk/domain/scoring/report_export.py)：Markdown 报告改用 `active_pack_rule_count` 分母并披露 `active_packs`、`excluded_by_stack`、`detected_unsupported_deps` 与 `legacy_v2_digest`；
  - [`cli/check_cli.py`](../../backend/prisk/cli/check_cli.py)：新增 `--pack`，延后 L1–L5 标准化至 `analyze_branches` 内部，终端摘要新增 `Packs:` 行；
  - [`adapters/api/schemas.py`](../../backend/prisk/adapters/api/schemas.py)：扩展 `AuditConfigRequest`、`ConfigSnapshotModel`、`PackResolutionModel` 与 `ReportSummaryModel`；
  - [`services/sample_service.py`](../../backend/prisk/services/sample_service.py)：为冻结 DRF 样本显式指定 `active_packs=V2_1_BASELINE_PACKS`；
  - [`evaluation/golden_benchmark.py`](../../backend/prisk/evaluation/golden_benchmark.py)：`GoldenCase` 新增可选 `packs` 字段，既有 36 条用例默认传入 `V2_1_BASELINE_PACKS`。
- **契约与文档资产**：
  - [`docs/schemas/openapi-v1.json`](../schemas/openapi-v1.json)、[`frontend/src/types/generated/openapi.ts`](../../frontend/src/types/generated/openapi.ts)：同步重生成 OpenAPI 契约与前端类型（未改动前端业务组件 UI）；
  - [`docs/rules/README.md`](../rules/README.md)：同步 `generate_rules_manual.py` 重生成（更新声明式预设描述与 v3 `config_digest`）；
  - [`docs/tasks/v2.2-blueprint.md`](v2.2-blueprint.md)：修正 §4.4③ 缓存键表述（不含 `packs_digest`，切包走 Tier 1 `rules_rerun`）；
  - [`docs/tasks/058-stack-detector-and-preset-selectors.md`](058-stack-detector-and-preset-selectors.md)、[`docs/tasks/README.md`](README.md)：登记 Task 058 并更新下一可用编号为 `059`。
- **测试套件（`backend/tests/`）**：
  - [`domain/test_stack_detector.py`](../../backend/tests/domain/test_stack_detector.py)（新增）：7 项测试覆盖 PEP 503、L1 优先级、monorepo 深度限制、运行时依赖过滤、`poetry`/`Pipfile`/`setup.cfg`、无清单 import 兜底与 `requires` 闭包；
  - [`domain/test_pack_plugin_contract.py`](../../backend/tests/domain/test_pack_plugin_contract.py)：补齐 `pyproject.toml` 探测、`PresetSelector` 纳入、`excluded_by_stack` 与新增未激活包下 `v3`/`legacy_v2_digest` 零漂移断言；
  - [`domain/test_architecture_boundaries.py`](../../backend/tests/domain/test_architecture_boundaries.py)：将 `core/stack_detector.py` 纳入零框架字面量与规则 ID 守卫（允许 Poetry 保留字 `"python"`）；
  - [`adapters/test_project_config.py`](../../backend/tests/adapters/test_project_config.py)、[`domain/scoring/test_config_and_export.py`](../../backend/tests/domain/scoring/test_config_and_export.py)、[`services/test_analysis_cache.py`](../../backend/tests/services/test_analysis_cache.py)、[`cli/test_developer_cli.py`](../../backend/tests/cli/test_developer_cli.py)、[`api/test_fastapi_routes.py`](../../backend/tests/api/test_fastapi_routes.py)：新增 `[packs]` 解析、L3/L4 越界报错、Tier 1 切包重跑、CLI `--pack` 与 API `packs` 用例；
  - [`domain/rules/test_drf_expansion_rules.py`](../../backend/tests/domain/rules/test_drf_expansion_rules.py)、[`services/test_zero_config_e2e.py`](../../backend/tests/services/test_zero_config_e2e.py)、[`services/test_analysis_service.py`](../../backend/tests/services/test_analysis_service.py)、[`evaluation/test_eval_cli.py`](../../backend/tests/evaluation/test_eval_cli.py)：为无依赖清单的最小合成仓补充显式 `packs` 或 `rest_framework` 导入。

## 5. 验证与验收

### 验收要点

- `stack_detector.py` 零框架字面量，完整覆盖 L1 ①→⑤ 优先级、monorepo 深度 ≤ 2 扫描、PEP 503 归一化、运行时依赖过滤与无清单 import 兜底；
- `test_pack_plugin_contract.py` 完整验证 `pyproject.toml` 探测、`PresetSelector` 纳入/排除、`v3` 前向稳定摘要与 4 套 DRF 预设 `legacy_v2_digest` 零漂移；
- `118 / 118` 黄金基准、OpenAPI/类型校验、规则手册、前端单测/构建及冻结目录零改动检查全部通过。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`Ran 287 tests in 304.280s`, `OK`，含 `test_stack_detector`、`test_pack_plugin_contract`、`test_architecture_boundaries`、`GoldenBenchmarkTests`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`118 / 118`，`pass_rate: 1.0`，`code_smell 40/40`、`backend_contract 54/54`、`breaking_impact 24/24`） |
| 4 套 DRF 预设双轨指纹核验 | `build_config_snapshot({"preset": p})` | 通过（`legacy_v2_digest` 与 `v2.1.0` 逐字一致：`fbac90834798a647`、`1b07a11a578cd126`、`7fa145da8c573a60`、`91adc855f7f30d9e`） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | 通过（`17 / 17`） |
| 前端 OpenAPI 类型校验 | `npm --prefix frontend run check:types` | 通过（`Frontend OpenAPI TypeScript contract OK`） |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（`0` 错误） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过（`0` 错误） |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 static prerender 成功） |
| 空白与格式检查 | `git diff --check` | 通过（`0` 错误） |
| 冻结目录零改动核验 | `git diff --stat -- docs/versions docs/evaluation backend/data/samples` | 通过（空输出，零改动） |
| 相对链接与遗留调试打印检查 | 改动文档 62 条相对链接 & `backend/prisk/`（除 `cli/`）`print(` 扫描 | 通过（`62 / 62` 零断链，`0` 遗留打印） |
| 12 组 `(pack_set × preset)` 数量守恒与导出分母 | 本地 Python 契约核验脚本 | 通过（12/12 守恒成立；纯 `python+workflow` 导出分母 `13 / 13` 且披露 `excluded_by_stack` 与 `detected_unsupported_deps`） |

## 6. 已知限制与残余风险

- **`prisk.cli.eval_cli run-batch` 稀疏 API 回退场景**：通过 `--local-repo` 运行时可读取完整仓库 `pyproject.toml` 与依赖文件；若未来通过 GitHub 稀疏文件拉取批跑非 DRF 仓且目标 PR 变更文件不含框架 `import`，可在 Task 062 视需要为 `run-batch` 补充 `--pack` 参数。
- **前端展示尚未消费 `pack_resolution` 与正交筛选字段**：本任务仅刷新 OpenAPI 契约与 TypeScript 类型，规则知识库正交筛选与工作台 `active_packs` / `excluded_by_stack` / `detected_unsupported_deps` 展示留待 Task 061。
- **未覆盖依赖按运行时段粗粒过滤**：`detected_unsupported_deps` 已排除 dev/test/lint/docs 可选依赖分组与 `requirements-dev*.txt`，但 `uvicorn`/`gunicorn`/`httpx` 等无对应规则包的运行时库仍会诚实披露。
