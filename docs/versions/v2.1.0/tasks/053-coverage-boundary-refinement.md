---
task_id: "053"
target_version: "v2.1.0"
title: "静态覆盖边界口径收紧与三态说明精准化"
status: "Accepted"
branch: "feat/053-coverage-boundary-refinement"
date: "2026-12-21"
---

# 053：静态覆盖边界口径收紧与三态说明精准化

## 1. 背景与目标

按 [v2.1 蓝图](v2.1-blueprint.md) 与 [Task 052](052-workbench-clarity-and-cases.md) 收尾记录，在检查 DefectDojo `#4188`、NetBox `#5992` 等内置 DRF 样本时，静态覆盖边界与三态汇报存在四类失真或噪音源：

1. **单规则保守守卫误报 `unsupported_structure_details`**：
   - `code.mutable_default_argument` 在读取 AST 已提取好的 `details["parameter_defaults"]` 之前，先因长函数体 `source_segment_truncated` 提前退避（`#4188` 产生 40 项、36 PR 共 156 项）；
   - `base.py` 的 `last_segment()` 按首个 `(` 截断字符串，导致 `"...(id={})".format` / `(...).encode` 等常规调用在 `data.django_destructive_migration` 中解析失败并向 `summary.unanalyzed` 泄漏 17 个非迁移 `call` 节点缺口。
2. **非 Python 资源文件污染 `path_classification_unavailable`**：`path_classifier.py` 将 `.html` / `.json` / `.yaml` / `.yml` / `.po` / `.css` / `.scss` / `.tpl` / `.txt` / `.sh` 等非 Python 资源判为 `unknown`，导致全量 36 PR 产生 186 项（`#4188` 16 项）路径缺口并使 `workflow.test_collaboration_gap` 整体退避。
3. **`missing_framework_context` 在测试类、标准装饰器与通用 Django 生态非目标基类上扩散**：
   - `auth.django_csrf_exempt_added` 将 `@property` / `@classmethod` / `@staticmethod` 等标准裸装饰器当作潜在 `csrf_exempt` 别名；
   - DRF/Django 业务框架规则未跳过 `test` 角色文件，将 `test_api.py` 中的测试类批量记入 `missing_framework_context`；
   - `django_filters.FilterSet`、`django_tables2.Table`、`django_test_migrations.MigratorTestCase` 等通用非目标生态基类尚未纳入标准非目标集合。
4. **前端将“本次变更未涉及对象（`context_not_established`）”与“真实静态分析边界”混排在 `Unanalyzed` 与黄色告警条中**，容易让初次评审误解为静态解析脆弱。

本任务目标如下：
1. 修复上述后端单规则守卫 Bug，收紧非 Python 静态资源路径归类，并在零仓名硬编码前提下温和压降 `missing_framework_context` 噪音，同时确保 36 规则 118 条黄金基准零漂移；
2. 保持底层 API 三态枚举（`Hit / NotFound / Unanalyzed`）与 `prisk.*.v2` 报告契约零破坏，在前端实现 `Unanalyzed` 的双层精准可视化（「本次变更未涉及对象」与「静态分析边界」）及中性准确的三态文案与子筛选；
3. 同步刷新内置 36 条 DRF 样本包（`backend/data/samples/drf-samples.jsonl.gz`）并通过全量自动化与浏览器回归验证。

## 2. 范围与边界

### 纳入范围

- 后端规则基础工具与检测器：`backend/prisk/domain/rules/base.py`、`code.py`、`data.py`、`django_migration_rules.py`、`auth.py`、`api.py`、`drf_api_rules.py`、`drf_auth_rules.py`；
- 后端路径分类、标准非目标生态基类与样本构建容错：`backend/prisk/domain/diff/path_classifier.py`、`backend/prisk/domain/ast/framework_bases.py`、`backend/prisk/evaluation/runner.py` 及规范文档 `docs/rules/known-framework-bases.md`；
- 内置多仓 DRF 样本包：`backend/data/samples/drf-samples.jsonl.gz`（36 条三仓样本全量重建）；
- 前端三态与覆盖边界呈现：`frontend/src/lib/formatters.ts`、`frontend/src/lib/workbench-insights.ts`、`frontend/src/components/shared/Badges.tsx`、`frontend/src/components/shared/TermHint.tsx`、`frontend/src/components/overview/OverviewTab.tsx`、`frontend/src/components/rules/RulesTab.tsx`、`frontend/src/components/layout/ReviewSidebar.tsx`、`frontend/src/components/intro/IntroPage.tsx`；
- 配套后端与前端单元测试（新增 7 项后端回归断言，更新前端洞察单测与样本服务单测）。

