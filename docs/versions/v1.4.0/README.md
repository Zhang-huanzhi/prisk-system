# Prisk-System v1.4.0 阶段基线与里程碑归档

| 项目 | 内容 |
| --- | --- |
| 版本 | v1.4.0 |
| 阶段定位 | 规模型实证打靶、高噪治理与默认权重校准 |
| 状态 | Frozen / Milestone Archive |
| 性质声明 | 本归档为内部阶段成果收工归档，非对外发布（Not a Release），不打 Git Tag |

本目录归档 v1.4.0 阶段的全部正式实证协议、三方规范对齐、闭集黄金验证、152 条跨仓隔离真实 PR 实证评估、高噪治理与权重校准、规则 `validated` 晋升以及冻结 NetBox 交互体验样本包交付记录。本目录冻结后不回写新行为，后续维护或扩展任务在 `docs/tasks/` 中新建。

---

## 一、 阶段核心产物

1. **正式实证协议、物理隔离门禁与批跑基础设施（Task 031、034）**：
   - 建立 [`docs/evaluation/formal-v1.4/`](../../evaluation/formal-v1.4/README.md) 评估资产目录与机器可读的 136 条历史样本永久排除清单 [`exclusion-list.json`](../../evaluation/formal-v1.4/exclusion-list.json)（v1.0.0 调研集 120 条 + v1.1.0 先导集 16 条，交叉重叠 `0`）。
   - 落地命令行工具 [`backend/prisk/cli/eval_cli.py`](../../../backend/prisk/cli/eval_cli.py) 与评估服务，对接 `analyze_branches`（`stage08.branch-report.v1`），提供 `sync-exclusion`、`check-isolation`、`golden-bench`、`run-batch`、`aggregate`、`calibration-report`、`distribution-audit` 与 `build-samples` 等可复现子命令。

2. **四步务实有效性方案、三方规范对齐与闭集黄金验证集（Task 032、033、038）**：
   - 通过 [`ADR-0002`](../../adr/0002-v14-pragmatic-validation-plan.md) 确立四步务实有效性验证闭环，暂不采用高噪 GitHub 弱标签，锁定双层外部对照仓 `saleor/saleor`（非 DRF 退避）与 `DefectDojo/django-DefectDojo`（真实 DRF 迁移）。
   - 完成 24 条研究规则在卡片 `.md`、登记册 [`rule-registry.json`](../../../backend/data/rules/rule-registry.json) 与运行时检测代码之间的三方一致性对齐，并在 [`test_rule_registry.py`](../../../backend/tests/services/test_rule_registry.py) 中固化自动化守卫。
   - 建立端到端闭集黄金验证集 [`golden-benchmark-report.md`](../../evaluation/formal-v1.4/golden-benchmark-report.md)，走完整双提交 Git Diff 管线验证正例 `Hit`、反例 `NotFound`、越界退避 `Unanalyzed`、Gatekeeper 与阈值参数联动，当前 `79 / 79` 全通过。

3. **152 条跨 3 仓 4 轨实证打靶、高噪治理与误报修复（Task 034、035、037、038）**：
   - 在与 136 条历史样本零重叠的前提下，先完成 Batch 1（76 条）定标批跑，再扩抽 Batch 2（76 条）作为未见盲测集，合并形成 **152 条**跨 3 仓 4 轨语料（`netbox_random` 80 + `netbox_targeted` 24 + `defectdojo_drf` 28 + `saleor_non_drf` 20），`152 / 152 ok` 零崩溃。
   - 依据实证高噪定位默认禁用 `code.global_mutable_state`（可按需手选开启），并修复两处具体误报：`code.hardcoded_secret` 跳过测试路径夹具、`data.django_non_null_constraint_tightened` 排除 `ManyToManyField` 与 squashed migration。
   - 152 条语料总告警由 `1882`（29 规则）/ `955`（24 研究规则）降至 `394`（23 规则校准基线，相对 24 研究规则降噪 `58.7%`，相对 29 规则降噪 `79.1%`）。

