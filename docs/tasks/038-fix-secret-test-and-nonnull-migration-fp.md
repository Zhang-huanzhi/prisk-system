---
task_id: "038"
target_version: "v1.4.0"
title: "v1.4.0 修复硬编码凭据测试夹具误报与非空约束特殊迁移误报"
status: "Accepted"
branch: "fix/038-fix-secret-test-and-nonnull-migration-fp"
date: "2026-12-08"
---

# Task 038：v1.4.0 修复硬编码凭据测试夹具误报与非空约束特殊迁移误报

## 1. 背景与目标

Task `037` 在 152 条隔离真实 PR 实证中发现两处明确的检测器边界误报：

1. `code.hardcoded_secret` 命中了测试文件中的假密钥夹具（`saleor/saleor#10097` 的 `saleor/plugins/webhook/tests/test_webhook_protocols.py` 与 `saleor/saleor#5178` 的 `tests/api/test_meta_mutations.py`、`tests/api/test_meta_queries.py`）；
2. `data.django_non_null_constraint_tightened` 在 Django 迁移中误报了 `ManyToManyField`（`netbox-community/netbox#5937`，数据库建中间表而非非空列）与 squashed migration 合并迁移文件（`netbox-community/netbox#8510`，`0002_squashed.py` 等文件产生 29 条重复命中）。

本任务补齐上述两处检测器过滤边界、同步规则卡片与登记册 `non_trigger` 描述、补充单元测试与黄金闭集用例，并对受影响的 4 条 PR 离线快照重跑刷新 152 条评估统计。

## 2. 范围与边界

### 纳入范围

- `backend/prisk/domain/code_smells.py`：在 `_secret_findings` 中按 `role == "test"` 或 `classify_collaboration_path(path) == "test"` 排除测试文件路径。
- `backend/prisk/domain/high_value_detectors.py`：在 `_collect_non_null` 中排除 `ManyToManyField` 字段以及 squashed migration（文件名匹配 `_squashed*.py` 或类体声明 `replaces`）中的 `AddField`。
- `docs/rules/catalog/` 与 `backend/data/rules/rule-registry.json`：同步两条规则的 `不触发条件` / `non_trigger`。
- 单元测试与黄金验证集：补充对应反例并刷新 `docs/evaluation/formal-v1.4/golden-benchmark-report.{json,md}`。
- 152 条实证产物刷新：仅重跑受影响的 4 条 PR，更新 `docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/` 下的快照与评估报告。

### 不做事项（技术边界）

- 不修改规则评分权重、预设阈值、Gatekeeper 列表或规则生命周期状态（仍保持 Task `035` 冻结的 `config_digest=f985c64093ce8ca9`）。
- 不修改其他 `code_smell` 规则对测试文件的分析行为（`code.swallowed_exception`、`code.bare_exception` 等保持不变）。
- 不修改前端页面与 `backend/data/netbox-samples/netbox-prs.jsonl.gz`。
- 不修改历史已冻结批次 `docs/evaluation/formal-v1.4/runs/v1.4-formal/`。

## 3. 技术方案与契约设计

### 核心方案

| 规则 ID | 修复点 | 判定逻辑与三态输出 |
| :--- | :--- | :--- |
| `code.hardcoded_secret` | `_secret_findings`（`backend/prisk/domain/code_smells.py`） | 若 `file_item.get("role") == "test"` 或 `classify_collaboration_path(path) == "test"`，直接返回无命中且标记 `examined = True`，避免测试夹具进入 `Hit`，同时不将测试文件误记为 `Unanalyzed`。 |
| `data.django_non_null_constraint_tightened` | `_collect_non_null`（`backend/prisk/domain/high_value_detectors.py`） | ① 遇到 `models.ManyToManyField(...)` 时（包括模型字段变更和迁移 `AddField`/`AlterField`）仅计入 `examined`、不产出 `Hit`；② 判定迁移文件满足 `_squashed(?:_[^/]+)?\.py$` 文件名模式或包含 `Migration.replaces` 节点时，跳过其中的 `AddField`（计入 `examined`、`NotFound`）。 |

### 契约与兼容性

- **阶段 Schema 与接口**：`stage03`–`stage08` 数据结构、CLI 与 HTTP API 载荷不变。
- **评分与权重基线**：29 条运行时规则目录总数、23 条校准启用规则权重及 `config_digest`（`f985c64093ce8ca9`）均保持不变。
- **历史快照兼容**：已有 `backend/data/demo/` 快照与 `docs/evaluation/formal-v1.4/runs/v1.4-formal/` 冻结归档不受影响。

