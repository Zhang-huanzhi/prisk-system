# Prisk v1.4 有效性验证方案（四步务实闭环）

> [!IMPORTANT]
> **当前有效口径（[ADR-0002](../../adr/0002-v14-pragmatic-validation-plan.md)）**：本方案替代前期过于学术化的 [ADR-0001](../../adr/0001-v14-validation-strategy.md)。所有实验围绕 `v1.3.0` 最新动态变更审查引擎（`analyze_branches` → `stage08.branch-report.v1`、`AnalysisSnapshotCache` 三级局部重跑与 `config.snapshot.v1`）展开，**暂不将 GitHub 弱标签（`CHANGES_REQUESTED`、行内评论对齐、`Revert`/`Fixes`）作为核心证明支柱**。

---

## 1. 为什么要做有效性验证，以及“有效”到底指什么

Prisk 的定位是**基于静态 AST 与 Diff 证据的代码变更风险初筛与复核提示工具**，不是线上 Bug 预测器。因为真实世界并不存在公开的“人工代码审查有用度评分数据集”，我们不强行伪造全量精确率，而是把“证明这套规则体系有效”拆解为四个朴素、扎实、人人可复核的问题：

1. **规范与一致**：24 条研究规则是否符合项目 Schema 与文档规范？规则卡片 `.md`、元数据登记册 `rule-registry.json` 与运行时代码是否完全一致？每条规则“为什么值得查”是否有权威依据？
2. **实现忠实（闭集准确）**：每个检测器在真实 Git Diff 管线下，是否严格做到“正例必 `Hit`、反例必 `NotFound`、越界或缺上下文必 `Unanalyzed`（带明确原因码）”？Gatekeeper 一票抬升和可配阈值是否按设计生效？
3. **真实可用且不刷屏（存在性与噪点体检）**：把系统放到隔离后的真实开源 PR 上批跑，规则会不会崩溃？哪些规则太吵、误报多？实际报出来的 `Hit` 代码切片拿给开发者看，是不是真的有复核价值？换一个非 NetBox 仓库跑，会不会只认 NetBox 或到处乱报？
4. **治噪与权重闭环**：根据真实试跑体检结果收紧高噪阈值、校准 24 条研究规则的推荐默认权重（告别全 0 过渡基线），并通过固化配置快照（`config_digest`）直观展示校准前后与 Gatekeeper 开关的差异。

> [!NOTE]
> **明确不需要证明“每条规则都很常见”**：
> 高危规则（如删表删列迁移、权限降级为 `AllowAny`、`@csrf_exempt`、`eval`/`exec`）在成熟开源项目中本来就是**极低频**的。对高危规则只需要证明**“真写出来能抓得住，没写出来不乱报”**；对高频规则（如深层嵌套、全局可变状态、测试协同缺失），跑真实 PR 的目的则是**排查告警疲劳并调优阈值和权重**。

---

## 2. 规则范围与举证责任分层

按 [规则责任矩阵](../../rules/rule-responsibility-matrix.md) 与 [rule-registry.json](../../../backend/data/rules/rule-registry.json)，不同类别的规则不需要用同一种方式证明：

| 规则类别 | 数量 | “为什么有危害/值得查”靠谁背书？ | 工程实验需要证明什么？ |
| :--- | :---: | :--- | :--- |
| **代码异味（`code_smell`）** | 9 条 | **权威文献与语言标准**：CWE、OWASP Top 10、PEP 8/343、Python 官方文档、Bandit/Pylint。无需重新证明“吞异常或裸 `eval` 是坏习惯”。 | 1. 端到端闭集黄金集证明检测器严格符合卡片定义；<br/>2. 真实 PR 试跑排查高噪模式并验证阈值收敛（`max_depth`、`min_length`）。 |
| **框架契约（`backend_contract`）** | 11 条 | **Django / DRF 官方文档**：说明框架契约机制（如 `permission_classes = []` 等同 `AllowAny` 且覆盖全局默认、`csrf_exempt` 绕过保护、`raw()`/`extra()` 原生 SQL 边界）。 | 1. 端到端闭集黄金集验证契约正反例与 `Unanalyzed` 边界；<br/>2. 真实 PR 试跑与 `Hit` 切片透明审阅；<br/>3. 外部双仓验证：非 DRF 仓诚实退避 + 真实 DRF 仓跨仓迁移。 |
| **变更冲击（`breaking_impact`）** | 4 条 | **3 条迁移规则**依据 Django Migration 官方行为（删表/删列、无默认值收紧非空、缺 `db_column` 改名）；<br/>**1 条测试协同缺失**仅定位为“提高审查优先级”，不直接断言有 Bug。 | 1. 黄金集 + 靶向真实迁移 PR 验证高危捕获与 Gatekeeper 一票抬升；<br/>2. 验证测试协同权重合理，不会把普通改动全部推成高危。 |
| **历史演示规则（`historical_baseline`）** | 5 条 | v1.0.0 流程演示遗留。 | **已剔除出新版主评估与推荐权重主体**，仅保留在 `legacy_baseline` 预设中作系统级历史对比与向后回归测试。 |
| **草稿规则（`draft`）** | 5 条 | 延后或暂不建卡项。 | 运行时不启用，不计入任何实验分母。 |

