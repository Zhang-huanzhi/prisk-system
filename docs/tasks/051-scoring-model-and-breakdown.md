---
task_id: "051"
target_version: "v2.1.0"
title: "评分模型可视化与单次报告算分透明化"
status: "Accepted"
branch: "feat/051-scoring-model-and-breakdown"
date: "2026-12-18"
---

# 051：评分模型可视化与单次报告算分透明化

## 1. 背景与目标

按 [v2.1 蓝图](v2.1-blueprint.md)，`Task 049` 搭建的「评分模型与策略」仅提供了静态公式文字与 4 套预设参数表，工作台概览也只展示了累计权重数字，尚无法直观验证单规则重复命中去重、指数饱和映射趋势、红线（Gatekeeper）双情形判定，以及不同审查策略在当前变更上的实际差异。

本任务目标如下：
1. 将「评分模型与策略」升级为完整的独立说明与分析模块，包含指数饱和曲线可视化、单次报告去重权重明细与公式代入过程、3 条红线规则及双情形对照、4 套预设对比与无副作用策略预览，以及轻量交互式算分试算区；
2. 在工作台概览页补充紧凑版单次算分明细，提供直达「评分模型与策略」的闭环入口；
3. 对照另一套预设预览差异时不改动当前工作台报告与未保存草稿，仅在用户显式确认应用后才替换工作台配置。

## 2. 范围与边界

### 纳入范围

- 新增纯函数评分逻辑模块 `frontend/src/lib/scoring-model.ts` 及 Node 单元测试 `frontend/tests/scoring-model.test.mjs`；
- 新增 `frontend/src/components/scoring/` 组件集（饱和曲线、算分白盒明细、红线双情形说明与示例预览、策略对照与无副作用预览、交互试算沙盒与主容器），替换过渡组件 `ModuleOverview.tsx`；
- 为 `useWorkbench.ts` 补齐跨视图原地应用策略能力（`keepView`），保持样本模式与本地 Git 分支模式一致；
- 在工作台 `OverviewTab.tsx` 集成紧凑版单次算分明细与前往评分页的入口；
- 登记本任务记录并更新 [活动任务表](README.md)。

### 不做事项（技术边界）

- 不修改后端检测器逻辑、三态引擎语义、评分公式、`RuleRegistry`、4 套预设权重基线、OpenAPI 契约或内置 DRF 样本包；
- 不在本任务中重构工作台其余布局、折叠技术诊断卡或新增典型案例导览（留待 `Task 052`）。

## 3. 技术方案与契约设计

### 核心方案

- **单一纯函数评分计算层（`scoring-model.ts`）**：
  - 实现与后端 `scorer.py` 同构的饱和公式 $S = \min(100, \text{round}(100 \times (1 - e^{-W / 12})))$（已验证 $W \in [0, 150]$ 范围内与 Python 舍入结果零偏差）、曲线采样点生成、按 `matched_rule_ids` 去重的权重与线索统计、红线双情形分类（`threshold_and_gatekeeper` 与 `lifted_by_gatekeeper`）、交互试算聚合及两份报告的策略差异 Diff；
  - 仅使用 `import type` 引用 `@/types/audit`，零运行时路径别名依赖，支持 `node --test` 直接运行单元测试。
- **纯 SVG 饱和曲线（`SaturationCurveChart.tsx`）**：
  - 零新增第三方图表依赖，以自适应 `viewBox` 绘制三级复核区间、`medium`/`high` 阈值线、$k=12$ 参考锚点、当前报告/试算落点 `(W, S)` 以及对照预览落点 `(W', S')`。
- **无副作用权威策略对照（`PresetComparePanel.tsx`）**：
  - 预览另一策略时直接复用后端无状态接口（样本模式调用 `GET /api/v1/samples/{pr}?preset=...`，本地分支模式调用 `POST /api/v1/analysis/branches` 且 `refresh: false`），命中服务端 Tier 1/2 缓存并准确覆盖子集启用规则、规则参数阈值（`max_depth` / `min_length`）与红线结构命中；
  - 预览状态按 `baselineKey` 派生隔离，不修改 `wb.report`、`wb.draftConfig`、`wb.appliedConfig` 与 `datasetPreset`；仅在用户显式点击「应用此策略到工作台」后才调用 `selectAndApplyPreset(target, { keepView: true })` 生效。
