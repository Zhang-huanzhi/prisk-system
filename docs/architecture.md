# Prisk-System 架构（v2.0.0）

本文件描述 `v2.0.0` 的工程实现架构。目标系统规格见 [核心蓝图](blueprint.md)。

- **当前实现与目标边界**：当前已落地 36 条局部 AST/Diff 三态研究规则（结合 Task 043 零配置跨文件 DRF/Django 基类自动解析）、4 套校准运行时配置预设、三级快照局部重跑缓存、FastAPI 强类型 HTTP 契约、可复现配置快照报告导出、模块化 Next.js 交互审查工作台以及与在线审计解耦的离线评估管线；蓝图中的机器学习、跨文件全局调用图与数据流分析仍属远期目标。
- **运行时规则目录（真正单一数据源）**：`prisk/domain/rules/registry.py`（`RuleRegistry`）直接从 `backend/data/rules/rule-registry.json` 加载 36 条活跃研究规则（`34 validated / 2 implemented`，全部默认启用）的全部权威元数据，并与运行时执行绑定及可调参数 Schema 执行 1:1 双向校验；彻底移除 `v1.0` 历史演示规则、`stage03..08` 编号与 `test_collaboration` 双轨字段。`code.global_mutable_state` 经 Task 044 声明式容器白名单与 Task 046 实证收敛后晋升为 `validated`。规则目录经 `GET /api/v1/rules/catalog` 统一提供给前端。
- **三态执行**：每次新鲜分析为全部已启用规则记录显式终态（`Hit` / `NotFound` / `Unanalyzed`）。上下文不成立时不记 `NotFound`。
- **延后设计项（Deferred Drafts）**：研究登记册中 5 条 `draft` 项（含 2 张草稿卡片 `data.django_transaction_boundary_changed` 与 `workflow.large_change_scope`，以及 3 条预留项）未进入运行时，保留在研究资产中。

## 运行链路

```text
本地项目路径 + base/head
→ Git 三点 Diff（adapters/git_client.LocalGitProvider → domain/diff，prisk.diff.v2）
→ 多语言结构提取（domain/ast.ParserRegistry + PythonAstParser，prisk.structure.v2）
→ 三级快照缓存与局部重跑判定（services/analysis_cache：full_run / rules_rerun / rescore_only）
→ 36 条三态活跃规则评估（domain/rules.RuleRegistry，prisk.rules.v2，支持动态阈值注入）
→ 单轨透明复核评分 + Gatekeeper 一票抬升（domain/scoring）
→ 固化运行配置快照（config.snapshot.v2 + SHA-256 指纹）
→ FastAPI HTTP API（adapters/api） / Next.js 模块化工作台 / 服务端 Markdown & JSON 报告导出
```

分析只读取已提交快照，不执行 checkout、fetch、merge、pull，不纳入未提交工作区。

## 后端领域分层

```text
backend/prisk/
├─ domain/                      纯领域逻辑（对 adapters/services/evaluation/cli 严格零 import）
│  ├─ ports.py                  领域端口协议（DiffProvider / SourceLoader / SourceAccessError）
│  ├─ diff/                     path_classifier.py、parser.py（prisk.diff.v2 三点 Diff 模型）
│  ├─ ast/                      protocol.py（LanguageParser / ParserRegistry）、python_parser.py（PythonAstParser）、
│  │                            extractor.py（prisk.structure.v2 语言无关编排）、framework_bases.py（原生 DRF/Django 分层闭集）、
│  │                            base_resolver.py（零配置跨文件/同文件静态基类继承链解析器）
│  ├─ rules/                    registry.py（RuleRegistry 单一数据源）、catalog.py、base.py、engine.py（prisk.rules.v2）与 6 大领域检测器：
│  │                            api (6) / auth (7) / data (8) / config (2) / code (12) / workflow (1)
│  └─ scoring/                  config.py、gatekeeper.py、scorer.py（单轨 36 规则计分）、report_export.py
├─ services/                    在线应用编排
│  ├─ analysis_service.py       本地分支审计主用例（注入 LocalGitProvider，输出 prisk.branch-report.v2）
│  ├─ analysis_cache.py         三级快照局部重跑线程安全缓存（full_run / rules_rerun / rescore_only）
│  ├─ project_service.py        本地仓库登记、路径校验与分支枚举
│  └─ sample_service.py         36 条多仓精选 DRF 体验样本按配置实时重算（输出 prisk.sample-report.v2）
├─ adapters/                    外部基础设施边界
│  ├─ git_client.py             唯一只读 Git 子进程封装与 LocalGitProvider 端口适配器
│  ├─ project_config.py         可选项目配置加载器（.prisk.toml / pyproject.toml [tool.prisk]，基于 stdlib tomllib）
│  ├─ jsonl_store.py            JSONL / JSONL.GZ 读写边界
│  └─ api/                      FastAPI 应用工厂（app.py）、统一错误映射（errors.py）、Pydantic v2 请求/响应契约（schemas.py）、
│                               依赖注入（dependencies.py）与 /api/v1 分域路由（routers/{system,config,samples,projects,analysis,reports}.py）
├─ evaluation/                  离线实证评估与黄金基准（metrics.py / runner.py / golden_benchmark.py，与在线核心零反向耦合）
└─ cli/                         正式命令行入口（main.py / check_cli.py / serve_cli.py / web_cli.py 兼容代理 / eval_cli.py 离线评估）
```

