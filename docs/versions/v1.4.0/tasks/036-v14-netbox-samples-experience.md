---
task_id: "036"
target_version: "v1.4.0"
title: "v1.4.0 修复前端冻结 NetBox 样本入口与 48 条真实 PR 交互式体验样本包"
status: "Accepted"
branch: "feat/036-v14-netbox-samples-experience"
date: "2026-12-01"
---

# Task 036：v1.4.0 修复前端冻结 NetBox 样本入口与 48 条真实 PR 交互式体验样本包

## 1. 背景与目标

前序 Task `034`–`035` 已完成 76 条四轨隔离真实 PR 实证打靶、高噪规则治理、4 套现代预设 23 规则校准与 23 条规则 `validated` 晋升。然而，Web 工作台首页的 **「加载冻结 NetBox 样本」** 按钮此前仍存在四项断点，导致一般用户无法直接开箱体验校准效果：

1. 前端 [dashboard.tsx](../../frontend/src/components/dashboard.tsx) 硬编码了 `loadPr(226, "overview")`，而默认后端仅读取 `backend/data/demo/` 中 1 条合成样本 `pr_number: 12`，点击按钮直接触发 HTTP 404；
2. 既有 `backend/data/frozen-netbox/` 为 v1.0.0 旧版 120 条样本（116 MB 且 gitignored，缺少三态 `rule_outcomes` 与 24 条研究规则结果）；
3. 前端 `initialConfig` 与未传配置时的默认行为仍停留在旧 `legacy_baseline`（24 条研究规则权重全 `0`、阈值 `30/65`），而非 Task `035` 校准后的 `balanced` 预设；
4. PR 样本抽屉缺少每条 PR 的打分、Gatekeeper 一票抬升标识、队列标签与抽屉内实时预设重排能力。

本任务目标：构建随仓跟踪、带完整行级 Diff 与 29 规则原始命中的 **48 条真实 NetBox PR 样本包**，落地 `SampleBundleData` 服务与 HTTP API 扩展，彻底修复前端入口并将默认配置与样本体验对齐至 v1.4 校准体系。

## 2. 范围与边界

### 纳入范围

- **样本打包工具链**：
  - `backend/prisk/paths.py` 新增 `netbox_samples_path()`；
  - `backend/prisk/services/evaluation_service.py` 与 `backend/prisk/cli/eval_cli.py` 新增 `build_sample_bundle()` 与 `eval_cli build-samples` 子命令；
  - 基于 `v1.4-formal` 严格隔离的 48 条真实 NetBox PR（`netbox-track-a.jsonl` 36 条 + `netbox-track-b.jsonl` 12 条）生成并随仓提交 `backend/data/netbox-samples/netbox-prs.jsonl.gz` 与 `README.md`。
- **后端样本服务与 HTTP API**：
  - 新增 `backend/prisk/services/sample_service.py`（`SampleBundleData`），默认采用 Task `035` 校准后的 `balanced` 预设（23 条活跃研究规则、`6/16` 阈值），同时支持 Tier 2 实时调权/预设切换与 Tier 1 `rule_thresholds` 动态重评；
  - 扩展 `backend/prisk/adapters/http_server.py` 默认启动自动加载 48 条 NetBox 样本包（显式传 `--stage03..05` 时仍兼容 `DemoData`），并支持 `GET /api/dataset?preset=...` 与 `GET /api/pr/<id>?preset=...`。
- **前端入口修复与交互升级**：
  - 修复 `dashboard.tsx` 硬编码 `#226` 404 问题，动态加载 `default_pr_number` 并新增「浏览全部打分列表」入口；
  - 对齐 `initialConfig` 及本地分支分析默认配置至 Task `035` 校准 `balanced` 预设；
  - 升级 PR 样本抽屉：展示每条 PR 的 `score/100`、风险等级、Gatekeeper `一票抬升`、队列标签（`靶向高危` / `随机抽样`），支持抽屉内切换 5 套预设实时重排 48 条 PR。

### 不做事项（技术边界）

- 不修改或删除 `backend/data/demo/`（PR `#12`）与 `DemoData` 既有默认契约，保障历史单元与集成测试零破坏；
- 不修改规则检测逻辑、权重数值或 `rule-registry.json` 生命周期；
- 暂不将 `Saleor` / `DefectDojo` 外部对照仓样本混入本次 NetBox 体验包（样本包聚焦 48 条 NetBox PR）。

## 3. 技术方案与契约设计

### 核心方案

1. **全量 29 规则原始采集 + 运行时按配置动态重算**：
   - `eval_cli build-samples` 走 Task `035` 修复后的 `analyze_branches`（含多文件 `(file_path, node_id)` 隔离索引与 `unittests/` 目录识别），内部启用全部 29 条规则记录 `all_findings` 与 `all_rule_outcomes`，保留单文件上限 600 行的 `files[].hunks` 与仅含 `control_flow` / `literal_binding` 节点的轻量 `threshold_stage04`，以最高压缩级写入 `.jsonl.gz` 随仓交付。
2. **两级实时重算（Tier 2 + Tier 1）**：
   - 切换 5 套预设、微调权重、开关单条规则（含手动开启高噪规则 `code.global_mutable_state`）→ `SampleBundleData` 执行 `stage07_rescore_only`（毫秒级过滤与重算，含 Gatekeeper 一票抬升）；
   - 调整 `code.deep_control_flow.max_depth` 或 `code.hardcoded_secret.min_length` → 基于内嵌 `threshold_stage04` 执行 `stage05_rules_rerun` 实时重评受影响规则并合并终态。