- **红线（Gatekeeper）双情形快捷对照（`GatekeeperSection.tsx`）**：
  - 动态读取后端规则目录中 `gatekeeper === true` 的 3 条规则与 `gatekeeper_condition`；
  - 动态选取内置样本中代表“已达阈值且命中红线”（如 `#4188`）与“未达阈值但红线抬升”（如 `#2890`）的案例支持评分页内无副作用预览。

### 契约与兼容性

- 后端 HTTP API、CLI、OpenAPI Schema、`prisk.*.v2` 报告格式、4 套预设权重与黄金基准保持零变更；
- 既有 URL 参数（`?view=scoring`、`?pr=`、`?project=`、`?tab=`）完全兼容。

## 4. 交付物与改动清单

### 改动文件

- **前端评分逻辑与单元测试**：
  - [`frontend/src/lib/scoring-model.ts`](../../frontend/src/lib/scoring-model.ts)：饱和公式、曲线点生成、去重权重拆解、红线双情形判定、试算沙盒计算与两策略报告差异 Diff；
  - [`frontend/tests/scoring-model.test.mjs`](../../frontend/tests/scoring-model.test.mjs)：6 组 Node 原生单元测试覆盖饱和锚点、同规则多处命中去重、红线双情形、沙盒试算、策略差异 Diff 与红线对照样本选取。
- **前端评分可视化与工作台集成**：
  - [`frontend/src/components/scoring/ScoringModelPage.tsx`](../../frontend/src/components/scoring/ScoringModelPage.tsx)：独立评分模块主容器，协调「当前报告算分 / 交互试算」模式切换、红线示例预览与无副作用策略对照；
  - [`frontend/src/components/scoring/SaturationCurveChart.tsx`](../../frontend/src/components/scoring/SaturationCurveChart.tsx)：纯 SVG 自适应饱和曲线图、三级复核色带、阈值线、参考换算刻度条与双落点对照；
  - [`frontend/src/components/scoring/ScoreBreakdownCard.tsx`](../../frontend/src/components/scoring/ScoreBreakdownCard.tsx)：`full` / `compact` 双形态算分白盒明细卡，供评分页与工作台概览共用；
  - [`frontend/src/components/scoring/GatekeeperSection.tsx`](../../frontend/src/components/scoring/GatekeeperSection.tsx)：3 条红线规则条件卡片与双情形对照示例预览；
  - [`frontend/src/components/scoring/PresetComparePanel.tsx`](../../frontend/src/components/scoring/PresetComparePanel.tsx)：4 套策略对照表、无副作用实时预览差异面板与显式应用按钮；
  - [`frontend/src/components/scoring/ScoringSandbox.tsx`](../../frontend/src/components/scoring/ScoringSandbox.tsx)：交互式规则勾选、重复命中次数切换（`×1` / `×2` / `×5` / `×32`）与快捷演示场景；
  - [`frontend/src/components/AppShell.tsx`](../../frontend/src/components/AppShell.tsx)：将 `scoring` 视图切换至 `ScoringModelPage`，并移除旧过渡组件 `frontend/src/components/intro/ModuleOverview.tsx`；
  - [`frontend/src/components/overview/OverviewTab.tsx`](../../frontend/src/components/overview/OverviewTab.tsx)、[`frontend/src/components/Workbench.tsx`](../../frontend/src/components/Workbench.tsx)：在概览页接入紧凑版 `ScoreBreakdownCard` 及前往「评分模型与策略」页的联动入口；
  - [`frontend/src/hooks/useWorkbench.ts`](../../frontend/src/hooks/useWorkbench.ts)：为 `analyzeBranch`、`applyConfig` 与 `selectAndApplyPreset` 增加 `keepView` 支持，并处理无报告时的默认策略切换。
