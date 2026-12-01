---
task_id: "035"
target_version: "v1.4.0"
title: "v1.4.0 高噪治理、四套预设权重校准、Gatekeeper 消融与 23 条规则 validated 晋升"
status: "Accepted"
branch: "feat/035-v14-calibration-noise-governance-and-promotion"
date: "2026-12-01"
---

# Task 035：v1.4.0 高噪治理、四套预设权重校准、Gatekeeper 消融与 23 条规则 `validated` 晋升

## 1. 背景与目标

前序 Task `034` 在严格物理隔离 136 条历史样本的前提下，完成了 76 条四轨真实 PR（`netbox_random` 36 + `netbox_targeted` 12 + `saleor_non_drf` 12 + `defectdojo_drf` 16）的端到端 `analyze_branches` 批跑与全部 552 条 `Hit` 代码切片透明导出。体检暴露出四项待收敛的工程与实证问题：

1. **单规则高噪垄断**：`code.global_mutable_state` 命中 324 / 552 条研究规则告警（占比 `58.7%`），绝大多数源自 Django 声明式类属性（`Migration.operations`、`Meta.fields`、`list_display`、`field_order` 等），严重挤压真实风险信号。
2. **预设区分度塌陷**：校准前 `balanced` 仍默认启用 29 条全量规则（含 5 条历史演示规则，占 428 / 980 条总告警）且采用 `medium=30 / high=60` 过高阈值，导致 76 条真实 PR 中 `70 / 0 / 6` 挤压在 `Low`、`Medium` 区间为空。
3. **两处真实 PR 暴露的工程缺陷**：
   - `branch_analysis.py` 跨文件按裸 `node_id` 建索引，同一 PR 包含多个 `migrations/*.py` 文件时，`head:call:call:Migration:migrations.AddField:1` 发生跨文件覆盖（NetBox `#9615` 复现）。
   - `changes.py` 与 `test_collaboration.py` 未识别 `unittest/`、`unittests/` 测试目录（DefectDojo 使用 `unittests/`），导致路径角色误判。
4. **生命周期闭环收口**：[ADR-0002](../adr/0002-v14-pragmatic-validation-plan.md) 四步务实闭环（三方规范对齐 → 76 用例端到端黄金验证集 → 76 条真实 PR 试跑体检 → 治噪校准与晋升）需在规则登记册、23 张规则卡片、知识库索引与责任矩阵中落地 `implemented → validated` 晋升，并产出论文所需的校准前后对比与 Gatekeeper 单刀消融数据。

本任务目标：修复两处工程缺陷，完成高噪治理与 4 套现代预设 23 规则实证校准，新增离线可复现 `eval_cli calibration-report` 子命令并固化对比与消融报告，并将经验证的 23 条活跃研究规则晋升为 `validated`（`code.global_mutable_state` 保持 `implemented`）。

## 2. 范围与边界

### 纳入范围

- **引擎与路径识别修复**：
  - `backend/prisk/services/branch_analysis.py`：`nodes` 索引键升级为 `(file_path, node_id)`，并保留裸 `node_id` 兜底，消除多文件同 `node_id` 的 `evidence[].source_segment` 串写。
  - `backend/prisk/domain/changes.py` 与 `backend/prisk/domain/test_collaboration.py`：新增 `unittest` / `unittests` 测试目录识别。
- **高噪规则治理与 4 套现代预设校准**：
  - 在 `backend/prisk/domain/config.py` 中显式分离 `HISTORICAL_BASELINE_RULE_IDS`（5 条历史演示规则）与 `HIGH_NOISE_DEFAULT_DISABLED_IDS`（`code.global_mutable_state`），将 4 套现代预设（`balanced`、`security_focus`、`framework_upgrade`、`daily_review`）统一收敛至 **23 条活跃研究规则**，校准规则权重与分级阈值（`balanced: 6/16`、`security_focus: 6/15`、`framework_upgrade: 6/16`、`daily_review: 8/18`）。
  - 同步更新 `frontend/src/components/dashboard.tsx` 的 `fallbackPresets` 离线回退元数据。
  - 更新 `backend/prisk/services/golden_benchmark.py` 默认用例配置显式启用全部 24 条研究规则，确保 `code.global_mutable_state` 的黄金闭集回归测试持续覆盖。
