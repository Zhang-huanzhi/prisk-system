# 变更破坏冲击规则卡片（`breaking_impact`）

本目录保存 **7 条** 活跃变更破坏冲击规则与 **2 条** 延后研究草稿卡片，聚焦 Django 数据库迁移风险、表结构破坏性变更及测试协同缺口。

完整运行时参数、四套预设权重与触发摘要请以自动生成的 [DRF 规则参考手册](../../README.md) 为准。

## 活跃规则（7 条）

- [`data.django_destructive_migration`](data.django_destructive_migration.md) — 破坏性数据库迁移（`DeleteModel` / `RemoveField`，**Gatekeeper**）
- [`data.django_non_null_constraint_tightened`](data.django_non_null_constraint_tightened.md) — 非空约束收紧（新增无默认值非空列或 `null=True` 改为 `False`）
- [`data.django_field_rename_without_db_column`](data.django_field_rename_without_db_column.md) — 模型字段改名且未保留 `db_column`
- [`data.django_irreversible_migration`](data.django_irreversible_migration.md) — 不可逆数据迁移操作（`RunPython`/`RunSQL` 缺失反向回滚参数）
- [`data.django_unique_constraint_added`](data.django_unique_constraint_added.md) — 已有表或已有模型字段新增唯一约束
- [`data.django_cascade_delete_introduced`](data.django_cascade_delete_introduced.md) — 已有外键 `on_delete` 从保护策略降级为 `CASCADE`
- [`workflow.test_collaboration_gap`](workflow.test_collaboration_gap.md) — 生产代码变更缺少配套测试变更

## 延后研究草稿（未进入运行时 · 2 条）

- [`data.django_transaction_boundary_changed`](data.django_transaction_boundary_changed.md) — 事务与并发边界变化（`draft`）
- [`workflow.large_change_scope`](workflow.large_change_scope.md) — 大规模变更范围（`draft`）
