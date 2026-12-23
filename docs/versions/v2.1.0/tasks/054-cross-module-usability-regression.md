---
task_id: "054"
target_version: "v2.1.0"
title: "跨模块演示与可用性回归"
status: "Accepted"
branch: "feat/054-cross-module-usability-regression"
date: "2026-12-22"
---

# 054：跨模块演示与可用性回归

## 1. 背景与目标

在 `v2.1.0` 前置任务（`Task 048`–`053`）落地顶层四模块导航、独立规则知识库、评分模型透明化、工作台视觉降噪与静态覆盖边界分层后，需按 [v2.1 蓝图](v2.1-blueprint.md) 对**系统介绍 → 规则知识库 → 评分模型与策略 → 代码审查工作台 → 代码差异行定位**的连续演示路径与交互边界开展端到端可用性回归，修复跨模块与无障碍交互缺口，并固化可复现的典型演示路线。

本任务目标如下：
1. 修复回归排查中发现的键盘无障碍与跨 Tab 证据定位边界问题（抽屉/弹窗 `Escape` 关闭、已折叠或被筛选隐藏文件的自动展开与定位重试、文件级/截断行证据友好提示），并保持既有代码审查区独立滚动体验零退化；
2. 完成 `1280×720` 桌面端、`390×844` 窄屏、键盘导航、浏览器历史前进/后退、显式页面刷新、策略草稿跨模块保留，以及空态、无效 PR、后端离线异常态的可用性验收；
3. 沉淀标准四段式典型演示路线与全量自动化验证记录。

## 2. 范围与边界

### 纳入范围

- **键盘无障碍修复**：
  - `frontend/src/components/source/SampleDrawer.tsx`
  - `frontend/src/components/source/ProjectSwitchModal.tsx`
- **跨模块/折叠态证据定位与提示加固**：
  - `frontend/src/hooks/useEvidenceNavigation.ts`
  - `frontend/src/hooks/useWorkbench.ts`
  - `frontend/src/components/Workbench.tsx`
  - `frontend/src/components/code-review/CodeReviewTab.tsx`
- **任务文档与索引**：
  - `docs/tasks/054-cross-module-usability-regression.md`
  - `docs/tasks/README.md`

### 不做事项（技术边界）

- 不修改后端规则检测器、AST 解析器、评分公式、OpenAPI 契约与 `backend/data/samples/drf-samples.jsonl.gz` 样本包；
- 不修改已冻结的 `docs/versions/` 与 `docs/evaluation/` 目录；
- 不改动 `docs/tasks/v2.1-blueprint.md` 的阶段任务编号与规划结构（收尾展示验收与版本归档留待 `Task 055`）。

## 3. 技术方案与契约设计

### 核心修复方案

1. **对话框与抽屉键盘关闭一致性**
   - `SampleDrawer` 与 `ProjectSwitchModal` 均通过 `useEffect` 在 `open === true` 时注册 `window` 的 `keydown` 监听，响应 `Escape` 键调用 `onClose()` 并在关闭/卸载时清理监听，与 `RuleDetailDrawer`（原生 `<dialog>`）及 `TermHint` 保持一致的键盘退出体验。
2. **跨 Tab 与折叠/筛选态证据定位加固（保留代码区独立滚动）**
   - `useEvidenceNavigation` 新增单调递增的 `locateNonce` 与请求序号 `locateSeqRef`，在 `focusEvidence` 触发定位时递增 `locateNonce` 并采用双 `requestAnimationFrame` + 最多 2 次 60ms 延时重试机制，避免跨 Tab 首次挂载或文件展开动画尚未完成导致的定位落空，同时通过 `locateSeqRef` 避免快速连续步进时的竞态覆盖；
   - 保留 `scrollWithinCodePane` 仅在 `[data-code-scroll-container='true']` 内部平滑滚动的行为，不拉动整页视口；
   - 明确区分三类降级提示：
     - 文件级证据（`evidence.lines` 为空）：滚动至对应文件卡片顶部，提示 `该证据为文件级线索，已定位至对应文件顶部。`；
     - 差异片段未包含目标行（如超大 hunk 截断）：滚动至对应文件卡片顶部，提示 `差异片段未包含第 N 行（可能已截断），已定位至对应文件顶部。`；
     - 文件卡片不可见：提示 `文件当前不可见，请检查文件筛选条件。`。
   - `CodeReviewTab` 接收 `locateNonce`，采用渲染期状态同步模式（`handledLocateNonce`）在每次新定位请求到来时自动展开被折叠的目标文件卡片，并在目标文件被 `fileSearch` 或 `fileFilter` 隐藏时自动清空阻塞筛选条件，同时满足 React 19 `react-hooks/set-state-in-effect` Lint 规范。

### 典型演示路线（四段式答辩与产品演示）

