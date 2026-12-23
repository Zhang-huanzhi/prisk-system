# Prisk-System 架构说明（v2.1.0）

本文件描述 Prisk-System `v2.1.0` 的工程实现架构、领域分层与对外契约。目标系统远期规格见 [核心蓝图](blueprint.md)，36 条活跃规则的完整定义与预设权重见自动生成的 [DRF 规则参考手册](rules/README.md)。

## 1. 系统定位与边界

- **聚焦场景**：面向 **Django / Django REST Framework（DRF）** 本地 Git 仓库的只读静态代码变更风险审查工具，覆盖终端自查、CI 门禁与四模块本地交互展示工作台（正式中文名称：**后端代码变更风险分析与审查系统**）。
- **零配置基类解析**：通过同文件与仓内跨文件静态继承链追踪，无需针对特定业务仓库硬编码即可识别二次封装的 DRF/Django 基类；面对第三方依赖包或非标准源码根时，提供完全可选的 `.prisk.toml` / `pyproject.toml [tool.prisk]` 覆盖。
- **严格只读与三态诚实**：仅读取已提交的 `base...head` 三点 Diff 快照，不执行 `checkout`、`fetch`、`merge`、`pull`，不纳入未提交工作区；每次新鲜分析为全部已启用规则显式记录 `Hit` / `NotFound` / `Unanalyzed`，并在前端将 `Unanalyzed` 精准拆分为「本次变更未涉及对象」与「静态分析边界」两层，绝不把上下文缺失伪装成安全通过。
- **远期蓝图边界**：蓝图中的机器学习、全仓跨函数数据流/污点分析与运行期动态分析属远期目标，当前系统专注确定性静态 AST/Diff 分析与可复现的人工复核优先级排序。

---

## 2. 端到端运行链路

```text
本地 Git 仓库 + base/head
  → Git 三点 Diff（adapters/git_client.LocalGitProvider → domain/diff，prisk.diff.v2）
  → Python AST 提取 + 零配置跨文件基类解析（domain/ast，prisk.structure.v2）
  → 三级快照缓存与局部重跑判定（services/analysis_cache：full_run / rules_rerun / rescore_only）
  → 36 条三态规则评估（domain/rules.RuleRegistry，prisk.rules.v2，支持动态阈值注入与边界守卫收紧）
  → 指数饱和评分（exp_saturation_v1，k=12）+ Gatekeeper 一票抬升 + config.snapshot.v2（domain/scoring）
  → 开发者 CLI（prisk check） / FastAPI /api/v1（13 端点） / 四模块 Next.js 工作台 / 服务端 Markdown & JSON 报告导出
```

---

## 3. 后端领域分层

后端位于 `backend/prisk/`，采用严格的纯领域隔离架构（由 `backend/tests/domain/test_architecture_boundaries.py` 通过 AST 静态守卫保证）：

```text
backend/prisk/
├─ domain/                      纯领域层（对 adapters / services / evaluation / cli 严格零 import）
│  ├─ ports.py                  领域端口协议（DiffProvider / SourceLoader / SourceAccessError）
│  ├─ diff/                     path_classifier.py（非 Python 静态资源归类）、parser.py（prisk.diff.v2 三点 Diff 模型）
│  ├─ ast/                      protocol.py（LanguageParser / ParserRegistry）、python_parser.py（PythonAstParser）、
│  │                            extractor.py（prisk.structure.v2 语言无关编排）、framework_bases.py（原生 Django/DRF 与生态非目标闭集）、
│  │                            base_resolver.py（零配置跨文件/同文件静态基类继承链解析器）
│  ├─ rules/                    registry.py（RuleRegistry 单一数据源 + 全量规则卡片元数据 dataclass）、catalog.py（enriched_rule_detail）、
│  │                            base.py（含 is_test_file 与 AST 级 callee_last_segment）、engine.py（prisk.rules.v2）
│  │                            及 6 大关注域检测器：api / auth / data / config / code / workflow
│  └─ scoring/                  config.py、gatekeeper.py、scorer.py（exp_saturation_v1）、report_export.py
├─ services/                    在线应用编排（对 evaluation 零 import）
│  ├─ analysis_service.py       本地分支审计主用例（注入 LocalGitProvider，输出 prisk.branch-report.v2）
│  ├─ analysis_cache.py         线程安全三级快照局部重跑缓存（full_run / rules_rerun / rescore_only）
│  ├─ project_service.py        本地仓库登记、路径校验与分支枚举
│  └─ sample_service.py         36 条精选 DRF 演示样本按配置实时重算（输出 prisk.sample-report.v2，目录透传预设分布）
├─ adapters/                    外部基础设施边界（对 evaluation 零 import）
│  ├─ git_client.py             唯一只读 Git 子进程封装（含持久化 cat-file --batch 通道与 LocalGitProvider）
│  ├─ project_config.py         可选项目配置加载器（.prisk.toml / pyproject.toml [tool.prisk]，基于 stdlib tomllib）
│  ├─ jsonl_store.py            JSONL / JSONL.GZ 读写边界
│  └─ api/                      FastAPI 应用工厂（app.py，APP_VERSION="2.1.0"）、统一错误映射（errors.py）、
│                               Pydantic v2 契约（schemas.py，含规则卡片嵌套模型）、依赖注入与 /api/v1 分域路由
├─ evaluation/                  离线实证评估管线与闭集黄金基准（与在线核心零反向耦合）
└─ cli/                         命令行入口（main / check_cli / serve_cli / web_cli 兼容代理 / eval_cli）
```

