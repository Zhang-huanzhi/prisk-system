# 规则说明卡片：`api.fastapi_route_contract_changed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `fastapi` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.fastapi_route_contract_changed` |
| 规则名称 | FastAPI 路由路径、方法或参数契约破坏 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `implemented` |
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

既有 FastAPI 路由端点的路径字面量、HTTP 方法、既有外部请求参数被删除/修改，或新增无默认值必填请求参数。

### 为什么值得检测

FastAPI 的路由装饰器与函数参数签名直接构成 OpenAPI 对外接口契约，此类改动在无版本迁移时会直接破坏既有客户端调用。

### 现有规则为什么不能覆盖

既有 DRF 路由与参数规则仅覆盖 Django urls.py 与 DRF Serializer/ViewSet，无法解析 FastAPI 装饰器路由与函数参数绑定。

### 研究或工程价值

同等覆盖 FastAPI 同步 def 与异步 async def 端点的对外契约破坏性变更。

## 4. 检测定义

### 比较单位

单个既有 FastAPI 路由端点（按 qualified_name 跨 def/async def 配对）的装饰器路径/方法及外部参数签名。

### 适用性

适用范围：Python、FastAPI。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

路由方法闭集（get/post/put/delete/patch/options/head/trace/api_route/websocket）；排除框架注入参数（self/cls、Depends/Security、Request/Response/WebSocket/BackgroundTasks/HTTPConnection/SecurityScopes）。

### 触发条件

既有路由被删除、路径或 HTTP 方法丢失、删除既有外部参数、新增无默认必填参数（含 Query(...)/Path(...) 等必填标记）或可选参数收紧为必填时触发 Hit。

### 触发特征

- `route_endpoint_matched`：`source` 为 base 存在 FastAPI 路由端点（按 qualified_name 跨 def/async def 配对）；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `contract_breaking_delta`：`source` 为 路由移除、路径/方法丢失、删参或新增必填外部参数；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

纯新增路由端点、仅新增带默认值可选参数、仅调整 Depends/Security/Request/Response/BackgroundTasks 等框架注入参数或仅修改函数体。

### 输入

base/head Python AST、三点 Diff。

### Finding

api.fastapi_route_contract_changed Finding，包含端点名、丢失路由/删除参数/新增必填参数清单、严重度 High 与证据切片。

### 证据位置

file path、function or decorator node、changed lines。

### 上下文切片

展示路由装饰器与端点函数签名切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.fastapi_route_contract_changed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- FastAPI Documentation: Path Parameters, Query Parameters and OpenAPI Schema Generation
- OpenAPI Specification 3.1.0: Path Item & Operation Compatibility
- Koc et al. / API Breaking Change Taxonomy for RESTful Web Services

## 6. 限制与反例

- 可能误报：内部未公开接口重命名、已下线接口清理或与前端同步发布的破坏性改版仍会触发复核提示。
- 可能漏报：通过 Pydantic Body 模型内部字段变更引起的契约破坏由 pydantic 规则包承接，不在本规则重复检测。
- Python 动态特性限制：路由路径或 api_route(methods=...) 使用动态变量/f-string 拼接或 **kwargs 展开时记为 Unanalyzed。
- 规则不判断：不判断路由所属 APIRouter 是否已实际挂载到主应用或存在网关重写规则。
- 必须人工复核的上下文：需核对是否影响外部客户端、是否需要保留兼容别名路由或提供参数默认值。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 同步/异步路由重构及 Query/Body 复杂 Annotated 组合在真实仓库中的边角情况待实证检验。 |
