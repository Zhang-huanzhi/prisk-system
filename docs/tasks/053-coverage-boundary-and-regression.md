---
task_id: "053"
target_version: "v2.1.0"
title: "静态覆盖边界口径收紧、三态说明精准化与跨模块可用性回归"
status: "Accepted"
branch: "feat/053-coverage-boundary-and-regression"
date: "2026-12-22"
---

# 053：静态覆盖边界口径收紧、三态说明精准化与跨模块可用性回归

## 1. 背景与目标

按修订后的 [v2.1 蓝图](v2.1-blueprint.md)，本任务合并推进“静态覆盖边界口径收紧与三态说明精准化”以及“跨模块演示与可用性回归”。对内置 36 条多仓 DRF 样本的全量审计暴露两类问题：

1. **后端单规则保守守卫过宽**（36 PR 全集原 `summary.unanalyzed` 共 **565 项**）：
   - `code.mutable_default_argument` 忽略解析器已提前记录的 `parameter_defaults_recorded` / `parameter_defaults`，将长函数因源码切片截断一律标为 `unsupported_structure_details`（占 36 PR 全集该类节点的 156/201，仅 `#4188` 即达 40 处）；
   - `base.py` `last_segment()` 简单按 `(` 切分，将含括号字符串字面量的 `.format()` 调用（如 `'"... (id={})".format'`）截断为 `None`，导致 `data.django_destructive_migration` 在非迁移文件输出虚假缺口；
   - `data.django_non_null_constraint_tightened` 的模型字段循环未排除迁移文件，误把截断的 `Migration.operations` 记为 `unsupported_structure_details`；
   - `python_parser.py` `_routing_call_facts()` 未排除 `admin.site.register(...)` 等非路由注册调用，导致 `api.django_url_pattern_changed` 在 `admin.py` 产生虚假缺口；
   - `auth.django_csrf_exempt_added` 将 `@property`、`@classmethod`、`@staticmethod`、`@register.filter` 等标准 Python/Django 裸装饰器一律归为未知别名（`missing_framework_context`）；
   - `NON_TARGET_STANDARD_BASES` 未纳入 `django_filters`（`FilterSet`）与 `django_tables2`（`Table`）标准非目标生态包；
   - `classify_collaboration_path` 将 `templates/`、`fixtures/`、`.html`/`.css`/`.po`/`.txt` 等 Django 非生产资源归为 `unknown`，导致 26/36 条 PR 的 `workflow.test_collaboration_gap` 整体退避为 `Unanalyzed`。
2. **前端未对 `Unanalyzed` 细分“未涉及目标对象”与“真实静态边界”**，且需补齐跨模块演示（`Intro → KB → Scoring → Workbench → CodeReview`）、多屏宽（`1280×720` / `390×844`）、键盘焦点、历史回退、显式刷新、草稿保留与异常/无行号回退的系统级回归验证。

本任务目标如下：
1. 收紧后端上述 7 处单规则保守守卫与非目标分类口径，同步刷新内置 36 条多仓 DRF 体验样本并保持 36 规则黄金基准 100% 零漂移；
2. 优化前端覆盖边界分层呈现与中性准确文案，清晰区分“本次 PR 未涉及对应对象”与“真实静态分析边界”；
3. 加固跨模块证据跳转（含折叠文件自动展开与无可定位行回退提示）及抽屉/弹窗键盘无障碍（`Escape` 关闭），完成全链路自动化测试与真实浏览器回归验收并记录典型演示路线。

## 2. 范围与边界

### 纳入范围

- 修订 [v2.1 蓝图](v2.1-blueprint.md)（合并原 053/054 为 053，原 055 顺延为 054）并更新 [活动任务表](README.md)；
- 后端检测器与解析口径收紧：`base.py`、`code.py`、`data.py`、`python_parser.py`、`auth.py`、`framework_bases.py`、`path_classifier.py`、`report_export.py` 及 `docs/rules/known-framework-bases.md`；
- 基于 3 个开源裸仓全量重建 `backend/data/samples/drf-samples.jsonl.gz`（36/36 ok，完整保留跨文件零配置基类解析）；
- 前端覆盖边界分层、跳转加固与无障碍修复：`formatters.ts`、`workbench-insights.ts`、`OverviewTab.tsx`、`RulesTab.tsx`、`TermHint.tsx`、`ReviewSidebar.tsx`、`useEvidenceNavigation.ts`、`useWorkbench.ts`、`CodeReviewTab.tsx`、`Workbench.tsx`、`SampleDrawer.tsx`、`ProjectSwitchModal.tsx`；
- 后端与前端单元测试补齐及真实浏览器全链路回归验收。

