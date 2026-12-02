# Prisk v1.4 大规模实证系统评估报告（152 条隔离真实 PR）

> **定位**：本报告面向工程验收与毕业论文实验评估，基于 **152 条** 严格物理隔离的真实开源 PR（`NetBox 104 + DefectDojo 28 + Saleor 20`），给出不粉饰、可复现的量化评估结论、权重方法论检验、说服力分层评级以及全部客观不足。
>
> 配套机器可读产物：[`distribution-audit.md`](distribution-audit.md) / [`.json`](distribution-audit.json) · [`calibration-report.md`](calibration-report.md) · [`empirical-health-report.md`](empirical-health-report.md) · [`hit-slices-review.md`](hit-slices-review.md)

---

## 1. 一句话总体评价

**作为“基于单文件静态 AST 与 Git Diff 的 PR 风险初筛与人工复核排序工具”，Prisk 在 152 条跨仓库隔离真实 PR 上证明了良好的工程稳定性（`152/152` 零崩溃）、样本外分流稳定性（未见 Batch 2 上随机中高危率 `6.8%`、靶向提升 `3.67×`）、显著的高噪治理成效（研究告警降噪 `56.8%`）与 Gatekeeper 独立兜底价值（`6/8` 净抬升且 8/8 均为真实删表删列迁移）；但同时也清晰暴露出 6 项不可回避的客观局限（8/24 规则 0 命中、测试夹具触发硬编码凭据误报、NetBox 二次封装基类导致的 `missing_framework_context`、低分区过程规则稀释秩和检验、大 PR 单规则重复条目偏多以及缺乏全集人工缺陷真值）。**

---

## 2. 语料规模与物理隔离审计

本轮在保留 Task `034` 冻结批次（**Batch 1 = 76 条**）的前提下，使用 `seed=20261202` 与多时间窗（2019–2026）独立扩抽全新 **Batch 2 = 76 条**，合并构成 **152 条** 完整实证语料：

| 队列 (`cohort`) | 目标仓库 | Batch 1（定标集） | Batch 2（未见盲测集） | 合计 | 批跑状态 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `netbox_random` | `netbox-community/netbox` | 36 | 44 | **80** | `80 / 80 ok` |
| `netbox_targeted` | `netbox-community/netbox` | 12 | 12 | **24** | `24 / 24 ok` |
| `defectdojo_drf` | `DefectDojo/django-DefectDojo` | 16 | 12 | **28** | `28 / 28 ok` |
| `saleor_non_drf` | `saleor/saleor` | 12 | 8 | **20** | `20 / 20 ok` |
| **合计** | **3 个大型开源仓库** | **76** | **76** | **152** | **`152 / 152 ok`（0 报错）** |

- **物理隔离门禁**：`eval_cli check-isolation` 对全部 8 份数据集文件与 136 条历史排除集（v1.0 120 + v1.1 16）联合校验结果：`duplicate_prs = 0`、`overlap_prs = 0`、`invalid_records = 0`。

---

## 3. 风险分分布形态：为什么不是正态分布，而是右偏长尾分布？

在 `calibrated_balanced_23`（`config_digest=f985c64093ce8ca9`）下，152 条真实 PR 的得分分布统计如下：

- **零分占比**：`66 / 152 (43.4%)`；**`0–5` 分常规区间**：`132 / 152 (86.8%)`；**`6–15` 分中危带**：`18 / 152 (11.8%)`；**`16+` 分高危带**：`2 / 152 (1.3%)`（叠加 Gatekeeper 后 `High = 8 / 152 = 5.3%`）。
- **分位数**：`Mean = 2.16`、`Std = 3.96`、`P50 = 1.0`、`P75 = 3.0`、`P90 = 7.0`、`P95 = 8.0`、`Max = 31`。
- **形态系数**：偏度 **`Skewness = +3.834`**，超额峰度 **`Excess Kurtosis = +20.233`**。

**工程与统计结论**：
1. 成熟开源仓库的日常 PR 绝大多数本身是安全常规改动，因此风险分天然服从**零膨胀右偏长尾分布**，而非对称的钟形正态分布（正态分布偏度与超额峰度均应接近 `0`）。
2. 如果为了“看着像正态分布”而压低阈值或抬高高频规则权重，把约 50% 的日常 PR 推入中高危，将会直接制造与旧 `legacy_baseline`（随机集 `43.8%` 中高危）相同的**告警疲劳**，违背真实代码审查的审稿带宽约束。