---

## 3. 四步务实落地计划

### 第 1 步：规范自检与三方对齐（Task `033`）

- **目标**：消除规则卡片 `.md`、`rule-registry.json` 与运行时代码之间的任何历史漂移（如严重度不一致、过时的“没有检测器”/“今天不会执行抬升”描述、引用不足）。
- **验证方式**：在 `test_rule_registry.py` 中固化自动化守卫，强制校验 JSON Schema、24 条规则 1:1 对应、三方 `severity` / `gatekeeper` 一致性、每条规则权威引用数 >= 2 且无过时矛盾文案。

### 第 2 步：24 条规则端到端闭集黄金验证集（Task `033`）

- **目标**：不满足于只调内部函数的单元测试，建设一套永久保留在仓库里的**端到端闭集黄金验证集**，每条用例都在真实临时 Git 仓库上提交 `base` / `head` 并走完整 `analyze_branches()` 管线。
- **覆盖标准**：
  - 全部 24 条 `implemented` 规则，每条至少包含 **正例（`Hit` + 完整证据切片）**、**反例（`NotFound`）**、**越界/缺上下文退避（`Unanalyzed` + 预期原因码）**；
  - 额外包含 **2 组 Gatekeeper 专项用例**（低分场景下由高危规则直接抬升至 `high`）和 **2 组运行时阈值联动用例**（调整 `max_depth`、`min_length` 改变判定结果）。
- **产出**：通过 `eval_cli golden-bench` 一键重跑，生成可公开核查的 [`golden-benchmark-report.md`](golden-benchmark-report.md)（及 `.json`），同时接入 `unittest` 每次提交前自动回归。

### 第 3 步：隔离真实 PR 试跑体检与透明切片审阅（Task `034`）

- **目标**：将 `eval_cli` 对齐消费 `analyze_branches` 产出的 `stage08.branch-report.v1`，在严格物理隔离（排除 136 条历史 NetBox PR）的真实开源 PR 上批跑：
  1. **主仓随机集**：`netbox-community/netbox`（30–40 条，按时间与改动规模分层随机抽样）——观测日常 PR 下的自然触发率、`Unanalyzed` 原因分布与高噪候选；
  2. **主仓靶向补充集**：`netbox-community/netbox`（10–15 条，按迁移/权限/SQL/CSRF 关键词检索，排除随机集已有编号）——专门检验低频高危规则与 Gatekeeper 在真实历史变更中的表现（严禁混入随机集算自然触发率）；
  3. **外部对照仓 A（非 DRF 退避与通用规则）**：**`saleor/saleor`**（Django + GraphQL-only，10–15 条）——检验通用 Python 规则跨仓适用性，以及 DRF 专属规则在非 DRF 仓诚实退避为 `Unanalyzed` 而不大面积误报；
  4. **外部对照仓 B（真实 DRF 同栈迁移）**：**`DefectDojo/django-DefectDojo`**（大型活跃 Django + DRF 安全管理平台，15–20 条）——正面检验 11 条 `backend_contract` 规则和迁移规则在非 NetBox 真实 DRF 代码上的跨仓适用性。
- **最直接的有用性证据——真实 `Hit` 切片透明审阅**：
  - 无需通读每条 PR 的全部 Diff，而是把系统实际触发的所有 `Hit` 及其精确定位代码切片汇总导出；
  - 逐类归因区分“有价值的复核信号”与“机械误报/高噪模式”，并将典型真实代码切片直接公开呈现，供读者与评审者直观查验。

### 第 4 步：治噪、默认权重校准与晋升闭环（Task `035`）

- **高噪治理**：依据第 3 步发现的高噪模式，调整默认阈值或下调高噪规则权重；
- **权重校准**：打破全 0 过渡状态，确立 24 条研究规则的推荐默认预设权重，固化 `config.snapshot.v1`（含 SHA-256 截断前 16 位 `config_digest`）；
- **可复现多配置对比**：基于 `AnalysisSnapshotCache` 局部重跑能力，在同批真实 PR 上对比「旧 5 条 `legacy_baseline` vs 24 规则校准预设」「关闭 vs 开启 `gatekeeper_lift`」「主仓 vs 双外部仓」并记录缓存加速效果；
- **状态晋升**：对经过完整四步闭环且噪点受控的规则，在 `rule-registry.json` 与规则卡片中由 `implemented` 晋升为 `validated`。

---

## 4. 边界声明与远期可选扩展

- **结论克制**：规则命中（`Hit`）表示静态结构满足复核条件，不等于线上必然存在漏洞或 Bug；风险等级与分值表示启发式复核优先级，不代表缺陷概率。
- **关于 GitHub 弱标签**：PR 审稿状态（`CHANGES_REQUESTED`）、评审轮次与行内评论属于含噪弱标签，当前 `v1.4.0` 不将其作为核心验证支柱；如后续需要可单独作为辅助观察项补充。