### 不做事项（技术边界）

- 不改变 `Hit / NotFound / Unanalyzed` 三态协议语义、`exp_saturation_v1` 评分公式（`k=12`）、3 条 Gatekeeper 红线规则及 OpenAPI v1 既有响应结构；
- 不硬编码任何特定业务仓库（如 NetBox / DefectDojo / InvenTree）私有基类名，不凭类名后缀猜测框架身份；
- 不修改已冻结的 `docs/versions/` 与 `docs/evaluation/formal-v2.0/` 历史实证资产。

## 3. 技术方案与契约设计

### 核心方案

- **后端单规则保守守卫收敛**：
  - `base.py` `last_segment()`：含 `(` 时优先用 `ast.parse(..., mode="eval")` 提取 `ast.Attribute.attr` / `ast.Name.id` / `ast.Call.func`，避免含括号字符串字面量的 `.format()` 被错误截断；
  - `code.py` `_collect_mutable_default()`：优先消费解析器写入的 `details["parameter_defaults"]`，仅在缺少该列表且 `source_segment_truncated=True` 时退避为 `unsupported_structure_details`；
  - `data.py` `_collect_non_null()`：为模型字段循环补充 `if not in_migrations:` 守卫，排除迁移文件中的 `Migration.operations` 列表；
  - `python_parser.py` `_routing_call_facts()`：排除 Django Admin（`admin.register`、`admin.site.register`、`*_admin.register`）与标准库（`atexit`、`codecs`、`mimetypes`、`shutil`）的非路由 `.register(...)` 调用；
  - `auth.py` `_csrf_closed_form()`：新增标准 Python/Django 非豁免裸装饰器闭集（`@property` / `@classmethod` / `@staticmethod` / `@cached_property` / `@register.filter` / `@login_required` / `@transaction.atomic` 等）及属性访问器（`.setter`/`.deleter`/`.getter`），未知自定义别名（如 `@custom_exempt`）仍诚实记 `missing_framework_context`；
  - `framework_bases.py`：在模块限定前缀 `NON_TARGET_STANDARD_MODULE_PREFIXES` 与 `NON_TARGET_STANDARD_BASES` 中补充 `django_filters`（`FilterSet` 等）与 `django_tables2`（`Table` 等）；
  - `path_classifier.py`：将 `templates`、`fixtures`、`locale`、`locales`、`.github`、`media`、`assets` 及常见非生产静态/模板/翻译后缀（`.html`、`.css`、`.scss`、`.po`、`.txt`、`.map` 等）归类为 `non_production`，同时保留 `pyproject.toml` 与无后缀脚本（如 `scripts/deploy`）返回 `unknown`。
- **前端覆盖边界分层与中性表达**：
  - 在 `formatters.ts` 与 `workbench-insights.ts` 将 `Unanalyzed` 明确拆分为「本次未涉及目标对象（`context_not_established`）」与「静态分析边界（`missing_framework_context`、`unsupported_structure_details`、`path_classification_unavailable`、解析降级）」，在 `OverviewTab`、`RulesTab`、`ReviewSidebar` 与 `TermHint` 中分层展示并提供 `Unanalyzed:boundary` / `Unanalyzed:not_involved` 一键细分筛选；
  - 同步对齐 `report_export.py` Markdown 导出的原因文案与按文件去重对象摘要。
- **跨模块证据跳转与键盘无障碍加固**：
  - `useEvidenceNavigation.ts` 与 `CodeReviewTab.tsx` 增加 `locateNonce`、双帧定位重试与目标文件自动展开/清筛选逻辑，并对文件级或截断行证据给出明确中性提示；
  - 为 `SampleDrawer.tsx` 与 `ProjectSwitchModal.tsx` 补齐 `Escape` 键关闭监听，与原生 `<dialog>` 实现的 `RuleDetailDrawer.tsx` 保持一致。

### 36 条内置样本收敛对比（刷新前后）

