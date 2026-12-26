# 规则说明卡片：`data.sqlalchemy_cascade_delete_introduced`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `sqlalchemy` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.sqlalchemy_cascade_delete_introduced` |
| 规则名称 | SQLAlchemy 模型外键引入或降级为 CASCADE 级联删除 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、SQLAlchemy（Rule Pack：`sqlalchemy`；质量属性：`reliability`；破坏性：`breaking`） |
| 依赖层级 | `database` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

既有 SQLAlchemy ORM 模型上将 `ForeignKey(..., ondelete=...)` 从保护策略（省略/`RESTRICT`/`NO ACTION`/`SET NULL`/`SET DEFAULT`）降级为 `CASCADE`，或在既有模型新增 `ondelete="CASCADE"` 外键。

### 为什么值得检测

数据库级 `ON DELETE CASCADE` 会在父记录删除时无声级联清除全部关联子表记录，往往造成超出预期的业务数据丢失。

### 现有规则为什么不能覆盖

既有 Django 级联删除规则仅解析 Django `ForeignKey(on_delete=models.CASCADE)`，不覆盖 SQLAlchemy `ForeignKey(..., ondelete="CASCADE")`。

### 研究或工程价值

聚焦既有 ORM 模型的数据库级外键级联删除风险，同时排除新建表与高频 ORM `relationship(cascade=...)` 噪声。

## 4. 检测定义

### 比较单位

单个既有 SQLAlchemy ORM 模型列中的 `ForeignKey(...)` 参数集合（`base` 与 `head` 对比）。

### 适用性

适用范围：Python、SQLAlchemy。归属规则包 `sqlalchemy`（依赖层级 `database`），仅在激活 `sqlalchemy` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

ORM 基类闭集：`DeclarativeBase`、`DeclarativeBaseNoMeta`、`declarative_base()` / `generate_base()` / `@as_declarative()` 及声明 `__tablename__` 的具体表模型；外键保护策略闭集：省略（默认 `NO ACTION`）、`RESTRICT`、`NO ACTION`、`SET NULL`、`SET DEFAULT`；目标级联策略：`CASCADE`（忽略大小写）。

### 触发条件

既有表模型列将 `ForeignKey` 的 `ondelete` 从非 `CASCADE` 保护策略改为 `CASCADE`（忽略大小写），或既有表模型新增含 `ForeignKey(..., ondelete="CASCADE")` 的列时触发 Hit。

### 触发特征

- `sqlalchemy_model_resolved`：`source` 为 变更类继承 `DeclarativeBase`/`declarative_base()` 或声明 `__tablename__`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `foreign_key_cascade_introduced`：`source` 为 既有模型新增或将既有外键 `ondelete` 降级为 `CASCADE`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

新建表模型类、将 `CASCADE` 改回 `SET NULL`/`RESTRICT` 等保护策略、既有外键本来就是 `CASCADE` 的无关修改、ORM `relationship(cascade=...)`、测试文件及 Alembic 迁移脚本。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

`data.sqlalchemy_cascade_delete_introduced` Finding，包含模型名、列名、策略前后值、严重度 High 与证据切片。

### 证据位置

file path、field or class node、changed lines。

### 上下文切片

展示变更的外键列定义切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件；
- **Unanalyzed**：未解析自定义 ORM 基类记 `missing_framework_context`；`ondelete` 传入动态变量、`**kwargs` 解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.sqlalchemy_cascade_delete_introduced.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_sqlalchemy_pack.py`。

## 5. 理论与项目依据

- SQLAlchemy 2.0 Documentation: Defining Foreign Keys & `ON DELETE CASCADE`
- PostgreSQL / MySQL Reference: Foreign Key Referential Actions (`ON DELETE CASCADE`)

## 6. 限制与反例

- 可能误报：确实存在强生命周期隶属关系的关联扩展列新增 `CASCADE` 时仍会提示人工复核。
- 可能漏报：不覆盖 ORM 层的 `relationship(..., cascade="all, delete-orphan")` 变更，也不覆盖表级 `ForeignKeyConstraint` 动态构造。
- Python 动态特性限制：未解析自定义 ORM 基类记为 Unanalyzed（`missing_framework_context`）；`ondelete` 传入动态变量或 `**kwargs` 解包记为 `unsupported_structure_details`。
- 规则不判断：不判断父子表业务归属关系是否应当级联清理。
- 必须人工复核的上下文：需确认删除父记录时级联清空子表是否符合审计与数据留存要求，或应改为 `RESTRICT` / `SET NULL` / 软删除。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 SQLAlchemy 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 后续是否需要单独拆分 ORM `relationship` 级联删除规则待实证评估。 |
