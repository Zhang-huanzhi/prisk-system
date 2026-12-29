---
task_id: "066"
target_version: "v2.2.0"
title: "v2.2.0 展示验收、版本升级与冻结归档"
status: "Accepted"
branch: "docs/066-v22-acceptance-and-archive"
date: "2026-12-29"
---

# 066：v2.2.0 展示验收、版本升级与冻结归档（v2.2.0 Acceptance, Version Bump & Release Archive）

> - **变更规模**：前后端版本统一升至 `2.2.0`、OpenAPI 描述与多包规则参考手册刷新、8 张生产构建 `1280×720` 视口演示截图（`1024×576` PNG）验收留存、`docs/versions/v2.2.0/` 冻结归档建立（迁入 `v2.2-blueprint.md` 与 `Task 056`–`066`）及全仓活跃文档与规则索引同步
> - **改动边界**：核心引擎、规则包、评分模块、规则数据、48 条双栈样本、前端业务代码（仅 `openapi.ts` 自动同步 1 行 JSDoc 摘要）及已冻结历史版本/实证目录 0 行改动
> - **验证结果**：`prisk 2.2.0`、`uv lock --check --offline` 通过；规则手册、OpenAPI 与前端实证快照 `--check` 零漂移；后端全量 `334 / 334` 单测（含 57 规则 `183 / 183` 黄金集）、前端 `27 / 27` 单测及 `check:types`/`lint`/`typecheck`/`build` 全部通过；生产构建 `1280×720` 视口 8 张截图（`1024×576` PNG）目视核验通过；`382 / 382` 相对链接（含锚点）零断链；不动点与冻结目录 0 改动

## 1. 目标与边界（Goals & Scope）

前序 Task `056`–`065` 已完整交付 [v2.2 演进蓝图](../v2.2-blueprint.md) 的全部架构、规则包、实证评估与展示面目标（三轴正交规则体系、`PackManifest` 插件化骨架、零配置栈探测、4 个 FastAPI 全栈新规则包共 57 条活跃规则、3 仓 240 PR 公开实证含 120 PR 零介入盲测、五模块交互前端与 48 条双栈内置样本）。本任务完成 `v2.2.0` 里程碑的版本升级、生产构建五模块演示验收、冻结归档与全仓文档对齐。

### 做什么（In Scope）

- **版本号升至 `2.2.0` 与契约/手册刷新**：
  - 同步 `backend/pyproject.toml`、`backend/uv.lock`、`frontend/package.json`、`frontend/package-lock.json`、`APP_VERSION`（驱动 FastAPI、`openapi-v1.json`、`/api/v1/health` 与 `prisk --version`）、CLI 描述/横幅、`paths.py` 及对应版本测试断言；
  - 更新 `app.py` 与 `routers/samples.py` 中过时的 `36 条 DRF` 标签与摘要描述，重新导出 `docs/schemas/openapi-v1.json` 并核验前端类型同步；
  - 将 `backend/scripts/generate_rules_manual.py` 升级为多规则包通用手册（标题改为 `# Prisk-System 规则参考手册`，补充 8 规则包总览表与三轴语义标签）并重生成 `docs/rules/README.md`。
- **五模块与双栈生产构建演示验收截图**：
  - 基于 Next.js 生产构建与本地 FastAPI（48 条双栈展示样本）在 `1280×720` 桌面视口下完成 8 视图实测核验（0 控制台报错、0 请求失败、0 横向溢出、无开发模式角标），归档 8 张 `1024×576` PNG 至 [`docs/versions/v2.2.0/assets/`](../assets/)。
- **`v2.2.0` 冻结归档与全仓文档同步**：
  - 建立 [`docs/versions/v2.2.0/README.md`](../README.md) 与 [`docs/versions/v2.2.0/00-baseline-summary.md`](../00-baseline-summary.md)，迁入 `v2.2-blueprint.md`（更新状态与相对路径）与 `Task 056`–`065`（原样迁入），并将本任务记录直接冻结于 `docs/versions/v2.2.0/tasks/`；
  - 同步英文根 README、`AGENTS.md`、`docs/README.md`、`docs/architecture.md`、`docs/operations.md`、`docs/versions/README.md`、`docs/tasks/README.md`、`docs/standards/`、`docs/rules/` 索引与基类/卡片模板、`docs/schemas/README.md` 及 `backend/frontend` README。

### 不做什么（Out of Scope）

- **核心代码与数据资产 0 改动**：不修改 `domain/rules/{core,packs}/*`、`domain/scoring/{config,gatekeeper,scorer}.py`、`backend/data/rules/rule-registry.json`、`backend/data/samples/drf-samples.jsonl.gz` 与前端业务组件/逻辑（`frontend/src/types/generated/openapi.ts` 仅随 OpenAPI 摘要自动同步 1 行 JSDoc 注释）。
- **已冻结目录与历史任务 0 回写**：不修改 `docs/versions/v1.0.0/`–`v2.1.0/`、`docs/evaluation/` 以及 `Task 056`–`065` 已验收正文。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

**单一数据源驱动的版本与手册收敛**沿用 `APP_VERSION` 统一输出策略，同时在 `generate_rules_manual.py` 中直接读取 `DEFAULT_PACK_REGISTRY.manifests()` 与 `QUALITY_ATTR_LABELS` / `BREAKING_IMPACT_LABELS`，使自动生成的规则参考手册完整呈现 8 个规则包与三轴分类标签，与 `/api/v1/rules/catalog` 严格一致。