4. **默认权重校准、稳健性审计与 23 条规则 `validated` 晋升（Task 035、037、038）**：
   - 4 套现代预设（`balanced`、`security_focus`、`framework_upgrade`、`daily_review`）告别过渡态全 0 权重，聚焦 23 条活跃研究规则；`balanced` 固化配置快照 `config.snapshot.v1`（阈值 `6 / 16`，`config_digest=f985c64093ce8ca9`）；`legacy_baseline` 保持 10 分基线向后兼容。
   - 在 152 条语料上完成分布形态检验（零膨胀右偏长尾，`Skewness = +4.067`）、样本外盲测（Batch 2 随机中高危 `4.5%`，靶向提升 `5.49×`；全集 `6.2%` vs `37.5%`，`6.0×` 提升，`z = 3.934`，`p = 8.4e-05`）、±1 随机权重扰动（10 次试验平均 Spearman `ρ = 0.9826`）及 Gatekeeper 单刀消融（`6 / 8` 独立净抬升，`8 / 8` 为真实生产破坏性迁移），最终维持 `keep_calibrated` 冻结权重。
   - 产出客观系统评估报告 [`system-evaluation-report.md`](../../evaluation/formal-v1.4/runs/v1.4-formal-scaleup/system-evaluation-report.md)，并将 23 条校准活跃规则由 `implemented` 晋升为 `validated`（`code.global_mutable_state` 保持 `implemented` 默认禁用）。

5. **冻结 NetBox 交互体验样本包（Task 036）**：
   - 修复 Web 首页冻结样本加载入口，随仓交付 48 条隔离真实 NetBox PR 压缩包 [`backend/data/netbox-samples/netbox-prs.jsonl.gz`](../../../backend/data/netbox-samples/README.md)，支持零外部 Git 仓库依赖的离线 Diff 查看、三态过滤、预设切换与阈值重跑体验。

---

## 二、 特别说明：Task 030 衔接性质

Task 030（`v1.3 阶段里程碑收工归档与文档对齐`）在性质上属于 v1.3.0 的收尾归档任务，但其执行跨越了 v1.3 与 v1.4 的交界。本次 v1.4.0 归档将 Task 030 连同本阶段的 Task 031–038 一并迁入本目录下的 `tasks/`，使仓库历史任务编号（`001`–`038`）保持完整连续的归档链条。

---

## 三、 归档任务索引（Task 030–038）

| 任务 | 标题 | 分支 | 状态 | 目标版本 |
| :---: | :--- | :--- | :---: | :---: |
| 030 | [v1.3 阶段里程碑收工归档与文档对齐](tasks/030-v13-milestone-closure.md) | `docs/030-v13-milestone-closure` | Accepted | v1.3.0 |
| 031 | [v1.4.0 正式实证评估协议、物理隔离校验与批量评估基础设施](tasks/031-formal-eval-pipeline.md) | `feat/031-formal-eval-pipeline` | Accepted | v1.4.0 |
| 032 | [v1.4.0 有效性证明方案设计与定性决策矩阵](tasks/032-v14-validation-strategy.md) | `docs/032-v14-validation-strategy` | Accepted | v1.4.0 |
| 033 | [v1.4.0 务实有效性方案修订、24 条规则三方规范对齐与端到端闭集黄金验证集](tasks/033-v14-validation-alignment-and-golden-benchmark.md) | `feat/033-v14-validation-alignment-and-golden-benchmark` | Accepted | v1.4.0 |
| 034 | [v1.4.0 评估管线对接 analyze_branches 与四轨隔离真实 PR 批跑体检](tasks/034-v14-empirical-batch-and-real-pr-trial.md) | `feat/034-v14-empirical-batch-and-real-pr-trial` | Accepted | v1.4.0 |
| 035 | [v1.4.0 高噪治理、四套预设权重校准、Gatekeeper 消融与 23 条规则 validated 晋升](tasks/035-v14-calibration-noise-governance-and-promotion.md) | `feat/035-v14-calibration-noise-governance-and-promotion` | Accepted | v1.4.0 |
| 036 | [v1.4.0 修复前端冻结 NetBox 样本入口与 48 条真实 PR 交互式体验样本包](tasks/036-v14-netbox-samples-experience.md) | `feat/036-v14-netbox-samples-experience` | Accepted | v1.4.0 |
| 037 | [v1.4.0 扩大四轨隔离实证至 152 条、分布与权重稳健性审计及系统客观评估报告](tasks/037-v14-scale-up-152-and-distribution-audit.md) | `exp/037-v14-scale-up-152-and-distribution-audit` | Accepted | v1.4.0 |
| 038 | [v1.4.0 修复硬编码凭据测试夹具误报与非空约束特殊迁移误报](tasks/038-fix-secret-test-and-nonnull-migration-fp.md) | `fix/038-fix-secret-test-and-nonnull-migration-fp` | Accepted | v1.4.0 |

归档任务原件见 [tasks/](tasks/) 子目录。
