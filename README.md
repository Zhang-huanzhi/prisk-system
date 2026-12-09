# Prisk-System

Prisk-System 是一个本地 Git 分支静态代码变更风险审查工具。它读取已提交的 `base` 和 `head` 分支，以 `base...head` 三点 Diff 为基础，生成统一变更、Python AST 结构证据、24 条研究规则三态终态（`Hit` / `NotFound` / `Unanalyzed`）、Gatekeeper 一票抬升与可复现的人工复核优先级报告。

评分和规则命中用于辅助人工复核排序，不表示已经确认存在缺陷，也不代表缺陷概率。系统只读本地仓库，不执行 checkout、fetch、merge、pull 或其他会改变仓库状态的操作。

## 当前版本（v2.0.0）

`v2.0.0` 在 `v1.0.0`–`v1.4.0` 四个冻结里程碑（见 [`docs/versions/v1.4.0/`](docs/versions/v1.4.0/README.md)）的基础上完成了全栈架构去历史化、后端 FastAPI 迁移与前端交互工作台模块化重构：

- **24 条研究规则与单一注册中心**：移除 `v1.0` 历史演示规则、旧兼容基线、`stage03..08` 编号与 `test_collaboration` 双轨字段，运行时由 `RuleRegistry` 联动 `rule-registry.json` 作为唯一数据源（24 条活跃研究规则：`23 validated / 1 implemented`），按 `api`、`auth`、`data`、`config`、`code`、`workflow` 六域拆分；
- **多语言解析协议与纯领域分层**：建立 `LanguageParser` / `ParserRegistry` 解析抽象协议（内置 `PythonAstParser`）与 `DiffProvider` / `SourceLoader` 领域端口，`domain/` 对 `adapters/`、`services/`、`evaluation/` 保持零反向依赖；
- **4 套校准预设与局部重跑**：保留 `balanced`（默认，23 条活跃规则、默认关闭高噪 `code.global_mutable_state`，单轨 `config.snapshot.v2` 指纹 `cf4dddce36803b54`）、`security_focus`、`framework_upgrade`、`daily_review` 4 套经 152 条跨仓实证校准的预设，支持三级快照缓存（`full_run` / `rules_rerun` / `rescore_only`）与服务端统一 Markdown/JSON 报告导出；
- **FastAPI + OpenAPI 后端与模块化交互工作台**：HTTP 层全面迁移至 FastAPI + Pydantic v2 + Uvicorn（提供 `/docs` 交互式接口文档与 `/api/rules/catalog` 单一事实源）；前端按组件域拆分并升级为 GitHub Primer 风格原地切换分支、Diff 行内风险批注卡片与 `1/N` 证据步进器审查流；
- **离线实证与基准验证**：24 条研究规则闭集黄金验证集 `79 / 79` 全量通过；152 条跨 3 仓实证冻结资产保存于 [`docs/evaluation/formal-v1.4/`](docs/evaluation/formal-v1.4/README.md)。

后续维护或扩展工作在 [`docs/tasks/`](docs/tasks/README.md) 中按编号新建任务，不回写已冻结的 `docs/versions/` 目录。目标系统规格见 [核心蓝图](docs/blueprint.md)，当前工程实现以 [架构说明](docs/architecture.md) 为准。

## 目录结构

```text
Prisk-System/
├─ backend/                 Python 工作区（FastAPI + Pydantic v2 + Uvicorn）
│  ├─ prisk/
│  │  ├─ domain/            核心领域模型：diff / ast / rules / scoring
│  │  ├─ services/          分析编排、快照缓存、本地项目管理与冻结样本服务
│  │  ├─ adapters/          外部边界：git_client / jsonl_store / api (FastAPI)
│  │  ├─ evaluation/        离线实证评估管线与黄金基准（与在线审计解耦）
│  │  └─ cli/               正式命令行入口（web_cli、eval_cli）
│  ├─ data/                 规则登记册（rule-registry.json）与 48 条 NetBox 体验样本
│  ├─ tests/                按 domain / services / evaluation / api 分层的测试套件
│  └─ pyproject.toml        Python 依赖与包配置（uv.lock 锁定）
├─ frontend/                Next.js + Tailwind v4 模块化交互审查工作台
├─ docs/                    蓝图、架构、规范、任务、规则卡片、实证资产与冻结版本
└─ AGENTS.md                协作与工程边界
```

## 初始化开发环境

Python 需要 3.12 或更高版本，Node.js 用于前端工作台开发。

Python 只保留一个项目虚拟环境：`backend/.venv`。根目录不创建 `.venv`；使用 `uv --project backend` 时，uv 会自动使用或创建后端环境。

```powershell
uv sync --project backend --locked
npm --prefix frontend ci
```

如需运行后端接口契约测试（依赖 `httpx`），可追加 `--extra dev`：

```powershell
uv sync --project backend --locked --extra dev
```

## 启动本地工作台

先启动 FastAPI 只读 API（默认监听 `127.0.0.1:8765`，自动提供 OpenAPI 文档 `http://127.0.0.1:8765/docs`）：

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
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
git diff --check
```

## 正式分支审计流程与 API

分支审计链路：

```text
项目路径 + base/head
→ Git 三点 Diff（domain/diff）
→ Python AST 结构证据（domain/ast）
→ 三级快照缓存与局部重跑判定（full_run / rules_rerun / rescore_only）
→ 24 条三态研究规则评估（domain/rules，prisk.rules.v2）
→ 单轨透明复核评分 + Gatekeeper 一票抬升 + config.snapshot.v2 固化（domain/scoring）
```

FastAPI 端点（OpenAPI 契约见 `/docs`）：

```text
GET    /api/health
GET    /api/cache/stats
DELETE /api/cache
GET    /api/config/presets
GET    /api/rules/catalog
GET    /api/samples
GET    /api/samples/{pr_number}
POST   /api/samples/{pr_number}/analyze
POST   /api/projects/load
GET    /api/projects/{project_id}/branches
POST   /api/analysis/branches
POST   /api/reports/export
```

## 命令行入口

- **Web API 服务**：`python -m prisk.cli.web_cli`（基于 Uvicorn 启动 FastAPI 应用）
- **实证评估与黄金基准**：`python -m prisk.cli.eval_cli`（`golden-bench`、`sync-exclusion`、`check-isolation`、`run-batch`、`aggregate`、`calibration-report`、`distribution-audit`、`build-samples`）

离线体验样本默认使用仓库内跟踪的 `backend/data/netbox-samples/netbox-prs.jsonl.gz`（48 条离线交互 NetBox PR），不读取冻结文档目录或上一级笔记工作区。

## 当前边界

- 只分析本地已有的 Git 提交，不负责 clone 或 fetch，不纳入未提交工作区改动；
- 检测器基于单文件局部 AST 与 Diff 证据，不执行跨文件继承链追踪或运行时数据流分析，缺少框架上下文时保守输出 `Unanalyzed`；
- 9 / 24 条研究规则在 152 条已合并开源 PR 语料中为 0 命中（含低频高危模式与严格同文件契约），其验证依赖权威依据与端到端闭集黄金集；
- 评分与等级表示启发式人工复核优先级，不代表线上缺陷概率，未进行全集人工缺陷召回率标注或开发者盲测。
