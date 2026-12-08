# ADR-0002：v1.4.0 务实有效性验证方案、暂不做 GitHub 弱标签与双层外部对照仓选型

| 属性 | 内容 |
| :--- | :--- |
| **编号** | ADR-0002 |
| **状态** | `Accepted` |
| **替代关系** | `Supersedes` [ADR-0001](0001-v14-validation-strategy.md) |
| **决策日期** | 2026-11-30 |
| **关联任务** | [Task 033：v1.4.0 务实有效性方案修订、24 条规则三方规范对齐与端到端闭集黄金验证集](../versions/v1.4.0/tasks/033-v14-validation-alignment-and-golden-benchmark.md)（分支 `feat/033-v14-validation-alignment-and-golden-benchmark`） |
| **关联规范** | [`validation-strategy.md`](../evaluation/formal-v1.4/validation-strategy.md)、[`protocol.md`](../evaluation/formal-v1.4/protocol.md)、[`rule-responsibility-matrix.md`](../rules/rule-responsibility-matrix.md) |
| **影响范围** | `analyze_branches` 审查报告（`stage08.branch-report.v1`）、24 条 `implemented` 研究规则 vs 5 条历史演示规则边界、端到端闭集黄金验证集（`eval_cli golden-bench`）、主仓 `netbox-community/netbox`、非 DRF 退避对照仓 `saleor/saleor` 与真实 DRF 迁移对照仓 `DefectDojo/django-DefectDojo` |

---

## 1. 背景与为什么修订 ADR-0001

[ADR-0001](0001-v14-validation-strategy.md) 确立了围绕 `v1.3.0` 动态审查引擎（`analyze_branches`）验证 24 条精细研究规则、剔除 5 条历史演示规则以及分拆“非 DRF 退避”与“真实 DRF 迁移”双层外部对照的大方向，这些核心判断继续保留。

但在落地前重新审视后，发现 `ADR-0001` 存在两处明显的过度设计：

1. **概念代号过重、重心偏移到 GitHub 弱标签**：`ADR-0001` 将 `CHANGES_REQUESTED`、行内评论随机行重叠基线与 `Revert`/`Fixes` 挖掘作为核心支柱。现实中并不存在“人工代码审查打分标准数据集”，GitHub 审稿打回和评论大多源于需求讨论、命名风格或测试补充，与静态规则是否命中并非一一对应；把大量工程和论证精力投入噪声极高的弱标签，既复杂又缺乏直接说服力。
2. **忽略了最基础也最硬的工程地基**：在追逐外部统计指标之前，首要任务是确保 **24 条研究规则的规范卡片（`.md`）、元数据登记册（`rule-registry.json`）与运行时检测代码三方完全一致**，并通过一套**永久保留、可一键重跑的端到端闭集黄金验证集**证实检测器确实严格按卡片契约执行，再把真实开源 PR 的试跑聚焦在**噪点体检、真实 `Hit` 切片透明审阅、跨仓诚实性验证与权重校准**上。

---

## 2. 正式裁决（Decision）

### 裁决 1：确立“四步务实有效性验证闭环”

不再使用冗长的多维代号矩阵，统一以四步直接回答“规则规范吗、写对了吗、有用且不刷屏吗、能跨项目吗”四个核心问题：

1. **第 1 步（规范自检与三方对齐，Task 033）**：保证全部 24 条研究规则符合 Schema 与项目规范，卡片 `.md`、`rule-registry.json` 与运行时代码（含 `severity`、`gatekeeper`、触发闭集与可配阈值描述）完全一致，并确保每条规则都有可追溯的权威危害/机制依据（CWE、OWASP、PEP、Python / Django / DRF 官方文档）。
2. **第 2 步（端到端闭集黄金验证集，Task 033）**：为 24 条规则建立独立、公开、可随时一键重跑的黄金测试集（`eval_cli golden-bench`），走完整 `analyze_branches` 双提交 Git Diff 管线，逐条验证正例 `Hit`、反例 `NotFound`、越界/缺上下文 `Unanalyzed`（含原因码）、Gatekeeper 一票抬升与运行时参数阈值联动。
3. **第 3 步（隔离真实 PR 试跑体检与透明案例审阅，Task 034）**：在经过 136 条历史排除清单物理隔离的真实开源 PR 上批跑 `analyze_branches`，输出：
   - **三态分布体检**：确认规则真实可运行、不崩溃，并找出触发过密的“噪音大户”；
   - **真实 `Hit` 切片透明审阅**：不必通读全量 PR 完整 Diff，仅对实际触发出来的 `Hit` 告警及其代码切片做公开透明的复核归类（有效复核线索 vs 机械误报），并用真实切片案例直接向读者展示告警质量；
   - **跨仓边界验证**：在非 NetBox 项目上验证通用规则可迁移，且面对非 DRF 或未登记自定义基类时能诚实输出 `Unanalyzed`。
