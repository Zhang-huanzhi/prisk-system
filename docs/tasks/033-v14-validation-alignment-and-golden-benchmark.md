---
task_id: "033"
target_version: "v1.4.0"
title: "v1.4.0 务实有效性方案修订、24 条规则三方规范对齐与端到端闭集黄金验证集"
status: "Accepted"
branch: "feat/033-v14-validation-alignment-and-golden-benchmark"
date: "2026-11-30"
---

# Task 033：v1.4.0 务实有效性方案修订、24 条规则三方规范对齐与端到端闭集黄金验证集

## 1. 背景与目标

前序 Task 032 沉淀的 [ADR-0001](../adr/0001-v14-validation-strategy.md) 虽然完成了向 `v1.3.0` 动态引擎口径与 24 条研究规则边界的收敛，但在落地前复盘发现两处明显短板：
1. **方案过重且过度依赖 GitHub 弱标签**：将 `CHANGES_REQUESTED`、行内评论随机行重叠基线、`Revert`/`Fixes` 挖掘等弱标签体系作为核心支柱，复杂度高、噪声大且不易直接向读者讲清；
2. **规则三方漂移尚未彻底清零，缺少端到端闭集黄金集**：审计发现 `api.django_url_pattern_changed` 运行时 `severity`（`medium`）与卡片/登记册（`High`）不一致，`code.deep_control_flow` 运行时文案仍写“不是运行时配置”，且 `rule-registry.json` 与 16 张规则卡片仍残留 v1.1/v1.2 的过时表述（如“没有检测器”、“今天不会执行抬升”、“BROAD_HANDLER_NAMES 仍包含 Exception”及错别字）。

为此，本任务确立更朴素扎实的**四步务实有效性验证方案**，并落地前两步的纯本地工程基建：
- **修订方案与选定外部双对照仓**：新建 [ADR-0002](../adr/0002-v14-pragmatic-validation-plan.md)（替代 `ADR-0001`），暂不做 GitHub 弱标签，明确不追求证明“规则普遍常见”；保留 `saleor/saleor`（非 DRF 退避），正式选定 **`DefectDojo/django-DefectDojo`** 作为真实 Django + DRF 跨仓迁移对照仓；
- **24 条研究规则三方规范对齐 + 自动化守卫**：修正代码与文档/登记册偏差、补全权威危害依据，在 `test_rule_registry.py` 固化 JSON Schema 与三方一致性测试；
- **24 条研究规则端到端闭集黄金验证集**：构建走完整 `analyze_branches()` 双提交 Git 管线的黄金验证套件（覆盖全部 24 条规则的 `Hit / NotFound / Unanalyzed` 闭集、Gatekeeper 一票抬升与可配阈值联动），接入 `eval_cli golden-bench` 与 `unittest` 自动回归，并固化首份核验报告。

---

## 2. 范围与边界

### 做

- 新建 [ADR-0002](../adr/0002-v14-pragmatic-validation-plan.md)（`Accepted`，`Supersedes ADR-0001`），更新 [ADR-0001](../adr/0001-v14-validation-strategy.md) 状态与 [docs/adr/README.md](../adr/README.md)。
- 同步修订 [validation-strategy.md](../evaluation/formal-v1.4/validation-strategy.md)、[protocol.md](../evaluation/formal-v1.4/protocol.md)、[docs/evaluation/formal-v1.4/README.md](../evaluation/formal-v1.4/README.md)、[annotation-guide.md](../evaluation/formal-v1.4/annotation-guide.md) 与 [rule-responsibility-matrix.md](../rules/rule-responsibility-matrix.md) 为四步务实方案。
- 修正 `backend/prisk/domain/third_batch_detectors.py`（`api.django_url_pattern_changed` 严重度对齐 `high`）与 `backend/prisk/domain/code_smells.py`（`code.deep_control_flow` 运行时阈值文案对齐）。
- 清理 `backend/data/rules/rule-registry.json` 与受影响的规则卡片 `.md` 中的历史过时表述，补足 `code.mutable_default_argument` 与 `code.assert_in_production` 的权威依据，在 `backend/tests/services/test_rule_registry.py` 新增 JSON Schema 与三方一致性守卫测试。
- 新增 `backend/prisk/services/golden_benchmark.py`、`backend/tests/services/test_golden_benchmark.py` 并在 `backend/prisk/cli/eval_cli.py` 新增 `golden-bench` 子命令，实跑生成 `docs/evaluation/formal-v1.4/golden-benchmark-report.md` 与 `.json`。

