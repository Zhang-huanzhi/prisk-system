# Prisk v2.2 公开 FastAPI 开源仓实证评估协议（`protocol.md`）

## 1. 评估目标与边界

本轮实证围绕 Prisk `v2.2.0` 的五项核心工程与研究假设展开量化检验：

1. **零配置栈识别与零误启用**：在无 `.prisk.toml` 手工配置的前提下，检验 `StackDetector` 对传统根仓库（`pyproject.toml` / `requirements-base.txt`）与前后端 Monorepo（`server/pyproject.toml` 深度 1）的自动识别准确率，并硬核验 `django` / `drf` 规则进入 `rule_outcomes` 的次数严格为 `0`；
2. **四层状态守恒与未覆盖依赖披露**：逐 PR 核验 `57 == active_pack_rules + excluded_by_stack`、`active_pack_rules == enabled + disabled` 与 `enabled == hit + not_found + unanalyzed`，并检查 `detected_unsupported_deps` 是否诚实列出暂无规则包的运行时依赖；
3. **21 条 FastAPI 生态新规则真实体检与机械误报收敛**：在 180 条无偏随机 PR 与 60 条靶向高危 PR（共 240 PR）上观测自然触发率与告警质量，全量审阅真实命中代码切片，针对明确机械误报在对应规则包内实施定向 AST 收敛（核心引擎与评分模块 6 文件保持 0 行改动）并全量复跑验证；对抽样池自然 0 命中的稀缺新规则开展独立主干历史存在性探测，按真阳性切片审慎晋升 `validated`；
4. **先验权重分布与 4 套场景预设区分度**：新规则严格沿用 `default_weight_by_severity` 先验权重与 `exp_saturation_v1`（`k=12`，`30/65` 阈值），**不以拟合 DRF 分布为目标反向调权**，核验分布右偏展开、Gatekeeper 独立净抬升及 4 套预设在 FastAPI 激活栈上的两两区分度；
5. **跨范式通用层复用与盲区结构对照**：只读载入冻结的 [`formal-v2.0`](../formal-v2.0/README.md)（DRF 240 PR）批跑报告，对比 `python`（12 条）+ `workflow`（1 条）通用层命中率、`Unanalyzed` 原因构成及 `framework_resolution` 跨文件基类追踪表现。

## 2. 公开三仓组合与双轨抽样设计（目标 240 PR，与 DRF 基线对称）

| 仓库 (`repo`) | 许可证 | 架构代表性 | 评估角色 | 无偏随机 (`track_a_random`) | 靶向高危 (`track_b_targeted`) | 合计 |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **`Netflix/dispatch`** | Apache-2.0 | 经典领域模块化 FastAPI 根仓库（根 `pyproject.toml` / `requirements-base.txt`、`revisions/{tenant,core}/versions/`） | Task 063 收敛集 | **45** | **15** | **60** |
| **`polarsource/polar`** | Apache-2.0 | 现代前后端 Monorepo（`server/pyproject.toml` 深度 1、SQLAlchemy 2.0 + `migrations/versions/` + `Annotated` 鉴权） | Task 063 收敛集 | **45** | **15** | **60** |
| **`mealie-recipes/mealie`** | AGPL-3.0 *(只读外部统计)* | 全栈消费级 FastAPI Web 应用（根 `pyproject.toml` + 标准 `mealie/alembic/versions/` + SQLAlchemy 2.0 + Pydantic v2 + `pydantic-settings`） | Task 064 样本外盲测 → 统一 240 PR | **90** | **30** | **120** |
| **合计** | — | **3 个活跃开源 FastAPI 全栈应用仓（覆盖全部 3 类 Alembic 路径）** | 120 收敛 + 120 盲测 | **180** | **60** | **240** |

> 选型核验说明：开工预检确认蓝图初拟示例 `fastapi/full-stack-fastapi-template` 已转向 `SQLModel`（非 `v2.2.0` 覆盖范围）且模板仓真实业务 PR 密度偏低，故按蓝图“活跃度 + 完整 4 包显式依赖 + 合并 PR ≥ 100”标准定选 `Netflix/dispatch` 与 `polarsource/polar`。

### 纳入与隔离红线

