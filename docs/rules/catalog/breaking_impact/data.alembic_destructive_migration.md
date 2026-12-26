# 规则说明卡片：`data.alembic_destructive_migration`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `alembic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.alembic_destructive_migration` |
| 规则名称 | Alembic 破坏性数据库迁移操作（删表/删列） |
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
| 严重度 | `Critical` |
| 一票抬升 | `true` |
| 一票抬升条件 | `Alembic 迁移文件（alembic/versions/ 或 migrations/versions/）的 upgrade() 函数体中新增或变更 op.drop_table(...) / op.drop_column(...)（含 batch_alter_table 上下文中的 batch_op.drop_column(...)）调用；不含 downgrade() 中的回滚删表/删列操作` |

## 3. 为什么制定

### 观察到的工程问题

Alembic 迁移脚本的 `upgrade()` 函数中新增或变更 `op.drop_table(...)`、`op.drop_column(...)` 或 `batch_op.drop_column(...)` 等破坏性架构删除操作。

### 为什么值得检测

在升级路径直接删表或删列属于不可逆破坏性变更，一旦执行将永久清除表/列数据，并在灰度/滚动发布期间击穿尚未升级的旧版服务。

### 现有规则为什么不能覆盖

既有 Django 破坏性迁移规则仅识别 `DeleteModel`/`RemoveField` 且限定 Django `migrations` 路径，不覆盖 Alembic `upgrade()`/`batch_alter_table()` 与 `downgrade()` 作用域隔离。

### 研究或工程价值

在 Alembic 生态补齐与 `data.django_destructive_migration` 对称的破坏性迁移 Gatekeeper 门控。

## 4. 检测定义

### 比较单位

Alembic 迁移脚本 `upgrade()` 作用域内单次变更的 `op`/`batch_op` 调用节点。

### 适用性

适用范围：Python、Alembic。归属规则包 `alembic`（依赖层级 `database`），仅在激活 `alembic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

迁移路径闭集：`alembic/versions/*.py` 与 `migrations/versions/*.py`（含 `*_migrations/versions/`，排除 `__init__.py`、`env.py` 与测试文件）；破坏性操作闭集：`upgrade()` 作用域内的 `op.drop_table`、`op.drop_column` 及 `with op.batch_alter_table(...) as alias:` 块内的 `alias.drop_column`。

### 触发条件

Alembic 迁移文件 `upgrade()` 函数体中变更的调用命中破坏性操作闭集时触发 Hit 并执行 Gatekeeper 抬升。

### 触发特征

- `alembic_migration_path`：`source` 为 文件路径匹配 `alembic/versions/` 或 `migrations/versions/` 迁移脚本；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `upgrade_destructive_op`：`source` 为 `upgrade()` 作用域内变更调用为 `drop_table` 或 `drop_column`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

`downgrade()` 函数中的 `op.drop_table` / `op.drop_column`（正常建表/加列迁移的回滚代码）、`upgrade()` 中仅包含 `create_table`/`add_column`/`create_index` 等非破坏性操作、或测试文件。

### 输入

head Python AST、三点 Diff。

### Finding

`data.alembic_destructive_migration` Finding，包含操作名、是否经由 `batch_alter_table`、严重度 Critical（Gatekeeper）与证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示 `upgrade()` 中的破坏性操作调用切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 并触发 Gatekeeper 抬升；
- **NotFound**：上下文适用且 `upgrade()` 中仅含非破坏性 Alembic 操作；
- **Unanalyzed**：非迁移路径出现 `op.drop_table`/`op.drop_column` 记 `missing_framework_context`；切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.alembic_destructive_migration.positive` / `.negative` / `.unanalyzed` 与 `gatekeeper.alembic_destructive_migration`）与单元测试 `backend/tests/domain/rules/test_alembic_pack.py`。

## 5. 理论与项目依据

- Alembic Documentation: Operation Reference (`op.drop_table`, `op.drop_column`, `batch_alter_table`)
- Martin Fowler / Pramod Sadalage: Evolutionary Database Design (Expand-Contract Pattern)

## 6. 限制与反例

- 可能误报：已在前置版本停读写并完成备份的正式清理迁移仍会触发 Gatekeeper 强制人工签核。
- 可能漏报：封装在独立外部辅助模块函数中、由 `upgrade()` 间接调用的 `drop_table`/`drop_column`，或写在 `op.execute("DROP TABLE ...")` 中的原生 SQL（后者由 `data.alembic_raw_sql_or_unique_lock` 捕获）。
- Python 动态特性限制：非迁移路径中出现 `op.drop_table`/`op.drop_column` 记为 Unanalyzed（`missing_framework_context`）；切片截断记为 `unsupported_structure_details`。
- 规则不判断：不判断目标表是否仍承载生产流量或已完成冷备份。
- 必须人工复核的上下文：必须确认已完成生产备份、数据归档及 Expand-Contract 滚动发布前置步骤。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避/Gatekeeper 专项）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 Alembic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、Gatekeeper 抬升准确率 |
| 验收标准 | 正例/反例/Unanalyzed/Gatekeeper 全部通过且三方契约一致。 |
| 未解决问题 | 真实开源仓中通过自定义辅助函数间接执行删列的占比待实证观察。 |
