# Prisk v2.2 公开开源 FastAPI 仓库独立实证评估简报

- **实证规模**：`120` 条隔离真实 PR（`status == "ok"`：`120`，失败：`0`）
- **激活栈触发覆盖**：激活规则 `15` / `34` 条触发；21 条 FastAPI 生态新规则触发 `10` / `21` 条（0 命中 `11` 条）
- **零误启用与四层守恒**：`django`/`drf` 进入 `rule_outcomes` 次数 `0`（`passed=True`）；四层状态守恒 `120` / `120`（`passed=True`）

## 1. 公开双仓隔离语料概览

| 仓库 (`repo`) | 总 PR | OK PR | 无偏随机 (`track_a_random`) | 靶向高危 (`track_b_targeted`) |
| :--- | :---: | :---: | :---: | :---: |
| `mealie-recipes/mealie` | 120 | 120 | 90 | 30 |

## 2. 零配置栈探测、零误启用与未覆盖依赖披露

| 仓库 | OK PR | 探测来源 (`source`) | 识别清单文件 | 激活包组合分布 | 均启用 / 均按栈跳过 | Top 未覆盖依赖 |
| :--- | :---: | :--- | :--- | :--- | :---: | :--- |
| `mealie-recipes/mealie` | 120 | `manifest`:120 | `pyproject.toml` | `alembic,fastapi,pydantic,python,sqlalchemy,workflow` (120) | 34 / 23 | `apprise`, `bcrypt`, `beautifulsoup4`, `extruct`, `httpx` |

- **零误启用检验**：`django`/`drf` 规则进入 `rule_outcomes` 共 `0` 次、产出 Findings `0` 条（**通过**）。
- **四层数量守恒**：`120` / `120` 条 OK PR 满足 `57 == active_pack_rules + excluded_by_stack`、`active_pack_rules == enabled + disabled` 与 `enabled == hit + not_found + unanalyzed`。

## 3. 先验权重评分分布与 Gatekeeper 体检（`balanced`，`exp_saturation_v1` `k=12`）

- **全集分布（n=120）**：零分占比 `52.5%`、`Mean=11.82`、`P50=0.0`、`P75=22.0`、`P90=34.0`、`P95=49.0`、`Max=89`、偏度 `Skewness=1.821`
- **全集分流**：`Low 106 / Med 12 / High 2`（Gatekeeper 触发 `1` 条，独立净抬升 `0` 条）
- **靶向高危 vs 无偏随机**：`Med+High` 占比 `10.0%` (3/30) vs `12.2%` (11/90)，提升倍数 **`0.82×`**（双比例 z 检验 `z=-0.328`, `p=0.742644`；Mann-Whitney U `z=-0.309`, `p=0.757112`, Cliff's δ=`-0.0348`）

| 仓库 | OK PR | Mean / P50 / P90 / Max | 随机 `Med+High` | 靶向 `Med+High` | 靶向提升 | Gatekeeper 净抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `mealie-recipes/mealie` | 120 | 11.82 / 0.0 / 34.0 / 89 | 12.2% (11/90) | 10.0% (3/30) | 0.82× | 0 / 1 |

### 3.1 Gatekeeper 触发明细（`data.alembic_destructive_migration` (1)）

| PR | 轨道 | 得分 | 无 GK 等级 → 有 GK 等级 | 净抬升 | 触发 Gatekeeper 规则 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| [mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345) | `track_a_random` | 89 | `high` → `high` | already high | `data.alembic_destructive_migration` |

## 4. 四套场景预设在 FastAPI 激活栈上的区分度检验

| 预设 ID | 启用规则数（众数/范围） | 阈值 (`med/high`) | Low / Med / High | `Med+High` 占比 | Mean / P90 / Max | Gatekeeper 抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `balanced` | 34 | 30/65 | 106 / 12 / 2 | 11.7% | 11.82 / 34.0 / 89 | 1 |
| `security_focus` | 13 | 25/55 | 120 / 0 / 0 | 0.0% | 0 / 0.0 / 0 | 0 |
| `release_migration` | 16 | 30/60 | 112 / 3 / 5 | 6.7% | 8.17 / 28.0 / 83 | 1 |
| `daily_review` | 14 | 35/65 | 114 / 6 / 0 | 5.0% | 8.3 / 22.0 / 60 | 0 |

