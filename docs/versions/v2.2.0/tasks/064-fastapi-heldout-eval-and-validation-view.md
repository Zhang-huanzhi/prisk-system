---
task_id: "064"
target_version: "v2.2.0"
title: "FastAPI 第三仓样本外盲测增强与前端实证验证模块"
status: "Accepted"
branch: "feat/064-fastapi-heldout-eval-and-validation-view"
date: "2026-12-28"
---

# 064：FastAPI 第三仓样本外盲测增强与前端实证验证模块（Held-Out Evaluation & Empirical Validation View）

> - **变更规模**：扩充第 3 个公开 FastAPI 全栈仓 `mealie-recipes/mealie` 120 条隔离 PR 执行零介入样本外盲测、定向通用增强与 3 仓 240 PR 统一实证；新增单一数据源实证快照导出管线及前端第 5 顶层模块「实证验证」（含 57 条规则实证检出矩阵与知识库卡片双向联动）
> - **改动边界**：核心引擎与评分模块 6 个文件 0 行改动；冻结目录（`docs/versions/`、`formal-v2.0/`、`backend/data/samples/`）与 OpenAPI 契约 0 改动；不调权重拟合分布
> - **验证结果**：`mealie` 120 PR 零介入样本外盲测全量通过（`120/120` 6-Pack 识别、`0` 误启用、`120/120` 四层守恒、`Mean=11.82 / Med+High=11.7%`）；5 项通用增强后 `mealie` `missing_framework_context` `138→36`（−73.9%）、`unsupported_structure_details` `39→6`（−84.6%）且解锁 4 条大类真实命中；3 仓 240 PR 统一实证 `240/240` OK；`code.fastapi_blocking_call_in_async_route` 晋升 `validated`（全库 `52 validated / 5 implemented / 5 draft`）；核心引擎 6 文件与 OpenAPI 0 改动；后端 `332/332` 单测（含 57 规则 `183/183` 黄金集）、前端 `24/24` 单测、`export_evaluation_summary.py --check`、`check:types`/`lint`/`typecheck`/`build` 全部通过

## 1. 目标与边界（Goals & Scope）

Task `063` 已完成 `Netflix/dispatch`（60 PR）与 `polarsource/polar`（60 PR）共 120 PR 的收敛实证及 `EiheiZone`（30 提交）独立试跑，但公开 FastAPI 语料体量仍为 DRF 基线（3 仓 240 PR）的一半，尚缺一组零介入第三仓样本外盲测以检验收敛泛化性；同时，全库 57 条规则的闭集黄金基准与双范式真实仓库实证方案、收敛效果与逐规则检验数据尚未在前端形成独立可浏览的展示面。本任务完成上述两项闭环。

### 做什么（In Scope）

- **第三仓零介入样本外盲测与 3 仓 240 PR 统一实证（`docs/evaluation/formal-v2.2/`）**：
  - 在 `mealie-recipes/mealie`（根 `pyproject.toml` + `mealie/alembic/versions/` + SQLAlchemy 2.0 + Pydantic v2 + `pydantic-settings`）按确定性种子抽取 120 条隔离 PR（90 无偏随机 + 30 靶向），公开 FastAPI 语料扩至 3 仓 240 PR；
  - **先零改代码盲测并永久固化**于 `runs/v2.2-mealie-heldout/`，同步在 `mealie` 主干历史探测 4 条剩余 `implemented` 规则；
  - 审阅盲测切片与静态边界，对确属通用机械误报或通用大类解析盲区在规则包/通用 AST 层定向增强（含评估 `pydantic` 大类截断逐字段回退解析），按真阳性切片审慎更新规则生命周期，随后产出 3 仓 240 PR 统一实证报告（`runs/v2.2-public-3repo-240/`）并保留盲测前后对照；若规则代码有增强则同步复验 `EiheiZone`。