### 不做

- 不在本任务中采集或计算 GitHub PR 弱标签（`CHANGES_REQUESTED`、行内评论对齐、`Revert`/`Fixes`）。
- 不在本任务中联网批量下载 NetBox / Saleor / DefectDojo 真实 PR 样本（留待 Task `034`）。
- 不更改 `DEFAULT_CONFIG` / `PRESETS` 数值权重或 `rule-registry.json` 规则生命周期（24 条研究规则保持 `implemented`，5 条 `draft` 保持不变，治噪与权重校准留待 Task `035`）。

---

## 3. 技术方案与契约设计

### 3.1 四步务实有效性闭环与双层外部对照仓（`ADR-0002`）

1. **第 1 步（Task `033`）**：规则规范自检 + 权威依据核查 + 卡片/登记册/运行时代码三方对齐；
2. **第 2 步（Task `033`）**：24 条规则端到端闭集黄金验证集（走完整 `analyze_branches()`，逐条核验 `Hit / NotFound / Unanalyzed`、Gatekeeper 与可配阈值）；
3. **第 3 步（Task `034`）**：`eval_cli` 对齐 `stage08.branch-report.v1`，在隔离后的 NetBox 随机/靶向集及双外部仓批跑，产出三态体检表与真实 `Hit` 切片透明审阅清单；
4. **第 4 步（Task `035`）**：高噪治理、24 规则推荐权重校准（固化 `config_digest`）、多配置对照与 `validated` 晋升。

外部对照仓双层选型：
- **非 DRF 退避与通用规则对照**：`saleor/saleor`（Django + GraphQL-only）；
- **真实 DRF 跨仓迁移对照**：`DefectDojo/django-DefectDojo`（5,300+ Stars，与 NetBox 零血缘重叠；原生 DRF 覆盖密集：`ModelViewSet` 28 处、`ModelSerializer` 36 处、`permission_classes` 36 处、`@action` 21 处）。

### 3.2 三方规范对齐守卫（`RuleContractAlignmentTests`）

在 `backend/tests/services/test_rule_registry.py` 中新增自动化守卫：
- 纯 Python 校验 `rule-registry.json` 严格满足 `docs/schemas/rule-metadata.schema.json` 的必填项、枚举、正则与 `additionalProperties: false`；
- 校验 24 条 `implemented` 规则与 `RULE_CATALOG`（扣除 5 条 `historical_baseline`）集合 1:1 相等；
- 校验 24 条规则的 `severity` 与 `gatekeeper` 在运行时代码、`rule-registry.json`、卡片 `.md` 三方完全一致；
- 校验 24 条规则权威引用数 >= 2 且无过时矛盾词。

### 3.3 端到端闭集黄金验证集（`prisk.golden-benchmark.v1`）

- 在单个临时 Git 仓库中通过单次 `git fast-import` 批量构造相互完全隔离的真实 `(base_sha, head_sha)` 双提交对，并并发调用真实 `analyze_branches(..., refresh=True)` 检验 `stage08.branch-report.v1` 输出；
- 共包含 **76 条端到端用例**：
  - 24 条 `implemented` 规则 × 3 类闭集用例（`positive` 必 `Hit` 且带非空证据、`negative` 必 `NotFound`、`unanalyzed` 必 `Unanalyzed` 且命中预期原因码）= 72 条；
  - 2 条 Gatekeeper 专项用例（低分配置下 `data.django_destructive_migration` 与 `auth.drf_permission_policy_downgrade` 抬升至 `high`）；
  - 2 条运行时阈值联动用例（`code.deep_control_flow` 调 `max_depth=6` 与 `code.hardcoded_secret` 调 `min_length=16`）。

---

## 4. 交付物与改动清单

