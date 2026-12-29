---
task_id: "060"
target_version: "v2.2.0"
title: "新增 fastapi 与 pydantic 规则包及共享 Python AST 语法摘要扩展"
status: "Accepted"
branch: "feat/060-fastapi-and-pydantic-packs"
date: "2026-12-25"
---

# 060：新增 FastAPI 与 Pydantic 规则包及通用 AST 扩展（FastAPI & Pydantic Rule Packs and Generic AST Extensions）

> - **变更规模**：新增 `fastapi`、`pydantic` 两个规则包共 12 条规则（活跃规则 36 → 48，Gatekeeper 3 → 4）
> - **改动边界**：核心引擎与评分模块 6 个文件 0 行改动；冻结归档目录 0 改动
> - **验证结果**：后端单测 301 / 301 通过；闭集黄金基准 155 / 155 通过；DRF 基线结果完全一致

## 1. 目标与边界（Goals & Scope）

Batch 1 已建成 `PackManifest`、自动栈探测与 `PresetSelector`，但运行时仍仅支持 Python、Workflow、Django 与 DRF。本任务首次接入非 DRF 生态，覆盖 FastAPI Web 层与 Pydantic 校验/配置层，并在不改动核心引擎的前提下验证插件化接口。

### 做什么（In Scope）

- **扩展共享 Python AST 摘要**：补充框架无关的通用语法信息，并登记 `BaseModel` / `BaseSettings` 原生基类以复用跨文件继承解析。
  - 函数 / 异步函数参数默认调用与 `Annotated[T, ...]` 元数据
  - 装饰器调用参数、模块级导入与装饰器清单
  - 类体 `AnnAssign` 完整值摘要、调用所在函数的同步/异步标记
- **新增两个规则包并注册**：在 `PACK_MANIFESTS` 落地 `fastapi`（7 条规则 + 1 个 `FastapiAuthDependencyRemovedHook`）与 `pydantic`（5 条规则）。
- **同步元数据与文档**：在 `rule-registry.json` 登记 12 条新规则（状态为 implemented），补齐 12 张规则卡片并重新生成 `docs/rules/README.md`。
- **扩充测试基准**：闭集黄金基准由 36 规则 / 118 用例扩充至 48 规则 / 155 用例，并补齐独立包单元测试。

### 不做什么（Out of Scope）

- **核心文件零改动**：不修改 `core/{engine,registry,pack_registry,stack_detector}.py` 与 `scoring/{config,gatekeeper}.py`。
- **非本期范围**：不新增 SQLAlchemy / Alembic 规则包，不修改前端筛选或工作台界面。
- **不做重型跨文件分析**：不做跨文件 `Depends` 调用图深度追踪、跨文件非响应后缀 `response_model` 引用识别或全仓动态路由拼接求解，超出单文件静态范围时按三态原则记为 Unanalyzed。
- **不动历史基线**：不重命名既有 36 条规则 ID，不改动 DRF 118 条黄金用例及 `docs/versions/`、`docs/evaluation/`、`backend/data/samples/`。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

**通用 AST 摘要层**在 `python_parser.py` 中新增 `_call_summary`、`_annotated_summary`、`enclosing_function_kind` 与模块级 `file_decorators`，不写框架特判。其中 `file_decorators` 挂载在始终保留的 `module` 节点上，同时解决两个问题：仅改动装饰器行时仍可完整对比 `base` / `head` 装饰器；以及让 Pydantic 规则同文件识别被 `response_model=Page[UserOut]` 引用的响应模型。

**FastAPI 静态识别机制**聚焦准确识别常见写法：路由装饰器要求属性调用命中 HTTP 方法闭集并具备路径字面量或 `fastapi` 导入信号，避免误伤普通 `@cache.get`；端点跨 `def` / `async def` 按限定名配对，避免同步改异步误判删路由，且阻塞调用仅检查直接 `async def` 路由体；`response_model` 支持泛型下标并遵循 FastAPI 0.89+ 语义（移除但有强类型返回注解时放行，显式 `None` 一律命中）；鉴权依赖覆盖 `Security(...)` 与自定义命名的 `Depends(...)`（含 `Annotated` 与 `optional` 降级）。

