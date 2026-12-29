# 契约与元数据 Schema

| 文件 | 作用 | 同步校验命令 |
| --- | --- | --- |
| [openapi-v1.json](openapi-v1.json) | FastAPI `/api/v1`（13 端点）OpenAPI 3.1.0 接口契约，驱动前端 `frontend/src/types/generated/openapi.ts` 生成 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` & `npm --prefix frontend run check:types` |
| [rule-metadata.schema.json](rule-metadata.schema.json) | 规则元数据 `rule-registry.v2` JSON Schema（定义三轴正交字段 `domain` / `quality_attr` / `breaking_impact` / `pack` / `requires`；`rule_family` 保留为 `deprecated` 兼容字段） | `backend/.venv/Scripts/python.exe -m unittest tests.services.test_rule_registry` |

`backend/data/rules/rule-registry.json` 是运行时 `RuleRegistry` 的单一元数据数据源（与各规则包 `PackManifest.bindings` 严格 1:1 双向校验，并自动生成 [规则参考手册](../rules/README.md)）。规则生命周期字段为 `rules[].lifecycle`（允许值：`draft`、`registered`、`implemented`、`validated`、`deprecated`），`validation_obligation.level` 表示验证义务而非生命周期状态。

目标规格见 [核心蓝图](../blueprint.md)，当前工程实现见 [架构说明](../architecture.md)。
