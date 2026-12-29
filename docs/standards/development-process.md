# Prisk-System 开发流程

| 适用版本 | v2.x |
| --- | --- |
| 状态 | Active |
| 更新时间 | 2026-12-29 |
| 任务 | [059](../versions/v2.2.0/tasks/059-streamline-task-and-adr-workflow.md)、[062](../versions/v2.2.0/tasks/062-kb-pack-filters-and-ui-transparency.md) |

## 迭代生命周期

每个变更，不论规模，都使用一条任务记录：`docs/tasks/NNN-short-name.md`。不存在可以不建任务的小改动例外。任务编号、状态、YAML 前言和分支形式以 [任务与分支](branching-and-tasks.md) 为准。

状态只使用 `Proposed`、`In Progress`、`Accepted`。任务不使用 `Archived`。任务文档基于标准模板 [`docs/tasks/_task-template.md`](../tasks/_task-template.md) 编写，采用**四节两段式结构**：开工前仅写第 1–2 节（目标与边界、关键设计与取舍）并等待人工确认后再改代码（已通过 `/plan` 批准或明确跳过的除外）；完工后补齐第 3–4 节（验证与关键变更、遗留与已知边界），仅列关键模块入口、既有测试改动理由与按范围执行的验证结果，不罗列全量改动文件清单。

同一目标的后续提交和评审修复继续使用同一条任务和同一条分支。

阶段里程碑或版本收工时，已完成任务（自 `v2.1.0` 起包含收工归档任务本身）归档至 `docs/versions/<version>/tasks/`，活动阶段蓝图迁入 `docs/versions/<version>/` 根目录。已冻结版本目录不回写新行为。

目标系统的规格原文是 [核心蓝图](../blueprint.md)。实现、测试和验收记录没有写明的能力，不回填成已经完成的功能。

## 分支与提交

从最新 `main` 创建一条与任务一对一的短期分支。类型和形式见 [任务与分支](branching-and-tasks.md)。代码、测试和受影响文档在同一分支完成。允许查看 status、diff 和 log；提交、推送、PR、合并和 tag 需要用户明确授权。

## 检查门槛

按实际改动范围执行对应级别的检查，不机械全跑无关测试或构建；同一改动中已运行全量 `unittest discover` 时，其内置的 `GoldenBenchmarkTests` 已完整执行闭集黄金基准，无需再重复运行 `eval_cli golden-bench`：

| 级别 | 适用改动范围 | 必跑检查 |
| :---: | :--- | :--- |
| **L0** | 纯文档、规范、任务记录 | `git diff --check`、相对链接与冻结目录边界核查 |
| **L1** | 前端 UI、OpenAPI / API 响应契约（未改动 AST、检测器或评分算法） | 后端：`export_openapi.py --check` + 受影响路由/服务/边界单测（如 `test_fastapi_routes`、`test_sample_service`、`test_architecture_boundaries`）<br/>前端：`node --test` + `check:types` + `lint` + `typecheck` + `build`<br/>通用：`git diff --check` |
| **L2** | 新增或修改单个 Rule Pack、规则卡片或局部后端模块 | 迭代期：目标规则包单测 + `test_architecture_boundaries` + `test_pack_plugin_contract` + `generate_rules_manual.py --check`<br/>交付前：全量 `unittest discover -s backend/tests -t backend`（已含黄金基准）+ `export_openapi.py --check` + `git diff --check` |
| **L3** | 改动共享 AST/基类解析/核心引擎/评分配置，或里程碑收工归档 | 规则手册与 OpenAPI 校验 + 后端全量 `unittest discover` + 前端全套（`node --test` / `check:types` / `lint` / `typecheck` / `build`）+ `git diff --check`；仅在需要单独导出基准 JSON/Markdown 报告或跳过全量单测时单独执行 `prisk.cli.eval_cli golden-bench` |

常用命令模板集中维护于 [`docs/operations.md`](../operations.md) 第 5 节。

公开 API、CLI、数据 Schema、分析输出或模块边界发生变化时，须在任务文档第 2 节记录兼容性；仅对易被后续会话推翻的跨模块/长期契约拍板另建 20–40 行轻量 ADR（参见 [`docs/adr/README.md`](../adr/README.md)）。

## 文件生命周期

- `backend/prisk/`、`backend/scripts/`、`backend/tests/`、`frontend/src/`：受版本控制的源码与守卫脚本；
- `docs/versions/<version>/`：验收后的冻结版本记录；若发现历史事实错误，先记录审查依据，再由维护者修正文档并保留变更记录；
- `docs/tasks/`：未完成任务、活动阶段蓝图与标准模板；
- `docs/standards/`：文档结构、任务与分支、开发流程和推进大纲；
- `docs/blueprint.md`：目标系统规格原文；
- `docs/adr/`：长期有效的架构决策；
- `.venv/`、缓存、`node_modules/`、`.next/` 和测试临时目录：本地生成内容，不纳入 Git。

文件迁移时同步更新 README 和相对链接。冻结版本只保留经筛选、脱敏且可复核的必要阶段产物；完整实验仓库、API 缓存和本机秘密不迁入代码仓库。

## 版本发布

版本 README 只写实际完成和验证的事实。所有检查通过并完成发布提交后，由维护者在确认提交上创建对应版本 Git Tag。
