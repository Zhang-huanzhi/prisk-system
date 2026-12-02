# Prisk v1.4 高噪治理、24 条研究规则权重校准与消融对比报告

> 本报告基于完全相同的 **152 条** 四轨隔离真实 PR 快照（`reports.jsonl`）离线重算生成，所有配置均固化 `config.snapshot.v1` 16 位 SHA-256 `config_digest`，可随时一键重跑复现。

## 1. 高噪治理与告警收敛效果

| 规则集合阶段 | 启用规则数 | 总 Findings 数 | 相对 29 规则降幅 | 说明 |
| :--- | :---: | :---: | :---: | :--- |
| 旧 29 规则全量目录 | 29 | 1915 | - | 含 5 条历史演示规则（927 条）+ 24 条研究规则 |
| 剔除 5 条历史演示规则 | 24 | 988 | 48.4% | 聚焦 24 条研究规则（发现 `code.global_mutable_state` 独占 561 条） |
| **默认禁用高噪规则（校准后推荐）** | **23** | **427** | **77.7%** | 剔除历史 5 条 + 默认关闭 `code.global_mutable_state`（研究规则告警降噪 **56.8%**） |

## 2. 校准前 vs 校准后多预设对比（含 `config_digest`）

| Label | Preset | Digest (`config_digest`) | 启用规则 | Mean | Median | P90 | Low / Med / High | Gatekeeper Lift |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `legacy_baseline` | `legacy_baseline` | `5a629d3cd7f21dbd` | 29 | 30.2 | 30.0 | 60.0 | 72 / 65 / 15 | 8 |
| `pre_calibration_balanced` | `balanced` | `ad361af7325f7fbf` | 29 | 8.12 | 7.0 | 16.0 | 144 / 0 / 8 | 8 |
| `calibrated_balanced` | `balanced` | `f985c64093ce8ca9` | 23 | 2.16 | 1.0 | 7.0 | 132 / 12 / 8 | 8 |
| `calibrated_security_focus` | `security_focus` | `436a1ddef8ad0b4a` | 23 | 2.01 | 2.0 | 5.0 | 139 / 5 / 8 | 8 |
| `calibrated_framework_upgrade` | `framework_upgrade` | `381fea8e2215dd0e` | 23 | 2.91 | 2.0 | 8.0 | 124 / 20 / 8 | 8 |
| `calibrated_daily_review` | `daily_review` | `a2bef99bd3647a18` | 23 | 3.64 | 4.0 | 7.0 | 134 / 10 / 8 | 8 |

## 3. Gatekeeper 一票抬升单刀消融（相同校准 `balanced` 配置）

- 配置指纹：`f985c64093ce8ca9`（仅切换 `gatekeeper_lift` 开关，权重与阈值完全不变）
- **关闭 Gatekeeper (`OFF`)**：`Low: 132 / Medium: 18 / High: 2`
- **开启 Gatekeeper (`ON`)**：`Low: 132 / Medium: 12 / High: 8`
- **独立净抬升 PR 数**：`6` / `8` 条触发 Gatekeeper 规则的 PR（其中仅靠低分值未达 `high` 阈值的 PR 被 Gatekeeper 兜底拦截）