- **离线校准对比与 Gatekeeper 消融工具链**：
  - 扩展 `backend/prisk/domain/evaluation.py`、`backend/prisk/services/evaluation_service.py` 与 `backend/prisk/cli/eval_cli.py`，支持 `apply_gatekeeper: bool = True` 单因素开关及 `eval_cli calibration-report` 子命令。
  - 基于 76 条固化快照离线生成并归档 `docs/evaluation/formal-v1.4/runs/v1.4-formal/calibration-report.md` 与 `.json`。
- **规则生命周期晋升（23 `validated` / 1 `implemented` / 5 `draft`）**：
  - 同步更新 `backend/data/rules/rule-registry.json`、23 张规则卡片、`docs/rules/catalog/code_smell/code.global_mutable_state.md`、`docs/rules/README.md` 与 `docs/rules/rule-responsibility-matrix.md`。

### 不做事项（技术边界）

- 不修改 `PRESET_LEGACY_BASELINE`（保留 29 规则与 `maximum_points=10` 历史兼容基线）与 `DEFAULT_CONFIG`，确保历史测试与 `backend/data/demo/` 快照完全兼容。
- 不修改 `code_smells.py` / `django_raw_sql.py` 对测试文件的既有分析契约（`test_test_role_python_file_is_analyzed` 约定 `code.swallowed_exception` 与 `code.bare_exception` 按卡片说明检查测试文件）。
- 不在本任务对 `code.global_mutable_state` 实施 Django 声明式类属性白名单重写，而是通过预设默认关闭与生命周期保留 `implemented` 完成治噪治理，待后续版本按需细化。
- 不引入 GitHub 弱标签或重新抓取线上 PR，全部校准对比严格基于 Task `034` 冻结的 76 条隔离真实 PR 快照离线重算。

## 3. 技术方案与契约设计

### 核心方案

1. **多文件 `node_id` 隔离索引**：`structure.py` 生成的 `node_id` 作用域为单文件（如 `head:call:call:Migration:migrations.AddField:1`）。`branch_analysis.py` 改为按 `(file_path, node_id)` 建立查找表，优先用 `(evidence.path, evidence.node_id)` 匹配源码切片，仅在缺路径字段时回退到裸 `node_id`。
2. **高噪规则治理与 23 规则四预设校准**：
   - 将 5 条历史演示规则权重归 `0` 并移出 4 套现代预设默认 `enabled_rules`（仍保留于 `RULE_CATALOG` 与 `legacy_baseline`）。
   - 将高噪规则 `code.global_mutable_state` 在 4 套现代预设中默认关闭（`weight = 0` 且移出默认 `enabled_rules`），工作台与配置仍允许用户手动开启。
   - 基于 76 条真实 PR 告警分布（`balanced` 校准后 `Mean=2.54 / Median=1.0 / P90=7.0`）设定分层阈值，使 `Low / Medium / High` 区分清晰且四套预设在各自关注维度呈现差异化排序。
3. **离线可复现校准与 Gatekeeper 单刀消融**：
   - `build_calibration_report` 固化 `PRE_CALIBRATION_BALANCED_CONFIG`（指纹 `ad361af7325f7fbf`），在同一批 76 条真实 PR 上对比 6 组预设配置（含 `config.snapshot.v1` 16 位 SHA-256 `config_digest`）。
   - 在完全相同的校准 `balanced` 配置（指纹 `f985c64093ce8ca9`）下，仅切换 `apply_gatekeeper`（`ON` vs `OFF`），独立量化 Gatekeeper 一票抬升的净拦截价值。

### 实证校准与消融关键数据（76 条四轨隔离真实 PR）

- **告警降噪收敛**：
  - 旧 29 规则全量：`980` 条 Findings（含 5 条历史规则 `428` 条）
  - 剔除 5 条历史规则（24 研究规则）：`552` 条 Findings（降噪 `43.7%`）
  - 默认禁用 `code.global_mutable_state`（23 校准规则）：**`228` 条 Findings**（相对 29 规则降噪 **`76.7%`**，相对 24 研究规则降噪 **`58.7%`**，净消除 `324` 条 Django 声明式类属性噪声）
- **校准前后预设分层对比**：

