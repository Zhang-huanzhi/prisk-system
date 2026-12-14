---
task_id: "040"
target_version: "v2.0.0"
title: "v2.0.0 全方面架构去历史化、FastAPI 迁移与前端交互重构"
status: "Accepted"
branch: "refactor/040-v2-architecture-and-ux-overhaul"
date: "2026-12-09"
---

# 040：v2.0.0 全方面架构去历史化、FastAPI 迁移与前端交互重构

## 1. 背景与目标

`v1.4.0` 完成了 152 条跨仓实证打靶、权重校准与阶段归档，但工程代码层面积累了四类演进债务：
1. 检测器按开发批次命名（`high_value_detectors` / `second_batch_detectors` / `third_batch_detectors` / `code_smells`）而非业务领域组织，测试套件残留历史任务编号；
2. 5 条 `v1.0` 粗粒度演示规则、`legacy_baseline`、`DemoData` 与旧单阶段 CLI 仍耦合在运行时，计分逻辑分散于 4 处，约 5000 行实证评估代码混入在线审计分层，Git 子进程散落于领域与服务层；
3. 本地 HTTP 接口基于标准库 `BaseHTTPRequestHandler` 手写路由与校验，缺乏 Pydantic 契约与 OpenAPI 文档；
4. 前端工作台堆积在单一 `dashboard.tsx`（~2400 行）与 `globals.css`（~1420 行），审查时代码 Diff 与命中线索割裂、切换分支需退回首页、规则文案与报告导出在前后端重复维护。

本任务面向 **`v2.0.0`** 一次性完成以下目标：
- **后端彻底去历史化与领域架构重组**：收敛至 24 条研究规则（23 活跃校准 + 1 默认禁用高噪）与 4 套校准预设，按 `domain/{diff,ast,rules,scoring}`、`services`、`adapters/{git_client,jsonl_store,api}`、`evaluation`、`cli` 重建清晰分层；
- **后端 HTTP 层迁移至 FastAPI + Pydantic v2 + Uvicorn**：提供强类型校验、OpenAPI `/docs`、统一异常映射、`/api/rules/catalog` 与 `/api/reports/export` 单一事实源；
- **前端模块化重构与审查交互升级**：保留 GitHub Primer 视觉规范，重构为分层组件架构，落地顶栏原地分支/样本切换、Diff 行内风险批注卡片与 `1/N` 证据步进器、文件树风险过滤与策略脏状态提示条。

## 2. 范围与边界

### 纳入范围

1. **后端去历史化清理**：移除 5 条 `v1.0` 演示规则、`legacy_baseline`、`backend/data/demo/`、`backend/data/frozen-netbox/`、`DemoData`、`structure_audit` 及 5 个早期单阶段 CLI；离线净化 `backend/data/netbox-samples/netbox-prs.jsonl.gz` 使其严格对齐 24 条研究规则。
2. **后端领域重组与 FastAPI 迁移**：拆分 `domain/{diff,ast,rules,scoring}`、`adapters/{git_client,jsonl_store,api}`、`services/{analysis_service,sample_service,project_service,analysis_cache}`、`evaluation/{metrics,runner,golden_benchmark}`、`cli/{web_cli,eval_cli}`；升级 `pyproject.toml` 与 `uv.lock`。
3. **前端模块化与交互重设计**：拆解 `dashboard.tsx` 与 `globals.css` 为 `types/`、`lib/`、`hooks/`、`components/{layout,source,overview,code-review,rules,policy,shared}/` 与精简 Tailwind v4 `@theme` 样式。
4. **测试套件与活跃文档对齐**：按领域重组后端单元测试并新增 FastAPI `TestClient` 契约测试，保持 24 条研究规则 `golden-bench` 全量通过；更新 `README.md`、`docs/architecture.md`、`docs/operations.md` 与 `docs/tasks/README.md`。

### 不做事项（技术边界）

- 不改动 24 条研究规则的核心 AST/Diff 检测语义、三态原则（`Hit / NotFound / Unanalyzed`）与 Gatekeeper 触发条件。
- 不改动 `docs/versions/v1.0.0`–`v1.4.0` 历史冻结归档、`docs/evaluation/formal-v1.4/` 已固化实证产物、`docs/blueprint.md` 与 `docs/rules/` 规则卡片正文。
- 不引入跨文件符号图分析、数据库持久化或远端多用户认证。