---

## 4. 核心机制

### 4.1 零配置 DRF 基类解析与可选项目配置

- **语义分层原生闭集（`domain/ast/framework_bases.py`）**：内置完整原生 Django / DRF 基类分层集合（Serializer 族、ViewSet 族、DRF 通用视图族、`APIView`、Django Model 族），以及非框架内建与通用 Django 生态非目标包基类闭集（如 `django_filters`、`django_tables2`、`import_export`、`django_test_migrations`、`drf_yasg`/`drf_spectacular`），不含任何业务仓库硬编码。
- **跨文件静态继承链追踪（`domain/ast/base_resolver.py`）**：通过纯领域 `SourceLoader` 端口按需追踪同一提交快照中的显式原生导入（含别名）、同文件父类、仓内相对/绝对导入与 `__init__.py` 重导出，受深度（默认 `max_depth=6`）、文件预算（默认 `max_files_per_side=64`）与环检测保护。绝不依据类名后缀猜测；遇到第三方依赖包或动态基类时诚实降级为 `unlisted` 并触发 `Unanalyzed (missing_framework_context)`。
- **可选项目配置（`adapters/project_config.py`）**：默认零配置无感运行；按需支持 `--project-config` → 工作区 `.prisk.toml` → 工作区 `pyproject.toml [tool.prisk]` → 目标 `head` 快照 `.prisk.toml` / `pyproject.toml` 逐级发现，配置指纹自动并入快照缓存键。详细规范见 [Django / DRF 基类解析规范](rules/known-framework-bases.md)。

### 4.2 单一数据源规则注册中心、全量卡片元数据与三态契约

- **`RuleRegistry` 单一数据源**：`prisk/domain/rules/registry.py` 直接读取 `backend/data/rules/rule-registry.json` 中的 **36 条活跃规则**（`34 validated / 2 implemented`），无损承载 `rationale`、`definition`（含 `trigger_features` 与 `non_trigger`）、`basis`、`limitations_detail`、`validation_obligation`、`applicability`、`target_layer` 与 `evidence_types`，同时驱动运行时规则引擎、`GET /api/v1/rules/catalog`、`GET /api/v1/rules/{rule_id}`（透传 4 套 `preset_membership`）与自动生成的 [DRF 规则参考手册](rules/README.md)（由 `backend/scripts/generate_rules_manual.py --check` 及单元测试防止漂移）。
- **六大关注域**：`api`（6 条）、`auth`（7 条）、`data`（8 条）、`config`（2 条）、`code`（12 条）、`workflow`（1 条）；另有 5 条 `draft` 研究项保留在登记册中，不进入运行时。
- **三态终态契约与覆盖边界收敛（`prisk.rules.v2`）**：
  - `Hit`：检测器产出了该规则的 Finding，并附带可定位的文件、行号与结构证据；`summary.unanalyzed` 仍保留其余文件的缺口证据。
  - `NotFound`：适用上下文已完整建立且扫描无异常，未发现对应特征。
  - `Unanalyzed`：存在解析失败、缺少框架/路径上下文或无适用对象；显式记录 `reasons` 与 `objects`，不计分也不表示安全通过。`path_classifier.py` 将常见非 Python 静态/模板/数据/样式/国际化资源归为 `non_production`（保留 `pyproject.toml` 及自定义无后缀脚本为 `unknown`），业务框架规则对 `test` 角色文件早退，`base.py` 提供 AST 级 `callee_last_segment()` 避免接收者括号截断误报，且 `code.mutable_default_argument` 优先读取已提取的 `parameter_defaults`。

### 4.3 四套 DRF 预设、指数饱和标尺与三级局部重跑