- **文档**：
  - [`docs/tasks/051-scoring-model-and-breakdown.md`](051-scoring-model-and-breakdown.md)、[`docs/tasks/README.md`](README.md)。

## 5. 验证与验收

### 验收要点

- 独立访问「评分模型与策略」页可完整查看饱和曲线、3 条红线条件、4 套预设对照及交互试算；同一规则在试算中切换命中次数（`×1` ↔ `×32`）时权重和 $W$ 与得分 $S$ 保持不变；
- 默认策略下的 DefectDojo `#4188` 在工作台概览与评分页一致展示 5 条去重计分规则（共 38 条线索，其中深层控制流嵌套 `×32` 仅计 `+2`）、$W=15 \Rightarrow S=71$，明确标示已达 65 分阈值且命中红线；
- 对照 InvenTree `#2890` 验证 $W=5 \Rightarrow S=34 < 65$ 时，统计分保持 34 不变且等级由红线抬升至「优先复核」；
- 在 `#4188` 上无副作用预览 `daily_review`（`71 → 49`、`max_depth: 4→3`、红线解除）后直接返回工作台，工作台仍保持 `balanced`（71 分）；显式应用 `release_migration` 后原地刷新为 66 分（$W=13$）并同步至工作台。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`261 / 261 OK`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118` 用例 `100%` 通过） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs` | 通过（`13 / 13 OK`） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白与格式检查 | `git diff --check` | 通过 |

### 浏览器复核

- `1280×720` 独立打开 `/?view=scoring`：饱和曲线、阈值线（`30/65`）、3 条红线卡片与 4 套预设正常渲染，无横向溢出与控制台错误；沙盒试算中点击「同规则重复 32 次（验证去重）」并将 `code.deep_control_flow` 在 `×1` 与 `×32` 之间切换，$W=9 \to 53$ 分保持不变；点击「仅 1 条红线」得 $W=5 \to 34$ 分并抬升至优先复核。
- `1280×720` 打开 `/?view=workbench&pr=4188&tab=overview`：概览页白盒明细展示 $W = 5 + 3 + 3 + 2 + 2 = 15 \to 71$ 分（5 条规则 / 38 条线索，深层控制流嵌套 `×32 线索 → 仅计 1 次` `+2 pts`）；点击「饱和曲线与策略对照」进入评分页。
- 评分页预览红线低分案例 `#2890`：$W=5 \to 34$ 分，明确说明未达 65 分阈值但由红线抬升至优先复核且分数保持 34 不变；退出示例预览后恢复 `#4188`（71 分）。
- 对 `#4188` 对照预览 `daily_review`：紫色对比面板与曲线双落点显示 `71 → 49 (-22)`、`W: 15 → 8`、`优先复核 → 建议复核`、红线解除与 `max_depth:4→3`；未点击应用直接切回工作台，确认 `#4188` 仍为 `均衡全量基线` 71 分。随后预览并显式应用 `release_migration`，原地刷新为 `66` 分（$W=13$，Tier 2 仅重算评分），返回工作台后同步为 `66` 分与 `发布兼容与迁移护航`。
- `390×844` 窄屏打开 `/?view=scoring&pr=4188`：视口无横向溢出，饱和曲线 SVG、参考换算条与卡片排版清晰。

## 6. 已知限制与残余风险

- 交互试算沙盒中的红线规则（如 `config.drf_global_settings_weakened` 等多条件规则）按“勾选即满足红线触发条件”做教学演示；真实代码审查中仍严格以后端 `gatekeeper.py` 的 `gatekeeper_eligible` 证据与结构命中为准。
- 评分页内的临时示例预览（`#4188` / `#2890`）与策略预览状态仅保存在当前会话组件状态中，刷新页面后回到地址栏对应的报告或默认沙盒态。
- 本次浏览器实测重点覆盖内置多仓 DRF 样本及跨策略预览/应用闭环；本地 Git 分支与全链路键盘/历史回退回归将随 `Task 053` 统一补充验收。
