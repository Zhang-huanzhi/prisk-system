# 规则说明卡片：`data.alembic_raw_sql_or_unique_lock`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `alembic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.alembic_raw_sql_or_unique_lock` |
| 规则名称 | Alembic 迁移原生 SQL 或已有表唯一约束锁表风险 |
| 版本 | `v1` |
| 规则阵营 | `breaking_impact` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Alembic（Rule Pack：`alembic`；质量属性：`reliability`；破坏性：`breaking`） |
| 依赖层级 | `database` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

Alembic 迁移 `upgrade()` 执行 `op.execute(...)` / `op.get_bind().execute(...)` 原生 SQL，或在已有表上执行 `op.create_unique_constraint(...)` / `op.create_index(..., unique=True)`。

### 为什么值得检测

迁移内原生 SQL 绕过结构化迁移原语，可能隐含锁表或不可逆数据改写；在已有业务表创建唯一约束或唯一索引不仅可能因历史重复数据失败，还会在大表上触发写锁阻塞。

### 现有规则为什么不能覆盖

既有规则仅覆盖 Django `RunSQL` 与 `AddConstraint`，未覆盖 Alembic `upgrade()` 中的 `op.execute`、`create_unique_constraint` 与 `create_index(unique=True)`。

### 研究或工程价值

统一审查 Alembic 迁移中的原生 SQL 与已有表唯一索引锁风险，并自动豁免同一 `upgrade()` 中 `op.create_table(...)` 新建表上的建索引操作。

## 4. 检测定义

### 比较单位

Alembic 迁移脚本 `upgrade()` 作用域内单次变更的 `op.execute`、`create_unique_constraint` 或 `create_index` 调用节点。

### 适用性

适用范围：Python、Alembic。归属规则包 `alembic`（依赖层级 `database`），仅在激活 `alembic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

迁移路径闭集：`alembic/versions/*.py` 与 `migrations/versions/*.py`；操作闭集：`upgrade()` 作用域内的 `op.execute`、`op.get_bind().execute`、`op`/`batch_op.create_unique_constraint` 与 `op`/`batch_op.create_index(..., unique=True)`。

### 触发条件

`upgrade()` 中出现变更的 `op.execute(...)` / `op.get_bind().execute(...)`，或在非本次 `create_table` 新建表上执行 `create_unique_constraint(...)` / `create_index(..., unique=True)` 时触发 Hit。

### 触发特征

- `alembic_migration_path`：`source` 为 文件路径匹配 `alembic/versions/` 或 `migrations/versions/` 迁移脚本；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `raw_sql_or_existing_table_unique`：`source` 为 `upgrade()` 执行原生 SQL 或对已有表新增唯一约束/唯一索引；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

非唯一普通索引（`unique=False` 或省略 `unique`）、作用于同一 `upgrade()` 新建表（`op.create_table`）的唯一约束/唯一索引、`downgrade()` 中调用或测试文件。

### 输入

head Python AST、三点 Diff。

### Finding

`data.alembic_raw_sql_or_unique_lock` Finding，包含操作名、风险类别、表名、严重度 High 与证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示 `upgrade()` 中 `op.execute` 或唯一约束/索引调用切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件；
- **Unanalyzed**：非迁移路径调用记 `missing_framework_context`；`unique=` 传入动态变量、`*args`/`**kwargs` 解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.alembic_raw_sql_or_unique_lock.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_alembic_pack.py`。

## 5. 理论与项目依据

- Alembic Documentation: Operation Reference (`op.execute`, `op.create_unique_constraint`, `op.create_index`)
- PostgreSQL Documentation: Building Indexes Concurrently & Lock Modes

## 6. 限制与反例

- 可能误报：轻量只读/幂等元数据语句的 `op.execute`，或使用 `postgresql_concurrently=True` 的唯一索引（仍存在重复数据冲突风险）仍会给出复核提示。
- 可能漏报：封装在外部模块辅助函数中的原生 SQL 执行不在单文件 `upgrade()` 调用范围内。
- Python 动态特性限制：非迁移路径调用记为 Unanalyzed（`missing_framework_context`）；`unique=` 传入动态变量、`*args`/`**kwargs` 解包或切片截断记为 `unsupported_structure_details`。
- 规则不判断：不解析原生 SQL 文本的锁等级，也不检查生产表历史重复数据。
- 必须人工复核的上下文：需人工审阅 `op.execute` 的幂等性、锁表范围与回滚方案；建唯一索引前核查历史重复数据并评估在线建索引窗口。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 Alembic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中 `op.execute` 用于 PostgreSQL ENUM/扩展管理的占比待实证观察。 |