- **单一数据源实证快照与前端第 5 顶层模块「实证验证」**：
  - 新增 `frontend/scripts/export_evaluation_summary.py`（支持 `--check` 门禁），从黄金基准、冻结 `formal-v2.0`、`v2.2-mealie-heldout` 盲测快照、`v2.2-public-3repo-240` 最终报告与物理隔离的 `EiheiZone` 案例确定性聚合生成 `frontend/src/lib/evaluation-summary.json`；
  - 扩展顶层导航为 5 模块（`系统介绍 · 规则知识库 · 评分模型与策略 · 实证验证 · 代码审查工作台`，支持 `/?view=evaluation` URL 同步），展示评估方案、核心指标与收敛/盲测表现、DRF vs FastAPI 跨范式与 4 预设对比，以及 57 条规则可筛选实证检出矩阵；
  - 打通「实证验证」与「规则知识库」双向联动：矩阵点击规则直达对应知识库卡片，卡片新增紧凑的「实证与基准检验」区块并支持跳回「实证验证」。

### 不做什么（Out of Scope）

- **核心文件与冻结资产零改动**：不修改 `core/{engine,registry,pack_registry,stack_detector}.py`、`scoring/{config,gatekeeper}.py`、`docs/versions/`、`docs/evaluation/formal-v2.0/` 与 `backend/data/samples/`。
- **不改 OpenAPI 契约与先验权重**：前端实证展示由静态单源快照驱动，不新增 `/api/v1` 端点；不调整任何规则权重、饱和参数 `k=12` 或 `30/65` 阈值。
- **不混入 `v2.2.0` 冻结收工**：版本号升 `2.2.0`、全仓顶层文档更新与任务迁入 `docs/versions/v2.2.0/` 留作独立收工任务（`065`）。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

**两阶段样本外盲测与增强隔离**将 `mealie-recipes/mealie` 120 PR 拆分为物理隔离的两份资产：`runs/v2.2-mealie-heldout/` 永久固化未改代码的零介入盲测输出，作为收敛无过拟合的外部泛化证据；审阅盲测切片与大类截断盲区并完成通用包级增强后，在 `runs/v2.2-public-3repo-240/` 产出 3 仓 240 PR（`dispatch` 60 + `polar` 60 + `mealie` 120）统一报告，实现与 `formal-v2.0`（DRF 3 仓 240 PR）的体量对称对比，同时保留精确的盲测前后对照数据。

