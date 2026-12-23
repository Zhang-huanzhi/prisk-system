---
task_id: "052"
target_version: "v2.1.0"
title: "工作台视觉降噪、精确用词与典型案例导览"
status: "Accepted"
branch: "feat/052-workbench-clarity-and-cases"
date: "2026-12-20"
---

# 052：工作台视觉降噪、精确用词与典型案例导览

## 1. 背景与目标

按 [v2.1 蓝图](v2.1-blueprint.md)，`Task 049`–`051` 已完成统一品牌导航、系统介绍页、独立规则知识库与独立评分模型页，但「代码审查工作台」自身仍存在信息密度过高与术语表达不统一的问题：

1. **分数、等级与红线提示多处重复**：同一份审查报告在左侧边栏、PR 标题栏、概览顶部卡片、独立红线横幅与紧凑算分明细中最多重复展示 4 次，挤压首屏空间；
2. **首屏缺乏直接行动指引与按文件聚合展示**：打开大 PR（如 `#4188`）后，首屏未直接突出复核结论、理由与“定位首条高危证据”的一键动作，概览页的命中规则列表也不支持按文件原地展开查看证据分布；常规 0 命中变更的未覆盖范围（`Unanalyzed`）说明不够直观；
3. **底层工程诊断平铺在审查主线中**：零配置 DRF 基类解析卡片默认全展开占据主视区，缓存重跑层级（`Tier 0/1/2`）与配置快照指纹（`#config_digest`）散落在标题栏与侧边栏中；
4. **局部用词残留旧称与缺少就地释义**：概览与侧边栏仍残留「规则三态」旧称，且 `Hit` / `NotFound` / `Unanalyzed`、`Gatekeeper`、`k=12`、`Tier 0/1/2` 在工作台内缺少简明就地释义；
5. **缺少典型演示案例导览**：工作台空态入口与样本抽屉仅按默认顺序平铺 36 条 PR，缺少覆盖高危迁移、低分红线抬升、鉴权降级与常规对照的快捷导览。

本任务目标如下：
1. 重整工作台信息层级，消除侧边栏、标题栏、概览页与算分卡之间的重复分数/等级/红线提示，使首屏直出“结论、理由与下一步操作”；
2. 支持概览页按规则与文件聚合展开证据，并突出常规变更的未覆盖范围说明与直达筛选入口；
3. 将基类解析诊断、缓存重跑层级与配置快照指纹统一收敛到默认折叠的「分析技术诊断」区域，按需展开；
4. 统一工作台术语为「规则评估结果」并补齐关键概念的就地释义；
5. 在工作台空态页与样本抽屉增加 4 类跨仓典型演示案例导览。

## 2. 范围与边界

### 纳入范围

- 新增纯函数模块 `frontend/src/lib/workbench-insights.ts` 及 Node 单元测试 `frontend/tests/workbench-insights.test.mjs`，提供首屏结论与下一步动作构建、按文件证据优先级提取、未覆盖范围汇总及 4 类典型演示案例动态匹配；
- 新增共享概念释义组件 `frontend/src/components/shared/TermHint.tsx` 与默认折叠的工程诊断组件 `frontend/src/components/overview/TechnicalDiagnosticsPanel.tsx`；
- 重构 `GlobalHeader.tsx`、`OverviewTab.tsx`、`ReviewSidebar.tsx`、`PrHeaderBar.tsx`、`ScoreBreakdownCard.tsx`、`RulesTab.tsx`、`PolicyTab.tsx`、`ThresholdsSidebar.tsx`、`TopContextBar.tsx`、`Badges.tsx`、`FrameworkResolutionCard.tsx`、`formatters.ts` 与 `Workbench.tsx`；
- 在 `WelcomeLauncher.tsx`、`SampleDrawer.tsx` 与样本模式工作台顶部接入 4 类跨仓典型演示案例导览；
- 登记本任务记录、更新 [活动任务表](README.md) 并在 [v2.1 蓝图](v2.1-blueprint.md) 新增 `Task 053` 规划。

### 不做事项（技术边界）

- 不修改后端规则检测器、三态引擎语义、评分公式、`RuleRegistry`、OpenAPI 契约或内置 36 条 DRF 样本包；
- 不在本任务中开展全链路跨屏宽/键盘/历史回退自动化浏览器回归（留待 `Task 054`）；
- 不修改系统介绍页、独立规则知识库与独立评分模型页的核心业务流；
- 不在本任务中调整后端 `Unanalyzed` 聚合口径与非目标节点守卫语义（已单列为 `Task 053` 推进）。

## 3. 技术方案与契约设计

### 核心方案

