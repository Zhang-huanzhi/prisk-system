# Prisk v2.2 公开开源 FastAPI 仓库独立实证评估简报

- **实证规模**：`120` 条隔离真实 PR（`status == "ok"`：`120`，失败：`0`）
- **激活栈触发覆盖**：激活规则 `19` / `34` 条触发；21 条 FastAPI 生态新规则触发 `12` / `21` 条（0 命中 `9` 条）
- **零误启用与四层守恒**：`django`/`drf` 进入 `rule_outcomes` 次数 `0`（`passed=True`）；四层状态守恒 `120` / `120`（`passed=True`）

## 1. 公开双仓隔离语料概览

| 仓库 (`repo`) | 总 PR | OK PR | 无偏随机 (`track_a_random`) | 靶向高危 (`track_b_targeted`) |
| :--- | :---: | :---: | :---: | :---: |
| `Netflix/dispatch` | 60 | 60 | 45 | 15 |
| `polarsource/polar` | 60 | 60 | 45 | 15 |

## 2. 零配置栈探测、零误启用与未覆盖依赖披露

| 仓库 | OK PR | 探测来源 (`source`) | 识别清单文件 | 激活包组合分布 | 均启用 / 均按栈跳过 | Top 未覆盖依赖 |
| :--- | :---: | :--- | :--- | :--- | :---: | :--- |
| `Netflix/dispatch` | 60 | `manifest`:60 | `pyproject.toml`, `requirements-base.txt`, `requirements-dev.txt` | `alembic,fastapi,pydantic,python,sqlalchemy,workflow` (60) | 34 / 23 | `aiofiles`, `aiohttp`, `aiosignal`, `anyio`, `attrs` |
| `polarsource/polar` | 60 | `manifest`:60 | `server/pyproject.toml`, `docs/requirements.txt`, `docs/pyproject.toml` | `alembic,fastapi,pydantic,python,sqlalchemy,workflow` (60) | 34 / 23 | `asyncpg`, `githubkit`, `greenlet`, `httpx-oauth`, `pyjwt` |

- **零误启用检验**：`django`/`drf` 规则进入 `rule_outcomes` 共 `0` 次、产出 Findings `0` 条（**通过**）。
- **四层数量守恒**：`120` / `120` 条 OK PR 满足 `57 == active_pack_rules + excluded_by_stack`、`active_pack_rules == enabled + disabled` 与 `enabled == hit + not_found + unanalyzed`。

## 3. 先验权重评分分布与 Gatekeeper 体检（`balanced`，`exp_saturation_v1` `k=12`）

- **全集分布（n=120）**：零分占比 `15.0%`、`Mean=15.76`、`P50=8.0`、`P75=22.0`、`P90=39.0`、`P95=63.0`、`Max=79`、偏度 `Skewness=1.857`
- **全集分流**：`Low 100 / Med 14 / High 6`（Gatekeeper 触发 `3` 条，独立净抬升 `1` 条）
- **靶向高危 vs 无偏随机**：`Med+High` 占比 `20.0%` (6/30) vs `15.6%` (14/90)，提升倍数 **`1.29×`**（双比例 z 检验 `z=0.566`, `p=0.571608`；Mann-Whitney U `z=1.19`, `p=0.233851`, Cliff's δ=`0.1337`）

