# Prisk-System v2.2.0 基线摘要

| 属性 | 内容 |
| --- | --- |
| 基线版本 | `v2.2.0`（前后端清单、锁文件、`APP_VERSION`、`/api/v1/health`、`prisk --version` 与 OpenAPI `info.version` 均已统一为 `2.2.0`） |
| 基线状态 | 三轴正交规则体系、`PackManifest` 插件化骨架、零配置栈探测、FastAPI 现代拼装全栈 4 新规则包、3 仓 240 PR 公开实证（含 120 PR 零介入盲测）、五模块展示面、48 条双栈演示样本与冻结归档 |
| 规则库规模 | `62` 条登记项（`57` 条活跃运行时规则：`52 validated / 5 implemented`；`5` 条 `draft` 延后设计项未进入运行时） |
| 规则包分布（8 包） | 常驻：`python` (12) / `workflow` (1)；Django 栈：`django` (12) / `drf` (11, `requires: ["django"]`)；FastAPI 栈：`fastapi` (7) / `pydantic` (5) / `sqlalchemy` (5) / `alembic` (4) |
| 三轴正交合计（57 活跃） | `domain`：`api` 12 / `auth` 10 / `data` 17 / `config` 4 / `code` 13 / `workflow` 1<br/>`quality_attr`：`security` 23 / `reliability` 17 / `compatibility` 15 / `maintainability` 1 / `process` 1<br/>`breaking_impact`：`breaking` 23 / `contract_change` 1 / `none` 33 |
| Gatekeeper 规则（5 条） | `data.django_destructive_migration`、`auth.drf_permission_policy_downgrade`、`config.drf_global_settings_weakened`（仅全局默认权限降级子条件）、`auth.fastapi_auth_dependency_removed`、`data.alembic_destructive_migration` |
| 评分模型与配置快照 | `exp_saturation_v1`（分母无关指数饱和百分制，饱和锚点 `k=12`；单规则去重累加；Gatekeeper 不改统计分）；配置快照 `config.snapshot.v3`（仅哈希激活规则包内已启用规则，新增未激活包零漂移）+ `v2.1.0` `legacy_v2_digest` 投影兼容 |
| 对外 HTTP 接口 | FastAPI `/api/v1` 共 **`13`** 个端点（统一错误模型与 OpenAPI 3.1.0 强类型同步） |
| 闭集黄金验证 | `eval_cli golden-bench` 全部 **`183 / 183`** 用例通过（`100.0%`，覆盖全部 57 条活跃规则与 8 个规则包；既有 DRF `118 / 118` 零漂移） |
| 自动化校验 | 规则手册、OpenAPI 与实证快照 `--check` 零漂移；后端全量 `334 / 334` 单测通过；前端 Node 单测 `27 / 27` 通过；前端 `check:types` / `lint` / `typecheck` / `build`（Next.js 16.2.12 Turbopack）通过 |

---

## 1. 声明式场景预设与 `config.snapshot.v3` 指纹基线

| 预设 ID | 阈值 (`med/high`) | 参数覆盖 | 全库 8 包（57）<br/>启用数 / `v3` 摘要 | DRF 4 包（36）<br/>启用数 / `v3` 摘要 / `v2.1` 兼容摘要 | FastAPI 6 包（34）<br/>启用数 / `v3` 摘要 |
| :--- | :---: | :--- | :---: | :---: | :---: |
| `balanced`（默认） | `30 / 65` | `max_depth=4`, `min_length=8` | `57` / `3c88e1a572d041ed` | `36` / `a009894310afb40c` / `fbac90834798a647` | `34` / `df6bd1c2ee1483a0` |
| `security_focus` | `25 / 55` | `max_depth=4`, `min_length=6` | `25` / `f91e1d4ac684645d` | `18` / `842bd56ba9108e37` / `1b07a11a578cd126` | `13` / `ef6360f784c6458e` |
| `release_migration` | `30 / 60` | `max_depth=4`, `min_length=8` | `32` / `c0b0ff208b928a7e` | `16` / `22e8de7f400786bb` / `7fa145da8c573a60` | `16` / `009452011a8fe3f1` |
| `daily_review` | `35 / 65` | `max_depth=3`, `min_length=8` | `21` / `5a4d594404a3d2b5` | `20` / `999b5a93e0f71549` / `91adc855f7f30d9e` | `14` / `bc2c3cb395528800` |

> 4 套 DRF 预设的 `legacy_v2_digest` 与 `v2.1.0` / `v2.0.0` 基线逐字完全一致。

---

## 2. 展示样本、双范式正式实证与自有项目试跑（物理区分）