### 不做事项（技术边界）

- 不修改 36 条规则的核心命中判定、指数饱和评分公式、Gatekeeper 红线条件、4 套预设权重与 OpenAPI 契约 Schema；
- 不在 `framework_bases.py` 中硬编码任何特定业务仓库（NetBox / DefectDojo / InvenTree）私有基类；
- 不改变 `.toml` 及自定义无后缀路径（如 `scripts/deploy`）在 `classify_collaboration_path` 中的 `unknown` 语义；
- 不在本任务中开展全链路跨屏宽/键盘/历史回退系统级浏览器回归（留待 `Task 054`）。

## 3. 技术方案与契约设计

### 核心方案

- **单规则守卫收紧**：
  - `base.py` 新增 `callee_last_segment()`（基于 `parse_expr` + `expr_last_segment` 提取调用末段，不再被接收者内部括号截断）与 `is_test_file()`；
  - `code.py` `_collect_mutable_default()` 优先检查 `isinstance(param_defaults, list)`，仅在遗留快照缺失 `parameter_defaults` 且 `source_segment_truncated` 时上报 `unsupported_structure_details`；
  - `data.py` `_collect_destructive()` 使用 `callee_last_segment()`，且仅在迁移文件路径内对不可读调用上报 `unsupported_structure_details`。
- **路径分类与框架上下文降噪**：
  - `path_classifier.py` 将常见非 Python 静态/模板/数据/国际化/样式/运维资源后缀与标准文档/元数据目录及文件名归类为 `non_production`（保留 `pyproject.toml` 与无后缀自定义路径如 `scripts/deploy` 为 `unknown`）；
  - `auth.py` `_csrf_closed_form()` 排除 Python 内置/标准库与 Django/DRF 已知非 CSRF 裸装饰器，保留未知自定义裸装饰器（如 `@custom_exempt`）为 `missing_framework_context`；
  - DRF/Django 业务框架规则（ViewSet / Serializer / Model / CSRF / QuerySet）对 `is_test_file()` 早退，不因测试文件产生业务框架盲区；
  - `framework_bases.py` 补充通用 Django 生态非目标包基类（`django_filters`、`django_tables2`、`import_export`、`django_test_migrations`、`drf_yasg`/`drf_spectacular`）；
  - `runner.py` `_resolve_local_pr_commits()` 增加容错：当上游仓库历史改写导致 `merge_commit_sha` 不可达时自动回退至本地已拉取的 `base_sha`/`head_sha`。
- **前端三态双层呈现**：
  - `formatters.ts` 与 `workbench-insights.ts` 统一原因文案，新增 `classifyUnanalyzedOutcome()` 将 `Unanalyzed` 拆分为 `not_applicable`（仅含 `context_not_established`）与 `boundary`（真实静态框架/结构/路径/解析边界），并为各类边界补充中性一句话解释；
  - `OverviewTab`、`RulesTab`、`ReviewSidebar`、`Badges`、`TermHint` 与 `IntroPage` 同步实现双层计数、温和配色、子筛选（`Unanalyzed:boundary` / `Unanalyzed:not_applicable`）与精准三态释义，并移除「分析覆盖与未覆盖范围」卡片的 `overflow-hidden` 以避免 `TermHint` 气泡左边缘被裁剪。

### 契约与兼容性

- 后端 HTTP API、OpenAPI Schema、`prisk.*.v2` 报告结构与 36 规则 118 条黄金基准保持零漂移；
- 4 类典型演示案例（`#4188`、`#2890`、`#3757`、`#5992`）统计分、复核等级与红线状态保持 100% 一致；
- 全量 36 条样本中，因非 Python 资源文件不再致盲 `workflow.test_collaboration_gap`，5 条无测试 PR（InvenTree `#1292`/`#3143`/`#6149`、NetBox `#6062`/`#19815`）正常恢复 `workflow.test_collaboration_gap` 命中（`+1` 权重），其中 NetBox `#19815` 分数由 `28 (low)` 升至 `34 (medium)`，36 PR 分级分布由 `high 9 / medium 12 / low 15` 更新为 `high 9 / medium 13 / low 14`。

## 4. 交付物与改动清单

### 改动文件

