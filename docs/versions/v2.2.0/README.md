# Prisk-System v2.2.0 版本基线与冻结归档

| 项目 | 内容 |
| --- | --- |
| 版本 | `v2.2.0` |
| 正式中文名称 | 后端代码变更风险分析与审查系统（项目代号 `Prisk-System`） |
| 阶段定位 | 三轴正交规则体系、`PackManifest` 插件化骨架、FastAPI 现代拼装全栈规则包（4 包 21 规则）、3 仓 240 PR 公开实证（含 120 PR 零介入样本外盲测）、五模块交互展示面与 48 条双栈演示样本 |
| 状态 | Frozen / Release Closure |
| 阶段蓝图 | [v2.2 演进蓝图](v2.2-blueprint.md) |
| 归档任务 | Task 056–066（含收工归档任务本身），归档于 [tasks/](tasks/) |
| 演示截图 | [assets/](assets/)（8 张 PNG，基于生产构建与内置 48 条双栈展示样本在 `1280×720` 桌面视口实测截取，输出 `1024×576`） |

本目录冻结归档 Prisk-System `v2.2.0` 的全部插件化架构升级、FastAPI 生态扩展、双范式实证评估、五模块前端展示优化与版本发布收工记录。阶段蓝图与 Task `056`–`066` 一并迁入本目录同步冻结；冻结后不回写新行为，后续任务在 `docs/tasks/` 中新建（下一个编号 **`067`**）。

> **四类资产物理区分说明**：本版本演示与截图基于随仓内置的 **48 条双栈展示样本**（36 条 Django/DRF + 12 条 Apache-2.0 FastAPI，[`backend/data/samples/drf-samples.jsonl.gz`](../../../backend/data/samples/README.md)）；正式公开实证语料为物理隔离的 **DRF 3 仓 240 PR**（[`docs/evaluation/formal-v2.0/`](../../evaluation/formal-v2.0/README.md)）与 **FastAPI 3 仓 240 PR**（含 `mealie-recipes/mealie` 120 PR 零介入样本外盲测永久固化快照，[`docs/evaluation/formal-v2.2/`](../../evaluation/formal-v2.2/README.md)）；自有 Monorepo 真实试跑案例（`Zhang-huanzhi/EiheiZone` 30 笔提交）单独隔离于 `formal-v2.2/dogfooding/`，四者互不混用统计。

---

## 一、 版本核心成果

1. **三轴正交规则体系与 `PackManifest` 插件化骨架（Task 056–058）**：
   - `rule-registry.v2` 引入风险语义轴（`domain` + `quality_attr` + `breaking_impact`）、技术归属轴（`language` + `pack` + `requires`）与策略执行轴，保留既定 `rule_id` 永不重命名；
   - 将规则目录重构为严格零反向依赖的 `domain/rules/core/` 与 `domain/rules/packs/`，统一 `CollectorBatchResult` 与 `GatekeeperHook`，消除核心引擎与门禁中的框架硬编码，并通过 `dummy_pack` 插件契约与 AST 架构守卫；
   - 落地框架无关的零配置栈探测器（支持 Monorepo 深度 ≤ 2 依赖清单与无清单 `import_markers` 兜底）、声明式 `PresetSelector`、`config.snapshot.v3` 与 `v2.1.0` `legacy_v2_digest` 零漂移投影，确立 `excluded_by_stack` / `disabled` / `Unanalyzed`（双层）/ `Hit·NotFound` 四层状态守恒。
2. **工作流瘦身与 L0–L3 分级校验体系（Task 059、062）**：
   - 任务模板精简为四节两段式，建立硬性开工门禁与轻量 ADR 触发原则；确立 L0–L3 分级验证门槛，消除重复执行。
3. **FastAPI 现代拼装全栈 4 个新规则包（Task 060–061）**：
   - 在 **6 个核心引擎与评分文件 0 行改动** 的硬门禁下，补充语言级通用 Python AST 摘要与 Pydantic/SQLAlchemy 跨文件基类解析，接入 `fastapi`（7 条 + `auth.fastapi_auth_dependency_removed` Gatekeeper）、`pydantic`（5 条）、`sqlalchemy`（5 条）与 `alembic`（4 条 + `data.alembic_destructive_migration` Gatekeeper）共 **21 条规则**；
   - 全库扩展至 **8 个规则包 / 57 条活跃规则 / 5 条 Gatekeeper**，闭集黄金基准由 `118 / 118` 扩至 **`183 / 183`（100%）**，既有 DRF `118 / 118` 与 4 套预设兼容指纹零漂移。
