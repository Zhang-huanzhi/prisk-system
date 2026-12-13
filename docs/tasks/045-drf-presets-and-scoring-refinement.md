---
task_id: "045"
target_version: "v2.0.0"
title: "DRF 场景预设重塑与评分标尺优化"
status: "Accepted"
branch: "feat/045-drf-presets-and-scoring-refinement"
date: "2026-12-13"
---

# 045：DRF 场景预设重塑与评分标尺优化

## 1. 背景与目标

Task `044` 将活跃规则库由 `24` 条扩容至 `36` 条并恢复 `code.global_mutable_state` 默认启用后，原有预设体系与线性占比百分制暴露出三类工程可用性瓶颈：

1. **预设名不副实且缺乏子集区分度**：`framework_upgrade` 实际权重聚焦数据迁移与 API 兼容，与 Django/DRF 版本升级无关；4 套预设的 `enabled_rules` 完全相同（均为 `36/36` 全开），导致在 152 条真实隔离 PR 上 `balanced` 与 `framework_upgrade` 仅 `2.6%` 发生分级差异（平均分差 `0.43` 分），切换场景预设几乎难以感知变化。
2. **线性总分占比公式导致分数严重拥堵**：原公式 `round(100 * earned / maximum)` 将分母绑死为全部已启用规则的权重和（扩容后 `maximum_points = 120`），使得 152 条真实 PR 中 **`96.1%` 挤在 `0–7` 分**、命中单条 `w=5` 高危/Gatekeeper 规则仅得 `4/100`、`w=2` 与 `w=3` 四舍五入后量化塌缩为同分，且一旦对预设做规则子集裁剪，还会引发“禁用无关规则反致得分翻倍”的跨预设漂移。
3. **Gatekeeper 与历史文案残余**：`gatekeeper.py` 结构侧扫描未按 `enabled_rules` 过滤，存在“已禁用规则仍被结构扫描幽灵抬升”的隐患；`backend/data/rules/rule-registry.json`（6 处）与活跃文档仍残留旧 `legacy_baseline` 文案，前端多个组件与 OpenAPI 摘要仍硬编码旧 `23/24 条规则` 与 `高噪默认关闭` 徽标。

本任务目标：
- 彻底废除 `framework_upgrade`（并清理 `rule-registry.json` 与活跃文档中的 `legacy_baseline` 残余文案），重塑 **4 套在启用规则子集、权重侧重与分级阈值上真正拉开差距的 DRF 场景预设**（`balanced` / `security_focus` / `release_migration` / `daily_review`）；
- 引入分母无关的**固定锚点指数饱和百分制**（`exp_saturation_v1`，锚点 `k=12`），消除 `0–7` 分压扁违和感与跨预设分母漂移，并将分级阈值重校准至自然区间；
- 修复 `gatekeeper.py` 结构扫描严格遵循 `enabled_rules` 集合，同步升级 FastAPI OpenAPI 契约、CLI 输出、Markdown/JSON 报告导出、离线评估配置、前端工作台 UI 与自动化测试守卫。

## 2. 范围与边界

### 纳入范围

- 重构 `backend/prisk/domain/scoring/`（`config.py`、`scorer.py`、`gatekeeper.py`、`report_export.py`、`__init__.py`）；
- 同步 FastAPI Pydantic 契约与元数据（`schemas.py`、`app.py`、`routers/config.py`）、`docs/schemas/openapi-v1.json` 与 `frontend/src/types/generated/openapi.ts`；
- 更新开发者 CLI（`check_cli.py`）、离线评估模块（`evaluation/metrics.py`）与规则登记册文案（`backend/data/rules/rule-registry.json`）；
- 更新前端工作台组件（`PresetGrid.tsx`、`PolicyTab.tsx`、`OverviewTab.tsx`、`ReviewSidebar.tsx`、`ThresholdsSidebar.tsx`、`RuleWeightsMatrix.tsx`、`RulesTab.tsx`、`WelcomeLauncher.tsx`）；
- 扩展单元测试与架构防回流守卫，并同步更新活跃文档。

### 不做事项（技术边界）

- 不改动 36 条活跃规则的 AST/Diff 检测逻辑、三态判定语义与规则 ID；
- 不修改已冻结的 `docs/versions/` 归档、`docs/evaluation/formal-v1.4/` 历史实验产出与 `backend/data/netbox-samples/netbox-prs.jsonl.gz` 离线样本包；
- 保持 `score` 为 `0..100` 整数、`thresholds` 为 `0 <= medium < high <= 100` 且 `score_basis` 保留 `earned_points` 与 `maximum_points` 字段，不破坏既有 API 消费端兼容性。

## 3. 技术方案与契约设计

### 四套 DRF 场景预设矩阵

| 预设 ID | 名称 | 启用规则数 | 核心启用子集与裁剪边界 | 分级阈值 (`med/high`) | 规则参数覆盖 |
| :--- | :--- | :---: | :--- | :---: | :--- |
| `balanced`（默认） | 均衡全量基线 | `36 / 36` | 全 6 域 36 条规则全量启用，均衡权衡安全、迁移、API 与代码健康度 | `30 / 65` | `max_depth=4, min_length=8` |
| `security_focus` | DRF 安全与鉴权专项 | `18 / 36` | 仅启用 `auth(7) + config(2) + api安全(2) + data(1: raw_sql) + code安全(6)`；关闭迁移、常规路由、代码风格与测试协同 | `25 / 55` | `max_depth=4, min_length=6` |
| `release_migration` | 发布兼容与迁移护航 | `16 / 36` | 仅启用 `data(8) + api(6) + config(2)`；关闭所有 `code.*`、`workflow.*` 与视图级 `auth.*`，聚焦发布破坏性变更 | `30 / 60` | `max_depth=4, min_length=8` |
| `daily_review` | 日常研发与代码健康 | `20 / 36` | 启用 `code(12) + workflow(1) + 高频 DRF/Django 研发陷阱(7)`；关闭重型运维迁移、全局 settings 与细粒度公开参数变更 | `35 / 65` | `max_depth=3, min_length=8` |

