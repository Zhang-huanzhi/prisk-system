---
task_id: "062"
target_version: "v2.2.0"
title: "规则知识库三轴正交筛选、工作台栈透明化与 OpenAPI/前端契约刷新"
status: "Accepted"
branch: "feat/062-kb-pack-filters-and-ui-transparency"
date: "2026-12-26"
---

# 062：规则知识库三轴正交筛选、工作台栈透明化与契约刷新（KB Orthogonal Filters & UI Stack Transparency）

> - **变更规模**：补齐 `/api/v1/rules/catalog` 三轴与规则包强类型契约并重生成 OpenAPI/TS 类型；升级规则知识库正交筛选与通用元数据回退视图；贯通工作台与报告头四层状态守恒、未覆盖依赖披露及本地仓库手动切包
> - **改动边界**：核心引擎与评分模块 6 个文件 0 行改动；冻结目录、既有黄金基准与版本号保持不变
> - **验证结果**：后端单测 316 / 316 通过；闭集黄金基准 183 / 183 通过；前端单测 21 / 21 通过；OpenAPI / TS 类型、`lint`、`typecheck`、`next build` 与多包 E2E 冒烟全部通过

## 1. 目标与边界（Goals & Scope）

Batch 1–3 已完成 8 个规则包（57 条活跃规则、5 条 Gatekeeper）、零配置栈探测器与 `config.snapshot.v3` 落地，但 OpenAPI Schema 与 Web 前端仍沿用单栈 36 规则模型：规则知识库缺少三轴正交筛选，21 条新规则无本地引导数据时展示偏简略，工作台与报告头尚未披露 `active_packs`、`excluded_by_stack` 与 `detected_unsupported_deps`，且切换预设或首次分析本地仓时可能发送跨包 `enabled_rules` 触发 L3/L4 校验报错。本任务完成展示面与接口契约的端到端对齐。

### 做什么（In Scope）

- **刷新后端 API 契约与类型生成**：
  - 在 `contracts.py` 补充 `QUALITY_ATTR_LABELS` 与 `BREAKING_IMPACT_LABELS` 分类标签常量；
  - 在 `RuleCatalogItemModel` 显式声明 `pack`、`quality_attr`、`breaking_impact`、`language`、`requires`，在 `RuleCatalogResponse` 新增 `packs`、`quality_attrs`、`breaking_impacts`，在 `AuditConfigModel` 补充 `active_packs`；
  - 在 `sample_service.py` 补齐 `summary.pack_resolution`，使分支报告与样本报告具备一致的栈解析结构；
  - 重生成 `docs/schemas/openapi-v1.json` 与 `frontend/src/types/generated/openapi.ts`。
- **升级规则知识库正交筛选与通用详情回退**：
  - 在 `rule-browser.ts` 与 `RuleKnowledgeBase.tsx` 新增 `pack`、`quality_attr`、`breaking_impact` 正交筛选与关键词检索；
  - 在 `RuleDetailContent.tsx` 展示三轴徽标，并为未配置本地 `rule-guides.ts` 的规则提供基于 API 结构化元数据的通用回退渲染区块。
- **贯通工作台栈透明化、四层状态守恒与策略联动**：
  - 在 `PrHeaderBar`、`OverviewTab`、`ReviewSidebar`、`RulesTab` 与 `TechnicalDiagnosticsPanel` 展示 `active_packs`、`excluded_by_stack` 与 `detected_unsupported_deps`；
  - 严格区分 L-A（`excluded_by_stack`）、L-B（`disabled`）、L-C（`Unanalyzed` 两子层）与 L-D（`Hit` / `NotFound`），`RulesTab` 默认仅展示当前激活包内规则并提供按栈跳过规则的开关与筛选；
  - 在 `PolicyTab` 按 `active_packs` 定界预设计数与权重矩阵，本地仓库模式支持手动切换可选规则包（维护 `requires` 依赖闭包）与“恢复自动探测”，样本模式只读展示固定 DRF 4 包；
  - 修复首次分析本地仓库、切换预设与 `ScoringModelPage` 策略预览发送全量跨包 `enabled_rules` 的问题。
- **扩充自动化测试与收敛检查门槛**：
  - 补充后端 API/样本测试及前端 3 个 Node 测试套件，覆盖三轴筛选、四层守恒与规则包依赖闭包；
  - 在 `docs/standards/development-process.md` 确立 L0–L3 分级检查门槛，在 `docs/operations.md` 区分日常抽查与全量命令并消除 `golden-bench` 重复执行，同时精简 `AGENTS.md` 第 4 节改为指针引用。

### 不做什么（Out of Scope）

