---
task_id: "042"
target_version: "v2.0.0"
title: "前端工作台模块化深化、前后端类型契约打通与大 PR 证据聚合"
status: "Accepted"
branch: "refactor/042-frontend-workbench-modularization"
date: "2026-12-10"
---

# 042：前端工作台模块化深化、前后端类型契约打通与大 PR 证据聚合

## 1. 背景与目标

Task 040 已拆解原单体 `dashboard.tsx` 与 `globals.css` 并建成前端分层目录，Task 041 已完成 FastAPI `/api/v1/*` Pydantic v2 响应模型与 `prisk check` / `prisk serve --with-frontend` 开发者 CLI，但工程链路仍存在四类待闭环事项：

1. 前端仍手工维护 `frontend/src/types/audit.ts`，与后端 FastAPI `/openapi.json` 缺乏自动同步与漂移守卫，且已出现少量字段漂移；
2. 大 PR 下单条规则可能产出数十条重复 Finding（例如 NetBox `PR #9615` 单条 `data.django_destructive_migration` 命中 28 条、`PR #4122` 单条 `data.django_non_null_constraint_tightened` 跨 4 文件命中 19 条），概览、侧边栏、规则列表、规则详情抽屉与 Diff 行内批注直接平铺导致界面刷屏；
3. `frontend/src/hooks/useWorkbench.ts`（609 行）与 `frontend/src/components/policy/PolicyTab.tsx`（398 行）仍承担多组正交职责，可进一步模块化瘦身；
4. `prisk serve --with-frontend` 在 Windows 环境下终止 `npm.cmd` 时可能残留 `node.exe` 子进程，且缺少 `--open` 自动打开浏览器与缺少 `node_modules` 的前置引导。

本任务面向 **`v2.0.0`** 完成以下目标：
- 打通 FastAPI `/api/v1` Pydantic v2 → `docs/schemas/openapi-v1.json` → `frontend/src/types/generated/openapi.ts` 自动类型同步与双端漂移校验；
- 实现纯函数聚合层与「规则 → 文件 → 节点」两级折叠展示，覆盖概览、侧边栏、规则三态页、规则详情抽屉与代码 Diff 行内批注；
- 将 `useWorkbench.ts` 与 `PolicyTab.tsx` 拆分为职责单一的专用 Hook 与子组件；
- 打磨 `prisk serve` 本地一体化运行体验（`--open`、Windows 子进程树清理与 `node_modules` 前置检查）。

## 2. 范围与边界

### 纳入范围

1. **前后端 OpenAPI → TypeScript 类型契约同步**：
   - 细化 `backend/prisk/adapters/api/schemas.py` 嵌套响应模型（`RuleThresholdsModel`、`AuditConfigModel`、`ParseErrorModel`、`UnanalyzedItemModel`、`ProjectSummaryModel`），保持 `ConfigDict(extra="allow")` 线协议完全向后兼容；
   - 新增 `backend/scripts/export_openapi.py`（支持 `--check` 漂移检查）并固化 `docs/schemas/openapi-v1.json`；
   - 前端引入 `openapi-typescript`（`devDependencies`），新增 `gen:types` / `check:types` 脚本、`frontend/scripts/check-openapi-types.mjs` 及自动生成产物 `frontend/src/types/generated/openapi.ts`；
   - 重构 `frontend/src/types/audit.ts` 与 `frontend/src/lib/api.ts`，所有接口契约类型均派生自 `components["schemas"]`；新增离线契约测试 `backend/tests/api/test_openapi_contract.py`。
2. **大 PR 证据按「规则 → 文件 → 节点」折叠聚合**：
   - 新增 `frontend/src/lib/evidence-groups.ts`（`groupFindingsByRuleAndFile`、`groupEvidenceForRule`、`groupInlineEvidencePairs`、`summarizeFileFindingsByRule`）；
   - 升级 `OverviewTab.tsx`、`ReviewSidebar.tsx`、`RulesTab.tsx`、`RuleDetailDrawer.tsx`、`DiffFileCard.tsx`、`InlineFindingCard.tsx` 与 `CodeReviewTab.tsx`。
3. **前端大模块瘦身**：
   - 从 `useWorkbench.ts` 拆出 `useProjectHistory.ts`、`useWorkbenchConfig.ts`、`useEvidenceNavigation.ts`；
   - 从 `PolicyTab.tsx` 拆出 `PresetGrid.tsx`、`RuleWeightsMatrix.tsx`、`ThresholdsSidebar.tsx`。