---

## 4. 样本外泛化与权重决策审计

### 4.1 Batch 1（校准集）vs 全新未见 Batch 2（盲测集）

将 Task `035` 在 Batch 1 上确定的 `calibrated_balanced`（`f985c64093ce8ca9`）**零修改、零样本**直接运行在全新 76 条 Batch 2 上：

| 指标 | Batch 1（76 条，定标集） | Batch 2（76 条，全新盲测集） | 合并全集（152 条） | 稳定性判断 |
| :--- | :---: | :---: | :---: | :--- |
| 全集 `Mean / P90` | `2.54 / 7.0` | `1.78 / 7.0` | `2.16 / 7.0` | **P90 完全一致（`7.0`）** |
| 全集 `Low / Med / High` | `64 / 6 / 6` | `68 / 6 / 2` | `132 / 12 / 8` | 稳定右偏（`86.8% / 7.9% / 5.3%`） |
| NetBox 随机 `Med+High` | `8.3%` (3/36) | **`6.8%`** (3/44) | **`7.5%`** (6/80) | 稳稳落在 `5%–15%` 审稿预算内 |
| NetBox 靶向 `Med+High` | `50.0%` (6/12) | **`25.0%`** (3/12) | **`37.5%`** (9/24) | 较 Batch 1 回落（见第 7 节分析），但仍保持显著优势 |
| 靶向 vs 随机提升倍数 | `6.0×` | **`3.67×`** | **`5.0×`** | 样本外保持 `> 3.5×` 强区分 |
| `code.global_mutable_state` 命中率 | `38.2%` (29/76) | **`39.5%`** (30/76) | `38.8%` (59/152) | 高噪规律在样本外几乎 1:1 复现 |
| Gatekeeper 独立净抬升 | `4 / 6` | **`2 / 2`** | **`6 / 8`** | Batch 2 中 2 条破坏性迁移 100% 由 Gatekeeper 兜底拦截 |

### 4.2 区分度显著性检验（正视统计细节）

针对 NetBox 靶向（`n=24`）vs NetBox 随机（`n=80`）：
- **中高危分流比例检验（实际决策带 `Med+High`）**：`37.5%` (9/24) vs `7.5%` (6/80) → 提升 **`5.0×`**，双比例 z 检验 **`z = 3.669`，双侧 `p = 0.000243`（`p < 0.001`，高度显著）**。
- **全量原始分 Mann-Whitney U 检验**：`U = 1189.5`，`z = 1.858`，双侧 **`p = 0.0632`**（Cliff's $\delta = 0.2391$，边缘显著，未过 `0.05`）。
- **根因诊断（关键发现）**：剔除 1 分过程规则 `workflow.test_collaboration_gap` 后，纯结构分 Mann-Whitney U 立即变为 **`z = 2.925`，`p = 0.003439`**（Cliff's $\delta = 0.3156$）。原因是日常小随机 PR 约 30% 不带单测，因此拿到 `1` 分（`0 → 1`），反而排在了**自带完善单测但未命中静态规则**的靶向 PR（`0` 分）前面，稀释了低分段的秩和统计，但在 `>= 6` 分的实际重点复核区完全不影响 `5.0×` 的强区分。

### 4.3 权重方法论消融与最终权重决策

| 方案 | 规则数 | NetBox 随机 `Med+High` | NetBox 靶向 `Med+High` | 靶向提升 | Cliff's $\delta$ | Spearman $\rho$（vs 校准） | Top-15% 重叠 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`calibrated_balanced_23`（现行）** | 23 | **`7.5%`** | **`37.5%`** | **`5.0×`** | **`0.2391`** | `1.0000` | `100.0%` |
| `severity_tiered_23`（纯严重度 5/4/2/1） | 23 | `7.5%` | `33.3%` | `4.44×` | `0.2349` | `0.9983` | `87.0%` |
| `equal_weights_23`（23 规则全 1 分） | 23 | `10.0%` | `33.3%` | `3.33×` | `0.1297` | `0.9567` | `78.3%` |
| `legacy_baseline_29`（旧 5 规则基线） | 29 | `43.8%` | `83.3%` | `1.9×` | `0.4938` | `0.1337` | `65.2%` |

