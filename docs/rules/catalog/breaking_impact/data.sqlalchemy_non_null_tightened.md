# 规则说明卡片：`data.sqlalchemy_non_null_tightened`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `sqlalchemy` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.sqlalchemy_non_null_tightened` |
| 规则名称 | SQLAlchemy ORM 非空列约束收紧且无 server_default |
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

既有 SQLAlchemy ORM 模型新增无 `server_default` 的非空列（`Column(..., nullable=False)` 或非可选 `Mapped[T]`），或将既有可空列收紧为非空且未提供 `server_default`。

### 为什么值得检测

SQLAlchemy 的 `default=...` 仅在 Python 层生效，对已有数据表执行 `NOT NULL` 迁移时若无数据库级 `server_default` 或回填迁移，会因历史 NULL 行直接失败。

### 现有规则为什么不能覆盖

既有 Django 非空约束规则仅解析 Django Model Field 与 Migration `AddField`/`AlterField`，不识别 SQLAlchemy 2.0 `Mapped[T]` 隐式非空与 `mapped_column`/`Column` 的 `server_default` 语义。

### 研究或工程价值

统一覆盖 SQLAlchemy 1.4/2.0 ORM 模型的非空收紧变更，并排除新建表类与主键列噪声。

## 4. 检测定义

### 比较单位

单个既有 SQLAlchemy ORM 模型类中的变更列定义（`base` 与 `head` 对比）。

### 适用性

适用范围：Python、SQLAlchemy。归属规则包 `sqlalchemy`（依赖层级 `database`），仅在激活 `sqlalchemy` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

ORM 基类闭集：`DeclarativeBase`、`DeclarativeBaseNoMeta`、`declarative_base()` / `generate_base()` / `@as_declarative()`（含跨文件解析）及声明 `__tablename__` 的具体表模型；列定义闭集：`Column(...)`、`mapped_column(...)` 与 `Mapped[...]`。

### 触发条件

既有表模型新增无 `server_default` 的非空列（显式 `nullable=False` 或非可选 `Mapped[T]`，非 `primary_key`），或将既有可空列收紧为非空且无 `server_default` 时触发 Hit。

### 触发特征

- `sqlalchemy_model_resolved`：`source` 为 变更类继承 `DeclarativeBase`/`declarative_base()` 或声明 `__tablename__`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `non_null_without_server_default`：`source` 为 既有模型新增非空列或将可空列收紧为非空且缺少 `server_default`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

新建 ORM 表模型类、配置非 `None` `server_default`、可空列（`nullable=True` / `Mapped[T | None]`）、主键列、既有已非空列的无关属性修改、测试文件及 Alembic 迁移脚本。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

`data.sqlalchemy_non_null_tightened` Finding，包含模型名、列名、变更类型、严重度 High 与证据切片。

### 证据位置

file path、field or class node、changed lines。

### 上下文切片

展示变更的 SQLAlchemy 模型列定义切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件；
- **Unanalyzed**：未解析自定义 ORM 基类（无 `__tablename__`）记 `missing_framework_context`；动态 `nullable=` 变量、`**kwargs` 解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.sqlalchemy_non_null_tightened.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_sqlalchemy_pack.py`。

## 5. 理论与项目依据

- SQLAlchemy 2.0 Documentation: ORM Mapped Class Configuration & `mapped_column()` Nullability
- SQLAlchemy 2.0 Documentation: Column INSERT/UPDATE Defaults vs `server_default`

## 6. 限制与反例

- 可能误报：同 PR 若已在配套 Alembic 迁移中先回填历史数据再加 `NOT NULL`，ORM 模型侧仍会提示人工核对。
- 可能漏报：通过反射或运行期动态 attach `Column` 添加的非空列不在静态类体 AST 中。
- Python 动态特性限制：未解析自定义 ORM 基类（无 `__tablename__`）记为 Unanalyzed（`missing_framework_context`）；动态 `nullable=` 变量或 `**kwargs` 解包记为 `unsupported_structure_details`。
- 规则不判断：不校验配套 Alembic 脚本是否已安排历史数据回填步骤。
- 必须人工复核的上下文：需确认是否配置了数据库级 `server_default`，或在配套迁移脚本中采用了先加可空列、回填再收紧的两步发布策略。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 SQLAlchemy 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中 ORM 与 Alembic 同 PR 修改时的双端协同提示体验待实证观察。 |