**Pydantic 模型与边界机制**复用 `BaseResolutionEngine` 跨文件解析 `BaseModel` 与 `BaseSettings`，并在未截断类源码上建立完整字段与 validator 视图；针对纯新增行修改已有模型（`base` 侧无删除行），沿用 `class` 定义行未变更判定区分已有类与新建类；响应语义模型通过同文件 `response_model` 引用或 `*Response` / `*Out` 等后缀闭集识别，显式 `Field(exclude=True)` 自动放行。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 插件边界 | 6 个核心引擎与评分文件 0 行改动；新规则通过三轴元数据自动进入 4 套预设，默认权重 Critical 5 / High 4 / Medium 3 / Low 2 |
| 历史兼容 | 在 `V2_1_BASELINE_PACKS` 下，DRF 4 套预设的规则集、v3 配置摘要与 v2.1 兼容指纹均与 v2.1.0 完全一致 |
| 栈隔离 | 纯 FastAPI + Pydantic 项目运行时，Django 与 DRF 规则零进入 `rule_outcomes`（全部归入 `excluded_by_stack`） |
| 资产一致 | `rule-registry.json`（48 活跃 + 5 draft）、48 张活跃卡片、`docs/rules/README.md` 与 `DEFAULT_RULE_REGISTRY` 严格 1:1 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| 鉴权词元闭集**排除 `session` 单独匹配**，改为 `auth_session` / `user_session` 等组合 | 将 `session` 纳入鉴权单词，或仅匹配 `OAuth2PasswordBearer` | 查准 vs 查全权衡：避免误报高频的 `Depends(get_db_session)`，同时覆盖自定义鉴权命名；代价是 `Depends(check_x)` 等无语义命名会漏报 |
| 将 `BaseModel` / `BaseSettings` **登记进共享 `framework_bases.py`** | 在 `pydantic` 包内另写一套单文件基类判断 | 复用能力 vs 分层纯洁度权衡：直接获得零配置跨文件继承追踪（`UserOut(UserBase)`）；代价是 `framework_bases.py` 不再仅限 Django/DRF，略微降低 AST 层的框架无关纯洁度 |
| 在实证前即为 `auth.fastapi_auth_dependency_removed` **启用插件级 `GatekeeperHook`** | 等待公开仓实证后再决定是否启用新包 Gatekeeper | 提前验证机制 vs 误抬风险权衡：现在即可验证不改 `gatekeeper.py` 接入一票抬升；代价是单文件视野下将鉴权上移至父级 `APIRouter` 时可能误抬风险等级（后续若实证误报偏高，删 Manifest 单行即可撤回） |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| AST 与基类 | [python_parser.py](../../backend/prisk/domain/ast/python_parser.py)、[framework_bases.py](../../backend/prisk/domain/ast/framework_bases.py) | 通用语法摘要扩展与 Pydantic 原生基类登记 |
| FastAPI 规则包 | [fastapi/manifest.py](../../backend/prisk/domain/rules/packs/fastapi/manifest.py) | 7 条规则及 `FastapiAuthDependencyRemovedHook` |
| Pydantic 规则包 | [pydantic/manifest.py](../../backend/prisk/domain/rules/packs/pydantic/manifest.py) | 5 条模型、校验器与配置规则 |
| 注册与元数据 | [packs/\_\_init\_\_.py](../../backend/prisk/domain/rules/packs/__init__.py)、[rule-registry.json](../../backend/data/rules/rule-registry.json)、[docs/rules/README.md](../rules/README.md) | 6 包注册、53 条登记项与规则手册 |
| 基准与打包修复 | [golden_benchmark.py](../../backend/prisk/evaluation/golden_benchmark.py)、[runner.py](../../backend/prisk/evaluation/runner.py) | 扩至 48 规则 / 155 用例；修正 `build_sample_bundle` 默认配置以遵循按栈激活 |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_pack_plugin_contract.py](../../backend/tests/domain/test_pack_plugin_contract.py)、[test_config_and_export.py](../../backend/tests/domain/scoring/test_config_and_export.py) | DRF 36 规则与 v2.1 指纹断言显式传入 `V2_1_BASELINE_PACKS`，补充 6 包 48 规则与 FastAPI+Pydantic 25 规则断言 |
| [test_rule_registry.py](../../backend/tests/services/test_rule_registry.py)、[test_engine_outcomes.py](../../backend/tests/domain/rules/test_engine_outcomes.py) | 全量活跃规则数由 36 增至 48，总登记 53，Gatekeeper 增至 4 |
| [test_fastapi_routes.py](../../backend/tests/api/test_fastapi_routes.py)、[test_sample_service.py](../../backend/tests/services/test_sample_service.py)、[test_golden_benchmark.py](../../backend/tests/evaluation/test_golden_benchmark.py) | 目录与黄金基准断言更新为 48 规则 / 155 用例；DRF 样本 PR 的 36 项结果断言不变 |
| [test_developer_cli.py](../../backend/tests/cli/test_developer_cli.py)、[test_analysis_service.py](../../backend/tests/services/test_analysis_service.py) | 仅激活通用 13 条规则时，按栈排除规则数由 23 更新为 35 |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| 核心引擎零改动 | `git diff --stat` 检查 `core` 与 `scoring` 6 个核心文件 | 通过（0 行改动） |
| 冻结目录零改动 | `git diff --stat` 检查 `docs/versions`、`docs/evaluation`、`backend/data/samples` | 通过（0 行改动） |
| 规则手册与 OpenAPI | `generate_rules_manual.py --check`、`export_openapi.py --check` | 通过（内容一致） |
| DRF 预设指纹 | 核验 4 套预设在 `V2_1_BASELINE_PACKS` 下的 v3 与 v2.1 摘要 | 通过（与 v2.1.0 完全一致） |
| 闭集黄金基准 | `prisk.cli.eval_cli golden-bench` | 通过（48 规则，155 / 155，DRF 118 / 118 全部通过） |
| 后端全量单测 | `unittest discover -s backend/tests -t backend` | 通过（301 / 301 OK） |
| 空白与格式 | `git diff --check` | 通过（0 错误） |

