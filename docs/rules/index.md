# 规则知识库索引

本目录集中维护 Prisk-System 的 **规则参考手册**、规范化规则设计卡片以及框架基类解析规范。

- **主参考手册（推荐入口）**：[规则参考手册](README.md) — 由 `backend/scripts/generate_rules_manual.py` 直接基于运行时唯一数据源 `RuleRegistry`（`RuleSpec`）、`PackRegistry`（`PackManifest`）与 `PRESETS` 生成，涵盖全部 57 条活跃规则（8 个规则包：`52 validated / 5 implemented`，含 5 条 Gatekeeper）、4 套声明式场景预设权重与 5 条延后设计草稿。
- **元数据单一数据源**：
  - 结构化登记册：[backend/data/rules/rule-registry.json](../../backend/data/rules/rule-registry.json)（`rule-registry.v2` 三轴正交模型）
  - JSON Schema 契约：[docs/schemas/rule-metadata.schema.json](../schemas/rule-metadata.schema.json)
  - 目标概念边界：[核心蓝图](../blueprint.md)

## 规范与研究框架

- **卡片编写模板**：[规则说明卡片模板](rule-card-template.md)（`rule-registry.v2` 三轴正交分类与 12 项标准化检测定义）
- **基类解析规范**：[框架基类零配置解析规范](known-framework-bases.md)（Django / DRF / Pydantic / SQLAlchemy 原生分层闭集、零配置跨文件静态继承链追踪与可选 `.prisk.toml` 机制）
- **历史设计依据与责任矩阵**：
  - [结构可行性筛选](structural-feasibility.md)：局部 AST、有界框架上下文与延后跨文件/策略三分类研究记录
  - [责任矩阵](rule-responsibility-matrix.md)：文献依据与工程实证责任边界
  - [v1.1 卡片门槛决策](v1.1-card-gate-decision.md)：早期规则设计收口记录

## 卡片目录

历史物理目录沿用 `catalog/{code_smell,backend_contract,breaking_impact}/` 以保持 URL 稳定，运行时主分类统一由 `rule-registry.v2` 的三轴标签（`domain`、`quality_attr`、`breaking_impact`、`pack`）驱动：

- **通用代码异味与后端安全（`code_smell`）**：`catalog/code_smell/`（13 张活跃卡片，含 `python` 12 条 + `code.fastapi_blocking_call_in_async_route`，详见 [规则参考手册](README.md)）
- **框架契约（`backend_contract`）**：[框架契约规则卡片](catalog/backend_contract/README.md)（25 张活跃卡片，覆盖 Django / DRF / FastAPI / Pydantic / SQLAlchemy）
- **变更破坏冲击（`breaking_impact`）**：[变更破坏冲击规则卡片](catalog/breaking_impact/README.md)（19 张活跃卡片 + 2 张延后草稿卡片，覆盖 API / Schema 契约破坏、Django / SQLAlchemy / Alembic 迁移约束与测试协同）
