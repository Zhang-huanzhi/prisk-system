---
task_id: "044"
target_version: "v2.0.0"
title: "DRF 核心高价值规则库补齐与噪声治理"
status: "Accepted"
branch: "feat/044-drf-core-rules-expansion"
date: "2026-12-12"
---

# 044：DRF 核心高价值规则库补齐与噪声治理

## 1. 背景与目标

Task `043` 落地了零配置跨文件 DRF/Django 基类自动解析与可选 `.prisk.toml` 项目配置，扫清了自定义基类造成的大量 `missing_framework_context` 盲区。结合 `v1.4.0` 152 条隔离真实 PR 的实证体检与切片审阅，规则库仍存在两类影响日常可用性的瓶颈：

1. **后端真实高频风险场景缺口**：DRF Serializer（全字段暴露、只读保护撤销）、View/ViewSet（禁用认证、禁用限流、关闭分页、`@action` 局部降权）、DRF/CORS 全局配置（`REST_FRAMEWORK` 与 `CORS_ALLOW_ALL_ORIGINS`）、Django 数据迁移（不可逆 `RunPython`/`RunSQL`、已有表加唯一约束、已有外键保护降级为 `CASCADE`）以及后端通用安全稳定性（外部 HTTP 缺 `timeout`、禁用 TLS 校验、危险子进程/不安全反序列化）尚未闭环。
2. **历史高噪与虚假退避**：`code.global_mutable_state` 在 Django/DRF 声明式类属性上误报率极高（占研究规则总 Findings 的 `58.7%`）而被迫默认关闭；`api.django_url_pattern_changed` 将纯新增路由（`route_added`）报为高危；`auth.drf_permission_decorator_removed` 因要求全文件改动而在真实局部修改 PR 中频繁退避；`data.django_non_null_constraint_tightened` 在迁移 `AddField` 仍依赖简单字符串匹配且未排除 `AutoField`/`auto_now`。

本任务目标：
- 新增 **12 条** 高价值静态规则（6 条 `backend_contract` + 3 条 `breaking_impact` + 3 条 `code_smell`，生命周期统一标为 `implemented`），将活跃规则库由 `24` 条扩容至 **`36` 条**；
- 治理 **5 条** 历史规则噪声与盲区，将 `code.global_mutable_state` 收敛后恢复为默认启用（`36 / 36` 全默认启用）；
- 按分母扩容等比例重校准 4 套评分预设阈值，并将 `config.drf_global_settings_weakened`（仅全局权限降级子条件）纳入精准条件门控的 Gatekeeper；
- 为全部新增与调整规则补齐规范化卡片、`rule-registry.json` 元数据、三态单元测试与闭集端到端黄金基准。

## 2. 范围与边界

### 纳入范围

- 扩展 `backend/prisk/domain/ast/framework_bases.py` 与 `python_parser.py`；
- 新增规则模块 `drf_api_rules.py`、`drf_auth_rules.py`、`django_migration_rules.py`、`code_security.py`，并更新 `api.py`、`auth.py`、`data.py`、`config.py`、`code.py`、`registry.py`；
- 更新 `domain/scoring/config.py`（4 套预设权重与重校准阈值）、`gatekeeper.py`（精准条件门控与结构检查）及 `evaluation/metrics.py`（保持历史离线消融独立性）；
- 新增 12 张规则卡片、更新 5 张既有卡片、同步 `rule-registry.json` 与活跃文档；
- 扩展单元测试与 36 规则端到端闭集黄金基准（`golden_benchmark.py`）。

### 不做事项（技术边界）

- 不引入类名后缀猜测或跨文件数据流/污点追踪；无法静态证明的动态表达式、解包或未解析外部基类继续诚实退避为 `Unanalyzed`；
- 不检测 N+1 查询、慢 SQL、跨函数复杂业务越权（IDOR）或第三方依赖 CVE；
- 不修改已冻结的 `docs/versions/v1.4.0/` 归档与 `backend/data/netbox-samples/netbox-prs.jsonl.gz` 离线体验样本；
- 新增规则生命周期保持 `implemented`，不跳过独立大规模真实 PR 实证直接晋升 `validated`。

## 3. 技术方案与契约设计

### 核心方案

- **AST 结构提取增强（`framework_bases.py` / `python_parser.py`）**：
  - 新增 `NATIVE_LIST_VIEW_BASES`、`NATIVE_MODEL_SERIALIZER_BASES`、`DRF_GLOBAL_SETTING_NAMES`、`DJANGO_DECLARATIVE_CLASS_ATTRS`、`MIGRATION_DECLARATIVE_ATTRS` 与 `MODULE_DECLARATIVE_CONTAINER_NAMES` 分层常量（零仓内私有硬编码）；
  - `module` 节点写入全文件元数据 `has_permission_classes_assign` 与 `is_squashed_migration`，并在 `_map_nodes` 中始终保留 `module` 节点，消除局部编辑与纯删除提交下的虚假退避；
  - `Meta` 嵌套类扩展识别 `read_only_fields`、`extra_kwargs` 及 `meta_read_only_all`；模块顶层 `REST_FRAMEWORK` 提升切片上限至 `8000` 字符，并新增 `setting_subscript` 节点捕获 `REST_FRAMEWORK["..."] = ...` 增量更新；
  - `mutable_state` 节点补充 `scope_kind`、`owner_class_name`、`in_meta_class`；`call` 节点补充 `has_star_args`、`has_star_kwargs` 与 `in_create_model`。
