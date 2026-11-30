# Prisk v1.4 正式实证评估协议 (`protocol.md`)

## 1. 研究目标与表述边界

1. **实证方法论入口**：遵循 [ADR-0002](../../adr/0002-v14-pragmatic-validation-plan.md) 与 [validation-strategy.md](validation-strategy.md) 确立的**四步务实有效性验证闭环**，按 [rule-responsibility-matrix.md](../../rules/rule-responsibility-matrix.md) 分阵营推进。正式统计围绕 **24 条 `implemented` 精细研究规则**展开；**5 条 `historical_baseline` 演示规则**仅随 `legacy_baseline` 预设保留为系统级历史对照，不纳入单规则有效性统计或新版推荐权重主体；5 条 `draft` 规则不参与运行与分母统计。
2. **核心观测项**：
   - **闭集忠实度（Task `033`）**：24 条规则端到端闭集黄金验证集（`eval_cli golden-bench`）的正例 `Hit`、反例 `NotFound`、退避 `Unanalyzed`（含原因码）、Gatekeeper 与可配阈值通过率；
   - **真实 PR 体检（Task `034`）**：三态分布（`Hit / NotFound / Unanalyzed` 及原因码）、高噪候选排查、全部真实 `Hit` 代码切片的透明复核归类；
   - **跨仓边界（Task `034`）**：在 `saleor/saleor`（非 DRF）上的通用规则适用性与 DRF 规则诚实退避，以及在 `DefectDojo/django-DefectDojo`（真实 DRF）上的跨仓契约迁移；
   - **治噪与校准对比（Task `035`）**：多套配置预设与 Gatekeeper 开关的可复现对比（固化 `config.snapshot.v1` 及 SHA-256 截断前 16 位 `config_digest`）。
3. **明确不主张的边界**：
   - 规则命中（`Hit`）表示结构化复核线索成立，**不直接等价于线上缺陷或漏洞已触发**；
   - PR 风险分与 `Low / Medium / High` 表示**启发式复核优先级**，不是缺陷概率估计；
   - **不要求证明每条规则都很常见**：高危规则在成熟项目中本应低频，重在“真发生时抓得住、没发生时不误报”；高频规则重在排查告警疲劳并治噪；
   - **暂不做 GitHub 弱标签**：`v1.4.0` 当前不依赖 `CHANGES_REQUESTED`、行内评论对齐或 `Revert`/`Fixes` 弱标签作为核心评估依据；
   - 已冻结的 `v1.0.0` 调研集（120 PR）与 [pilot-v1.1](../pilot-v1.1/protocol.md) 先导集（16 PR）严禁混入 `v1.4.0` 正式实证分母。

---

## 2. 物理隔离红线（136 条永久排除清单）

- **来源 1**：`docs/versions/v1.0.0/02-PR采样&定风险场景/artifacts/netbox-survey.jsonl` —— **120** 个 `netbox-community/netbox` PR；
- **来源 2**：[docs/evaluation/pilot-v1.1/manifest.json](../pilot-v1.1/manifest.json) —— **16** 个 `netbox-community/netbox` PR；
- **合并导出**：[exclusion-list.json](exclusion-list.json) —— **136** 个不重复 PR 编号（两源交集为空），附带 LF 归一化 UTF-8 SHA-256 校验指纹；
- **强制门禁**：任何正式数据集候选文件入库或进入汇总统计前，均须通过 `eval_cli check-isolation` 校验，要求：
  1. `(repo, pr_number)` 与 136 条排除清单交集严格为空；
  2. 数据集内部无重复 PR 编号（含跨轨道去重，Track A 与 Track B 不得重复纳入同一 PR）；
  3. 每条记录包含合法 40 位十六进制 `base_sha`/`head_sha` 或 `merge_commit_sha`；
  4. `track` 属于 `track_a_random`、`track_b_targeted`、`external_control` 三者之一。

---

## 3. 双轨抽样与双层外部对照设计

