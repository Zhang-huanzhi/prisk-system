# 规则说明卡片：`data.django_unique_constraint_added`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 落地检测器与闭集黄金测试，Task 046 经三仓 240 条隔离真实 PR 切片实证 8 PR / 14 条命中零误报晋升）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.django_unique_constraint_added` |
| 规则名称 | 已有表新增唯一约束 |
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

对已有数据库表通过迁移（AddField/AlterField unique=True、AddConstraint(UniqueConstraint)、AlterUniqueTogether）或已有模型字段变更追加唯一约束。

### 为什么值得检测

对已有生产表新增唯一约束存在两类典型事故：一是历史脏数据中存在重复值导致发布迁移直接抛 IntegrityError 中断；二是大表同步建唯一索引可能持表级写锁阻塞线上业务。

### 现有规则为什么不能覆盖

data.django_non_null_constraint_tightened 仅检测非空约束收紧，不覆盖唯一约束新增。

### 研究或工程价值

严格排除 CreateModel 新建表、新建模型与 squashed 迁移，聚焦已有表的高危约束变更。

## 4. 检测定义

### 比较单位

迁移文件中的 AddField/AlterField(unique=True)、AddConstraint(UniqueConstraint)、AlterUniqueTogether，以及非迁移文件中已有 Django Model 的已有字段 unique 变更。

### 适用性

适用范围：Python、Django。依赖层级 `database`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

满足以下任一条件时触发 Hit：① 非 squashed 迁移中 AddField/AlterField（非 CreateModel 内）新增 unique=True，或新增 AddConstraint(UniqueConstraint) / 非空 AlterUniqueTogether；② 已有 Model 已有字段由非唯一变为 unique=True。

### 触发特征

- `existing_table_unique_surface`：`source` 为迁移操作（排除 CreateModel/squashed）或已有模型已有字段；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['unique_field', 'UniqueConstraint', 'unique_together']`；`required` 为 `true`。
- `constraint_added`：`source` 为head 引入唯一约束且 base 不存在相同唯一约束；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

CreateModel 新表或新建模型类上的 unique=True；取消 unique=True；空 AlterUniqueTogether；squashed 迁移。

### 输入

base/head Python AST（含 in_create_model 与基类解析）、文件路径、三点 Diff。

### Finding

data.django_unique_constraint_added Finding，包含操作/字段名、约束类型与证据切片。

### 证据位置

file path、call or field node、changed lines。

### 上下文切片

展示新增唯一约束的迁移操作或模型字段切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.django_unique_constraint_added.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- Django Documentation: Model field reference - Field.unique
- Django Documentation: Database Constraints - UniqueConstraint & Migration Operations (AddConstraint)
- PostgreSQL Documentation: CREATE INDEX - Building Indexes Concurrently & Locking

## 6. 限制与反例

- 可能误报：小表或已提前完成去重清洗的业务表新增唯一约束可能完全安全。
- 可能漏报：通过 RunSQL 手写 CREATE UNIQUE INDEX 不会被本规则解析 SQL 捕获。
- Python 动态特性限制：unique= 为变量、含 **kwargs 解包或自定义模型基类未解析时记为 Unanalyzed。
- 规则不判断：不查询生产库是否存在重复值，也不检测数据库引擎版本与表大小。
- 必须人工复核的上下文：需在上线前检查历史数据唯一性，并在大表场景评估并发建索引或分步发布方案。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓命中率与误报样本待后续实证评估。 |
