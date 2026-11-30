# Prisk v1.4 端到端闭集黄金验证报告 (`golden-benchmark-report.md`)

> 本报告由 `backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` 自动运行生成，全部用例在独立临时 Git 仓库构造真实双提交差异并经完整 `analyze_branches()` 管线执行，可随时一键重跑复现。

## 1. 总览

| 指标 | 结果 |
| :--- | :--- |
| Schema | `prisk.golden-benchmark.v1` |
| 执行管线 | `analyze_branches (stage08.branch-report.v1)` |
| 生成时间 (UTC) | `2026-11-30T10:53:07Z` |
| 覆盖研究规则数 | **24** 条（全量 `implemented` 研究规则） |
| 用例通过数 | **76 / 76**（通过率 **100.0%**） |
| 失败用例数 | **0** |
| 总耗时 | `18056.4 ms` |

## 2. 按规则阵营汇总

| 规则阵营 | 规则数 | 用例数（含 Gatekeeper / 阈值专项） | 通过数 |
| :--- | :---: | :---: | :---: |
| `code_smell` | 9 | 29 | 29 / 29 |
| `backend_contract` | 11 | 34 | 34 / 34 |
| `breaking_impact` | 4 | 13 | 13 / 13 |

## 3. 24 条研究规则逐条闭集核验表

| 规则 ID | 阵营 | 正例 (`Hit`) | 反例 (`NotFound`) | 退避 (`Unanalyzed`) | 实测退避原因码 | 专项校验 | 结论 |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| `code.swallowed_exception` | `code_smell` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `code.bare_exception` | `code_smell` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `code.dynamic_execution` | `code_smell` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `code.hardcoded_secret` | `code_smell` | PASS | PASS | PASS | `syntax_error` | threshold | **PASS** |
| `code.unmanaged_open` | `code_smell` | PASS | PASS | PASS | `unsupported_stage04_details` | - | **PASS** |
| `code.deep_control_flow` | `code_smell` | PASS | PASS | PASS | `syntax_error` | threshold | **PASS** |
| `code.global_mutable_state` | `code_smell` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `code.assert_in_production` | `code_smell` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `code.mutable_default_argument` | `code_smell` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `api.drf_public_parameter_added` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `api.drf_public_parameter_removed` | `backend_contract` | PASS | PASS | PASS | `unsupported_stage04_details` | - | **PASS** |
| `api.django_url_pattern_changed` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `api.drf_viewset_action_changed` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `auth.drf_permission_decorator_removed` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `auth.drf_permission_policy_downgrade` | `backend_contract` | PASS | PASS | PASS | `unsupported_stage04_details` | gatekeeper | **PASS** |
| `data.django_raw_sql_execution` | `backend_contract` | PASS | PASS | PASS | `syntax_error` | - | **PASS** |
| `config.django_sensitive_settings_changed` | `backend_contract` | PASS | PASS | PASS | `unsupported_stage04_details` | - | **PASS** |
| `auth.django_csrf_exempt_added` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `auth.drf_queryset_scope_tighten_bypassed` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `data.django_signal_receiver_leak` | `backend_contract` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |
| `workflow.test_collaboration_gap` | `breaking_impact` | PASS | PASS | PASS | `path_classification_unavailable` | - | **PASS** |
| `data.django_destructive_migration` | `breaking_impact` | PASS | PASS | PASS | `missing_framework_context` | gatekeeper | **PASS** |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | PASS | PASS | PASS | `unsupported_stage04_details` | - | **PASS** |
| `data.django_field_rename_without_db_column` | `breaking_impact` | PASS | PASS | PASS | `missing_framework_context` | - | **PASS** |

## 4. Gatekeeper 一票抬升与可配阈值专项用例

| 用例 ID | 规则 ID | 类型 | 预期状态 | 实测状态 | 风险等级 | Gatekeeper 抬升 | 结论 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `gatekeeper.django_destructive_migration` | `data.django_destructive_migration` | `gatekeeper` | `Hit` | `Hit` | `high` | `True` | **PASS** |
| `gatekeeper.drf_permission_policy_downgrade` | `auth.drf_permission_policy_downgrade` | `gatekeeper` | `Hit` | `Hit` | `high` | `True` | **PASS** |
| `threshold.deep_control_flow_relaxed` | `code.deep_control_flow` | `threshold` | `NotFound` | `NotFound` | `low` | `False` | **PASS** |
| `threshold.hardcoded_secret_min_length` | `code.hardcoded_secret` | `threshold` | `NotFound` | `NotFound` | `low` | `False` | **PASS** |
