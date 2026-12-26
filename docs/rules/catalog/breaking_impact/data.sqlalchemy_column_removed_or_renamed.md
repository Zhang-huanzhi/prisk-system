# 规则说明卡片：`data.sqlalchemy_column_removed_or_renamed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `sqlalchemy` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.sqlalchemy_column_removed_or_renamed` |
| 规则名称 | SQLAlchemy 模型列删除或改名未保留原列名 |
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

既有 SQLAlchemy ORM 模型删除既有列属性、重命名列属性而未通过 `mapped_column("old_name", ...)` / `Column("old_name", ...)` 保留原数据库列名，或直接更改既有列的显式数据库列名参数。

### 为什么值得检测

Alembic autogenerate 默认将未保留原列名的属性改名识别为 `drop_column` + `add_column`，滚动发布期间会直接导致数据丢失或旧版服务查询报错。

### 现有规则为什么不能覆盖

既有 Django 字段改名规则仅覆盖 Django Field 与 `db_column=` 参数，不识别 SQLAlchemy `Column`/`mapped_column` 位置字符串列名与 `name=` 关键字。

### 研究或工程价值

在 ORM 建模阶段提前拦截高危删列与不安全改名，并对保留原列名的安全属性重构自动放行。

## 4. 检测定义

### 比较单位

单个既有 SQLAlchemy ORM 模型类在 `base` 与 `head` 中的列属性与有效数据库列名集合。

### 适用性

适用范围：Python、SQLAlchemy。归属规则包 `sqlalchemy`（依赖层级 `database`），仅在激活 `sqlalchemy` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

ORM 基类闭集：`DeclarativeBase`、`DeclarativeBaseNoMeta`、`declarative_base()` / `generate_base()` / `@as_declarative()` 及声明 `__tablename__` 的具体表模型；有效数据库列名取显式位置字符串参数或 `name="..."`，未显式指定时取 Python 属性名。

### 触发条件

既有表模型删除列属性且 `head` 中无任何列保留该有效数据库列名，或修改既有列的显式数据库列名参数时触发 Hit。

### 触发特征

- `sqlalchemy_model_resolved`：`source` 为 变更类继承 `DeclarativeBase`/`declarative_base()` 或声明 `__tablename__`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `effective_db_column_lost_or_changed`：`source` 为 `base` 有效数据库列名在 `head` 中消失或被改名；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

Python 属性改名但通过 `mapped_column("old_name", ...)` / `Column("old_name", ...)` / `name="old_name"` 保留原数据库列名、纯新增列、新建表模型、仅修改 `relationship`/方法或测试文件。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

`data.sqlalchemy_column_removed_or_renamed` Finding，包含模型名、移除/改名列清单、严重度 High 与证据切片。

### 证据位置

file path、class node、changed lines。

### 上下文切片

展示变更的 SQLAlchemy 模型类切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件；
- **Unanalyzed**：未解析自定义 ORM 基类记 `missing_framework_context`；显式列名参数为动态变量、`**kwargs` 解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.sqlalchemy_column_removed_or_renamed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_sqlalchemy_pack.py`。

## 5. 理论与项目依据

- SQLAlchemy 2.0 Documentation: Naming Declarative Columns Explicitly (`mapped_column("col_name", ...)`)
- Alembic Documentation: Auto Generating Migrations (What Does Autogenerate Detect and Not Detect)

## 6. 限制与反例

- 可能误报：已完成两阶段下线流程、确认旧实例已全部停止读取该列的清理提交仍会提示复核。
- 可能漏报：列定义位于父类 Mixin 中且仅修改父类时，只在该父类文件内提示，不跨文件展开所有子类表清单。
- Python 动态特性限制：未解析自定义 ORM 基类记为 Unanalyzed（`missing_framework_context`）；显式列名参数为动态变量或存在 `**kwargs` 解包记为 `unsupported_structure_details`。
- 规则不判断：不判定该列是否已在线上停读写，也不检查配套 Alembic 脚本是否手工改为 `alter_column` 重命名。
- 必须人工复核的上下文：若仅重命名属性请保留原数据库列名参数；若确需删列请确认滚动发布兼容与数据备份。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 SQLAlchemy 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中超长 ORM 模型类删除单列时的证据展示粒度待实证观察。 |
