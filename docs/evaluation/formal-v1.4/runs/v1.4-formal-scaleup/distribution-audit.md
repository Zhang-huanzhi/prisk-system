# Prisk v1.4 大规模实证（152 条隔离 PR）分布形态、权重稳健性与系统评估报告

> 本报告由 `eval_cli distribution-audit` 基于 **152 条** 严格物理隔离的真实开源 PR（`config_digest=f985c64093ce8ca9`）离线计算生成，全部统计指标可一键复现。

## 1. 风险分分布形态审计：为何应呈「右偏长尾」而非「正态分布」

- **全集统计（`calibrated_balanced_23`，n=152）**：零分占比 `43.4%` · 均值 `2.16` · 标准差 `3.96` · 中位数 `P50=1.0` · `P75=3.0` · `P90=7.0` · `P95=8.0` · 最大值 `31`
- **分布形态系数**：偏度 `Skewness = 3.834`，超额峰度 `Excess Kurtosis = 20.233`（标准正态分布两者均应接近 `0`；正偏度 > 1 与高峰度定量表明真实 PR 风险分天然呈**零膨胀右偏长尾分布**）。
- **工程解释**：成熟仓库中 75%–85% 的日常变更属于低风险常规修改，得分理应集中在 `0–5` 分；若强行将权重/阈值拉成钟形正态分布，会导致约半数日常 PR 被标为中高危，直接引发告警疲劳。

| 分数区间 (`score`) | PR 数量 | 占比 | 对应审稿分流角色 |
| :---: | :---: | :---: | :--- |
| `0` | 66 | 43.4% | 零告警（无研究规则触发，直接常规放行） |
| `1-5` | 66 | 43.4% | 低分常规（如仅命中测试协同缺失或单条轻异味） |
| `6-15` | 18 | 11.8% | 中危复核带（单条高危安全/SQL 或双条中危叠加） |
| `16-30` | 1 | 0.7% | 高危多维叠加带（多域风险并发，需资深审稿） |
| `31+` | 1 | 0.7% | 极高危重构带（跨迁移/API/代码质量多域重度变更） |

## 2. 四组队列分层与非参数区分度检验（`calibrated_balanced_23`）

| 队列 (`cohort`) | OK PR | Mean | Median | P90 | Low / Med / High | 中高危占比 (`Med+High`) | Gatekeeper Lift |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `defectdojo_drf` | 28 | 1.75 | 0.5 | 7.0 | 25 / 3 / 0 | 10.7% | 0 |
| `netbox_random` | 80 | 1.89 | 1.0 | 4.0 | 74 / 4 / 2 | 7.5% | 2 |
| `netbox_targeted` | 24 | 4.46 | 2.0 | 13.0 | 15 / 3 / 6 | 37.5% | 6 |
| `saleor_non_drf` | 20 | 1.05 | 0.0 | 3.0 | 18 / 2 / 0 | 10.0% | 0 |

- **NetBox 靶向高危 vs 随机日常区分度**：中高危占比提升倍数 **`5.0×`**（双比例 z 检验 `z=3.669`、双侧 **`p=0.000243`**）；全量原始分 Mann-Whitney U 检验 `U=1189.5`、`z=1.858`、`p=0.063228`（Cliff's δ=`0.2391`，`small`）；剔除 1 分 `workflow.test_collaboration_gap` 后的纯结构分 Mann-Whitney U：`z=2.925`、**`p=0.003439`**（Cliff's δ=`0.3156`）——说明低分区 `0` vs `1` 存在过程规则稀释，但在中高危分流带区分高度显著。
- **Gatekeeper 单刀消融（全集 152 条）**：关闭时 `Low 132 / Med 18 / High 2` → 开启后 `Low 132 / Med 12 / High 8`，独立净抬升 **`6` / `8`** 条 PR。

## 3. 样本外泛化检验（Batch 1 校准集 vs 全新未见 Batch 2 盲测集）

> Batch 1 为 Task 034/035 定标集，Batch 2 为本次全新抽取、定标时完全不可见的独立盲测集，直接零样本套用 Task 035 现行权重。

| 批次 | OK PR | 全集 Mean / P90 | Low / Med / High | NetBox 随机 `Med+High` | NetBox 靶向 `Med+High` | 靶向提升倍数 | Gatekeeper 净抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Batch 1（原校准集） | 76 | 2.54 / 7.0 | 64 / 6 / 6 | 8.3% | 50.0% | 6.0× | 4 / 6 |
| Batch 2（全新盲测集） | 76 | 1.78 / 7.0 | 68 / 6 / 2 | 6.8% | 25.0% | 3.67× | 2 / 2 |

## 4. 权重方法论消融与 ±1 扰动敏感性分析

| 权重方案 | Digest | 规则数 | Low / Med / High | NetBox 随机 `Med+High` | NetBox 靶向 `Med+High` | 靶向提升 | Cliff's δ | Spearman ρ (vs 校准) | Top-15% 重叠 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `calibrated_balanced_23` | `f985c64093ce` | 23 | 132 / 12 / 8 | 7.5% | 37.5% | 5.0× | 0.2391 | 1.0 | 100.0% |
| `severity_tiered_23` | `13d9730648e5` | 23 | 135 / 9 / 8 | 7.5% | 33.3% | 4.44× | 0.2349 | 0.9983 | 87.0% |
| `equal_weights_23` | `e864ad311d01` | 23 | 132 / 12 / 8 | 10.0% | 33.3% | 3.33× | 0.1297 | 0.9567 | 78.3% |
| `legacy_baseline_29` | `5a629d3cd7f2` | 29 | 72 / 65 / 15 | 43.8% | 83.3% | 1.9× | 0.4938 | 0.1337 | 65.2% |

