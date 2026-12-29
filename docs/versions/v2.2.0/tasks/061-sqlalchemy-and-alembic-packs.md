---
task_id: "061"
target_version: "v2.2.0"
title: "新增 sqlalchemy 与 alembic 规则包及数据迁移层支持"
status: "Accepted"
branch: "feat/061-sqlalchemy-and-alembic-packs"
date: "2026-12-26"
---

# 061：新增 SQLAlchemy 与 Alembic 规则包及数据迁移层支持（SQLAlchemy & Alembic Rule Packs）

> - **变更规模**：新增 `sqlalchemy`（5 条）与 `alembic`（4 条，含 1 个 Gatekeeper）共 9 条规则（活跃规则 48 → 57，Gatekeeper 4 → 5）
> - **改动边界**：核心引擎与评分模块 6 个文件 0 行改动；冻结归档目录与前端 UI 0 改动
> - **验证结果**：后端单测 316 / 316 通过；闭集黄金基准 183 / 183 通过；DRF 基线指纹与结果完全一致

## 1. 目标与边界（Goals & Scope）

Batch 2 已补齐 FastAPI Web 层与 Pydantic 模型/配置层，但现代 FastAPI 拼装栈在 ORM 数据访问与数据库迁移层面仍缺乏规则覆盖。本任务按 `PackManifest` 插件接口落地 `sqlalchemy` 与 `alembic` 两个规则包，补全 FastAPI 全栈 6 大关注域与破坏性迁移门禁，并在不改动核心引擎的前提下验证跨包扩展能力。

### 做什么（In Scope）

- **补充共享 AST 与基类解析能力**：
  - 在 `python_parser.py` 新增语言级通用字段：`class.member_names`、`module.function_names` 与 `function.body_kind`（零框架字面量），避免超长模型类或大 `downgrade()` 切片截断导致误判。
  - 在 `framework_bases.py` 与 `base_resolver.py` 登记 `DeclarativeBase` / `DeclarativeBaseNoMeta` 并支持 `Base = declarative_base()` / `generate_base()` / `@as_declarative()` 跨文件继承解析。
  - 在 `path_classifier.py` 将 `alembic` 加入非生产排除段，与 Django `migrations/` 协同语义保持一致。
- **新增两个规则包并注册**：在 `PACK_MANIFESTS` 落地 `sqlalchemy`（5 条规则）与 `alembic`（4 条规则 + `AlembicDestructiveMigrationHook`）。
- **同步元数据与文档**：在 `rule-registry.json` 登记 9 条新规则（状态为 implemented），补齐 9 张规则卡片并重新生成 `docs/rules/README.md`。
- **扩充测试与基准**：闭集黄金基准由 48 规则 / 155 用例扩充至 57 规则 / 183 用例（含 `alembic_destructive_migration` Gatekeeper 专项），并补齐双包独立单元测试。

### 不做什么（Out of Scope）

- **核心文件零改动**：不修改 `core/{engine,registry,pack_registry,stack_detector}.py` 与 `scoring/{config,gatekeeper}.py`。
- **非本期范围**：不修改前端界面、不改动 OpenAPI 接口契约，不接入 SQLModel / Tortoise ORM / Flask 等其他生态包。
- **不做跨函数数据流追踪**：不做跨函数 SQL 字符串拼接追踪、不涵盖 ORM 层 `relationship(cascade=...)` 级联策略、不评估生产库表体量与真实锁表时长；超出静态边界时按三态原则记为 Unanalyzed。
- **不动历史基线**：不重命名既有规则 ID，不改动既有 155 条黄金用例及 `docs/versions/`、`docs/evaluation/`、`backend/data/samples/`。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

**SQLAlchemy 模型与列解析**采用混合零配置策略：通过 `BaseResolutionEngine` 自动追踪 2.0 `DeclarativeBase` 与 1.4 `declarative_base()` / `@as_declarative()` 跨文件基类，同时直接认可声明了 `__tablename__` 的具体表模型；统一解析 `Mapped[T] = mapped_column(...)`、裸 `Mapped[T]` 与经典 `Column(...)` 写法，遵循 SQLAlchemy 2.0 隐式非空与 1.4 默认可空语义，并在超过 2000 字符的大模型类上回退至变更 `field` 节点增量比对。

