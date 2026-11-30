---
task_id: "034"
target_version: "v1.4.0"
title: "v1.4.0 评估管线对接 analyze_branches 与四轨隔离真实 PR 批跑体检"
status: "Accepted"
branch: "feat/034-v14-empirical-batch-and-real-pr-trial"
date: "2026-11-30"
---

# Task 034：v1.4.0 评估管线对接 `analyze_branches` 与四轨隔离真实 PR 批跑体检

## 1. 背景与目标

前序 Task `033` 已按 [ADR-0002](../adr/0002-v14-pragmatic-validation-plan.md) 完成四步务实有效性方案定案、24 条研究规则三方规范对齐以及 76 用例端到端闭集黄金验证集（`100.0%` 通过）。然而，`eval_cli` 的聚合与预设对比入口此前仍仅消费 `v1.0.0` 旧式 `stage05` JSONL，尚未对接 `v1.3.0` 动态审查引擎 `analyze_branches()`（`stage08.branch-report.v1`），也尚未在隔离真实开源 PR 上开展规模化体检。

本任务聚焦落地 `ADR-0002` **第 3 步（隔离真实 PR 试跑体检与透明切片审阅）**：
- **打通 `eval_cli` → `analyze_branches` 批跑与聚合链路**：新增 `eval_cli run-batch`（前置 136 条排除清单物理隔离校验、支持双提交轻量化物化与断点续跑），让 `aggregate` 与 `compare-presets` 原生支持 `--reports`（`stage08.branch-report.v1`）并新增 `--hit-slices-output` 导出真实 `Hit` 代码切片透明审阅清单；
- **执行四轨共 76 条真实隔离 PR 采跑与体检**：覆盖主仓 `netbox-community/netbox`（随机 36 + 靶向 12）、非 DRF 退避对照仓 `saleor/saleor`（12）与真实 DRF 迁移对照仓 `DefectDojo/django-DefectDojo`（16），固化可复现的真实体检数据与全量 `Hit` 切片审阅表，为 Task `035` 治噪调权与 `validated` 晋升提供实证依据。

---

## 2. 范围与边界

### 做

- 升级 `backend/prisk/domain/evaluation.py`：兼容 `stage08.branch-report.v1`（`test_collaboration_gap`、`score_basis.gatekeeper_lift`、`project.name`），新增 24 条研究规则与 5 条历史基线规则分治统计、`by_cohort` 四组队列统计、高频/高噪观察清单（`high_noise_watch`）以及 `extract_hit_slices` / `render_hit_slices_markdown`。
- 升级 `backend/prisk/services/evaluation_service.py` 与 `backend/prisk/cli/eval_cli.py`：
  - `sample` 新增 `--cohort` 与 `--max-changed-files`（默认 `80`）上限保护；
  - 加固 `materialize_two_commit_repo`（大文件 `git/blobs/{sha}` 自动回退、非 Python 二进制安全降级、并发拉取与批跑场景下非 Python 轻量路径占位）；
  - 新增 `run_branch_report_batch` 与 `eval_cli run-batch`（强制物理隔离门禁、断点续跑、4 路 PR 并发与精简 `stage08` 快照落盘）；
  - `aggregate` 与 `compare-presets` 新增 `--reports`（保留 `--stage05` 向后兼容），`aggregate` 新增 `--hit-slices-output`。
- 补充离线单元测试（`backend/tests/domain/test_evaluation.py`、`backend/tests/cli/test_eval_cli.py`）。
- 实跑四轨 76 条真实隔离 PR 采集、物理隔离校验、批跑与报告汇总，固化资产至 `docs/evaluation/formal-v1.4/runs/v1.4-formal/`。

### 不做

- 不采集或计算 GitHub 弱标签（`CHANGES_REQUESTED`、行内评论对齐、`Revert`/`Fixes`）。
- 不在本任务中修改 `DEFAULT_CONFIG` / `PRESETS` 数值权重或 `rule-registry.json` 规则生命周期（24 条研究规则保持 `implemented`，治噪、调权与 `validated` 晋升留待 Task `035`）。

---

## 3. 实证采跑结果与核心发现

### 3.1 四轨物理隔离样本与批跑健康度（76 / 76 `ok`，0 错误）

