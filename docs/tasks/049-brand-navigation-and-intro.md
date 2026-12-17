---
task_id: "049"
target_version: "v2.1.0"
title: "品牌统一、顶层导航与系统介绍页"
status: "Accepted"
branch: "feat/049-brand-navigation-and-intro"
date: "2026-12-17"
---

# 049：品牌统一、顶层导航与系统介绍页

## 1. 背景与目标

`Task 048` 已在后端打通 `RuleSpec`、`GET /api/v1/rules/catalog` 与 `GET /api/v1/rules/{rule_id}` 全量规则卡片元数据接口，并落盘了 [`v2.1` 演进蓝图](v2.1-blueprint.md)。此前前端仍采用“落地页 ↔ 具体 PR 工作台”的单页切换模式，缺少系统级门面、模块引导与统一命名。

本任务目标如下：
1. **品牌统一**：将全站标题、全局顶栏、首页与页脚统一为毕业设计正式题目**「后端代码变更风险分析与审查系统」**（保留 `Prisk-System` 作为项目代号与副标，界面版本徽标更新为 `v2.1`）；
2. **四模块全局顶层导航**：搭建「系统介绍 → 规则知识库 → 评分模型与策略 → 代码审查工作台」两层导航架构，且在模块间切换时完整保持已加载的仓库、PR 报告与配置草稿状态；
3. **系统介绍页（首页 / 使用指南）**：以默认样本或当前报告串联变更、规则、评分和行级复核，提供真实证据预览、动态规模摘要和模块入口。完善规则与评分过渡页，同步更新 v2.1 蓝图中的后续展示验收要求。

## 2. 范围与边界

### 纳入范围

- **前端全局外壳与顶层导航**：新增 `AppShell` 与 `GlobalHeader`，更新 `app/layout.tsx` 与 `app/page.tsx`；
- **系统介绍与过渡模块页**：新增 `IntroPage` 与 `ModuleOverview`，通过 `ReportPreview` 展示实际报告片段。
- **状态与 URL 同步**：扩展 `frontend/src/types/audit.ts`（`TopView`）与 `frontend/src/hooks/useWorkbench.ts`（`activeView` / `openView` 及兼容旧 `?pr=` / `?project=` 的深链恢复）；
- **工作台与启动器去重适配**：收敛 `TopContextBar` 为第二层工作台上下文栏，将 `WelcomeLauncher` 内嵌至工作台未加载态，适配双层导航下的文件树和证据定位，区分命中红线与等级提升，精简 `Workbench` 外壳挂载职责；
- **任务记录与索引**：新增本任务记录，更新 `docs/tasks/README.md` 和 [v2.1 蓝图](v2.1-blueprint.md)。

### 不做事项（技术边界）

- 不修改任何后端检测器逻辑、三态引擎语义、评分公式、`RuleRegistry`、OpenAPI 契约或内置 DRF 样本包；
- 不在本任务中实现完整可检索规则知识库与全量规则卡片详情排版（留待 `Task 050`）；
- 不在本任务中实现评分饱和曲线可视化、交互式算分演示与工作台单次算分白盒明细（留待 `Task 051`）；
- 工作台整体布局、技术诊断收纳及典型案例导览留待 `Task 052`。

## 3. 技术方案与契约设计

### 核心方案

- **单壳层状态保持（`AppShell` + `useWorkbench`）**：
  - 将唯一 `useWorkbench()` 实例与弹窗/抽屉（`ProjectSwitchModal`、`SampleDrawer`、`RuleDetailDrawer`）提升至 `AppShell` 层，按 `activeView`（`intro` | `kb` | `scoring` | `workbench`）切换主视图，保证跨模块浏览时不丢失当前已分析的分支、样本 PR 与草稿配置。
  - 通过 `?view=intro|kb|scoring|workbench` 同步浏览器 URL；兼容既有的 `?pr=` 与 `?project=` 直达参数（未显式携带 `view` 时自动落入 `workbench`）。
- **两层导航分工**：
  - **第一层（`GlobalHeader`）**：常驻顶部，承载统一品牌标题、4 模块主导航以及当前激活 PR/分支的返回入口。工作台内隐藏该入口。
  - **第二层（`TopContextBar`）**：仅在进入 `代码审查工作台` 且已载入或正在载入报告时渲染，专注侧栏折叠、`本地仓库 / DRF 样本` 模式切换、分支对比、快照刷新与报告导出。
- **动态指标与术语诚实**：
  - `IntroPage` 展示的规则数量（36）、风险域数（6）、场景预设数（4）与实证样本数（36）均源自 `/api/v1` 启动拉取结果，不硬编码静态数字；就地解释 `Hit` / `NotFound` / `Unanalyzed` 与 `Gatekeeper` 含义。

### 报告预览与知识导览