**SQLAlchemy 原生 SQL 检测**严格区分 ORM 查询与动态 SQL 拼接：`session.execute(select(...))` 等标准 2.0 ORM 调用以及静态字面量 `text("SELECT 1")` / 参数化 `text("SELECT ... :id")` 均记为 NotFound，仅在 `text(...)`、`exec_driver_sql(...)` 或裸字符串 `execute/scalar/scalars(...)` 中出现 f-string / `+` / `%` / `.format` / `.join` 动态构造时报 Hit；传入不可静态判定的变量表达式则诚实退避为 Unanalyzed。

**Alembic 迁移作用域与降噪机制**同时识别 `alembic/versions/` 与 `migrations/versions/` 路径，并将破坏性操作、非空收紧与原生 SQL/唯一锁规则严格限定在 `upgrade()` 作用域（兼容 `with op.batch_alter_table(...) as batch_op:`），防止正常迁移 `downgrade()` 中的删表/删列误触发 Gatekeeper；自动识别同一 `upgrade()` 中 `op.create_table(...)` 新建的表以豁免新表建唯一索引与新增非空列误报，并豁免 `upgrade()` 与 `downgrade()` 均为空 `pass` 的 Alembic merge revision。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 插件边界 | 6 个核心引擎与评分文件 0 行改动；9 条新规则按三轴元数据自动归入 4 套预设（`balanced` 9 / `security_focus` 1 / `release_migration` 9 / `daily_review` 0） |
| 历史兼容 | `V2_1_BASELINE_PACKS` 下 4 套 DRF 预设的 v3 摘要与 `legacy_v2_digest` 指纹均与 v2.1.0 逐字一致 |
| 栈隔离 | 纯 FastAPI + Pydantic + SQLAlchemy + Alembic 项目运行时启用 34 条规则，Django 与 DRF 规则零进入 `rule_outcomes` |
| 资产一致 | `rule-registry.json`（57 活跃 + 5 draft）、57 张活跃卡片、`docs/rules/README.md` 与 `DEFAULT_RULE_REGISTRY` 严格 1:1 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| `data.sqlalchemy_raw_sql_execution` **仅对动态 SQL 拼接报 Hit**，静态字面量参数化 `text(...)` 记 NotFound | 仅豁免 `SELECT 1` 探活，其余静态 `text(...)` 全量报 Hit | 查准 vs 查全权衡：SQLAlchemy `text("... :param")` 属官方推荐的参数化原生写法，放行静态字面量可避免真实仓误报偏高；代价是静态硬编码危险 DDL（如非迁移文件中的 `text("DROP TABLE ...")`）不会由本规则提示 |
| 扩展 `framework_bases.py` 与 `base_resolver.py` **支持 `DeclarativeBase` 及 `declarative_base()` 工厂解析** | 零改动 `domain/ast/`，仅在包内凭 `__tablename__` 识别 | 跨文件覆盖 vs AST 层纯洁度权衡：与 Task 060 保持一致，直接打通 1.4/2.0 自定义 `Base` 与抽象混入类跨文件追踪；代价是 `base_resolver.py` 新增了对声明式工厂调用的通用映射逻辑 |
| `data.sqlalchemy_cascade_delete_introduced` **仅覆盖已有模型上的 DB 级 `ForeignKey(ondelete="CASCADE")`** | 同时覆盖新建表外键或 ORM 层 `relationship(cascade=...)` | 噪音控制 vs 覆盖广度权衡：新建子表与 `delete-orphan` 聚合关系在正常建模中极常见，收窄至既有模型 DB 外键可保证高信号密度；代价是纯 ORM 级联删除变更不会由本规则提示 |
| `data.alembic_non_null_constraint_tightened` **同步覆盖 `alter_column` 与 `add_column`**，并将 `alembic` 加入 `path_classifier.py` 非生产排除段 | 仅按蓝图字面覆盖 `alter_column` 且不改路径分类 | 对称体验 vs 最小改动面权衡：与 Django `AddField`/`AlterField` 及 `migrations/` 排除语义完全对称，纯 Alembic 迁移 PR 不会误触发 `workflow.test_collaboration_gap` |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| AST 与基类解析 | [python_parser.py](../../backend/prisk/domain/ast/python_parser.py)、[framework_bases.py](../../backend/prisk/domain/ast/framework_bases.py)、[base_resolver.py](../../backend/prisk/domain/ast/base_resolver.py) | 通用 `member_names`/`function_names`/`body_kind` 摘要与 SQLAlchemy 1.4/2.0 基类跨文件追踪 |
| 路径协同 | [path_classifier.py](../../backend/prisk/domain/diff/path_classifier.py) | 将 `alembic` 纳入非生产迁移排除段 |
| SQLAlchemy 规则包 | [sqlalchemy/manifest.py](../../backend/prisk/domain/rules/packs/sqlalchemy/manifest.py) | 5 条数据访问与 ORM 约束/列变更规则 |
| Alembic 规则包 | [alembic/manifest.py](../../backend/prisk/domain/rules/packs/alembic/manifest.py) | 4 条迁移规则及 `AlembicDestructiveMigrationHook` |
| 注册与元数据 | [packs/\_\_init\_\_.py](../../backend/prisk/domain/rules/packs/__init__.py)、[rule-registry.json](../../backend/data/rules/rule-registry.json)、[docs/rules/README.md](../rules/README.md) | 8 包注册、62 条登记项（57 活跃 + 5 draft）与规则手册 |
| 黄金基准与测试 | [golden_benchmark.py](../../backend/prisk/evaluation/golden_benchmark.py)、[test_sqlalchemy_pack.py](../../backend/tests/domain/rules/test_sqlalchemy_pack.py)、[test_alembic_pack.py](../../backend/tests/domain/rules/test_alembic_pack.py) | 扩至 57 规则 / 183 用例，补齐双包独立单元测试 |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_pack_plugin_contract.py](../../backend/tests/domain/test_pack_plugin_contract.py)、[test_config_and_export.py](../../backend/tests/domain/scoring/test_config_and_export.py) | 更新全量规则包（6 → 8）、活跃规则（48 → 57）与 FastAPI 全栈 34 规则断言，保持 DRF 36 规则与双轨指纹断言不变 |
| [test_rule_registry.py](../../backend/tests/services/test_rule_registry.py)、[test_engine_outcomes.py](../../backend/tests/domain/rules/test_engine_outcomes.py) | 全量登记项更新为 62（57 活跃 + 5 draft），Gatekeeper 增至 5 |
| [test_fastapi_routes.py](../../backend/tests/api/test_fastapi_routes.py)、[test_sample_service.py](../../backend/tests/services/test_sample_service.py)、[test_golden_benchmark.py](../../backend/tests/evaluation/test_golden_benchmark.py) | 规则目录计数与黄金基准更新为 57 规则 / 183 用例，新增 `gatekeeper.alembic_destructive_migration` 断言 |
| [test_developer_cli.py](../../backend/tests/cli/test_developer_cli.py)、[test_analysis_service.py](../../backend/tests/services/test_analysis_service.py) | 仅激活通用 13 条规则时，按栈排除规则数由 35 更新为 44 |
| [test_base_resolver.py](../../backend/tests/domain/test_base_resolver.py)、[test_workflow_rule.py](../../backend/tests/domain/rules/test_workflow_rule.py) | 补充 SQLAlchemy 1.4/2.0 跨文件基类解析与 `alembic/versions/` 非生产路径断言 |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| 核心引擎零改动 | `git diff --stat` 检查 `core` 与 `scoring` 6 个核心文件 | 通过（0 行改动） |
| 冻结与非本期目录 | `git diff --stat` 检查 `docs/versions`、`docs/evaluation`、`backend/data/samples`、`frontend` | 通过（0 行改动） |
| 规则手册与 OpenAPI | `generate_rules_manual.py --check`、`export_openapi.py --check` | 通过（内容一致） |
| DRF 预设指纹 | 核验 4 套预设在 `V2_1_BASELINE_PACKS` 下的 v3 与 `legacy_v2_digest` | 通过（与 v2.1.0 逐字一致） |
| 闭集黄金基准 | `prisk.cli.eval_cli golden-bench` | 通过（57 规则，183 / 183，通过率 100%） |
| 后端全量单测 | `unittest discover -s backend/tests -t backend` | 通过（316 / 316 OK） |
| 空白与格式 | `git diff --check` | 通过（0 错误） |