3. **默认体验对齐与抽屉重排**：
   - `SampleBundleData.dataset(config)` 按 `High → Medium → Low`、分值降序排序，暴露 `default_pr_number`（首选 `#9615`）、`sample_source: "netbox-v1.4"` 与队列计数；
   - 前端 `ProjectPicker` 动态展示内置样本分层统计，抽屉切换预设即通过 `GET /api/dataset?preset=...` 刷新全部 48 条 PR 分数与排序并同步当前打开的 PR。

### 契约与兼容性

- **阶段 Schema 与接口**：新增样本包 Schema `prisk.sample-bundle.v1`；`/api/dataset` 保持 `stage06.dataset.v2` 并向后兼容地新增 `sample_source`、`default_preset`、`default_pr_number`、`cohort`、`gatekeeper_lift` 字段；`/api/pr/<id>` 与 `/api/analyze` 保持 `stage07.report.v2`。
- **CLI 与测试向后兼容**：`http_server.build_parser()` 原有 `--stage03` / `--stage04` / `--stage05` 默认路径与 `DemoData` 接口完全不变，`test_cli_defaults.py` 等既有测试零改动通过。

## 4. 交付物与改动清单

### 改动文件

- **后端源码实现**：
  - [`backend/prisk/paths.py`](../../backend/prisk/paths.py)：新增 `netbox_samples_path()`。
  - [`backend/prisk/services/evaluation_service.py`](../../backend/prisk/services/evaluation_service.py)、[`backend/prisk/cli/eval_cli.py`](../../backend/prisk/cli/eval_cli.py)：新增 `build_sample_bundle()` 与 `eval_cli build-samples`。
  - [`backend/prisk/services/sample_service.py`](../../backend/prisk/services/sample_service.py)：新增 `SampleBundleData` 交互式冻结样本服务。
  - [`backend/prisk/services/demo_service.py`](../../backend/prisk/services/demo_service.py)：`DemoData.dataset()` 兼容可选 `config` 与 `default_pr_number`。
  - [`backend/prisk/adapters/http_server.py`](../../backend/prisk/adapters/http_server.py)：新增 `--samples` 参数、默认自动加载 48 条 NetBox 样本包及 `?preset=` 查询支持。
- **样本资产**：
  - [`backend/data/netbox-samples/netbox-prs.jsonl.gz`](../../backend/data/netbox-samples/netbox-prs.jsonl.gz) 与 [`README.md`](../../backend/data/netbox-samples/README.md)：48 条真实冻结 NetBox PR 交互样本包。
- **前端源码同步**：
  - [`frontend/src/components/dashboard.tsx`](../../frontend/src/components/dashboard.tsx)、[`frontend/src/app/globals.css`](../../frontend/src/app/globals.css)：修复样本入口 404、对齐 `balanced` 默认预设、升级 48 PR 打分抽屉与预设实时重排。
- **测试与任务文档**：
  - [`backend/tests/services/test_sample_service.py`](../../backend/tests/services/test_sample_service.py)、[`backend/tests/cli/test_eval_cli.py`](../../backend/tests/cli/test_eval_cli.py)。
  - [`docs/tasks/036-v14-netbox-samples-experience.md`](036-v14-netbox-samples-experience.md)、[`docs/tasks/README.md`](README.md)、[`docs/tasks/v1.4-entry.md`](v1.4-entry.md)。

## 5. 验证与验收

### 验收要点

- `backend/data/netbox-samples/netbox-prs.jsonl.gz` 完整收录 48 条隔离 NetBox PR（`36` 随机 + `12` 靶向），校准 `balanced` 下呈现 `6 优先 / 3 建议 / 39 常规`、6 条 Gatekeeper 抬升且全量含行级 Diff 与 `recorded` 三态终态。
- `SampleBundleData` 支持 Tier 2 预设/权重/单规则开关实时重算与 Tier 1 `max_depth`/`min_length` 阈值重跑。
- 前端首页点击「加载冻结 NetBox 样本」不再 404，直接进入高危代表 PR `#9615` 并支持行级 Diff 定位与 48 条 PR 抽屉实时预设重排。

### 执行检查

- **样本包构建**：`$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli build-samples docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-a.jsonl docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-b.jsonl --output backend/data/netbox-samples/netbox-prs.jsonl.gz` → **`48 / 48 ok`（`0 error`），体积 `1784.5 KB`，耗时 `756.05s`**（校准 `balanced`: `6 High / 3 Medium / 39 Low`；`security_focus`: `6 / 1 / 41`；`framework_upgrade`: `6 / 6 / 36`；`daily_review`: `6 / 2 / 40`；`legacy_baseline`: `7 / 16 / 25`）
- **排除清单同步校验**：`$env:PYTHONPATH="backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli sync-exclusion --check` → `136` 条同步、重叠 `0`（`exit 0`）
- **后端全量测试**：`backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` → **`Ran 234 tests — OK`**（含 76/76 端到端闭集黄金验证、新增 `test_sample_service.py` 4 项与 `build-samples` CLI 测试，`exit 0`）
- **前端检查**：`npm --prefix frontend run lint`（`exit 0`）、`npm --prefix frontend run typecheck`（`exit 0`）、`npm --prefix frontend run build`（`exit 0`）
- **格式与链接检查**：`git diff --check`（`exit 0`），改动文档相对链接核验 `0` 断链

## 6. 已知限制与残余风险

- **超大单文件 Diff 截断**：为控制随仓包体与前端渲染流畅度，样本包对单文件超过 600 行的 Diff Hunk 执行截断保留（完整规则分析仍基于全量原始源码运行，不影响命中与评分准确性）。
- **静态样本包仅覆盖 NetBox 主仓 48 条 PR**：如需审查任意本地仓库分支或外部对照仓，用户仍可通过首页「本地仓库绝对路径」实时执行 `analyze_branches`。