| 维度 / 典型案例 | 刷新前 | 刷新后 | 变化说明 |
| :--- | :---: | :---: | :--- |
| **36 PR 全集 `summary.unanalyzed`** | `565` 项 | **`218` 项** | **−61.4%** |
| ↳ `unsupported_structure_details` | `142` 项 | **`9` 项** | **−93.7%**（长函数截断与字符串 `.format` / `admin.register` / `Migration.operations` 全面消除） |
| ↳ `path_classification_unavailable` | `186` 项 | **`10` 项** | **−94.6%**（Django 模板/夹具/CI 资源归入 `non_production`，保留真实未知配置/脚本） |
| ↳ `missing_framework_context` | `237` 项 | **`199` 项** | **−16.0%**（`@property`/`@classmethod` 与 `django_filters.FilterSet` 消除误报） |
| **`#4188`（DefectDojo，71 分 高危红线）** | `59` 项缺口 / `19` Unanalyzed | **`7` 项边界 / `15` Unanalyzed**（`13` 未涉及 + `2` 静态边界） | 得分 `71` 与 38 线索不变；缺口 **−88.1%**，路径缺口清零 |
| **`#2890`（InvenTree，34 分 红线抬升）** | `7` 项缺口 / 1 未解析基类 | **`3` 项边界 / 0 未解析基类** | 得分 `34` 与红线抬升不变；`BomFilter` 归为非目标生态基类 |
| **`#3757`（DefectDojo，44 分 建议复核）** | `16` 项缺口 / 1 未解析基类 | **`4` 项边界 / 0 未解析基类** | 得分 `44` 与 4 线索不变；缺口 **−75.0%** |
| **`#5992`（NetBox，0 分 常规对照）** | `13` 项缺口 / `24` Unanalyzed | **`13` 项框架边界 / `24` Unanalyzed**（**`18` 未涉及 + `6` 静态边界**） | 得分 `0` 与 `140` 个自动追踪类完整保留；前端分层呈现清晰中性 |

### 契约与兼容性

- OpenAPI 契约（`docs/schemas/openapi-v1.json`）、`prisk.*.v2` 报告结构、4 套预设权重及既有 URL 参数完全向后兼容；
- 36 规则闭集黄金基准（118 用例）100% 零漂移。

## 4. 交付物与改动清单

### 改动文件

- **后端保守守卫收紧与导出同步**：
  - [`backend/prisk/domain/rules/base.py`](../../backend/prisk/domain/rules/base.py)：`last_segment()` AST 优先末段解析；
  - [`backend/prisk/domain/rules/code.py`](../../backend/prisk/domain/rules/code.py)：`_collect_mutable_default()` 优先消费 `parameter_defaults`；
  - [`backend/prisk/domain/rules/data.py`](../../backend/prisk/domain/rules/data.py)：`_collect_non_null()` 为模型字段循环补充 `if not in_migrations:` 守卫；
  - [`backend/prisk/domain/ast/python_parser.py`](../../backend/prisk/domain/ast/python_parser.py)：`_routing_call_facts()` 排除 `admin.site.register` 等非路由注册调用；
  - [`backend/prisk/domain/rules/auth.py`](../../backend/prisk/domain/rules/auth.py)：`_csrf_closed_form()` 识别标准 Python/Django 非豁免裸装饰器与属性访问器；
  - [`backend/prisk/domain/ast/framework_bases.py`](../../backend/prisk/domain/ast/framework_bases.py)：补充模块限定 `django_filters` / `django_tables2` 非目标生态基类；
  - [`backend/prisk/domain/diff/path_classifier.py`](../../backend/prisk/domain/diff/path_classifier.py)：扩展非生产 Django 资源目录与静态/模板/翻译后缀；
  - [`backend/prisk/domain/scoring/report_export.py`](../../backend/prisk/domain/scoring/report_export.py)：同步中性原因文案与按文件去重终态说明。
- **内置体验样本刷新**：
  - [`backend/data/samples/drf-samples.jsonl.gz`](../../backend/data/samples/drf-samples.jsonl.gz)：36/36 条三仓 DRF 样本全量重建刷新。
