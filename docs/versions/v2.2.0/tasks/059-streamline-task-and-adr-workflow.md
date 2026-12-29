---
task_id: "059"
target_version: "v2.2.0"
title: "精简任务工作流（四节两段式）、轻量 ADR 机制与 v2.2 蓝图排期顺延"
status: "Accepted"
branch: "docs/059-streamline-task-and-adr-workflow"
date: "2026-12-24"
---

# 059：精简任务工作流（四节两段式）、轻量 ADR 机制与 v2.2 蓝图排期顺延

## 1. 目标与边界

此前任务文档采用六节结构且倾向在写完代码后罗列全量改动文件清单，导致人工阅读抓不住重点、维护偏重且容易出现事后总结偏差；同时 `docs/adr/` 因旧文档过重长期未被使用。本次改造通过**做减法 + 换时机**让任务文档人易读、AI 好接力，并在 `AGENTS.md` 确立硬性开工门禁与轻量 ADR 触发机制。

- **做什么**：
  - 将任务模板精简为「四节两段式」（开工前只写第 1–2 节经确认再改代码；完工后补第 3–4 节，砍掉全量文件流水账，按改动范围验证，第 4 节去编号化按主题留衔接）；
  - 在 `AGENTS.md` 加入开工门禁（Hard Stop）及按范围校验规则，并明确 `/plan` 免二次确认例外；
  - 新增半页纸（20–40 行）轻量 ADR 模板并确立极简触发标准；
  - 同步更新工程规范、`docs/tasks/README.md`，并将 [`v2.2-blueprint.md`](v2.2-blueprint.md) 后续未开工任务编号顺延至 `060`–`064`。
- **不做什么（技术边界）**：
  - 不修改任何 `backend/`、`frontend/` 源码、规则数据、`docs/schemas/` 或已冻结的 `docs/versions/`、`docs/evaluation/`；
  - 不回写已 `Accepted` 的历史任务 `056`–`058` 与既有 `ADR-0001` / `ADR-0002`；
  - 本次不硬凑新的 `ADR-0003`，待后续任务遇到真正易被推翻的架构分叉时按需新增。

## 2. 关键设计与取舍

- **核心不变量**：
  - 任务编号全局唯一与一任务一分支规范不变；YAML 前言 6 个必填字段不变；代码交付边界与里程碑归档规则不变。
  - 下一个未使用的活动任务编号更新为 **`060`**，`v2.2-blueprint.md` 后续规划批次顺延为 `060`–`064`。
- **关键取舍（Why）**：
  - **开工门禁写成硬禁止，而非软建议**：仅在规范里提一句“先写前两节”，Agent 仍容易一口气改完代码；升级为与“不自动 `git commit`”同级的禁止性红线（并豁免 `/plan` 已批准或用户明确跳过场景），才能稳定生效且不造成二次确认负担。
  - **砍掉全量文件清单与机械全量检查**：Git 历史永远比手写文件清单更准；文档仅留核心入口与「既有测试改动理由」，验证仅跑与本次改动真正相关的项（纯文档任务不机械跑单测、构建或规则手册检查）。
  - **第 4 节去编号化**：后续可能随时插队，写死“给任务 `060`”极易过时；改为按主题/模块写待承接事项（无则删）。
  - **ADR 极度克制**：90% 局部取舍留在任务第 2 节随版本归档；仅当后续新会话极易“好心改回去”的跨模块/长期契约拍板才抽成 20–40 行轻量 ADR。

## 3. 验证与关键变更

- **关键入口**：
  - 新四节两段式任务模板：[`docs/tasks/_task-template.md`](_task-template.md)
  - 轻量 ADR 模板与触发原则：[`docs/adr/_adr-template.md`](../adr/_adr-template.md)、[`docs/adr/README.md`](../adr/README.md)
  - 顺延后的 `v2.2` 蓝图排期：[`docs/tasks/v2.2-blueprint.md`](v2.2-blueprint.md#L414-L428)
  - 开工门禁与协作规范：[`AGENTS.md`](../../AGENTS.md)、[`docs/standards/branching-and-tasks.md`](../standards/branching-and-tasks.md)、[`docs/standards/development-process.md`](../standards/development-process.md)、[`docs/tasks/README.md`](README.md)
- **验证结果**（纯文档与规范改造，未触碰 `backend/`、`frontend/` 与 `docs/schemas/`，跳过代码测试与构建）：
  - 空白与格式：`git diff --check` → 通过（0 错误）
  - 边界隔离：`git diff --stat -- docs/versions docs/evaluation backend frontend docs/schemas` → 通过（空输出，零改动）
  - 链接与一致性核查：改动/新增 9 份文档相对链接全量校验零断链；全仓活动 `docs/` 扫描 0 处过时“六节”表述残留

## 4. 遗留与已知边界

- **待后续承接（按主题）**：
  - 后续开展 `v2.2` 新增规则包（FastAPI / Pydantic / SQLAlchemy / Alembic）时，开工按新模板先确认第 1–2 节，并继续守住核心引擎文件 0 行 diff 门禁。
- **已知边界**：已 `Accepted` 的历史任务 `056`–`058` 仍保留当时记录的旧规划编号，后续排期统一以 [`v2.2-blueprint.md`](v2.2-blueprint.md) 与 [`docs/tasks/README.md`](README.md) 为准。
