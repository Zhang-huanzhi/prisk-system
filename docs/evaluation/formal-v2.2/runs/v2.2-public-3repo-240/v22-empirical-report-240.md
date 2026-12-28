# Prisk v2.2 公开开源 FastAPI 仓库独立实证评估简报

- **实证规模**：`240` 条隔离真实 PR（`status == "ok"`：`240`，失败：`0`）
- **激活栈触发覆盖**：激活规则 `21` / `34` 条触发；21 条 FastAPI 生态新规则触发 `13` / `21` 条（0 命中 `8` 条）
- **零误启用与四层守恒**：`django`/`drf` 进入 `rule_outcomes` 次数 `0`（`passed=True`）；四层状态守恒 `240` / `240`（`passed=True`）

## 1. 公开双仓隔离语料概览

| 仓库 (`repo`) | 总 PR | OK PR | 无偏随机 (`track_a_random`) | 靶向高危 (`track_b_targeted`) |
| :--- | :---: | :---: | :---: | :---: |
| `Netflix/dispatch` | 60 | 60 | 45 | 15 |
| `mealie-recipes/mealie` | 120 | 120 | 90 | 30 |
| `polarsource/polar` | 60 | 60 | 45 | 15 |

## 2. 零配置栈探测、零误启用与未覆盖依赖披露

| 仓库 | OK PR | 探测来源 (`source`) | 识别清单文件 | 激活包组合分布 | 均启用 / 均按栈跳过 | Top 未覆盖依赖 |
| :--- | :---: | :--- | :--- | :--- | :---: | :--- |
| `Netflix/dispatch` | 60 | `manifest`:60 | `pyproject.toml`, `requirements-base.txt`, `requirements-dev.txt` | `alembic,fastapi,pydantic,python,sqlalchemy,workflow` (60) | 34 / 23 | `aiofiles`, `aiohttp`, `aiosignal`, `anyio`, `attrs` |
| `mealie-recipes/mealie` | 120 | `manifest`:120 | `pyproject.toml` | `alembic,fastapi,pydantic,python,sqlalchemy,workflow` (120) | 34 / 23 | `apprise`, `bcrypt`, `beautifulsoup4`, `extruct`, `httpx` |
| `polarsource/polar` | 60 | `manifest`:60 | `server/pyproject.toml`, `docs/requirements.txt`, `docs/pyproject.toml` | `alembic,fastapi,pydantic,python,sqlalchemy,workflow` (60) | 34 / 23 | `asyncpg`, `githubkit`, `greenlet`, `httpx-oauth`, `pyjwt` |

- **零误启用检验**：`django`/`drf` 规则进入 `rule_outcomes` 共 `0` 次、产出 Findings `0` 条（**通过**）。
- **四层数量守恒**：`240` / `240` 条 OK PR 满足 `57 == active_pack_rules + excluded_by_stack`、`active_pack_rules == enabled + disabled` 与 `enabled == hit + not_found + unanalyzed`。

## 3. 先验权重评分分布与 Gatekeeper 体检（`balanced`，`exp_saturation_v1` `k=12`）

- **全集分布（n=240）**：零分占比 `35.0%`、`Mean=13.6`、`P50=8.0`、`P75=15.0`、`P90=39.0`、`P95=53.0`、`Max=89`、偏度 `Skewness=1.869`
- **全集分流**：`Low 206 / Med 25 / High 9`（Gatekeeper 触发 `4` 条，独立净抬升 `1` 条）
- **靶向高危 vs 无偏随机**：`Med+High` 占比 `15.0%` (9/60) vs `13.9%` (25/180)，提升倍数 **`1.08×`**（双比例 z 检验 `z=0.214`, `p=0.830744`；Mann-Whitney U `z=0.572`, `p=0.567528`, Cliff's δ=`0.0471`）