- **±1 随机权重扰动稳健性（`10` 次试验，`seed=20261202`）**：平均 Spearman 秩相关 **`ρ=0.9843`**（最低 `0.9558`），Top-15% 重点复核队列平均重叠率 **`88.3%`**（最低 `82.6%`），说明重点排序对单条规则 ±1 微调高度不敏感，无脆弱过拟合。
- **事前权重决策门禁结论**：`keep_calibrated`（校验基准：`batch2_held_out`；随机分流预算达标=`True`、靶向提升 ≥ 2×=`True`、中高危分流比例 p<0.05=`True`、扰动稳健 ρ≥0.90=`True`；全量原始分 MW p<0.05=`False`）。

## 5. 24 条研究规则在全量语料上的覆盖变化（Batch 1 → 全集）

- **已触发规则数**：`16` / `24`；**Batch 2 新点亮规则**：无；**全集仍 0 命中规则（8 条）**：`api.drf_public_parameter_added`, `auth.django_csrf_exempt_added`, `auth.drf_permission_decorator_removed`, `auth.drf_permission_policy_downgrade`, `auth.drf_queryset_scope_tighten_bypassed`, `code.dynamic_execution`, `config.django_sensitive_settings_changed`, `data.django_field_rename_without_db_column`。

| Rule ID | 生命周期 | Batch 1 Hit PR | Batch 2 Hit PR | 全集 Hit PR | 全集 Findings | 适用覆盖率 | 全集命中率 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `code.global_mutable_state` | `implemented` | 29 | 30 | 59 | 561 | 90.1% | 38.8% |
| `workflow.test_collaboration_gap` | `validated` | 23 | 22 | 45 | 45 | 53.3% | 29.6% |
| `api.django_url_pattern_changed` | `validated` | 8 | 9 | 17 | 174 | 11.2% | 11.2% |
| `code.deep_control_flow` | `validated` | 4 | 6 | 10 | 31 | 73.0% | 6.6% |
| `data.django_destructive_migration` | `validated` | 6 | 2 | 8 | 73 | 19.1% | 5.3% |
| `code.swallowed_exception` | `validated` | 2 | 4 | 6 | 6 | 19.7% | 4.0% |
| `data.django_signal_receiver_leak` | `validated` | 4 | 2 | 6 | 6 | 4.0% | 4.0% |
| `data.django_non_null_constraint_tightened` | `validated` | 3 | 2 | 5 | 59 | 31.6% | 3.3% |
| `api.drf_public_parameter_removed` | `validated` | 2 | 1 | 3 | 10 | 2.0% | 2.0% |
| `api.drf_viewset_action_changed` | `validated` | 2 | 1 | 3 | 3 | 2.0% | 2.0% |
| `code.mutable_default_argument` | `validated` | 1 | 2 | 3 | 3 | 6.6% | 2.0% |
| `data.django_raw_sql_execution` | `validated` | 3 | 0 | 3 | 3 | 85.5% | 2.0% |
| `code.hardcoded_secret` | `validated` | 1 | 1 | 2 | 3 | 100.0% | 1.3% |
| `code.assert_in_production` | `validated` | 1 | 0 | 1 | 9 | 11.2% | 0.7% |
| `code.bare_exception` | `validated` | 1 | 0 | 1 | 1 | 19.7% | 0.7% |
| `code.unmanaged_open` | `validated` | 1 | 0 | 1 | 1 | 88.8% | 0.7% |
| `api.drf_public_parameter_added` | `validated` | 0 | 0 | 0 | 0 | 9.9% | 0.0% |
| `auth.django_csrf_exempt_added` | `validated` | 0 | 0 | 0 | 0 | 23.7% | 0.0% |
| `auth.drf_permission_decorator_removed` | `validated` | 0 | 0 | 0 | 0 | 8.6% | 0.0% |
| `auth.drf_permission_policy_downgrade` | `validated` | 0 | 0 | 0 | 0 | 1.3% | 0.0% |
| `auth.drf_queryset_scope_tighten_bypassed` | `validated` | 0 | 0 | 0 | 0 | 0.0% | 0.0% |
| `code.dynamic_execution` | `validated` | 0 | 0 | 0 | 0 | 89.5% | 0.0% |
| `config.django_sensitive_settings_changed` | `validated` | 0 | 0 | 0 | 0 | 0.0% | 0.0% |
| `data.django_field_rename_without_db_column` | `validated` | 0 | 0 | 0 | 0 | 0.7% | 0.0% |

### `Unanalyzed` 原因构成

| 原因码 (`reason`) | 规则×PR 次数 |
| :--- | :---: |
| `context_not_established` | 1917 |
| `missing_framework_context` | 650 |
| `unsupported_stage04_details` | 96 |
| `path_classification_unavailable` | 71 |
