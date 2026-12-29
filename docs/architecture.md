# Prisk-System 架构说明（v2.2.0）

本文件描述 Prisk-System `v2.2.0` 的工程实现架构、插件化领域分层与对外契约。目标系统远期规格见 [核心蓝图](blueprint.md)，8 个规则包 / 57 条活跃规则的完整定义与预设权重见自动生成的 [规则参考手册](rules/README.md)。

## 1. 系统定位与边界

- **聚焦场景**：面向 **Python 后端（Django / DRF 与现代 FastAPI 全栈：FastAPI + Pydantic / `pydantic-settings` + SQLAlchemy + Alembic）** 本地 Git 仓库的只读静态代码变更风险审查工具，覆盖终端自查、CI 门禁与五模块本地交互展示工作台（正式中文名称：**后端代码变更风险分析与审查系统**）。
- **零配置栈探测与跨文件基类解析**：通过读取目标提交快照的依赖清单（支持 Monorepo 根及深度 ≤ 2 子目录，无清单时按变更 Python 文件导入兜底）自动激活适用规则包，将未激活技术栈规则清晰归入 `excluded_by_stack` 并诚实披露 `detected_unsupported_deps`；仓内自定义的 Django / DRF / Pydantic / SQLAlchemy 二次封装基类均通过静态继承链跨文件自动追踪，第三方依赖包或非标准配置按需通过 `.prisk.toml` / `pyproject.toml [tool.prisk]` 覆盖。
- **严格只读与四层状态守恒**：仅读取已提交的 `base...head` 三点 Diff 快照，不执行 `checkout`、`fetch`、`merge`、`pull`，不纳入未提交工作区；严格区分 `excluded_by_stack`（项目未用该栈）、`disabled_rules`（激活包内被策略或用户关闭）、`Unanalyzed`（拆分为「本次未涉及对象」与「静态分析边界」双层）与 `Hit` / `NotFound`，绝不把无关框架或上下文缺失伪装成安全通过。
- **远期蓝图边界**：蓝图中的机器学习、全仓跨函数数据流/污点分析与运行期动态分析属远期目标，当前系统专注确定性静态 AST/Diff 分析与可复现的人工复核优先级排序。

---

## 2. 端到端运行链路

```text
本地 Git 仓库 + base/head
  → Git 三点 Diff（adapters/git_client.LocalGitProvider → domain/diff，prisk.diff.v2）
  → Python AST 提取 + 零配置跨文件基类解析（domain/ast，prisk.structure.v2）
  → 零配置栈探测与 L1–L5 配置解析（domain/rules/core/stack_detector + domain/scoring/config）
  → 三级快照缓存与局部重跑判定（services/analysis_cache：full_run / rules_rerun / rescore_only）
  → 8 规则包 / 57 条三态规则评估（domain/rules/core/engine + packs/*，prisk.rules.v2）
  → 指数饱和评分（exp_saturation_v1，k=12）+ GatekeeperHook 一票抬升 + config.snapshot.v3（domain/scoring）
  → 开发者 CLI（prisk check） / FastAPI /api/v1（13 端点） / 五模块 Next.js 工作台 / 服务端 Markdown & JSON 报告导出
```

---

## 3. 后端领域分层

后端位于 `backend/prisk/`，采用严格的纯领域隔离与规则包插件化架构（由 `backend/tests/domain/test_architecture_boundaries.py` 与 `test_pack_plugin_contract.py` 自动守卫）：