- **±1 随机权重扰动（10 次试验，`seed=20261202`）**：平均 Spearman **`ρ = 0.9843`**（最低 `0.9558`），Top-15% 重点队列平均重叠 **`88.3%`**（最低 `82.6%`）。
- **最终权重决策：保持 Task `035` 校准权重冻结（`keep_calibrated`，`f985c64093ce8ca9`），不做针对 Batch 2 的事后调参。** 理由如下：
  1. 相比「全 1 等权」，现行差异化权重把靶向提升从 `3.33×` 提升至 `5.0×`、Cliff's $\delta$ 几乎翻倍（`0.1297 → 0.2391`），同时把随机误扰率从 `10.0%` 压低至 `7.5%`；
  2. 相比「纯严重度分档（5/4/2/1）」，现行权重在保持 `ρ = 0.9983` 一致性的同时提升了靶向捕获（`37.5%` vs `33.3%`）；
  3. 在全新未见的 Batch 2 上，全部 4 项事前核心门禁（随机分流预算、靶向提升 $\ge 2\times$、分流比例 $p < 0.05$、扰动稳健 $\rho \ge 0.90$）一次性通过，强行针对 Batch 2 再改数字只会引入过拟合风险。

---

## 5. Gatekeeper 单刀消融与跨仓迁移（152 条全集）

- **Gatekeeper 一票抬升单刀消融**：相同配置（`f985c64093ce8ca9`）下关闭 Gatekeeper 为 `132 / 18 / 2`，开启后为 `132 / 12 / 8`——**`6 / 8` 条破坏性迁移 PR 靠 Gatekeeper 独立净抬升至 `High`**。人工逐条核查全部 8 条切片（含 Batch 2 新增的 NetBox `#4972` `RemoveField('secretrole', 'groups')` 与 `#17902` `RemoveField('interface', 'mac_address')`），**`8 / 8`（100%）均为真实的生产删表/删列操作，零误报**。
- **跨仓泛化（外部对照仓共 48 条）**：
  - `DefectDojo/django-DefectDojo`（28 条真 DRF）：在零项目专属基类映射下，成功命中 DRF `api.drf_viewset_action_changed`（`#6067`、`#9123`）、`api.drf_public_parameter_removed`（`#6446`、`#1733`）、`api.django_url_pattern_changed`、`code.bare_exception`、`code.deep_control_flow`，中高危占比 `10.7%`（3/28）。
  - `saleor/saleor`（20 条非 DRF GraphQL）：11 条 `backend_contract` 规则 **0 误报**，全部诚实退避为 `Unanalyzed`。但通用规则 `code.hardcoded_secret` 在测试文件上产生 2 条测试夹具误报（见第 7 节）。

---

## 6. 说服力客观评级矩阵

| 证明维度 | 当前说服力 | 核心依据 | 仍存在的缺口 |
| :--- | :---: | :--- | :--- |
| **规则规范与三方一致性** | **强** | 24 条研究规则通过 Schema + 登记册 + 卡片 + 代码自动化守卫，每条 ≥2 条权威来源 | 5 条草稿规则因跨文件依赖延后未实现 |
| **检测器闭集忠实度** | **强** | 76 用例端到端黄金闭集走完整 `analyze_branches` 100% 通过（正例/反例/退避/阈值/Gatekeeper） | 仅覆盖卡片定义闭集，不含任意动态语法变体 |
| **工程鲁棒性与高噪治理** | **强** | 152/152 跨 3 仓零崩溃；`code.global_mutable_state` 噪点规律在 Batch 1/2 稳定复现并消除 56.8% 研究告警 | `code.global_mutable_state` 尚未实现声明式类属性白名单 |
| **高危初筛分流与样本外稳健性** | **中偏强** | 样本外 Batch 2 零漂移；靶向 vs 随机 `5.0×`（$p=0.000243$）；±1 扰动 $\rho=0.9843$；Gatekeeper `6/8` 净抬升且 8/8 真命中 | 靶向集规模仍较小（24 条），且全量原始分 MW 受低分 1 分协同规则稀释（$p=0.063$） |
| **异构仓库跨仓泛化** | **中** | 非 DRF 仓（Saleor 20）零框架误报退避；异构真 DRF 仓（DefectDojo 28）无映射直接命中多类 DRF 规则 | 仅验证 2 个外部仓，且缺少对 FastAPI/Flask 等非 Django 栈验证 |
| **真实线上缺陷拦截效果** | **弱（明确不主张）** | 无公开人工有用度/缺陷真值标注集，未开展开发者 A/B 盲测 | 仅证明“结构可复核排序有效”，不能宣称降低线上 Bug 率 |