**单源快照导出与前端 5 模块架构**复刻 `export_rule_examples.py` 的构建期确定性导出模式：`export_evaluation_summary.py` 直接读取黄金基准和冻结/最终评估 JSON 产物生成 `evaluation-summary.json`，避免前端组件手写数字导致与报告脱节；前端 `EvaluationPage` 以静态强类型消费快照，通过现有 `browseRules` / `openView` 实现与 `RuleKnowledgeBase` 的无状态双向跳转，并将 `EiheiZone` 案例以显式物理隔离专区呈现，确保统计口径透明。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 插件边界 | 6 个核心引擎与评分文件 0 行改动；增强仅发生在规则包或通用 AST 层 |
| 盲测物理隔离 | `runs/v2.2-mealie-heldout/` 盲测报告一经生成不再覆写；`EiheiZone` 数据显式标注物理隔离，不并入公开 240 PR 统计 |
| 单源一致性 | `export_evaluation_summary.py --check` 通过；前端展示指标与底层 JSON/Markdown 报告逐项一致 |
| 历史兼容 | 冻结目录与 `openapi-v1.json` 0 改动；DRF 118 黄金用例与 4 预设 `legacy_v2_digest` 零变化 |
| 隐私脱敏 | 全部评估资产、任务文档与导出 JSON 零本机绝对路径与凭据 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| 选定 **`mealie-recipes/mealie`** 作为第 3 仓并抽 **120 PR** | 选 `PrefectHQ/prefect` 或仅抽 80 PR | `mealie` 为纯全栈 FastAPI Web 应用（58 Alembic / 75 Depends PR，标准 `alembic/versions/`），业务密度高于以客户端 SDK 为主的 `prefect`，且 120 PR 使 FastAPI 公开总语料达到 240 PR 与 DRF 严格对称；代价是其许可为 AGPL-3.0（仅做只读外部统计分析，不复制分发代码） |
| 采用 **离线脚本导出静态 `evaluation-summary.json` + `--check` 门禁** | 新增后端只读接口 `GET /api/v1/evaluation/summary` | 实证资产属版本级静态证据，静态快照免除额外运行时请求与 OpenAPI 契约扩散，首屏加载零延迟；代价是更新实证结果后需重跑一次导出脚本 |
| 新增独立第 5 顶层模块 **「实证验证」** 并与知识库双向联动 | 将实证内容塞入「系统介绍」或仅挂在「规则知识库」下 | 避免稀释首页 1 分钟导览或遗失宏观方法论/跨范式对照，使 5 模块完整构成「介绍→规则→评分→实证→工作台」叙事闭环；代价是顶栏多 1 个导航项，需严格控制中屏与小屏宽度排版 |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| 第三仓盲测与 3 仓 240 PR 资产 | [formal-v2.2/README.md](../evaluation/formal-v2.2/README.md)、[protocol.md](../evaluation/formal-v2.2/protocol.md)、[v22-mealie-blind-report.md](../evaluation/formal-v2.2/runs/v2.2-mealie-heldout/v22-mealie-blind-report.md)、[v22-empirical-report-240.md](../evaluation/formal-v2.2/runs/v2.2-public-3repo-240/v22-empirical-report-240.md)、[rare-rules-existence-probe.json](../evaluation/formal-v2.2/runs/v2.2-public-3repo-240/rare-rules-existence-probe.json)、[eiheizone-summary.json](../evaluation/formal-v2.2/dogfooding/eiheizone-summary.json) | `mealie-recipes/mealie` 120 条隔离 PR 零介入盲测固化快照、3 仓 240 PR 统一实证报告、25 笔三仓稀缺探针及物理隔离的 `EiheiZone` 结构化摘要 |
| 通用包级与 AST 增强 | [packs/sqlalchemy/common.py](../../backend/prisk/domain/rules/packs/sqlalchemy/common.py)、[packs/pydantic/](../../backend/prisk/domain/rules/packs/pydantic/)、[python_parser.py](../../backend/prisk/domain/ast/python_parser.py)、[framework_bases.py](../../backend/prisk/domain/ast/framework_bases.py)、[base_resolver.py](../../backend/prisk/domain/ast/base_resolver.py)、[metrics.py](../../backend/prisk/evaluation/metrics.py) | 5 项通用增强（`query_expression` 虚拟属性、`SerializeAsAny` 解包、超 2,000 字符 Pydantic 大类逐字段回退 + `method_names`、Starlette/httpx/SQLAlchemy 标准非模型基类、`__init__.py` 本地桶导出解析）及 `mealie` 队列映射 |
| 规则晋升与参考手册 | [rule-registry.json](../../backend/data/rules/rule-registry.json)、[code.fastapi_blocking_call_in_async_route.md](../rules/catalog/code_smell/code.fastapi_blocking_call_in_async_route.md)、[docs/rules/README.md](../rules/README.md) | 凭 `mealie` 主干 2 笔真实异步阻塞 I/O 提交将 `code.fastapi_blocking_call_in_async_route` 晋升为 `validated`（21 条 v2.2 新规则现为 `18 validated / 3 implemented`） |
| 单源实证快照管线 | [export_evaluation_summary.py](../../frontend/scripts/export_evaluation_summary.py)、[evaluation-summary.json](../../frontend/src/lib/evaluation-summary.json)、[evaluation-types.ts](../../frontend/src/lib/evaluation-types.ts)、[evaluation-summary.ts](../../frontend/src/lib/evaluation-summary.ts) | 确定性聚合黄金基准、`formal-v2.0`、`v2.2-mealie-heldout`、`v2.2-public-3repo-240` 与 `EiheiZone` 的静态快照与 `--check` 门禁 |
| 前端第 5 模块与知识库联动 | [EvaluationPage.tsx](../../frontend/src/components/evaluation/EvaluationPage.tsx)、[CrossParadigmPanel.tsx](../../frontend/src/components/evaluation/CrossParadigmPanel.tsx)、[RuleValidationMatrix.tsx](../../frontend/src/components/evaluation/RuleValidationMatrix.tsx)、[GlobalHeader.tsx](../../frontend/src/components/layout/GlobalHeader.tsx)、[RuleDetailContent.tsx](../../frontend/src/components/rules/RuleDetailContent.tsx)、[IntroPage.tsx](../../frontend/src/components/intro/IntroPage.tsx) | 5 模块主导航、`/?view=evaluation` 路由、四板块实证视图、57 规则可筛选检出矩阵及与规则知识库卡片的双向跳转 |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_sqlalchemy_pack.py](../../backend/tests/domain/rules/test_sqlalchemy_pack.py)、[test_pydantic_pack.py](../../backend/tests/domain/rules/test_pydantic_pack.py)、[test_base_resolver.py](../../backend/tests/domain/test_base_resolver.py) | 为 `query_expression`、`SerializeAsAny`、超 2,000 字符大类逐字段回退（含跨截断边界不误报校验器移除）、`__init__.py` 桶导出及 Starlette/httpx/SQLAlchemy 标准非模型基类补充回归单测 |
| [test_evaluation_metrics.py](../../backend/tests/evaluation/test_evaluation_metrics.py) | 补充 `mealie-recipes/mealie` 队列标签映射断言 |
| [test_rule_registry.py](../../backend/tests/services/test_rule_registry.py) | 随 `code.fastapi_blocking_call_in_async_route` 晋升 `validated`，更新注册表生命周期断言为 `52 validated / 5 implemented / 5 draft` |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| 核心引擎、冻结目录与 OpenAPI 零改动 | `git diff --stat` 检查 6 核心文件、5 冻结目录及 `openapi-v1.json`/`openapi.ts` | 通过（0 行改动） |
| 240 PR 物理隔离 | `eval_cli check-isolation` 校验 3 仓 6 个数据集 JSONL | 通过（240 唯一隔离 PR：180 随机 + 60 靶向，0 重叠） |
| `mealie` 零介入盲测与 3 仓 240 PR 复跑 | `eval_cli run-batch` + `eval_cli v22-report` | 通过（盲测 `120/120` OK，`Mean=11.82 / Med+High=11.7%`；增强后 `mfc 138→36`、`usd 39→6`；3 仓 `240/240` OK，`Mean=13.6 / Med+High=14.2%`，静态边界 `2.9%`） |
| 单源快照、规则手册与 OpenAPI 门禁 | `export_evaluation_summary.py --check`、`generate_rules_manual.py --check`、`export_openapi.py --check` | 通过（全部一致） |
| DRF 历史投影兼容 | 校验 `V2_1_BASELINE_PACKS` 4 套预设 `legacy_v2_digest` | 通过（4 套摘要与基线逐字一致） |
| 后端全量单测与黄金集 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`332 / 332` OK，内含 57 规则 `183 / 183` 黄金基准 100% 通过） |
| 前端单测、类型、规范与构建 | `node --test` 4 套件（含新增 `evaluation-view.test.mjs`）+ `check:types`/`lint`/`typecheck`/`build` | 通过（`24 / 24` 单测，0 错误，Next.js 构建成功） |
| 脱敏与空白检查 | 绝对路径/凭据扫描 + `git diff --check` | 通过（0 泄露，0 空白错误） |

