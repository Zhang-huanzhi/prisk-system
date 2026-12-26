# 规则说明卡片：`data.alembic_irreversible_migration`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `alembic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.alembic_irreversible_migration` |
| 规则名称 | Alembic 不可逆迁移（空或未实现的 downgrade） |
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
| 严重度 | `Medium` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

Alembic 迁移脚本的 `downgrade()` 函数体为空、仅含 `pass` / `...` / `return None` / `raise NotImplementedError`，或定义了非空 `upgrade()` 却完全缺失 `downgrade()`。

### 为什么值得检测

缺少有效 `downgrade()` 逻辑会导致发布异常时无法通过 `alembic downgrade` 执行标准回滚，拉长故障恢复时间。

### 现有规则为什么不能覆盖

既有 Django 不可逆迁移规则仅检查 `RunPython(reverse_code)` 与 `RunSQL(reverse_sql)`，不检查 Alembic 顶层 `downgrade()` 函数体。

### 研究或工程价值

检测 Alembic 不可逆降级实现，并自动豁免 `upgrade()`/`downgrade()` 均为空 `pass` 的 merge revision。

## 4. 检测定义

### 比较单位

单个 Alembic 迁移文件中的顶层 `downgrade()`（及配套 `upgrade()`）函数节点。

### 适用性

适用范围：Python、Alembic。归属规则包 `alembic`（依赖层级 `database`），仅在激活 `alembic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

迁移路径闭集：`alembic/versions/*.py` 与 `migrations/versions/*.py`；不可逆函数体闭集：忽略文档字符串后为空、仅含 `pass`/`...`/`return None`、仅含单条 `raise NotImplementedError(...)`，或模块缺失 `downgrade()`。

### 触发条件

Alembic 迁移文件变更了 `downgrade()` 且其函数体命中不可逆闭集（且 `upgrade()` 非空），或变更了非空 `upgrade()` 而模块缺失 `downgrade()` 时触发 Hit。

### 触发特征

- `alembic_migration_path`：`source` 为 文件路径匹配 `alembic/versions/` 或 `migrations/versions/` 迁移脚本；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `downgrade_noop_or_missing`：`source` 为 `downgrade()` 为空/`pass`/`NotImplementedError` 或缺失（排除 merge revision）；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

`downgrade()` 包含具体回滚语句、`upgrade()` 与 `downgrade()` 均为空 `pass` 的 merge revision、或测试文件。

### 输入

head Python AST、三点 Diff。

### Finding

`data.alembic_irreversible_migration` Finding，包含 `downgrade` 函数体形态、严重度 Medium 与证据切片。

### 证据位置

file path、function node、changed lines。

### 上下文切片

展示 `downgrade()` 或 `upgrade()` 函数切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且 `downgrade()` 含可执行回滚语句或属于空 merge revision；
- **Unanalyzed**：非迁移路径导入 `alembic` 并定义 `downgrade()` 记 `missing_framework_context`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.alembic_irreversible_migration.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_alembic_pack.py`。

## 5. 理论与项目依据

- Alembic Documentation: Tutorial — Running Our First Migration & Downgrading
- Alembic Documentation: Working with Branches (Merge Revisions)

## 6. 限制与反例

- 可能误报：某些数据清洗/不可逆脱敏迁移故意禁止自动降级，仍会产出复核提示以确认应急预案。
- 可能漏报：`downgrade()` 内写了日志打印或占位注释之外的无效语句（如仅 `print("todo")`）但未真正逆向 Schema 不会被静态识别。
- Python 动态特性限制：非迁移路径导入 `alembic` 并定义 `downgrade()` 时记为 Unanalyzed（`missing_framework_context`）。
- 规则不判断：不验证 `downgrade()` 逻辑是否与 `upgrade()` 语义完全对称可执行。
- 必须人工复核的上下文：需确认发布失败时是否具备标准回滚脚本或独立备份恢复预案。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 Alembic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实 FastAPI 仓库中仅写日志或空实现 `downgrade` 的习惯分布待实证观察。 |