| 预设对比 | 风险分级差异 PR（占比） | 得分变化 PR（占比） | 平均绝对分差 | 最大分差 |
| :--- | :---: | :---: | :---: | :---: |
| `balanced` vs `security_focus` | 14 (**11.7%**) | 57 (47.5%) | 11.82 | 89 |
| `balanced` vs `release_migration` | 9 (**7.5%**) | 37 (30.8%) | 3.65 | 39 |
| `balanced` vs `daily_review` | 14 (**11.7%**) | 57 (47.5%) | 11.07 | 63 |
| `security_focus` vs `release_migration` | 8 (**6.7%**) | 26 (21.7%) | 8.17 | 83 |
| `security_focus` vs `daily_review` | 6 (**5.0%**) | 37 (30.8%) | 8.3 | 60 |
| `release_migration` vs `daily_review` | 14 (**11.7%**) | 56 (46.7%) | 13.97 | 63 |

## 5. 21 条 FastAPI 生态新规则专项体检

| Rule ID | Pack | 语义标签 | 生命周期 | 激活 PR | Hit PR（Findings） | 随机命中率 | 靶向 Hit | NotFound | Unanalyzed（未涉及 / 边界） | 分仓命中 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `api.pydantic_required_field_added` | `pydantic` | `compatibility`·`breaking` | `validated` | 120 | 10 (12) | 8.9% | 2 | 15 | 95 (64/31) | mealie:10 |
| `api.pydantic_field_removed_or_type_changed` | `pydantic` | `compatibility`·`breaking` | `validated` | 120 | 7 (16) | 7.8% | 0 | 22 | 91 (62/29) | mealie:7 |
| `data.sqlalchemy_non_null_tightened` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 120 | 7 (15) | 4.4% | 3 | 15 | 98 (98/0) | mealie:7 |
| `api.fastapi_route_contract_changed` | `fastapi` | `compatibility`·`breaking` | `validated` | 120 | 6 (16) | 5.6% | 1 | 32 | 82 (82/0) | mealie:6 |
| `api.fastapi_router_or_middleware_removed` | `fastapi` | `compatibility`·`breaking` | `validated` | 120 | 4 (4) | 3.3% | 1 | 2 | 114 (113/1) | mealie:4 |
| `data.alembic_raw_sql_or_unique_lock` | `alembic` | `reliability`·`breaking` | `validated` | 120 | 3 (4) | 3.3% | 0 | 5 | 112 (112/0) | mealie:3 |
| `data.alembic_irreversible_migration` | `alembic` | `reliability`·`breaking` | `validated` | 120 | 2 (2) | 2.2% | 0 | 15 | 103 (103/0) | mealie:2 |
| `data.alembic_destructive_migration` | `alembic` | `reliability`·`breaking` | `validated` | 120 | 1 (1) | 1.1% | 0 | 16 | 103 (103/0) | mealie:1 |
| `data.alembic_non_null_constraint_tightened` | `alembic` | `compatibility`·`breaking` | `validated` | 120 | 1 (1) | 0.0% | 1 | 13 | 106 (106/0) | mealie:1 |
| `api.pydantic_validator_removed_or_weakened` | `pydantic` | `reliability`·`contract_change` | `validated` | 120 | 1 (1) | 1.1% | 0 | 27 | 92 (55/37) | mealie:1 |
| `api.fastapi_response_model_removed` | `fastapi` | `security`·`none` | `validated` | 120 | 0 (0) | 0.0% | 0 | 36 | 84 (84/0) | — |
| `auth.fastapi_auth_dependency_removed` | `fastapi` | `security`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 35 | 85 (84/1) | — |
| `auth.fastapi_router_dependencies_weakened` | `fastapi` | `security`·`none` | `validated` | 120 | 0 (0) | 0.0% | 0 | 3 | 117 (117/0) | — |
| `code.fastapi_blocking_call_in_async_route` | `fastapi` | `reliability`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 36 | 84 (84/0) | — |
| `config.fastapi_cors_wildcard_credentials` | `fastapi` | `security`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 0 | 120 (119/1) | — |
| `auth.pydantic_sensitive_field_exposed` | `pydantic` | `security`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 27 | 93 (64/29) | — |
| `config.pydantic_settings_weakened` | `pydantic` | `security`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 2 | 118 (83/35) | — |
| `data.sqlalchemy_cascade_delete_introduced` | `sqlalchemy` | `reliability`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 22 | 98 (98/0) | — |
| `data.sqlalchemy_column_removed_or_renamed` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 22 | 98 (98/0) | — |
| `data.sqlalchemy_raw_sql_execution` | `sqlalchemy` | `security`·`none` | `validated` | 120 | 0 (0) | 0.0% | 0 | 6 | 114 (114/0) | — |
| `data.sqlalchemy_unique_constraint_added` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 21 | 99 (99/0) | — |

