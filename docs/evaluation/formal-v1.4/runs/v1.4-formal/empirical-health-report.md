# Prisk v1.4 实证评估体检汇总报告

## 1. 数据集概览

- 总 PR 数：`76`（`status == "ok"`：`76`，非 ok：`0`）
- 含完整 `rule_outcomes`：`76`；缺失回退：`0`
- 24 条研究规则总 Findings：`552`（命中规则数：`16` / `24`，零命中 `ok` PR 数：`26`）
- Gatekeeper 抬升触发 PR 数：`6`
- 全量 29 条目录总 Findings（含 5 条历史基线）：`980`

## 2. 四组队列分列体检总览

| 队列 (`cohort`) | 总 PR | OK PR | 研究规则 Findings | 研究零命中 PR | Gatekeeper Lift | `backend_contract` Hit PR 合计 | `backend_contract` Unanalyzed 规则×PR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `defectdojo_drf` | 16 | 16 | 38 | 6 | 0 | 3 | 146 |
| `netbox_random` | 36 | 36 | 231 | 11 | 2 | 9 | 351 |
| `netbox_targeted` | 12 | 12 | 185 | 1 | 4 | 7 | 109 |
| `saleor_non_drf` | 12 | 12 | 98 | 8 | 0 | 0 | 112 |

## 3. 高频/高噪重点观察候选（待 Task 035 结合切片治噪）

| Rule ID | 阵营 | Hit PR | 命中率 (`ok`) | Findings | 均 Findings/PR |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `code.global_mutable_state` | `code_smell` | 29 | 38.2% | 324 | 4.26 |
| `workflow.test_collaboration_gap` | `breaking_impact` | 23 | 30.3% | 23 | 0.3 |

## 4. Unanalyzed 原因分布

| Reason | 规则×PR 次数 |
| :--- | :---: |
| `context_not_established` | 939 |
| `missing_framework_context` | 318 |
| `path_classification_unavailable` | 32 |
| `unsupported_stage04_details` | 55 |

## 5. 24 条研究规则三态命中与覆盖分布

