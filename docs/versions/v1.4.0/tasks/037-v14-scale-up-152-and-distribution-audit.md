---
task_id: "037"
target_version: "v1.4.0"
title: "v1.4.0 扩大四轨隔离实证至 152 条、分布与权重稳健性审计及系统客观评估报告"
status: "Accepted"
branch: "exp/037-v14-scale-up-152-and-distribution-audit"
date: "2026-12-02"
---

# Task 037：v1.4.0 扩大四轨隔离实证至 152 条、分布与权重稳健性审计及系统客观评估报告

## 1. 背景与目标

前序 Task `034`–`035` 在 76 条四轨隔离真实 PR（Batch 1：NetBox 48 + Saleor 12 + DefectDojo 16）上完成了高噪治理、23 规则四预设校准与 23 条规则 `validated` 晋升。为进一步检验系统在更大样本规模上的统计说服力、正面回答“风险分应呈何种分布、权重如何科学验证与调校”并给出毫不回避短板的客观评价，本任务开展纯后端大规模扩样实证：

1. 在严格排除 136 条历史集与 Batch 1 全部 76 条 PR 的前提下，独立扩抽并批跑全新 **Batch 2（`+76` 条）**，将实证规模翻倍至 **152 条**（其中 NetBox 主仓单独达 **104 条** = 80 随机 + 24 靶向，DefectDojo **28 条**，Saleor **20 条**）；
2. 新增纯标准库统计审计引擎 `eval_cli distribution-audit`，系统量化风险分分布形态（偏度/峰度/分桶）、Batch 1 vs 全新未见 Batch 2 样本外盲测稳定性、Mann-Whitney U / Cliff's Delta / 双比例 z 检验区分度、以及等权/严重度分档/±1 随机扰动敏感性消融；
3. 基于 152 条真实数据与切片人工核验，专业审视权重是否需二次调整，并产出一份客观、明确列出不足的 [`system-evaluation-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md)。

## 2. 范围与边界

### 纳入范围

- **Batch 2 独立抽样与 152 条语料固化**（`docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/`）：
  - 新增 4 份 Batch 2 抽样清单（`netbox_random +44`、`netbox_targeted +12`、`defectdojo_drf +12`、`saleor_non_drf +8`，`seed=20261202`）及对应 manifest；
  - 8 份文件联合通过 `eval_cli check-isolation`（152 条唯一 PR，0 重复、0 与 136 历史集重叠）；
  - 全量 29 规则批跑 Batch 2（`reports-batch2.jsonl`，`76/76 ok`）并合并生成 `reports-152.jsonl`（`152/152 ok`）。
- **统计分布与权重敏感性审计引擎**：
  - 扩展 `backend/prisk/domain/evaluation.py`、`backend/prisk/services/evaluation_service.py` 与 `backend/prisk/cli/eval_cli.py`，新增 `compute_distribution_stats`、`compute_mann_whitney_u`、`compute_two_proportion_z_test`、`compute_spearman_rho`、`build_distribution_audit_report`、`render_distribution_audit_markdown` 与 `eval_cli distribution-audit` 子命令。
- **152 条全量汇总与客观系统评估报告**：
  - 生成并归档 `distribution-audit.{md,json}`、`calibration-report.{md,json}`、`empirical-health-report.{md,json}`、`hit-slices-review.md` 与 `system-evaluation-report.md`。

### 不做事项（技术边界）

- 不修改前端任何页面组件或 `backend/data/netbox-samples/netbox-prs.jsonl.gz` 体验包；
- 不修改原冻结 Batch 1 目录 `docs/evaluation/formal-v1.4/runs/v1.4-formal/` 下的历史产物；
- 事前锁定权重决策门禁：不因局部指标对 Batch 2 进行事后过拟合调参，检测器边界改进项（如测试文件 `code.hardcoded_secret` 衰减、`ManyToManyField`/squashed migration 过滤）清晰归档至不足清单留待后续迭代。

## 3. 技术方案与实证结论

### 核心实证发现（152 条隔离真实 PR）

1. **风险分天然呈零膨胀右偏长尾分布（而非正态分布）**：
   - `calibrated_balanced_23`（`f985c64093ce8ca9`）：零分占比 `43.4%`（66/152）、`0–5` 分占 `86.8%`（132/152）、`Mean = 2.16`、`P50 = 1.0`、`P90 = 7.0`、`P95 = 8.0`、`Max = 31`；偏度 **`Skewness = +3.834`**、超额峰度 **`Excess Kurtosis = +20.233`**。
2. **Batch 1 → 全新未见 Batch 2 样本外泛化稳健**：
   - NetBox 随机集 `Med+High`：`8.3%`（Batch 1）→ **`6.8%`**（未见 Batch 2），合并 **`7.5%`**（6/80），稳居审稿带宽预算内；
   - NetBox 靶向集 `Med+High`：`50.0%` → **`25.0%`**，合并 **`37.5%`**（9/24），靶向提升 **`5.0×`**（Batch 2 独立 **`3.67×`**），中高危比例双比例 z 检验 **`z = 3.669, p = 0.000243`**；
   - 全量原始分 Mann-Whitney U 为 `p = 0.0632`（受 1 分 `workflow.test_collaboration_gap` 抬高未测随机 PR 稀释），剔除该 1 分过程规则后纯结构分 Mann-Whitney U 为 **`z = 2.925, p = 0.003439`**（Cliff's $\delta = 0.3156$）。
3. **权重消融、扰动稳健性与最终权重决策**：
   - `calibrated_balanced_23`（提升 `5.0×`、`δ=0.2391`）显著优于 `equal_weights_23`（提升 `3.33×`、`δ=0.1297`）与 `legacy_baseline_29`（随机误扰 `43.8%`、提升仅 `1.9×`）；
   - 10 次 `±1` 随机权重扰动平均 Spearman **`ρ = 0.9843`**（最低 `0.9558`）、Top-15% 平均重叠 **`88.3%`**；
   - 全部 4 项事前核心门禁在未见 Batch 2 上一次通过，决策结论为 **`keep_calibrated`**（保持 Task `035` 权重冻结防过拟合）。
4. **Gatekeeper 与高噪治理复现**：
   - 高噪治理：全集 1915 条 29 规则告警收敛至 988 条（24 研究规则）→ **427 条**（23 校准规则，相对 29 规则降噪 **`77.7%`**，相对 24 研究规则降噪 **`56.8%`**，`code.global_mutable_state` 命中率在 Batch 1/2 分别为 `38.2%` / `39.5%`）；
   - Gatekeeper 单刀消融：关闭 `132/18/2` → 开启 `132/12/8`，独立净抬升 **`6 / 8`**（Batch 2 为 `2 / 2`），且人工核查全部 8 条切片 **100% 为真实删表/删列迁移**。

### 契约与兼容性

- 新增离线统计审计 Schema `prisk.eval.distribution-audit.v1` 与 `eval_cli distribution-audit` 子命令，不破坏任何既有 CLI 参数、`stage03`–`stage08` Schema、预设权重或前端契约。

## 4. 交付物与改动清单

### 改动文件

- **后端源码实现**：
  - [`backend/prisk/domain/evaluation.py`](../../backend/prisk/domain/evaluation.py)：新增分布形态、Mann-Whitney U / Cliff's Delta、双比例 z 检验、Spearman 秩相关、权重方案消融/扰动分析及 Markdown 渲染。
  - [`backend/prisk/services/evaluation_service.py`](../../backend/prisk/services/evaluation_service.py)、[`backend/prisk/cli/eval_cli.py`](../../backend/prisk/cli/eval_cli.py)：新增 `run_distribution_audit` 与 `eval_cli distribution-audit`。
- **152 条大规模实证资产（`docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/`）**：
  - 4 份 Batch 2 抽样数据集与 manifest、`reports-batch2.jsonl`（76 条）、`reports-152.jsonl`（152 条）；
  - [`system-evaluation-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md)、[`distribution-audit.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/distribution-audit.md) / [`.json`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/distribution-audit.json)、[`calibration-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/calibration-report.md) / [`.json`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/calibration-report.json)、[`empirical-health-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/empirical-health-report.md) / [`.json`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/empirical-health-report.json)、[`hit-slices-review.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/hit-slices-review.md)。
