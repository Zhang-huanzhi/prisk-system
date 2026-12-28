# 规则说明卡片：`api.fastapi_response_model_removed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 063 120 条公开 FastAPI 隔离 PR 实证获 1 PR 真实移除 response_model=IncidentRead 切片（无体 DELETE 与原生 Response 已收敛豁免））。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.fastapi_response_model_removed` |
| 规则名称 | FastAPI 路由移除 response_model 出参裁剪 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `validated` |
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

既有 FastAPI 路由装饰器移除了 response_model=... 参数（且未以强类型返回注解替代），或显式将 response_model 设为 None。

### 为什么值得检测

FastAPI 使用 response_model 对返回对象执行白名单字段裁剪与校验，撤除后直接返回 ORM 模型或字典可能将密码哈希、内部标志或敏感扩展字段泄露出接口。

### 现有规则为什么不能覆盖

既有 DRF 规则仅检测 Serializer Meta.fields='__all__'，不覆盖 FastAPI 装饰器级的 response_model 声明。

### 研究或工程价值

完整支持泛型下标语法（如 Page[PostResponse]、list[ItemOut]），精准识别响应模型保护撤销。

## 4. 检测定义

### 比较单位

单个 FastAPI 路由装饰器上的 response_model 关键字参数及对应端点返回类型注解。

### 适用性

适用范围：Python、FastAPI。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

支持 Name / Attribute / Subscript（如 Page[PostResponse]）/ BinOp 形式的有效响应模型；弱返回注解闭集 {None, Any, dict, object, Response, JSONResponse} 不视为强类型替代。

### 触发条件

既有路由将 response_model 显式改为 None，或移除有效 response_model（含泛型 Subscript）且端点函数未同步提供强类型返回模型注解时触发 Hit。

### 触发特征

- `response_model_removed_or_none`：`source` 为 head 路由装饰器移除 response_model 或显式设为 None；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `no_equivalent_return_annotation`：`source` 为 response_model 显式设为 None，或移除后函数缺少强类型返回模型注解；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

保留有效 response_model（含泛型替换如 list[A] → Page[A]）、以等价强类型返回注解（-> UserOut）替代 response_model 参数，或原本即无 response_model。

### 输入

base/head Python AST、三点 Diff。

### Finding

api.fastapi_response_model_removed Finding，包含端点名、移除/置空方式、base/head 模型名、严重度 High 与证据切片。

### 证据位置

file path、function or decorator node、changed lines。

### 上下文切片

展示路由装饰器及其签名切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.fastapi_response_model_removed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- FastAPI Documentation: Response Model - Return Type & Filtering Output Data
- OWASP API Security Top 10:2023 API3 Broken Object Property Level Authorization
- MITRE CWE-200: Exposure of Sensitive Information to an Unauthorized Actor

## 6. 限制与反例

- 可能误报：返回文件流（StreamingResponse / FileResponse）或 204 No Content 重构时故意移除 response_model 仍会提示复核。
- 可能漏报：若端点原本就未设置 response_model，仅修改内部返回 ORM 对象不会触发本规则。
- Python 动态特性限制：路由装饰器通过 **kwargs 解包传参或 response_model 为动态函数调用返回值时记为 Unanalyzed。
- 规则不判断：不静态追踪端点返回值字典的实际键值是否含敏感数据。
- 必须人工复核的上下文：需确认接口返回值是否经过手工白名单过滤，或确实改用了流式/空响应类型。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | FastAPI 0.89+ 迁移至返回类型注解风格时，自定义 Response 子类的误报率待实证观察。 |