## 6. 激活栈全部规则命中总览（含 `python` + `workflow` 通用层）

| Rule ID | Pack | 新规则 | 激活 PR | Hit PR | Findings | 随机命中率 | 靶向 Hit | NotFound | Unanalyzed（未涉及 / 边界） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `workflow.test_collaboration_gap` | `workflow` | — | 120 | 27 | 27 | 22.2% | 7 | 42 | 51 (0/51) |
| `api.pydantic_required_field_added` | `pydantic` | v2.2 | 120 | 10 | 12 | 8.9% | 2 | 15 | 95 (64/31) |
| `api.pydantic_field_removed_or_type_changed` | `pydantic` | v2.2 | 120 | 7 | 16 | 7.8% | 0 | 22 | 91 (62/29) |
| `data.sqlalchemy_non_null_tightened` | `sqlalchemy` | v2.2 | 120 | 7 | 15 | 4.4% | 3 | 15 | 98 (98/0) |
| `code.global_mutable_state` | `python` | — | 120 | 7 | 9 | 6.7% | 1 | 104 | 9 (9/0) |
| `api.fastapi_route_contract_changed` | `fastapi` | v2.2 | 120 | 6 | 16 | 5.6% | 1 | 32 | 82 (82/0) |
| `code.deep_control_flow` | `python` | — | 120 | 5 | 9 | 4.4% | 1 | 91 | 24 (24/0) |
| `code.swallowed_exception` | `python` | — | 120 | 5 | 6 | 3.3% | 2 | 29 | 86 (86/0) |
| `api.fastapi_router_or_middleware_removed` | `fastapi` | v2.2 | 120 | 4 | 4 | 3.3% | 1 | 2 | 114 (113/1) |
| `data.alembic_raw_sql_or_unique_lock` | `alembic` | v2.2 | 120 | 3 | 4 | 3.3% | 0 | 5 | 112 (112/0) |
| `data.alembic_irreversible_migration` | `alembic` | v2.2 | 120 | 2 | 2 | 2.2% | 0 | 15 | 103 (103/0) |
| `api.pydantic_validator_removed_or_weakened` | `pydantic` | v2.2 | 120 | 1 | 1 | 1.1% | 0 | 27 | 92 (55/37) |
| `code.unmanaged_open` | `python` | — | 120 | 1 | 1 | 1.1% | 0 | 112 | 7 (4/3) |
| `data.alembic_destructive_migration` | `alembic` | v2.2 | 120 | 1 | 1 | 1.1% | 0 | 16 | 103 (103/0) |
| `data.alembic_non_null_constraint_tightened` | `alembic` | v2.2 | 120 | 1 | 1 | 0.0% | 1 | 13 | 106 (106/0) |
| `api.fastapi_response_model_removed` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 36 | 84 (84/0) |
| `auth.fastapi_auth_dependency_removed` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 35 | 85 (84/1) |
| `auth.fastapi_router_dependencies_weakened` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 3 | 117 (117/0) |
| `auth.pydantic_sensitive_field_exposed` | `pydantic` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 27 | 93 (64/29) |
| `code.assert_in_production` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 56 | 64 (64/0) |
| `code.bare_exception` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 34 | 86 (86/0) |
| `code.dynamic_execution` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 116 | 4 (4/0) |
| `code.fastapi_blocking_call_in_async_route` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 36 | 84 (84/0) |
| `code.hardcoded_secret` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 119 | 1 (1/0) |
| `code.http_request_without_timeout` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 80 | 40 (40/0) |
| `code.mutable_default_argument` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 35 | 85 (85/0) |
| `code.tls_verification_disabled` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 80 | 40 (40/0) |
| `code.unsafe_subprocess_or_deserialization` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 80 | 40 (40/0) |
| `config.fastapi_cors_wildcard_credentials` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 0 | 120 (119/1) |
| `config.pydantic_settings_weakened` | `pydantic` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 2 | 118 (83/35) |
| `data.sqlalchemy_cascade_delete_introduced` | `sqlalchemy` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 22 | 98 (98/0) |
| `data.sqlalchemy_column_removed_or_renamed` | `sqlalchemy` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 22 | 98 (98/0) |
| `data.sqlalchemy_raw_sql_execution` | `sqlalchemy` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 6 | 114 (114/0) |
| `data.sqlalchemy_unique_constraint_added` | `sqlalchemy` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 21 | 99 (99/0) |