```text
backend/prisk/
├─ domain/                      纯领域层（对 adapters / services / evaluation / cli 严格零 import）
│  ├─ ports.py                  领域端口协议（DiffProvider / SourceLoader / SourceAccessError）
│  ├─ diff/                     path_classifier.py（非 Python 静态资源与 alembic/migrations 归类）、parser.py（prisk.diff.v2）
│  ├─ ast/                      protocol.py、python_parser.py（含参数/注解/装饰器/成员/体类型通用摘要）、
│  │                            extractor.py（prisk.structure.v2）、framework_bases.py（Django/DRF/Pydantic/SQLAlchemy 原生闭集与生态非目标闭集）、
│  │                            base_resolver.py（零配置跨文件静态继承链与 __init__.py 桶重导出解析器）
│  ├─ rules/
│  │  ├─ __init__.py            唯一对外门面与默认装配根（DEFAULT_PACK_REGISTRY / DEFAULT_RULE_REGISTRY）
│  │  ├─ core/                  框架无关内核（对 packs/ 严格零 import；零框架/规则字面量硬编码）：
│  │  │                         contracts.py（PackManifest / CollectorBatchResult / GatekeeperHook / 三轴标签）、
│  │  │                         base.py、pack_registry.py（DAG 拓扑与传递闭包）、registry.py（JSON 双射校验）、
│  │  │                         stack_detector.py（L1 依赖清单与 import_markers 探测）、engine.py（prisk.rules.v2）、catalog.py
│  │  └─ packs/                 8 个插件化规则包（仅允许按 manifest.requires 声明跨包依赖）：
│  │                            __init__.py（PACK_MANIFESTS 唯一注册入口）、
│  │                            python/（12：quality.py 含作用域级控制流聚合、security.py）、workflow/（1）、
│  │                            django/（12，2 GK）、drf/（11，requires=["django"]，1 GK）、
│  │                            fastapi/（7，1 GK）、pydantic/（5）、sqlalchemy/（5）、alembic/（4，1 GK）
│  └─ scoring/                  config.py（声明式 PresetSelector、config.snapshot.v3、legacy_v2_config_digest）、
│                               gatekeeper.py（纯 GatekeeperHook 执行器）、scorer.py（exp_saturation_v1）、report_export.py
├─ services/                    在线应用编排（对 evaluation 零 import）
│  ├─ analysis_service.py       本地分支审计主用例（贯通 L1–L5、pack_resolution 与四层守恒，输出 prisk.branch-report.v2）
│  ├─ analysis_cache.py         线程安全三级快照局部重跑缓存（cache_key 不含 packs_digest，切包命中 Tier 1 rules_rerun）
│  ├─ project_service.py        本地仓库登记、路径校验与分支枚举
│  └─ sample_service.py         48 条双栈精选演示样本（36 DRF + 12 FastAPI）按每条 PR active_packs 实时重算与跨栈无损切换
├─ adapters/                    外部基础设施边界（对 evaluation 零 import）
│  ├─ git_client.py             唯一只读 Git 子进程封装（含持久化 cat-file --batch、list_files 与 LocalGitProvider）
│  ├─ project_config.py         可选项目配置加载器（.prisk.toml / pyproject.toml [tool.prisk.{packs,framework}]）
│  ├─ jsonl_store.py            JSONL / JSONL.GZ 读写边界
│  └─ api/                      FastAPI 应用工厂（app.py，APP_VERSION="2.2.0"）、统一错误映射（errors.py）、
│                               Pydantic v2 契约（schemas.py，含三轴元数据与 PackResolutionModel）、依赖注入与 /api/v1 分域路由
├─ evaluation/                  离线实证评估管线（含多包 v22-report）与 183 用例闭集黄金基准
└─ cli/                         命令行入口（main / check_cli 含 --pack / serve_cli / web_cli 兼容代理 / eval_cli）
```

---

## 4. 核心机制

### 4.1 三轴正交规则体系（`rule-registry.v2`）与 `PackManifest` 插件化

- **三轴正交模型**：
  - **风险语义轴**：`domain`（`api` 12 / `auth` 10 / `data` 17 / `config` 4 / `code` 13 / `workflow` 1）、`quality_attr`（`security` 23 / `reliability` 17 / `compatibility` 15 / `maintainability` 1 / `process` 1）、`breaking_impact`（`breaking` 23 / `contract_change` 1 / `none` 33）；历史 `rule_family` 保留为 `deprecated` 兼容字段，全部既定 `rule_id` 永不重命名。
  - **技术归属轴**：`language`（`python`）、`pack`（8 包单值枚举）与 `requires`（DAG 依赖闭包）；常驻包 `python` (12) + `workflow` (1) 始终启用，按栈启用 `django` (12) / `drf` (11) 或 `fastapi` (7) / `pydantic` (5) / `sqlalchemy` (5) / `alembic` (4)。
  - **策略执行轴**：`severity`、`gatekeeper`、`params` 与声明式 `PresetSelector`。