- **12 条新增高价值检测器（全三态 `Hit / NotFound / Unanalyzed`）**：
  - `drf_api_rules.py`：`api.drf_serializer_fields_all_exposed`、`api.drf_pagination_disabled`；
  - `drf_auth_rules.py`：`auth.drf_authentication_bypassed`、`auth.drf_throttle_bypassed`、`auth.drf_serializer_readonly_relaxed`（含共享 `@action(...)` 关键字抽取助手）；
  - `config.py`：`config.drf_global_settings_weakened`（覆盖 `REST_FRAMEWORK` 四大安全键方向性变更与 `CORS_ALLOW_ALL_ORIGINS` / `CORS_ORIGIN_ALLOW_ALL`，仅 `DEFAULT_PERMISSION_CLASSES` 降级子条件标记 `gatekeeper_eligible=True`）；
  - `django_migration_rules.py`：`data.django_irreversible_migration`、`data.django_unique_constraint_added`、`data.django_cascade_delete_introduced`；
  - `code_security.py`：`code.http_request_without_timeout`（区分 `requests`/`urllib` 与 `httpx` 默认超时）、`code.tls_verification_disabled`、`code.unsafe_subprocess_or_deserialization`（自动排除测试文件）。
- **5 条历史规则噪声治理与补盲**：
  - `code.global_mutable_state`：结构化白名单排除测试文件、`settings` 路径、`migrations/` `Migration` 声明属性、任意 `*.Meta` 类、Django/DRF 已知声明式类属性闭集以及模块级 `urlpatterns`/`__all__`/`__slots__`，保留真实 `global` 与业务共享可变状态，恢复默认启用；
  - `api.django_url_pattern_changed`：纯新增路由（`route_added`）收敛为 `NotFound`，仅对删除与修改路由/视图/名称报 `Hit`；
  - `auth.drf_permission_policy_downgrade`：补齐 `@action(..., permission_classes=[AllowAny]/[])` 检测与 Gatekeeper 联动；
  - `auth.drf_permission_decorator_removed`：优先读取 `module` 节点的 `has_permission_classes_assign`，消除局部修改文件的虚假 `unsupported_structure_details` 退避；
  - `data.django_non_null_constraint_tightened`：迁移 `AddField`/`AlterField` 改用 AST 解析 `field=` 调用，自动排除 `AutoField`/`BigAutoField`/`SmallAutoField` 及 `auto_now`/`auto_now_add`。

### 契约与兼容性

- **API / OpenAPI 契约**：`/api/v1/rules/catalog` 与 `/api/v1/config/presets` 动态派生自 `DEFAULT_RULE_REGISTRY`（`36` 条规则），OpenAPI Schema 契约与前端强类型零破坏性变更；
- **评分与阈值重校准**：`balanced` 启用规则由 `23` 升至 `36`，满分分母由 `71` 增至 `120`，4 套预设阈值等比例重校准为 `balanced (4/10)`、`security_focus (4/10)`、`framework_upgrade (4/10)`、`daily_review (5/12)`；
- **精准 Gatekeeper 门控**：`apply_gatekeeper_lift` 支持读取 `evidence[0].gatekeeper_eligible`，确保 `config.drf_global_settings_weakened` 仅在全局默认权限降级时触发一票抬升，分页/限流/CORS 放宽不误抬升。

## 4. 交付物与改动清单

### 改动文件

- **AST 与领域规则**：
  - `backend/prisk/domain/ast/framework_bases.py`、`python_parser.py`
  - `backend/prisk/domain/rules/drf_api_rules.py`（新增）、`drf_auth_rules.py`（新增）、`django_migration_rules.py`（新增）、`code_security.py`（新增）
  - `backend/prisk/domain/rules/api.py`、`auth.py`、`data.py`、`config.py`、`code.py`、`registry.py`
- **评分、Gatekeeper 与评估基准**：
  - `backend/prisk/domain/scoring/config.py`、`gatekeeper.py`
  - `backend/prisk/evaluation/golden_benchmark.py`、`metrics.py`
