# 规则说明卡片：`auth.fastapi_auth_dependency_removed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `fastapi` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `auth.fastapi_auth_dependency_removed` |
| 规则名称 | FastAPI 路由鉴权依赖移除或降级 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、FastAPI（Rule Pack：`fastapi`；质量属性：`security`；破坏性：`breaking`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `true` |
| 一票抬升条件 | `既有 FastAPI 路由端点（同步 def 或异步 async def）在 base→head 差分中移除鉴权/权限/CSRF 类 Depends(...) 或 Security(...) 依赖，或将其降级为 optional 鉴权依赖` |

## 3. 为什么制定

### 观察到的工程问题

既有 FastAPI 路由在参数默认值、Annotated 元数据或装饰器 dependencies=[...] 中移除了鉴权/权限/CSRF 依赖，或将必选鉴权依赖替换为 optional 依赖。

### 为什么值得检测

FastAPI 依靠显式依赖注入执行端点级认证与授权，意外删去或降级鉴权依赖会导致原本受保护接口对外裸奔。

### 现有规则为什么不能覆盖

既有 DRF 权限规则仅覆盖 permission_classes 与 Django 装饰器，无法识别 FastAPI 的 Depends/Security 依赖注入模式。

### 研究或工程价值

在 FastAPI 生态补齐与 DRF auth.drf_permission_policy_downgrade 对偶的端点级鉴权防线与 Gatekeeper 门控。

## 4. 检测定义

### 比较单位

单个 FastAPI 路由端点（def 或 async def）在 base 与 head 中的参数级及装饰器级 Depends/Security 依赖集合。

### 适用性

适用范围：Python、FastAPI。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

路由装饰器方法闭集（get/post/put/delete/patch/options/head/trace/api_route/websocket）；Security(...) 一律计为鉴权依赖；Depends(target) 识别 auth/authn/authz/permission/role/scope/csrf/token/jwt/oauth/bearer/admin/staff/superuser/login/guard/require_* 及 current_user/active_user/api_key/auth_session 等词元闭集（排除 get_db/get_db_session 等数据库连接依赖）。

### 触发条件

既有路由在 base→head 差分中减少必选鉴权依赖数量（含降级为 optional 命名依赖）且未以等价必选鉴权依赖替代时触发 Hit。

### 触发特征

- `route_decorator_present`：`source` 为 base/head 端点存在 FastAPI 路由装饰器；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `strict_auth_dependency_reduced`：`source` 为 head 必选鉴权类 Depends/Security 数量小于 base；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

仅变更非鉴权依赖（如 get_db / get_db_session）、替换为另一等价必选鉴权依赖、纯新增端点或仅修改测试文件。

### 输入

base/head Python AST、三点 Diff。

### Finding

auth.fastapi_auth_dependency_removed Finding，包含端点名、移除/降级类型、base/head 鉴权依赖清单、严重度 High 与证据切片。

### 证据位置

file path、function or decorator node、changed lines。

### 上下文切片

展示路由装饰器与函数签名切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`auth.fastapi_auth_dependency_removed.positive` / `.negative` / `.unanalyzed` 与 `auth.fastapi_auth_dependency_removed.gatekeeper`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- OWASP API Security Top 10:2023 API1/API2/API5 (Broken Authentication & Broken Function Level Authorization)
- FastAPI Documentation: Security & Dependencies in Path Operation Decorators
- MITRE CWE-306: Missing Authentication for Critical Function

## 6. 限制与反例

- 可能误报：将端点级鉴权重构上移至父级 APIRouter(dependencies=...) 或全局中间件，以及有意对外公开端点时会产生复核线索。
- 可能漏报：在函数体内部手动调用鉴权逻辑，或使用不带任何鉴权词元闭集的抽象依赖名（如 Depends(check_x)）不会被识别。
- Python 动态特性限制：路由装饰器或 Depends/Security 使用 *args/**kwargs 动态解包时记为 Unanalyzed。
- 规则不判断：不跨文件追踪父级 APIRouter 或网关层的替代鉴权策略，不直接判定已构成越权漏洞。
- 必须人工复核的上下文：需确认鉴权依赖是否已上移至路由组或中间件，或该接口是否确实应改为匿名/可选访问。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避/Gatekeeper 专项），后续经公开 FastAPI 开源仓实证体检。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率、Gatekeeper 抬升准确率 |
| 验收标准 | 正例/反例/Unanalyzed/Gatekeeper 全部通过且三方契约一致。 |
| 未解决问题 | 真实开源 FastAPI 仓库中自定义鉴权依赖命名长尾分布待实证观察。 |