## 7. 跨范式对照：FastAPI（`formal-v2.2`）vs DRF（冻结 `formal-v2.0`）

| 指标维度 | FastAPI（`formal-v2.2`，n=120） | DRF（`formal-v2.0`，n=240） |
| :--- | :---: | :---: |
| 零分 PR 占比 | 52.5% | 40.4% |
| Mean / P50 / P90 / Max | 11.82 / 0.0 / 34.0 / 89 | 11.72 / 8.0 / 34.0 / 71 |
| `Med+High` 重点复核占比 | 11.7% (14/120) | 12.9% (31/240) |
| 跨文件自动解析基类数 (`resolved_in_repo`) | 174 / 407 类 | 415 / 2191 类 |

### 7.1 通用层（`python` 12 + `workflow` 1）跨范式复用对比

| Rule ID | FastAPI Hit PR（命中率 / Findings） | DRF Hit PR（命中率 / Findings） |
| :--- | :---: | :---: |
| `workflow.test_collaboration_gap` | 27 (22.5% / 27) | 73 (30.4% / 73) |
| `code.deep_control_flow` | 5 (4.2% / 9) | 27 (11.2% / 107) |
| `code.swallowed_exception` | 5 (4.2% / 6) | 15 (6.2% / 42) |
| `code.global_mutable_state` | 7 (5.8% / 9) | 11 (4.6% / 14) |
| `code.unmanaged_open` | 1 (0.8% / 1) | 15 (6.2% / 38) |
| `code.bare_exception` | 0 (0.0% / 0) | 6 (2.5% / 13) |
| `code.mutable_default_argument` | 0 (0.0% / 0) | 3 (1.2% / 4) |
| `code.http_request_without_timeout` | 0 (0.0% / 0) | 2 (0.8% / 2) |
| `code.assert_in_production` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.dynamic_execution` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.hardcoded_secret` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.tls_verification_disabled` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.unsafe_subprocess_or_deserialization` | 0 (0.0% / 0) | 0 (0.0% / 0) |

### 7.2 `Unanalyzed` 原因构成跨范式对比

| 原因码 (`reason`) | FastAPI 规则×PR（占比） | DRF 规则×PR（占比） |
| :--- | :---: | :---: |
| `context_not_established` | 2425 (91.4%) | 5615 (88.4%) |
| `missing_framework_context` | 138 (5.2%) | 473 (7.4%) |
| `path_classification_unavailable` | 51 (1.9%) | 92 (1.5%) |
| `unsupported_structure_details` | 39 (1.5%) | 174 (2.7%) |