全部样本使用固定种子 `seed = 20261113`、`max_changed_files = 80` 分层抽取，经 `eval_cli check-isolation --require-track` 确认与 136 条历史 PR 零重叠、跨轨道零重复：

| 队列 (`cohort`) | 仓库 | 轨道 (`track`) | 总 PR | OK PR | 研究规则 Findings | 研究零命中 PR | Gatekeeper Lift | `backend_contract` Hit PR 合计 | `backend_contract` Unanalyzed 规则×PR |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `netbox_random` | `netbox-community/netbox` | `track_a_random` | 36 | 36 | 231 | 11 | 2 | 9 | 351 |
| `netbox_targeted` | `netbox-community/netbox` | `track_b_targeted` | 12 | 12 | 185 | 1 | 4 | 7 | 109 |
| `saleor_non_drf` | `saleor/saleor` | `external_control` | 12 | 12 | 98 | 8 | 0 | **0** | **112** |
| `defectdojo_drf` | `DefectDojo/django-DefectDojo` | `external_control` | 16 | 16 | 38 | 6 | 0 | **3** | 146 |
| **合计** | **3 个开源仓库** | **4 组队列** | **76** | **76** | **552** | **26** | **6** | **19** | **718** |

### 3.2 面向 Task 035 治噪与权重校准的三项关键实证发现

1. **跨仓双层外部验证结论清晰成立**：
   - 在非 DRF 仓 **`saleor/saleor`**（GraphQL-only）上，11 条 `backend_contract` 规则触发 **`0` 次 Hit**、`112` 规则×PR 诚实退避为 `Unanalyzed`，未出现 DRF 规则大面积误报，同时通用 `code_smell` / 协同规则正常运行；
   - 在真实 DRF 仓 **`DefectDojo/django-DefectDojo`** 上，零定制适配即正面命中 3 条 `backend_contract` 规则（`api.django_url_pattern_changed`、`api.drf_public_parameter_removed`、`api.drf_viewset_action_changed`）以及 5 条通用异味/协同规则，验证了非 NetBox DRF 跨仓迁移性。
2. **定位出明确的高噪规则大户（`code.global_mutable_state`）**：
   - 24 条研究规则共触发 16 条（552 条 Findings），其中 **`code.global_mutable_state` 独占 324 条（58.7%）**，覆盖 29/76 PR（`38.2%`，均 4.26 条/PR）；
   - 通过 [`hit-slices-review.md`](../evaluation/formal-v1.4/runs/v1.4-formal/hit-slices-review.md) 切片审阅可见，绝大多数命中来自 Django 标准声明式类属性（`field_order = [...]`、`list_display = [...]`、`list_filter = [...]`、`Meta.fields = [...]`、`Migration.operations = [...]`、`dependencies = [...]`），为 Task `035` 提供了精准治噪依据。
3. **暴露现有预设评分分母过大导致的分级挤压现象**：
   - 当前 `balanced`、`security_focus`、`framework_upgrade`、`daily_review` 四套预设在 76 条真实 PR 上均呈现 **`Low: 70 / Medium: 0 / High: 6`**（均值仅 `6.14–9.36`，P90 仅 `15–20`，全部 6 条 `High` 均来自 `data.django_destructive_migration` 的 Gatekeeper 抬升），原因在于 29 规则全量权重之和分母过大且含 5 条历史演示规则，直接指导 Task `035` 开展 24 规则权重与分级阈值校准。

---

## 4. 交付物与改动清单