4. **本地一体化运行与文档对齐**：
   - 增强 `backend/prisk/cli/serve_cli.py`（`--open`、Windows `taskkill /T /F` 进程树清理、`frontend/node_modules` 存在性检查）并补齐单元测试；
   - 同步更新 `README.md`、`docs/architecture.md`、`docs/operations.md`、`docs/tasks/README.md`。

### 不做事项（技术边界）

- 不改动 24 条研究规则的 AST/Diff 检测语义、三态原则（`Hit` / `NotFound` / `Unanalyzed`）、4 套校准预设权重与 Gatekeeper 触发逻辑；
- 不改变 `/api/v1/*` URL 路径、状态码或统一错误响应结构；
- 不在前端引入全局状态库或浏览器端 Git/AST 解析逻辑。

## 3. 技术方案与契约设计

### 核心方案

- **OpenAPI 权威契约与无膨胀类型派生**：
  - 后端 `schemas.py` 对 `configuration`、`rule_thresholds`、`parse_errors`、`unanalyzed` 与 `project` 建立具名 Pydantic v2 模型，同时保持 `EvidenceModel` 精简的 7 个基础字段 + `extra="allow"`，避免序列化 25 个 `null` 扩展字段造成响应膨胀；
  - 前端 `audit.ts` 通过 `StripIndex<T>` 去除 `extra="allow"` 产生的 `[key: string]: unknown` 索引签名，确保 `Omit`/`Pick` 精确保留所有具名字段，再通过交叉类型在 `Evidence` 上补全各检测器扩展字段；
  - `backend/tests/api/test_openapi_contract.py` 在离线单元测试中校验 `create_app().openapi()` 与 `docs/schemas/openapi-v1.json` 字节一致，并校验 `frontend/src/types/generated/openapi.ts` 覆盖全部 OpenAPI `components.schemas`。
- **大 PR 两级证据折叠聚合（`frontend/src/lib/evidence-groups.ts`）**：
  - 按 `rule_id` 聚合所有 Finding，排序优先级为 `Gatekeeper 优先 → 严重度降序 → 证据数降序 → 原始顺序`；
  - 每条规则组内部按解析文件路径分组（文件内按首个行号升序），在 `RulesTab` 与 `RuleDetailDrawer` 中：文件数 ≤ 2 且单文件证据 ≤ 5 时默认展开，超出时默认折叠并显示行号区间摘要（如 `L42..L188 · 14 处证据`）；
  - 在 `DiffFileCard` 与 `InlineFindingCard` 中，同一行或文件顶栏命中多条同类规则时合并为单张可展开卡片；单文件线索 ≥ 3 处时展示紧凑的「本文件风险分布」规则计数条。
- **前端 Hook 与策略页职责拆分**：
  - `useWorkbench.ts` 保持既有返回契约不变，将本地历史（`useProjectHistory`）、策略草稿/脏状态（`useWorkbenchConfig`）与证据定位/步进（`useEvidenceNavigation`）解耦；
  - `PolicyTab.tsx` 拆分为预设卡片网格（`PresetGrid`）、六域规则权重矩阵（`RuleWeightsMatrix`）与右侧粘性阈值面板（`ThresholdsSidebar`）。
- **本地一体化运行打磨（`serve_cli.py`）**：
  - `--open` 通过后台守护线程轮询目标端口 TCP 连通（`--with-frontend` 指向 `http://localhost:<frontend_port>`，否则指向 API `/docs`），就绪后调用 `webbrowser.open`，服务退出时通过 `threading.Event` 立即取消等待；
  - Windows 下退出时调用 `taskkill /PID <pid> /T /F` 完整回收 `npm.cmd` 及其派生的 `node.exe` 子进程树。

### 契约与兼容性

- **HTTP API 与数据 Schema**：`/api/v1/*` 12 个端点、`prisk.branch-report.v2`、`prisk.sample-report.v2` 与 `config.snapshot.v2`（默认 `balanced` 指纹 `cf4dddce36803b54`）完全兼容，全部 48 条 NetBox 样本通过强类型 `SampleReportResponse` 校验。
- **规则基线与黄金集**：24 条研究规则与 `79 / 79` 闭集黄金基准零变更。

## 4. 交付物与改动清单

### 改动文件

- **后端 OpenAPI 契约与 CLI**：
  - `backend/prisk/adapters/api/schemas.py`（修改）：新增 `DeepControlFlowThresholdModel`、`HardcodedSecretThresholdModel`、`RuleThresholdsModel`、`AuditConfigModel`、`ParseErrorModel`、`UnanalyzedItemModel`、`ProjectSummaryModel`；
  - `backend/scripts/export_openapi.py`（新增）：离线导出与 `--check` 漂移校验脚本；
  - `docs/schemas/openapi-v1.json`（新增）：`/api/v1` OpenAPI 3.1.0 权威契约快照；
  - `backend/prisk/cli/serve_cli.py`（修改）：新增 `--open`、Windows 子进程树清理与 `frontend/node_modules` 前置校验。
