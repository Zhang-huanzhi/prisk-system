---
task_id: "055"
target_version: "v2.1.0"
title: "v2.1.0 展示验收、版本升级与冻结归档"
status: "Accepted"
branch: "docs/055-v21-acceptance-and-archive"
date: "2026-12-23"
---

# 055：v2.1.0 展示验收、版本升级与冻结归档

## 1. 背景与目标

前序 `Task 048`–`054` 已完成 [v2.1 演进蓝图](../v2.1-blueprint.md) 中的全部功能升级：全量规则卡片元数据 API、品牌统一与四模块顶层导航、独立规则知识库、评分模型可视化与单次算分透明化、工作台视觉降噪与典型案例导览、静态覆盖边界收紧及 `Unanalyzed` 双层分层呈现、以及跨模块可用性回归。

本任务目标如下：
1. **前后端版本号统一升至 `2.1.0`**：同步 `pyproject.toml`、`uv.lock`、`package.json`、`package-lock.json`、`APP_VERSION`、`/api/v1/health`（改读 `request.app.version` 单一数据源）、CLI 文案、`docs/schemas/openapi-v1.json` 及测试断言；
2. **完成展示验收并留存演示截图**：基于随仓内置 **36 条 DRF 展示样本**启动全栈服务，按四模块动线截取 7 张 `1280×720` PNG 演示截图保存至 [`docs/versions/v2.1.0/assets/`](../assets/)，并显式区分展示样本量（`36`）与冻结正式实证规模（`240`）；
3. **完成 `v2.1.0` 冻结归档与全仓文档同步**：落实 `Task 048` 确立的新归档规程（`v2.1-blueprint.md` 迁入版本根目录、`Task 047`–`055` 含本任务自身一并迁入 `docs/versions/v2.1.0/tasks/`），并全面同步门面、架构、运维、索引与规范文档。

## 2. 范围与边界

### 纳入范围

- **版本同步与契约刷新**：`backend/pyproject.toml`、`backend/uv.lock`、`frontend/package.json`、`frontend/package-lock.json`、`backend/prisk/adapters/api/app.py`、`backend/prisk/adapters/api/routers/system.py`、`backend/prisk/cli/main.py`、`backend/prisk/cli/serve_cli.py`、`backend/prisk/paths.py`、`backend/tests/api/test_fastapi_routes.py`、`backend/tests/cli/test_developer_cli.py`、`docs/schemas/openapi-v1.json`；
- **演示截图验收**：`docs/versions/v2.1.0/assets/01-intro.png` 至 `07-workbench-5992-overview.png`（7 张 `1280×720` PNG）；
- **冻结归档**：建立 [`docs/versions/v2.1.0/README.md`](../README.md) 与 [`docs/versions/v2.1.0/00-baseline-summary.md`](../00-baseline-summary.md)，迁入 `v2.1-blueprint.md`（修正状态与 2 处相对链接）及 `Task 047`–`054`（原样 `git mv`），新建本任务记录直接冻结于 `docs/versions/v2.1.0/tasks/`；
- **活跃文档与规范同步**：[`README.md`](../../../../README.md)、[`AGENTS.md`](../../../../AGENTS.md)、[`docs/architecture.md`](../../../architecture.md)、[`docs/operations.md`](../../../operations.md)、[`docs/README.md`](../../../README.md)、[`docs/versions/README.md`](../../../versions/README.md)、[`docs/tasks/README.md`](../../../tasks/README.md)、[`docs/standards/branching-and-tasks.md`](../../../standards/branching-and-tasks.md)、[`docs/standards/development-process.md`](../../../standards/development-process.md)、[`docs/standards/document-structure.md`](../../../standards/document-structure.md)、[`backend/README.md`](../../../../backend/README.md)、[`frontend/README.md`](../../../../frontend/README.md)、[`backend/data/samples/README.md`](../../../../backend/data/samples/README.md)。

### 不做事项（技术边界）

- 不修改任何规则检测器逻辑、三态引擎判定语义、评分公式、`rule-registry.json`、`backend/data/samples/drf-samples.jsonl.gz` 或前端 UI 交互代码；
- 不改写已冻结的 `docs/versions/v1.0.0/`–`v2.0.0/`、`docs/evaluation/` 与 `evaluation/{metrics,runner}.py`、`eval_cli.py` 中指向 `formal-v2.0` 的 `v2-report` 历史报告文案；
- 不回写 `Task 047`–`054` 已验收历史任务正文。

