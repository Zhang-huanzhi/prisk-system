# 变更破坏冲击规则卡片（`breaking_impact`）

本目录保存 **19 条** 活跃变更破坏冲击规则与 **2 条** 延后研究草稿卡片，聚焦 FastAPI / Pydantic 接口与模型契约破坏、Django / SQLAlchemy / Alembic 数据库迁移风险及测试协同缺口。

完整运行时参数、规则包归属、四套预设权重与触发摘要请以自动生成的 [规则参考手册](../../README.md) 为准。

## 接口与模型契约（`api` · 4 条）

- [`api.fastapi_route_contract_changed`](api.fastapi_route_contract_changed.md) — FastAPI 路由路径、方法或参数契约破坏
- [`api.fastapi_router_or_middleware_removed`](api.fastapi_router_or_middleware_removed.md) — FastAPI 路由挂载或中间件移除及前缀变更
- [`api.pydantic_required_field_added`](api.pydantic_required_field_added.md) — Pydantic 模型新增必填字段或收紧为必填
- [`api.pydantic_field_removed_or_type_changed`](api.pydantic_field_removed_or_type_changed.md) — Pydantic 模型删除字段或变更字段类型

## 数据模型与迁移（`data` · 14 条）

- [`data.django_destructive_migration`](data.django_destructive_migration.md) — Django 破坏性数据库迁移（`DeleteModel` / `RemoveField`，**Gatekeeper**）
- [`data.django_non_null_constraint_tightened`](data.django_non_null_constraint_tightened.md) — Django 非空约束收紧（新增无默认值非空列或 `null=True` 改为 `False`）
- [`data.django_field_rename_without_db_column`](data.django_field_rename_without_db_column.md) — Django 模型字段改名且未保留 `db_column`
- [`data.django_irreversible_migration`](data.django_irreversible_migration.md) — Django 不可逆数据迁移操作（`RunPython`/`RunSQL` 缺失反向回滚参数）
- [`data.django_unique_constraint_added`](data.django_unique_constraint_added.md) — Django 已有表或已有模型字段新增唯一约束
- [`data.django_cascade_delete_introduced`](data.django_cascade_delete_introduced.md) — Django 已有外键 `on_delete` 从保护策略降级为 `CASCADE`
- [`data.sqlalchemy_non_null_tightened`](data.sqlalchemy_non_null_tightened.md) — SQLAlchemy ORM 非空列约束收紧且无 `server_default`
- [`data.sqlalchemy_cascade_delete_introduced`](data.sqlalchemy_cascade_delete_introduced.md) — SQLAlchemy 既有模型外键引入或降级为 `CASCADE` 级联删除
- [`data.sqlalchemy_unique_constraint_added`](data.sqlalchemy_unique_constraint_added.md) — SQLAlchemy 既有模型新增唯一约束或唯一索引
- [`data.sqlalchemy_column_removed_or_renamed`](data.sqlalchemy_column_removed_or_renamed.md) — SQLAlchemy 模型列删除或改名未保留原列名
- [`data.alembic_destructive_migration`](data.alembic_destructive_migration.md) — Alembic 破坏性数据库迁移（`op.drop_table` / `op.drop_column`，**Gatekeeper**）
- [`data.alembic_irreversible_migration`](data.alembic_irreversible_migration.md) — Alembic 不可逆迁移（空或未实现的 `downgrade()`）
- [`data.alembic_non_null_constraint_tightened`](data.alembic_non_null_constraint_tightened.md) — Alembic 迁移非空约束收紧且无 `server_default`
- [`data.alembic_raw_sql_or_unique_lock`](data.alembic_raw_sql_or_unique_lock.md) — Alembic 迁移原生 SQL 或已有表唯一约束锁表风险

## 过程协同（`workflow` · 1 条）

- [`workflow.test_collaboration_gap`](workflow.test_collaboration_gap.md) — 生产代码变更缺少配套测试变更

## 延后研究草稿（未进入运行时 · 2 条）

- [`data.django_transaction_boundary_changed`](data.django_transaction_boundary_changed.md) — 事务与并发边界变化（`draft`）
- [`workflow.large_change_scope`](workflow.large_change_scope.md) — 大规模变更范围（`draft`）