1. **纳入标准**：已合并 PR（`is:pr is:merged`）、至少改动 1 个 `.py` 文件、排除 Bot（Dependabot/Renovate/GitHub Actions）与 `Release ` 合并单、具备合法 40 位 SHA 与 `merge_commit_sha`、单 PR 变更文件数 `<= 80`；
2. **跨轨道物理隔离**：每仓 `track_b_targeted` 抽样时通过 `--exclude-from` 严格排除本仓 `track_a_random` 已入选 PR，杜绝随机集与靶向集重叠；
3. **跨版本与案例物理隔离**：本目录不修改已冻结的 `formal-v2.0/` 与 `docs/versions/`；自有项目 `eiheizone` 试跑独立写入 `dogfooding/eiheizone-case-study.md`，绝不计入本协议公开 240 PR 统计口径。

### 分层与靶向参数

- **确定性种子**：`seed = 20261228`；
- **`Netflix/dispatch` 时间窗**：
  - `track_a_random`（7 窗覆盖 2022–2025，规避 Dependabot 高占比挤压）：`2022-01-01..2022-06-30`、`2022-07-01..2022-12-31`、`2023-01-01..2023-06-30`、`2023-07-01..2023-12-31`、`2024-01-01..2024-06-30`、`2024-07-01..2024-12-31`、`2025-01-01..2025-12-31`；
  - `track_b_targeted`（4 窗）：`2022-01-01..2022-12-31`、`2023-01-01..2023-12-31`、`2024-01-01..2024-12-31`、`2025-01-01..2025-12-31`；
- **`polarsource/polar` 时间窗（4 窗覆盖 2023-06 至 2026-12）**：`2023-06-01..2024-03-31`、`2024-04-01..2025-01-31`、`2025-02-01..2025-11-30`、`2025-12-01..2026-12-28`；
- **`mealie-recipes/mealie` 时间窗（覆盖 2024–2026）**：
  - `track_a_random`（90 PR：`seed=20261228` 6 个半年窗 60 条 + `seed=20261229` 6 个二/四季度窗排除前集补充 30 条，全部合并去重校验）；
  - `track_b_targeted`（30 PR：`seed=20261228`，3 个年度窗 `2024-01-01..2024-12-31`、`2025-01-01..2025-12-31`、`2026-01-01..2026-12-28`，严格排除 Track A）；
- **靶向检索词（5 项统一跨仓口径）**：`alembic`、`migration`、`Depends`、`response_model`、`nullable`。

## 3. 执行、零介入盲测、定向收敛与复现口径

- **零介入样本外盲测红线（Task 064）**：针对 `mealie-recipes/mealie` 120 PR，先在未修改 Task `063` 任何规则代码的冻结基线上运行 `eval_cli run-batch --no-resume` 与 `eval_cli v22-report`，结果永久固化于 `runs/v2.2-mealie-heldout/` 绝不覆写；仅在审阅盲测切片并完成通用包级增强后，另行在 `runs/v2.2-public-3repo-240/` 产出 3 仓 240 PR 统一报告并保留盲测前后对照；

- 全部 240 条 PR（含首轮双仓 120 PR 收敛与第三仓 120 PR 盲测）在本地临时目录（不纳入 Git）的完整 `--bare` 克隆仓上执行 `eval_cli run-batch --local-repo ... --no-resume`，消费 `merge_commit^1..merge_commit` 完整提交树，再通过 `eval_cli v22-report` 一键生成简报、跨范式对照与透明切片清单；
- **定向误报收敛红线**：切片审阅发现的机械误报仅在对应规则包或通用 AST/路径层修复并补充回归单测，保持 6 个核心引擎与评分文件 0 行改动；收敛与通用增强后对全部对应语料执行 `--no-resume` 全量重跑刷新报告；
- **稀缺新规则独立探测红线**：针对抽样池自然 0 命中的稀缺新规则，在三仓本地 `--bare` 克隆的 `--first-parent` 主干历史上执行关键词存在性探测与全量三态分析，经人工审阅剔除边界碰撞后固化至 `rare-rules-existence-probe.json`，仅用于规则真阳性存在性验证与 `validated` 晋升依据，不计入公开 240 PR 无偏自然命中率。