- **核心引擎零改动**：不修改 `core/{engine,registry,pack_registry,stack_detector}.py` 与 `scoring/{config,gatekeeper}.py`。
- **不手写 21 份本地规则文案样例**：不扩充 `rule-guides.ts` 与 `rule-examples.json`，新规则及未来扩展包统一通过 API 结构化元数据回退渲染。
- **不升版本号与不动冻结资产**：不提前修改 `2.1.0` / `v2.1` 版本标识（归入收工任务统一升 `2.2.0`），不修改 `docs/versions/`、`docs/evaluation/`、`backend/data/samples/` 及既有黄金基准。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

**接口契约与前端数据驱动**以 `/api/v1/rules/catalog` 为单一事实源：后端直接从 `DEFAULT_PACK_REGISTRY.manifests()` 输出 `packs` 清单（含 `display_name`、`description`、`always_on`、`requires`、`pypi_packages`、`rule_count`、`gatekeeper_count`）及受控三轴标签映射，前端据此驱动知识库筛选器、依赖闭包计算与工作台徽标，不硬编码框架包清单。

**四层状态守恒与栈透明展示**贯穿 `formatters.ts`、`workbench-insights.ts` 与 `scoring-model.ts`：`catalogState` 将不在 `rule_outcomes` 中的规则拆分为 `excluded_by_stack`（包未激活）与 `disabled`（激活包内被预设或用户禁用）；进度条、规则表与算分明细均以 `active_pack_rule_count` 为工作分母，`excluded_by_stack` 与 `detected_unsupported_deps` 独立披露，避免无关框架规则冲淡评估结论或误计为 Unanalyzed。