| 仓库 | OK PR | Mean / P50 / P90 / Max | 随机 `Med+High` | 靶向 `Med+High` | 靶向提升 | Gatekeeper 净抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Netflix/dispatch` | 60 | 18.45 / 8.0 / 53.0 / 79 | 20.0% (9/45) | 26.7% (4/15) | 1.33× | 1 / 2 |
| `polarsource/polar` | 60 | 13.07 / 8.0 / 34.0 / 66 | 11.1% (5/45) | 13.3% (2/15) | 1.2× | 0 / 1 |

### 3.1 Gatekeeper 触发明细（`data.alembic_destructive_migration` (3)）

| PR | 轨道 | 得分 | 无 GK 等级 → 有 GK 等级 | 净抬升 | 触发 Gatekeeper 规则 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| [Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800) | `track_a_random` | 76 | `high` → `high` | already high | `data.alembic_destructive_migration` |
| [Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913) | `track_b_targeted` | 63 | `medium` → `high` | YES | `data.alembic_destructive_migration` |
| [polarsource/polar#1237](https://github.com/polarsource/polar/pull/1237) | `track_b_targeted` | 66 | `high` → `high` | already high | `data.alembic_destructive_migration` |

### 3.2 高噪监视项（随机命中率 ≥ 30% 或均告警 ≥ 2.0/PR）

| Rule ID | 规则包 | 随机命中率 | 全集 Hit PR | 全集 Findings | 均 Findings/PR |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `workflow.test_collaboration_gap` | `workflow` | 66.7% | 80 | 80 | 0.67 |

## 4. 四套场景预设在 FastAPI 激活栈上的区分度检验

| 预设 ID | 启用规则数（众数/范围） | 阈值 (`med/high`) | Low / Med / High | `Med+High` 占比 | Mean / P90 / Max | Gatekeeper 抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `balanced` | 34 | 30/65 | 100 / 14 / 6 | 16.7% | 15.76 / 39.0 / 79 | 3 |
| `security_focus` | 13 | 25/55 | 118 / 2 / 0 | 1.7% | 0.88 / 0.0 / 34 | 0 |
| `release_migration` | 16 | 30/60 | 109 / 6 / 5 | 9.2% | 8.12 / 28.0 / 76 | 3 |
| `daily_review` | 14 | 35/65 | 111 / 8 / 1 | 7.5% | 18.73 / 28.0 / 71 | 0 |

| 预设对比 | 风险分级差异 PR（占比） | 得分变化 PR（占比） | 平均绝对分差 | 最大分差 |
| :--- | :---: | :---: | :---: | :---: |
| `balanced` vs `security_focus` | 19 (**15.8%**) | 101 (84.2%) | 14.88 | 79 |
| `balanced` vs `release_migration` | 9 (**7.5%**) | 92 (76.7%) | 7.64 | 41 |
| `balanced` vs `daily_review` | 24 (**20.0%**) | 102 (85.0%) | 15.15 | 79 |
| `security_focus` vs `release_migration` | 13 (**10.8%**) | 27 (22.5%) | 8.53 | 76 |
| `security_focus` vs `daily_review` | 10 (**8.3%**) | 91 (75.8%) | 17.94 | 44 |
| `release_migration` vs `daily_review` | 17 (**14.2%**) | 101 (84.2%) | 21.14 | 76 |

## 5. 21 条 FastAPI 生态新规则专项体检

| Rule ID | Pack | 语义标签 | 生命周期 | 激活 PR | Hit PR（Findings） | 随机命中率 | 靶向 Hit | NotFound | Unanalyzed（未涉及 / 边界） | 分仓命中 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `api.pydantic_required_field_added` | `pydantic` | `compatibility`·`breaking` | `validated` | 120 | 11 (16) | 10.0% | 2 | 14 | 95 (80/15) | dispatch:9, polar:2 |
| `api.pydantic_field_removed_or_type_changed` | `pydantic` | `compatibility`·`breaking` | `validated` | 120 | 8 (30) | 7.8% | 1 | 20 | 92 (79/13) | dispatch:4, polar:4 |
| `data.alembic_raw_sql_or_unique_lock` | `alembic` | `reliability`·`breaking` | `validated` | 120 | 5 (5) | 2.2% | 3 | 7 | 108 (108/0) | dispatch:2, polar:3 |
| `api.fastapi_route_contract_changed` | `fastapi` | `compatibility`·`breaking` | `validated` | 120 | 3 (6) | 2.2% | 1 | 26 | 91 (91/0) | dispatch:2, polar:1 |
| `data.alembic_destructive_migration` | `alembic` | `reliability`·`breaking` | `validated` | 120 | 3 (3) | 1.1% | 2 | 21 | 96 (96/0) | dispatch:2, polar:1 |
| `data.alembic_irreversible_migration` | `alembic` | `reliability`·`breaking` | `validated` | 120 | 3 (3) | 1.1% | 2 | 24 | 93 (93/0) | dispatch:1, polar:2 |
| `data.sqlalchemy_cascade_delete_introduced` | `sqlalchemy` | `reliability`·`breaking` | `validated` | 120 | 3 (3) | 3.3% | 0 | 23 | 94 (94/0) | dispatch:3 |
| `data.sqlalchemy_column_removed_or_renamed` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 120 | 3 (3) | 2.2% | 1 | 24 | 93 (93/0) | dispatch:2, polar:1 |
| `data.alembic_non_null_constraint_tightened` | `alembic` | `compatibility`·`breaking` | `validated` | 120 | 1 (1) | 1.1% | 0 | 20 | 99 (99/0) | polar:1 |
| `api.fastapi_response_model_removed` | `fastapi` | `security`·`none` | `validated` | 120 | 1 (1) | 0.0% | 1 | 28 | 91 (91/0) | dispatch:1 |
| `api.pydantic_validator_removed_or_weakened` | `pydantic` | `reliability`·`contract_change` | `validated` | 120 | 1 (1) | 1.1% | 0 | 27 | 92 (78/14) | dispatch:1 |
| `data.sqlalchemy_non_null_tightened` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 120 | 1 (1) | 1.1% | 0 | 25 | 94 (94/0) | polar:1 |
| `api.fastapi_router_or_middleware_removed` | `fastapi` | `compatibility`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 4 | 116 (116/0) | — |
| `auth.fastapi_auth_dependency_removed` | `fastapi` | `security`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 29 | 91 (91/0) | — |
| `auth.fastapi_router_dependencies_weakened` | `fastapi` | `security`·`none` | `validated` | 120 | 0 (0) | 0.0% | 0 | 5 | 115 (115/0) | — |
| `code.fastapi_blocking_call_in_async_route` | `fastapi` | `reliability`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 26 | 94 (94/0) | — |
| `config.fastapi_cors_wildcard_credentials` | `fastapi` | `security`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 0 | 120 (120/0) | — |
| `auth.pydantic_sensitive_field_exposed` | `pydantic` | `security`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 26 | 94 (80/14) | — |
| `config.pydantic_settings_weakened` | `pydantic` | `security`·`none` | `implemented` | 120 | 0 (0) | 0.0% | 0 | 0 | 120 (105/15) | — |
| `data.sqlalchemy_raw_sql_execution` | `sqlalchemy` | `security`·`none` | `validated` | 120 | 0 (0) | 0.0% | 0 | 4 | 116 (116/0) | — |
| `data.sqlalchemy_unique_constraint_added` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 120 | 0 (0) | 0.0% | 0 | 25 | 95 (95/0) | — |

## 6. 激活栈全部规则命中总览（含 `python` + `workflow` 通用层）

| Rule ID | Pack | 新规则 | 激活 PR | Hit PR | Findings | 随机命中率 | 靶向 Hit | NotFound | Unanalyzed（未涉及 / 边界） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `workflow.test_collaboration_gap` | `workflow` | — | 120 | 80 | 80 | 66.7% | 20 | 35 | 5 (0/5) |
| `api.pydantic_required_field_added` | `pydantic` | v2.2 | 120 | 11 | 16 | 10.0% | 2 | 14 | 95 (80/15) |
| `code.deep_control_flow` | `python` | — | 120 | 10 | 33 | 5.6% | 5 | 67 | 43 (43/0) |
| `api.pydantic_field_removed_or_type_changed` | `pydantic` | v2.2 | 120 | 8 | 30 | 7.8% | 1 | 20 | 92 (79/13) |
| `code.global_mutable_state` | `python` | — | 120 | 6 | 10 | 6.7% | 0 | 94 | 20 (20/0) |
| `data.alembic_raw_sql_or_unique_lock` | `alembic` | v2.2 | 120 | 5 | 5 | 2.2% | 3 | 7 | 108 (108/0) |
| `api.fastapi_route_contract_changed` | `fastapi` | v2.2 | 120 | 3 | 6 | 2.2% | 1 | 26 | 91 (91/0) |
| `data.alembic_destructive_migration` | `alembic` | v2.2 | 120 | 3 | 3 | 1.1% | 2 | 21 | 96 (96/0) |
| `data.alembic_irreversible_migration` | `alembic` | v2.2 | 120 | 3 | 3 | 1.1% | 2 | 24 | 93 (93/0) |
| `data.sqlalchemy_cascade_delete_introduced` | `sqlalchemy` | v2.2 | 120 | 3 | 3 | 3.3% | 0 | 23 | 94 (94/0) |
| `data.sqlalchemy_column_removed_or_renamed` | `sqlalchemy` | v2.2 | 120 | 3 | 3 | 2.2% | 1 | 24 | 93 (93/0) |
| `code.assert_in_production` | `python` | — | 120 | 2 | 2 | 1.1% | 1 | 17 | 101 (101/0) |
| `code.swallowed_exception` | `python` | — | 120 | 2 | 2 | 2.2% | 0 | 24 | 94 (94/0) |
| `api.fastapi_response_model_removed` | `fastapi` | v2.2 | 120 | 1 | 1 | 0.0% | 1 | 28 | 91 (91/0) |
| `api.pydantic_validator_removed_or_weakened` | `pydantic` | v2.2 | 120 | 1 | 1 | 1.1% | 0 | 27 | 92 (78/14) |
| `code.hardcoded_secret` | `python` | — | 120 | 1 | 1 | 1.1% | 0 | 103 | 16 (16/0) |
| `code.mutable_default_argument` | `python` | — | 120 | 1 | 1 | 1.1% | 0 | 26 | 93 (93/0) |
| `data.alembic_non_null_constraint_tightened` | `alembic` | v2.2 | 120 | 1 | 1 | 1.1% | 0 | 20 | 99 (99/0) |
| `data.sqlalchemy_non_null_tightened` | `sqlalchemy` | v2.2 | 120 | 1 | 1 | 1.1% | 0 | 25 | 94 (94/0) |
| `api.fastapi_router_or_middleware_removed` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 4 | 116 (116/0) |
| `auth.fastapi_auth_dependency_removed` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 29 | 91 (91/0) |
| `auth.fastapi_router_dependencies_weakened` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 5 | 115 (115/0) |
| `auth.pydantic_sensitive_field_exposed` | `pydantic` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 26 | 94 (80/14) |
| `code.bare_exception` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 26 | 94 (94/0) |
| `code.dynamic_execution` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 92 | 28 (28/0) |
| `code.fastapi_blocking_call_in_async_route` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 26 | 94 (94/0) |
| `code.http_request_without_timeout` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 30 | 90 (89/1) |
| `code.tls_verification_disabled` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 31 | 89 (89/0) |
| `code.unmanaged_open` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 91 | 29 (28/1) |
| `code.unsafe_subprocess_or_deserialization` | `python` | — | 120 | 0 | 0 | 0.0% | 0 | 30 | 90 (90/0) |
| `config.fastapi_cors_wildcard_credentials` | `fastapi` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 0 | 120 (120/0) |
| `config.pydantic_settings_weakened` | `pydantic` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 0 | 120 (105/15) |
| `data.sqlalchemy_raw_sql_execution` | `sqlalchemy` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 4 | 116 (116/0) |
| `data.sqlalchemy_unique_constraint_added` | `sqlalchemy` | v2.2 | 120 | 0 | 0 | 0.0% | 0 | 25 | 95 (95/0) |

## 7. 跨范式对照：FastAPI（`formal-v2.2`）vs DRF（冻结 `formal-v2.0`）

| 指标维度 | FastAPI（`formal-v2.2`，n=120） | DRF（`formal-v2.0`，n=240） |
| :--- | :---: | :---: |
| 零分 PR 占比 | 15.0% | 40.4% |
| Mean / P50 / P90 / Max | 15.76 / 8.0 / 39.0 / 79 | 11.72 / 8.0 / 34.0 / 71 |
| `Med+High` 重点复核占比 | 16.7% (20/120) | 12.9% (31/240) |
| 跨文件自动解析基类数 (`resolved_in_repo`) | 263 / 442 类 | 415 / 2191 类 |

### 7.1 通用层（`python` 12 + `workflow` 1）跨范式复用对比

| Rule ID | FastAPI Hit PR（命中率 / Findings） | DRF Hit PR（命中率 / Findings） |
| :--- | :---: | :---: |
| `workflow.test_collaboration_gap` | 80 (66.7% / 80) | 73 (30.4% / 73) |
| `code.deep_control_flow` | 10 (8.3% / 33) | 27 (11.2% / 107) |
| `code.global_mutable_state` | 6 (5.0% / 10) | 11 (4.6% / 14) |
| `code.swallowed_exception` | 2 (1.7% / 2) | 15 (6.2% / 42) |
| `code.unmanaged_open` | 0 (0.0% / 0) | 15 (6.2% / 38) |
| `code.bare_exception` | 0 (0.0% / 0) | 6 (2.5% / 13) |
| `code.mutable_default_argument` | 1 (0.8% / 1) | 3 (1.2% / 4) |
| `code.assert_in_production` | 2 (1.7% / 2) | 0 (0.0% / 0) |
| `code.http_request_without_timeout` | 0 (0.0% / 0) | 2 (0.8% / 2) |
| `code.hardcoded_secret` | 1 (0.8% / 1) | 0 (0.0% / 0) |
| `code.dynamic_execution` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.tls_verification_disabled` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.unsafe_subprocess_or_deserialization` | 0 (0.0% / 0) | 0 (0.0% / 0) |

### 7.2 `Unanalyzed` 原因构成跨范式对比

| 原因码 (`reason`) | FastAPI 规则×PR（占比） | DRF 规则×PR（占比） |
| :--- | :---: | :---: |
| `context_not_established` | 2813 (97.3%) | 5615 (88.4%) |
| `missing_framework_context` | 65 (2.2%) | 473 (7.4%) |
| `path_classification_unavailable` | 5 (0.2%) | 92 (1.5%) |
| `unsupported_structure_details` | 8 (0.3%) | 174 (2.7%) |


## 8. 稀缺高危新规则历史提交存在性专项实证与定向误报收敛（独立于 120 PR 抽样池）

> **方法与口径**：针对上述 120 条隔离 PR 中自然 0 命中的 9 条稀缺 FastAPI 生态新规则，在两仓本地 `--bare` 克隆的主干历史（`--first-parent`）上执行独立的关键词定向存在性探测（[`rare-rules-existence-probe.json`](rare-rules-existence-probe.json)），对每笔候选提交执行全量三态分析并逐条人工审阅代码切片。该探测独立于 120 PR 抽样分布，不计入上文无偏命中率。

### 8.1 9 条稀缺新规则真阳性存在性汇总

| 规则 ID | 两仓历史命中提交数（审核后） | 涉及仓库 | 代表性真实提交与代码切片 | 生命周期结论 |
| :--- | :---: | :--- | :--- | :---: |
| `api.fastapi_router_or_middleware_removed` | **8** | dispatch (5), polar (3) | `polar@8b639f74`（移除 `SecurityHeadersMiddleware`）；`polar@0afde385`（移除 `wallet_router`）；`dispatch@a64cbd9c`（`include_router` 前缀变更） | `validated` |
| `data.sqlalchemy_unique_constraint_added` | **8** | dispatch (5), polar (3) | `dispatch@8adf4f84`（`Task` 新增 `UniqueConstraint('resource_id', 'incident_id')`）；`polar@0d04595d`（`CustomField` 新增部分唯一索引 `postgresql_where`） | `validated` |
| `data.sqlalchemy_raw_sql_execution` | **3** | dispatch (2), polar (1) | `dispatch@f7abfc8d`（`text(f'set search_path to "{CORE_SCHEMA_NAME}"')`）；`polar@66924a94`（`text(f"SET LOCAL TIME ZONE '{timezone.key}'")`） | `validated` |
| `auth.fastapi_auth_dependency_removed` *(GK)* | **2** | dispatch (1), polar (1) | `polar@13d4f075`（`server/polar/pledge/endpoints.py:65` `Auth.current_user` 降级为 `Auth.optional_user`）；`dispatch@a64cbd9c`（`get_incidents` 移除 `get_current_user`） | `validated` |
| `auth.fastapi_router_dependencies_weakened` | **2** | polar (2) | `polar@089a23fd`（`APIRouter` 移除 `agent_sign_up_enabled`）；`polar@148126d6`（`APIRouter` 移除 `is_feature_flag_enabled`） | `validated` |
| `code.fastapi_blocking_call_in_async_route` | **0** | — | 两仓主干历史检索 `time.sleep` / `requests.*` 均未命中 `async def` 路由体（120 PR 0 误报，闭集黄金集通过） | `implemented` |
| `config.fastapi_cors_wildcard_credentials` | **0** | — | 两仓主干历史 `CORSMiddleware` 均未同时开启 `allow_origins=['*']` 与 `allow_credentials=True`（120 PR 0 误报，闭集黄金集通过） | `implemented` |
| `auth.pydantic_sensitive_field_exposed` | **0** | — | 两仓主干历史响应模型未暴露未排除敏感凭据字段（120 PR 0 误报，闭集黄金集通过） | `implemented` |
| `config.pydantic_settings_weakened` | **0** | — | 两仓主干历史 `BaseSettings` 未出现安全敏感默认值放宽提交（120 PR 0 误报，闭集黄金集通过） | `implemented` |

### 8.2 切片审阅、历史探测与试跑同步收敛的机械误报与盲区（核心引擎 6 文件 0 改动）

首轮 120 PR 切片审阅、主干历史探测及独立 Monorepo 试跑共暴露 12 类通用框架与语言边界，均在对应规则包或通用 AST/路径层定向收敛、补齐回归单测并对 120 PR 执行 `--no-resume` 全量重跑复验（总告警由 **470 → 202**，降噪 **−57.0%**；`missing_framework_context` 由 **146 → 65**，压降 **−55.5%**）：

1. **FastAPI `Annotated` 依赖类型别名重构**：`dispatch#3192` 与 `polar#2989` 将 `= Depends(get_db)` / `= Depends(get_current_user)` / `= Depends(Auth.optional_user)` 重构为跨文件导入的 `DbSession`、`CurrentUser`、`auth.TiersReadOrAnonymousAuth`（含参数改名如 `backoffice_user` → `auth_subject: AdminUser`）；收敛后 `api.fastapi_route_contract_changed` 机械误报由 `169 → 6`（−96.4%），`auth.fastapi_auth_dependency_removed` 假 Gatekeeper 抬升由 `15 → 0`。
2. **整条路由端点删除误触发鉴权移除 Gatekeeper**：主干探测暴露 `dispatch@a557071e` 删除整个 `delete_signal` 端点时在装饰器分支触发鉴权移除；现要求 `head_routes` 存活方触发鉴权移除，端点整删统一归口 `api.fastapi_route_contract_changed`。
3. **无响应体 `DELETE`/204 与原生 HTTP `Response` 的 `response_model=None`**：FastAPI ≥ 0.80/0.89 要求返回 `None` 的 `DELETE` 端点或返回 `HXRedirectResponse`/`RedirectResponse`/`StreamingResponse` 的端点显式声明 `response_model=None`；收敛后 `api.fastapi_response_model_removed` 由 `30` 条降至 `1` 条真实 `IncidentRead → None` 移除。
4. **非 Web 框架 `add_middleware` 碰撞**：`polar#8172` 中 Dramatiq `broker.add_middleware(...)` 被误判为 FastAPI 中间件移除；现已按 FastAPI/Starlette 导入信号与非 Web 接收者黑名单收紧。
5. **Alembic 多分支迁移路径 `revisions/<branch>/versions/*.py`**：`Netflix/dispatch` 迁移位于 `src/dispatch/database/revisions/{tenant,core}/versions/`；扩展路径匹配后成功解锁 `dispatch#2800` 与 `#2913` 2 条真实 `op.drop_column` Gatekeeper 迁移（含 `#2913` 独立净抬升）及 3 条真实 `op.execute`/不可逆迁移。
6. **SQLAlchemy 纯新增列重报既有 `__table_args__`**：仅新增列修改既有模型时（`base_cls is None`）误将未改动的 `UniqueConstraint` 报为新增；现仅在 `__table_args__` 本身进入变更字段时检查，6 条机械误报归零。
7. **SQLAlchemy `text(...)` 与第三方 HTML 模板 `tagflow.text` 符号碰撞**：主干探测暴露 `polar` 后台文件同时导入 `from sqlalchemy import select` 与 `from tagflow import tag, text`；现通过 `python_parser.py` 通用 `imported_symbols` 映射精准绑定 `sqlalchemy.text`，5 条 `tagflow` 误报归零，3 条真实动态 SQL 拼接 100% 保留。
8. **Pydantic PEP 604/585 等价类型语法规范化**：`dispatch#4899` 将 `Optional[datetime]` 改写为 `datetime | None` 被误报类型变更；现已统一规范化 `Optional`/`Union`/`|` 与 `List`/`list` 等价注解。
9. **Pydantic `BaseModel` 默认可变容器与 SQLAlchemy `__table_args__`**：Pydantic 元类在实例化时自动深拷贝字段默认值（如 `tags: list[str] = []`），并非类级共享可变状态；收敛后 `code.global_mutable_state` 由 `66` 条（16.7%）降至 `10` 条（5.0%，与 DRF 基线 4.6% 持平）。
10. **Python 原生标量/容器基类 `(str, Enum)` 识别**：独立 Monorepo 试跑发现 `NON_FRAMEWORK_BUILTIN_BASES` 缺失 `str`/`int` 等内置基类导致 `class Status(str, Enum)` 触发 `missing_framework_context`；补齐后公开 120 PR 的 `missing_framework_context` 进一步由 `88 → 65`（总压降 **−55.5%**）。
11. **OWASP Double-Submit `csrf_token` 响应字段豁免**：独立试跑发现 `CsrfResponse`/`LoginResponse` 合法下发客户端反 CSRF 令牌 `csrf_token` 被误判为敏感凭据泄露；豁免 `csrf_token`/`xsrf_token`/`anti_csrf_token` 后消除误报（服务端密钥 `csrf_secret` 仍保持命中）。
12. **SQLAlchemy 大模型跨 2000 字符截断边界列集合对齐**：独立试跑发现 ORM 模型跨 2000 字符类片段截断边界缩放时，`base_inv["complete"] != head_inv["complete"]` 会混入未改动列；现结合 `member_names` 与变更字段节点过滤，列增删摘要精确对齐。

> 注：`polar@c40154a4` 中将 `auth: Auth = Depends(Auth.current_user)` 改写为项目私有自定义别名 `auth_subject: WebUser`（无显式 `current`/`auth`/`admin` 词元）属单文件静态边界，未计入真阳性探测清单。