- **零改核心扩展能力**：`PackManifest` 统一封装包元数据、PyPI 探测名与 `import_markers`、规则绑定、统一 `CollectorBatchResult` 收集器与 `GatekeeperHook`。新增 `fastapi`、`pydantic`、`sqlalchemy`、`alembic` 4 包时，6 个核心文件（`core/{engine,registry,pack_registry,stack_detector}.py` 与 `scoring/{config,gatekeeper}.py`）均保持 **0 行改动**。

### 4.2 零配置栈探测、基类解析与四层状态守恒

- **L1–L5 配置解析优先级**：L1 `resolve_active_packs`（CLI `--pack`/API `packs` → `.prisk.toml [packs].enabled` → 目标 `head` 快照根及深度 ≤ 2 依赖清单 → 无清单时变更文件 `import_markers` 兜底 → `always_on`，并计算 `requires` 传递闭包）→ L2 `PresetSelector(pool)` → L3 `--config` JSON → L4 `--enable-rule` / `--disable-rule`（越界强开未激活包规则显式报 HTTP `400` / exit `2`）→ L5 权重 `0..5` 与阈值 `0 ≤ medium < high ≤ 100`。
- **四层状态守恒**：每份新鲜报告严格满足 `57 == active_pack_rules + excluded_by_stack`、`active_pack_rules == enabled + disabled`、`enabled == hit + not_found + unanalyzed`；未覆盖第三方运行时库汇总于 `pack_resolution.detected_unsupported_deps` 诚实披露。
- **零配置跨文件基类解析**：原生闭集覆盖 Django / DRF、Pydantic（`BaseModel` / `BaseSettings`）与 SQLAlchemy（`DeclarativeBase` / `declarative_base()`），支持 `__init__.py` 桶重导出，受深度（默认 `6`）与单侧文件预算（默认 `64`）保护；详细规范见 [框架基类零配置解析规范](rules/known-framework-bases.md)。

### 4.3 声明式预设、指数饱和标尺与 `config.snapshot.v3`

- **4 套声明式场景预设（`domain/scoring/config.py`）**：按 `match_all` / `domain` / `quality_attr` / `breaking_impact` + 既有校准补入与严重度默认权重在 `active_packs` 池内自动筛选：
  - `balanced`（默认，阈值 `30/65`，`max_depth=4, min_length=8`）：全库 `57` / DRF `36` / FastAPI `34`；
  - `security_focus`（阈值 `25/55`，`min_length=6`）：全库 `25` / DRF `18` / FastAPI `13`；
  - `release_migration`（阈值 `30/60`）：全库 `32` / DRF `16` / FastAPI `16`；
  - `daily_review`（阈值 `35/65`，`max_depth=3`）：全库 `21` / DRF `20` / FastAPI `14`。
- **指数饱和百分制（`exp_saturation_v1`，锚点 `k=12`）**：按命中规则去重权重和 `earned_points` 计算 `min(100, round(100 * (1 - exp(-earned_points / 12))))`，跨预设与跨技术栈分数刻度稳定；`code.deep_control_flow` 按文件内具名作用域聚合为单条 Finding 并附 `over_depth_node_count` / `over_depth_lines`。
- **Gatekeeper 一票抬升（5 条）**：`data.django_destructive_migration`、`auth.drf_permission_policy_downgrade`、`config.drf_global_settings_weakened`（仅全局默认权限降级子条件）、`auth.fastapi_auth_dependency_removed`、`data.alembic_destructive_migration`；仅在所属包激活且规则启用时生效，不改变统计分。
- **前向稳定配置快照（`config.snapshot.v3`）与兼容投影**：`config_digest` 仅哈希 `active_packs`、`enabled_rules` 及其权重/参数，未来新增未激活包不导致历史项目摘要变化；在 DRF 4 包基线下同步输出 `legacy_v2_digest` 与 `v2.1.0` 四套预设指纹逐字一致。
- **三级快照局部重跑缓存（`services/analysis_cache.py`）**：缓存键 `repo:base_sha..head_sha[:fw=<digest>]`（不含 `packs_digest`），切换规则包、启用规则或内部阈值时命中缓存走 Tier 1 `rules_rerun`，仅改权重/阈值走 Tier 2 `rescore_only`。

