# 规则说明卡片：`api.drf_serializer_fields_all_exposed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 落地检测器与闭集黄金测试，Task 046 经三仓 240 条隔离真实 PR 切片实证 5 PR / 7 条命中零误报晋升）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.drf_serializer_fields_all_exposed` |
| 规则名称 | Serializer 全字段暴露 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `pr_intrinsic` |
| 适用范围 | Python、Django REST Framework |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

ModelSerializer 或 HyperlinkedModelSerializer 在 Meta 中声明 fields = '__all__' 或空 exclude = []/()，使模型全部字段隐式暴露于读写接口。

### 为什么值得检测

当对应 Django Model 后续新增内部或敏感字段（如权限标志、内部备注、审计字段）时，会未经审查自动暴露给 API 客户端并面临 Mass Assignment / BOPLA 风险。

### 现有规则为什么不能覆盖

api.drf_public_parameter_added 与 api.drf_public_parameter_removed 只关注单个字段的显式增删，不检测 Meta.fields = '__all__' 或空 exclude 带来的隐式全字段暴露面。

### 研究或工程价值

基于 Task 043 零配置基类解析与 Meta 列表结构提取，提供低噪高价值的 DRF Serializer 契约防线。

## 4. 检测定义

### 比较单位

经基类解析确认为 ModelSerializer 或 HyperlinkedModelSerializer 子类的嵌套 Meta 中的 fields / exclude 赋值。

### 适用性

适用范围：Python、Django REST Framework。依赖层级 `framework`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

新增或修改后的 Meta.fields 为 '__all__'，或 Meta.exclude 为空列表/空元组（且 base 非相同形态，同时 Meta 未设置 read_only_fields = '__all__'）时触发 Hit。

### 触发特征

- `model_serializer_base`：`source` 为类节点经零配置基类解析后命中 ModelSerializer / HyperlinkedModelSerializer；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `meta_all_exposure`：`source` 为Meta.fields == '__all__' 或 Meta.exclude 为空字面量列表/元组；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['fields_all', 'empty_exclude']`；`required` 为 `true`。
- `field_changed`：`source` 为Meta.fields / Meta.exclude 节点行范围与新增行相交；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

显式字段白名单 fields = (...)；非空 exclude；从 '__all__' 收窄为白名单；同 Meta 声明 read_only_fields = '__all__'；非 ModelSerializer 类。

### 输入

base/head Python AST（含预解析基类与 Meta 列表成员）、三点 Diff。

### Finding

api.drf_serializer_fields_all_exposed Finding，包含序列化器类名、exposure_form、严重度 High 与证据切片。

### 证据位置

file path、Meta.fields or Meta.exclude node、added lines。

### 上下文切片

展示序列化器 Meta 中 fields / exclude 赋值语句。

### 影响类型

`pr_intrinsic_risk`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.drf_serializer_fields_all_exposed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- OWASP API Security Top 10:2023 API3 Broken Object Property Level Authorization
- Django REST Framework Documentation: ModelSerializer - Specifying which fields to include
- MITRE CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes

## 6. 限制与反例

- 可能误报：只读内部管理接口或极简字典模型可能有意暴露全部字段。
- 可能漏报：通过继承父类 Meta 或运行时动态改写 get_fields() 引入全字段暴露不会被本规则捕获。
- Python 动态特性限制：Meta.fields 绑定变量或表达式时记为 Unanalyzed，不做运行时求值。
- 规则不判断：不判断模型当前是否已含敏感列，也不判定线上已存在越权写入。
- 必须人工复核的上下文：需结合对应 Model 字段清单、视图权限及只读设置确认是否应改为显式字段白名单。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避），待后续独立真实 PR 实证评估后晋升 validated。 |
| 数据集 | Task 044 闭集黄金基准与跨文件零配置基类测试套件。 |
| 判定依据 | 规则卡片三态定义与端到端黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 大规模真实 PR 触发频次与人工有用度待后续实证评估。 |