4. **第 4 步（治噪、权重校准与晋升闭环，Task 035）**：依据第 3 步体检数据收紧高噪规则阈值或降权，为 24 条研究规则确立校准后的推荐预设权重（告别全 0 过渡默认基线），通过 `AnalysisSnapshotCache` 与 `config.snapshot.v1`（`config_digest`）对比校准前后、旧 5 条历史基线（`legacy_baseline`）及 Gatekeeper 开关差异，并将通过验证的规则生命周期由 `implemented` 晋升为 `validated`。

### 裁决 2：明确不要求证明“规则常见性”

- **高危规则本应低频**：如删表/删列迁移、权限降级为 `AllowAny`、`@csrf_exempt`、`eval`/`exec` 在成熟开源仓中天然极少出现；对其验证目标是“**真发生时抓得住，没发生时不误报**”，而非追求高触发率。
- **高频规则重在治噪**：对真实 PR 跑数中高频命中的规则（如深层嵌套、全局可变状态、测试协同缺失），实验目的是排查告警疲劳、定位误报模式并调优阈值与权重。

### 裁决 3：暂不做 GitHub 弱标签（保留为可选远期项）

- 本阶段（`v1.4.0`）不再采集或计算 `CHANGES_REQUESTED`、Review 轮次、Inline Review Comments 随机行重叠基线及 `Revert`/`Fixes` 返工挖掘；
- 如后续论文写作确有需要，可在 Task `034` 之后按需追加为纯补充观察项，且明确标注为弱标签参考。

### 裁决 4：保留 24 条研究规则边界，正式锁定双层外部对照仓

- **规则边界不变**：24 条 `implemented` 精细研究规则（`code_smell` 9 条、`backend_contract` 11 条、`breaking_impact` 4 条）为唯一主评估与新推荐权重主体；5 条 `historical_baseline` 演示规则仅留于 `legacy_baseline` 作系统级历史对照；5 条 `draft` 规则不参与运行与统计。
- **双层外部对照仓正式定案**：
  1. **非 DRF 退避与通用规则对照仓：`saleor/saleor`**（大型开源 Django + GraphQL-only 电商后端，主 API 非 DRF）：专门验证通用 Python 规则与 Django 层规则在异仓的可用性，以及 DRF 专属规则在非 DRF 项目中能否诚实退避为 `Unanalyzed` 而不大面积误报。
  2. **真实 Django + DRF 跨仓迁移对照仓：`DefectDojo/django-DefectDojo`**（5,300+ Stars、持续活跃的开源安全漏洞管理平台，与 NetBox 领域和代码库零血缘重叠；实测广泛使用原生 DRF：`ModelViewSet` 28 处、`ModelSerializer` 36 处、`permission_classes` 36 处、`@action` 21 处，且包含大量 Django Migrations 与 URLconf）：专门正面验证 11 条 `backend_contract` DRF 契约规则和迁移规则在非 NetBox 真实 DRF 架构上的跨仓适用性。

---

## 3. 后果与影响（Consequences）

- **文档更直观易维护**：[`validation-strategy.md`](../evaluation/formal-v1.4/validation-strategy.md)、[`protocol.md`](../evaluation/formal-v1.4/protocol.md)、[`rule-responsibility-matrix.md`](../rules/rule-responsibility-matrix.md) 统一收口到四步务实方案，去除了复杂学术代号和弱标签采集负担。
- **工程落地路径清晰**：
  - **Task `033`**（纯本地离线）：完成方案修订、24 条规则三方规范对齐 + 自动化守卫，以及 24 条规则端到端闭集黄金验证集（`eval_cli golden-bench`）与首份可复现核验报告。
  - **Task `034`**：将 `eval_cli` 聚合/对比入口改接至 `analyze_branches`（`stage08.branch-report.v1`），按 136 条排除清单拉取 NetBox 随机/靶向样本及 `saleor/saleor` + `DefectDojo/django-DefectDojo` 外部对照样本，产出三态分布体检表与真实 `Hit` 切片审阅清单。
  - **Task `035`**：执行高噪治噪、24 规则权重校准、多配置对照复现与 `validated` 晋升。