| 轨道标识 (`track`) | 目标仓库 | 建议规模（Task `034` 执行） | 抽样机制 | 统计用途 |
| :--- | :--- | :---: | :--- | :--- |
| `track_a_random` | 主仓：`netbox-community/netbox` | **30–40 条**（草案 36） | 按时间窗口 × 改动规模档位（`small <= 5`、`medium 6..20`、`large > 20`）使用固定种子分层随机抽样；不看内容挑拣 | 无偏观测 24 条研究规则自然三态分布、`Unanalyzed` 原因与高噪规则体检 |
| `track_b_targeted` | 主仓：`netbox-community/netbox` | **10–15 条**（草案 12） | 围绕稀缺高危场景（迁移、权限、原生 SQL、`csrf_exempt` 等）检索已合并 PR，并排除 Track A 已有编号 | 检验低频高危规则与 Gatekeeper 在真实变更中的捕获表现；**严禁混入 Track A 计算自然触发率** |
| `external_control`（非 DRF 退避） | **`saleor/saleor`**（大型 Django + GraphQL-only，非 DRF） | **10–15 条** | 同等分层与 bot 过滤条件抽取；直接以通用非测试 `.py` 业务分类接入 `analyze_branches` | 检验通用 Python 规则跨仓适用性，以及 DRF 专属规则面对非 DRF 项目时的 `Unanalyzed` 诚实退避能力 |
| `external_control`（真实 DRF 迁移） | **`DefectDojo/django-DefectDojo`**（大型活跃 Django + DRF 平台） | **15–20 条** | 同等分层与 bot 过滤条件抽取；直接以通用非测试 `.py` 业务分类接入 `analyze_branches` | 正面检验 11 条 `backend_contract` DRF 契约规则与迁移规则在非 NetBox 真实 DRF 代码上的跨仓适用性 |

### 纳入与排除标准

1. **必须满足**：状态为已合并（`is:pr is:merged`）；至少改动 1 个 `.py` 文件；非历史排除编号。
2. **自动排除**：
   - `user.type == "Bot"` 或登录名属于常见自动化账号（如 `dependabot[bot]`、`renovate[bot]`、`pre-commit-ci[bot]`、`github-actions[bot]`）；
   - PR 标题以 `Release ` 开头（不区分大小写，版本发布合并单）；
   - 缺失完整 SHA 或文件列表为空。
3. **随机种子**：默认 `seed = 20261113`，写入抽样 `manifest.json` 保证相同候选池下可复现重抽。

---

## 4. Diff 物化与最新管线执行口径

1. **本地全量克隆模式（主路径）**：直接面向 PR 对应的 `base...head` 提交快照调用最新动态审查引擎 `analyze_branches`（自动将非测试 `.py` 文件纳入业务分析，产出 `stage08.branch-report.v1` 报告），不再依赖 `v1.0.0` `dataset_cli` → `Stage 03–07` 离线串联脚本。
2. **轻量双提交物化模式（无全库克隆备选）**：通过 `prisk.services.evaluation_service.materialize_two_commit_repo` 从 `merge_commit^1` 与 `merge_commit` 拉取变更文件构造隔离双提交临时 Git 仓库，交由同一 `analyze_branches` 主管线执行。
3. **配置溯源与缓存重跑**：任何预设对比与消融复现均固化 `config.snapshot.v1`（含 SHA-256 截断前 16 位 `config_digest`），并复用 `AnalysisSnapshotCache` 三级缓存实现局部重跑。

---

## 5. 治理与晋升门槛

- **高噪候选标记**：在真实 PR 批跑体检中触发过密、且经真实 `Hit` 切片透明审阅确认为机械误报或低价值噪音的规则，标记为 `high_noise_candidate = true`，在 Task `035` 中执行参数阈值收紧、权重下调或默认开关调整。
- **生命周期晋升**：仅当规则完成「规范三方对齐 + 闭集黄金集 100% 通过 + 隔离真实 PR 试跑体检与治噪定标」后，方可在 Task `035` 将 `rule-registry.json` 与卡片中的 `lifecycle` 由 `implemented` 晋升为 `validated`。