### 新增规则清单（New Rules）

| 规则 ID | 规则包 / 域 | 语义标签 | 状态 / 权重 | 备注 |
| :--- | :---: | :---: | :---: | :--- |
| `auth.fastapi_auth_dependency_removed` | fastapi / auth | security · breaking | implemented · 4 | Gatekeeper；兼容自定义命名与 `Annotated` |
| `auth.fastapi_router_dependencies_weakened` | fastapi / auth | security · none | implemented · 4 | 覆盖 `APIRouter` 与 `include_router` 依赖缩减 |
| `api.fastapi_route_contract_changed` | fastapi / api | compatibility · breaking | implemented · 4 | 同步与异步端点同等覆盖 |
| `api.fastapi_response_model_removed` | fastapi / api | security · none | implemented · 4 | 支持泛型下标如 `Page[PostResponse]` |
| `code.fastapi_blocking_call_in_async_route` | fastapi / code | reliability · none | implemented · 4 | 仅查直接异步路由体，排除同步端点与嵌套同步 helper |
| `config.fastapi_cors_wildcard_credentials` | fastapi / config | security · none | implemented · 5 | 通配符源与允许凭据同时开启 |
| `api.fastapi_router_or_middleware_removed` | fastapi / api | compatibility · breaking | implemented · 4 | 覆盖挂载移除与 `prefix` 变更 |
| `api.pydantic_required_field_added` | pydantic / api | compatibility · breaking | implemented · 4 | 复用跨文件 `BaseModel` 解析与纯新增行区分 |
| `api.pydantic_field_removed_or_type_changed` | pydantic / api | compatibility · breaking | implemented · 4 | 放行纯可空扩宽（如 `T \| None`） |
| `auth.pydantic_sensitive_field_exposed` | pydantic / auth | security · none | implemented · 4 | 识别同文件 `response_model` 与响应后缀，放行 `exclude=True` |
| `api.pydantic_validator_removed_or_weakened` | pydantic / api | reliability · contract_change | implemented · 3 | 覆盖 validator 装饰器与 `Field` 数值/正则边界 |
| `config.pydantic_settings_weakened` | pydantic / config | security · none | implemented · 4 | 仅放宽方向触发，收紧方向记 NotFound |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

后续衔接聚焦三件事：**SQLAlchemy 与 Alembic 规则包**可直接复用本次在 `python_parser.py` 扩展的 `AnnAssign`、`value_call` 与装饰器摘要；**前端规则知识库与工作台**仍需补齐按规则包、质量属性的筛选及激活状态展示；本次新增的 12 条规则目前为 implemented，待**公开 FastAPI 开源仓评估与真实项目试跑**完成后再按命中切片审查结果决定是否调整为 validated。

当前静态边界集中在单文件视野与动态写法两类情况：系统**不做跨文件 `Depends` 调用图追踪**、跨文件非响应后缀模型的 `response_model` 识别或动态 `include_router` 拼接求解；对于无法解析的第三方模型基类、`*args`/`**kwargs` 动态解包、动态配置表达式及截断源码切片，均按三态原则退避为 Unanalyzed。