- **纯函数工作台洞察与导览层（`workbench-insights.ts`）**：
  - `buildWorkbenchVerdict(report, groupedRules, catalogMap)`：统一生成首屏一句话结论、理由说明、红线结构证据摘要、首条优先复核证据（按红线 > 严重度 > 可定位行优先选取）及推荐下一步动作（大 PR 定位首条高危证据；0 命中常规 PR 引导查看变更代码与未覆盖规则）；
  - `summarizeCoverageGaps(report, totalCatalogRules)`：汇总 `Hit / NotFound / Unanalyzed / 未启用` 数量，并按原因码（`missing_framework_context`、`unsupported_structure_details` 等）归并 `summary.unanalyzed` 条目与受影响文件数；
  - `buildTypicalCaseGuides(dataset, highThreshold)`：从当前内置多仓样本动态解析 4 类跨仓典型演示案例（DefectDojo `#4188` 高危迁移大 PR、InvenTree `#2890` 红线低分抬升、DefectDojo `#3757` 鉴权与接口权限降级、NetBox `#5992` 常规变更未覆盖对照），实时适配当前预设分数与等级，并提供兜底匹配逻辑。
- **信息层级收敛与防重复设计**：
  - `GlobalHeader` 桌面端采用三列固定占位网格 `lg:grid-cols-[1fr_auto_164px]`，确保在四模块间切换及右侧「继续审查」胶囊显隐时，顶栏主导航零横向位移；
  - `OverviewTab` 顶部单一 Hero 卡片承载本次审查的分数、复核等级、红线（Gatekeeper）依据、全称命中关注域胶囊、首条高危证据定位 CTA 与底部单行白盒算分代入条；将每条命中规则的去重权重（`+pts`）与去重标记直接融合进下方「优先复核顺序（按规则与文件聚合）」，彻底消除概览页内重复列举命中规则表；
  - `PrHeaderBar` 仅在非概览标签页（`code` / `rules` / `policy`）展示紧凑版 `RiskPill` 与 `GatekeeperPill`，并移除标题栏内的 `Tier 0/1/2` 与 `#config_digest` 工程标签；
  - `ReviewSidebar` 聚焦导航职责（策略快捷入口、可点击筛查的规则评估分布条与按优先级排列的命中规则速跳），移除重复的大号评分卡、重复首条定位按钮与底层指纹/API 标签，并在窄屏（`< lg`）自动隐藏；
  - `TechnicalDiagnosticsPanel` 默认折叠（`expanded = false`），展开后集中展示缓存重跑层级（`Tier 0/1/2`）、配置快照指纹与参数、零配置 DRF 基类静态解析（嵌入 `FrameworkResolutionCard`）以及静态分析局限声明；
  - `TopContextBar` 与 `PrHeaderBar` 针对窄屏（`390×844`）增加自适应换行与标签横向滚动保护，确保无横向溢出与按钮遮挡。
- **精确用词与就地概念释义**：
  - 清除工作台残留的「规则三态」旧称，统一为「规则评估结果」；
  - 在 `RulesTab` 将 59 项分析缺口刷屏黄条重构为按原因归并的单行摘要与可折叠分组文件胶囊，优化 `formatters.ts` `outcomeNote` 按文件去重展示（避免原始 AST 节点 ID 刷屏），并增设 `Hit / NotFound / Unanalyzed` 状态含义图例条、默认展开首位命中规则与支持从概览页/侧边栏一键带状态筛选进入；
  - 通过 `TermHint` 与清晰的徽章悬停释义为 `Gatekeeper`、`Unanalyzed`、`NotFound`、`k=12`、`Tier 0/1/2` 提供就地注释。

### 契约与兼容性

- 后端 HTTP API、CLI、OpenAPI Schema、`prisk.*.v2` 报告格式、4 套预设权重与黄金基准保持零变更；
- 既有 URL 参数（`?view=workbench`、`?pr=`、`?project=`、`?base=`、`?head=`、`?tab=`）完全兼容。

## 4. 交付物与改动清单

### 改动文件

- **前端洞察纯函数与单元测试**：
  - [`frontend/src/lib/workbench-insights.ts`](../../frontend/src/lib/workbench-insights.ts)：首屏结论与优先证据提取、未覆盖范围按原因归并及 4 类跨仓典型案例动态解析；
  - [`frontend/tests/workbench-insights.test.mjs`](../../frontend/tests/workbench-insights.test.mjs)：4 组 Node 原生单元测试覆盖高分红线大 PR、低分红线抬升、常规 0 命中与未覆盖归并、4 类典型案例及兜底匹配。
