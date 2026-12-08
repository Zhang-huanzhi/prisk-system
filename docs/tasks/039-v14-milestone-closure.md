---
task_id: "039"
target_version: "v1.4.0"
title: "v1.4 阶段里程碑冻结归档与全仓文档对齐"
status: "Accepted"
branch: "docs/039-v14-milestone-closure"
date: "2026-12-08"
---

# 039：v1.4 阶段里程碑冻结归档与全仓文档对齐

## 1. 背景与目标

在已完成并合并至 `main` 的 Task `031`–`038` 基础上，Prisk-System `v1.4.0` 阶段（规模型实证打靶与权重校准）的全部规划目标均已达成：
- Task `031`、`034` 建立了 136 条历史样本永久排除清单与 `eval_cli` 批跑基础设施，完成了四轨隔离真实 PR（Batch 1 = 76 条）的初次实证体检；
- Task `032`、`033` 确立了 [`ADR-0002`](../adr/0002-v14-pragmatic-validation-plan.md) 四步务实验证闭环，完成了 24 条研究规则的三方规范对齐与端到端闭集黄金验证集（`eval_cli golden-bench`）；
- Task `035` 完成了高噪规则治理（默认禁用 `code.global_mutable_state`）、4 套场景预设默认权重校准固化（告别全 0 过渡基线）、Gatekeeper 单刀消融与 23 条活跃研究规则的 `validated` 晋升；
- Task `036` 修复了前端冻结 NetBox 样本加载入口，随仓交付 48 条真实 PR 离线交互体验样本包；
- Task `037` 将隔离实证样本扩至 152 条（Batch 1 定标 76 + Batch 2 未见盲测 76），完成了分布形态检验、样本外稳健性、±1 权重扰动与客观系统评估报告；
- Task `038` 修复了 152 条试跑中暴露的两处具体误报（测试夹具硬编码凭据与 `ManyToManyField` / squashed migration 非空约束），同步刷新黄金集（`79 / 79`）与 152 条离线评估报告。

本任务为 `v1.4.0` 内部阶段里程碑收工归档（Stage Closure），目标如下：
1. 建立 `docs/versions/v1.4.0/` 冻结归档，迁入 Task `030`–`038` 任务记录与闭环后的 `v1.4-entry.md`；
2. 对齐根 `README.md`、`docs/architecture.md`、`docs/README.md`、`docs/operations.md`、`docs/evaluation/formal-v1.4/README.md`、`docs/standards/`、`docs/adr/` 与 `AGENTS.md`，消除滞后表述与文档断链；
3. 更新活动任务工作区 `docs/tasks/README.md`，将下一个未使用任务编号推进至 `040`。

## 2. 范围与边界

### 纳入范围

1. **v1.4.0 阶段冻结归档**：建立 [`docs/versions/v1.4.0/`](../versions/v1.4.0/README.md)，新增 `README.md`、`00-baseline-summary.md`，迁入并闭环 [`v1.4-entry.md`](../versions/v1.4.0/v1.4-entry.md)，迁入 `tasks/030..038`，更新 [`docs/versions/README.md`](../versions/README.md)。
2. **活动任务工作区更新**：新增本任务记录 `docs/tasks/039-v14-milestone-closure.md`，更新 [`docs/tasks/README.md`](README.md)（登记 `v1.4.0` 归档，推进下一编号至 `040`）。原定 `v1.1.0`–`v1.4.0` 路线图已全部闭环，本任务不新建未规划的 `v1.5-entry.md`。
3. **全仓活跃文档与链接对齐**：
   - 更新根 [`README.md`](../../README.md)、[`docs/architecture.md`](../architecture.md)、[`docs/README.md`](../README.md)、[`docs/operations.md`](../operations.md)、[`docs/evaluation/formal-v1.4/README.md`](../evaluation/formal-v1.4/README.md) 与 [`AGENTS.md`](../../AGENTS.md)；
   - 更新 [`docs/standards/document-structure.md`](../standards/document-structure.md)、[`docs/standards/branching-and-tasks.md`](../standards/branching-and-tasks.md)，并修复 [`docs/standards/development-process.md`](../standards/development-process.md)、[`docs/standards/README.md`](../standards/README.md) 及 [`docs/adr/`](../adr/README.md) 中指向已归档任务的相对链接。

### 不做事项（技术边界）

- 不改动 `backend/`、`frontend/` 下的运行时源码、CLI 实现、测试套件或交互样本数据。
- 不改动 `backend/data/rules/rule-registry.json` 与 `docs/rules/` 下的规则卡片和历史研究文档（维持 `23 validated / 1 implemented / 5 draft` 与自动化测试断言不变）。
- 不改动 `docs/blueprint.md` 规格原文、`docs/versions/v1.0.0/`–`v1.3.0/` 历史冻结目录以及 `docs/evaluation/formal-v1.4/runs/` 下的实证数据与报告文件。

## 3. 技术方案与契约设计

### 核心方案