| 仓库 | OK PR | Mean / P50 / P90 / Max | 随机 `Med+High` | 靶向 `Med+High` | 靶向提升 | Gatekeeper 净抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Netflix/dispatch` | 60 | 18.45 / 8.0 / 53.0 / 79 | 20.0% (9/45) | 26.7% (4/15) | 1.33× | 1 / 2 |
| `mealie-recipes/mealie` | 120 | 11.36 / 0.0 / 34.0 / 89 | 12.2% (11/90) | 10.0% (3/30) | 0.82× | 0 / 1 |
| `polarsource/polar` | 60 | 13.23 / 8.0 / 34.0 / 76 | 11.1% (5/45) | 13.3% (2/15) | 1.2× | 0 / 1 |

### 3.1 Gatekeeper 触发明细（`data.alembic_destructive_migration` (4)）

| PR | 轨道 | 得分 | 无 GK 等级 → 有 GK 等级 | 净抬升 | 触发 Gatekeeper 规则 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| [Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800) | `track_a_random` | 76 | `high` → `high` | already high | `data.alembic_destructive_migration` |
| [Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913) | `track_b_targeted` | 63 | `medium` → `high` | YES | `data.alembic_destructive_migration` |
| [mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345) | `track_a_random` | 89 | `high` → `high` | already high | `data.alembic_destructive_migration` |
| [polarsource/polar#1237](https://github.com/polarsource/polar/pull/1237) | `track_b_targeted` | 66 | `high` → `high` | already high | `data.alembic_destructive_migration` |

### 3.2 高噪监视项（随机命中率 ≥ 30% 或均告警 ≥ 2.0/PR）

| Rule ID | 规则包 | 随机命中率 | 全集 Hit PR | 全集 Findings | 均 Findings/PR |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `workflow.test_collaboration_gap` | `workflow` | 44.4% | 107 | 107 | 0.45 |

## 4. 四套场景预设在 FastAPI 激活栈上的区分度检验

| 预设 ID | 启用规则数（众数/范围） | 阈值 (`med/high`) | Low / Med / High | `Med+High` 占比 | Mean / P90 / Max | Gatekeeper 抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `balanced` | 34 | 30/65 | 206 / 25 / 9 | 14.2% | 13.6 / 39.0 / 89 | 4 |
| `security_focus` | 13 | 25/55 | 238 / 2 / 0 | 0.8% | 0.44 / 0.0 / 34 | 0 |
| `release_migration` | 16 | 30/60 | 221 / 9 / 10 | 7.9% | 7.84 / 28.0 / 83 | 4 |
| `daily_review` | 14 | 35/65 | 225 / 14 / 1 | 6.2% | 13.51 / 28.0 / 71 | 0 |

| 预设对比 | 风险分级差异 PR（占比） | 得分变化 PR（占比） | 平均绝对分差 | 最大分差 |
| :--- | :---: | :---: | :---: | :---: |
| `balanced` vs `security_focus` | 33 (**13.8%**) | 155 (64.6%) | 13.16 | 89 |
| `balanced` vs `release_migration` | 17 (**7.1%**) | 130 (54.2%) | 5.76 | 41 |
| `balanced` vs `daily_review` | 38 (**15.8%**) | 156 (65.0%) | 12.8 | 79 |
| `security_focus` vs `release_migration` | 21 (**8.8%**) | 50 (20.8%) | 8.05 | 83 |
| `security_focus` vs `daily_review` | 16 (**6.7%**) | 128 (53.3%) | 13.12 | 60 |
| `release_migration` vs `daily_review` | 31 (**12.9%**) | 154 (64.2%) | 17.25 | 76 |

## 5. 21 条 FastAPI 生态新规则专项体检

| Rule ID | Pack | 语义标签 | 生命周期 | 激活 PR | Hit PR（Findings） | 随机命中率 | 靶向 Hit | NotFound | Unanalyzed（未涉及 / 边界） | 分仓命中 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `api.pydantic_required_field_added` | `pydantic` | `compatibility`·`breaking` | `validated` | 240 | 22 (29) | 10.0% | 4 | 42 | 176 (158/18) | dispatch:9, mealie:10, polar:3 |
| `api.pydantic_field_removed_or_type_changed` | `pydantic` | `compatibility`·`breaking` | `validated` | 240 | 14 (46) | 7.2% | 1 | 54 | 172 (154/18) | dispatch:4, mealie:6, polar:4 |
| `api.fastapi_route_contract_changed` | `fastapi` | `compatibility`·`breaking` | `validated` | 240 | 9 (22) | 3.9% | 2 | 58 | 173 (173/0) | dispatch:2, mealie:6, polar:1 |
| `data.alembic_raw_sql_or_unique_lock` | `alembic` | `reliability`·`breaking` | `validated` | 240 | 8 (9) | 2.8% | 3 | 12 | 220 (220/0) | dispatch:2, mealie:3, polar:3 |
| `data.sqlalchemy_non_null_tightened` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 240 | 6 (12) | 1.7% | 3 | 42 | 192 (192/0) | mealie:5, polar:1 |
| `data.alembic_irreversible_migration` | `alembic` | `reliability`·`breaking` | `validated` | 240 | 5 (5) | 1.7% | 2 | 39 | 196 (196/0) | dispatch:1, mealie:2, polar:2 |
| `api.pydantic_validator_removed_or_weakened` | `pydantic` | `reliability`·`contract_change` | `validated` | 240 | 4 (5) | 2.2% | 0 | 70 | 166 (146/20) | dispatch:1, mealie:3 |
| `data.alembic_destructive_migration` | `alembic` | `reliability`·`breaking` | `validated` | 240 | 4 (4) | 1.1% | 2 | 37 | 199 (199/0) | dispatch:2, mealie:1, polar:1 |
| `api.fastapi_router_or_middleware_removed` | `fastapi` | `compatibility`·`breaking` | `validated` | 240 | 4 (4) | 1.7% | 1 | 6 | 230 (229/1) | mealie:4 |
| `data.sqlalchemy_cascade_delete_introduced` | `sqlalchemy` | `reliability`·`breaking` | `validated` | 240 | 3 (3) | 1.7% | 0 | 45 | 192 (192/0) | dispatch:3 |
| `data.sqlalchemy_column_removed_or_renamed` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 240 | 3 (3) | 1.1% | 1 | 46 | 191 (191/0) | dispatch:2, polar:1 |
| `data.alembic_non_null_constraint_tightened` | `alembic` | `compatibility`·`breaking` | `validated` | 240 | 2 (2) | 0.6% | 1 | 33 | 205 (205/0) | mealie:1, polar:1 |
| `api.fastapi_response_model_removed` | `fastapi` | `security`·`none` | `validated` | 240 | 1 (1) | 0.0% | 1 | 64 | 175 (175/0) | dispatch:1 |
| `auth.fastapi_auth_dependency_removed` | `fastapi` | `security`·`breaking` | `validated` | 240 | 0 (0) | 0.0% | 0 | 64 | 176 (175/1) | — |
| `auth.fastapi_router_dependencies_weakened` | `fastapi` | `security`·`none` | `validated` | 240 | 0 (0) | 0.0% | 0 | 8 | 232 (232/0) | — |
| `code.fastapi_blocking_call_in_async_route` | `fastapi` | `reliability`·`none` | `validated` | 240 | 0 (0) | 0.0% | 0 | 62 | 178 (178/0) | — |
| `config.fastapi_cors_wildcard_credentials` | `fastapi` | `security`·`none` | `implemented` | 240 | 0 (0) | 0.0% | 0 | 0 | 240 (239/1) | — |
| `auth.pydantic_sensitive_field_exposed` | `pydantic` | `security`·`none` | `implemented` | 240 | 0 (0) | 0.0% | 0 | 62 | 178 (158/20) | — |
| `config.pydantic_settings_weakened` | `pydantic` | `security`·`none` | `implemented` | 240 | 0 (0) | 0.0% | 0 | 12 | 228 (208/20) | — |
| `data.sqlalchemy_raw_sql_execution` | `sqlalchemy` | `security`·`none` | `validated` | 240 | 0 (0) | 0.0% | 0 | 10 | 230 (230/0) | — |
| `data.sqlalchemy_unique_constraint_added` | `sqlalchemy` | `compatibility`·`breaking` | `validated` | 240 | 0 (0) | 0.0% | 0 | 46 | 194 (194/0) | — |

## 6. 激活栈全部规则命中总览（含 `python` + `workflow` 通用层）

| Rule ID | Pack | 新规则 | 激活 PR | Hit PR | Findings | 随机命中率 | 靶向 Hit | NotFound | Unanalyzed（未涉及 / 边界） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `workflow.test_collaboration_gap` | `workflow` | — | 240 | 107 | 107 | 44.4% | 27 | 77 | 56 (0/56) |
| `api.pydantic_required_field_added` | `pydantic` | v2.2 | 240 | 22 | 29 | 10.0% | 4 | 42 | 176 (158/18) |
| `code.deep_control_flow` | `python` | — | 240 | 15 | 42 | 5.0% | 6 | 158 | 67 (67/0) |
| `api.pydantic_field_removed_or_type_changed` | `pydantic` | v2.2 | 240 | 14 | 46 | 7.2% | 1 | 54 | 172 (154/18) |
| `code.global_mutable_state` | `python` | — | 240 | 13 | 19 | 6.7% | 1 | 198 | 29 (29/0) |
| `api.fastapi_route_contract_changed` | `fastapi` | v2.2 | 240 | 9 | 22 | 3.9% | 2 | 58 | 173 (173/0) |
| `data.alembic_raw_sql_or_unique_lock` | `alembic` | v2.2 | 240 | 8 | 9 | 2.8% | 3 | 12 | 220 (220/0) |
| `code.swallowed_exception` | `python` | — | 240 | 7 | 8 | 2.8% | 2 | 53 | 180 (180/0) |
| `data.sqlalchemy_non_null_tightened` | `sqlalchemy` | v2.2 | 240 | 6 | 12 | 1.7% | 3 | 42 | 192 (192/0) |
| `data.alembic_irreversible_migration` | `alembic` | v2.2 | 240 | 5 | 5 | 1.7% | 2 | 39 | 196 (196/0) |
| `api.pydantic_validator_removed_or_weakened` | `pydantic` | v2.2 | 240 | 4 | 5 | 2.2% | 0 | 70 | 166 (146/20) |
| `api.fastapi_router_or_middleware_removed` | `fastapi` | v2.2 | 240 | 4 | 4 | 1.7% | 1 | 6 | 230 (229/1) |
| `data.alembic_destructive_migration` | `alembic` | v2.2 | 240 | 4 | 4 | 1.1% | 2 | 37 | 199 (199/0) |
| `data.sqlalchemy_cascade_delete_introduced` | `sqlalchemy` | v2.2 | 240 | 3 | 3 | 1.7% | 0 | 45 | 192 (192/0) |
| `data.sqlalchemy_column_removed_or_renamed` | `sqlalchemy` | v2.2 | 240 | 3 | 3 | 1.1% | 1 | 46 | 191 (191/0) |
| `code.assert_in_production` | `python` | — | 240 | 2 | 2 | 0.6% | 1 | 73 | 165 (165/0) |
| `data.alembic_non_null_constraint_tightened` | `alembic` | v2.2 | 240 | 2 | 2 | 0.6% | 1 | 33 | 205 (205/0) |
| `api.fastapi_response_model_removed` | `fastapi` | v2.2 | 240 | 1 | 1 | 0.0% | 1 | 64 | 175 (175/0) |
| `code.hardcoded_secret` | `python` | — | 240 | 1 | 1 | 0.6% | 0 | 222 | 17 (17/0) |
| `code.mutable_default_argument` | `python` | — | 240 | 1 | 1 | 0.6% | 0 | 61 | 178 (178/0) |
| `code.unmanaged_open` | `python` | — | 240 | 1 | 1 | 0.6% | 0 | 203 | 36 (32/4) |
| `auth.fastapi_auth_dependency_removed` | `fastapi` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 64 | 176 (175/1) |
| `auth.fastapi_router_dependencies_weakened` | `fastapi` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 8 | 232 (232/0) |
| `auth.pydantic_sensitive_field_exposed` | `pydantic` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 62 | 178 (158/20) |
| `code.bare_exception` | `python` | — | 240 | 0 | 0 | 0.0% | 0 | 60 | 180 (180/0) |
| `code.dynamic_execution` | `python` | — | 240 | 0 | 0 | 0.0% | 0 | 208 | 32 (32/0) |
| `code.fastapi_blocking_call_in_async_route` | `fastapi` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 62 | 178 (178/0) |
| `code.http_request_without_timeout` | `python` | — | 240 | 0 | 0 | 0.0% | 0 | 110 | 130 (129/1) |
| `code.tls_verification_disabled` | `python` | — | 240 | 0 | 0 | 0.0% | 0 | 111 | 129 (129/0) |
| `code.unsafe_subprocess_or_deserialization` | `python` | — | 240 | 0 | 0 | 0.0% | 0 | 110 | 130 (130/0) |
| `config.fastapi_cors_wildcard_credentials` | `fastapi` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 0 | 240 (239/1) |
| `config.pydantic_settings_weakened` | `pydantic` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 12 | 228 (208/20) |
| `data.sqlalchemy_raw_sql_execution` | `sqlalchemy` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 10 | 230 (230/0) |
| `data.sqlalchemy_unique_constraint_added` | `sqlalchemy` | v2.2 | 240 | 0 | 0 | 0.0% | 0 | 46 | 194 (194/0) |

## 7. 跨范式对照：FastAPI（`formal-v2.2`）vs DRF（冻结 `formal-v2.0`）

| 指标维度 | FastAPI（`formal-v2.2`，n=240） | DRF（`formal-v2.0`，n=240） |
| :--- | :---: | :---: |
| 零分 PR 占比 | 35.0% | 40.4% |
| Mean / P50 / P90 / Max | 13.6 / 8.0 / 39.0 / 89 | 11.72 / 8.0 / 34.0 / 71 |
| `Med+High` 重点复核占比 | 14.2% (34/240) | 12.9% (31/240) |
| 跨文件自动解析基类数 (`resolved_in_repo`) | 437 / 849 类 | 415 / 2191 类 |

### 7.1 通用层（`python` 12 + `workflow` 1）跨范式复用对比

| Rule ID | FastAPI Hit PR（命中率 / Findings） | DRF Hit PR（命中率 / Findings） |
| :--- | :---: | :---: |
| `workflow.test_collaboration_gap` | 107 (44.6% / 107) | 73 (30.4% / 73) |
| `code.deep_control_flow` | 15 (6.2% / 42) | 27 (11.2% / 107) |
| `code.global_mutable_state` | 13 (5.4% / 19) | 11 (4.6% / 14) |
| `code.swallowed_exception` | 7 (2.9% / 8) | 15 (6.2% / 42) |
| `code.unmanaged_open` | 1 (0.4% / 1) | 15 (6.2% / 38) |
| `code.bare_exception` | 0 (0.0% / 0) | 6 (2.5% / 13) |
| `code.mutable_default_argument` | 1 (0.4% / 1) | 3 (1.2% / 4) |
| `code.assert_in_production` | 2 (0.8% / 2) | 0 (0.0% / 0) |
| `code.http_request_without_timeout` | 0 (0.0% / 0) | 2 (0.8% / 2) |
| `code.hardcoded_secret` | 1 (0.4% / 1) | 0 (0.0% / 0) |
| `code.dynamic_execution` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.tls_verification_disabled` | 0 (0.0% / 0) | 0 (0.0% / 0) |
| `code.unsafe_subprocess_or_deserialization` | 0 (0.0% / 0) | 0 (0.0% / 0) |