- **前端工作台视觉降噪、概念释义与典型案例**：
  - [`frontend/src/lib/formatters.ts`](../../frontend/src/lib/formatters.ts)：优化 `outcomeNote` 输出，按文件路径去重汇总 `Unanalyzed` 原因，避免原始 AST 节点 ID 刷屏；
  - [`frontend/src/components/shared/TermHint.tsx`](../../frontend/src/components/shared/TermHint.tsx)：可访问的就地术语释义气泡组件（`gatekeeper` / `unanalyzed` / `not_found` / `hit` / `anchor_k` / `rerun_tier`）；
  - [`frontend/src/components/shared/Badges.tsx`](../../frontend/src/components/shared/Badges.tsx)：统一 `GatekeeperPill` 文案（`命中红线 · Gatekeeper` / `红线`）并为 `GatekeeperPill` 与 `OutcomePill` 补充悬停释义；
  - [`frontend/src/components/overview/TechnicalDiagnosticsPanel.tsx`](../../frontend/src/components/overview/TechnicalDiagnosticsPanel.tsx)：默认折叠的「分析技术诊断」容器，集中收纳 `Tier 0/1/2` 缓存复用、配置快照指纹、DRF 基类静态解析与分析边界声明；
  - [`frontend/src/components/overview/FrameworkResolutionCard.tsx`](../../frontend/src/components/overview/FrameworkResolutionCard.tsx)：支持 `embedded` 内嵌模式；
  - [`frontend/src/components/overview/OverviewTab.tsx`](../../frontend/src/components/overview/OverviewTab.tsx)：重构为紧凑四段主线（单点风险结论 Hero 卡 + 全称关注域胶囊 + 单行白盒算分代入条 → 融合 `+pts` 与去重标记并支持按文件展开的优先复核清单 + 分析覆盖与未覆盖范围卡 → 测试协同信号 → 默认折叠技术诊断），彻底消除概览页内重复命中规则表；
  - [`frontend/src/components/scoring/ScoreBreakdownCard.tsx`](../../frontend/src/components/scoring/ScoreBreakdownCard.tsx)：在饱和映射标题补充 `k=12` 就地释义 `TermHint`；
  - [`frontend/src/components/layout/GlobalHeader.tsx`](../../frontend/src/components/layout/GlobalHeader.tsx)、[`frontend/src/components/layout/PrHeaderBar.tsx`](../../frontend/src/components/layout/PrHeaderBar.tsx)、[`frontend/src/components/layout/ReviewSidebar.tsx`](../../frontend/src/components/layout/ReviewSidebar.tsx)、[`frontend/src/components/layout/TopContextBar.tsx`](../../frontend/src/components/layout/TopContextBar.tsx)：固定顶栏右侧占位消除切换「代码审查工作台」时的导航横向位移，消除重复评分/红线/指纹展示与侧边栏重复首条定位按钮，优化窄屏响应式布局与导出提示文案；
  - [`frontend/src/components/rules/RulesTab.tsx`](../../frontend/src/components/rules/RulesTab.tsx)、[`frontend/src/components/policy/PolicyTab.tsx`](../../frontend/src/components/policy/PolicyTab.tsx)、[`frontend/src/components/policy/ThresholdsSidebar.tsx`](../../frontend/src/components/policy/ThresholdsSidebar.tsx)：将分析缺口刷屏黄条升级为按原因归并的单行摘要与可折叠分组文件清单，支持外部带状态筛选跳转、默认展开首条命中规则、新增三态图例条、补充术语释义并消除策略页重复红线横幅；
  - [`frontend/src/components/source/WelcomeLauncher.tsx`](../../frontend/src/components/source/WelcomeLauncher.tsx)、[`frontend/src/components/source/SampleDrawer.tsx`](../../frontend/src/components/source/SampleDrawer.tsx)、[`frontend/src/components/Workbench.tsx`](../../frontend/src/components/Workbench.tsx)：在空态页、样本抽屉顶部与样本模式工作台顶部接入 4 类跨仓典型演示案例一键速切入口，串联未覆盖规则直达筛选。
- **文档**：
  - [`docs/tasks/052-workbench-clarity-and-cases.md`](052-workbench-clarity-and-cases.md)、[`docs/tasks/README.md`](README.md)、[`docs/tasks/v2.1-blueprint.md`](v2.1-blueprint.md)（新增规划任务 `053`：静态覆盖边界口径收紧与三态说明精准化）。

## 5. 验证与验收

### 验收要点