## 3. 技术方案与契约设计

### 核心分层与契约

- **规则注册中心单一数据源**：`prisk/domain/rules/registry.py`（`RuleRegistry`）直接读取 `backend/data/rules/rule-registry.json`（24 条活跃研究规则）并与运行时检测器绑定、可调参数 Schema 执行 1:1 双向一致性校验，经 `GET /api/rules/catalog` 向下游统一提供名称、关注域、触发特征、适用范围、复核建议、已知限制、Gatekeeper 标记、可调参数与默认权重。
- **领域端口与多语言解析协议**：`prisk/domain/ports.py` 定义 `DiffProvider`、`SourceLoader` 与 `SourceAccessError`，由 `adapters/git_client.py` 中的 `LocalGitProvider` 实现，`domain/` 对外层（`adapters/services/evaluation/cli`）保持零 import；`prisk/domain/ast/protocol.py` 定义 `LanguageParser` 与 `ParserRegistry`（内置 `PythonAstParser`），支持后续多语言解析器扩展。
- **单轨配置与快照契约**：彻底移除 `stage03..08` 编号与 `test_collaboration_weight` / `test_collaboration_enabled` 双轨字段；默认预设固定为 `balanced`，保留 4 套校准预设，`workflow.test_collaboration_gap` 与其余 23 条规则统一由 `enabled_rules` 和 `rule_weights` 单轨控制；配置快照升级为单轨 `config.snapshot.v2`（默认 `balanced` 指纹 `cf4dddce36803b54`）。
- **语义化报告与重跑契约**：Diff / 结构 / 规则评估 / 本地分支报告 / 冻结样本报告统一采用 `prisk.diff.v2`、`prisk.structure.v2`、`prisk.rules.v2`、`prisk.branch-report.v2`、`prisk.sample-report.v2`；局部重跑层级统一为 `full_run` / `rules_rerun` / `rescore_only`；Markdown/JSON 报告由 `POST /api/reports/export` 统一渲染导出。
- **FastAPI 端点**：`/api/health`、`/api/cache/stats`、`DELETE /api/cache`、`/api/config/presets`、`/api/rules/catalog`、`/api/samples`、`/api/samples/{pr_number}`、`/api/samples/{pr_number}/analyze`、`/api/projects/load`、`/api/projects/{project_id}/branches`、`/api/analysis/branches`、`/api/reports/export`。

## 4. 交付物与改动清单

### 后端领域与适配器重组
- **核心领域（`backend/prisk/domain/`，对外部层零 import）**：
  - `ports.py`：纯领域端口协议（`DiffProvider`、`SourceLoader`、`SourceAccessError`）；
  - `diff/{path_classifier.py, parser.py}`：统一三点 Diff 解析与路径分类（`prisk.diff.v2`）；
  - `ast/{protocol.py, python_parser.py, extractor.py, framework_bases.py}`：多语言解析抽象协议（`LanguageParser` + `ParserRegistry`）、`PythonAstParser` 实现与语言无关结构提取编排（`prisk.structure.v2`）；
  - `rules/{registry.py, catalog.py, base.py, engine.py, api.py, auth.py, data.py, config.py, code.py, workflow.py}`：统一单一数据源 `RuleRegistry`（24 条研究规则 1:1 双向校验 + 6 域采集器调度，`prisk.rules.v2`，缺口原因码统一为 `unsupported_structure_details`）；
  - `scoring/{config.py, gatekeeper.py, scorer.py, report_export.py}`：单轨 24 规则计分（无 `test_collaboration_*` 双轨字段）、4 套校准预设（默认 `balanced`，`config.snapshot.v2` 指纹 `cf4dddce36803b54`）、直连 `RuleRegistry` 的 Gatekeeper 抬升与 Markdown/JSON 报告渲染。
- **应用服务与离线评估（`backend/prisk/services/`, `backend/prisk/evaluation/`）**：
  - 精简为 `analysis_service.py`、`analysis_cache.py`、`project_service.py`、`sample_service.py` 四个在线服务（重跑层级 `full_run` / `rules_rerun` / `rescore_only`）；
  - 独立 `evaluation/{metrics.py, runner.py, golden_benchmark.py}`，在线层对其 import 为 0；
  - 离线净化 `backend/data/netbox-samples/netbox-prs.jsonl.gz`（48 条 NetBox PR，仅保留 24 条研究规则记录并迁移为 `threshold_structure` / `prisk.structure.v2`）。