| Label | Preset | `config_digest` | 启用规则 | Mean / Median / P90 | Low / Med / High | Gatekeeper Lift |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `legacy_baseline` | `legacy_baseline` | `5a629d3cd7f21dbd` | 29 | 29.08 / 20.0 / 60.0 | 38 / 28 / 10 | 6 |
| `pre_calibration_balanced` | `balanced` | `ad361af7325f7fbf` | 29 | 8.16 / 7.0 / 18.0 | 70 / 0 / 6 | 6 |
| `calibrated_balanced` | `balanced` | `f985c64093ce8ca9` | 23 | 2.54 / 1.0 / 7.0 | **64 / 6 / 6** | 6 |
| `calibrated_security_focus` | `security_focus` | `436a1ddef8ad0b4a` | 23 | 2.33 / 2.0 / 8.0 | 67 / 3 / 6 | 6 |
| `calibrated_framework_upgrade` | `framework_upgrade` | `381fea8e2215dd0e` | 23 | 3.39 / 2.0 / 8.0 | 61 / 9 / 6 | 6 |
| `calibrated_daily_review` | `daily_review` | `a2bef99bd3647a18` | 23 | 3.82 / 4.0 / 9.0 | 66 / 4 / 6 | 6 |

- **四组队列校准后分层表现（`calibrated_balanced`）**：
  - `netbox_targeted`（12 PR）：Mean `6.0`，`6 / 2 / 4`，中高危占比 **`50.0%`**，Gatekeeper Lift `4`
  - `defectdojo_drf`（16 PR）：Mean `1.88`，`14 / 2 / 0`，中高危占比 **`12.5%`**
  - `netbox_random`（36 PR）：Mean `2.33`，`33 / 1 / 2`，中高危占比 **`8.3%`**，Gatekeeper Lift `2`
  - `saleor_non_drf`（12 PR）：Mean `0.58`，`11 / 1 / 0`，中高危占比 **`8.3%`**（仅 1 条语言级 `code.hardcoded_secret`，DRF 规则全部退避无误报）
- **Gatekeeper 一票抬升单刀消融（相同 `f985c64093ce8ca9` 配置）**：
  - `Gatekeeper OFF`：`Low 64 / Medium 10 / High 2`
  - `Gatekeeper ON`：`Low 64 / Medium 6 / High 6`
  - **独立净抬升**：`4 / 6` 条触发 Gatekeeper 的 PR（NetBox `#4799`、`#14328`、`#16710`、`#18009`）仅靠线性加权分值为 `Medium`（7–15 分），由 Gatekeeper 独立兜底抬升至 `High`。

### 契约与兼容性

- **阶段 Schema 与接口**：`stage03`–`stage08` 既有 Schema 保持向后兼容；新增离线校准报告 Schema `prisk.eval.calibration.v1` 及 `eval_cli calibration-report` 子命令。
- **评分与权重基线**：`RULE_CATALOG` 仍包含 29 条规则；`DEFAULT_CONFIG` 与 `PRESET_LEGACY_BASELINE` 的 10 分满分基线与权重完全不变；4 套现代预设的 `rule_weights` 仍覆盖全部 29 个键（6 条默认关闭规则权重为 `0`），`enabled_rules` 收敛为 23 条活跃研究规则。
- **历史快照兼容**：`backend/data/demo/` 快照评分与可复现导出不受影响。

## 4. 交付物与改动清单

### 改动文件

- **后端源码实现**：
  - [`backend/prisk/services/branch_analysis.py`](../../backend/prisk/services/branch_analysis.py)：修复多文件同 `node_id` 索引冲突。
  - [`backend/prisk/domain/changes.py`](../../backend/prisk/domain/changes.py)、[`backend/prisk/domain/test_collaboration.py`](../../backend/prisk/domain/test_collaboration.py)：新增 `unittest` / `unittests` 测试目录识别。
  - [`backend/prisk/domain/config.py`](../../backend/prisk/domain/config.py)：新增 `HISTORICAL_BASELINE_RULE_IDS`、`HIGH_NOISE_DEFAULT_DISABLED_IDS`、`_CALIBRATED_ACTIVE_RULE_IDS`，校准 4 套现代预设。
  - [`backend/prisk/services/golden_benchmark.py`](../../backend/prisk/services/golden_benchmark.py)：显式启用 24 条研究规则以持续验证 `code.global_mutable_state`。
  - [`backend/prisk/domain/evaluation.py`](../../backend/prisk/domain/evaluation.py)、[`backend/prisk/services/evaluation_service.py`](../../backend/prisk/services/evaluation_service.py)、[`backend/prisk/cli/eval_cli.py`](../../backend/prisk/cli/eval_cli.py)：支持 `apply_gatekeeper` 消融开关与 `calibration-report` 子命令。