- **冻结目录迁移**：沿用 Task `030`（v1.3.0 归档）模式，使用 `git mv` 将 `030`–`038` 原样迁入 `docs/versions/v1.4.0/tasks/`，遵循冻结文本原则不篡改历史任务正文；Task `030` 作为跨阶段衔接记录一并归入，保持 `001`–`038` 连续可追溯。
- **全仓口径一致性**：将根 `README.md`、`docs/architecture.md`、`docs/README.md` 与 `docs/versions/v1.4.0/00-baseline-summary.md` 的所有工程与实证指标统一对齐到当前主干基线（29 条运行时规则、23 条 `validated` / 1 条 `implemented` / 5 条 `draft`、4 套校准预设与 `config_digest=f985c64093ce8ca9`、`eval_cli golden-bench` `79 / 79`、152 条实证基线、48 条冻结 NetBox 体验样本、238 项后端测试）。
- **活跃文档零断链**：同步更新 `docs/adr/` 中对 Task `032`/`033` 的引用路径，以及 `docs/standards/` 中指向旧归档任务 `008` 与新归档任务 `039` 的引用路径。

### 契约与兼容性

- **阶段 Schema 与接口**：纯文档归档与对齐任务，不涉及 `stage03`–`stage08` Schema、`config.snapshot.v1`、CLI 或 HTTP API 行为变化。
- **评分与权重基线**：`balanced`（`f985c64093ce8ca9`）、其余 3 套校准预设及 `legacy_baseline`（`maximum_points=10`）均保持不变。
- **历史快照兼容**：`backend/data/demo/`、`backend/data/netbox-samples/` 与既有冻结目录保持零改动。

## 4. 交付物与改动清单

### 改动文件

- **v1.4.0 阶段冻结归档**：
  - 新增 [`docs/versions/v1.4.0/README.md`](../versions/v1.4.0/README.md)、[`00-baseline-summary.md`](../versions/v1.4.0/00-baseline-summary.md)；
  - 迁入并闭环 [`docs/versions/v1.4.0/v1.4-entry.md`](../versions/v1.4.0/v1.4-entry.md)；
  - 迁入归档任务 [`docs/versions/v1.4.0/tasks/030..038`](../versions/v1.4.0/tasks/)；
  - 更新 [`docs/versions/README.md`](../versions/README.md)。
- **活动任务工作区**：
  - 新增 [`docs/tasks/039-v14-milestone-closure.md`](039-v14-milestone-closure.md)（本文件）；
  - 更新 [`docs/tasks/README.md`](README.md)。
- **全仓工程文档、评估说明与规范**：
  - 更新根 [`README.md`](../../README.md)、[`AGENTS.md`](../../AGENTS.md)；
  - 更新 [`docs/architecture.md`](../architecture.md)、[`docs/README.md`](../README.md)、[`docs/operations.md`](../operations.md)、[`docs/evaluation/formal-v1.4/README.md`](../evaluation/formal-v1.4/README.md)；
  - 更新 [`docs/standards/document-structure.md`](../standards/document-structure.md)、[`docs/standards/branching-and-tasks.md`](../standards/branching-and-tasks.md)、[`docs/standards/development-process.md`](../standards/development-process.md)、[`docs/standards/README.md`](../standards/README.md)；
  - 更新 [`docs/adr/README.md`](../adr/README.md)、[`docs/adr/0001-v14-validation-strategy.md`](../adr/0001-v14-validation-strategy.md)、[`docs/adr/0002-v14-pragmatic-validation-plan.md`](../adr/0002-v14-pragmatic-validation-plan.md)。

## 5. 验证与验收

### 验收要点

- `docs/versions/v1.4.0/` 完整包含 `README.md`、`00-baseline-summary.md`、`v1.4-entry.md` 与 `tasks/030..038`。
- `docs/tasks/README.md` 与 `docs/standards/branching-and-tasks.md` 准确登记 `030`–`038` 已归档且下一个未使用编号为 `040`。
- 根 `README.md`、`docs/architecture.md`、`docs/README.md`、`docs/operations.md`、`docs/evaluation/formal-v1.4/README.md` 与当前主干实现一致。
- 活跃文档（含 `docs/versions/v1.4.0/` 顶层文档、`docs/tasks/`、`docs/standards/`、`docs/adr/`、`docs/evaluation/formal-v1.4/`、`docs/architecture.md`、`docs/README.md`、`docs/operations.md`、`README.md`、`AGENTS.md`）相对链接零断链。
- 后端全量测试、前端 Lint/TypeCheck、`git diff --check` 全部通过。

### 执行检查

- **后端测试**：`backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend`（`Ran 238 tests`，`OK`，含 `golden-bench` `79 / 79` 全部通过）
- **前端检查**：
  - `npm --prefix frontend run lint`（ESLint 零错误、零警告通过）
  - `npm --prefix frontend run typecheck`（`tsc --noEmit` 零错误通过）
- **格式与链接检查**：
  - `git diff --check`（通过，无空白或格式错误）
  - 活跃文档与 `docs/versions/v1.4.0/` 顶层文档相对链接校验（`33` 份文件，`0` 断链）

## 6. 已知限制与残余风险

- **单文件静态分析与实证边界**：`v1.4.0` 冻结基线仍保留 [`system-evaluation-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md) 第 7 节记录的 4 项边界（9/24 研究规则在 152 条合并 PR 中零命中、NetBox 二次封装基类触发 `missing_framework_context`、大 PR 单规则重复 Finding 密度偏高、缺少全集人工缺陷真值与开发者盲测）。
- **延后草稿规则与高噪规则**：`data.django_transaction_boundary_changed`、`workflow.large_change_scope` 及 3 条无卡片预留项保持 `draft`；`code.global_mutable_state` 保持 `implemented` 并在默认校准预设中禁用。
