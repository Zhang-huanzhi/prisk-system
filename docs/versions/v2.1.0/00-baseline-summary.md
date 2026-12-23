# Prisk-System v2.1.0 基线摘要

| 属性 | 内容 |
| --- | --- |
| 基线版本 | `v2.1.0`（前后端清单、`APP_VERSION`、`/api/v1/health`、`prisk --version` 与 OpenAPI `info.version` 均已统一为 `2.1.0`） |
| 基线状态 | 四模块展示面升级、规则卡片全量元数据 API、覆盖边界口径收紧、可用性回归、演示截图验收与文档发布收工 |
| 规则库规模 | `41` 条登记项（`36` 条活跃运行时规则：`34 validated / 2 implemented`；`5` 条 `draft` 延后设计项未进入运行时） |
| 关注域分布 | `api` (6) / `auth` (7) / `data` (8) / `config` (2) / `code` (12) / `workflow` (1) |
| Gatekeeper 规则 | `data.django_destructive_migration`、`auth.drf_permission_policy_downgrade`、`config.drf_global_settings_weakened`（仅全局默认权限降级子条件） |
| 场景预设 | 4 套 DRF 预设（与 `v2.0.0` 零漂移）：`balanced`（36 规则，`30/65`，`fbac90834798a647`）、`security_focus`（18 规则，`25/55`，`1b07a11a578cd126`）、`release_migration`（16 规则，`30/60`，`7fa145da8c573a60`）、`daily_review`（20 规则，`35/65`，`91adc855f7f30d9e`） |
| 评分模型 | `exp_saturation_v1`（分母无关指数饱和百分制，饱和锚点 `k=12`；单规则去重累加；红线不改统计分） |
| 对外 HTTP 接口 | FastAPI `/api/v1` 共 **`13`** 个端点（较 `v2.0.0` 新增 `GET /api/v1/rules/{rule_id}`） |
| 闭集黄金验证 | `eval_cli golden-bench` 全部 **`118 / 118`** 用例通过（`100.0%`，覆盖全部 36 条活跃规则：`code_smell 40/40`、`backend_contract 54/54`、`breaking_impact 24/24`） |
| 自动化校验 | 规则手册零漂移通过；OpenAPI 契约与前端类型零漂移通过；后端 `268 / 268` 单测通过；前端 Node 单测 `17 / 17` 通过；前端 `lint` / `typecheck` / `build`（Next.js 16.2.12 Turbopack）通过 |

---

## 1. 展示用内置样本 vs. 正式实证评估（物理区分）

| 资产类别 | 规模与来源 | 定位与版本状态 | 关键指标 |
| :--- | :--- | :--- | :--- |
| **展示用内置样本包** | **36 条**（`12 NetBox + 12 DefectDojo + 12 InvenTree`），路径 [`backend/data/samples/drf-samples.jsonl.gz`](../../../backend/data/samples/README.md) | 仅用于免克隆交互演示、答辩讲解与归档截图（`Task 053` 按新边界口径全量重建） | `36 / 36 ok`；`high 9 / medium 13 / low 14`（`gatekeeper_lift_prs = 9`）；`summary.unanalyzed` `565 → 175`（**−69.0%**） |
| **正式实证评估语料** | **240 条**严格隔离真实 DRF PR（`80 × 3` 仓），路径 [`docs/evaluation/formal-v2.0/`](../../evaluation/formal-v2.0/README.md) | 论文与系统验证的冻结实证基线（`v2.0.0` 冻结，不随展示改动回写） | `240 / 240 ok`；零配置追踪 `415` 个仓内自定义类，`unlisted` 压降 **39.9%**、`missing_framework_context` 压降 **24.2%** |

### Task 053 展示样本覆盖边界收敛明细（36 条展示 PR）

完整实施记录见 [`tasks/053-coverage-boundary-refinement.md`](tasks/053-coverage-boundary-refinement.md)：
- 全量 `summary.unanalyzed`：`565 → 175`（**−69.0%**）；
- `path_classification_unavailable`：`186 → 0`（**−100.0%**）；
- `unsupported_structure_details`：`142 → 15`（**−89.4%**）；
- `missing_framework_context`：`237 → 160`（**−32.5%**）；
- 典型案例：`#4188` `59 → 3`、`#5992` `13 → 5`、`#3757` `16 → 4`、`#2890` `7 → 3`。

---

## 2. 单一数据源与契约守卫

- **版本单一数据源**：`backend/prisk/adapters/api/app.py` 的 `APP_VERSION = "2.1.0"` 统一驱动 FastAPI `version`、OpenAPI `info.version`、`/api/v1/health`（`request.app.version`）与 `prisk --version`；`backend/pyproject.toml`、`backend/uv.lock`、`frontend/package.json` 与 `frontend/package-lock.json` 同步对齐至 `2.1.0`。
- **规则单一数据源**：`backend/data/rules/rule-registry.json` + `RuleRegistry` 同步驱动运行时引擎、`/api/v1/rules/{catalog,{rule_id}}` 及自动生成的 [DRF 规则参考手册](../../rules/README.md)（`generate_rules_manual.py --check` 零漂移）。
- **前后端契约单一数据源**：[`docs/schemas/openapi-v1.json`](../../schemas/openapi-v1.json) → `frontend/src/types/generated/openapi.ts`（`export_openapi.py --check` 与 `npm --prefix frontend run check:types` 零漂移）。
- **架构分层守卫**：`test_architecture_boundaries.py` 静态校验纯领域隔离、零业务仓库私有基类硬编码与零历史遗留符号。

---

## 3. 已知局限与客观边界

1. **极罕见规则零出现边界（2 条 `implemented`）**：`auth.drf_throttle_bypassed` 与 `code.tls_verification_disabled` 在 240 条实证 PR 及主干历史中零出现，保持 `implemented`（均已覆盖闭集黄金基准）。
2. **第三方包基类与超预算表单基类边界**：未纳入仓库源码树的第三方安装包基类或超出文件预算的多层混入基类（如 NetBox `#5992` 中 5 个 `forms.py`）诚实保持 `Unanalyzed (missing_framework_context)`，可按需通过 `.prisk.toml` 配置映射收敛。
3. **局部确定性静态分析定位**：仅分析本地已提交 Git 三点 Diff，不执行跨函数污点/数据流追踪或运行时动态测试；评分与分级代表启发式人工复核优先级，不代表缺陷概率。
4. **浏览器回归脚本化**：当前跨模块与可用性验收通过本地全栈服务端到端核验完成（见 [`tasks/054-cross-module-usability-regression.md`](tasks/054-cross-module-usability-regression.md) 与 [`assets/`](assets/)），尚未将 Playwright 自动化回归脚本纳入 CI。
