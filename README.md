# Prisk-System

Prisk-System 是一个本地 Git 分支静态代码变更风险审查工具。它读取已提交的 `base` 和 `head` 分支，以 `base...head` 三点 Diff 为基础，生成统一变更、Python AST 结构证据、29 条规则三态终态（`Hit` / `NotFound` / `Unanalyzed`）、Gatekeeper 一票抬升与可复现的人工复核优先级报告。

评分和规则命中用于辅助人工复核排序，不表示已经确认存在缺陷，也不代表缺陷概率。系统只读本地仓库，不执行 checkout、fetch、merge、pull 或其他会改变仓库状态的操作。

## 当前版本

当前仓库已完成原定 `v1.0.0`–`v1.4.0` 四个演进里程碑的冻结归档（最新冻结基线见 [`docs/versions/v1.4.0/`](docs/versions/v1.4.0/README.md)）：

- **规则与三态引擎**：运行时维护 29 条规则（5 条历史结构规则 + 9 条语言代码异味 + 11 条 Django/DRF 契约 + 4 条变更冲击），规则登记册当前为 `23 validated / 1 implemented / 5 draft`；
- **运行时配置与局部重跑**：支持 5 套场景预设（4 套现代校准预设聚焦 23 条活跃研究规则、默认禁用高噪 `code.global_mutable_state`，`legacy_baseline` 保持 10 分兼容基线）、三级快照缓存（Tier 0/1/2）与 `config.snapshot.v1`（SHA-256 指纹）报告固化导出；
- **离线实证与验证**：端到端闭集黄金验证集 `79 / 79` 通过；在严格物理隔离历史 136 条样本的 152 条跨 3 仓（NetBox / DefectDojo / Saleor）真实 PR 上完成分布、样本外盲测、权重稳健性与 Gatekeeper 消融评估（见 [`docs/evaluation/formal-v1.4/`](docs/evaluation/formal-v1.4/README.md)）。

后续维护或扩展工作在 [`docs/tasks/`](docs/tasks/README.md) 中按编号新建任务，不回写已冻结的 `docs/versions/` 目录。目标系统规格见 [核心蓝图](docs/blueprint.md)，当前工程实现以 [架构说明](docs/architecture.md) 为准。

## 目录结构

```text
Prisk-System/
├─ backend/                 Python 工作区
│  ├─ prisk/
│  │  ├─ domain/            Diff、AST、规则、检测器、配置、报告导出与 Gatekeeper
│  │  ├─ services/          数据集、快照缓存、评估批跑、项目与分支审计编排
│  │  ├─ adapters/          Git、JSONL、HTTP 与文件边界
│  │  └─ cli/               正式命令行入口（含 web_cli、eval_cli 等）
│  ├─ data/                 规则登记册、小型演示数据与 48 条冻结 NetBox 体验样本
│  ├─ tests/                Python 单元与集成测试
│  └─ pyproject.toml        Python 依赖和包配置
├─ frontend/                Next.js 交互审查工作台
├─ docs/                    蓝图、架构、规范、任务、规则卡片、实证资产与冻结版本
└─ AGENTS.md                协作与工程边界
```

## 初始化开发环境

Python 需要 3.12 或更高版本，Node.js 用于看板开发。

Python 只保留一个项目虚拟环境：`backend/.venv`。根目录不创建 `.venv`；使用 `uv --project backend` 时，uv 会自动使用或创建后端环境。

```powershell
uv sync --project backend --locked
npm --prefix frontend ci
```

Python 运行时仅依赖标准库；前端依赖由 `frontend/package-lock.json` 固定。

## 启动本地看板

先启动只读 API：

```powershell
uv run --project backend python -m prisk.cli.web_cli
```

另开终端启动前端：

```powershell
npm --prefix frontend run start
```

打开 <http://localhost:3000>，可加载随仓提供的 48 条冻结 NetBox 交互体验样本，或输入本地仓库路径后选择基准分支和目标分支开始审查。开发模式可使用：

```powershell
npm --prefix frontend run dev
```

## 测试与检查

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
git diff --check
```

## 正式分支审计流程与 API

分支审计链路：

```text
项目路径 + base/head
→ merge-base(base, head) & base...head 三点 Diff（Stage03）
→ Python AST 结构证据（Stage04）
→ 三级快照缓存与局部重跑判定（Tier 0 / Tier 1 / Tier 2）
→ 29 条三态结构规则评估（Stage05）
→ 透明复核评分 + Gatekeeper 一票抬升 + config.snapshot.v1 固化（Stage07/08）
```

HTTP API 端点：

```text
GET  /api/health
GET  /api/config/presets
GET  /api/cache/stats
GET  /api/dataset
GET  /api/pr/<number>
POST /api/analyze
POST /api/projects/load
GET  /api/projects/<project_id>/branches
POST /api/branch-analysis
```

## 命令行入口

- **Web 服务**：`python -m prisk.cli.web_cli`
- **评估与基准**：`python -m prisk.cli.eval_cli`（`golden-bench`、`sync-exclusion`、`check-isolation`、`run-batch`、`aggregate`、`calibration-report`、`distribution-audit`、`build-samples`）
- **分阶段数据 CLI**：`dataset_cli`、`structure_cli`、`structure_audit_cli`、`rules_cli`、`scoring_cli`

演示与离线体验数据默认使用仓库内跟踪的 `backend/data/demo/` 与 `backend/data/netbox-samples/netbox-prs.jsonl.gz`，不读取冻结文档目录或上一级笔记工作区。

## 当前边界

- 只分析本地已有的 Git 提交，不负责 clone 或 fetch，不纳入未提交工作区改动；
- 检测器基于单文件局部 AST 与 Diff 证据，不执行跨文件继承链追踪或运行时数据流分析，缺少框架上下文时保守输出 `Unanalyzed`；
- 9 / 24 条研究规则在 152 条已合并开源 PR 语料中为 0 命中（含低频高危模式与严格同文件契约），其验证依赖权威依据与端到端闭集黄金集；
- 评分与等级表示启发式人工复核优先级，不代表线上缺陷概率，未进行全集人工缺陷召回率标注或开发者盲测。