| 文件路径 | 变更类型 | 说明 |
| :--- | :---: | :--- |
| `backend/prisk/domain/evaluation.py` | 修改 | 兼容 `stage08.branch-report.v1`、新增 24/5 规则分治、`by_cohort` 统计、`high_noise_watch` 及 `extract_hit_slices` / `render_hit_slices_markdown` |
| `backend/prisk/services/evaluation_service.py` | 修改 | 加固 `materialize_two_commit_repo`（blob 回退、并发拉取、非 Python 轻量占位）、新增 `run_branch_report_batch` 与 `--reports` / `--hit-slices-output` 编排 |
| `backend/prisk/cli/eval_cli.py` | 修改 | 新增 `run-batch` 子命令，扩展 `sample`、`aggregate`、`compare-presets` 参数 |
| `backend/tests/domain/test_evaluation.py` | 修改 | 补充 `stage08` 聚合、`by_cohort` 与 `Hit` 切片提取单测 |
| `backend/tests/cli/test_eval_cli.py` | 修改 | 补充 `run-batch`、断点续跑、blob 回退、隔离门禁与 `--reports` 聚合/对比单测 |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-a.jsonl` / `-manifest.json` | 新增 | NetBox 随机分层隔离样本（36 条） |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-b.jsonl` / `-manifest.json` | 新增 | NetBox 高危靶向隔离样本（12 条） |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/saleor-external.jsonl` / `-manifest.json` | 新增 | `saleor/saleor` 非 DRF 退避外部对照样本（12 条） |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/defectdojo-external.jsonl` / `-manifest.json` | 新增 | `DefectDojo/django-DefectDojo` 真实 DRF 外部对照样本（16 条） |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/reports.jsonl` | 新增 | 76 条真实 PR 的精简 `stage08.branch-report.v1` 批跑快照 |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/empirical-health-report.md` / `.json` | 新增 | 四轨三态分布体检、高噪候选与 5 套预设初跑对比报告 |
| `docs/evaluation/formal-v1.4/runs/v1.4-formal/hit-slices-review.md` | 新增 | 24 条研究规则全部 552 条真实 `Hit` 的代码切片透明审阅清单 |
| `docs/tasks/034-v14-empirical-batch-and-real-pr-trial.md` | 新增 | Task 034 任务记录 |
| `docs/tasks/README.md`、`docs/tasks/v1.4-entry.md`、`docs/evaluation/formal-v1.4/README.md` | 修改 | 登记 Task 034、更新下一可用编号至 `035` 并索引正式体检产物 |

---

## 5. 验证与验收

- **136 条历史排除清单与四轨 76 条样本隔离门禁**：
  `$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli sync-exclusion --check` 与 `check-isolation ... --require-track` 均退出码 `0`（`ok: true`，76 条唯一 PR，与 136 条历史集交集为 `0`，跨轨道重复为 `0`）。
- **四轨真实 PR 批跑与体检报告产出**：
  `eval_cli run-batch` 跑完 76 条隔离真实 PR（**76 / 76 `ok`，0 错误**），`eval_cli aggregate --reports ... --hit-slices-output ...` 退出码 `0`，固化 [`reports.jsonl`](../evaluation/formal-v1.4/runs/v1.4-formal/reports.jsonl)、[`empirical-health-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal/empirical-health-report.md)（及 `.json`）与 [`hit-slices-review.md`](../evaluation/formal-v1.4/runs/v1.4-formal/hit-slices-review.md)（16 条研究规则触发、共 552 条 `Hit` 切片）。
- **后端全量单元测试（含新增 `stage08` 聚合、批跑、续跑与切片测试）**：
  `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend`
  退出码 `0`，**228 / 228** 项全部通过（`OK`）。
- **前端工程基线**：
  `npm --prefix frontend run lint` 与 `npm --prefix frontend run typecheck` 均退出码 `0`。
- **格式与链接规范**：
  `git diff --check` 退出码 `0`；全部改动 Markdown 文档站内相对链接零断链。

---

## 6. 已知限制与残余风险

1. 8 条稀缺规则（如 `code.dynamic_execution`、`auth.django_csrf_exempt_added`、`auth.drf_permission_policy_downgrade`、`config.django_sensitive_settings_changed`、`auth.drf_permission_decorator_removed`、`auth.drf_queryset_scope_tighten_bypassed`、`data.django_field_rename_without_db_column`、`api.drf_public_parameter_added`）在 76 条成熟开源项目 PR 中未出现 `Hit`（呈 `NotFound` 或 `Unanalyzed`），符合成熟仓低频高危特征；其检测忠实度已由 Task `033` 端到端闭集黄金验证集（76/76）保证。
2. 现有预设权重与高噪规则治噪尚未修改，将在 Task `035` 基于本任务固化的 `reports.jsonl` 与 `hit-slices-review.md` 离线完成治理、权重校准与 `validated` 晋升。
