# 规则说明卡片：`data.django_irreversible_migration`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 落地检测器与闭集黄金测试，Task 046 经三仓 240 条隔离真实 PR 切片实证 2 PR / 3 条命中零误报晋升）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.django_irreversible_migration` |
| 规则名称 | 不可逆数据迁移操作 |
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
| 严重度 | `Medium` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

Django 迁移文件中的 migrations.RunPython 未提供 reverse_code（或显式为 None），或 migrations.RunSQL 未提供 reverse_sql（或显式为 None）。

### 为什么值得检测

Django 官方明确声明缺少反向参数的 RunPython / RunSQL 默认不可逆，上线异常需要回退迁移时将直接抛出 IrreversibleError 阻断回滚。

### 现有规则为什么不能覆盖

data.django_destructive_migration 对 RunPython / RunSQL 仅保守记为 Unanalyzed，未检查其可逆性契约。

### 研究或工程价值

零数据库方言耦合，精准提示数据迁移缺失反向回滚钩子。

## 4. 检测定义

### 比较单位

migrations/ 路径下新增或修改的 RunPython 与 RunSQL 调用节点。

### 适用性

适用范围：Python、Django。依赖层级 `database`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

非 squashed 迁移中，RunPython 缺少第二位置参数与 reverse_code 关键字（或显式 None），或 RunSQL 缺少第二位置参数与 reverse_sql 关键字（或显式 None）时触发 Hit。

### 触发特征

- `migration_data_op`：`source` 为migrations/ 路径下调用最后一段为 RunPython 或 RunSQL；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['RunPython', 'RunSQL']`；`required` 为 `true`。
- `reverse_missing_or_none`：`source` 为缺少反向位置/关键字参数或显式传入 None；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

提供了非 None 的 reverse_code / reverse_sql（包括 RunPython.noop / RunSQL.noop）；squashed 迁移文件。

### 输入

head Python AST、文件路径、三点 Diff。

### Finding

data.django_irreversible_migration Finding，包含操作名、缺失参数名与证据切片。

### 证据位置

file path、call node、added lines。

### 上下文切片

展示 RunPython / RunSQL 调用代码切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.django_irreversible_migration.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- Django Documentation: Migration Operations - RunPython (reverse_code & IrreversibleError)
- Django Documentation: Migration Operations - RunSQL (reverse_sql & IrreversibleError)

## 6. 限制与反例

- 可能误报：确实无法逆转的数据清洗或历史表清理可能有意保持不可逆（但显式写明或评审确认仍有价值）。
- 可能漏报：提供了空的自定义反向函数或错误 SQL 的反向逻辑不会被静态验证其语义正确性。
- Python 动态特性限制：通过 *args / **kwargs 动态传参或切片截断时记为 Unanalyzed。
- 规则不判断：不验证正向/反向函数或 SQL 的执行正确性与性能。
- 必须人工复核的上下文：需确认是否应补充逆向回滚逻辑或显式使用 RunPython.noop / RunSQL.noop。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中数据迁移采用 noop 与缺失反向的比例待实证统计。 |