| Rule ID | 阵营 (`family`) | 生命周期 | Hit PR | NotFound PR | Unanalyzed PR | 适用覆盖率 | 命中率 (`ok`) | 命中率 (`applicable`) | Findings |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `code.swallowed_exception` | `code_smell` | `implemented` | 2 | 13 | 61 | 19.7% | 2.6% | 13.3% | 2 |
| `code.bare_exception` | `code_smell` | `implemented` | 1 | 14 | 61 | 19.7% | 1.3% | 6.7% | 1 |
| `code.dynamic_execution` | `code_smell` | `implemented` | 0 | 70 | 6 | 92.1% | 0.0% | 0.0% | 0 |
| `code.unmanaged_open` | `code_smell` | `implemented` | 1 | 69 | 6 | 92.1% | 1.3% | 1.4% | 1 |
| `code.deep_control_flow` | `code_smell` | `implemented` | 4 | 52 | 20 | 73.7% | 5.3% | 7.1% | 9 |
| `code.hardcoded_secret` | `code_smell` | `implemented` | 1 | 75 | 0 | 100.0% | 1.3% | 1.3% | 1 |
| `code.global_mutable_state` | `code_smell` | `implemented` | 29 | 41 | 6 | 92.1% | 38.2% | 41.4% | 324 |
| `data.django_raw_sql_execution` | `backend_contract` | `implemented` | 3 | 63 | 10 | 86.8% | 4.0% | 4.5% | 3 |
| `auth.django_csrf_exempt_added` | `backend_contract` | `implemented` | 0 | 19 | 57 | 25.0% | 0.0% | 0.0% | 0 |
| `api.drf_viewset_action_changed` | `backend_contract` | `implemented` | 2 | 0 | 74 | 2.6% | 2.6% | 100.0% | 2 |
| `data.django_destructive_migration` | `breaking_impact` | `implemented` | 6 | 11 | 59 | 22.4% | 7.9% | 35.3% | 69 |
| `auth.drf_permission_policy_downgrade` | `backend_contract` | `implemented` | 0 | 1 | 75 | 1.3% | 0.0% | 0.0% | 0 |
| `config.django_sensitive_settings_changed` | `backend_contract` | `implemented` | 0 | 0 | 76 | 0.0% | 0.0% | - | 0 |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | `implemented` | 3 | 21 | 52 | 31.6% | 4.0% | 12.5% | 29 |
| `auth.drf_permission_decorator_removed` | `backend_contract` | `implemented` | 0 | 8 | 68 | 10.5% | 0.0% | 0.0% | 0 |
| `auth.drf_queryset_scope_tighten_bypassed` | `backend_contract` | `implemented` | 0 | 0 | 76 | 0.0% | 0.0% | - | 0 |
| `data.django_signal_receiver_leak` | `backend_contract` | `implemented` | 4 | 0 | 72 | 5.3% | 5.3% | 100.0% | 4 |
| `data.django_field_rename_without_db_column` | `breaking_impact` | `implemented` | 0 | 1 | 75 | 1.3% | 0.0% | 0.0% | 0 |
| `api.drf_public_parameter_added` | `backend_contract` | `implemented` | 0 | 8 | 68 | 10.5% | 0.0% | 0.0% | 0 |
| `api.drf_public_parameter_removed` | `backend_contract` | `implemented` | 2 | 0 | 74 | 2.6% | 2.6% | 100.0% | 9 |
| `api.django_url_pattern_changed` | `backend_contract` | `implemented` | 8 | 0 | 68 | 10.5% | 10.5% | 100.0% | 65 |
| `code.assert_in_production` | `code_smell` | `implemented` | 1 | 8 | 67 | 11.8% | 1.3% | 11.1% | 9 |
| `code.mutable_default_argument` | `code_smell` | `implemented` | 1 | 2 | 73 | 4.0% | 1.3% | 33.3% | 1 |
| `workflow.test_collaboration_gap` | `breaking_impact` | `implemented` | 23 | 21 | 32 | 57.9% | 30.3% | 52.3% | 23 |

### 附：5 条历史演示规则（仅作 `legacy_baseline` 对照，不入新版校准主体）

| Rule ID | Hit PR | NotFound PR | Unanalyzed PR | Findings |
| :--- | :---: | :---: | :---: | :---: |
| `api.signature_changed` | 6 | 40 | 30 | 19 |
| `auth.permission_structure_changed` | 23 | 48 | 5 | 76 |
| `data.transaction_structure_changed` | 46 | 25 | 5 | 296 |
| `config.configuration_structure_changed` | 9 | 0 | 67 | 11 |
| `code.exception_structure_changed` | 16 | 60 | 0 | 26 |

## 7. 多配置预设对比（含 `config.snapshot.v1` 指纹）

| Label | Preset | Digest (`config_digest`) | OK PRs | Mean | Median | P90 | Low / Med / High | Gatekeeper Lift |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `legacy_baseline` | `legacy_baseline` | `5a629d3cd7f2` | 76 | 29.08 | 20.0 | 60.0 | 38 / 28 / 10 | 6 |
| `balanced` | `balanced` | `ad361af7325f` | 76 | 8.16 | 7.0 | 18.0 | 70 / 0 / 6 | 6 |
| `security_focus` | `security_focus` | `9c6c3cdc0a63` | 76 | 6.14 | 5.0 | 15.0 | 70 / 0 / 6 | 6 |
| `framework_upgrade` | `framework_upgrade` | `4f8fd1349b08` | 76 | 8.86 | 7.0 | 20.0 | 70 / 0 / 6 | 6 |
| `daily_review` | `daily_review` | `f4572f2e36a3` | 76 | 9.36 | 10.0 | 18.0 | 70 / 0 / 6 | 6 |