- **规则资产、前端与文档**：
  - `backend/data/rules/rule-registry.json`（41 条总登记：23 `validated` / 13 `implemented` / 5 `draft`）
  - `frontend/src/components/Workbench.tsx`（加载提示动态展示活跃规则数）
  - `docs/rules/catalog/backend_contract/`（新增 6 张、更新 3 张）、`docs/rules/catalog/breaking_impact/`（新增 3 张、更新 1 张）、`docs/rules/catalog/code_smell/`（新增 3 张、更新 1 张）
  - `docs/rules/README.md`、`docs/architecture.md`、`docs/README.md`、`docs/tasks/README.md`、`docs/tasks/044-drf-core-rules-expansion.md`
- **测试套件**：
  - `backend/tests/domain/rules/test_drf_expansion_rules.py`（新增）、`test_noise_governance.py`（新增）
  - 同步更新 `test_architecture_boundaries.py`、`test_rule_registry.py`、`test_config_and_export.py`、`test_engine_outcomes.py`、`test_code_rules.py`、`test_routing_and_code_rules.py`、`test_framework_rules_drf.py`、`test_fastapi_routes.py`、`test_analysis_service.py`、`test_sample_service.py`、`test_golden_benchmark.py`

### 规则生命周期变更

| 规则 ID (`rule_id`) | 所属阵营 (`rule_family`) | 生命周期 (`before → after`) | 默认权重 (`balanced`) | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `api.drf_serializer_fields_all_exposed` | `backend_contract` | `新增 → implemented` | `4` | `Meta.fields="__all__"` / 空 `exclude` |
| `api.drf_pagination_disabled` | `backend_contract` | `新增 → implemented` | `3` | 列表视图 `pagination_class = None` |
| `auth.drf_authentication_bypassed` | `backend_contract` | `新增 → implemented` | `4` | 类属性 / 装饰器 / `@action` 清空认证 |
| `auth.drf_throttle_bypassed` | `backend_contract` | `新增 → implemented` | `3` | 类属性 / 装饰器 / `@action` 清空限流 |
| `auth.drf_serializer_readonly_relaxed` | `backend_contract` | `新增 → implemented` | `4` | 撤销 `read_only_fields` / `read_only=True` / `extra_kwargs` |
| `config.drf_global_settings_weakened` | `backend_contract` | `新增 → implemented` | `5` | `REST_FRAMEWORK` + `CORS_ALLOW_ALL_ORIGINS`（全局权限降级 Gatekeeper） |
| `data.django_irreversible_migration` | `breaking_impact` | `新增 → implemented` | `3` | `RunPython`/`RunSQL` 缺失反向参数 |
| `data.django_unique_constraint_added` | `breaking_impact` | `新增 → implemented` | `4` | 已有表追加唯一约束（排除 `CreateModel` 与 squashed） |
| `data.django_cascade_delete_introduced` | `breaking_impact` | `新增 → implemented` | `4` | 已有外键保护策略降级为 `CASCADE` |
| `code.http_request_without_timeout` | `code_smell` | `新增 → implemented` | `4` | `requests`/`urllib` 缺超时或 `httpx` `timeout=None` |
| `code.tls_verification_disabled` | `code_smell` | `新增 → implemented` | `4` | `verify=False` / `_create_unverified_context` / `CERT_NONE` |
| `code.unsafe_subprocess_or_deserialization` | `code_smell` | `新增 → implemented` | `5` | `shell=True` / `os.system` / `pickle` / 非安全 `yaml.load` |
| `code.global_mutable_state` | `code_smell` | `implemented`（不变） | `0 → 2` | 声明式白名单治噪后恢复默认启用 |

## 5. 验证与验收

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 254 tests` — **OK**（0 失败，0 错误） |
| 36 条活跃规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **118 / 118**（`rules_covered: 36`, `pass_rate: 1.0`, `all_passed: true`） |
| OpenAPI 契约一致性检查 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | **通过** |
| 前端 OpenAPI TypeScript 契约检查 | `npm --prefix frontend run check:types` | **通过** |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

## 6. 已知限制与残余风险

- **未实证晋升边界**：12 条新增规则与治噪后的 `code.global_mutable_state` 当前均标为 `implemented`，已完成闭集黄金测试与跨文件零配置基类联调，待后续在独立大规模真实开源 PR 语料上完成分布与误报体检后再评估晋升 `validated`。
- **局部静态分析边界**：通过自定义包装类调用的 HTTP 请求（如 `self.client.get(url)`）、跨文件动态拼装的 `REST_FRAMEWORK` 字典、以及运行期重写 `get_permissions()` / `get_fields()` 的行为仍按严格静态证据主义记为 `Unanalyzed` 或已知漏报。
- **冻结样本基线差异**：`backend/data/netbox-samples/netbox-prs.jsonl.gz` 保留 `v1.4.0` 离线记录的 24 条规则快照；在 `code.global_mutable_state` 恢复默认启用后，离线样本的实时重算仅复用冻结的 24 条预录结果（不会对冻结样本重新跑 12 条新规则），本地分支审计则完整运行全部 36 条规则。