4. **双范式独立实证、第三仓零介入盲测与自有项目试跑（Task 063–064）**：
   - 在隔离目录 `docs/evaluation/formal-v2.2/` 完成 `Netflix/dispatch`（60 PR）+ `polarsource/polar`（60 PR）双仓收敛（12 项通用修复使总告警压降 **−57.0%**、`missing_framework_context` 压降 **−55.5%**）及 `mealie-recipes/mealie`（120 PR）**零介入样本外盲测**（`120/120` 6-Pack 识别、0 误启用、风险分均值 `11.82` 与 DRF 基线 `11.72` 接近；随后 5 项通用增强使 `missing_framework_context` 压降 **−73.9%**、`unsupported_structure_details` 压降 **−84.6%**）；
   - 形成与 DRF（240 PR）体量严格对称的 **FastAPI 3 仓 240 PR** 公开实证（`240/240` OK、0 `django`/`drf` 误启用、`240/240` 四层守恒、21 条新规则中 **18 条** 经真实切片晋升 `validated`，全库 **`52 validated / 5 implemented`**），并物理隔离完成 `EiheiZone`（30 笔提交）Monorepo 试跑。
5. **五模块展示面、渐进式披露、线索降噪与 48 条双栈演示样本（Task 062、064、065）**：
   - 顶层导航升级为五模块（新增由单源静态快照驱动的 **「实证验证」** 模块，与规则知识库双向联动），知识库补齐规则包 / 质量属性 / 破坏性影响三轴正交筛选与结构化中文依据外链；
   - 将 `code.deep_control_flow` 收敛为文件内作用域级聚合、升级代码审查线索步进为 Gatekeeper 优先排序、全站重构为渐进式披露，并将随仓演示样本包扩充至 **48 条双栈 PR**（36 条 Django/DRF + 12 条 Apache-2.0 FastAPI），支持跨技术栈无损切换。
6. **版本统一升至 `2.2.0`、多包规则手册刷新与生产截图归档（Task 066）**：
   - 前后端清单、锁文件、`APP_VERSION`、`/api/v1/health`、CLI 文案、OpenAPI 描述与多包规则参考手册统一升至 **`2.2.0`**；完成生产构建 `1280×720` 桌面视口下 8 张演示截图（`1024×576` PNG）实测留存及全仓活跃文档同步。

---

## 二、 演示截图索引（48 条内置双栈样本，生产构建 `1280×720` 视口 / `1024×576` PNG）

| 截图 | 对应视图 / 案例 | 验收要点 |
| :--- | :--- | :--- |
| [`assets/01-intro.png`](assets/01-intro.png) | `/?view=intro`（系统介绍） | 正式品牌名、五模块单行顶栏、`Dispatch #2800` 实时预览（`76/100`）、`57` 规则 / `48` 案例与四步端到端原理 |
| [`assets/02-rule-kb-fastapi.png`](assets/02-rule-kb-fastapi.png) | `/?view=kb&rule=data.alembic_destructive_migration` | 8 规则包 / 6 关注域 / 三轴正交筛选矩阵齐平、`data.alembic_destructive_migration` 卡片与复核建议 |
| [`assets/03-scoring-model.png`](assets/03-scoring-model.png) | `/?view=scoring`（评分模型与策略） | 3 专题 Tab、指数饱和映射公式与纯 SVG 曲线（`k=12`）及试算落点（`W=9 → 53分 · 红线抬升`） |
| [`assets/04-evaluation-overview.png`](assets/04-evaluation-overview.png) | `/?view=evaluation`（实证验证） | 新增第 5 顶层模块、4 张精简 KPI 卡片、4 专题 Tab、四阶段误报收敛与 `mealie` 120 PR 独立仓表现 |
| [`assets/05-workbench-launcher.png`](assets/05-workbench-launcher.png) | `/?view=workbench`（审查入口） | 本地 Git 仓库入口 + 48 条双栈开源 PR 入口（5 仓分布条）与 4 张双栈精选案例速览卡片 |
| [`assets/06-workbench-fastapi-2800-overview.png`](assets/06-workbench-fastapi-2800-overview.png) | `/?view=workbench&pr=2800` | FastAPI `Netflix/dispatch #2800`：`76/100` 优先复核 + 红线、自动激活 6 规则包（34 条）/ 跳过 23 条 DRF 规则、未覆盖依赖胶囊 |
| [`assets/07-workbench-fastapi-2800-code.png`](assets/07-workbench-fastapi-2800-code.png) | `#2800` 点击「定位首条高危证据」 | 高危 Gatekeeper 优先步进 `1/7`、独立代码滚动区、Alembic 迁移 `L150` `op.drop_column` 高亮与行内批注卡 |
| [`assets/08-workbench-drf-4188-overview.png`](assets/08-workbench-drf-4188-overview.png) | `/?view=workbench&pr=4188` | DRF `DefectDojo #4188`：`71/100` 优先复核 + 红线、激活 4 包（36 条）/ 跳过 21 条、`code.deep_control_flow` 作用域聚合（`×6`）与双层覆盖拆解 |

