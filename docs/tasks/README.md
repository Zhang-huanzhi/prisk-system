# 活动任务工作区

本目录保存当前阶段尚未随里程碑冻结归档的活动任务记录、活动阶段蓝图与标准任务模板。

- **当前活动阶段蓝图**：[`v2.1-blueprint.md`](v2.1-blueprint.md)（`v2.1.0` 展示面演进规划；开发期暂存于本目录，随 `v2.1.0` 收工归档迁入 `docs/versions/v2.1.0/` 根目录）
- **最新冻结里程碑**：[`v2.0.0` 全栈重构、DRF 零配置解析与多仓实证闭环](../versions/v2.0.0/README.md)
- **标准任务模板**：[`_task-template.md`](_task-template.md)（模板文件以 `_` 开头，不占用三位任务编号）
- **历史归档任务**：
  - `v1.1.0` 阶段的 Task `001`–`018` 已归档至 [`docs/versions/v1.1.0/tasks/`](../versions/v1.1.0/tasks/)
  - `v1.2.0` 阶段的 Task `019`–`024` 已归档至 [`docs/versions/v1.2.0/tasks/`](../versions/v1.2.0/tasks/)
  - `v1.3.0` 阶段的 Task `025`–`029` 已归档至 [`docs/versions/v1.3.0/tasks/`](../versions/v1.3.0/tasks/)
  - `v1.4.0` 阶段的 Task `030`–`038` 已归档至 [`docs/versions/v1.4.0/tasks/`](../versions/v1.4.0/tasks/)
  - `v2.0.0` 阶段的 Task `039`–`046` 已归档至 [`docs/versions/v2.0.0/tasks/`](../versions/v2.0.0/tasks/)

---

## 1. 任务文档在项目中的定位

在 Prisk-System 中，每条任务文档（`docs/tasks/NNN-short-name.md`）承担三项职责：

1. **工程实施契约**：明确本次分支变更解决什么问题、技术边界在哪里、采用什么方案、改动了哪些文件、如何通过自动化验证。
2. **规则与三态引擎演进账本**：清晰记录规则生命周期（`draft → registered → implemented → validated`）、三态判定边界（`Hit / NotFound / Unanalyzed`）、数据 Schema（`prisk.*.v2`）及预设权重基线的变化。
3. **版本归档与可追溯记录**：在里程碑收工时直接迁入 `docs/versions/<version>/tasks/`，为架构演进与实证实验提供结构化事实记录。

---

## 2. 新建与维护流程

1. **确认编号**：在下方「当前活动任务表」中确认下一个未使用的三位任务编号（当前为 **055**）。任务编号跨版本全局唯一，不重编、不复用。
2. **复制模板**：复制 [`_task-template.md`](_task-template.md) 为 `docs/tasks/NNN-short-name.md`，并按 [`branching-and-tasks.md`](../standards/branching-and-tasks.md) 创建同名一对一分支 `<type>/NNN-short-name`（`<type>` 限 `feat`、`fix`、`docs`、`refactor`、`exp`、`chore`）。
3. **填写前言与正文**：
   - YAML 前言必填 `task_id`、`target_version`、`title`、`status`（`Proposed` / `In Progress` / `Accepted`）、`branch`、`date`。
   - 任务启动时填写 `1. 背景与目标`、`2. 范围与边界`、`3. 技术方案与契约设计`；实施与验证完成后补齐 `4. 交付物与改动清单`、`5. 验证与验收` 与 `6. 已知限制与残余风险`。
4. **登记索引与归档**：在本文件「当前活动任务表」中登记。同一任务目标下的后续提交与评审修复均复用同一编号与分支。自 `v2.1.0` 起，里程碑收工归档任务记录本身在收工分支中一并迁入对应 `docs/versions/<version>/tasks/` 同步冻结，活动阶段蓝图迁入 `docs/versions/<version>/` 根目录（`Task 047` 按已冻结目录不回写原则作为最后一条历史衔接任务留待 `v2.1.0` 收工时迁入）。

---

## 3. 不同类型任务的写作侧重