- **4 套 DRF 场景预设（`domain/scoring/config.py`）**：
  - `balanced`（默认，`36 / 36` 规则，阈值 `30 / 65`，指纹 `fbac90834798a647`）：综合审查与默认 CI 门禁。
  - `security_focus`（`18 / 36` 规则，阈值 `25 / 55`，`min_length=6`，指纹 `1b07a11a578cd126`）：DRF 鉴权、CSRF、全局安全配置、原生 SQL 与后端高危安全防线。
  - `release_migration`（`16 / 36` 规则，阈值 `30 / 60`，指纹 `7fa145da8c573a60`）：数据库迁移、锁表约束、URL/DRF 接口兼容与全局部署配置。
  - `daily_review`（`20 / 36` 规则，阈值 `35 / 65`，`max_depth=3`，指纹 `91adc855f7f30d9e`）：代码结构健康、异常处理、外部请求超时、测试协同及高频 DRF 陷阱。
  - 全部 36 条规则统一通过 `enabled_rules`、`rule_weights`（0–5）、`thresholds`（`medium / high`）与 `rule_thresholds`（`code.deep_control_flow.max_depth`、`code.hardcoded_secret.min_length`）单轨控制。
- **指数饱和百分制（`exp_saturation_v1`，锚点 `k=12`）**：按命中规则去重权重和 `earned_points` 计算 `min(100, round(100 * (1 - exp(-earned_points / 12))))`，与已启用规则总分母解耦，消除全量与子集预设切换时的分数漂移。
- **Gatekeeper 一票抬升（`domain/scoring/gatekeeper.py`）**：严格受 `enabled_rules` 约束。当 `data.django_destructive_migration`、`auth.drf_permission_policy_downgrade` 或 `config.drf_global_settings_weakened`（仅全局默认权限降级子条件）已启用且命中时，强制将 `risk_level` 抬升至 `high` 并记录 `gatekeeper_lift=True`，不改变统计分。
- **三级快照局部重跑缓存（`services/analysis_cache.py`）**：按 `repo:base_sha..head_sha[:fw=<digest>]` 线程安全缓存 Diff 与 AST 结构：`full_run`（Tier 0）、`rules_rerun`（Tier 1）、`rescore_only`（Tier 2）。
- **可复现配置快照与服务端报告导出（`domain/scoring/report_export.py`）**：每份报告固化 `config.snapshot.v2` 与 16 位 SHA-256 指纹 `config_digest`，Markdown 与 JSON 均由后端统一渲染。

---

## 5. 稳定外部契约

- **开发者 CLI（`prisk` / `python -m prisk`，`--version` 输出 `prisk 2.1.0`）**：
  - `prisk check base..head`：只读三点 Diff 终端审查与 CI 门禁（支持 `text` / `json` / `markdown`、`--preset`、`--config`、`--project-config`、`--enable-rule` / `--disable-rule`、`--fail-on high|medium|gatekeeper|none`、`--max-score`，退出码 `0` 通过 / `1` 触发门禁 / `2` 运行错误）。
  - `prisk serve`：启动本地 FastAPI `/api/v1` 服务，支持 `--with-frontend`、`--open`、`--samples` / `--no-samples`、`--reload`（`python -m prisk.cli.web_cli` 保留为兼容代理）。
  - 离线实证 CLI：`python -m prisk.cli.eval_cli`（`golden-bench`、`sync-exclusion`、`check-isolation`、`run-batch`、`v2-report`、`aggregate`、`calibration-report`、`distribution-audit`、`build-samples`，与在线入口隔离）。
- **HTTP API（FastAPI `/api/v1`，共 13 个端点）**：统一错误载荷 `{"error": {"code", "message", "status", "details"}}`，`/api/v1/health` 动态返回 `request.app.version`（`2.1.0`），OpenAPI 文档位于 `/docs`、`/redoc` 与 `/openapi.json`：
  - 系统与缓存：`GET /api/v1/health`、`GET /api/v1/cache/stats`、`DELETE /api/v1/cache`
  - 策略与规则：`GET /api/v1/config/presets`、`GET /api/v1/rules/catalog`、`GET /api/v1/rules/{rule_id}`
  - 体验样本：`GET /api/v1/samples`、`GET /api/v1/samples/{pr_number}`、`POST /api/v1/samples/{pr_number}/analyze`
  - 本地分支审计：`POST /api/v1/projects/load`、`GET /api/v1/projects/{project_id}/branches`、`POST /api/v1/analysis/branches`
  - 报告导出：`POST /api/v1/reports/export`
