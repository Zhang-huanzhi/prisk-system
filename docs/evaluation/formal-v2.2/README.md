# Prisk v2.2 公开 FastAPI 开源仓实证与真实项目试跑资产（`formal-v2.2`）

本目录保存 Task `063` 针对 Prisk `v2.2.0`（三轴正交规则体系、`PackManifest` 插件化骨架、零配置栈探测与 `fastapi`/`pydantic`/`sqlalchemy`/`alembic` 4 个新规则包共 21 条规则）的独立实证评估资产，与已冻结的 [`formal-v2.0/`](../formal-v2.0/README.md)、[`formal-v1.4/`](../formal-v1.4/README.md) 及 [`pilot-v1.1/`](../pilot-v1.1/README.md) 保持严格物理隔离。

> **双轨统计物理隔离声明**：本目录内的**公开开源 FastAPI 仓库独立无偏实证**（`datasets/` 与 `runs/v2.2-public-fastapi/`）与**自有生产风格 Monorepo 案例试跑**（`dogfooding/eiheizone-case-study.md`）在数据存储、统计口径与汇报章节上完全物理隔离，互不混用；自有项目报告经过严格脱敏，不包含本机绝对路径、私有凭据或个人业务数据。

## 目录结构

- [`protocol.md`](protocol.md)：双仓选型核验依据、时间窗、双轨抽样参数、先验定权口径、四层状态守恒与定向收敛协议。
- `datasets/`：两公开开源 FastAPI 全栈仓库（`Netflix/dispatch`、`polarsource/polar`）按确定性种子 `seed=20261228` 抽取的 **120 条** 隔离已合并 PR 候选集与抽样清单（每仓 `45` 无偏随机 + `15` 靶向高危）。
- `runs/v2.2-public-fastapi/`：
  - `reports-120-v22.jsonl`：默认零配置 120 条 PR 精简批跑报告；
  - `hit-slices-review.md`：120 PR 全部真实命中代码切片透明审阅清单；
  - `rare-rules-existence-probe.json`：独立于 120 PR 抽样池的两仓 `--first-parent` 主干历史稀缺新规则存在性探测证据（经人工切片审核，5 / 9 条稀缺新规则获 23 笔真实历史提交真阳性实证）；
  - `v22-empirical-report.md` / `.json`：v2.2 公开 FastAPI 独立实证评估简报（含零配置栈识别、零误启用核验、四层守恒、先验分布与 Gatekeeper 体检、4 预设区分度、21 条新规则覆盖，以及与冻结 `formal-v2.0` DRF 240 PR 的跨范式对照）。
- `dogfooding/`：
  - [`eiheizone-case-study.md`](dogfooding/eiheizone-case-study.md)：自有 FastAPI Monorepo 真实开发场景只读试跑与脱敏可用性案例（独立于公开 120 PR 统计）。
