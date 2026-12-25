# 规则说明卡片：`api.pydantic_field_removed_or_type_changed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `pydantic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.pydantic_field_removed_or_type_changed` |
| 规则名称 | Pydantic 模型删除字段或变更字段类型 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Pydantic（Rule Pack：`pydantic`；质量属性：`compatibility`；破坏性：`breaking`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

既有 Pydantic BaseModel 子类删除了原有字段，或对既有字段执行了非兼容类型替换（如 int → str、Optional[str] → str）。

### 为什么值得检测

删除字段会导致响应消费方读取缺失（KeyError/undefined），类型不兼容变更会导致请求反序列化失败或前端类型断言崩溃。

### 现有规则为什么不能覆盖

既有 DRF 规则仅覆盖 DRF Serializer，无法解析 Pydantic 注解类型替换与可空扩宽语义。

### 研究或工程价值

支持规范化类型对比并自动放行纯向后兼容的可空扩宽（T → T | None / Optional[T]）。

## 4. 检测定义

### 比较单位

单个既有 Pydantic BaseModel 子类的字段集合与类型注解对比。

### 适用性

适用范围：Python、Pydantic。归属规则包 `pydantic`（依赖层级 `framework`），仅在激活 `pydantic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

基类闭集 BaseModel（含跨文件解析）；剥离 Annotated 包装后规范化比对核心类型表达式，放行 T → Optional[T] / T | None / Union[T, None]。

### 触发条件

既有 BaseModel 删除字段，或修改既有字段类型注解（排除纯 T → Optional[T] / T | None 可空扩宽）时触发 Hit。

### 触发特征

- `pydantic_base_model_resolved`：`source` 为 变更类直接或跨文件继承自 pydantic.BaseModel；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `field_removed_or_incompatible_type`：`source` 为 删除既有字段或发生非可空扩宽的类型注解变更；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

全新模型、仅新增字段、仅将 T 扩宽为 T | None 或 Optional[T]、仅调整注释或 Field description。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

api.pydantic_field_removed_or_type_changed Finding，包含模型名、删除字段与类型变更明细、严重度 High 与证据切片。

### 证据位置

file path、class node、changed lines。

### 上下文切片

展示 Pydantic BaseModel 类定义切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.pydantic_field_removed_or_type_changed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_pydantic_pack.py`。

## 5. 理论与项目依据

- Pydantic V2 Documentation: Models, Type Adapters & JSON Schema
- OpenAPI Specification 3.1.0: Response & Request Schema Compatibility
- Martin Kleppmann, Designing Data-Intensive Applications (Backward & Forward Compatibility)

## 6. 限制与反例

- 可能误报：类型别名重构（如 str → EmailStr 或 int → UserId 等价别名）在纯语法层会被视为类型注解文本变化。
- 可能漏报：通过 Field(alias=...) 变更外部 JSON 键名而未改 Python 字段名暂不在当前检测闭集内。
- Python 动态特性限制：未解析第三方自定义基类记为 Unanalyzed（missing_framework_context）；截断类定义记 unsupported_structure_details。
- 规则不判断：不判断两类型间是否存在运行时隐式强转兼容（如 int 与 str 的宽松模式）。
- 必须人工复核的上下文：需核对是否存在外部调用方依赖该字段及其类型，评估是否需要弃用过渡期或兼容别名。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 Pydantic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | Field(alias=...) 外部键名变更检测可按实证反馈补充。 |
