# 活动任务工作区

本目录保存当前阶段尚未随里程碑冻结归档的活动任务记录与标准任务模板。

- **最新冻结里程碑**：[`v2.1.0` 展示面与自解释体系升级](../versions/v2.1.0/README.md)（含 [v2.1 演进蓝图](../versions/v2.1.0/v2.1-blueprint.md) 与演示截图）
- **当前活动阶段蓝图**：[`v2.2.0` 演进蓝图（三轴正交规则体系、Rule Pack 插件化与 FastAPI 全栈）](v2.2-blueprint.md)
- **标准任务模板**：[`_task-template.md`](_task-template.md)（模板文件以 `_` 开头，不占用三位任务编号）
- **历史归档任务**：
  - `v1.1.0` 阶段的 Task `001`–`018` 已归档至 [`docs/versions/v1.1.0/tasks/`](../versions/v1.1.0/tasks/)
  - `v1.2.0` 阶段的 Task `019`–`024` 已归档至 [`docs/versions/v1.2.0/tasks/`](../versions/v1.2.0/tasks/)
  - `v1.3.0` 阶段的 Task `025`–`029` 已归档至 [`docs/versions/v1.3.0/tasks/`](../versions/v1.3.0/tasks/)
  - `v1.4.0` 阶段的 Task `030`–`038` 已归档至 [`docs/versions/v1.4.0/tasks/`](../versions/v1.4.0/tasks/)
  - `v2.0.0` 阶段的 Task `039`–`046` 已归档至 [`docs/versions/v2.0.0/tasks/`](../versions/v2.0.0/tasks/)
  - `v2.1.0` 阶段的 Task `047`（`v2.0.0` 最后衔接）及 Task `048`–`055` 已归档至 [`docs/versions/v2.1.0/tasks/`](../versions/v2.1.0/tasks/)

---

## 1. 任务文档在项目中的定位

在 Prisk-System 中，每条任务文档（`docs/tasks/NNN-short-name.md`）承担三项职责：

1. **工程实施契约**：明确本次分支变更解决什么问题、技术边界在哪里、采用什么方案、改动了哪些文件、如何通过自动化验证。
2. **规则与三态引擎演进账本**：清晰记录规则生命周期（`draft → registered → implemented → validated`）、三态判定边界（`Hit / NotFound / Unanalyzed`）、数据 Schema（`prisk.*.v2`）及预设权重基线的变化。
3. **版本归档与可追溯记录**：在里程碑收工时直接迁入 `docs/versions/<version>/tasks/`，为架构演进与实证实验提供结构化事实记录。

---

## 2. 新建与维护流程

1. **确认编号**：在下方「当前活动任务表」中确认下一个未使用的三位任务编号（当前为 **066**）。任务编号跨版本全局唯一，不重编、不复用。
2. **复制模板**：复制 [`_task-template.md`](_task-template.md) 为 `docs/tasks/NNN-short-name.md`，并按 [`branching-and-tasks.md`](../standards/branching-and-tasks.md) 创建同名一对一分支 `<type>/NNN-short-name`（`<type>` 限 `feat`、`fix`、`docs`、`refactor`、`exp`、`chore`）。
3. **两段式填写（开工门禁）**：
   - YAML 前言必填 `task_id`、`target_version`、`title`、`status`（`Proposed` / `In Progress` / `Accepted`）、`branch`、`date`。
   - **开工前**：先写第 1 节（`目标与边界`）与第 2 节（`关键设计与取舍`），随后**停下来等人工确认**后再改代码（已通过 `/plan` 批准或用户明确跳过确认的除外）。
   - **完工后**：补齐第 3 节（`验证与关键变更`）与第 4 节（`遗留与已知边界`），同步核对前两节是否有实现偏差。
4. **登记索引与归档**：在本文件「当前活动任务表」中登记。同一任务目标下的后续提交与评审修复均复用同一编号与分支。自 `v2.1.0` 起，里程碑收工归档任务记录本身在收工分支中一并迁入对应 `docs/versions/<version>/tasks/` 同步冻结，活动阶段蓝图迁入 `docs/versions/<version>/` 根目录。

---

## 3. 写作原则与侧重

所有任务统一采用 [`_task-template.md`](_task-template.md) 的**四节两段式**结构，按任务规模弹性伸缩（小修复 20–40 行即可，不凑字数）：