**多包策略联动与预设发送精简化**避免跨包 400 冲突：切换预设、初始化本地仓库分析与策略对照预览时仅向后端传递 `{ preset }`（以及本地仓手动切包时的 `packs`），由后端 `select_preset_config` 在目标 `active_packs` 内权威求解；前端卡片展示的各预设启用数则通过 `scopePresetToPacks` 沿当前 `active_packs` 精确投影，与后端规则池计算数学等价。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 插件边界 | 6 个核心引擎与评分文件 0 行改动；前端组件不硬编码新规则包规则数 |
| 四层守恒 | `total_catalog_rules == active_pack_rule_count + excluded_by_stack_count`、`active_pack_rule_count == enabled_count + disabled_count`、`enabled_count == hit + not_found + unanalyzed` |
| 依赖闭包 | 本地仓切包时 `always_on` 包不可关闭；开启依赖方自动拉起 `requires`，关闭前置包自动关闭依赖它的包 |
| 契约一致 | `openapi-v1.json`、`frontend/src/types/generated/openapi.ts` 与 FastAPI 实时生成的 Schema 完全一致 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| 在 `RuleDetailContent` 为无 `guide` 规则提供 **API 结构化元数据通用回退渲染** | 手工为 21 条新规则补全 `rule-guides.ts` 与 `rule-examples.json` | 长期可维护性优先：后续再新增规则包时知识库详情页自动具备完整触发/排除与复核建议区块；代价是新规则详情页暂不展示双栏代码 diff 示例 |
| `RulesTab` 评估明细表**默认仅展示 `active_packs` 内规则**，配合开关与状态筛选查看 `excluded_by_stack` | 默认同表渲染全部 57 条规则 | 聚焦当前仓库真实评估范围，避免 20+ 条无关框架规则淹没评估结果；代价是需勾选开关或切换状态筛选才能浏览被栈跳过的规则 |
| 本地仓库模式在 `PolicyTab` **开放手动规则包切换与“恢复自动探测”**，样本模式保持只读 | 全站仅只读展示 `active_packs` | 直接打通后端已支持的 L1 `packs` 覆写与 Tier 1 缓存重跑能力，方便用户对比不同包组合；代价是需要在前端维护 `packsOverride` 状态与依赖闭包逻辑 |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| 后端契约与元数据 | [contracts.py](../../backend/prisk/domain/rules/core/contracts.py)、[schemas.py](../../backend/prisk/adapters/api/schemas.py)、[config.py](../../backend/prisk/adapters/api/routers/config.py)、[sample_service.py](../../backend/prisk/services/sample_service.py) | 补齐 `QUALITY_ATTR_LABELS`/`BREAKING_IMPACT_LABELS`、`PackSummaryModel`、规则三轴强类型字段与样本 `summary.pack_resolution` |
| 契约产物 | [openapi-v1.json](../schemas/openapi-v1.json)、[openapi.ts](../../frontend/src/types/generated/openapi.ts) | 同步重生成的 OpenAPI 3.1.0 契约与前端 TypeScript 类型 |
| 前端核心逻辑 | [formatters.ts](../../frontend/src/lib/formatters.ts)、[rule-browser.ts](../../frontend/src/lib/rule-browser.ts)、[workbench-insights.ts](../../frontend/src/lib/workbench-insights.ts)、[scoring-model.ts](../../frontend/src/lib/scoring-model.ts)、[useWorkbench.ts](../../frontend/src/hooks/useWorkbench.ts) | 三轴正交筛选、四层状态解析与数量守恒、规则包依赖闭包、精简预设请求载荷与恢复自动探测 |
| 规则知识库视图 | [RuleKnowledgeBase.tsx](../../frontend/src/components/rules/RuleKnowledgeBase.tsx)、[RuleDetailContent.tsx](../../frontend/src/components/rules/RuleDetailContent.tsx)、[Badges.tsx](../../frontend/src/components/shared/Badges.tsx) | 规则包/关注域/质量属性/破坏影响正交筛选、三轴徽标与 API 元数据通用回退详情视图 |
| 工作台与策略联动 | [PrHeaderBar.tsx](../../frontend/src/components/layout/PrHeaderBar.tsx)、[OverviewTab.tsx](../../frontend/src/components/overview/OverviewTab.tsx)、[ReviewSidebar.tsx](../../frontend/src/components/layout/ReviewSidebar.tsx)、[RulesTab.tsx](../../frontend/src/components/rules/RulesTab.tsx)、[PolicyTab.tsx](../../frontend/src/components/policy/PolicyTab.tsx)、[ScoringModelPage.tsx](../../frontend/src/components/scoring/ScoringModelPage.tsx) | 报告头/概览/侧边栏/诊断页栈透明化、默认激活包评估表、本地仓手动切包与跨包策略对照修复 |
| 检查门槛规范 | [development-process.md](../standards/development-process.md)、[operations.md](../operations.md)、[AGENTS.md](../../AGENTS.md) | 落地 L0–L3 分级验证策略，去除 `golden-bench` 重复执行并精简 `AGENTS.md` 第 4 节 |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_fastapi_routes.py](../../backend/tests/api/test_fastapi_routes.py)、[test_sample_service.py](../../backend/tests/services/test_sample_service.py) | 新增 `/api/v1/rules/catalog` 的 `packs`/`quality_attrs`/`breaking_impacts`/规则三轴字段与样本 `summary.pack_resolution` 契约断言 |
| [rule-browser.test.mjs](../../frontend/tests/rule-browser.test.mjs)、[workbench-insights.test.mjs](../../frontend/tests/workbench-insights.test.mjs)、[scoring-model.test.mjs](../../frontend/tests/scoring-model.test.mjs) | 扩充三轴正交筛选、四层 `catalogState`、`togglePackWithDependencies`、`scopePresetToPacks` 与 `excluded_by_stack` 四层守恒断言 |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| 核心引擎零改动 | `git diff --stat` 检查 `core` 与 `scoring` 6 个核心文件 | 通过（0 行改动） |
| 冻结目录零改动 | `git diff --stat` 检查 `docs/versions`、`docs/evaluation`、`backend/data/samples` | 通过（0 行改动） |
| 规则手册与 OpenAPI | `generate_rules_manual.py --check`、`export_openapi.py --check` | 通过（内容一致） |
| 后端全量单测 | `unittest discover -s backend/tests -t backend` | 通过（316 / 316 OK） |
| 闭集黄金基准 | `prisk.cli.eval_cli golden-bench` | 通过（57 规则，183 / 183，通过率 100%） |
| 多包 API 端到端冒烟 | `TestClient` 实测 FastAPI Monorepo 探测、预设切换、手动切包与恢复自动探测 | 通过（34 激活 / 23 按栈跳过 / `celery, redis` 未覆盖依赖 / Tier 1 重跑） |
| 前端单元测试 | `node --test` 3 个前端测试套件 | 通过（21 / 21） |
| 前端类型、规范与构建 | `check:types`、`lint`、`typecheck`、`build` | 通过（0 错误，Next.js 静态构建成功） |
| 空白与格式 | `git diff --check` | 通过（0 错误） |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

后续承接聚焦公开 FastAPI 开源仓库独立实证评估、真实 Monorepo 项目试跑（`docs/evaluation/formal-v2.2/` 隔离目录）以及里程碑收工归档（版本号统一升至 `2.2.0`）。

当前前端展示边界包括：21 条新增规则的详情页依赖 API 结构化字段通用回退呈现，暂不提供本地双栏代码 diff 示例；离线内置体验样本仍为冻结 DRF 36 PR 集合，因此样本模式下规则包作用域保持只读，多包手动切换与未覆盖依赖披露仅在本地 Git 仓库分析中生效。