### 新增 / 变更规则清单（Rule Changes）

本次不新增/删除规则且不修改先验权重，仅凭 `mealie-recipes/mealie` 主干历史 2 笔经审核的真实异步阻塞 I/O 切片将 1 条 `v2.2` 新规则晋升为 `validated`：

| 规则 ID | 规则包 / 域 | 语义标签 | 状态 / 权重 | 实证依据 |
| :--- | :---: | :---: | :---: | :--- |
| `code.fastapi_blocking_call_in_async_route` | fastapi / code | reliability · none | `implemented → validated` · 4 | `mealie@ee0c519ef0`、`mealie@b3573dc078`（`async def` 路由内直接同步 `open(...)`） |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

后续承接即为 `v2.2.0` 里程碑收工与冻结归档任务（版本号统一升至 `2.2.0`、刷新对外 `README.md` 与 `docs/architecture.md`、采集 5 模块新版界面演示截图，并将阶段蓝图与活动任务迁入 `docs/versions/v2.2.0/`）。

当前客观存在的静态边界包括：3 条高危安全反模式新规则（`config.fastapi_cors_wildcard_credentials`、`auth.pydantic_sensitive_field_exposed`、`config.pydantic_settings_weakened`）在 3 个公开成熟开源仓的 240 PR 与主干历史中均表现为 0 误报、0 公开命中，故仍保持 `implemented`（其中 `config.pydantic_settings_weakened` 在物理隔离的 `EiheiZone` `145c956ed4` 中已命中真实 `cookie_secure=False`，按隔离原则不并入公开晋升口径）；另前端实证模块消费构建期静态快照，未来更新实证报告后需重新执行 `frontend/scripts/export_evaluation_summary.py` 刷新快照。