| 步骤 | 路由 / 操作 | 演示要点与预期状态 |
| :---: | :--- | :--- |
| **① 系统介绍** | `/`（`view=intro`） | 展示正式品牌名「后端代码变更风险分析与审查系统（Prisk-System）」、首屏真实报告预览、四步端到端原理与 6 域 36 规则规模。 |
| **② 规则知识库** | `/?view=kb&rule=data.django_destructive_migration` | 脱离具体 PR 独立查阅 36 条规则，支持 5 维筛选；展开破坏性迁移规则卡片，核对触发/排除条件、OWASP/CWE/官方文档依据与局限边界。 |
| **③ 评分模型与策略** | `/?view=scoring` | 展示单规则去重求和 $W$、指数饱和映射 $S$（$k=12$）曲线、4 套场景预设对比，以及 Gatekeeper 双场景对照（`#4188` 71 分达阈值且命中红线 vs `#2890` 34 分未达阈值但红线抬升）；切换预览预设不直接覆盖工作台配置。 |
| **④ 高危案例定位** | `/?view=workbench&pr=4188` | DefectDojo `#4188`（`71 / 100` 优先复核 + 红线）；首屏读出结论与算分明细，确认覆盖范围分层为「本次未涉及 14 条 / 静态分析边界 1 条（仅 3 处边界）」；点击「定位首条高危证据」在独立代码滚动区直达迁移文件对应行，并在「规则评估结果」/「规则卡片」间往返跳转。 |
| **⑤ 对照案例速切** | 顶栏典型案例条：`#2890` / `#3757` / `#5992` | `#2890`（InvenTree，`34 / 100` 低分红线抬升）、`#3757`（DefectDojo，`44 / 100` 建议复核，中危对照）、`#5992`（NetBox，`0 / 100` 常规对照，`12 NotFound` + `18` 未涉及 + `6` 静态边界，仅余 5 个 `forms.py` 边界）。 |

## 4. 交付物与改动清单

### 改动文件

- **前端交互与无障碍修复**：
  - [`frontend/src/components/source/SampleDrawer.tsx`](../../frontend/src/components/source/SampleDrawer.tsx)：支持按 `Escape` 键关闭样本抽屉；
  - [`frontend/src/components/source/ProjectSwitchModal.tsx`](../../frontend/src/components/source/ProjectSwitchModal.tsx)：支持按 `Escape` 键关闭本地仓库切换弹窗；
  - [`frontend/src/hooks/useEvidenceNavigation.ts`](../../frontend/src/hooks/useEvidenceNavigation.ts)：新增 `locateNonce`、`locateSeqRef`、双帧 + 重试定位与文件级/截断行提示，保留 `scrollWithinCodePane` 独立容器滚动；
  - [`frontend/src/hooks/useWorkbench.ts`](../../frontend/src/hooks/useWorkbench.ts)：向工作台透传 `locateNonce`；
  - [`frontend/src/components/Workbench.tsx`](../../frontend/src/components/Workbench.tsx)：向 `CodeReviewTab` 传入 `locateNonce`；
  - [`frontend/src/components/code-review/CodeReviewTab.tsx`](../../frontend/src/components/code-review/CodeReviewTab.tsx)：基于 `locateNonce` 自动展开折叠目标文件并清理隐藏目标文件的搜索/筛选条件。
- **文档**：
  - [`docs/tasks/054-cross-module-usability-regression.md`](054-cross-module-usability-regression.md)
  - [`docs/tasks/README.md`](README.md)

## 5. 验证与验收

### 自动化检查（在 `feat/054-cross-module-usability-regression` 当前提交基线上全量执行）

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

### 跨模块与可用性浏览器回归记录

本次前端修复内容已在本轮端到端浏览器回归中逐项核验（涵盖 `1280×720` 桌面端、`390×844` 窄屏、键盘无障碍与异常态）：

- **四模块连续流与草稿保留（`1280×720`）**：`系统介绍 → 规则知识库 → 评分模型与策略 → 代码审查工作台` 全程可顺畅流转；在工作台修改策略草稿但未点击应用时，切换至 `代码审查` / `评分模型与策略` / `规则知识库` 后返回，未保存草稿状态完整保留。
- **折叠态定位与无障碍退出**：全部折叠文件后触发首条高危证据定位可自动展开并滚动至目标行；`Tab` 可依次遍历顶栏 4 个模块按钮，`TermHint`、`SampleDrawer`、`ProjectSwitchModal` 与 `RuleDetailDrawer` 均可按 `Escape` 关闭。
- **历史前进/后退与显式刷新**：连续 `Back ×2` / `Forward ×1` 与硬刷新 `/?view=kb&rule=data.django_destructive_migration`、`/?view=workbench&pr=5992&tab=overview` 均准确恢复对应视图与内容。
- **空态、无效 PR 与后端离线降级**：访问 `/?view=workbench` 展示完整启动器引导；访问 `/?view=workbench&pr=999999` 提示「链接中的样本不可用，请重新选择案例。」且无崩溃；停止后端 `:8765` 后刷新页面展示 `role="alert"` 离线降级提示（「规则目录、评分策略、案例列表暂时不可用，请检查本地服务。」+「刷新页面」按钮）。
- **窄屏适配（`390×844`）**：`intro`、`kb`、`scoring`、`workbench#4188`、`workbench#5992` 共 5 条核心路由均保持 `0px` 横向溢出与 `0` 控制台/未捕获异常。

## 6. 已知限制与残余风险

- **独立自动化浏览器脚本尚未纳入 CI**：当前浏览器回归通过本地全栈服务执行人工/代理端到端验证；后续如需长期自动化回归，可在独立工具链任务中引入 Playwright 测试套件。
- **收工文档同步与展示截图归档**：快速上手文档、运行手册、架构文档同步以及最终版本归档留待 `Task 055`（展示验收与阶段归档）集中收口。
