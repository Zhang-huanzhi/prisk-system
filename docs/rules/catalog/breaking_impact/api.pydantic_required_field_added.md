# 规则说明卡片：`api.pydantic_required_field_added`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `pydantic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.pydantic_required_field_added` |
| 规则名称 | Pydantic 模型新增必填字段或收紧为必填 |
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

既有 Pydantic BaseModel 子类新增无默认值必填字段（含 Field(...)），或将原有带默认值可选字段收紧为必填字段。

### 为什么值得检测

Pydantic 模型广泛用作 API 请求体、消息载荷与跨服务 Schema，新增无默认值必填字段会直接导致旧版客户端请求触发 422 ValidationError。

### 现有规则为什么不能覆盖

既有 DRF 规则仅覆盖 DRF Serializer 字段，不覆盖 Pydantic BaseModel 注解声明与 Field(...) 必填语义。

### 研究或工程价值

复用零配置跨文件 BaseModel 继承解析，准确区分新增必填与兼容可选字段。

## 4. 检测定义

### 比较单位

单个既有 Pydantic BaseModel 子类的注解数据字段集合（base 与 head 对比）。

### 适用性

适用范围：Python、Pydantic。归属规则包 `pydantic`（依赖层级 `framework`），仅在激活 `pydantic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

基类闭集 BaseModel（含同文件及跨文件继承解析）；必填定义包括无默认值、Field(...) 或 Field(default=...) 且无 default_factory；排除 ClassVar、model_config 与私有属性。

### 触发条件

既有 BaseModel 新增无默认值/Field(...) 必填字段，或将原有可选字段改为必填时触发 Hit（自动排除 ClassVar、model_config 与下划线私有属性）。

### 触发特征

- `pydantic_base_model_resolved`：`source` 为 变更类直接或跨文件继承自 pydantic.BaseModel；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `required_field_added_or_tightened`：`source` 为 head 新增必填字段或将 base 可选字段收紧为必填；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

全新创建的 BaseModel 类、新增带默认值或 default_factory 的可选字段、将必填放宽为可选或仅变更测试文件。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

api.pydantic_required_field_added Finding，包含模型名、新增/收紧必填字段清单、严重度 High 与证据切片。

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

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.pydantic_required_field_added.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_pydantic_pack.py`。

## 5. 理论与项目依据

- Pydantic V2 Documentation: Models & Fields (Required vs Optional Fields)
- OpenAPI Specification 3.1.0: Schema Object Required Properties Compatibility
- Martin Kleppmann, Designing Data-Intensive Applications (Schema Evolution & Backward Compatibility)

## 6. 限制与反例

- 可能误报：纯出参响应模型（如 *Response）新增必填字段通常对消费方兼容，但若同时用于反序列化仍值得人工复核。
- 可能漏报：通过 create_model(...) 动态生成的模型或仅在父类新增必填字段而子类未改动的文件不在本单类变更范围内。
- Python 动态特性限制：变更类继承了无法静态追踪的第三方自定义基类时记为 Unanalyzed（missing_framework_context）；类切片截断时记 unsupported_structure_details。
- 规则不判断：不区分该 BaseModel 是对外请求体还是内部 DTO。
- 必须人工复核的上下文：需确认该模型是否承载外部入参契约，若是则应补充向后兼容默认值或协调客户端升级。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 Pydantic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 纯响应模型新增必填字段在真实仓中的误报占比待实证观察。 |