### 7.2 `Unanalyzed` 原因构成跨范式对比

| 原因码 (`reason`) | FastAPI 规则×PR（占比） | DRF 规则×PR（占比） |
| :--- | :---: | :---: |
| `context_not_established` | 5312 (97.1%) | 5615 (88.4%) |
| `missing_framework_context` | 96 (1.8%) | 473 (7.4%) |
| `path_classification_unavailable` | 56 (1.0%) | 92 (1.5%) |
| `unsupported_structure_details` | 8 (0.1%) | 174 (2.7%) |


## 8. `mealie` 120 PR 零介入样本外盲测对照、定向增强与 3 仓稀缺规则探针

### 8.1 零介入样本外盲测（`v2.2-mealie-heldout`）vs 增强后复跑对照（`n = 120`）

在未修改 Task `063` 任何规则代码的前提下，先对未见第三仓 `mealie-recipes/mealie` 120 条隔离 PR 执行零介入盲测并永久固化于 [`../v2.2-mealie-heldout/`](../v2.2-mealie-heldout/v22-mealie-blind-report.md)，再基于盲测暴露的 5 项通用框架/语言边界（6 个核心引擎与评分文件保持 0 行改动）实施定向增强并复跑：

| 指标（`mealie` 120 PR） | 零介入盲测 (`v2.2-mealie-heldout`) | 5 项通用增强后 (`v2.2-public-3repo-240` 子集) | 变化说明 |
| :--- | :---: | :---: | :--- |
| 零配置 6-Pack 识别 / 零误启用 / 四层守恒 | `120/120` · `0` · `120/120` | `120/120` · `0` · `120/120` | 样本外零配置泛化 100% 稳定 |
| 总 Findings | `124` | `123` | 移除 5 条机械误报，同时解锁 4 条超 2,000 字符大类真实命中 |
| `missing_framework_context` | `138` (5.2%) | **`36`** (1.4%) | **−73.9%**（`__init__.py` 本地桶导出 + Starlette/SQLAlchemy/httpx 标准非模型基类） |
| `unsupported_structure_details` | `39` (1.5%) | **`6`** (0.2%) | **−84.6%**（超 2,000 字符 Pydantic `BaseModel`/`BaseSettings` 逐字段回退） |