| PR | 队列 | 纯分值 | 无 Gatekeeper 等级 | 开启 Gatekeeper 等级 | 净抬升 | 命中规则 |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| [netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615) | `netbox_random` | 31 | `high` | `high` | already high | `api.django_url_pattern_changed`, `api.drf_public_parameter_removed`, `code.assert_in_production`, `code.deep_control_flow`, `code.mutable_default_argument`, `data.django_destructive_migration`, `data.django_non_null_constraint_tightened`, `data.django_signal_receiver_leak` |
| [netbox-community/netbox#5212](https://github.com/netbox-community/netbox/pull/5212) | `netbox_targeted` | 20 | `high` | `high` | already high | `api.django_url_pattern_changed`, `data.django_destructive_migration`, `data.django_raw_sql_execution`, `data.django_signal_receiver_leak` |
| [netbox-community/netbox#4799](https://github.com/netbox-community/netbox/pull/4799) | `netbox_targeted` | 15 | `medium` | `high` | **YES** | `api.django_url_pattern_changed`, `api.drf_viewset_action_changed`, `data.django_destructive_migration` |
| [netbox-community/netbox#14328](https://github.com/netbox-community/netbox/pull/14328) | `netbox_targeted` | 13 | `medium` | `high` | **YES** | `code.swallowed_exception`, `data.django_destructive_migration`, `data.django_signal_receiver_leak` |
| [netbox-community/netbox#16710](https://github.com/netbox-community/netbox/pull/16710) | `netbox_random` | 13 | `medium` | `high` | **YES** | `data.django_destructive_migration`, `data.django_raw_sql_execution` |
| [netbox-community/netbox#17902](https://github.com/netbox-community/netbox/pull/17902) | `netbox_targeted` | 11 | `medium` | `high` | **YES** | `api.django_url_pattern_changed`, `data.django_destructive_migration` |
| [netbox-community/netbox#4972](https://github.com/netbox-community/netbox/pull/4972) | `netbox_targeted` | 7 | `medium` | `high` | **YES** | `data.django_destructive_migration` |
| [netbox-community/netbox#18009](https://github.com/netbox-community/netbox/pull/18009) | `netbox_targeted` | 7 | `medium` | `high` | **YES** | `data.django_destructive_migration` |

## 4. 四组队列校准后分层表现（`calibrated_balanced`）

| 队列 (`cohort`) | OK PR | Mean Score | Low / Med / High | 中高危占比 (`Med+High`) | Gatekeeper Lift |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `defectdojo_drf` | 28 | 1.75 | 25 / 3 / 0 | 10.7% | 0 |
| `netbox_random` | 80 | 1.89 | 74 / 4 / 2 | 7.5% | 2 |
| `netbox_targeted` | 24 | 4.46 | 15 / 3 / 6 | 37.5% | 6 |
| `saleor_non_drf` | 20 | 1.05 | 18 / 2 / 0 | 10.0% | 0 |

## 5. 校准后重点复核队列明细（`Medium` + `High` PR）

| 等级 | Score | Gatekeeper | PR | 队列 | 命中研究规则 |
| :---: | :---: | :---: | :--- | :--- | :--- |
| **high** | 31 | YES | [netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615) | `netbox_random` | `api.django_url_pattern_changed`, `api.drf_public_parameter_removed`, `code.assert_in_production`, `code.deep_control_flow`, `code.mutable_default_argument`, `data.django_destructive_migration`, `data.django_non_null_constraint_tightened`, `data.django_signal_receiver_leak` |
| **high** | 20 | YES | [netbox-community/netbox#5212](https://github.com/netbox-community/netbox/pull/5212) | `netbox_targeted` | `api.django_url_pattern_changed`, `data.django_destructive_migration`, `data.django_raw_sql_execution`, `data.django_signal_receiver_leak` |
| **high** | 15 | YES | [netbox-community/netbox#4799](https://github.com/netbox-community/netbox/pull/4799) | `netbox_targeted` | `api.django_url_pattern_changed`, `api.drf_viewset_action_changed`, `data.django_destructive_migration` |
| **high** | 13 | YES | [netbox-community/netbox#14328](https://github.com/netbox-community/netbox/pull/14328) | `netbox_targeted` | `code.swallowed_exception`, `data.django_destructive_migration`, `data.django_signal_receiver_leak` |
| **high** | 13 | YES | [netbox-community/netbox#16710](https://github.com/netbox-community/netbox/pull/16710) | `netbox_random` | `data.django_destructive_migration`, `data.django_raw_sql_execution` |
| **high** | 11 | YES | [netbox-community/netbox#17902](https://github.com/netbox-community/netbox/pull/17902) | `netbox_targeted` | `api.django_url_pattern_changed`, `data.django_destructive_migration` |
| **high** | 7 | YES | [netbox-community/netbox#4972](https://github.com/netbox-community/netbox/pull/4972) | `netbox_targeted` | `data.django_destructive_migration` |
| **high** | 7 | YES | [netbox-community/netbox#18009](https://github.com/netbox-community/netbox/pull/18009) | `netbox_targeted` | `data.django_destructive_migration` |
| **medium** | 8 | - | [saleor/saleor#5178](https://github.com/saleor/saleor/pull/5178) | `saleor_non_drf` | `code.hardcoded_secret`, `code.mutable_default_argument` |
| **medium** | 8 | - | [netbox-community/netbox#5937](https://github.com/netbox-community/netbox/pull/5937) | `netbox_random` | `api.django_url_pattern_changed`, `data.django_non_null_constraint_tightened` |
| **medium** | 8 | - | [DefectDojo/django-DefectDojo#6413](https://github.com/DefectDojo/django-DefectDojo/pull/6413) | `defectdojo_drf` | `api.django_url_pattern_changed`, `code.bare_exception` |
| **medium** | 7 | - | [DefectDojo/django-DefectDojo#1733](https://github.com/DefectDojo/django-DefectDojo/pull/1733) | `defectdojo_drf` | `api.drf_public_parameter_removed`, `code.deep_control_flow` |
| **medium** | 7 | - | [netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350) | `netbox_random` | `api.django_url_pattern_changed`, `code.deep_control_flow` |
| **medium** | 7 | - | [netbox-community/netbox#3423](https://github.com/netbox-community/netbox/pull/3423) | `netbox_random` | `api.django_url_pattern_changed`, `code.swallowed_exception` |
| **medium** | 7 | - | [netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705) | `netbox_targeted` | `api.django_url_pattern_changed`, `code.deep_control_flow` |
| **medium** | 7 | - | [DefectDojo/django-DefectDojo#6067](https://github.com/DefectDojo/django-DefectDojo/pull/6067) | `defectdojo_drf` | `api.drf_viewset_action_changed`, `code.deep_control_flow` |
| **medium** | 7 | - | [netbox-community/netbox#16800](https://github.com/netbox-community/netbox/pull/16800) | `netbox_random` | `api.django_url_pattern_changed`, `data.django_signal_receiver_leak` |
| **medium** | 6 | - | [netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122) | `netbox_targeted` | `data.django_non_null_constraint_tightened`, `workflow.test_collaboration_gap` |
| **medium** | 6 | - | [saleor/saleor#10097](https://github.com/saleor/saleor/pull/10097) | `saleor_non_drf` | `code.hardcoded_secret` |
| **medium** | 6 | - | [netbox-community/netbox#22459](https://github.com/netbox-community/netbox/pull/22459) | `netbox_targeted` | `data.django_raw_sql_execution` |