---

## 5. 稳定外部契约

- **开发者 CLI（`prisk` / `python -m prisk`，`--version` 输出 `prisk 2.2.0`）**：
  - `prisk check base..head`：只读三点 Diff 终端审查与 CI 门禁（支持 `text` / `json` / `markdown`、`--pack`、`--preset`、`--config`、`--project-config`、`--enable-rule` / `--disable-rule`、`--fail-on high|medium|gatekeeper|none`、`--max-score`，退出码 `0` 通过 / `1` 触发门禁 / `2` 运行错误）。
  - `prisk serve`：启动本地 FastAPI `/api/v1` 服务，支持 `--with-frontend`、`--open`、`--samples` / `--no-samples`、`--reload`（`python -m prisk.cli.web_cli` 保留为兼容代理）。
  - 离线实证 CLI：`python -m prisk.cli.eval_cli`（`golden-bench`、`sync-exclusion`、`check-isolation`、`run-batch`、`v2-report`、`v22-report`、`aggregate`、`calibration-report`、`distribution-audit`、`build-samples`）。
- **HTTP API（FastAPI `/api/v1`，共 13 个端点）**：统一错误载荷 `{"error": {"code", "message", "status", "details"}}`，`/api/v1/health` 动态返回 `request.app.version`（`2.2.0`），OpenAPI 文档位于 `/docs`、`/redoc` 与 `/openapi.json`：
  - 系统与缓存：`GET /api/v1/health`、`GET /api/v1/cache/stats`、`DELETE /api/v1/cache`
  - 策略与规则：`GET /api/v1/config/presets`、`GET /api/v1/rules/catalog`（含 8 包清单与三轴标签）、`GET /api/v1/rules/{rule_id}`
  - 体验样本：`GET /api/v1/samples`（48 条双栈样本，透传 `active_packs`）、`GET /api/v1/samples/{pr_number}`、`POST /api/v1/samples/{pr_number}/analyze`
  - 本地分支审计：`POST /api/v1/projects/load`、`GET /api/v1/projects/{project_id}/branches`、`POST /api/v1/analysis/branches`
  - 报告导出：`POST /api/v1/reports/export`
- **数据 Schema 与内置演示样本**：`prisk.diff.v2`、`prisk.structure.v2`、`prisk.rules.v2`、`rule-registry.v2`、`config.snapshot.v3`、`prisk.branch-report.v2`、`prisk.sample-report.v2`、`prisk.sample-dataset.v2`、`prisk.sample-bundle.v2`。随仓演示样本为 `backend/data/samples/drf-samples.jsonl.gz`（48 条双栈精选 PR：36 DRF + 12 FastAPI；与 `formal-v2.0` DRF 240 PR 和 `formal-v2.2` FastAPI 240 PR 实证集物理区分）。

---

## 6. 前端五模块展示架构与工作台

`frontend/` 基于 Next.js 16、React 19、TypeScript 与 Tailwind CSS v4 构建，遵循 GitHub Primer 视觉规范，仅通过 `/api/*` rewrite 代理对接本地 FastAPI 服务（`PRISK_API_ORIGIN`，默认 `http://127.0.0.1:8765`），不直接读取 Git 或磁盘文件。