### 检测器领域映射（36 条活跃规则）

- **接口契约（`api.py` + `drf_api_rules.py`，6 条）**：`api.drf_viewset_action_changed`、`api.drf_public_parameter_added`、`api.drf_public_parameter_removed`、`api.django_url_pattern_changed`（已收敛纯新增路由）、`api.drf_serializer_fields_all_exposed`、`api.drf_pagination_disabled`。
- **认证与权限（`auth.py` + `drf_auth_rules.py`，7 条）**：`auth.django_csrf_exempt_added`、`auth.drf_permission_policy_downgrade`（Gatekeeper，覆盖 `@action`）、`auth.drf_permission_decorator_removed`、`auth.drf_queryset_scope_tighten_bypassed`、`auth.drf_authentication_bypassed`、`auth.drf_throttle_bypassed`、`auth.drf_serializer_readonly_relaxed`。
- **数据与迁移（`data.py` + `django_migration_rules.py`，8 条）**：`data.django_raw_sql_execution`、`data.django_destructive_migration`（Gatekeeper）、`data.django_non_null_constraint_tightened`、`data.django_signal_receiver_leak`、`data.django_field_rename_without_db_column`、`data.django_irreversible_migration`、`data.django_unique_constraint_added`、`data.django_cascade_delete_introduced`。
- **配置边界（`config.py`，2 条）**：`config.django_sensitive_settings_changed`、`config.drf_global_settings_weakened`（全局权限降级子条件 Gatekeeper）。
- **代码异味与后端安全（`code.py` + `code_security.py`，12 条）**：`code.swallowed_exception`、`code.bare_exception`、`code.dynamic_execution`、`code.unmanaged_open`、`code.deep_control_flow`、`code.hardcoded_secret`、`code.global_mutable_state`（已治噪恢复默认启用）、`code.assert_in_production`、`code.mutable_default_argument`、`code.http_request_without_timeout`、`code.tls_verification_disabled`、`code.unsafe_subprocess_or_deserialization`。
- **流程协同（`workflow.py`，1 条）**：`workflow.test_collaboration_gap`。

实证误报收敛与噪声治理保持有效：`code.hardcoded_secret` 与 3 条新增后端安全规则对测试路径（含 Django 标准 `<app>/tests.py`）直接记 `NotFound`；迁移规则统一识别 `migrations/` 及 `*_migrations/`（如 `db_migrations/`）自定义迁移目录；`code.global_mutable_state` 自动排除 Django/DRF 声明式类属性、`Meta`、`Migration`、`urlpatterns`/`apipatterns`/`*_urls`、常量查找表（`constants.py` / `*_CHOICES` / `*_SETTINGS`）、`settings` 与测试路径；`data.django_non_null_constraint_tightened` 在 `AddField` 上排除 `ManyToManyField`、squashed migration、`AutoField` 及 `auto_now`/`auto_now_add`。

## 运行时配置预设、快照缓存与报告导出

- **4 套 DRF 场景预设（`prisk/domain/scoring/config.py`）**：
  - `balanced`（均衡全量基线，默认，`36 / 36` 条全启用，阈值 `30/65`）
  - `security_focus`（DRF 安全与鉴权专项，`18 / 36` 条安全/鉴权/配置/后端安全子集，阈值 `25/55`，收紧 `hardcoded_secret.min_length = 6`）
  - `release_migration`（发布兼容与迁移护航，`16 / 36` 条数据迁移/API 契约/全局配置子集，阈值 `30/60`）
  - `daily_review`（日常研发与代码健康，`20 / 36` 条代码异味/测试协同/高频 DRF 陷阱子集，阈值 `35/65`，收紧 `deep_control_flow.max_depth = 3`）
  - 36 条规则（含 `workflow.test_collaboration_gap`）全部通过 `enabled_rules` 与 `rule_weights`（0–5）单轨统一控制，无独立协同双轨字段；并支持覆盖 `thresholds`（`medium` / `high`）与规则内部参数 `rule_thresholds`（`code.deep_control_flow.max_depth`、`code.hardcoded_secret.min_length`）。
