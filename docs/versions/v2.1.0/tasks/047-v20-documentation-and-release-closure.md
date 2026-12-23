---
task_id: "047"
target_version: "v2.0.0"
title: "v2.0.0 文档去历史化、DRF 规则手册生成与版本冻结归档"
status: "Accepted"
branch: "docs/047-v20-documentation-and-release-closure"
date: "2026-12-14"
---

# 047：v2.0.0 文档去历史化、DRF 规则手册生成与版本冻结归档

## 1. 背景与目标

前序 Task `040`–`046` 已完成 Prisk-System `v2.0.0` 的全部工程重构与实证复验：后端纯领域分层与 FastAPI `/api/v1` 标准化、开发者统一 CLI（`prisk check` / `prisk serve`）、前端模块化与 OpenAPI–TypeScript 契约同步、零配置跨文件 DRF 基类自动解析与可选 `.prisk.toml`、36 条活跃规则（`34 validated / 2 implemented`）、4 套 DRF 场景预设与 `exp_saturation_v1` 指数饱和标尺、240 条三仓隔离实证及 36 条多仓精选体验样本。

为使仓库具备对外清晰体面、3 分钟可上手的文档门面并完成 `v2.0.0` 冻结收工，本任务目标如下：
1. **彻底清除活动文档的历史叙事包袱**：将根 `README.md` 重写为英文 `v2.0.0` 门面，重写 `docs/architecture.md`、`docs/operations.md` 及 `backend/frontend` 子目录 README，突出 DRF 定位、零配置体验与 `prisk serve` / `prisk check` 日常及 CI 用法；
2. **产出与代码单一数据源同步的 DRF 规则参考手册**：新增确定性生成脚本 `backend/scripts/generate_rules_manual.py`（支持 `--check` 漂移检查），基于 `RuleSpec`（`DEFAULT_RULE_REGISTRY`）与 `PRESETS` 生成 `docs/rules/README.md`，取代过去按任务编号手工拼凑的旧看板，并在单元测试中纳入零漂移守卫；
3. **完成 `v2.0.0` 冻结归档与全量验证**：建立 `docs/versions/v2.0.0/` 冻结档案，沿用 `025`/`030` 惯例将 Task `039`–`046` 迁入 `docs/versions/v2.0.0/tasks/`，对齐全仓文档索引与规范并执行全栈回归验证。

## 2. 范围与边界

### 纳入范围

1. **规则手册自动生成与漂移守卫**：
   - 新增 [`backend/scripts/generate_rules_manual.py`](../../backend/scripts/generate_rules_manual.py)（基于 `RuleSpec`、`PRESETS` 与 `rule-registry.json` 延后草稿生成 `docs/rules/README.md`，支持 `--check`）；
   - 更新 [`docs/rules/README.md`](../rules/README.md)、[`docs/rules/index.md`](../rules/index.md) 与 [`docs/rules/catalog/backend_contract/README.md`](../rules/catalog/backend_contract/README.md)、[`docs/rules/catalog/breaking_impact/README.md`](../rules/catalog/breaking_impact/README.md)；
   - 更新 [`backend/tests/services/test_rule_registry.py`](../../backend/tests/services/test_rule_registry.py)（移除锁定旧 `011`/`015`/`016` 看板文案的两处过时断言，新增规则手册字节级零漂移守卫 `test_rules_manual_matches_generator`）。
2. **门面与工程文档重写**：
   - 重写英文根 [`README.md`](../../README.md)；
   - 重写中文 [`docs/architecture.md`](../architecture.md)、[`docs/operations.md`](../operations.md)、[`backend/README.md`](../../backend/README.md)、[`frontend/README.md`](../../frontend/README.md)。
3. **`v2.0.0` 冻结归档与全仓文档对齐**：
   - 新建 [`docs/versions/v2.0.0/README.md`](../versions/v2.0.0/README.md) 与 [`docs/versions/v2.0.0/00-baseline-summary.md`](../versions/v2.0.0/00-baseline-summary.md)；
   - 使用 `git mv` 将 Task `039`–`046` 原样迁入 [`docs/versions/v2.0.0/tasks/`](../versions/v2.0.0/tasks/)；
   - 更新 [`docs/versions/README.md`](../versions/README.md)、[`docs/README.md`](../README.md)、[`docs/evaluation/formal-v2.0/README.md`](../evaluation/formal-v2.0/README.md)、[`docs/tasks/README.md`](README.md)、[`docs/standards/branching-and-tasks.md`](../standards/branching-and-tasks.md)、[`docs/standards/document-structure.md`](../standards/document-structure.md)、[`docs/standards/development-process.md`](../standards/development-process.md) 与 [`AGENTS.md`](../../AGENTS.md)。

### 不做事项（技术边界）

- 不改动 `backend/prisk/` 与 `frontend/src/` 运行时源码、规则检测逻辑、预设权重、`rule-registry.json` 与 `backend/data/samples/drf-samples.jsonl.gz`；
- 不改动已冻结的 `docs/versions/v1.0.0/`–`v1.4.0/`、`docs/evaluation/pilot-v1.1/`、`docs/evaluation/formal-v1.4/` 以及 `docs/evaluation/formal-v2.0/datasets/` 与 `runs/` 下的实证数据；
- 不改动 `docs/blueprint.md` 原文与 38 张规范化规则卡片正文。

## 3. 技术方案与契约设计

### 核心方案