- **数据 Schema 与内置演示样本**：`prisk.diff.v2`、`prisk.structure.v2`、`prisk.rules.v2`、`config.v2`、`config.snapshot.v2`、`prisk.branch-report.v2`、`prisk.sample-report.v2`、`prisk.sample-dataset.v2`、`prisk.sample-bundle.v2`。随仓演示样本为 `backend/data/samples/drf-samples.jsonl.gz`（36 条多仓精选 DRF PR，经 `Task 053` 刷新；与 `docs/evaluation/formal-v2.0/` 冻结的 240 条正式实证集物理区分）。

---

## 6. 前端四模块展示架构与工作台

`frontend/` 基于 Next.js 16、React 19、TypeScript 与 Tailwind CSS v4 构建，遵循 GitHub Primer 视觉规范，仅通过 `/api/*` rewrite 代理对接本地 FastAPI 服务（`PRISK_API_ORIGIN`，默认 `http://127.0.0.1:8765`），不直接读取 Git 或磁盘文件。

```text
frontend/
├─ scripts/
│  ├─ check-openapi-types.mjs   OpenAPI 生成类型漂移校验脚本
│  └─ export_rule_examples.py   从黄金基准用例提取只读正反例 Diff 至 rule-examples.json
├─ tests/
│  ├─ rule-browser.test.mjs     知识库组合筛选与来源证据校验单测
│  ├─ scoring-model.test.mjs    指数饱和公式、去重明细、红线双情形与策略差异单测
│  └─ workbench-insights.test.mjs 首屏结论、双层 Unanalyzed 分类与典型案例匹配单测
└─ src/
   ├─ types/
   │  ├─ generated/openapi.ts   由 openapi-typescript 从 docs/schemas/openapi-v1.json 生成
   │  └─ audit.ts               派生自 OpenAPI 契约的前端领域模型与 TopView/UI 状态类型
   ├─ lib/                      api.ts、evidence-groups.ts、file-tree.ts、formatters.ts、
   │                            rule-browser.ts、rule-guides.ts、rule-examples.json、
   │                            scoring-model.ts、workbench-insights.ts
   ├─ hooks/                    useWorkbench、useWorkbenchConfig、useEvidenceNavigation、useProjectHistory
   ├─ app/                      layout.tsx、page.tsx、globals.css（GitHub Primer @theme 语义色板）
   └─ components/
      ├─ AppShell.tsx           四模块全局外壳（系统介绍 / 规则知识库 / 评分模型与策略 / 工作台）
      ├─ Workbench.tsx          实例代码审查工作台容器
      ├─ shared/                Badges.tsx、TermHint.tsx（关键术语就地释义，支持 Escape 关闭）
      ├─ layout/                GlobalHeader、TopContextBar、ReviewSidebar、PrHeaderBar
      ├─ intro/                 IntroPage、ReportPreview（默认样本或当前报告四步串联预览）
      ├─ scoring/               ScoringModelPage、SaturationCurveChart（纯 SVG）、ScoreBreakdownCard、
      │                         GatekeeperSection、PresetComparePanel（无副作用预览）、ScoringSandbox
      ├─ source/                WelcomeLauncher、ProjectSwitchModal、SampleDrawer（典型案例导览）
      ├─ overview/              OverviewTab（首屏结论 + 覆盖双层拆解）、TechnicalDiagnosticsPanel（默认折叠）、
      │                         FrameworkResolutionCard
      ├─ code-review/           CodeReviewTab（独立滚动 Diff 容器）、FileTreePanel、DiffFileCard、InlineFindingCard
      ├─ rules/                 RuleKnowledgeBase（5 维筛选独立库）、RuleDetailContent、RuleDetailDrawer、
      │                         RuleGuide、RuleReportEvidence、RulesTab（规则评估结果与双层子筛选）
      └─ policy/                PolicyTab、PresetGrid、RuleWeightsMatrix、ThresholdsSidebar
```

- **前后端契约零漂移**：后端 `backend/scripts/export_openapi.py` 导出 `docs/schemas/openapi-v1.json`，前端 `npm --prefix frontend run gen:types` 生成 `openapi.ts`，并由 `test_openapi_contract.py` 与 `npm --prefix frontend run check:types` 双端校验。
- **核心体验与可用性保障**：
  - 顶层四模块通过 URL 查询参数（`?view=intro|kb|scoring|workbench`、`rule=`、`pr=`）保持刷新与浏览器历史前进/后退一致，切换模块完整保留已加载报告与未应用策略草稿；
  - `SampleDrawer`、`ProjectSwitchModal`、`RuleDetailDrawer` 与 `TermHint` 统一支持 `Escape` 退出；跨 Tab 或折叠/筛选态证据定位通过 `locateNonce` 自动展开目标文件、清理阻塞筛选并在独立代码滚动容器内高亮目标行，同时对文件级或被截断行提供明确提示。