---

## 三、 归档任务索引（Task 056–066）

| 任务 | 标题 | 分支 | 状态 | 目标版本 |
| :---: | :--- | :--- | :---: | :---: |
| 056 | [v2.2.0 演进蓝图制定（三轴正交规则体系、Rule Pack 与 FastAPI 全栈）](tasks/056-v22-blueprint.md) | `docs/056-v22-blueprint` | Accepted | v2.2.0 |
| 057 | [PackRegistry、Core/Packs 拆分与 rule-registry.v2 骨架重塑](tasks/057-pack-registry-and-core-split.md) | `refactor/057-pack-registry-and-core-split` | Accepted | v2.2.0 |
| 058 | [零配置栈探测器、声明式 PresetSelector 与 config.snapshot.v3 双轨兼容](tasks/058-stack-detector-and-preset-selectors.md) | `feat/058-stack-detector-and-preset-selectors` | Accepted | v2.2.0 |
| 059 | [精简任务工作流（四节两段式）、轻量 ADR 机制与 v2.2 蓝图排期顺延](tasks/059-streamline-task-and-adr-workflow.md) | `docs/059-streamline-task-and-adr-workflow` | Accepted | v2.2.0 |
| 060 | [新增 fastapi 与 pydantic 规则包及共享 Python AST 语法摘要扩展](tasks/060-fastapi-and-pydantic-packs.md) | `feat/060-fastapi-and-pydantic-packs` | Accepted | v2.2.0 |
| 061 | [新增 sqlalchemy 与 alembic 规则包及数据迁移层支持](tasks/061-sqlalchemy-and-alembic-packs.md) | `feat/061-sqlalchemy-and-alembic-packs` | Accepted | v2.2.0 |
| 062 | [规则知识库三轴正交筛选、工作台栈透明化与 OpenAPI/前端契约刷新](tasks/062-kb-pack-filters-and-ui-transparency.md) | `feat/062-kb-pack-filters-and-ui-transparency` | Accepted | v2.2.0 |
| 063 | [公开 FastAPI 开源仓独立实证与 eiheizone 真实项目试跑](tasks/063-public-fastapi-evaluation-and-dogfooding.md) | `exp/063-public-fastapi-evaluation-and-dogfooding` | Accepted | v2.2.0 |
| 064 | [FastAPI 第三仓样本外盲测增强与前端实证验证模块](tasks/064-fastapi-heldout-eval-and-validation-view.md) | `feat/064-fastapi-heldout-eval-and-validation-view` | Accepted | v2.2.0 |
| 065 | [工作台可读性打磨与高频线索聚合收敛](tasks/065-ux-clarity-and-finding-triage.md) | `fix/065-ux-clarity-and-finding-triage` | Accepted | v2.2.0 |
| 066 | [v2.2.0 展示验收、版本升级与冻结归档](tasks/066-v22-acceptance-and-archive.md) | `docs/066-v22-acceptance-and-archive` | Accepted | v2.2.0 |

核心基线指标、预设指纹表与资产区分说明见 [v2.2.0 基线摘要](00-baseline-summary.md)。
