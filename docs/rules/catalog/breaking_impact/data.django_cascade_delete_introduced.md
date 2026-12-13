# 规则说明卡片：`data.django_cascade_delete_introduced`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 接入检测器与闭集黄金测试；Task 046 在 240 条隔离 DRF PR 上达成 0 误报，并在 NetBox 真实历史提交 `426805cd` 中零配置完成 `PROTECT → CASCADE` 降级真阳性切片实证）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.django_cascade_delete_introduced` |
| 规则名称 | 已有外键保护策略降级为级联删除 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Django |
| 依赖层级 | `database` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

已有 Django Model 字段（ForeignKey / OneToOneField）或迁移 AlterField 将原本受保护的删除策略（PROTECT/RESTRICT/SET_NULL/SET_DEFAULT/DO_NOTHING）改为 CASCADE。

### 为什么值得检测

新建外键使用 CASCADE 在父子表场景十分常见，直接全报噪音极高；但将既有受保护外键改为 CASCADE 属于显著的删除影响面扩张，删除单条父记录可能级联抹除大量关联业务记录。

### 现有规则为什么不能覆盖

既有数据规则检测删表删列、非空与改名，未覆盖外键 on_delete 保护策略降级。

### 研究或工程价值

仅在 base 为保护策略且 head 变为 CASCADE 时触发，几乎零误报。

## 4. 检测定义

### 比较单位

已有 Django Model 的 ForeignKey / OneToOneField 字段，以及成对编辑的迁移 AlterField 中的 on_delete 参数。

### 适用性

适用范围：Python、Django。依赖层级 `database`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

base 的 on_delete 属于闭集 {PROTECT, RESTRICT, SET_NULL, SET_DEFAULT, DO_NOTHING} 且 head 变为 CASCADE 时触发 Hit。

### 触发特征

- `relation_field_ctor`：`source` 为ForeignKey 或 OneToOneField 构造调用；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['ForeignKey', 'OneToOneField']`；`required` 为 `true`。
- `on_delete_downgraded_to_cascade`：`source` 为base on_delete 属于受保护闭集且 head 为 CASCADE；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

新建外键直接写 on_delete=CASCADE；原本即 CASCADE；由 CASCADE 收紧为 PROTECT/SET_NULL。

### 输入

base/head Python AST（含预解析基类）、三点 Diff。

### Finding

data.django_cascade_delete_introduced Finding，包含字段名、前后 on_delete 策略与证据切片。

### 证据位置

file path、field or AlterField node、changed lines。

### 上下文切片

展示外键 on_delete 变更切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.django_cascade_delete_introduced.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- Django Documentation: Model field reference - ForeignKey.on_delete (CASCADE, PROTECT, RESTRICT, SET_NULL)
- Django Documentation: Making queries - Deleting objects (cascade behavior)

## 6. 限制与反例

- 可能误报：业务明确需要将弱关联改为强生命周期绑定并同步清理子表时会命中，需人工确认意图。
- 可能漏报：使用自定义可调用对象 on_delete=custom_fn 或仅在新建独立迁移文件中写入 AlterField 且未修改 models.py 时无法看到 base 策略。
- Python 动态特性限制：on_delete 为动态表达式或 **kwargs 解包、或自定义 Model 基类未解析时记为 Unanalyzed。
- 规则不判断：不统计生产库关联子表行数，也不判断是否实际发生级联删除。
- 必须人工复核的上下文：需确认子表数据是否允许随父表一并清除，以及管理后台和软删除逻辑是否匹配。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓命中频次待后续实证统计。 |
