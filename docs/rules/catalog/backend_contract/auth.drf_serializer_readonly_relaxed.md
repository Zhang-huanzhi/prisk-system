# 规则说明卡片：`auth.drf_serializer_readonly_relaxed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 接入检测器与闭集黄金测试；Task 046 在 240 条隔离 DRF PR 上达成 0 误报，并在 NetBox 5 笔真实历史提交中零配置完成真阳性切片实证，同时将原生只读字段 `SerializerMethodField`/`ReadOnlyField`/`HiddenField` 纳入只读保护识别）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `auth.drf_serializer_readonly_relaxed` |
| 规则名称 | Serializer 只读保护撤销 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Django REST Framework |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

已有 DRF Serializer 从 Meta.read_only_fields 移除字段、撤销显式字段上的 read_only=True，或从 Meta.extra_kwargs 去掉 read_only: True。

### 为什么值得检测

撤销只读保护会直接将原本受保护的属性（如 owner、role、status、is_verified）开放给客户端 POST/PUT/PATCH 写入，引发对象属性级越权（BOPLA / Mass Assignment）。

### 现有规则为什么不能覆盖

api.drf_serializer_fields_all_exposed 检测全字段暴露，api.drf_public_parameter_removed 检测字段删除，均不检测已有字段只读保护被撤除。

### 研究或工程价值

对比 base/head 三种 DRF 只读声明方式，精准定位权限边界放宽的字段级变更。

## 4. 检测定义

### 比较单位

经基类解析确认的已有 DRF Serializer 的 Meta.read_only_fields、显式字段 read_only 关键字与 Meta.extra_kwargs。

### 适用性

适用范围：Python、Django REST Framework。依赖层级 `framework`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

满足以下任一条件时触发 Hit：① Meta.read_only_fields 删除字面量成员或从 '__all__' 放宽；② 已有显式字段由 read_only=True 改为 read_only=False 或移除 read_only=True；③ Meta.extra_kwargs 中已有字段撤销 read_only: True。

### 触发特征

- `serializer_base`：`source` 为类节点经基类解析命中 NATIVE_SERIALIZER_BASES 且在 base/head 均存在；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `readonly_relaxed`：`source` 为read_only_fields 移除成员、字段 read_only=True 撤除或 extra_kwargs 撤除 read_only: True；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['field_kwarg', 'meta_read_only_fields', 'meta_extra_kwargs']`；`required` 为 `true`。

### 不触发条件

新增只读字段；改为 read_only=True；新建 Serializer 类；非 Serializer 类。

### 输入

base/head Python AST（含预解析基类与 Meta 列表成员）、三点 Diff。

### Finding

auth.drf_serializer_readonly_relaxed Finding，包含序列化器类名、字段名、放宽表面与证据切片。

### 证据位置

file path、field or Meta assignment node、changed lines。

### 上下文切片

展示只读保护被撤销的字段或 Meta 配置切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`auth.drf_serializer_readonly_relaxed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- OWASP API Security Top 10:2023 API3 Broken Object Property Level Authorization
- Django REST Framework Documentation: ModelSerializer - Specifying read only fields
- MITRE CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes

## 6. 限制与反例

- 可能误报：业务迭代有意将某字段从只读改为允许用户编辑时会命中，需人工确认产品意图。
- 可能漏报：在 update()/create() 中手工赋值、或通过动态覆盖 get_fields() 改写 read_only 不会被捕获。
- Python 动态特性限制：read_only_fields、extra_kwargs 或 read_only= 含动态变量或解包时记为 Unanalyzed。
- 规则不判断：不判断视图是否仅允许 GET 或在 validate()/perform_update() 中另做权限拦截。
- 必须人工复核的上下文：需结合接口写入权限与业务模型确认开放该字段写入是否安全。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实 PR 中合法开放编辑字段的命中占比待后续实证统计。 |