- **三级快照局部重跑缓存（`prisk/services/analysis_cache.py`）**：
  - 按 `f"{repo}:{base_sha}..{head_sha}"`（加载自定义项目配置时并入框架配置指纹 `:fw=<digest>`）线程安全缓存 Diff 与 AST 结构对象；
  - `full_run`（Tier 0）：首次分析或 `refresh=true` 时全量执行；
  - `rules_rerun`（Tier 1）：规则开关或 `rule_thresholds` 变化时复用 Diff/AST，仅重跑规则引擎与评分；
  - `rescore_only`（Tier 2）：仅权重或分段阈值变化时毫秒级重算评分。
- **评分与 Gatekeeper 一票抬升（`prisk/domain/scoring/scorer.py` & `gatekeeper.py`）**：
  - 统一由 `score_rule_results` 采用分母无关的**指数饱和标尺（`exp_saturation_v1`，锚点 `k=12`）**将累计风险权重分 `earned_points` 映射到 0–100 人工复核优先级分数（`min(100, round(100 * (1 - exp(-earned / 12))))`）并按阈值判定 `low` / `medium` / `high`，消除规则扩容或子集裁剪导致的分母膨胀/漂移问题；
  - 当已启用的 `gatekeeper=true` 规则（`data.django_destructive_migration`、`auth.drf_permission_policy_downgrade` 或 `config.drf_global_settings_weakened` 的全局默认权限降级子条件）命中时，无论综合得分是否达到高风险阈值，均强制将 `risk_level` 抬升至 `"high"` 并记录 `gatekeeper_lift=True` 与命中证据；结构侧扫描同样严格受 `enabled_rules` 约束。
- **报告固化导出（`prisk/domain/scoring/report_export.py` + `POST /api/v1/reports/export`）**：
  - 报告内嵌 `config_snapshot`（`config.snapshot.v2`）与确定性 16 位 SHA-256 指纹 `config_digest`；
  - Markdown 与 JSON 导出完全由后端统一渲染，确保下载产物与运行时评分快照严格一致。

## 规则三态契约

`evaluate_rules` 输出 `prisk.rules.v2`，每条已启用规则恰好一条 `rule_outcomes` 记录，状态严格为：

- `Hit`：检测器产出了该规则的 Finding。命中不代表其余文件或对象均已完整分析，`summary.unanalyzed` 仍保留缺口证据。
- `NotFound`：适用上下文已建立且完整扫描，无 Finding。零条 Finding 本身不是 `NotFound`。
- `Unanalyzed`：存在解析失败或降级、缺少框架或路径上下文、无适用对象或缺少文件变更通道。记录 `reasons` 与 `objects`，不加分，也不表示安全通过。

## 稳定契约

- **开发者 CLI（`prisk` / `python -m prisk`）**：
  - `prisk check base..head`：本地终端与 CI 门禁只读三点 Diff 审计（支持 `text` / `json` / `markdown`、`--preset`、`--config`、`--project-config`、`--enable-rule` / `--disable-rule`、`--fail-on high|medium|gatekeeper|none`、`--max-score`，退出码 `0` 通过 / `1` 触发门禁 / `2` 运行错误）；
  - `prisk serve`：启动本地 FastAPI `/api/v1` 服务（支持 `--host`、`--port`、`--samples`、`--no-samples`、`--reload`、`--with-frontend`、`--open`；`python -m prisk.cli.web_cli` 保留为兼容代理）；
  - **离线实证评估 CLI**：`python -m prisk.cli.eval_cli`（`golden-bench`、`sync-exclusion`、`check-isolation`、`run-batch`、`aggregate`、`calibration-report`、`distribution-audit`、`build-samples`，与在线入口隔离）；
- **HTTP API（FastAPI `/api/v1` + 统一错误结构 `{"error": {"code", "message", "status", "details"}}`）**：
  - 系统与缓存：`GET /api/v1/health`、`GET /api/v1/cache/stats`、`DELETE /api/v1/cache`
  - 策略与规则目录：`GET /api/v1/config/presets`、`GET /api/v1/rules/catalog`
  - 冻结体验样本：`GET /api/v1/samples`、`GET /api/v1/samples/{pr_number}`、`POST /api/v1/samples/{pr_number}/analyze`
  - 本地仓库与分支分析：`POST /api/v1/projects/load`、`GET /api/v1/projects/{project_id}/branches`、`POST /api/v1/analysis/branches`
  - 统一报告导出：`POST /api/v1/reports/export`
  - OpenAPI 文档：`GET /docs`、`GET /redoc`、`GET /openapi.json`