---

## 7. 明确不足与客观局限清单（不回避短板）

本次 152 条大规模实证暴露出 **6 项具体且真实的不足**，必须在论文「有效性威胁与局限性」及后续演进中如实说明：

1. **样本翻倍至 152 条后，仍有 8 / 24 条研究规则保持 0 命中（Batch 2 未新点亮任何 0 命中规则）**
   - 涉及：`auth.drf_permission_policy_downgrade`、`auth.drf_permission_decorator_removed`、`auth.django_csrf_exempt_added`、`auth.drf_queryset_scope_tighten_bypassed`、`config.django_sensitive_settings_changed`、`code.dynamic_execution`、`api.drf_public_parameter_added`、`data.django_field_rename_without_db_column`。
   - 原因有二：一是前 6 条属于极低频高危反模式，在成熟开源主干已合并 PR 中本来极少出现（甚至加了 `AllowAny`/`eval`/`SECRET_KEY` 靶向检索词仍多检出文档、注释或测试提及，而非生产违禁代码）；二是 `api.drf_public_parameter_added` 与 `data.django_field_rename_without_db_column` 要求严格的同文件显式契约形态，触发门槛偏严。这 8 条规则的有效性目前依赖「权威依据 + 黄金闭集」，缺乏真实 PR 命中实例。
2. **`code.hardcoded_secret` 在测试文件上出现 2 / 2 测试夹具误报**
   - 全集 152 条 PR 中 `code.hardcoded_secret` 仅命中 2 条（Saleor `#10097` 的 `test_webhook_protocols.py` 与 `#5178` 的 `test_meta_mutations.py`），**全部为单元测试里的假密钥夹具**（如 `PRIVATE_KEY = "private_key"`），却因权重 `4` 将这两条常规测试 PR 推入了 `Medium` 复核带。后续版本应考虑对 `role == "test"` 路径降低权重或排除测试夹具。
3. **`data.django_non_null_constraint_tightened` 在特殊迁移场景存在轻度误报**
   - 152 条 PR 共命中 5 条，人工核查切片发现其中 NetBox `#5937` 为 `AddField(..., field=models.ManyToManyField(...))`（多对多字段在数据库建中间表，不产生非空列约束），NetBox `#8510` 为 `0002_squashed.py` 合并迁移（一次性产生了 29 条重复命中）。现行权重 `3`（单命中留在 `Low`）缓解了影响，但检测器本身后续应过滤 `ManyToManyField` 与 `replaces = [...]` 的 squashed migration。
4. **单文件局部 AST 面对 NetBox 二次封装基类存在显著 `Unanalyzed` 盲区**
   - 152 条 PR 上累计出现 `650` 次 `missing_framework_context`（占所有 `Unanalyzed` 原因的 `23.8%`）。像 Batch 2 靶向 PR `#4151`、`#4299`、`#12192` 确实改动了 NetBox 权限逻辑，但因使用的是 NetBox 自研 `ObjectPermissions` / 自定义基类而非原生 DRF `permission_classes`，系统无法跨文件追踪继承链，只能保守退避为 `Unanalyzed`（或 `score = 0`），造成权限类靶向 PR 召回受限（也是 Batch 2 靶向中高危率从 50% 回落到 25% 的直接原因）。
5. **大 PR 下单条规则重复 Finding 密度偏高**
   - 152 条 PR 中，8 条破坏性迁移 PR 产生 `73` 条 Finding，17 条路由变更 PR 产生 `174` 条 Finding，5 条非空约束 PR 产生 `59` 条 Finding。尽管计分已按规则去重不影响总分，但在审阅界面与切片报告中仍会拉长单规则证据列表，后续值得引入按文件聚合或折叠展示。
6. **无外部人工全量精确率 / 召回率金标准与开发者盲测**
   - 本文通过公开全部 `988` 条研究规则 `Hit` 切片（[`hit-slices-review.md`](hit-slices-review.md)）和靶向/随机对照来提供可审计证据，但未组织多人双盲人工审阅全量 152 条 PR 的所有 Diff（尤其是人工测定 152 条 PR 上的漏报 Recall 成本极高）。因此所有分数和等级结论均严格限定为**启发式静态复核优先级**。