## 3. 技术方案与契约设计

### 核心方案

- **版本单一数据源收敛**：`backend/prisk/adapters/api/routers/system.py` 的 `health` 接口由硬编码 `"2.0.0"` 改为读取 `request.app.version`（由 `app.py` 的 `APP_VERSION = "2.1.0"` 驱动），与 OpenAPI `info.version` 及 `prisk --version` 保持完全同步，杜绝后续版本漂移。
- **可复现演示截图资产**：在独立于研究资产目录 `docs/assets/` 的 `docs/versions/v2.1.0/assets/` 中保存 7 张 `1280×720` PNG，覆盖四模块主线及 Gatekeeper 双情形（`#4188` 高分命中红线、`#2890` 低分红线抬升）与常规对照（`#5992`），截图均来自 `prisk serve --with-frontend` 加载的内置 36 条展示样本。
- **文档与归档一致性**：`README.md` 与 `docs/architecture.md` 补齐第 13 个端点 `GET /api/v1/rules/{rule_id}`、四模块前端目录树、Node 单元测试命令与 `export_rule_examples.py`；全仓所有对外与归档文档均明确区分 **36 条展示用样本** 与 **240 条冻结正式实证 PR**。

### 契约与兼容性

- **API / Schema 兼容**：`docs/schemas/openapi-v1.json` 仅 `info.version` 从 `"2.0.0"` 变为 `"2.1.0"`；所有路径、请求/响应模型与 `frontend/src/types/generated/openapi.ts` 保持零破坏性变更（`check:types` 直接通过）；
- **评分与规则基线**：36 条活跃规则、4 套 DRF 预设权重与 `config_digest`、`exp_saturation_v1`（`k=12`）与黄金基准用例保持零漂移。

## 4. 交付物与改动清单

### 改动文件

- **版本同步与契约**：
  - [`backend/pyproject.toml`](../../../../backend/pyproject.toml)、[`backend/uv.lock`](../../../../backend/uv.lock)
  - [`frontend/package.json`](../../../../frontend/package.json)、[`frontend/package-lock.json`](../../../../frontend/package-lock.json)
  - [`backend/prisk/adapters/api/app.py`](../../../../backend/prisk/adapters/api/app.py)、[`backend/prisk/adapters/api/routers/system.py`](../../../../backend/prisk/adapters/api/routers/system.py)
  - [`backend/prisk/cli/main.py`](../../../../backend/prisk/cli/main.py)、[`backend/prisk/cli/serve_cli.py`](../../../../backend/prisk/cli/serve_cli.py)、[`backend/prisk/paths.py`](../../../../backend/prisk/paths.py)
  - [`backend/tests/api/test_fastapi_routes.py`](../../../../backend/tests/api/test_fastapi_routes.py)、[`backend/tests/cli/test_developer_cli.py`](../../../../backend/tests/cli/test_developer_cli.py)
  - [`docs/schemas/openapi-v1.json`](../../../schemas/openapi-v1.json)
- **演示截图（[`docs/versions/v2.1.0/assets/`](../assets/)）**：
  - `01-intro.png`、`02-rule-kb.png`、`03-scoring-model.png`、`04-workbench-4188-overview.png`、`05-workbench-4188-code.png`、`06-workbench-2890-gatekeeper.png`、`07-workbench-5992-overview.png`
- **冻结归档与本任务记录**：
  - 新增 [`docs/versions/v2.1.0/README.md`](../README.md)、[`docs/versions/v2.1.0/00-baseline-summary.md`](../00-baseline-summary.md)、[`docs/versions/v2.1.0/tasks/055-v21-acceptance-and-archive.md`](055-v21-acceptance-and-archive.md)
  - 迁入 [`docs/versions/v2.1.0/v2.1-blueprint.md`](../v2.1-blueprint.md)（修正状态与 2 处相对链接）及 `Task 047`–`054`（`git mv` 原样迁入）
