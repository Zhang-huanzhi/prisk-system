# 规则说明卡片：`auth.fastapi_router_dependencies_weakened`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `fastapi` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `auth.fastapi_router_dependencies_weakened` |
| 规则名称 | FastAPI 路由组依赖列表缩减或清空 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、FastAPI（Rule Pack：`fastapi`；质量属性：`security`；破坏性：`none`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

APIRouter(..., dependencies=[...]) 或 app.include_router(..., dependencies=[...]) 在变更中缩减或清空了路由组级共享依赖列表。

### 为什么值得检测

路由组级 dependencies 会统一作用于下挂全部端点，单行删减可能一次性解除整组 API 的认证、权限、限流或 CSRF 守卫。

### 现有规则为什么不能覆盖

auth.fastapi_auth_dependency_removed 仅检测单个端点签名与路由装饰器，不覆盖 APIRouter 与 include_router 挂载点。

### 研究或工程价值

与端点级鉴权依赖规则形成“路由组 + 单端点”双层 FastAPI 依赖守卫覆盖。

## 4. 检测定义

### 比较单位

单条 APIRouter(...) 或 include_router(...) 调用中的 dependencies 列表。

### 适用性

适用范围：Python、FastAPI。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

目标调用闭集 {APIRouter, include_router}；仅静态解析字面量列表/元组形式的 Depends(...)/Security(...) 元素。

### 触发条件

既有调用在 base→head 差分中移除 dependencies 参数、置空列表/元组，或删减原有 Depends/Security 项且未以新项替换时触发 Hit。

### 触发特征

- `router_dependency_surface`：`source` 为 调用目标末段属于 APIRouter 或 include_router；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['APIRouter', 'include_router']`；`required` 为 `true`。
- `dependencies_reduced`：`source` 为 head dependencies 列表元素少于 base 或移除既有项；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

新增路由级依赖、保持依赖列表不变、纯新增 APIRouter/include_router 调用或仅变更测试文件。

### 输入

base/head Python AST、三点 Diff。

### Finding

auth.fastapi_router_dependencies_weakened Finding，包含调用名、base/head 依赖列表、严重度 High 与证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示 APIRouter 或 include_router 调用切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`auth.fastapi_router_dependencies_weakened.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- FastAPI Documentation: Bigger Applications - APIRouter & include_router dependencies
- OWASP API Security Top 10:2023 API5 Broken Function Level Authorization
- MITRE CWE-862: Missing Authorization

## 6. 限制与反例

- 可能误报：将非安全类路由级依赖（如统一日志或指标依赖）移除，或已将守卫下沉至每个子端点时仍会产出复核线索。
- 可能漏报：通过自定义工厂函数包装 APIRouter 或运行期动态修改 router.dependencies.clear() 不会被静态捕获。
- Python 动态特性限制：dependencies 参数传入变量名、列表推导或 **kwargs 展开时记为 Unanalyzed。
- 规则不判断：不跨文件核对下挂每个子端点是否各自补齐了替代依赖。
- 必须人工复核的上下文：需核对被移除的路由组依赖性质及下挂全部端点是否具备等效保护。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实 FastAPI 仓库中非安全路由级依赖移除的噪声比例待实证观察。 |
