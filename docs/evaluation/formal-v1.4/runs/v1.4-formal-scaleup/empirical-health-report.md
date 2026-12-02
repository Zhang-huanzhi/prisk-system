# Prisk v1.4 实证评估体检汇总报告

## 1. 数据集概览

- 总 PR 数：`152`（`status == "ok"`：`152`，非 ok：`0`）
- 含完整 `rule_outcomes`：`152`；缺失回退：`0`
- 24 条研究规则总 Findings：`988`（命中规则数：`16` / `24`，零命中 `ok` PR 数：`48`）
- Gatekeeper 抬升触发 PR 数：`8`
- 全量 29 条目录总 Findings（含 5 条历史基线）：`1915`

## 2. 四组队列分列体检总览

| 队列 (`cohort`) | 总 PR | OK PR | 研究规则 Findings | 研究零命中 PR | Gatekeeper Lift | `backend_contract` Hit PR 合计 | `backend_contract` Unanalyzed 规则×PR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `defectdojo_drf` | 28 | 28 | 53 | 11 | 0 | 5 | 256 |
| `netbox_random` | 80 | 80 | 433 | 24 | 2 | 17 | 779 |
| `netbox_targeted` | 24 | 24 | 351 | 3 | 6 | 10 | 224 |
| `saleor_non_drf` | 20 | 20 | 151 | 10 | 0 | 0 | 188 |

## 3. 高频/高噪重点观察候选（待 Task 035 结合切片治噪）

| Rule ID | 阵营 | Hit PR | 命中率 (`ok`) | Findings | 均 Findings/PR |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `code.global_mutable_state` | `code_smell` | 59 | 38.8% | 561 | 3.69 |

## 4. Unanalyzed 原因分布

| Reason | 规则×PR 次数 |
| :--- | :---: |
| `context_not_established` | 1917 |
| `missing_framework_context` | 650 |
| `path_classification_unavailable` | 71 |
| `unsupported_stage04_details` | 96 |

## 5. 24 条研究规则三态命中与覆盖分布

| Rule ID | 阵营 (`family`) | 生命周期 | Hit PR | NotFound PR | Unanalyzed PR | 适用覆盖率 | 命中率 (`ok`) | 命中率 (`applicable`) | Findings |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `code.swallowed_exception` | `code_smell` | `validated` | 6 | 24 | 122 | 19.7% | 4.0% | 20.0% | 6 |
| `code.bare_exception` | `code_smell` | `validated` | 1 | 29 | 122 | 19.7% | 0.7% | 3.3% | 1 |
| `code.dynamic_execution` | `code_smell` | `validated` | 0 | 136 | 16 | 89.5% | 0.0% | 0.0% | 0 |
| `code.unmanaged_open` | `code_smell` | `validated` | 1 | 134 | 17 | 88.8% | 0.7% | 0.7% | 1 |
| `code.deep_control_flow` | `code_smell` | `validated` | 10 | 101 | 41 | 73.0% | 6.6% | 9.0% | 31 |
| `code.hardcoded_secret` | `code_smell` | `validated` | 2 | 150 | 0 | 100.0% | 1.3% | 1.3% | 3 |
| `code.global_mutable_state` | `code_smell` | `implemented` | 59 | 78 | 15 | 90.1% | 38.8% | 43.1% | 561 |
| `data.django_raw_sql_execution` | `backend_contract` | `validated` | 3 | 127 | 22 | 85.5% | 2.0% | 2.3% | 3 |
| `auth.django_csrf_exempt_added` | `backend_contract` | `validated` | 0 | 36 | 116 | 23.7% | 0.0% | 0.0% | 0 |
| `api.drf_viewset_action_changed` | `backend_contract` | `validated` | 3 | 0 | 149 | 2.0% | 2.0% | 100.0% | 3 |
| `data.django_destructive_migration` | `breaking_impact` | `validated` | 8 | 21 | 123 | 19.1% | 5.3% | 27.6% | 73 |
| `auth.drf_permission_policy_downgrade` | `backend_contract` | `validated` | 0 | 2 | 150 | 1.3% | 0.0% | 0.0% | 0 |
| `config.django_sensitive_settings_changed` | `backend_contract` | `validated` | 0 | 0 | 152 | 0.0% | 0.0% | - | 0 |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | `validated` | 5 | 43 | 104 | 31.6% | 3.3% | 10.4% | 59 |
| `auth.drf_permission_decorator_removed` | `backend_contract` | `validated` | 0 | 13 | 139 | 8.6% | 0.0% | 0.0% | 0 |
| `auth.drf_queryset_scope_tighten_bypassed` | `backend_contract` | `validated` | 0 | 0 | 152 | 0.0% | 0.0% | - | 0 |
| `data.django_signal_receiver_leak` | `backend_contract` | `validated` | 6 | 0 | 146 | 4.0% | 4.0% | 100.0% | 6 |
| `data.django_field_rename_without_db_column` | `breaking_impact` | `validated` | 0 | 1 | 151 | 0.7% | 0.0% | 0.0% | 0 |
| `api.drf_public_parameter_added` | `backend_contract` | `validated` | 0 | 15 | 137 | 9.9% | 0.0% | 0.0% | 0 |
| `api.drf_public_parameter_removed` | `backend_contract` | `validated` | 3 | 0 | 149 | 2.0% | 2.0% | 100.0% | 10 |
| `api.django_url_pattern_changed` | `backend_contract` | `validated` | 17 | 0 | 135 | 11.2% | 11.2% | 100.0% | 174 |
| `code.assert_in_production` | `code_smell` | `validated` | 1 | 16 | 135 | 11.2% | 0.7% | 5.9% | 9 |
| `code.mutable_default_argument` | `code_smell` | `validated` | 3 | 7 | 142 | 6.6% | 2.0% | 30.0% | 3 |
| `workflow.test_collaboration_gap` | `breaking_impact` | `validated` | 45 | 36 | 71 | 53.3% | 29.6% | 55.6% | 45 |

### 附：5 条历史演示规则（仅作 `legacy_baseline` 对照，不入新版校准主体）

| Rule ID | Hit PR | NotFound PR | Unanalyzed PR | Findings |
| :--- | :---: | :---: | :---: | :---: |
| `api.signature_changed` | 9 | 77 | 66 | 26 |
| `auth.permission_structure_changed` | 52 | 86 | 14 | 190 |
| `data.transaction_structure_changed` | 94 | 46 | 12 | 619 |
| `config.configuration_structure_changed` | 17 | 0 | 135 | 22 |
| `code.exception_structure_changed` | 35 | 117 | 0 | 70 |

## 7. 多配置预设对比（含 `config.snapshot.v1` 指纹）

| Label | Preset | Digest (`config_digest`) | OK PRs | Mean | Median | P90 | Low / Med / High | Gatekeeper Lift |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `legacy_baseline` | `legacy_baseline` | `5a629d3cd7f2` | 152 | 30.2 | 30.0 | 60.0 | 72 / 65 / 15 | 8 |
| `balanced` | `balanced` | `f985c64093ce` | 152 | 2.16 | 1.0 | 7.0 | 132 / 12 / 8 | 8 |
| `security_focus` | `security_focus` | `436a1ddef8ad` | 152 | 2.01 | 2.0 | 5.0 | 139 / 5 / 8 | 8 |
| `framework_upgrade` | `framework_upgrade` | `381fea8e2215` | 152 | 2.91 | 2.0 | 8.0 | 124 / 20 / 8 | 8 |
| `daily_review` | `daily_review` | `a2bef99bd364` | 152 | 3.64 | 4.0 | 7.0 | 134 / 10 / 8 | 8 |