- 首屏从样本列表选择可分析的默认 PR，按当前样本策略读取报告。仅预览时不写入工作台。打开报告或证据时复用这份数据。已载入样本或本地分支时优先展示当前报告。
- 提取变更、匹配规则、计算优先级、复核证据共用报告。复用规则与文件分组，在高优先级线索中选取带行号的证据。无行级证据时可查看完整报告。
- 规则知识库支持按风险领域浏览、展开判定依据与复核建议。评分页列出饱和公式、红线说明与策略阈值。前端按统计分是否达到高阈值区分命中红线与实际提升等级。
- 加载中显示占位符，资源不可用时给出提示。目录、策略与样本规模不使用固定数字兜底。

### 契约与兼容性

- **API 与 Schema**：后端 `/api/v1` 契约、OpenAPI Schema（`docs/schemas/openapi-v1.json`）、`prisk.*.v2` 报告格式、4 套预设权重与黄金基准均保持零变更。
- **既有路由兼容**：旧版 `?pr=<n>&tab=<tab>` 默认进入工作台。`?project=<id>&base=...&head=...` 依赖本机最近仓库记录及可用分支。显式指定 `view` 时保留目标模块。

## 4. 交付物与改动清单

### 改动文件

- **前端应用外壳与布局**：
  - [`frontend/src/app/layout.tsx`](../../frontend/src/app/layout.tsx)、[`frontend/src/app/page.tsx`](../../frontend/src/app/page.tsx)：更新全站品牌元数据并切换入口至 `AppShell`；
  - [`frontend/src/components/AppShell.tsx`](../../frontend/src/components/AppShell.tsx)、[`frontend/src/components/layout/GlobalHeader.tsx`](../../frontend/src/components/layout/GlobalHeader.tsx)：全局 4 模块壳层、常驻顶栏、统一页脚与全局弹窗/抽屉托管；
  - [`frontend/src/components/layout/TopContextBar.tsx`](../../frontend/src/components/layout/TopContextBar.tsx)：收敛为工作台第二层上下文控制栏。
- **系统介绍与工作台适配**：
  - [`frontend/src/components/intro/IntroPage.tsx`](../../frontend/src/components/intro/IntroPage.tsx)、[`frontend/src/components/intro/ModuleOverview.tsx`](../../frontend/src/components/intro/ModuleOverview.tsx)：首页四步导览、规则目录及评分策略对照；
  - [`frontend/src/components/source/WelcomeLauncher.tsx`](../../frontend/src/components/source/WelcomeLauncher.tsx)、[`frontend/src/components/Workbench.tsx`](../../frontend/src/components/Workbench.tsx)：去除重复顶栏并适配工作台内嵌空状态与已加载态。
  - `frontend/src/components/intro/ReportPreview.tsx`、`frontend/src/hooks/useEvidenceNavigation.ts`、`code-review/DiffFileCard.tsx`、`code-review/FileTreePanel.tsx` 负责报告预览、证据定位与滚动布局。
  - `layout/PrHeaderBar.tsx`、`shared/Badges.tsx`、`source/SampleDrawer.tsx` 和 `frontend/src/lib/formatters.ts` 统一规则评估与红线用词。
- **前端类型与状态**：
  - [`frontend/src/types/audit.ts`](../../frontend/src/types/audit.ts)、[`frontend/src/hooks/useWorkbench.ts`](../../frontend/src/hooks/useWorkbench.ts)：新增 `TopView`、`activeView`、`openView` 与 URL 同步兼容逻辑。
- **文档**：
  - [`docs/tasks/049-brand-navigation-and-intro.md`](049-brand-navigation-and-intro.md)、[`docs/tasks/README.md`](README.md)。

## 5. 验证与验收

### 验收要点

- 浏览器默认进入 `系统介绍` 首页，页面元数据、全局顶栏和页脚统一使用正式题目与项目代号，首页主标题说明审查目的，1280px 及以上桌面宽度下顶栏不折行重叠；
- 顶栏 4 个模块（`系统介绍` / `规则知识库` / `评分模型与策略` / `代码审查工作台`）可自由切换且保持已加载的审查状态；带 `?pr=` 的 URL 可自动恢复至工作台；
- 后端、OpenAPI、规则手册与前端类型/Lint/构建全量检查通过。

### 浏览器实测

- 1280×720 桌面首页展示 DefectDojo #4188 的 70 个文件、5 条命中规则、38 条线索与 71 分。复核证据步骤列出两处迁移调用，选择第 56 行进入代码审查并高亮该段。
- 规则知识库筛选「数据与持久化」得到 8 条规则。带 `pr=4188&tab=code` 刷新知识库或评分模块，保留显式模块和返回入口。
- 390×844 视口下首页可用宽度与滚动宽度均为 375 CSS 像素。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`261 / 261 OK`） |
| 闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118` 用例 `100%` 通过） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白与格式检查 | `git diff --check` | 通过 |

## 6. 已知限制与残余风险

- 同页切换模块保留报告和草稿。浏览器刷新按地址参数重新加载，未应用的草稿不持久化。
- 本次浏览器验证以内置 PR 为主。本地分支恢复、接口离线与完整键盘回归仍需覆盖。
- 完整的多条件检索与规则卡片、饱和曲线和单次算分明细分别由 Task 050、051 承接。后续验收与归档安排见 [v2.1 蓝图](v2.1-blueprint.md)。
