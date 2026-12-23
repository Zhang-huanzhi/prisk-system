# Prisk-System v2.1.0 版本基线与冻结归档

| 项目 | 内容 |
| --- | --- |
| 版本 | `v2.1.0` |
| 正式中文名称 | 后端代码变更风险分析与审查系统（项目代号 `Prisk-System`） |
| 阶段定位 | 系统展示面与自解释体系升级（四模块顶层导航、完整规则知识库、评分模型透明化、工作台降噪、静态覆盖边界收紧、可用性回归与版本统一） |
| 状态 | Frozen / Release Closure |
| 阶段蓝图 | [v2.1 演进蓝图](v2.1-blueprint.md) |
| 归档任务 | Task 047（`v2.0.0` 最后衔接）及 Task 048–055（含收工归档任务本身），归档于 [tasks/](tasks/) |
| 演示截图 | [assets/](assets/)（7 张 `1280×720` PNG，均基于内置 36 条展示样本实测截取） |

本目录冻结归档 Prisk-System `v2.1.0` 的全部展示面升级、契约扩展、覆盖边界收紧、可用性回归与版本发布收工记录。自 `v2.1.0` 起，收工归档任务记录本身与阶段蓝图一并迁入本目录同步冻结；冻结后不回写新行为，后续维护或扩展任务在 `docs/tasks/` 中新建（下一个编号 **`056`**）。

> **样本规模与实证规模区分说明**：本版本演示与截图基于随仓内置的 **36 条精选 DRF 展示样本**（[`backend/data/samples/drf-samples.jsonl.gz`](../../../backend/data/samples/README.md)，`Task 053` 按收紧后的覆盖边界全量重建）；正式实证评估规模为冻结于 [`docs/evaluation/formal-v2.0/`](../../evaluation/formal-v2.0/README.md) 的 **240 条**三仓严格隔离 PR（`v2.0.0` 基线），两者不混用统计。

---

## 一、 版本核心成果

1. **规则卡片全量元数据 API 扩展（Task 048）**：
   - `RuleSpec` / `RuleRegistry` 无损承载 `rule-registry.json` 中的 `rationale`、`definition`（含 `trigger_features` / `non_trigger`）、`basis`、`limitations_detail`、`validation_obligation` 等结构化字段；
   - 向后兼容扩展 `GET /api/v1/rules/catalog` 与 `GET /api/v1/samples` 规则目录，并新增 `GET /api/v1/rules/{rule_id}` 单条详情端点（`/api/v1` 稳定端点由 `12` 扩至 **`13`** 个），同步刷新 OpenAPI 与前端强类型。
2. **品牌统一、四模块顶层导航与系统介绍页（Task 049）**：
   - 统一对外名称为「后端代码变更风险分析与审查系统（`Prisk-System v2.1`）」；
   - 落地全局顶栏四模块架构：**系统介绍 → 规则知识库 → 评分模型与策略 → 代码审查工作台**，切换模块完整保留已加载报告与未应用策略草稿。
3. **独立规则知识库与完整规则卡片查阅（Task 050）**：
   - 支持按关注域、关键词、严重度、生命周期与红线标记 5 维组合筛选全部 36 条活跃规则；
   - 从黄金基准用例导出只读正反例 Diff（`frontend/src/lib/rule-examples.json`），与工作台共用 `RuleDetailContent` 并支持从命中证据往返跳转。
4. **评分模型可视化与单次报告算分透明化（Task 051）**：
   - 落地纯 SVG 指数饱和映射曲线（`k=12`）、单规则去重求和白盒明细、`Gatekeeper` 双情形对照（`#4188` 达阈值命中红线 vs `#2890` 低分红线抬升）、无副作用预设对比与交互试算沙盒。
5. **工作台视觉降噪、精确用词与典型案例导览（Task 052）**：
   - 消除侧边栏/标题栏/概览页重复评分提示，首屏直出结论、理由与「定位首条高危证据」动作；
   - 将基类解析、缓存重跑层级（`Tier 0/1/2`）与配置指纹收纳至默认折叠的「分析技术诊断」，统一术语为「规则评估结果」并补齐 `TermHint` 就地释义与 4 类典型案例速切条（`#4188`、`#2890`、`#3757`、`#5992`）。
6. **静态覆盖边界口径收紧与三态分层呈现（Task 053）**：
   - 收紧非 Python 资源分类、`code.mutable_default_argument` 截断守卫、AST 级 `callee_last_segment()`、标准非 CSRF 装饰器与 `test` 文件早退边界；重建内置 36 条展示样本（`summary.unanalyzed` 总项数 `565 → 175`，**−69.0%**）；
   - 前端将 `Unanalyzed` 精准拆分为「本次未涉及对象」与「静态分析边界」两层，并落地代码审查区独立滚动容器。
