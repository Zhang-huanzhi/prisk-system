# 规则说明卡片：`data.sqlalchemy_unique_constraint_added`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `sqlalchemy` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.sqlalchemy_unique_constraint_added` |
| 规则名称 | SQLAlchemy 既有模型新增唯一约束或唯一索引 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、SQLAlchemy（Rule Pack：`sqlalchemy`；质量属性：`compatibility`；破坏性：`breaking`） |
| 依赖层级 | `database` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

既有 SQLAlchemy ORM 模型在列定义上新增 `unique=True`，或在 `__table_args__` 中新增 `UniqueConstraint(...)` / `Index(..., unique=True)`。

### 为什么值得检测

在存量业务表上新增唯一约束会因历史重复记录导致迁移失败，且在大表上同步建唯一索引可能阻塞线上写入。

### 现有规则为什么不能覆盖

既有 Django 唯一约束规则仅覆盖 Django Model 字段与 Migration `AddConstraint`/`AlterUniqueTogether`，不解析 SQLAlchemy 列 `unique=True` 与 `__table_args__`。

### 研究或工程价值

覆盖 SQLAlchemy 列级与表级 `__table_args__` 两类唯一约束新增，并自动排除新建表模型与主键列。

## 4. 检测定义

### 比较单位

单个既有 SQLAlchemy ORM 模型类的列 `unique` 属性与 `__table_args__` 唯一约束集合（`base` 与 `head` 对比）。

### 适用性

适用范围：Python、SQLAlchemy。归属规则包 `sqlalchemy`（依赖层级 `database`），仅在激活 `sqlalchemy` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

ORM 基类闭集：`DeclarativeBase`、`DeclarativeBaseNoMeta`、`declarative_base()` / `generate_base()` / `@as_declarative()` 及声明 `__tablename__` 的具体表模型；唯一约束闭集：列级 `unique=True`、`__table_args__` 中的 `UniqueConstraint(...)` 与 `Index(..., unique=True)`。

### 触发条件

既有表模型新增 `unique=True` 列（非 `primary_key`）、将既有列由非唯一改为 `unique=True`，或在 `__table_args__` 中新增 `UniqueConstraint(...)` / `Index(..., unique=True)` 时触发 Hit。

### 触发特征

- `sqlalchemy_model_resolved`：`source` 为 变更类继承 `DeclarativeBase`/`declarative_base()` 或声明 `__tablename__`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `unique_constraint_added`：`source` 为 列新增 `unique=True` 或 `__table_args__` 新增唯一约束/唯一索引；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

新建表模型类、普通非唯一索引（`Index(..., unique=False)` / `index=True`）、主键列、移除唯一约束、测试文件及 Alembic 迁移脚本。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

`data.sqlalchemy_unique_constraint_added` Finding，包含模型名、列名或约束清单、严重度 High 与证据切片。

### 证据位置

file path、field or class node、changed lines。

### 上下文切片

展示变更的列或 `__table_args__` 切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件；
- **Unanalyzed**：未解析自定义 ORM 基类记 `missing_framework_context`；动态 `unique=` 变量、动态 `__table_args__` 表达式或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.sqlalchemy_unique_constraint_added.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_sqlalchemy_pack.py`。

## 5. 理论与项目依据

- SQLAlchemy 2.0 Documentation: Defining Constraints and Indexes (`UniqueConstraint`, `Index`)
- PostgreSQL Documentation: `CREATE UNIQUE INDEX` & Locking Considerations

## 6. 限制与反例

- 可能误报：小表或确认无历史重复数据的业务表新增唯一约束仍会给出复核提示。
- 可能漏报：通过外部 `__table_args__` 函数动态生成或表外事件监听器追加的约束不在类体静态范围内。
- Python 动态特性限制：未解析自定义 ORM 基类记为 Unanalyzed（`missing_framework_context`）；动态 `unique=` 变量或动态 `__table_args__` 表达式记为 `unsupported_structure_details`。
- 规则不判断：不检查生产数据库是否存在重复行，也不评估表的实际数据量。
- 必须人工复核的上下文：上线前需先查询并清理历史重复数据，并对大表评估在线并发建唯一索引方案。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 SQLAlchemy 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中部分唯一索引（`postgresql_where`）在 `__table_args__` 中的使用频次待实证观察。 |