- **测试与文档**：
  - [`backend/tests/domain/test_evaluation.py`](../../backend/tests/domain/test_evaluation.py)、[`backend/tests/cli/test_eval_cli.py`](../../backend/tests/cli/test_eval_cli.py)。
  - [`docs/tasks/037-v14-scale-up-152-and-distribution-audit.md`](037-v14-scale-up-152-and-distribution-audit.md)、[`docs/tasks/README.md`](README.md)、[`docs/tasks/v1.4-entry.md`](v1.4-entry.md)、[`docs/evaluation/formal-v1.4/README.md`](../evaluation/formal-v1.4/README.md)。

## 5. 验证与验收

### 验收要点

- 8 份 Batch 1 + Batch 2 样本文件联合通过 `eval_cli check-isolation`（152 条唯一 PR、0 重复、0 与 136 历史集重叠）。
- Batch 2（76 条）与合并全集（152 条）均为 `100% ok`、`0 error`。
- `eval_cli distribution-audit` 完整输出分布形态、样本外对照、权重消融与 `±1` 扰动稳健性结果。
- `system-evaluation-report.md` 客观给出说服力评级矩阵并如实列出 6 项真实不足。

### 执行检查

- **联合隔离校验**：`eval_cli sync-exclusion --check`（136 条同步）与 8 份文件 `eval_cli check-isolation --require-track`（`152 unique`, `0 duplicate`, `0 overlap`）
- **Batch 2 批跑**：`eval_cli run-batch --preset legacy_baseline ...` → `76 / 76 ok`（`0 error`，耗时 `1405.68s`）
- **后端全量测试**：`backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` → **`Ran 235 tests — OK`**（含 76/76 闭集黄金验证与新增分布形态/Mann-Whitney U/Spearman/CLI 单测，`exit 0`）
- **前端与格式检查**：`npm --prefix frontend run lint`（`exit 0`）、`npm --prefix frontend run typecheck`（`exit 0`）、`git diff --check`（`exit 0`），改动文档相对链接核验 `0` 断链

## 6. 已知限制与残余风险

完整 6 项实证暴露不足详见 [`system-evaluation-report.md`](../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md#7-明确不足与客观局限清单不回避短板)，核心包括：
- 152 条真实 PR 中仍有 8/24 条低频高危/严格契约规则为 0 命中；
- `code.hardcoded_secret` 仅有的 2 条命中均为 Saleor 测试夹具；
- `data.django_non_null_constraint_tightened` 在 `ManyToManyField` 与 squashed migration 上存在轻度误报；
- NetBox 自定义基类导致 `650` 次 `missing_framework_context` 退避，限制了部分权限靶向 PR 的召回。