- **数据 Schema**：`prisk.diff.v2`、`prisk.structure.v2`、`prisk.rules.v2`、`config.v2`、`config.snapshot.v2`、`prisk.branch-report.v2`、`prisk.sample-report.v2`、`prisk.sample-dataset.v2`、`prisk.sample-bundle.v2`；离线体验数据统一加载 `backend/data/samples/drf-samples.jsonl.gz`（36 条多仓精选 DRF 真实 PR，含全量 36 规则与零配置基类解析快照）。

## 前端模块化工作台与交互设计

`frontend/` 基于 Next.js、React、TypeScript 与 Tailwind CSS v4 构建，通过 `/api/*` rewrite 对接本地 FastAPI 服务，不直接访问 Git 或磁盘文件。

### 模块结构

```text
frontend/src/
├─ types/
│  ├─ generated/openapi.ts      由 openapi-typescript 从 docs/schemas/openapi-v1.json 自动生成的 /api/v1 契约类型
│  └─ audit.ts                  派生自 OpenAPI 契约的前端强类型模型与 UI 状态类型
├─ lib/                         api.ts（强类型 /api/v1 客户端）、evidence-groups.ts（规则→文件→节点聚合）、formatters.ts、file-tree.ts
├─ hooks/
│  ├─ useWorkbench.ts           主工作台编排（数据源、分支切换、重算、导出与 URL 同步）
│  ├─ useWorkbenchConfig.ts     策略草稿、已应用配置与脏状态 / 预期重跑层级推导
│  ├─ useEvidenceNavigation.ts  证据步进器、高亮行与 Diff 平滑滚动定位
│  └─ useProjectHistory.ts      本地最近项目列表持久化
├─ app/                         layout.tsx、page.tsx、globals.css（GitHub Primer @theme 语义色板）
└─ components/
   ├─ Workbench.tsx             主工作台容器
   ├─ shared/Badges.tsx         风险等级、三态、Gatekeeper、缓存重跑层级徽标
   ├─ layout/                   TopContextBar（原地分支/样本切换）、ReviewSidebar（聚合规则速跳与三态汇总）、PrHeaderBar
   ├─ source/                   WelcomeLauncher、ProjectSwitchModal、SampleDrawer
   ├─ overview/                 OverviewTab（风险总览、聚合重点规则与复核结论）
   ├─ code-review/              CodeReviewTab、FileTreePanel（风险角标与过滤）、DiffFileCard（文件风险摘要条）、InlineFindingCard（同类行内折叠）
   ├─ rules/                    RulesTab（规则→文件两级折叠手风琴 + 36 规则三态矩阵）、RuleDetailDrawer（按文件折叠证据）
   └─ policy/                   PolicyTab、PresetGrid、RuleWeightsMatrix、ThresholdsSidebar
```

### 核心审查交互

- **GitHub Primer 视觉规范**：高对比度炭黑文字（`#1f2328`）、清晰边框（`#d0d7de`）与统一语义徽标；
- **前后端 OpenAPI 契约同步**：后端 `backend/scripts/export_openapi.py` 导出权威 `docs/schemas/openapi-v1.json`，前端 `npm --prefix frontend run gen:types` 生成 `src/types/generated/openapi.ts`，并由 `backend/tests/api/test_openapi_contract.py` 与 `npm --prefix frontend run check:types` 双端校验零漂移；
- **大 PR 证据折叠聚合**：单规则重复 Finding 在概览页、侧边栏、规则三态页（规则 → 文件 → 节点两级手风琴）、规则详情抽屉及 Diff 行内批注中统一聚合折叠，大文件顶部提供紧凑风险分布条；
- **原地上下文切换（TopContextBar）**：审查中可直接在顶栏下拉切换 `base` / `head` 分支、快速互换分支方向、打开样本抽屉或切换本地项目，无需退回欢迎页；
- **Diff 行内风险批注与 `1/N` 步进器**：在代码审查视图中，命中线索以 GitHub Review Comment 形式直接锚定在对应 Diff 行下方（同行重复规则自动折叠展开），顶部提供 `上一处 / 下一处` 步进器跨文件跳转；
- **文件树风险聚合与已审阅状态**：左侧 Sticky 目录树自动合并单子目录、展示单文件命中角标并支持「全部 / 仅风险文件 / 未审阅」过滤，与每个 Diff 卡片的 `Viewed` 勾选状态实时联动；
- **策略脏状态闭环**：在「策略配置」页调整预设、规则开关、权重或阈值时，底部浮现粘性待应用提示条并提示预计触发的局部重跑层级（Tier 1 规则重跑 / Tier 2 评分重算），一键应用并刷新报告。
