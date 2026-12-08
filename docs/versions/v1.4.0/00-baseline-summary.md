# Prisk-System v1.4.0 基线摘要

| 属性 | 内容 |
| --- | --- |
| 基线版本 | v1.4.0 |
| 基线状态 | 规模型实证打靶、高噪治理、默认权重校准、23 条规则 `validated` 晋升与客观系统评估归档 |
| 规则库规模 | 29 条登记规则（26 张规范化卡片，3 条无卡片预留；生命周期 `23 validated / 1 implemented / 5 draft`） |
| 运行时规则 | 29 条（5 条历史结构规则 + 9 条代码异味 + 11 条后端契约 + 4 条变更冲击） |
| 场景预设 | 5 套（4 套现代预设启用 23 条校准研究规则，默认禁用 `code.global_mutable_state`；`legacy_baseline` 保持 10 分历史兼容基线） |
| 校准均衡基线 | `balanced` 阈值 `medium=6 / high=16`，固化 `config.snapshot.v1` 指纹 `f985c64093ce8ca9`（`keep_calibrated`） |
| 闭集黄金验证 | `eval_cli golden-bench` 全部 `79 / 79` 用例通过（100.0%） |
| 正式实证语料 | 152 条隔离真实 PR（Batch 1 定标 76 + Batch 2 盲测 76；`NetBox 104 + DefectDojo 28 + Saleor 20`；与历史 136 条 PR 0 重叠；`152 / 152 ok`） |
| 冻结体验样本 | `backend/data/netbox-samples/netbox-prs.jsonl.gz`（48 条真实 NetBox PR 离线交互样本） |
| 自动化测试 | 后端 `238 / 238` 单元与集成测试通过；前端 ESLint 与 TypeScript 检查通过 |

---

## 1. 实证评估关键指标（152 条全集，`config_digest=f985c64093ce8ca9`）

- **高噪治理与告警收敛**：
  - 152 条真实 PR 总告警量从 `1882`（29 规则全开）与 `955`（24 研究规则）降至 `394`（23 规则校准基线），相对 24 研究规则降噪 `58.7%`；
  - `code.global_mutable_state` 在 Batch 1（`38.2%`）与 Batch 2（`39.5%`）中稳定复现高噪特征，默认禁用后保留为可手选开启项；
  - Task `038` 修复两处具体误报（`code.hardcoded_secret` 跳过测试路径夹具、`data.django_non_null_constraint_tightened` 排除 `ManyToManyField` 与 squashed migration），并同步刷新 152 条离线统计报告。
- **分布形态与队列分流**：
  - 得分分布呈零膨胀右偏长尾（零分占比 `44.7%`，`Mean = 2.03`，`Std = 3.89`，`P50 = 1.0`，`P75 = 3.0`，`P90 = 6.0`，`P95 = 7.0`，`Max = 31`，`Skewness = +4.067`，`Excess Kurtosis = +22.223`）；
  - 全集 `Low / Med / High` 分布为 `135 / 9 / 8`（`88.8% / 5.9% / 5.3%`）；
  - NetBox 靶向（24 条）vs 随机（80 条）的 `Med+High` 占比为 `37.5%` (9/24) vs `6.2%` (5/80)，提升 `6.0×`（双比例 z 检验 `z = 3.934`，双侧 `p = 8.4e-05`）；
  - 未见盲测集 Batch 2 上，NetBox 随机 `Med+High` 为 `4.5%` (2/44)，靶向为 `25.0%` (3/12)，保持 `5.49×` 提升。
- **权重稳健性与 Gatekeeper 消融**：
  - ±1 随机权重扰动（10 次试验，`seed=20261202`）平均 Spearman `ρ = 0.9826`（最低 `0.9483`），Top-15% 平均重叠 `86.5%`；
  - 对比全 1 等权与纯严重度分档，现行校准权重区分度更高且通过全部事前稳健性门禁，因此不做针对 Batch 2 的事后调参；
  - Gatekeeper 单刀消融：`OFF` 为 `135 / 15 / 2`，`ON` 为 `135 / 9 / 8`（`6 / 8` 条破坏性迁移 PR 由 Gatekeeper 独立净抬升，人工核验 `8 / 8` 均为生产删表/删列操作）。
- **外部双仓表现**：
  - `DefectDojo/django-DefectDojo`（28 条真实 DRF）：零项目自定义基类映射下跨仓命中多类 DRF 契约与通用异味规则，`Med+High` 占比 `10.7%` (3/28)；
  - `saleor/saleor`（20 条非 DRF GraphQL）：11 条 `backend_contract` 规则全部退避为 `Unanalyzed`（0 误报），`Med+High` 占比 `0.0%` (0/20)。

完整量化细节与公开切片见 [`system-evaluation-report.md`](../../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md)、[`distribution-audit.md`](../../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/distribution-audit.md) 与 [`hit-slices-review.md`](../../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/hit-slices-review.md)。

---

## 2. 规则知识库与生命周期状态

- **23 条 `validated`**：`code_smell` 8 条、`backend_contract` 11 条、`breaking_impact` 4 条，已完成规范对齐、端到端闭集黄金测试、跨仓隔离批跑及默认权重校准。
- **1 条 `implemented`**：`code.global_mutable_state`，因在 Django 声明式类属性上触发噪声过高，在 4 套校准预设中默认禁用，未晋升 `validated`。
- **5 条 `draft`**：
  - 2 张延后草稿卡片：`data.django_transaction_boundary_changed`（依赖语句级 `atomic` 包含关系）、`workflow.large_change_scope`（依赖项目级阈值与模块映射政策）；
  - 3 条无卡片预留项：`code.dead_code_after_exit`、`auth.drf_object_permission_bypass`、`auth.django_permission_module_changed`。

---

## 3. 已知局限与客观边界

与 [`system-evaluation-report.md`](../../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md) 第 7 节一致，当前冻结基线明确保留以下 4 项边界：

1. **9 / 24 条研究规则在 152 条已合并 PR 中保持 0 命中**：含低频高危规则（权限降级、CSRF 豁免、动态执行、敏感配置、测试路径排除后的硬编码凭据等）及同文件契约形态偏严的规则；其有效性当前依托权威依据与闭集黄金集支撑，缺乏真实合并 PR 命中实例。
2. **单文件局部 AST 对二次封装基类存在 `Unanalyzed` 盲区**：152 条 PR 中累计出现 `650` 次 `missing_framework_context`（占全部 `Unanalyzed` 原因的 `23.8%`），对未显式映射的自定义权限/视图基类保守退避，限制了部分权限类靶向 PR 的召回。
3. **大 PR 下单规则重复 Finding 密度偏高**：虽然计分已按规则去重不影响总分，但在审阅界面与切片报告中单规则证据列表仍较长。
4. **无全集人工缺陷真值与开发者盲测**：系统输出的分数与等级严格限定为**启发式静态复核优先级**，不等同于缺陷概率或线上漏洞断言。