- **后端引擎、规则与样本管线**：
  - [`backend/prisk/domain/rules/base.py`](../../backend/prisk/domain/rules/base.py)：新增 `is_test_file()` 与基于 AST 的 `callee_last_segment()`；
  - [`backend/prisk/domain/rules/code.py`](../../backend/prisk/domain/rules/code.py)：修复 `_collect_mutable_default()` 在已提取 `parameter_defaults` 时因长函数体截断误报 `unsupported_structure_details`；
  - [`backend/prisk/domain/rules/data.py`](../../backend/prisk/domain/rules/data.py)、[`backend/prisk/domain/rules/django_migration_rules.py`](../../backend/prisk/domain/rules/django_migration_rules.py)：接入 `callee_last_segment()`，限制非迁移文件动态调用不泄漏破坏性迁移缺口，并对 `test` 角色文件跳过模型业务规则；
  - [`backend/prisk/domain/rules/auth.py`](../../backend/prisk/domain/rules/auth.py)、[`backend/prisk/domain/rules/api.py`](../../backend/prisk/domain/rules/api.py)、[`backend/prisk/domain/rules/drf_api_rules.py`](../../backend/prisk/domain/rules/drf_api_rules.py)、[`backend/prisk/domain/rules/drf_auth_rules.py`](../../backend/prisk/domain/rules/drf_auth_rules.py)：排除 Python/Django 标准非 CSRF 裸装饰器，并对 `test` 角色文件跳过 DRF 业务规则；
  - [`backend/prisk/domain/diff/path_classifier.py`](../../backend/prisk/domain/diff/path_classifier.py)：将常见非 Python 模板/样式/数据/国际化/运维资源归类为 `non_production`；
  - [`backend/prisk/domain/ast/framework_bases.py`](../../backend/prisk/domain/ast/framework_bases.py)：补充 `django_filters`、`django_tables2`、`import_export`、`django_test_migrations`、`drf_yasg`/`drf_spectacular` 等通用 Django 生态非目标基类；
  - [`backend/prisk/evaluation/runner.py`](../../backend/prisk/evaluation/runner.py)：`_resolve_local_pr_commits()` 支持在 `merge_commit_sha` 不可达时自动回退至 `base_sha`/`head_sha`；
  - [`backend/data/samples/drf-samples.jsonl.gz`](../../backend/data/samples/drf-samples.jsonl.gz)：基于 3 个开源裸仓全量重建 36 条多仓 DRF 样本（`36 / 36 ok`）。
- **前端覆盖边界双层呈现与三态精准说明**：
  - [`frontend/src/lib/formatters.ts`](../../frontend/src/lib/formatters.ts)、[`frontend/src/lib/workbench-insights.ts`](../../frontend/src/lib/workbench-insights.ts)：精炼中性原因文案与释义，新增 `classifyUnanalyzedOutcome()` 与 `CoverageSummary` 双层统计字段；
  - [`frontend/src/components/overview/OverviewTab.tsx`](../../frontend/src/components/overview/OverviewTab.tsx)、[`frontend/src/components/rules/RulesTab.tsx`](../../frontend/src/components/rules/RulesTab.tsx)、[`frontend/src/components/layout/ReviewSidebar.tsx`](../../frontend/src/components/layout/ReviewSidebar.tsx)、[`frontend/src/components/shared/Badges.tsx`](../../frontend/src/components/shared/Badges.tsx)、[`frontend/src/components/shared/TermHint.tsx`](../../frontend/src/components/shared/TermHint.tsx)、[`frontend/src/components/intro/IntroPage.tsx`](../../frontend/src/components/intro/IntroPage.tsx)：落地 `Unanalyzed` 双层拆解胶囊、温和配色、子筛选（`Unanalyzed:boundary` / `Unanalyzed:not_applicable`）、精准三态图例与气泡防裁剪修复；
  - [`frontend/src/components/code-review/CodeReviewTab.tsx`](../../frontend/src/components/code-review/CodeReviewTab.tsx)、[`frontend/src/components/code-review/FileTreePanel.tsx`](../../frontend/src/components/code-review/FileTreePanel.tsx)、[`frontend/src/components/code-review/DiffFileCard.tsx`](../../frontend/src/components/code-review/DiffFileCard.tsx)、[`frontend/src/hooks/useEvidenceNavigation.ts`](../../frontend/src/hooks/useEvidenceNavigation.ts)：将代码审查 Diff 区域升级为视口自适应独立滚动容器，顶部工具栏与文件头局部吸顶，证据跳转与文件树点击仅滚动代码区内部而不拉动整页。