- **单一数据源规则手册生成（`generate_rules_manual.py`）**：
  - 参照 `backend/scripts/export_openapi.py` 的契约导出与 `--check` 模式，直接读取 `DEFAULT_RULE_REGISTRY.specs()`、`PRESETS` 与 `build_config_snapshot`，渲染预设标尺矩阵（含 16 位 SHA-256 `config_digest`）、六域 36 条活跃规则总览表（保留 ``[`<rule_id>`](catalog/<family>/<rule_id>.md) · `<lifecycle>` `` 卡片与生命周期徽标契约）、按域展开的规则参考详表（适用范围、触发条件、Gatekeeper 条件、可调参数、复核建议、边界与局限）以及 5 条延后研究草稿附录；
  - `test_rule_registry.py` 新增 `test_rules_manual_matches_generator`，在离线单元测试阶段强制校验 `docs/rules/README.md` 与代码零漂移。
- **文档语言与受众分层**：
  - 根 `README.md` 面向开源外部读者采用英文，聚焦 3 分钟上手路径（安装、`prisk check`、`prisk serve --with-frontend --open`、4 套预设、可选 `.prisk.toml` 与实证边界）；
  - `docs/` 下工程架构、运维手册、规则参考手册与冻结档案维持中文，与 `RuleSpec` / `rule-registry.json` 中文元数据保持一致，全面去除 `stage03..08`、早期批次编号与历史迁移叙事。
- **连续归档链条（Task `039`–`046`）**：
  - 遵循 `v1.3.0`（Task `025`）与 `v1.4.0`（Task `030`）先例，保持已冻结 `docs/versions/v1.4.0/` 不变，将衔接任务 `039` 连同 `040`–`046` 原样迁入 `docs/versions/v2.0.0/tasks/` 并在 `v2.0.0/README.md` 中注明衔接关系，使 `docs/tasks/` 仅保留当前收工任务 `047` 与 `_task-template.md`。

### 契约与兼容性

- **API / CLI / Schema 零变更**：`/api/v1/*` 12 个端点、`docs/schemas/openapi-v1.json`、`frontend/src/types/generated/openapi.ts`、`prisk check` / `prisk serve` 与 `config.snapshot.v2` 均保持零破坏性变更；
- **校验体系增强**：全仓回归校验链路新增 `backend/scripts/generate_rules_manual.py --check`，与 `export_openapi.py --check` 共同守卫文档与代码契约同步。

## 4. 交付物与改动清单

### 改动文件

- **规则手册生成与测试守卫**：
  - 新增 [`backend/scripts/generate_rules_manual.py`](../../backend/scripts/generate_rules_manual.py)
  - 重写 [`docs/rules/README.md`](../rules/README.md)（自动生成）、[`docs/rules/index.md`](../rules/index.md)、[`docs/rules/catalog/backend_contract/README.md`](../rules/catalog/backend_contract/README.md)、[`docs/rules/catalog/breaking_impact/README.md`](../rules/catalog/breaking_impact/README.md)
  - 更新 [`backend/tests/services/test_rule_registry.py`](../../backend/tests/services/test_rule_registry.py)
- **对外门面与核心工程文档**：
  - 重写 [`README.md`](../../README.md)（英文）、[`docs/architecture.md`](../architecture.md)、[`docs/operations.md`](../operations.md)、[`backend/README.md`](../../backend/README.md)、[`frontend/README.md`](../../frontend/README.md)
- **`v2.0.0` 冻结归档与全仓索引规范**：
  - 新增 [`docs/versions/v2.0.0/README.md`](../versions/v2.0.0/README.md)、[`docs/versions/v2.0.0/00-baseline-summary.md`](../versions/v2.0.0/00-baseline-summary.md)
  - 迁入归档任务 [`docs/versions/v2.0.0/tasks/039..046`](../versions/v2.0.0/tasks/)
  - 新增 [`docs/tasks/047-v20-documentation-and-release-closure.md`](047-v20-documentation-and-release-closure.md)（本文件）
  - 更新 [`docs/versions/README.md`](../versions/README.md)、[`docs/README.md`](../README.md)、[`docs/evaluation/formal-v2.0/README.md`](../evaluation/formal-v2.0/README.md)、[`docs/tasks/README.md`](README.md)、[`docs/standards/branching-and-tasks.md`](../standards/branching-and-tasks.md)、[`docs/standards/document-structure.md`](../standards/document-structure.md)、[`docs/standards/development-process.md`](../standards/development-process.md)、[`AGENTS.md`](../../AGENTS.md)

## 5. 验证与验收

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| DRF 规则手册零漂移检查 | `backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check` | **通过** |
| OpenAPI 契约零漂移检查 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | **通过** |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 260 tests` — **OK**（0 失败，0 错误） |
| 36 规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **118 / 118**（`pass_rate: 1.0`, `all_passed: true`） |
| 前端 OpenAPI 类型同步检查 | `npm --prefix frontend run check:types` | **通过** |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 前端生产构建 | `npm --prefix frontend run build` | **通过** |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |
| 活跃文档与 `v2.0.0` 归档相对链接校验 | 本地 Python 链接检查脚本 | **通过**（0 断链） |

## 6. 已知限制与残余风险

- **规则详表文案与登记册同步**：自动生成的 `docs/rules/README.md` 严格忠实于 `backend/data/rules/rule-registry.json` 与 `registry.py` 的元数据字段；其中个别早期规则的 `definition.target` / `limitations` 字段仍保留 `v1.1` 研究措辞，若需进一步精简需同步修订 `rule-registry.json` 与对应规则卡片并重新执行 `generate_rules_manual.py`。
- **文档语言分工**：根 `README.md` 为英文对外门面，`docs/` 下深度架构、运维与规则手册保持中文以与规则元数据一致；如未来面向纯英文开发者社区，可在后续任务中补充英文元数据字段或双语导出选项。