- **前端覆盖边界分层、跨模块跳转加固与无障碍修复**：
  - [`frontend/src/lib/formatters.ts`](../../frontend/src/lib/formatters.ts)、[`frontend/src/lib/workbench-insights.ts`](../../frontend/src/lib/workbench-insights.ts)：新增 `UnanalyzedCategory`、`classifyUnanalyzedReason()`、`isNotInvolvedOutcome()`、`notInvolvedRuleCount` / `boundaryRuleCount` 分层汇总与中性准确原因文案；
  - [`frontend/src/components/overview/OverviewTab.tsx`](../../frontend/src/components/overview/OverviewTab.tsx)、[`frontend/src/components/rules/RulesTab.tsx`](../../frontend/src/components/rules/RulesTab.tsx)、[`frontend/src/components/layout/ReviewSidebar.tsx`](../../frontend/src/components/layout/ReviewSidebar.tsx)、[`frontend/src/components/shared/TermHint.tsx`](../../frontend/src/components/shared/TermHint.tsx)：覆盖边界双层拆分呈现、细分筛选（`Unanalyzed:boundary` / `Unanalyzed:not_involved`）与精准三态释义；
  - [`frontend/src/hooks/useEvidenceNavigation.ts`](../../frontend/src/hooks/useEvidenceNavigation.ts)、[`frontend/src/hooks/useWorkbench.ts`](../../frontend/src/hooks/useWorkbench.ts)、[`frontend/src/components/code-review/CodeReviewTab.tsx`](../../frontend/src/components/code-review/CodeReviewTab.tsx)、[`frontend/src/components/Workbench.tsx`](../../frontend/src/components/Workbench.tsx)：双帧定位重试、折叠文件自动展开、筛选自动恢复及文件级/截断行回退提示；
  - [`frontend/src/components/source/SampleDrawer.tsx`](../../frontend/src/components/source/SampleDrawer.tsx)、[`frontend/src/components/source/ProjectSwitchModal.tsx`](../../frontend/src/components/source/ProjectSwitchModal.tsx)：补齐 `Escape` 键关闭支持。
- **测试与文档**：
  - 后端单测：[`backend/tests/domain/rules/test_routing_and_code_rules.py`](../../backend/tests/domain/rules/test_routing_and_code_rules.py)、[`backend/tests/domain/rules/test_framework_rules_core.py`](../../backend/tests/domain/rules/test_framework_rules_core.py)、[`backend/tests/domain/test_base_resolver.py`](../../backend/tests/domain/test_base_resolver.py)、[`backend/tests/domain/rules/test_workflow_rule.py`](../../backend/tests/domain/rules/test_workflow_rule.py)（新增 6 组单元测试，总计 267 项）；
  - 前端单测：[`frontend/tests/workbench-insights.test.mjs`](../../frontend/tests/workbench-insights.test.mjs)（新增未涉及 vs 静态边界分层测试，总计 18 项）；
  - 文档：[`docs/rules/known-framework-bases.md`](../rules/known-framework-bases.md)、[`docs/tasks/v2.1-blueprint.md`](v2.1-blueprint.md)、[`docs/tasks/README.md`](README.md)、[`docs/tasks/053-coverage-boundary-and-regression.md`](053-coverage-boundary-and-regression.md)。

## 5. 验证与验收

### 典型案例验收路线（答辩演示参考）

1. **系统介绍 → 规则知识库 → 评分模型 → 工作台闭环**：从 `/?view=intro` 进入，查看真实预览片段；依次浏览 `规则知识库`（检索 `data.django_destructive_migration` 查看完整卡片与正反示例）→ `评分模型与策略`（查看指数饱和曲线 $k=12$、去重权重代入与 4 套预设对照）→ `代码审查工作台`。
2. **大 PR 与破坏性迁移路线（DefectDojo `#4188`）**：`71 / 100` 优先复核（高分且命中红线），覆盖卡片仅显示 `7` 项真实静态边界（`13` 未涉及目标对象 / `2` 静态边界）；一键「定位首条高危证据」直达 `dojo/db_migrations/0100_endpoint_userinfo_creation.py` L52，即使先前折叠全部文件也能自动展开定位。
3. **低分红线一票抬升对照（InvenTree `#2890`）**：`34 / 100` 低于 `65` 分阈值，但因命中破坏性迁移红线直接抬升为「优先复核」（统计分保持不变），未解析基类归零。
4. **鉴权与接口双域降级（DefectDojo `#3757`）**：`44 / 100` 建议复核，呈现权限装饰器移除与公有参数删除，未解析基类归零。
5. **常规 0 命中与覆盖边界对照（NetBox `#5992`）**：`0 / 100` 常规，`140` 个自动追踪基类完整保留；`24` 条 `Unanalyzed` 清晰拆分为 `18` 条「未涉及目标对象」与 `6` 条「静态分析边界」，点击任一子项即可带预设筛选直达「规则评估结果」。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`267 / 267 OK`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118` 用例 `100%` 零漂移） |
| 36 条样本重建 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli build-samples ...` | 通过（`36 / 36 ok`, `0 error`） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | 通过（`18 / 18 OK`） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白与格式检查 | `git diff --check` | 通过 |

