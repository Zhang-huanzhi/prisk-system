# Prisk-System 文档中心

本目录保存 Prisk-System 的工程架构、使用运维手册、基于代码单一数据源生成的规则参考手册、开发规范、实验实证资产与各版本冻结归档。个人笔记、完整实验仓库克隆、API 缓存、本机凭证和临时文件不进入本仓库。

## 快速导航

- **面向新用户与日常研发**：
  - [英文根 README](../README.md)：3 分钟快速上手与系统全景
  - [本地运维与使用手册](operations.md)：环境初始化、`prisk serve` 五模块工作台演示动线、`prisk check` 用法、`.prisk.toml` 与全量校验
  - [规则参考手册](rules/README.md)：由 `RuleSpec`、`PackRegistry` 与 `PRESETS` 自动生成的 8 规则包 / 57 条活跃规则完整参考
- **面向架构与贡献者**：
  - [架构说明](architecture.md)：当前 `v2.2.0` 领域分层、`PackManifest` 插件骨架、13 个 `/api/v1` 契约与五模块前端展示架构
  - [核心蓝图](blueprint.md)：目标系统规格原语与远期边界（注意：蓝图中的机器学习与全仓跨函数数据流分析仍属远期目标，当前实现以 `architecture.md` 为准）
  - [框架基类零配置解析规范](rules/known-framework-bases.md)：Django / DRF / Pydantic / SQLAlchemy 原生闭集、零配置跨文件追踪与可选项目配置
  - [活动任务工作区](tasks/README.md) · [任务与分支规范](standards/branching-and-tasks.md) · [开发流程](standards/development-process.md)

## 版本冻结归档

- `v2.2.0`：三轴正交规则体系、`PackManifest` 插件化骨架、零配置栈探测、FastAPI 现代拼装全栈 4 个新规则包（8 包 57 规则 / 5 Gatekeeper）、FastAPI 3 仓 240 PR 公开实证（含 120 PR 零介入样本外盲测）与自有项目独立试跑、五模块展示面（新增「实证验证」）、48 条双栈演示样本、版本升至 `2.2.0` 与生产构建演示截图归档，归档于 [versions/v2.2.0/](versions/v2.2.0/README.md)。
- `v2.1.0`：四模块展示面与自解释体系升级（系统介绍、独立规则知识库、评分模型可视化、工作台降噪与典型案例、静态覆盖边界收紧、可用性回归、版本升至 `2.1.0` 与演示截图归档），归档于 [versions/v2.1.0/](versions/v2.1.0/README.md)。
- `v2.0.0`：DRF 零配置静态审查全栈重构、36 规则扩展、240 条多仓实证与规则手册收工，归档于 [versions/v2.0.0/](versions/v2.0.0/README.md)。
- `v1.4.0`：规模型实证打靶、高噪治理与默认权重校准，归档于 [versions/v1.4.0/](versions/v1.4.0/README.md)。
- `v1.3.0`：动态交互工作台、快照局部重跑与可复现审查报告，归档于 [versions/v1.3.0/](versions/v1.3.0/README.md)。
- `v1.2.0`：核心规则实现与三态引擎能力闭环，归档于 [versions/v1.2.0/](versions/v1.2.0/README.md)。
- `v1.1.0`：规则知识库卡片框架与先导摸底协议，归档于 [versions/v1.1.0/](versions/v1.1.0/README.md)。
- `v1.0.0`：早期调研与工程基线，归档于 [versions/v1.0.0/](versions/v1.0.0/README.md)。

## 文档分层

| 路径 | 职责 | 生命周期 |
| --- | --- | --- |
| `architecture.md` | 当前 `v2.2.0` 工程实现架构、插件边界、API 与五模块前端契约 | 随实现更新 |
| `operations.md` | 本地环境初始化、CLI / 五模块演示动线与 L0–L3 校验清单 | 持续更新 |
| `rules/README.md` | 基于 `RuleSpec` 与 `PackRegistry` 自动生成的 8 包 57 规则参考手册 | 代码同步生成 |
| `rules/` | 规则设计卡片、基类解析规范、卡片模板与研究参考 | 持续维护 |
| `schemas/` | `openapi-v1.json` 接口契约与 `rule-metadata.schema.json` 元数据 Schema | 契约守卫 |
| `blueprint.md` | 目标系统规格原文与远期边界 | 目标规格 |
| `standards/` | 文档结构、任务与分支、开发流程与演进大纲 | 持续更新 |
| `tasks/` | 当前活动任务与标准任务模板 | 活动 |
| `versions/` | 各里程碑冻结归档（`v1.0.0`–`v2.2.0`） | Frozen |
| `evaluation/formal-v2.2/` | `v2.2.0` 公开 FastAPI 3 仓 240 PR 实证（含 120 PR 零介入盲测）与 `EiheiZone` 独立试跑 | Frozen (`v2.2.0`) |
| `evaluation/formal-v2.0/` | `v2.0.0` 多 DRF 仓 240 条隔离 PR 实证、A/B 消融、稀缺规则探测与 36 条样本清单 | Frozen (`v2.0.0`) |
| `evaluation/formal-v1.4/` | `v1.4.0` 136 条永久排除清单、152 条跨仓评估报告与黄金基准记录 | Frozen (`v1.4.0`) |
| `evaluation/pilot-v1.1/` | 真实 PR 先导试点记录（永久排除出正式集） | Frozen (`v1.1.0`) |
| `adr/` | 长期架构决策记录 | 按需新增 |