- **活跃文档与规范**：
  - [`README.md`](../../../../README.md)、[`AGENTS.md`](../../../../AGENTS.md)、[`docs/architecture.md`](../../../architecture.md)、[`docs/operations.md`](../../../operations.md)、[`docs/README.md`](../../../README.md)、[`docs/versions/README.md`](../../../versions/README.md)、[`docs/tasks/README.md`](../../../tasks/README.md)
  - [`docs/standards/branching-and-tasks.md`](../../../standards/branching-and-tasks.md)、[`docs/standards/development-process.md`](../../../standards/development-process.md)、[`docs/standards/document-structure.md`](../../../standards/document-structure.md)
  - [`backend/README.md`](../../../../backend/README.md)、[`frontend/README.md`](../../../../frontend/README.md)、[`backend/data/samples/README.md`](../../../../backend/data/samples/README.md)

## 5. 验证与验收

### 展示截图验收（`1280×720` 桌面视口，内置 36 条展示样本）

已启动 `backend/.venv/Scripts/python.exe -m prisk.cli.main serve --with-frontend` 完成实测访问与截图留存，全程 `0` 控制台错误、`0` 错误告警、`0px` 页面级横向溢出，并已目视核验全部 7 张 PNG：
- `01-intro.png`（182 KB）：品牌名、`v2.1` 徽标、`#4188` 真实报告预览与四步端到端原理清晰完整；
- `02-rule-kb.png`（201 KB）：5 维筛选目录、`data.django_destructive_migration` 正反例 Diff 与两项复核清单排版清晰；
- `03-scoring-model.png`（116 KB）：饱和映射公式、阈值虚线与试算落点 `(W=9 → 53分 · 红线抬升)` 可读清晰；
- `04-workbench-4188-overview.png`（208 KB）：`71/100` 优先复核 + 红线、单行公式代入、覆盖双层拆解（`14` 未涉及 / `1` 边界）完整呈现在首屏；
- `05-workbench-4188-code.png`（235 KB）：独立代码滚动区、证据步进 `34/38`、迁移文件 L52 高亮与行内批注卡清晰可读；
- `06-workbench-2890-gatekeeper.png`（191 KB）：`34/100` 低分但因红线一票抬升至优先复核，说明文案准确；
- `07-workbench-5992-overview.png`（202 KB）：`0/100` 常规对照、`12 NotFound` + `18` 未涉及 + `6` 静态边界层次分明。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| CLI 版本输出 | `backend/.venv/Scripts/python.exe -m prisk.cli.main --version` | 通过（`prisk 2.1.0`） |
| 后端锁文件离线校验 | `uv lock --project backend --check --offline` | 通过（`Resolved 24 packages`，`prisk-system 2.1.0` 可编辑安装构建成功） |
| DRF 规则手册零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | 通过（`DRF rules manual OK`） |
| OpenAPI 契约零漂移 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | 通过（`OpenAPI contract OK`） |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`268 / 268 OK`，228.0s） |
| 36 规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | 通过（`36 规则 / 118 / 118`，`pass_rate: 1.0`） |
| 前端 Node 单元测试 | `node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs` | 通过（`17 / 17 pass`） |
| 前端 OpenAPI 类型同步 | `npm --prefix frontend run check:types` | 通过 |
| 前端 ESLint | `npm --prefix frontend run lint` | 通过（0 错误 / 0 警告） |
| 前端 TypeScript 检查 | `npm --prefix frontend run typecheck` | 通过 |
| 前端生产构建 | `npm --prefix frontend run build` | 通过（Next.js 16.2.12 Turbopack） |
| 空白字符与格式检查 | `git diff --check` | 通过（0 错误） |
| 活跃与 `v2.1.0` 归档相对链接校验 | 本地 Python 链接检查脚本 | 通过（`191 / 191` 零断链，覆盖 `21` 个文件） |

## 6. 已知限制与残余风险

- **演示截图环境标记**：`prisk serve --with-frontend` 启动 Next.js 开发服务器（`next dev`），因此 `01-intro.png` 至 `07-workbench-5992-overview.png` 左下角带有 Next.js 默认 `N` 开发徽标，且 `03-scoring-model.png` 的 SVG 曲线横轴底部落在 `720px` 视口折线下方，不影响展示与核验。
- **历史任务正文相对链接**：`Task 047`–`054` 沿用 `v2.0.0` 归档惯例原样 `git mv` 保留原文，其内部相对链接反映迁移前的 `docs/tasks/` 目录位置；本版本根文档（`README.md`、`00-baseline-summary.md`、`v2.1-blueprint.md`）与 `Task 055` 均使用最终路径且零断链。
- **Git 提交与版本标签**：本分支变更待维护者在本地审阅后执行提交、推送、合并及创建 `v2.1.0` Git Tag。