```text
frontend/
├─ scripts/
│  ├─ check-openapi-types.mjs       OpenAPI 生成类型漂移校验脚本
│  ├─ export_rule_examples.py       从黄金基准用例提取只读正反例 Diff 至 rule-examples.json
│  └─ export_evaluation_summary.py  从黄金基准与冻结双栈实证报告生成 evaluation-summary.json（支持 --check）
├─ tests/
│  ├─ rule-browser.test.mjs         知识库三轴正交筛选与来源证据校验单测
│  ├─ scoring-model.test.mjs        指数饱和公式、去重明细、红线双情形与规则包定界单测
│  ├─ workbench-insights.test.mjs   首屏结论、四层状态守恒、双层 Unanalyzed 与双栈案例单测
│  └─ evaluation-view.test.mjs      实证快照一致性、跨范式统计与 57 规则检验矩阵单测
└─ src/
   ├─ types/
   │  ├─ generated/openapi.ts       由 openapi-typescript 从 docs/schemas/openapi-v1.json 生成
   │  └─ audit.ts                   派生自 OpenAPI 契约的前端领域模型与五模块 TopView 状态类型
   ├─ lib/                          api.ts、evaluation-summary.{json,ts}、evaluation-types.ts、
   │                                evidence-groups.ts、file-tree.ts、formatters.ts、rule-basis.ts、
   │                                rule-browser.ts、rule-guides.ts、rule-examples.json、
   │                                scoring-model.ts、workbench-insights.ts
   ├─ hooks/                        useWorkbench、useWorkbenchConfig、useEvidenceNavigation、useProjectHistory
   ├─ app/                          layout.tsx、page.tsx、globals.css（GitHub Primer @theme 语义色板）
   └─ components/
      ├─ AppShell.tsx               五模块全局外壳（系统介绍 / 规则知识库 / 评分模型与策略 / 实证验证 / 工作台）
      ├─ Workbench.tsx              实例代码审查工作台容器
      ├─ shared/                    Badges.tsx、DisclosureSection.tsx（统一渐进式披露）、TermHint.tsx
      ├─ layout/                    GlobalHeader、TopContextBar（含「审查入口」往返）、ReviewSidebar、PrHeaderBar
      ├─ intro/                     IntroPage、ReportPreview（默认样本或当前报告四步串联预览）
      ├─ scoring/                   ScoringModelPage（3 专题 Tab）、SaturationCurveChart（纯 SVG）、ScoreBreakdownCard、
      │                             GatekeeperSection、PresetComparePanel、ScoringSandbox
      ├─ evaluation/                EvaluationPage（4 专题 Tab）、CrossParadigmPanel、RuleValidationMatrix（与知识库双向联动）
      ├─ source/                    WelcomeLauncher（双栈案例速览与往返返回）、ProjectSwitchModal、SampleDrawer（双栈分段筛选）
      ├─ overview/                  OverviewTab（首屏结论 + 覆盖与规则包透明化）、TechnicalDiagnosticsPanel、FrameworkResolutionCard
      ├─ code-review/               CodeReviewTab（独立滚动 Diff 容器 + Gatekeeper 优先步进）、FileTreePanel、DiffFileCard、InlineFindingCard
      ├─ rules/                     RuleKnowledgeBase（8 包三轴正交筛选）、RuleDetailContent（API 通用回退 + 结构化依据外链）、
      │                             RuleDetailDrawer、RuleGuide、RuleReportEvidence、RulesTab（激活包聚焦 + 按栈跳过开关）
      └─ policy/                    PolicyTab（本地仓手动切包 + 依赖闭包）、PresetGrid、RuleWeightsMatrix（可搜索手风琴）、ThresholdsSidebar
```

- **前后端契约与实证快照零漂移**：后端 `export_openapi.py` 导出 `docs/schemas/openapi-v1.json`，前端 `gen:types` 生成 `openapi.ts`，并由 `test_openapi_contract.py` 与 `check:types` 双端校验；实证视图由 `export_evaluation_summary.py --check` 保证与冻结实证产物 100% 同步。
- **核心体验与可用性保障**：
  - 顶层五模块通过 URL 查询参数（`?view=intro|kb|scoring|evaluation|workbench`、`rule=`、`pr=`）保持刷新与浏览器历史前进/后退一致，切换模块完整保留已加载报告与未应用策略草稿；
  - `SampleDrawer`、`ProjectSwitchModal`、`RuleDetailDrawer` 与 `TermHint` 统一支持 `Escape` 退出；线索步进器按 Gatekeeper 优先 → 严重度降序 → 文件路径与行号排序，跨 Tab 证据定位通过 `locateNonce` 自动展开目标文件并在独立代码滚动容器内高亮定位。
