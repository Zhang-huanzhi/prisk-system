# Prisk-System v2.0.0 基线摘要

| 属性 | 内容 |
| --- | --- |
| 基线版本 | v2.0.0 |
| 基线状态 | DRF 零配置静态变更审查全栈重构、36 规则扩展、240 条多仓实证闭环与文档发布收工 |
| 规则库规模 | 41 条登记项（36 条活跃运行时规则：`34 validated / 2 implemented`；5 条 `draft` 延后设计项未进入运行时） |
| 关注域分布 | `api` (6) / `auth` (7) / `data` (8) / `config` (2) / `code` (12) / `workflow` (1) |
| Gatekeeper 规则 | `data.django_destructive_migration`、`auth.drf_permission_policy_downgrade`、`config.drf_global_settings_weakened`（仅全局默认权限降级子条件） |
| 场景预设 | 4 套 DRF 预设：`balanced`（36 规则，`30/65`，`fbac90834798a647`）、`security_focus`（18 规则，`25/55`，`1b07a11a578cd126`）、`release_migration`（16 规则，`30/60`，`7fa145da8c573a60`）、`daily_review`（20 规则，`35/65`，`91adc855f7f30d9e`） |
| 评分模型 | `exp_saturation_v1`（分母无关指数饱和百分制，饱和锚点 `k=12`） |
| 闭集黄金验证 | `eval_cli golden-bench` 全部 `118 / 118` 用例通过（100.0%，覆盖全部 36 条活跃规则） |
| 多仓实证语料 | 240 条严格隔离真实 DRF PR（`netbox 80 + DefectDojo 80 + InvenTree 80`；与历史 136 条排除集及 v1.4 152 条正式集 0 重叠；`240 / 240 ok`） |
| 内置体验样本 | `backend/data/samples/drf-samples.jsonl.gz`（36 条多仓精选 DRF PR：`12 NetBox + 12 DefectDojo + 12 InvenTree`） |
| 自动化校验 | 后端 `260 / 260` 单元与契约测试通过；OpenAPI 契约与 DRF 规则手册漂移校验通过；前端 `check:types` / `lint` / `typecheck` / `build` 通过 |

---

## 1. 多仓实证关键指标（240 条隔离 DRF PR）

完整实验协议、切片审阅与量化表格见 [`docs/evaluation/formal-v2.0/runs/v2.0-multi-repo/v2-empirical-report.md`](../../evaluation/formal-v2.0/runs/v2.0-multi-repo/v2-empirical-report.md)。

- **零配置跨文件基类解析（A/B 消融对照：`max_depth=0` vs 默认 `max_depth=6`）**：
  - 零业务硬编码自动追踪 **415 个** 仓内自定义类（NetBox `253`、InvenTree `121`、DefectDojo `41`）；
  - 全集 `unlisted` 未解析类由 `1174 → 706`（**−39.9%**；DefectDojo **−65.6%**、NetBox **−41.3%**、InvenTree **−29.6%**）；
  - 全集 `missing_framework_context` 规则×PR 由 `624 → 473`（**−24.2%**；DefectDojo **−35.9%**、InvenTree **−28.1%**、NetBox **−15.7%**），其中 `46` 条由 `Unanalyzed` 转为确定 `NotFound`。
- **误报治理与规则生命周期**：
  - `code.global_mutable_state` 经声明式类属性、自定义迁移目录（`*_migrations/`）、路由列表与常量表白名单收敛后，在 240 条 PR 上随机命中率降至 `3.3%`（11 PR / 14 条，降噪 `90.3%`）并晋升 `validated`；
  - 240 PR 隔离池内触发的 4 条新增规则全量切片审阅 0 机械误报；独立于 240 PR 池的三仓主干历史存在性探测为 6 / 8 条稀缺新增规则提供 19 笔真实历史提交切片实证（同步收敛测试路径 `authentication_classes=()` 与 DRF 原生固有只读字段两类边界），全库最终达成 **`34 validated / 2 implemented`**。
- **评分分布与四套预设区分度**：
  - `balanced`（`config_digest=fbac90834798a647`）在 240 条 PR 上零分占比 `40.4%`、`Mean=11.72`、`P50=8.0`、`P90=34.0`、`Max=71`、`Skewness=+1.694`，分流 `Low 209 / Med 22 / High 9`（Gatekeeper 触发 9 条真实破坏性迁移，独立净抬升 `8 / 9` 条）；
  - 4 套预设全部 6 对两两比较风险分级差异率 `5.0%–12.9%`，平均绝对分差 `4.51–14.65` 分，`security_focus` 与 `daily_review` 零迁移 Gatekeeper 幽灵抬升。

---

## 2. 单一数据源与契约守卫

- **规则单一数据源**：`backend/data/rules/rule-registry.json` + `backend/prisk/domain/rules/registry.py`（`RuleRegistry`）执行 1:1 双向校验，同时生成 [DRF 规则参考手册](../../rules/README.md)（由 `backend/scripts/generate_rules_manual.py --check` 与单元测试守卫零漂移）。
- **前后端契约单一数据源**：FastAPI `/api/v1` Pydantic v2 Schema 导出为 [`docs/schemas/openapi-v1.json`](../../schemas/openapi-v1.json) 并生成 `frontend/src/types/generated/openapi.ts`（由 `export_openapi.py --check`、`test_openapi_contract.py` 与 `npm --prefix frontend run check:types` 守卫零漂移）。
- **架构分层守卫**：`test_architecture_boundaries.py` 静态校验 `domain/` 对外层零 import、在线层对 `evaluation/` 零 import、通用 `framework_bases.py` 零私有仓库硬编码，以及前后端零旧 `stage0x` / 废弃符号残留。

---

## 3. 已知局限与客观边界

1. **极罕见规则零出现边界（2 条 `implemented`）**：`auth.drf_throttle_bypassed` 与 `code.tls_verification_disabled` 在三仓 240 条 PR 及主干生产历史中均自然零出现，诚实保持 `implemented`，由 240 PR 零误报与 `118 / 118` 闭集黄金基准保障检测行为忠实度。
2. **第三方依赖包外部基类边界**：未纳入仓库源码树的第三方安装包基类（如 `django-filters`、`django-tables2`、`mptt`、`polymorphic`）按静态诚实性保持 `unlisted` → `Unanalyzed`，需要时可通过项目可选 `.prisk.toml` 的 `[framework.base_mappings]` 显式声明。
3. **局部确定性静态分析定位**：系统仅分析本地已提交的 Git 三点 Diff，不执行跨函数运行时数据流/污点追踪，不替代人工代码评审或动态测试；评分与分级代表启发式人工复核优先级，不代表线上缺陷概率。