| 文件路径 | 变更类型 | 说明 |
| :--- | :---: | :--- |
| `docs/adr/0002-v14-pragmatic-validation-plan.md` | 新增 | **ADR-0002**：固化四步务实有效性方案、暂不做 GitHub 弱标签及 `saleor/saleor` + `DefectDojo/django-DefectDojo` 双外部仓选型 |
| `docs/adr/0001-v14-validation-strategy.md` | 修改 | 状态更新为 `Superseded by ADR-0002` |
| `docs/adr/README.md` | 修改 | 索引 `ADR-0002` 并更新 `ADR-0001` 状态 |
| `docs/evaluation/formal-v1.4/validation-strategy.md` | 修改 | 重写为清晰的四步务实方案文档 |
| `docs/evaluation/formal-v1.4/protocol.md` | 修改 | 对齐 `ADR-0002`、写入 `DefectDojo/django-DefectDojo` 对照仓与移除弱标签依赖 |
| `docs/evaluation/formal-v1.4/README.md` | 修改 | 更新目录说明与 `eval_cli golden-bench` 常用命令 |
| `docs/evaluation/formal-v1.4/annotation-guide.md` | 修改 | 对齐 `ADR-0002`，明确用于真实 `Hit` 切片透明审阅 |
| `docs/rules/rule-responsibility-matrix.md` | 修改 | 对齐 `ADR-0002` 举证责任与外部双仓验证口径 |
| `backend/prisk/domain/third_batch_detectors.py` | 修改 | 修正 `api.django_url_pattern_changed` 运行时严重度为 `high` |
| `backend/prisk/domain/code_smells.py` | 修改 | 更新 `code.deep_control_flow` 运行时阈值描述 |
| `backend/data/rules/rule-registry.json` | 修改 | 清理 24 条 `implemented` 规则过时表述并补全权威依据 |
| `docs/rules/catalog/**/*.md`（6 张卡片） | 修改 | 清理 `code.bare_exception`、`code.assert_in_production`、`code.mutable_default_argument`、`api.django_url_pattern_changed`、`auth.drf_permission_policy_downgrade`、`data.django_destructive_migration` 过时描述并补全权威引用 |
| `backend/tests/services/test_rule_registry.py` | 修改 | 新增 JSON Schema 校验与三方规范一致性守卫测试 |
| `backend/prisk/services/golden_benchmark.py` | 新增 | 24 条规则 76 用例端到端闭集黄金验证引擎与 Markdown 报告渲染器 |
| `backend/prisk/cli/eval_cli.py` | 修改 | 新增 `golden-bench` 子命令 |
| `backend/tests/services/test_golden_benchmark.py` | 新增 | 黄金验证集自动化回归测试 |
| `docs/evaluation/formal-v1.4/golden-benchmark-report.md` / `.json` | 新增 | 首份 24 条规则端到端闭集黄金验证报告快照 |
| `docs/tasks/033-v14-validation-alignment-and-golden-benchmark.md` | 新增 | Task 033 任务记录 |
| `docs/tasks/README.md`、`docs/tasks/v1.4-entry.md` | 修改 | 登记 Task 033 并推进下一可用编号至 `034` |

---

## 5. 验证与验收

- **端到端闭集黄金验证集**：
  `$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench --json-output docs/evaluation/formal-v1.4/golden-benchmark-report.json --markdown-output docs/evaluation/formal-v1.4/golden-benchmark-report.md`
  退出码 `0`；覆盖全部 **24** 条研究规则，**76 / 76** 用例通过（通过率 `100.0%`，耗时 `18.1s`），产出固化报告 [`golden-benchmark-report.md`](../evaluation/formal-v1.4/golden-benchmark-report.md) 与 [`golden-benchmark-report.json`](../evaluation/formal-v1.4/golden-benchmark-report.json)。
- **136 条历史排除清单一致性校验**：
  `$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli sync-exclusion --check`
  退出码 `0`（136 条去重 PR，`cross_source_overlap: {}`）。
- **后端全量单元测试（含新增三方规范守卫与黄金验证集测试）**：
  `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend`
  退出码 `0`，**226 / 226** 项全部通过（`OK`）。
- **前端工程基线**：
  `npm --prefix frontend run lint` 与 `npm --prefix frontend run typecheck` 均退出码 `0`。
- **格式与链接规范**：
  `git diff --check` 退出码 `0`；全部改动 Markdown 文档站内相对链接零断链。

---

## 6. 已知限制与残余风险

1. 端到端闭集黄金验证集证明的是“检测器严格按照规则卡片合同与闭集边界运行”，不替代真实开源项目中的噪点体检与权重校准（由 Task `034`–`035` 承接）。
2. `eval_cli aggregate` 与 `compare-presets` 尚未切换到直接消费 `analyze_branches` 产出的 `stage08.branch-report.v1`，将在 Task `034` 随真实 PR 采跑一并完成适配。