- **测试与文档**：
  - [`backend/tests/domain/rules/test_routing_and_code_rules.py`](../../backend/tests/domain/rules/test_routing_and_code_rules.py)、[`backend/tests/domain/rules/test_workflow_rule.py`](../../backend/tests/domain/rules/test_workflow_rule.py)、[`backend/tests/domain/rules/test_framework_rules_core.py`](../../backend/tests/domain/rules/test_framework_rules_core.py)、[`backend/tests/domain/test_base_resolver.py`](../../backend/tests/domain/test_base_resolver.py)、[`backend/tests/services/test_sample_service.py`](../../backend/tests/services/test_sample_service.py)；
  - [`frontend/tests/workbench-insights.test.mjs`](../../frontend/tests/workbench-insights.test.mjs)；
  - [`docs/rules/known-framework-bases.md`](../rules/known-framework-bases.md)、[`docs/tasks/053-coverage-boundary-refinement.md`](053-coverage-boundary-refinement.md)、[`docs/tasks/README.md`](README.md)。

## 5. 验证与验收

### 覆盖边界收敛实测数据（36 条内置 DRF 样本）

| 指标 | 改造前 (`v2.0`) | 改造后 (`Task 053`) | 变化 |
| :--- | :---: | :---: | :---: |
| 全量 36 PR `summary.unanalyzed` 总项数 | `565` | `175` | **−69.0%** |
| 其中 `path_classification_unavailable` | `186` | `0` | **−100.0%** |
| 其中 `unsupported_structure_details` | `142` | `15` | **−89.4%** |
| 其中 `missing_framework_context` | `237` | `160` | **−32.5%** |
| 真实静态边界规则×PR (`Unanalyzed:boundary`) | `212` | `129` | **−39.2%** |
| PR `#4188`（DefectDojo，`71/100` 优先复核）缺口项 | `59` | `3` | **−94.9%**（仅余 `RunPython` 与旧式 `url()`） |
| PR `#5992`（NetBox，`0/100` 常规）缺口项 | `13` | `5` | **−61.5%**（`test_api.py` 清零，仅余 5 个 `forms.py`） |
| PR `#3757`（DefectDojo，`44/100` 建议复核）缺口项 | `16` | `4` | **−75.0%** |
| PR `#2890`（InvenTree，`34/100` 红线抬升）缺口项 | `7` | `3` | **−57.1%** |

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`268 / 268 OK`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118` 用例 `100%` 通过） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | 通过（`17 / 17 OK`） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白与格式检查 | `git diff --check` | 通过 |

### 浏览器复核

- `1280×720` 核查 **DefectDojo `#4188`**：`71 / 100` 优先复核与红线保持不变；右侧「分析覆盖与未覆盖范围」显示 `5 命中 / 16 未发现 / 15 无法分析`，下方清晰拆解为「本次未涉及 14 条」（中性灰）与「静态分析边界 1 条」（浅琥珀），边界明细仅 3 处（`0100`/`0101` 迁移与 `dojo/endpoint/urls.py`）；点击「静态分析边界 1 条」自动预筛 `Unanalyzed:boundary`（仅显示 `api.django_url_pattern_changed`），切换 `Unanalyzed:not_applicable` 显示 14 条中性灰「无法分析 · 未涉及」规则；侧边栏分布条同步区分 `静态边界 1` 与 `未涉及 14`。
- `1280×720` 核查 **NetBox `#5992`**：`0 / 100` 常规；首屏结论明确拆解 `12 NotFound`、`18` 本次未涉及与 `6` 静态分析边界；次按钮「查看静态分析边界 (6)」直达预筛视图，展开边界明细仅含 5 个 `netbox/*/forms.py` 文件（零 `test_api.py` 噪音）；针对初测发现的卡片 `overflow-hidden` 裁剪 `TermHint` 气泡左边缘问题已移除裁剪并复建通过。
- `1280×720` 核查 **DefectDojo `#3757`**（`44 / 100` 建议复核、4 处边界）与 **InvenTree `#2890`**（`34 / 100` 红线抬升、3 处边界）均准确无漂移。
- `390×844` 窄屏核查 `#5992`：页面零横向溢出、双层胶囊与按钮布局清晰无遮挡、全程零控制台错误与零网络请求失败。

## 6. 已知限制与残余风险

- **第三方或超预算表单基类边界**：NetBox `#5992` 剩余 5 个 `forms.py` 文件中涉及项目多层深度混入/表单基类（如 `BootstrapMixin`、`BulkEditForm`）触及跨文件文件预算或外部依赖边界，按三态诚实原则继续保留为 `missing_framework_context`（可通过可选 `.prisk.toml` 映射进一步收敛）。
- **自定义无后缀脚本路径**：如 `scripts/deploy`、`pyproject.toml` 仍按既有契约保留为 `unknown` / `path_classification_unavailable`，以确保与既有黄金基准和单元测试兼容。
- **跨模块键盘焦点与历史回退回归**：全链路多分辨率/键盘导航/服务异常态系统级验收留待 `Task 054` 统一覆盖。