- **FastAPI 适配层与 CLI（`backend/prisk/adapters/`, `backend/prisk/cli/`）**：
  - `adapters/git_client.py` 集中管理全部只读 Git 子进程并提供 `LocalGitProvider` 端口实现，`adapters/jsonl_store.py` 统一 JSONL/GZ 读写；
  - `adapters/api/{app.py, dependencies.py, schemas.py, routers/{system,config,samples,projects,analysis,reports}.py}` 实现 12 个强类型端点与 `/docs` OpenAPI 文档；
  - `cli/web_cli.py` 迁移至 Uvicorn + FastAPI，`cli/eval_cli.py` 清除 `--stage05`/`--stage04` 参数改为 `--rule-results`/`--structures`；
  - `backend/pyproject.toml` 升级至 `2.0.0` 并引入 `fastapi`、`uvicorn[standard]`、`pydantic` 及 `dev` 组 `httpx`，同步刷新 `backend/uv.lock`。
- **历史资产移除**：彻底清除 `stage03..08` 编号、5 条 `v1.0` 粗粒度规则、`legacy_baseline`、`test_collaboration` 双轨字段、`http_server.py`、`DemoData`、`structure_audit.py`、旧批次命名检测器、5 个早期单阶段 CLI、`backend/data/demo/` 与 `backend/data/frozen-netbox/`。

### 后端测试套件重组与架构守卫（`backend/tests/`）
- 按 `domain/{test_architecture_boundaries, test_parser_protocol, test_diff, test_ast, rules/*, scoring/*}`、`services/*`、`evaluation/*`、`api/test_fastapi_routes.py` 重组共 205 项测试；
- 新增 `test_architecture_boundaries.py`（AST 静态守卫：`domain/` 零外层依赖、在线层零 `evaluation` 依赖、前后端零 `stage0x`/双轨/废弃规则残留、`RuleRegistry` 1:1 一致性）与 `test_parser_protocol.py`（多语言插件路由验证）。

### 前端模块化与交互重构（`frontend/`）
- 移除单体 `dashboard.tsx`（~2400 行）并精简 `globals.css`（~1420 行 → ~165 行 Tailwind v4 `@theme` 样式），版本升级至 `2.0.0`；
- 新增分层模块：`types/audit.ts`、`lib/{api.ts, formatters.ts, file-tree.ts}`、`hooks/useWorkbench.ts`、`components/Workbench.tsx`、`components/shared/Badges.tsx`、`components/layout/{TopContextBar, ReviewSidebar, PrHeaderBar}.tsx`、`components/source/{WelcomeLauncher, ProjectSwitchModal, SampleDrawer}.tsx`、`components/overview/OverviewTab.tsx`、`components/code-review/{CodeReviewTab, FileTreePanel, DiffFileCard, InlineFindingCard}.tsx`、`components/rules/{RulesTab, RuleDetailDrawer}.tsx`、`components/policy/PolicyTab.tsx`；
- 实现顶栏原地切换分支/样本、Diff 行内风险批注卡片与 `1/N` 跨文件证据步进器、文件树风险角标与过滤、可折叠侧边栏以及策略页底部粘性脏状态应用条；同步清理前端双轨字段与 `stage0x` 枚举。

### 活跃文档对齐
- 更新 `README.md`、`docs/architecture.md`、`docs/operations.md`、`docs/README.md` 与 `docs/tasks/README.md` 至 `v2.0.0` 实现事实。

## 5. 验证与验收

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| 后端全量单元测试（含架构守卫、解析协议与 FastAPI 契约） | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 205 tests` — **OK**（0 失败，0 错误） |
| 24 条研究规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **79 / 79**（`rules_covered: 24`, `pass_rate: 1.0`, `all_passed: true`） |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 前端生产构建 | `npm --prefix frontend run build` | **通过**（Next.js 16.2.12 Turbopack 编译与静态预渲染成功） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

## 6. 已知限制与残余风险

- `v2.0.0` 移除了 `v1.0` 历史演示规则与 `legacy_baseline`，如需复现 `v1.4` 时期 29 规则对比数据需检出 `v1.4.0` 冻结里程碑提交。
- 静态分析仍限定于单文件局部 AST/Diff 与已提交 Git 快照，不含未提交工作区改动。
