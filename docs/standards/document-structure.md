# 文档结构

| 适用版本 | v2.x |
| --- | --- |
| 状态 | Active |
| 任务 | [066](../versions/v2.2.0/tasks/066-v22-acceptance-and-archive.md) |
| 分支 | `docs/066-v22-acceptance-and-archive` |

## 目录分工

| 路径 | 职责 |
| --- | --- |
| `README.md` | 英文对外门面与 3 分钟快速上手指南 |
| `docs/README.md` | 中文文档总入口与全景索引 |
| `docs/blueprint.md` | 目标系统规格原文（远期基准规格） |
| `docs/architecture.md` | 当前 `v2.2.0` 工程实现架构、插件边界与契约说明 |
| `docs/operations.md` | 本地环境初始化、`prisk serve` 五模块演示动线/`prisk check` 与 L0–L3 验证指引 |
| `docs/standards/` | 文档结构、任务与分支、开发流程及推进大纲 |
| `docs/tasks/` | 当前活动任务、活动阶段蓝图与标准任务模板 |
| `docs/evaluation/pilot-v1.1/` | 真实 PR 先导试点协议与 16 条样本摸底（永久排除出正式集） |
| `docs/evaluation/formal-v1.4/` | `v1.4.0` 正式实证协议、136 条永久排除清单与 152 条跨仓评估报告（随 `v1.4.0` 冻结） |
| `docs/evaluation/formal-v2.0/` | `v2.0.0` 多 DRF 仓 240 条隔离 PR 实证、A/B 消融、稀缺规则探测与 36 条精选样本清单（随 `v2.0.0` 冻结） |
| `docs/evaluation/formal-v2.2/` | `v2.2.0` 公开 FastAPI 3 仓 240 条隔离 PR 实证（含 `mealie` 120 条零介入盲测）与 `EiheiZone` 独立试跑（随 `v2.2.0` 冻结） |
| `docs/versions/` | 已冻结归档的阶段与发布版本（`v1.0.0/`, `v1.1.0/`, `v1.2.0/`, `v1.3.0/`, `v1.4.0/`, `v2.0.0/`, `v2.1.0/`, `v2.2.0/`） |
| `docs/rules/` | 基于 `RuleSpec` 与 `PackRegistry` 自动生成的规则参考手册（`README.md`）、规则卡片、基类解析规范与研究参考 |
| `docs/schemas/` | FastAPI OpenAPI 契约（`openapi-v1.json`）与规则元数据 JSON Schema（`rule-metadata.schema.json`） |
| `docs/assets/` | 研究资产目录 |
| `docs/adr/` | 长期架构决策记录 |

## 版本目录规范

- 只为已经完成并冻结归档的里程碑建立 `docs/versions/<version>/`。
- 仓库现有归档目录：
  - `docs/versions/v1.0.0/`：阶段 01–08 的调研与工程基线产物；
  - `docs/versions/v1.1.0/`：规则知识库全集、结构可行性筛选、真实 PR 先导协议及 Task `001`–`018` 归档任务；
  - `docs/versions/v1.2.0/`：核心规则实现、三态引擎闭环、任务模板规范及 Task `019`–`024` 归档任务；
  - `docs/versions/v1.3.0/`：动态交互工作台、快照局部重跑、可复现审查报告固化、GitHub Primer 审查视图重构及 Task `025`–`029` 归档任务；
  - `docs/versions/v1.4.0/`：规模型实证打靶、高噪治理、默认权重校准、23 条规则 `validated` 晋升及 Task `030`–`038` 归档任务；
  - `docs/versions/v2.0.0/`：全栈去历史化与 FastAPI `/api/v1`、开发者 CLI、零配置 DRF 基类解析、36 条活跃规则与 4 套 DRF 预设、240 条多仓实证、36 条精选样本包、自动生成规则手册及 Task `039`–`046` 归档任务；
  - `docs/versions/v2.1.0/`：全量规则卡片元数据 API（13 个端点）、统一品牌与四模块顶层导航、规则知识库、评分模型与算分明细、工作台视觉降噪与典型案例导览、静态覆盖边界收紧与 `Unanalyzed` 分层、跨模块可用性回归、版本升至 `2.1.0`、`v2.1-blueprint.md`、`assets/` 演示截图及 Task `047`–`055` 归档任务；
  - `docs/versions/v2.2.0/`：三轴正交规则体系（`rule-registry.v2`）与 `PackManifest` 插件化骨架、零配置栈探测与声明式 `PresetSelector`、`config.snapshot.v3` 与 `v2.1.0` 兼容指纹、FastAPI 现代拼装全栈 4 个新规则包（8 包 57 规则 / 5 Gatekeeper / `183/183` 黄金基准）、FastAPI 3 仓 240 PR 公开实证（含 120 PR 零介入盲测）与 `EiheiZone` 独立试跑、五模块前端（新增「实证验证」）与渐进式披露、48 条双栈演示样本、版本升至 `2.2.0`、`v2.2-blueprint.md`、`assets/` 演示截图及 Task `056`–`066` 归档任务。
- 对应阶段收工归档后，已完成的任务记录（自 `v2.1.0` 起包含收工归档任务本身）迁入对应的 `docs/versions/<version>/tasks/`，活动阶段蓝图迁入 `docs/versions/<version>/` 根目录；活动工作区 `docs/tasks/` 仅保留当前活动任务、活动阶段蓝图与标准模板。

## 冻结文本原则

- 已归档目录中的历史阶段记录保持原貌，不因后续演进而频繁改写历史结论。
- 当前系统功能以 `docs/architecture.md`、`docs/rules/README.md` 与主干代码为准。
