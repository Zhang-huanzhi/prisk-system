# 规则说明卡片：`data.sqlalchemy_raw_sql_execution`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 061 通过 `PackManifest` 接入 `sqlalchemy` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `data.sqlalchemy_raw_sql_execution` |
| 规则名称 | SQLAlchemy 动态原生 SQL 拼接执行 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `pr_intrinsic` |
| 适用范围 | Python、SQLAlchemy（Rule Pack：`sqlalchemy`；质量属性：`security`；破坏性：`none`） |
| 依赖层级 | `database` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在 SQLAlchemy 的 `text(...)`、`exec_driver_sql(...)` 或裸字符串 `execute()/scalar()/scalars()` 调用中使用 f-string、`+`、`%` 或 `.format()` 动态构造原生 SQL 语句。

### 为什么值得检测

动态拼接外部输入进原生 SQL 会绕过 SQLAlchemy 参数化绑定机制，极易引入 SQL 注入漏洞。

### 现有规则为什么不能覆盖

既有 Django 原生 SQL 规则面向 `cursor.execute()` / `RawSQL`，直接照搬会把 SQLAlchemy 2.0 常规 ORM 查询 `session.execute(select(...))` 及健康检查探活 `text("SELECT 1")` 误报为原生 SQL。

### 研究或工程价值

精准识别 SQLAlchemy 生态中的动态原生 SQL 构造，同时放行标准 ORM `select()` 查询与静态字面量参数化 `text("... :id")`。

## 4. 检测定义

### 比较单位

单次变更的 SQLAlchemy 原生 SQL 调用节点（`text`、`exec_driver_sql` 或裸字符串 `execute/scalar/scalars`）。

### 适用性

适用范围：Python、SQLAlchemy。归属规则包 `sqlalchemy`（依赖层级 `database`），仅在激活 `sqlalchemy` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

原生 SQL 入口闭集：`text(...)`（限文件导入 `sqlalchemy` 或带 `sa.`/`sqlalchemy.`/`sql.` 前缀）、`*.exec_driver_sql(...)`、首参为字符串或字符串拼接形态的 `*.execute(...)`/`*.scalar(...)`/`*.scalars(...)`；动态构造闭集：f-string（`JoinedStr`）、非纯常量 `+` 拼接、`%` 格式化、`.format(...)` 与字符串常量 `.join(...)`。

### 触发条件

新增或修改的闭集原生 SQL 调用首参命中动态构造闭集时触发 Hit。

### 触发特征

- `raw_sql_surface`：`source` 为 命中 `text(...)`、`exec_driver_sql(...)` 或首参为字符串形态的 `execute/scalar/scalars(...)`；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `dynamic_sql_construction`：`source` 为 SQL 参数由 f-string、`+`/`%` 运算或 `.format`/`.join` 动态构造；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

纯静态字符串字面量（如 `text("SELECT 1")` 与参数化 `text("SELECT * FROM users WHERE id = :id")`）、标准 ORM 查询 `session.execute(select(...))` / `session.execute(stmt)`、测试文件及 Alembic 迁移脚本。

### 输入

head Python AST、三点 Diff。

### Finding

`data.sqlalchemy_raw_sql_execution` Finding，包含调用名、动态构造形态、严重度 High 与证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示动态原生 SQL 调用切片。

### 影响类型

`pr_intrinsic_risk`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括静态字面量参数化 SQL 与 ORM 查询）；
- **Unanalyzed**：`text(var)` / `exec_driver_sql(var)` 传入不可静态求值的变量、`*args`/`**kwargs` 解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`data.sqlalchemy_raw_sql_execution.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_sqlalchemy_pack.py`。

## 5. 理论与项目依据

- SQLAlchemy 2.0 Documentation: Using Textual SQL & Bound Parameters (`text()`)
- MITRE CWE-89: Improper Neutralization of Special Elements used in an SQL Command ('SQL Injection')
- OWASP Top 10:2021 A03 Injection

## 6. 限制与反例

- 可能误报：使用内部受信表名常量列表做字符串拼接时仍会触发人工复核线索。
- 可能漏报：跨函数拼接后再通过局部变量传入的 SQL 无法跨过程追踪，单文件仅对 `text(var)` / `exec_driver_sql(var)` 记为 Unanalyzed。
- Python 动态特性限制：传入不可静态判定的变量、函数返回值或 `*args`/`**kwargs` 解包时记为 Unanalyzed（`unsupported_structure_details`）。
- 规则不判断：不追踪拼接变量是否来自外部不可信输入，也不判定是否已经存在可利用注入点。
- 必须人工复核的上下文：需确认 SQL 参数是否全部来自静态白名单或改为 `text("... :param")` 参数绑定与 ORM 表达式。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 061 单元测试与端到端闭集黄金基准（正例/反例/退避），后续经公开 FastAPI+SQLAlchemy 开源仓实证体检。 |
| 数据集 | Task 061 闭集黄金基准测试套件与 SQLAlchemy 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中 `text(sql_var)` 退避比例与静态 DDL 审计需求待实证观察。 |