**盲测阶段确认并收敛的 5 项通用增强（合计 v2.2 共 17 项，6 核心文件 0 改动）**：
1. `packs/sqlalchemy/common.py`：将 SQLAlchemy 2.0 虚拟表达式 `query_expression` 纳入 `_NON_COLUMN_CALLS`，消除 `#7829`、`#8225` 共 4 条假非空列告警；
2. `packs/pydantic/common.py`：解包 Pydantic v2 序列化包装 `SerializeAsAny[T]`，消除 `#3857` 假类型变更告警；
3. `packs/pydantic/{common,models,validators,settings}.py` + `domain/ast/python_parser.py`：为超 2,000 字符的 Pydantic `BaseModel`/`BaseSettings` 补齐逐 `field`/`function` 回退解析及 `method_names` 对齐，解锁 `mealie#4328`/`#5684` 的 4 条真实校验器/字段删除命中，并在 `EiheiZone` 解锁 5,237 字符 `Settings` 类的真实 `cookie_secure=False` 检出；
4. `domain/ast/framework_bases.py`：补齐 Starlette/FastAPI/SQLAlchemy/httpx 标准非模型基类（`StaticFiles`、`TypeDecorator`、`AsyncHTTPTransport` 等）；
5. `domain/ast/base_resolver.py`：支持包桶文件 `__init__.py` 内的本地相对 `from .sub import *` 唯一符号解析（外部不可追踪通配符仍如实报 `wildcard_import`）。

### 8.2 三仓主干历史稀缺规则存在性探测（[`rare-rules-existence-probe.json`](rare-rules-existence-probe.json)）

在 Task `063` 两仓 23 笔真阳性探测基础上，新增 `mealie-recipes/mealie` 主干探针，核实 `code.fastapi_blocking_call_in_async_route` 2 笔真实异步路由阻塞调用提交（`ee0c519ef0` 与 `b3573dc078`：`async def get_last_recipe_json` / `get_log` 内直接调用同步 `open(...)`），将其晋升至 `validated`：

- **21 条 FastAPI 生态新规则最终状态**：**`18 validated`**（13 条 240 PR 自然命中 + 5 条稀缺规则经 25 笔独立主干真阳性切片验证） / **`3 implemented`**（`config.fastapi_cors_wildcard_credentials`、`auth.pydantic_sensitive_field_exposed`、`config.pydantic_settings_weakened` 在 240 PR 与三仓主干均 0 误报，闭集黄金集全过；注：`config.pydantic_settings_weakened` 亦在独立隔离的 `EiheiZone` 提交 `145c956ed4` 中命中真实 `cookie_secure=False`，因物理隔离原则不计入公开晋升口径）。