| 任务类型 | 典型分支前缀 | 第 2 节（关键设计与取舍）侧重 | 第 3 节（验证与关键变更）侧重 |
| :--- | :---: | :--- | :--- |
| **规则与 Rule Pack 落地** | `feat/` | 触发/排除闭集、三态边界与缺口原因码、权重与 Gatekeeper 影响及取舍理由。 | 列出核心检测器/Manifest 入口，保留「规则生命周期表」及黄金基准/单测命令结果。 |
| **系统架构与工作台演进** | `feat/` / `refactor/` | 模块边界不变量、API/Schema/预设兼容性，以及选 A 不选 B 的原因。 | 列出 2–5 个核心入口指针、实际跑过的检查命令，以及改动的既有测试与理由。 |
| **实验评估与文档规范** | `exp/` / `docs/` | 抽样与数据隔离协议，或规范瘦身与文档对齐原则。 | 列出核心资产入口与可复现核验命令；不涉及规则变更时删去规则表。 |

### 反模式（务必避免）

- **不罗列全量改动文件流水账**：具体改动文件以 Git 历史为准，正文只留核心入口指针与「既有测试改动理由」。
- **不写流程与编排套话**：`不做什么` 仅记录技术与产品边界，不写“不合并 PR、不删分支、不打 Tag”等协作常识。
- **不单设「验收说明」流程节**：任务状态仅通过 YAML 前言 `status` 与下方任务表体现，不追加审批叙事。
- **按改动范围验证、不堆砌无关检查**：纯文档任务不机械跑单测/构建；验证记录只列真正相关的检查，一次性核查直接写结论，不往正文粘贴冗长脚本。
- **第 4 节不绑死后续编号**：待承接事项按主题/模块写（无则删），避免临时插队导致编号过时。

---

## 4. 当前活动任务表

| 任务 | 目标版本 | 状态 | 分支 (`branch`) | 任务记录 |
| :---: | :---: | :---: | :--- | :--- |
| 056 | v2.2.0 | Accepted | `docs/056-v22-blueprint` | [v2.2.0 演进蓝图制定（三轴正交规则体系、Rule Pack 与 FastAPI 全栈）](056-v22-blueprint.md) |
| 057 | v2.2.0 | Accepted | `refactor/057-pack-registry-and-core-split` | [PackRegistry、Core/Packs 拆分与 rule-registry.v2 骨架重塑](057-pack-registry-and-core-split.md) |
| 058 | v2.2.0 | Accepted | `feat/058-stack-detector-and-preset-selectors` | [零配置栈探测器、声明式 PresetSelector 与 config.snapshot.v3 双轨兼容](058-stack-detector-and-preset-selectors.md) |
| 059 | v2.2.0 | Accepted | `docs/059-streamline-task-and-adr-workflow` | [精简任务工作流（四节两段式）、轻量 ADR 机制与 v2.2 蓝图排期顺延](059-streamline-task-and-adr-workflow.md) |
| 060 | v2.2.0 | Accepted | `feat/060-fastapi-and-pydantic-packs` | [新增 fastapi 与 pydantic 规则包及共享 Python AST 语法摘要扩展](060-fastapi-and-pydantic-packs.md) |
| 061 | v2.2.0 | Accepted | `feat/061-sqlalchemy-and-alembic-packs` | [新增 sqlalchemy 与 alembic 规则包及数据迁移层支持](061-sqlalchemy-and-alembic-packs.md) |
| 062 | v2.2.0 | Accepted | `feat/062-kb-pack-filters-and-ui-transparency` | [规则知识库三轴正交筛选、工作台栈透明化与 OpenAPI/前端契约刷新](062-kb-pack-filters-and-ui-transparency.md) |
| 063 | v2.2.0 | Accepted | `exp/063-public-fastapi-evaluation-and-dogfooding` | [公开 FastAPI 开源仓独立实证与 eiheizone 真实项目试跑](063-public-fastapi-evaluation-and-dogfooding.md) |
| 064 | v2.2.0 | Accepted | `feat/064-fastapi-heldout-eval-and-validation-view` | [FastAPI 第三仓样本外盲测增强与前端实证验证模块](064-fastapi-heldout-eval-and-validation-view.md) |
| 065 | v2.2.0 | Accepted | `fix/065-ux-clarity-and-finding-triage` | [工作台可读性打磨与高频线索聚合收敛](065-ux-clarity-and-finding-triage.md) |

> 下一个未使用的任务编号为 **066**。任何新变更均须基于 [`_task-template.md`](_task-template.md) 创建新编号任务并建立一对一分支。