- 工作台空态页与样本抽屉均清晰呈现 4 类典型演示案例（DefectDojo `#4188`、InvenTree `#2890`、DefectDojo `#3757`、NetBox `#5992`）并支持一键直达；
- 打开大 PR `#4188` 后，`1280×720` 首屏无需滚动即可读出 71/100 评分、优先复核结论、红线依据与「定位首条高危证据」主按钮；侧边栏、PR 标题栏、概览 Hero 卡与算分明细无重复分数/等级/红线展示；
- 概览页「优先复核顺序」支持按文件原地展开证据，点击「定位首条高危证据」准确跳转至 `dojo/db_migrations/0100_endpoint_userinfo_creation.py` L52 并高亮代码行；「分析技术诊断」默认折叠，展开后完整呈现 `Tier 2` 缓存复用、快照指纹与 DRF 基类静态解析；
- 切换至 `#2890` 清晰区分低分（34 < 65）红线抬升；切换至 `#3757` 清晰呈现权限装饰器与公开参数降级；切换至常规对照 `#5992`（0 分）明确说明未覆盖范围（24 条 `Unanalyzed` 与 13 处缺口原因），点击「查看未覆盖规则 (24)」直接进入「规则评估结果」预筛 `无法分析 (Unanalyzed)` 且全页无残留「规则三态」旧称；
- `390×844` 窄屏与 `1280×720` 桌面端均无横向溢出，零控制台错误。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`261 / 261 OK`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118` 用例 `100%` 通过） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | 通过（`17 / 17 OK`） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白与格式检查 | `git diff --check` | 通过 |

### 浏览器复核

- `1280×720` 打开 `/?view=workbench` 空态页：正常展示本地仓库卡、开源 PR 卡与 4 张「典型演示案例导览」卡片（`#4188`、`#2890`、`#3757`、`#5992`）；切换 `intro` 与 `workbench` 实测顶栏四导航按钮 `deltaX = 0px`。
- `1280×720` 打开 `#4188` 审查概览：顶部单行「典型案例速切」条可直接切换 4 类案例；首屏完整呈现 `71 / 100`、「优先复核」、「命中红线 · Gatekeeper」、结论理由、无截断关注域胶囊、「定位首条高危证据」主按钮与单行白盒算分代入条；下方统一「优先复核顺序」直接展示 `+5/+3/+2 pts`、`×32 仅计 1 次` 并默认展开首位规则按文件分组证据；侧边栏与标题栏无重复评分/红线/按钮；「分析技术诊断」默认折叠，点击展开后完整展示 `Tier 2` 复用标签、快照指纹 `#fbac90834798`、DRF 基类静态解析与局限声明；点击「定位首条高危证据」跳转至 `code` 页并高亮 `0100_endpoint_userinfo_creation.py` L52，此时标题栏切换显示紧凑 `优先复核 71/100` 与 `红线`。
- `1280×720` 打开 `#4188`「规则评估结果」页：59 项分析缺口收束为单行按原因归并摘要（`结构细节不足 ×37 · 路径无法分类 ×16 · 缺少框架或路径上下文 ×6`），点击可展开 3 组干净文件路径胶囊；19 条 `Unanalyzed` 表格行仅展示去重文件路径，无原始 AST 节点 ID 刷屏。
- 通过样本抽屉「典型演示案例速达」与顶部速切条依次切入 `#2890`（`34/100` 红线抬升）、`#3757`（`44/100` 建议复核，接口+认证双域）与 `#5992`（`0/100` 常规对照，提示 12 `NotFound` / 24 `Unanalyzed` 及 `缺少框架或路径上下文 ×13`）；点击「查看未覆盖规则 (24)」跳转至「规则评估结果」并自动预筛 `无法分析 (Unanalyzed)`，状态图例条可见且零「规则三态」残留。
- `390×844` 窄屏复测 `/?view=workbench&pr=4188&tab=overview`：确认 `TopContextBar` 分为两行无遮挡、`PrHeaderBar` 四标签保持单行、页面零横向溢出与零控制台报错。

## 6. 已知限制与残余风险

- `TermHint` 释义气泡按 `Escape` 关闭后可立即从 DOM 移除，点击外部区域亦可关闭；极少数情况下若触发按钮仍保留焦点可能显示原生 `title` 提示，属浏览器默认无障碍行为。
- 典型演示案例导览优先锁定内置 36 条多仓 DRF 样本中的 4 条代表 PR（`#4188` / `#2890` / `#3757` / `#5992`）；当用户加载自定义样本包时会自动按风险特征兜底匹配。
- `Unanalyzed` 汇总中非 Python 资源文件与单规则保守守卫（如 `unsupported_structure_details`）的口径收紧与分层展示已纳入 `Task 053` 专项处理；
- 全链路跨模块历史前进/后退、键盘焦点流、服务不可用与无可定位行等系统级回归留待 `Task 054` 统一覆盖。
