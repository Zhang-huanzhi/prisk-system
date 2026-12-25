# 规则说明卡片：`api.pydantic_validator_removed_or_weakened`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `pydantic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.pydantic_validator_removed_or_weakened` |
| 规则名称 | Pydantic 校验器或 Field 约束移除/放宽 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `pr_intrinsic` |
| 适用范围 | Python、Pydantic（Rule Pack：`pydantic`；质量属性：`reliability`；破坏性：`contract_change`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `Medium` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

既有 Pydantic BaseModel / BaseSettings 移除了 @field_validator/@model_validator/@validator/@root_validator 方法（或删减其覆盖字段），或移除/放宽了 Field(min_length/max_length/ge/gt/le/lt/pattern) 输入边界约束。

### 为什么值得检测

输入校验边界是防止超长载荷、负数金额、越界分页或畸形格式数据进入业务逻辑与数据库的第一道防线，静默放宽或删除校验器会引入数据完整性与资源耗尽风险。

### 现有规则为什么不能覆盖

既有规则不覆盖 Pydantic 声明式 Field 边界约束和自定义 validator 装饰器。

### 研究或工程价值

精准比较数值上下界变化方向（放宽命中、收紧放行）与 validator 覆盖字段集合。

## 4. 检测定义

### 比较单位

既有 Pydantic BaseModel/BaseSettings 子类的 validator 方法集与 Field(...) 约束参数。

### 适用性

适用范围：Python、Pydantic。归属规则包 `pydantic`（依赖层级 `framework`），仅在激活 `pydantic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

装饰器闭集 {field_validator, model_validator, validator, root_validator}；Field 约束闭集：下界 {min_length, ge, gt, min_items, min_digits}、上界 {max_length, le, lt, max_items, max_digits}、正则 {pattern, regex}。

### 触发条件

移除 validator 方法/删减目标字段、移除 Field 边界/正则约束、下界（min_length/ge/gt/min_items）减小、上界（max_length/le/lt/max_items）增大，或 pattern 退化为通配（.* / .+）时触发 Hit。

### 触发特征

- `pydantic_class_resolved`：`source` 为 变更类继承自 BaseModel 或 BaseSettings；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `validator_or_field_constraint_weakened`：`source` 为 validator 移除/减字段或 Field 数值/正则约束移除/放宽；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

新增 validator、收紧 Field 约束（如 max_length 从 255 降至 100 或 min_length 从 1 升至 8）、仅修改 description/title。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

api.pydantic_validator_removed_or_weakened Finding，包含模型名、被放宽约束明细、严重度 Medium 与证据切片。

### 证据位置

file path、class node、changed lines。

### 上下文切片

展示 Pydantic 模型与约束变更切片。

### 影响类型

`pr_intrinsic_risk`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.pydantic_validator_removed_or_weakened.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_pydantic_pack.py`。

## 5. 理论与项目依据

- Pydantic V2 Documentation: Validators (field_validator / model_validator) & Field Constraints
- MITRE CWE-20: Improper Input Validation
- OWASP API Security Top 10:2023 API4 Unrestricted Resource Consumption

## 6. 限制与反例

- 可能误报：业务需求合理放宽输入上限（如简介长度从 200 增至 500）时仍会给出复核提示。
- 可能漏报：仅修改 validator 函数体内部逻辑使其变宽松（而方法与装饰器签名不变）或使用自定义 Annotated 类型（如 constr/PositiveInt）替换不会被本静态约束比对捕获。
- Python 动态特性限制：Field 约束值为非常量变量/表达式或 @field_validator 使用 *args 解包时记为 Unanalyzed。
- 规则不判断：不判定放宽后的业务边界是否合理或数据库列宽是否足够。
- 必须人工复核的上下文：需核对放宽后的上下界是否与数据库字段长度及下游处理能力匹配，以及被移除的 validator 是否已有替代校验。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 Pydantic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中 max_length 正常业务扩容的噪声比例待实证评估。 |