### 指数饱和评分标尺（`exp_saturation_v1`）

- 评分公式：当 `maximum_points <= 0` 或 `earned_points <= 0` 时返回 `0`；否则：
  $$\text{score} = \min\!\left(100,\; \text{round}\!\left(100 \times \left(1 - e^{-\text{earned\_points} / 12}\right)\right)\right)$$
- 关键性质：
  - **单调无塌缩**：`earned_points = 0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 20, 24` 依次映射为 `0, 8, 15, 22, 28, 34, 39, 49, 57, 63, 81, 86`，消除 `w=2` 与 `w=3` 同分塌缩，同时保留重型 PR 上界区分度（无过早硬封顶）；
  - **跨预设分母不变性**：得分仅由累计命中权重决定，在 36 规则全量预设与 16–20 规则专项子集预设间切换时，相同命中规则与权重的得分完全稳定；
  - **Gatekeeper 严格受 `enabled_rules` 约束**：`apply_gatekeeper_lift` 接收 `enabled_rules` 并同时过滤 Finding 与结构侧 `structural_gatekeeper_hits`，禁用规则不再触发幽灵抬升；
  - **契约透明性**：`score_basis` 新增 `scoring_model="exp_saturation_v1"` 与 `saturation_anchor=12`，同步写入 `ScoreBasisModel`、OpenAPI 契约、CLI 输出、Markdown 报告与前端工作台。

## 4. 交付物与改动清单

### 改动文件

- **领域评分、预设与报告**：
  - `backend/prisk/domain/scoring/config.py`、`scorer.py`、`gatekeeper.py`、`report_export.py`、`__init__.py`
- **API 契约、CLI、离线评估与规则资产**：
  - `backend/prisk/adapters/api/schemas.py`、`app.py`、`routers/config.py`
  - `backend/prisk/cli/check_cli.py`
  - `backend/prisk/evaluation/metrics.py`
  - `backend/data/rules/rule-registry.json`（清理 6 处过时 `legacy_baseline` 文案）
  - `docs/schemas/openapi-v1.json`
- **前端工作台与生成类型**：
  - `frontend/src/types/generated/openapi.ts`
  - `frontend/src/components/policy/PresetGrid.tsx`、`PolicyTab.tsx`、`ThresholdsSidebar.tsx`、`RuleWeightsMatrix.tsx`
  - `frontend/src/components/overview/OverviewTab.tsx`、`layout/ReviewSidebar.tsx`、`rules/RulesTab.tsx`、`source/WelcomeLauncher.tsx`
- **测试与文档**：
  - `backend/tests/domain/scoring/test_config_and_export.py`、`backend/tests/domain/test_architecture_boundaries.py`、`backend/tests/services/test_sample_service.py`、`backend/tests/api/test_fastapi_routes.py`、`backend/tests/cli/test_developer_cli.py`
  - `README.md`、`backend/data/netbox-samples/README.md`、`docs/architecture.md`、`docs/tasks/README.md`、`docs/rules/rule-responsibility-matrix.md`、`docs/tasks/045-drf-presets-and-scoring-refinement.md`

## 5. 验证与验收

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 255 tests` — **OK**（0 失败，0 错误） |
| 36 条活跃规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **118 / 118**（`rules_covered: 36`, `pass_rate: 1.0`, `all_passed: true`） |
| OpenAPI 契约一致性检查 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | **通过** |
| 前端 OpenAPI TypeScript 契约检查 | `npm --prefix frontend run check:types` | **通过** |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

### 实证分布与预设区分度抽检（48 条冻结样本 & 152 条隔离 PR）

- **152 条隔离 PR（`balanced`）**：分流结果保持 `Low 127 / Med 17 / High 8`（靶向提升 `3.03×`），得分分布由旧版 `0..20（96.1% 挤在 0–7 分，P90=5）` 展开为 **`0..86（中位数 8，非零中位数 15，P90=39，Max=86）`**。
- **48 条 NetBox 样本（`balanced`）**：分流结果保持 `Low 36 / Med 6 / High 6`（靶向提升 `4.20×`），得分分布由 `0..20（P90=9）` 展开为 **`0..86（中位数 8，非零中位数 18.5，P90=60，Max=86）`**。
- **跨预设两两区分度**：4 套预设（`36 / 18 / 16 / 20` 规则）两两分级差异由旧版 `2.1%–18.8%`（平均分差 `0.43–1.96`）提升至 **`7.9%–25.0%`**（152 PR）与 **`10.4%–33.3%`**（48 样本），平均分差提升至 **`6.3–18.9` 分**。

## 6. 已知限制与残余风险

- **离线体验样本基线边界**：`backend/data/netbox-samples/netbox-prs.jsonl.gz` 保留 `v1.4.0` 预录的 24 条规则原始命中，因此 `security_focus` 等专项预设在冻结样本上仅基于预录子集实时重算；本地 Git 分支审计与 `prisk check` 完整执行 36 条活跃规则及对应的子集预设。
- **饱和锚点常数化假设**：当前 `SATURATION_ANCHOR = 12` 针对 0–5 权重刻度与 36 规则启发式体系校准并固化于 `exp_saturation_v1`，暂未作为独立运行时覆盖参数暴露，确保不同配置快照的分数刻度具备统一可比性。