所有任务统一采用 [`_task-template.md`](_task-template.md) 的六节结构，并根据任务性质在 **第 3 节（技术方案与契约设计）** 与 **第 4 节（交付物与改动清单）** 中有所侧重：

| 任务类型 | 典型分支前缀 | 第 3 节（方案与契约）写作重点 | 第 4 节（交付物）写作重点 |
| :--- | :---: | :--- | :--- |
| **规则与检测器落地** | `feat/` | 用表格或结构化条目写明每条规则的 AST/Diff 触发闭集、`Hit / NotFound / Unanalyzed` 三态边界及缺口原因码；说明运行时规则总数、默认权重与 Gatekeeper 影响。 | 列出检测器模块、`rule-registry.json`、规则卡片、同步生成的规则手册，并保留 **「规则生命周期变更」** 表格。 |
| **系统架构与工作台演进** | `feat/` / `refactor/` | 说明模块分层职责、API/CLI 接口契约、`prisk.*.v2` Schema 演进，以及对内置样本包与 OpenAPI/TypeScript 契约的兼容性。 | 按后端（`domain/services/adapters/cli`）、前端组件与测试套件分类列出改动清单；不涉及规则晋升时删去生命周期表。 |
| **实验评估与文档规范** | `exp/` / `docs/` | 说明实证抽样协议与数据集隔离原则，或说明文档结构重构、手册自动生成与跨文档一致性对齐规则。 | 列出新增/重构的文档资产路径、归档迁移映射或校验脚本；不涉及规则状态变更时删去生命周期表。 |

### 写作规范与反模式

- **只写技术与研究事实**：正文聚焦代码、规则契约、数据 Schema 与验证数据。
- **剔除流程与编排套话**：`不做事项` 仅记录技术与业务排除项（如“不扫描第三方已安装包”、“不执行运行时污点追踪”），**不写**“不合并 PR、不删分支、不打 Tag”等日常协作流程语句。
- **不单设「验收说明」流程节**：任务状态仅通过 YAML 前言的 `status` 字段与活动任务表体现，不在正文末尾追加审批叙事段落。

---

## 4. 当前活动任务表

| 任务 | 目标版本 | 状态 | 分支 (`branch`) | 任务记录 |
| :---: | :---: | :---: | :--- | :--- |
| 047 | v2.0.0 | Accepted | `docs/047-v20-documentation-and-release-closure` | [v2.0.0 文档去历史化、DRF 规则手册生成与版本冻结归档](047-v20-documentation-and-release-closure.md) |
| 048 | v2.1.0 | Accepted | `feat/048-rule-card-metadata-api` | [后端规则卡片全量元数据接口扩展（含 v2.1 蓝图与归档规范完善）](048-rule-card-metadata-api.md) |
| 049 | v2.1.0 | Accepted | `feat/049-brand-navigation-and-intro` | [品牌统一、顶层导航与系统介绍页](049-brand-navigation-and-intro.md) |
| 050 | v2.1.0 | Accepted | `feat/050-rule-knowledge-base` | [独立规则知识库与完整规则卡片查阅](050-rule-knowledge-base.md) |
| 051 | v2.1.0 | Accepted | `feat/051-scoring-model-and-breakdown` | [评分模型可视化与单次报告算分透明化](051-scoring-model-and-breakdown.md) |
| 052 | v2.1.0 | Accepted | `feat/052-workbench-clarity-and-cases` | [工作台视觉降噪、精确用词与典型案例导览](052-workbench-clarity-and-cases.md) |
| 053 | v2.1.0 | Accepted | `feat/053-coverage-boundary-refinement` | [静态覆盖边界口径收紧与三态说明精准化](053-coverage-boundary-refinement.md) |
| 054 | v2.1.0 | Accepted | `feat/054-cross-module-usability-regression` | [跨模块演示与可用性回归](054-cross-module-usability-regression.md) |

> 下一个未使用的任务编号为 **055**。任何新变更均须基于 [`_task-template.md`](_task-template.md) 创建新编号任务并建立一对一分支。
