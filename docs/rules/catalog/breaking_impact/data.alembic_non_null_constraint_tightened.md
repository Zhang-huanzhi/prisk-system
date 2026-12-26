# 规则说明卡片：`data.alembic_non_null_constraint_tightened`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `alembic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.alembic_non_null_constraint_tightened` |
| 规则名称 | Alembic 迁移非空约束收紧且无 server_default |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Alembic（Rule Pack：`alembic`；质量属性：`compatibility`；破坏性：`breaking`） |
| 依赖层级 | `database` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

Alembic 迁移 `upgrade()` 中执行 `op.alter_column(..., nullable=False)`（且 `existing_nullable` 非 `False`）或对已有表执行 `op.add_column(..., sa.Column(..., nullable=False))`，同时未配置 `server_default`。

### 为什么值得检测

对已有表新增非空列或将可空列收紧为非空而无数据库级 `server_default`，一旦生产表存在历史行或 NULL 值，迁移将直接报错失败并可能短暂锁表。

### 现有规则为什么不能覆盖

既有 Django 非空迁移规则仅解析 Django `AddField`/`AlterField`，不覆盖 Alembic `alter_column` / `add_column` 及 `batch_alter_table` 语法。

### 研究或工程价值

与 Django `AddField`/`AlterField` 非空约束规则对称，并自动豁免 `existing_nullable=False`（既有非空列改类型）与本次 `create_table` 新建表。

## 4. 检测定义

### 比较单位

Alembic 迁移脚本 `upgrade()` 作用域内单次变更的 `alter_column` 或 `add_column` 调用节点。

### 适用性

适用范围：Python、Alembic。归属规则包 `alembic`（依赖层级 `database`），仅在激活 `alembic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

迁移路径闭集：`alembic/versions/*.py` 与 `migrations/versions/*.py`；操作闭集：`upgrade()` 作用域内的 `op`/`batch_op` 上的 `alter_column` 与 `add_column`。

### 触发条件

`upgrade()` 中对非新建表执行 `alter_column(..., nullable=False)`（无 `server_default` 且 `existing_nullable` 不为 `False`）或 `add_column(..., Column(..., nullable=False))`（无 `server_default` 且非主键）时触发 Hit。

### 触发特征

- `alembic_migration_path`：`source` 为 文件路径匹配 `alembic/versions/` 或 `migrations/versions/` 迁移脚本；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `non_null_op_without_server_default`：`source` 为 `upgrade()` 中 `alter_column` 或 `add_column` 收紧为 `nullable=False` 且无 `server_default`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

带有非 `None` `server_default`、`existing_nullable=False`、`nullable=True`、主键列、作用于同一 `upgrade()` 新建表、`downgrade()` 中调用或测试文件。

### 输入

head Python AST、三点 Diff。

### Finding

`data.alembic_non_null_constraint_tightened` Finding，包含操作名、表名、严重度 High 与证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示 `upgrade()` 中 `alter_column` 或 `add_column` 调用切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件；
- **Unanalyzed**：非迁移路径调用记 `missing_framework_context`；动态 `nullable=` 变量、无法静态解析的 `Column` 参数、`*args`/`**kwargs` 解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.alembic_non_null_constraint_tightened.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_alembic_pack.py`。

## 5. 理论与项目依据

- Alembic Documentation: Operation Reference (`op.alter_column`, `op.add_column`)
- PostgreSQL Documentation: `ALTER TABLE ADD COLUMN` / `SET NOT NULL` Constraints

## 6. 限制与反例

- 可能误报：同一 `upgrade()` 中在 `alter_column` 前已通过 `op.execute("UPDATE ... SET col = ... WHERE col IS NULL")` 回填历史数据时仍会提示人工复核。
- 可能漏报：封装在外部辅助函数或原生 `op.execute("ALTER TABLE ... SET NOT NULL")` 中的约束收紧不由本规则直接匹配（原生 SQL 由 `data.alembic_raw_sql_or_unique_lock` 捕获）。
- Python 动态特性限制：非迁移路径调用记为 Unanalyzed（`missing_framework_context`）；`nullable` 传入动态变量、`Column` 变量引用或 `*args`/`**kwargs` 解包记为 `unsupported_structure_details`。
- 规则不判断：不分析前后 SQL 语句是否已完全回填存量 NULL 值。
- 必须人工复核的上下文：需确认已配置 `server_default` 或在收紧约束前完成了存量数据回填。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 Alembic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中先 `UPDATE` 回填再 `alter_column(nullable=False)` 的占比待实证观察。 |