| 资产类别 | 规模与来源 | 路径与冻结状态 | 关键指标 |
| :--- | :--- | :--- | :--- |
| **展示用内置样本包** | **48 条**（36 DRF：`NetBox 12 + DefectDojo 12 + InvenTree 12`；12 FastAPI：`Netflix/dispatch 6 + polarsource/polar 6`，均为 Apache-2.0 等宽松许可） | [`backend/data/samples/drf-samples.jsonl.gz`](../../../backend/data/samples/README.md)（仅用于免克隆交互演示与归档截图） | `48 / 48 ok`；`high 13 / medium 19 / low 16`（`gatekeeper_lift_prs = 12`）；支持跨栈预设自动重投影与 Tier 1 阈值重跑 |
| **DRF 正式实证语料** | **240 条**隔离真实 DRF PR（`80 × 3` 仓，`180` 随机 + `60` 靶向） | [`docs/evaluation/formal-v2.0/`](../../evaluation/formal-v2.0/README.md)（`v2.0.0` 冻结，未回写） | `240 / 240 ok`；`Mean=11.72 / P50=8.0 / P90=34.0 / Max=71`；零配置解析 `415` 个仓内自定义类，`missing_framework_context` 压降 **24.2%** |
| **FastAPI 正式实证语料** | **240 条**隔离真实 FastAPI PR（`dispatch 60 + polar 60 + mealie 120`，`180` 随机 + `60` 靶向；其中 `mealie` 120 PR 永久固化零介入盲测快照） | [`docs/evaluation/formal-v2.2/`](../../evaluation/formal-v2.2/README.md)（`v2.2.0` 冻结） | `240 / 240 ok`；`240 / 240` 6-Pack 识别；`0` `django`/`drf` 误启用；`240 / 240` 四层守恒；`Mean=13.6 / P50=8.0 / P90=39.0 / Max=89`；静态边界仅 **2.9%**；`mealie` 零介入盲测 `120/120` 识别、`Mean=11.82` |
| **自有项目独立试跑** | **30 笔**提交（`Zhang-huanzhi/EiheiZone`，Monorepo `backend/pyproject.toml`） | [`docs/evaluation/formal-v2.2/dogfooding/eiheizone-case-study.md`](../../evaluation/formal-v2.2/dogfooding/eiheizone-case-study.md)（物理隔离，不并入公开统计） | `30 / 30` 深度 1 栈探测与四层守恒、`0` 误启用、`90 / 90` Tier 1 缓存复用、`missing_framework_context = 0` |

---

## 3. 单一数据源与契约守卫

- **版本单一数据源**：`backend/prisk/adapters/api/app.py` 的 `APP_VERSION = "2.2.0"` 统一驱动 FastAPI `version`、OpenAPI `info.version`、`/api/v1/health` 与 `prisk --version`；`pyproject.toml`、`uv.lock`、`package.json` 与 `package-lock.json` 同步对齐至 `2.2.0`。
- **规则与插件单一数据源**：`backend/data/rules/rule-registry.json`（`rule-registry.v2`）+ `PackRegistry` / `RuleRegistry` 同步驱动运行时引擎、`/api/v1/rules/{catalog,{rule_id}}` 及自动生成的 [规则参考手册](../../rules/README.md)（`generate_rules_manual.py --check` 零漂移）。
- **前后端接口与实证快照守卫**：[`docs/schemas/openapi-v1.json`](../../schemas/openapi-v1.json) → `frontend/src/types/generated/openapi.ts`（`export_openapi.py --check` + `npm --prefix frontend run check:types`）；`frontend/scripts/export_evaluation_summary.py --check` 保证前端「实证验证」静态快照与底层报告严格一致。
- **架构与插件边界守卫**：`test_architecture_boundaries.py` 与 `test_pack_plugin_contract.py` 静态与动态校验纯领域隔离、`core → packs` 零反向 import、未声明跨包零 import 及核心引擎/门禁/栈探测器零框架字面量硬编码。

---

## 4. 已知局限与客观边界

1. **5 条极罕见高危规则保持 `implemented`**：`auth.drf_throttle_bypassed`、`code.tls_verification_disabled`、`config.fastapi_cors_wildcard_credentials`、`auth.pydantic_sensitive_field_exposed` 与 `config.pydantic_settings_weakened` 在 480 条公开实证 PR 及主干历史中均保持 0 误报、0 公开命中（均完整通过闭集黄金基准；其中 `config.pydantic_settings_weakened` 在物理隔离的 `EiheiZone` 中已有真实命中，按隔离口径不并入公开晋升）。
2. **`code.deep_control_flow` 聚合口径与历史冻结计数差异**：Task `065` 将 `code.deep_control_flow` 收敛为文件内作用域级单条 Finding（保留 `over_depth_node_count` / `over_depth_lines`）；已冻结的 `formal-v2.0` 与 `formal-v2.2` 保留改造前节点级 Finding 计数，两者的命中 PR 数、三态终态与去重评分完全等价。
3. **单文件静态视野边界**：不执行跨函数污点/数据流追踪、跨文件自定义无语义词元 `Annotated` 鉴权别名解析或动态 `include_router` 拼接求解；超出局部确定性静态边界时诚实记为 `Unanalyzed`，不伪装为安全通过。
4. **实证快照刷新约定**：前端「实证验证」模块消费构建期静态单源快照 `frontend/src/lib/evaluation-summary.json`，未来更新实证报告后需运行 `frontend/scripts/export_evaluation_summary.py` 刷新。