### 浏览器全链路回归验收（`http://127.0.0.1:3000` + `127.0.0.1:8765`）

- **覆盖边界精准度（`1280×720`）**：
  - `#4188` 概览显示 `71 / 100`、`Hit 5 / NotFound 16 / Unanalyzed 15`（`未涉及目标对象 13` · `静态分析边界 2`）及 `7 项 · 涉及 5 文件` 边界明细；点击 `静态分析边界 2` 预筛至 `Unanalyzed:boundary`（精确 2 行）并验证顶部可折叠分组清单。
  - `#5992` 概览显示 `0 / 100`、`NotFound 12 / Unanalyzed 24`（`未涉及目标对象 18` · `静态分析边界 6`）及中性准确文案；点击 `未涉及目标对象 18` 预筛至 `Unanalyzed:not_involved`（精确 18 行，中性灰备注）。
- **跨模块联动、草稿保留与折叠文件跳转（`1280×720`）**：
  - 核验 `#2890`（`34/100` 红线抬升）与 `#3757`（`44/100` 建议复核）；
  - 在 `#4188` 策略页修改规则开关但不点应用，先后切入 `规则知识库`（查阅 `data.django_destructive_migration` 卡片与当前报告命中位置）与 `评分模型与策略`（核验饱和曲线与 4 预设对照），再通过「继续审查」返回策略页，确认未保存草稿与脏状态提示完整保留；
  - 在 `#4188` 代码页执行「全部折叠」后返回概览再次点击「定位首条高危证据」，确认折叠文件自动展开并定位至 `0100_endpoint_userinfo_creation.py` L52；另在 `#1292` / `#3143` 验证 `workflow.test_collaboration_gap` 证据跳转无报错。
- **历史前进/后退与显式硬刷新（`1280×720`）**：
  - 沿 `intro → kb → kb&rule=... → scoring → workbench` 导航后执行 2 次 `Back` 与 1 次 `Forward`，URL 与视图标题全程同步；对 `/?view=kb&rule=data.django_destructive_migration` 与 `/?view=workbench&pr=5992&tab=overview` 执行硬刷新均完整恢复。
- **键盘无障碍、异常场景与窄屏响应（`1280×720` & `390×844`）**：
  - 实测发现并即时修复 `SampleDrawer` 与 `ProjectSwitchModal` 缺少 `Escape` 关闭监听的缺陷，重建复测确认 `TermHint`、`SampleDrawer`、`ProjectSwitchModal`、`RuleDetailDrawer` 均可按 `Escape` 关闭，`Tab` 顺序遍历顶栏 4 项导航无障碍；
  - 实测无报告空态（`/?view=workbench`）、无效 PR 链接（`/?view=workbench&pr=999999`，提示「链接中的样本不可用，请重新选择案例。」）及停止后端后的服务不可用降级态（`role="alert"` 展示「规则目录、评分策略、案例列表暂时不可用，请检查本地服务。」与「刷新页面」按钮，零页面崩溃）；
  - `390×844` 窄屏逐页核验 `intro`、`kb`、`scoring`、`workbench#4188`、`workbench#5992`，全部 `0px` 页面级横向溢出、零控制台错误。

## 6. 已知限制与残余风险

- 36 条样本中剩余 `218` 项静态分析边界以真实跨包/预算受限基类（如 NetBox `#5992` 的 `APIViewTestCase` / `BulkEditForm`、DefectDojo `#4188` 的 `MigratorTestCase` / `RunPython` / 旧版 `url()`）和复杂动态语法（如 `getattr(...)()`）为主，按三态诚实性原则保留为 `Unanalyzed`，不引入类名后缀猜测或第三方包源码扫描；
- `docs/evaluation/formal-v2.0/` 中已冻结的 v2.0 240 PR 实证历史报告保持原状不回写，本次样本包刷新仅更新随仓交互体验资产 `backend/data/samples/drf-samples.jsonl.gz`；
- 最终展示截图整理、文档同步（README / 架构 / 运行手册）与 `v2.1.0` 里程碑冻结归档将在收尾任务 `Task 054` 中统一完成。