- **前端源码同步**：
  - [`frontend/src/components/dashboard.tsx`](../../frontend/src/components/dashboard.tsx)：同步 4 套现代预设的 `fallbackPresets` 元数据（23 条规则与校准阈值）。
- **规则与实证资产**：
  - [`backend/data/rules/rule-registry.json`](../../backend/data/rules/rule-registry.json)：23 条活跃研究规则晋升为 `validated`，`code.global_mutable_state` 保持 `implemented`。
  - [`docs/rules/catalog/`](../rules/catalog/) 下 23 张研究规则卡片更新生命周期为 `validated`；[`code.global_mutable_state.md`](../rules/catalog/code_smell/code.global_mutable_state.md) 记录高噪治理现状。
  - [`docs/rules/README.md`](../rules/README.md)、[`docs/rules/rule-responsibility-matrix.md`](../rules/rule-responsibility-matrix.md)：同步 23 `validated` / 1 `implemented` / 5 `draft` 现状。
  - [`docs/evaluation/formal-v1.4/runs/v1.4-formal/calibration-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal/calibration-report.md) 与 [`.json`](../evaluation/formal-v1.4/runs/v1.4-formal/calibration-report.json)：固化离线校准与消融对比报告。
  - [`docs/evaluation/formal-v1.4/golden-benchmark-report.md`](../evaluation/formal-v1.4/golden-benchmark-report.md) 与 [`.json`](../evaluation/formal-v1.4/golden-benchmark-report.json)：刷新端到端闭集黄金验证报告（76/76 通过）。
- **测试与任务文档**：
  - [`backend/tests/domain/test_config.py`](../../backend/tests/domain/test_config.py)、[`backend/tests/domain/test_evaluation.py`](../../backend/tests/domain/test_evaluation.py)、[`backend/tests/services/test_rule_registry.py`](../../backend/tests/services/test_rule_registry.py)、[`backend/tests/services/test_report_snapshot.py`](../../backend/tests/services/test_report_snapshot.py)、[`backend/tests/services/test_branch_analysis.py`](../../backend/tests/services/test_branch_analysis.py)、[`backend/tests/cli/test_eval_cli.py`](../../backend/tests/cli/test_eval_cli.py)。
  - [`docs/tasks/035-v14-calibration-noise-governance-and-promotion.md`](035-v14-calibration-noise-governance-and-promotion.md)、[`docs/tasks/README.md`](README.md)、[`docs/tasks/v1.4-entry.md`](v1.4-entry.md)、[`docs/evaluation/formal-v1.4/README.md`](../evaluation/formal-v1.4/README.md)。

### 规则生命周期变更

| 规则 ID (`rule_id`) | 所属阵营 (`rule_family`) | 生命周期 (`before → after`) | `balanced` 权重 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `code.swallowed_exception` | `code_smell` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `code.bare_exception` | `code_smell` | `implemented → validated` | `3` | 黄金闭集 + 76 PR 实跑验证 |
| `code.dynamic_execution` | `code_smell` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `code.hardcoded_secret` | `code_smell` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `code.unmanaged_open` | `code_smell` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `code.deep_control_flow` | `code_smell` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `code.mutable_default_argument` | `code_smell` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `code.assert_in_production` | `code_smell` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `code.global_mutable_state` | `code_smell` | `implemented`（保持不变） | `0`（默认关闭） | 真实 PR 占研究告警 58.7%，已实施高噪默认关闭治理 |
| `workflow.test_collaboration_gap` | `breaking_impact` | `implemented → validated` | `1` | 黄金闭集 + 76 PR 实跑验证；补齐 `unittests/` 识别 |
| `api.drf_public_parameter_added` | `backend_contract` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `api.drf_public_parameter_removed` | `backend_contract` | `implemented → validated` | `3` | 黄金闭集 + 76 PR 实跑验证 |
| `api.django_url_pattern_changed` | `backend_contract` | `implemented → validated` | `3` | 黄金闭集 + 76 PR 实跑验证 |
| `api.drf_viewset_action_changed` | `backend_contract` | `implemented → validated` | `3` | 黄金闭集 + 76 PR 实跑验证 |
| `auth.drf_permission_decorator_removed` | `backend_contract` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `auth.drf_permission_policy_downgrade` | `backend_contract` | `implemented → validated` | `5` | Gatekeeper 一票抬升规则 |
| `auth.django_csrf_exempt_added` | `backend_contract` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `auth.drf_queryset_scope_tighten_bypassed` | `backend_contract` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `data.django_raw_sql_execution` | `backend_contract` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `data.django_signal_receiver_leak` | `backend_contract` | `implemented → validated` | `2` | 黄金闭集 + 76 PR 实跑验证 |
| `config.django_sensitive_settings_changed` | `backend_contract` | `implemented → validated` | `4` | 黄金闭集 + 76 PR 实跑验证 |
| `data.django_destructive_migration` | `breaking_impact` | `implemented → validated` | `5` | Gatekeeper 一票抬升规则（单刀消融净抬升 4 PR） |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | `implemented → validated` | `3` | 黄金闭集 + 76 PR 实跑验证；修复多文件切片串写 |
| `data.django_field_rename_without_db_column` | `breaking_impact` | `implemented → validated` | `3` | 黄金闭集 + 76 PR 实跑验证 |

> 注：其余 5 条延后/排除规则（`workflow.large_change_scope`、`data.django_transaction_boundary_changed`、`code.dead_code_after_exit`、`auth.drf_object_permission_bypass`、`auth.django_permission_module_changed`）保持 `draft` 不变。

## 5. 验证与验收

### 验收要点

- 多文件同名 `node_id` 回归测试（`test_multi_file_node_id_collision_keeps_distinct_source_segments`）通过，`source_segment` 不再跨文件覆盖。
- `unittests/` 与 `unittest/` 路径在 `changes.py` 与 `test_collaboration.py` 中均识别为 `test` 角色。
- 4 套现代预设启用 23 条校准规则且默认关闭历史 5 条与 `code.global_mutable_state`；`legacy_baseline` 与 `DEFAULT_CONFIG` 保持 100% 向后兼容。
- `eval_cli calibration-report` 离线复现 76 条真实 PR 的降噪（`-76.7%` / `-58.7%`）、预设分层（`64/6/6`）与 Gatekeeper 单刀消融（`4/6` 净抬升）。
- `RuleContractAlignmentTests` 与 `LifecycleFieldConsistencyTests` 三方自动守卫通过（23 `validated` + 1 `implemented` + 5 `draft`，与 Schema、登记册、卡片与索引完全对齐）。
- `eval_cli golden-bench` 端到端闭集黄金验证集 24 规则 / 76 用例 `100.0%` 通过。

### 执行检查

- **黄金闭集回归**：`$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench ...` → `76/76`（`100.0%`，`exit 0`）
- **离线校准报告生成**：`$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli calibration-report ...` → `76 OK PRs`，`calibrated_balanced_digest=f985c64093ce8ca9`（`exit 0`）
- **排除清单同步校验**：`$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli sync-exclusion --check` → `136` 条，重叠 `0`（`exit 0`）
- **后端全量测试**：`backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` → `Ran 230 tests — OK`（含 76/76 端到端闭集黄金验证、多文件 `node_id` 回归与离线校准/消融单测，`exit 0`）
- **前端检查**：`npm --prefix frontend run lint`（`exit 0`）与 `npm --prefix frontend run typecheck`（`exit 0`）
- **格式与链接检查**：`git diff --check`（`exit 0`），改动文档相对链接核验 `0` 断链

## 6. 已知限制与残余风险

- **`code.global_mutable_state` 的细粒度收窄**：本任务通过预设默认禁用与保留 `implemented` 完成治噪，尚未在检测器内部引入 Django 声明式类属性白名单；用户若手动开启该规则，在 Django 项目中仍可能触发较多类属性提示。
- **低频高危规则的真实触发样本量**：76 条真实 PR 中仍有 8 条低频高危安全/契约规则（如 `code.dynamic_execution`、`auth.django_csrf_exempt_added`、`auth.drf_permission_policy_downgrade` 等）保持 0 命中，这符合成熟开源项目审查常态；其检测准确性由 76 用例端到端闭集黄金验证集与权威依据共同保证，在论文有效性威胁分析中如实说明。
- **既有固化快照的切片展示**：`runs/v1.4-formal/reports.jsonl` 为 Task `034` 冻结批次，本任务离线校准不重写历史 `reports.jsonl`；多文件 `node_id` 修复与 `unittests/` 识别对后续所有 `analyze_branches` 实时分析与批跑即时生效。
