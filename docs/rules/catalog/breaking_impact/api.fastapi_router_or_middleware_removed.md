# 规则说明卡片：`api.fastapi_router_or_middleware_removed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 063 两公开 FastAPI 仓主干历史探测获 8 笔真实 include_router / SecurityHeadersMiddleware 移除与前缀变更切片（120 PR 0 误报））。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.fastapi_router_or_middleware_removed` |
| 规则名称 | FastAPI 路由挂载或中间件移除及前缀变更 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、FastAPI（Rule Pack：`fastapi`；质量属性：`compatibility`；破坏性：`breaking`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在 FastAPI 应用装配文件中移除了 include_router(...)、add_middleware(...) 或 @app.middleware(...) 挂载，或修改了 include_router 的 prefix 前缀。

### 为什么值得检测

单条路由组或中间件挂载变动会批量影响整组 API 的可达路径，或撤除全站安全/鉴权/限流/审计中间件。

### 现有规则为什么不能覆盖

api.fastapi_route_contract_changed 仅检测单端点函数，无法捕获应用入口的路由树装配与中间件移除。

### 研究或工程价值

在 FastAPI 应用装配层补齐与 Django url_pattern_changed 对偶的宏观路由与中间件防线。

## 4. 检测定义

### 比较单位

单条 include_router(...)、add_middleware(...) 调用或 @app.middleware(...) 装饰器。

### 适用性

适用范围：Python、FastAPI。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

调用末段闭集 {include_router, add_middleware} 与装饰器 @*.middleware(...)；按作用域 + 目标对象表达式配对 base/head。

### 触发条件

base→head 差分中移除既有 include_router/add_middleware/@app.middleware 挂载，或变更既有 include_router 的 prefix 字面量时触发 Hit。

### 触发特征

- `mount_surface`：`source` 为 挂载面属于 include_router / add_middleware / middleware_decorator；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['include_router', 'add_middleware', 'middleware_decorator']`；`required` 为 `true`。
- `mount_removed_or_prefix_changed`：`source` 为 既有挂载被移除或 include_router 的 prefix 字面量发生变化；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

纯新增 include_router/add_middleware/@app.middleware、仅变更 tags 等非路径元数据，或仅变更测试文件。

### 输入

base/head Python AST、三点 Diff。

### Finding

api.fastapi_router_or_middleware_removed Finding，包含挂载类型、目标名、变更类型/前缀对比、严重度 High 与证据切片。

### 证据位置

file path、call or decorator node、changed lines。

### 上下文切片

展示路由挂载或中间件注册代码切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.fastapi_router_or_middleware_removed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- FastAPI Documentation: Bigger Applications - Multiple Files (include_router & prefix)
- FastAPI Documentation: Middleware (app.middleware & add_middleware)
- OWASP API Security Top 10:2023 API8/API9 (Security Misconfiguration & Improper Inventory Management)

## 6. 限制与反例

- 可能误报：将路由装配拆迁至子模块（本文件删除、另一文件新增）时在本文件会产生复核线索。
- 可能漏报：循环动态遍历列表批量 include_router 或运行期动态拼接 prefix 表达式不在静态精确比对范围内。
- Python 动态特性限制：调用存在 *args/**kwargs 解包或 prefix 为非常量表达式时记为 Unanalyzed。
- 规则不判断：不跨文件求值整棵路由挂载树，也不判断被移除的中间件是否由外部反向代理替代。
- 必须人工复核的上下文：需核对是否已迁移挂载位置、版本前缀变更是否有兼容重定向，以及中间件撤除是否有意。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 跨文件路由重构导致的拆迁型误报占比待实证统计。 |