- **前端类型自动同步与 API 客户端**：
  - `frontend/package.json`、`frontend/package-lock.json`、`frontend/eslint.config.mjs`（修改）：引入 `openapi-typescript`，新增 `gen:types` / `check:types` 脚本并在 ESLint 忽略生成目录；
  - `frontend/scripts/check-openapi-types.mjs`（新增）：跨平台生成类型漂移检查脚本；
  - `frontend/src/types/generated/openapi.ts`（新增）：自动生成的 OpenAPI TypeScript 类型定义；
  - `frontend/src/types/audit.ts`、`frontend/src/lib/api.ts`、`frontend/src/lib/formatters.ts`、`frontend/src/lib/file-tree.ts`（修改）：全面派生自 OpenAPI 契约并强化空安全。
- **大 PR 证据聚合与模块化拆分**：
  - `frontend/src/lib/evidence-groups.ts`（新增）：规则 → 文件 → 节点聚合与行内批注聚合纯函数；
  - `frontend/src/components/overview/OverviewTab.tsx`、`frontend/src/components/layout/ReviewSidebar.tsx`、`frontend/src/components/rules/RulesTab.tsx`、`frontend/src/components/rules/RuleDetailDrawer.tsx`、`frontend/src/components/code-review/{CodeReviewTab, DiffFileCard, InlineFindingCard, FileTreePanel}.tsx`（修改）：接入聚合展示与大文件风险摘要条；
  - `frontend/src/hooks/{useWorkbench, useWorkbenchConfig, useEvidenceNavigation, useProjectHistory}.ts`（新增/修改）：工作台状态机模块化拆解；
  - `frontend/src/components/policy/{PolicyTab, PresetGrid, RuleWeightsMatrix, ThresholdsSidebar}.tsx`（新增/修改）：策略配置页拆解。
- **测试与工程文档**：
  - `backend/tests/api/test_openapi_contract.py`（新增）：OpenAPI 契约与前端生成类型离线漂移守卫；
  - `backend/tests/cli/test_developer_cli.py`（修改）：补齐 `--open`、缺失 `node_modules` 与 Windows 进程树回收单测；
  - `docs/tasks/042-frontend-workbench-modularization.md`、`docs/tasks/README.md`、`docs/architecture.md`、`docs/operations.md`、`README.md`（新增/修改）。

## 5. 验证与验收

### 验收要点

- `export_openapi.py --check`、`npm --prefix frontend run check:types` 与 `test_openapi_contract.py` 均通过，修改后端 Pydantic 模型但未同步前端类型时会自动失败；
- 大 PR（如 NetBox `PR #9615` 单规则 28 命中）在概览、侧边栏、规则页与规则抽屉中均按规则/文件聚合折叠，不再平铺刷屏；
- `PolicyTab.tsx`（398 → 164 行）与 `useWorkbench.ts` 拆解后功能与外部接口完全兼容；
- `prisk serve --with-frontend --open` 支持自动打开浏览器、缺失 `node_modules` 提示与 Windows 进程树回收。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| OpenAPI 契约漂移校验 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | **通过**（`OpenAPI contract OK`） |
| 前端生成类型漂移校验 | `npm --prefix frontend run check:types` | **通过**（`Frontend OpenAPI TypeScript contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 221 tests` — **OK**（0 失败，0 错误，含 OpenAPI 漂移守卫与 CLI 新增用例） |
| 24 条研究规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **79 / 79**（`rules_covered: 24`, `pass_rate: 1.0`, `all_passed: true`） |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 前端生产构建 | `npm --prefix frontend run build` | **通过**（Next.js 16.2.12 Turbopack，2.4s） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

## 6. 已知限制与残余风险

- **OpenAPI 类型同步触发时机**：目前依赖开发者在变更 `backend/prisk/adapters/api/schemas.py` 后手动运行 `export_openapi.py` 与 `npm --prefix frontend run gen:types`，由后端单元测试 `test_openapi_contract.py` 兜底拦截遗漏。
- **扩展证据字段维护**：为避免 HTTP 响应为每条 `Evidence` 序列化大量 `null` 扩展字段，各检测器的专属元数据字段仍在 `frontend/src/types/audit.ts` 的 `EvidenceDetailFields` 中集中声明，若后续新增检测器专属展示字段需同步补充该类型与 `evidenceDetail`。