### 新增规则清单（New Rules）

| 规则 ID | 规则包 / 域 | 语义标签 | 状态 / 权重 | 备注 |
| :--- | :---: | :---: | :---: | :--- |
| `data.sqlalchemy_raw_sql_execution` | sqlalchemy / data | security · none | implemented · 4 | 仅动态拼接报 Hit，放行静态字面量与 ORM `select()` |
| `data.sqlalchemy_non_null_tightened` | sqlalchemy / data | compatibility · breaking | implemented · 4 | 兼容 2.0 `Mapped[T]` 隐式非空与 1.4 `Column`，要求 `server_default` |
| `data.sqlalchemy_cascade_delete_introduced` | sqlalchemy / data | reliability · breaking | implemented · 4 | 聚焦既有模型 DB 级 `ForeignKey(ondelete="CASCADE")` |
| `data.sqlalchemy_unique_constraint_added` | sqlalchemy / data | compatibility · breaking | implemented · 4 | 覆盖列 `unique=True` 与 `__table_args__` 唯一约束/索引 |
| `data.sqlalchemy_column_removed_or_renamed` | sqlalchemy / data | compatibility · breaking | implemented · 4 | 放行保留显式原列名的属性重构，覆盖纯删除行场景 |
| `data.alembic_destructive_migration` | alembic / data | reliability · breaking | implemented · 5 | Gatekeeper；仅限 `upgrade()`，兼容 `batch_alter_table`，忽略 `downgrade()` |
| `data.alembic_irreversible_migration` | alembic / data | reliability · breaking | implemented · 3 | 识别空/`pass`/`NotImplementedError`/缺失 `downgrade()`，豁免空 merge revision |
| `data.alembic_non_null_constraint_tightened` | alembic / data | compatibility · breaking | implemented · 4 | 覆盖 `upgrade()` 内 `alter_column` 与 `add_column`，豁免 `existing_nullable=False` 与新建表 |
| `data.alembic_raw_sql_or_unique_lock` | alembic / data | reliability · breaking | implemented · 4 | 覆盖 `op.execute`、`create_unique_constraint`、`create_index(unique=True)`，豁免本次 `create_table` 新建表 |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

后续衔接聚焦两件事：**前端展示与筛选透明化**需在规则知识库补齐按规则包（`pack`）、质量属性（`quality_attr`）与破坏性标签（`breaking_impact`）的正交筛选，并在工作台展示 `active_packs`、`excluded_by_stack` 与 `detected_unsupported_deps`；本次新增的 9 条规则与 Batch 2 的 12 条规则目前均为 implemented，待**公开 FastAPI 开源仓独立实证与真实项目试跑**完成后再结合命中切片审查决定是否晋升 validated。

当前静态边界集中在单文件视野与动态写法两类情况：系统**不做跨函数 SQL 拼接数据流追踪**、不覆盖 ORM 层 `relationship(cascade=...)` 级联策略、也不追踪 `upgrade()` 间接调用外部辅助模块里的 Alembic 操作；对于未解析第三方 ORM 基类（无 `__tablename__`）、动态参数变量、`*args`/`**kwargs` 解包及截断切片，均按三态原则退避为 Unanalyzed。