## 4. 交付物与改动清单

### 改动文件

- **源码实现**：
  - `backend/prisk/domain/code_smells.py`：在 `_secret_findings` 中排除测试文件路径。
  - `backend/prisk/domain/high_value_detectors.py`：新增 `_is_squashed_migration` 与 `_MANY_TO_MANY_FIELD` 判断，在 `_collect_non_null` 中过滤 `ManyToManyField` 与 squashed migration `AddField`。
- **规则与数据资产**：
  - `docs/rules/catalog/code_smell/code.hardcoded_secret.md`：更新 `不触发条件`。
  - `docs/rules/catalog/breaking_impact/data.django_non_null_constraint_tightened.md`：更新 `不触发条件`。
  - `backend/data/rules/rule-registry.json`：同步两条规则的 `definition.non_trigger`。
- **测试、黄金闭集与评估产物**：
  - `backend/tests/domain/test_code_smell_rules.py`：新增 `test_hardcoded_secret_skips_test_file_fixtures`。
  - `backend/tests/domain/test_high_value_detectors_021.py`：新增 `test_many_to_many_add_field_is_not_found` 与 `test_squashed_migration_add_field_is_not_found`。
  - `backend/prisk/services/golden_benchmark.py` 及 `docs/evaluation/formal-v1.4/golden-benchmark-report.{json,md}`：新增 3 条黄金反例用例（76 → 79 条，全部通过）。
  - `docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/`：刷新受影响 4 条 PR 快照（`reports-152.jsonl`、`reports-batch2.jsonl`）及离线重算产物（`empirical-health-report.{json,md}`、`hit-slices-review.md`、`calibration-report.{json,md}`、`distribution-audit.{json,md}`、`system-evaluation-report.md`）。
  - `docs/tasks/038-fix-secret-test-and-nonnull-migration-fp.md`、`docs/tasks/README.md`、`docs/tasks/v1.4-entry.md`：任务记录与索引更新。

## 5. 验证与验收

### 验收要点

- 受影响的 4 条真实 PR 重跑后均不再触发对应误报规则：
  - `saleor/saleor#10097`：`code.hardcoded_secret` 命中 `0` 条；
  - `saleor/saleor#5178`：`code.hardcoded_secret` 命中 `0` 条；
  - `netbox-community/netbox#5937`：`data.django_non_null_constraint_tightened` 命中 `0` 条；
  - `netbox-community/netbox#8510`：`data.django_non_null_constraint_tightened` 命中 `0` 条。
- `eval_cli golden-bench` 端到端闭集验证：`79 / 79`（`100.0%`）通过。
- 刷新后的 152 条评估口径：`code.hardcoded_secret` 命中归零（全集 `15 / 24` 规则有命中、`9 / 24` 为 0 命中），`data.django_non_null_constraint_tightened` 降至 `3` PR / `29` 条 Finding，`saleor_non_drf` 队列 `Med+High` 为 `0.0%`（`0 / 20`），`netbox_random` 为 `6.2%`（`5 / 80`），`netbox_targeted` 为 `37.5%`（`9 / 24`，`6.0×` 提升，`p = 8.4e-05`）。

### 执行检查

- **黄金验证集**：`$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench ...` → `79 / 79 passed (100.0%)`
- **后端全量测试**：`backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` → `Ran 238 tests ... OK`（全量通过）
- **前端检查**：`npm --prefix frontend run lint` 与 `npm --prefix frontend run typecheck` → 均通过（exit 0）
- **格式检查**：`git diff --check` → exit 0，相对链接检查 `0` 断链

## 6. 已知限制与残余风险

- **测试路径识别依赖命名约定**：`code.hardcoded_secret` 通过 `role == "test"` 与 `classify_collaboration_path` 排除测试文件；若仓库将测试夹具放在非常规目录（如 `fixtures/` 或 `examples/`）且未含测试路径命名，仍可能触发。
- **合并迁移与自定义多对多字段边界**：`data.django_non_null_constraint_tightened` 当前识别 `_squashed*.py` 文件名、类体 `replaces` 属性与显式 `ManyToManyField(...)`；自定义 `ManyToManyField` 子类或未按常规命名的自定义迁移包装器不在当前规则闭集内。
- **规则命中覆盖变化**：排除测试夹具后，`code.hardcoded_secret` 在当前 152 条已合并开源 PR 中为 `0` 命中，其检测有效性现阶段依托黄金验证集与单元测试支撑。