7. **跨模块可用性回归、版本统一与展示验收归档（Task 054、055）**：
   - 加固 `SampleDrawer` / `ProjectSwitchModal` 的 `Escape` 退出与折叠/筛选态证据定位（`locateNonce` + 重试与截断行提示），完成 `1280×720`、`390×844`、历史回退与异常降级验收；
   - 前后端清单、锁文件、`APP_VERSION`、`/api/v1/health`（改读 `request.app.version`）、CLI 文案与 OpenAPI 契约统一升至 **`2.1.0`**，并归档 7 张实测演示截图。

---

## 二、 特别说明：Task 047 衔接性质

Task 047（`v2.0.0 文档去历史化、DRF 规则手册生成与版本冻结归档`）属于 `v2.0.0` 的收尾归档任务，按“已冻结目录不回写”原则作为最后一条历史衔接任务随本版本一并迁入 `tasks/`。自 `v2.1.0` 起（从 Task 055 开始），收工归档任务均直接落盘并冻结于对应版本 `tasks/` 目录内，保持全仓任务编号连续完整（`001`–`055`）。

---

## 三、 演示截图索引（36 条内置 DRF 展示样本，`1280×720`）

| 截图 | 对应视图 / 案例 | 验收要点 |
| :--- | :--- | :--- |
| [`assets/01-intro.png`](assets/01-intro.png) | `/?view=intro`（系统介绍） | 正式品牌名、`v2.1` 徽标、真实报告预览（`#4188`）与四步端到端原理 |
| [`assets/02-rule-kb.png`](assets/02-rule-kb.png) | `/?view=kb&rule=data.django_destructive_migration` | 5 维筛选目录、破坏性迁移正反例 Diff、两项复核清单与触发/排除条件 |
| [`assets/03-scoring-model.png`](assets/03-scoring-model.png) | `/?view=scoring`（评分模型与策略） | 饱和映射公式与纯 SVG 曲线（`k=12`）、阈值虚线及试算落点 |
| [`assets/04-workbench-4188-overview.png`](assets/04-workbench-4188-overview.png) | `/?view=workbench&pr=4188` | DefectDojo `#4188`：`71/100` 优先复核 + 红线、白盒算分条、覆盖双层拆解（`14` 未涉及 / `1` 边界） |
| [`assets/05-workbench-4188-code.png`](assets/05-workbench-4188-code.png) | `#4188` 点击「定位首条高危证据」 | 独立代码滚动容器、证据步进器 `34/38`、迁移文件 L52 高亮与行内批注卡 |
| [`assets/06-workbench-2890-gatekeeper.png`](assets/06-workbench-2890-gatekeeper.png) | `/?view=workbench&pr=2890` | InvenTree `#2890`：`34/100` 未达 65 阈值但因红线一票抬升至优先复核 |
| [`assets/07-workbench-5992-overview.png`](assets/07-workbench-5992-overview.png) | `/?view=workbench&pr=5992` | NetBox `#5992`：`0/100` 常规对照、`12 NotFound` + `18` 未涉及 + `6` 静态边界 |

---

## 四、 归档任务索引（Task 047–055）

| 任务 | 标题 | 分支 | 状态 | 目标版本 |
| :---: | :--- | :--- | :---: | :---: |
| 047 | [v2.0.0 文档去历史化、DRF 规则手册生成与版本冻结归档](tasks/047-v20-documentation-and-release-closure.md) | `docs/047-v20-documentation-and-release-closure` | Accepted | v2.0.0 |
| 048 | [后端规则卡片全量元数据接口扩展（含 v2.1 蓝图与归档规范完善）](tasks/048-rule-card-metadata-api.md) | `feat/048-rule-card-metadata-api` | Accepted | v2.1.0 |
| 049 | [品牌统一、顶层导航与系统介绍页](tasks/049-brand-navigation-and-intro.md) | `feat/049-brand-navigation-and-intro` | Accepted | v2.1.0 |
| 050 | [独立规则知识库与完整规则卡片查阅](tasks/050-rule-knowledge-base.md) | `feat/050-rule-knowledge-base` | Accepted | v2.1.0 |
| 051 | [评分模型可视化与单次报告算分透明化](tasks/051-scoring-model-and-breakdown.md) | `feat/051-scoring-model-and-breakdown` | Accepted | v2.1.0 |
| 052 | [工作台视觉降噪、精确用词与典型案例导览](tasks/052-workbench-clarity-and-cases.md) | `feat/052-workbench-clarity-and-cases` | Accepted | v2.1.0 |
| 053 | [静态覆盖边界口径收紧与三态说明精准化](tasks/053-coverage-boundary-refinement.md) | `feat/053-coverage-boundary-refinement` | Accepted | v2.1.0 |
| 054 | [跨模块演示与可用性回归](tasks/054-cross-module-usability-regression.md) | `feat/054-cross-module-usability-regression` | Accepted | v2.1.0 |
| 055 | [v2.1.0 展示验收、版本升级与冻结归档](tasks/055-v21-acceptance-and-archive.md) | `docs/055-v21-acceptance-and-archive` | Accepted | v2.1.0 |

核心基线指标与资产区分说明见 [v2.1.0 基线摘要](00-baseline-summary.md)。