**生产构建无角标演示截图**较 `v2.1.0` 使用 `next dev` 截图进一步优化：本次先执行 `npm --prefix frontend run build` 再临时启动 `next start` 与 `prisk serve`，既消除了左下角 Next.js 开发 `N` 徽标，又同步验证了生产包下的 `/api/*` 代理与五模块完整渲染。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 契约与类型兼容 | `docs/schemas/openapi-v1.json` 仅更新 `info` 与 `tags` 描述，零路径或 Schema 破坏性变更，`npm --prefix frontend run check:types` 直接通过 |
| 规则与基线零漂移 | 57 条活跃规则、183 / 183 闭集黄金基准、4 套 DRF 预设 `legacy_v2_digest` 及 48 条双栈展示样本行为完全不变 |
| 相对链接与冻结隔离 | 所有新建/更新活跃文档、`docs/versions/v2.2.0/{README.md,00-baseline-summary.md,v2.2-blueprint.md,tasks/066-*.md}` 相对链接 0 断链；历史归档与实证目录 0 改动 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| 仅更新 `docs/rules/README.md` 生成标题与多包总览，**保留 `catalog/{code_smell,backend_contract,breaking_impact}/` 物理路径不变** | 按 `domain` 或 `pack` 重组 57 张历史卡片目录 | 保持历史归档任务与外部链接零断链、零冗余目录重排；代价是物理子目录名仍沿用已弃用的 `rule_family` 名称（已在 `docs/rules/index.md` 明确说明） |
| 迁入 `Task 056`–`065` 时**原样保留正文不改写**，仅修正活跃规范文档（`branching-and-tasks.md`、`development-process.md`）指向归档任务的链接 | 批量重写 10 份历史任务文件内部相对路径 | 遵循冻结历史原貌原则与 `v2.0.0`/`v2.1.0` 归档惯例；代价是已冻结历史任务内旧相对链接反映迁移前的 `docs/tasks/` 位置 |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| 版本与契约 | [pyproject.toml](../../../../backend/pyproject.toml)、[package.json](../../../../frontend/package.json)、[app.py](../../../../backend/prisk/adapters/api/app.py)、[samples.py](../../../../backend/prisk/adapters/api/routers/samples.py)、[openapi-v1.json](../../../schemas/openapi-v1.json) | 统一版本 `2.2.0` 与多包/双栈 OpenAPI 元数据描述 |
| 多包规则手册生成 | [generate_rules_manual.py](../../../../backend/scripts/generate_rules_manual.py)、[docs/rules/README.md](../../../rules/README.md) | 升级为多包 57 规则参考手册（含 8 包总览与三轴属性） |
| `v2.2.0` 冻结归档 | [docs/versions/v2.2.0/README.md](../README.md)、[00-baseline-summary.md](../00-baseline-summary.md)、[v2.2-blueprint.md](../v2.2-blueprint.md)、[assets/](../assets/) | 版本基线、8 张生产构建演示截图（`1280×720` 视口 / `1024×576` PNG）及 `Task 056`–`066` 完整归档 |
| 全仓门面与架构文档 | [README.md](../../../../README.md)、[docs/architecture.md](../../../architecture.md)、[docs/operations.md](../../../operations.md)、[docs/tasks/README.md](../../../tasks/README.md)、[docs/versions/README.md](../../../versions/README.md) | 全面刷新至 `v2.2.0`（8 包 57 规则、五模块前端、48 双栈样本、240+240 实证与下一任务编号 `067`） |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_fastapi_routes.py](../../../../backend/tests/api/test_fastapi_routes.py) | 随 `APP_VERSION` 升至 `2.2.0`，同步 `/api/v1/health` 与 `/openapi.json` `info.version` 断言 |
| [test_developer_cli.py](../../../../backend/tests/cli/test_developer_cli.py) | 随 `APP_VERSION` 升至 `2.2.0`，同步 `prisk --version` 输出 `prisk 2.2.0` 断言 |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| CLI 版本与离线锁文件 | `prisk --version`、`uv lock --project backend --check --offline` | 通过（`prisk 2.2.0`；`Resolved 24 packages`） |
| 手册、OpenAPI 与实证快照门禁 | `generate_rules_manual.py --check`、`export_openapi.py --check`、`export_evaluation_summary.py --check` | 通过（三项均零漂移） |
| 五模块与双栈生产界面验收 | Next.js 生产构建 + 本地 FastAPI（48 双栈样本）`1280×720` 视口实测 8 视图并目视核验 [`assets/`](../assets/) 全部 `1024×576` PNG | 通过（0 控制台报错、0 请求失败、0 横向溢出、无开发角标） |
| 后端全量单测与黄金基准 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`334 / 334 OK`，353.7s；内含 57 规则 `183 / 183` 黄金基准 100% 通过） |
| 前端单测、类型、规范与构建 | `node --test` 4 套件 + `check:types` / `lint` / `typecheck` / `build` | 通过（`27 / 27` 单测，0 错误，Next.js 16.2.12 构建成功） |
| 相对链接、不动点与空白核查 | 本地 Python 链接与锚点校验脚本 + 不动点目录 `git diff --stat` + `git diff --check` | 通过（`382 / 382` 覆盖 23 份修改/新增文档零断链零断锚；核心/冻结目录与前端业务代码 0 改动；0 空白错误） |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

`v2.2.0` 里程碑收工冻结后，后续新需求在 [`docs/tasks/`](../../../tasks/README.md) 中从编号 **`067`** 开始建立新任务与演进蓝图（如按需扩展更多框架规则包、将五模块浏览器回归脚本纳入自动化检查或按需细化单文件静态边界）。

当前客观边界包括：已原样迁入的 `Task 056`–`065` 正文保持历史原貌（其内部相对路径对应迁移前位置），而本版本所有根归档文档（`README.md`、`00-baseline-summary.md`、`v2.2-blueprint.md`、`066`）及全仓活跃文档均以最终路径核验零断链。
