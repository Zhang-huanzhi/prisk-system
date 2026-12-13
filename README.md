# Prisk-System

Prisk-System 是一个本地 Git 分支静态代码变更风险审查工具。它读取已提交的 `base` 和 `head` 分支，以 `base...head` 三点 Diff 为基础，生成统一变更、Python AST 结构证据、36 条活跃研究规则三态终态（`Hit` / `NotFound` / `Unanalyzed`）、Gatekeeper 一票抬升与可复现的人工复核优先级报告。

评分和规则命中用于辅助人工复核排序，不表示已经确认存在缺陷，也不代表缺陷概率。系统只读本地仓库，不执行 checkout、fetch、merge、pull 或其他会改变仓库状态的操作。

## 当前版本（v2.0.0）

`v2.0.0` 在 `v1.0.0`–`v1.4.0` 四个冻结里程碑（见 [`docs/versions/v1.4.0/`](docs/versions/v1.4.0/README.md)）的基础上完成了全栈架构去历史化、后端 FastAPI 迁移与前端交互工作台模块化重构：

- **36 条活跃研究规则与零配置基类解析**：移除 `v1.0` 历史演示规则、旧兼容基线、`stage03..08` 编号与 `test_collaboration` 双轨字段，运行时由 `RuleRegistry` 联动 `rule-registry.json` 作为唯一数据源（36 条活跃研究规则：`34 validated / 2 implemented`，全部默认启用），结合跨文件静态基类自动解析与可选 `.prisk.toml` 覆盖，按 `api`、`auth`、`data`、`config`、`code`、`workflow` 六域拆分；
- **多语言解析协议与纯领域分层**：建立 `LanguageParser` / `ParserRegistry` 解析抽象协议（内置 `PythonAstParser`）与 `DiffProvider` / `SourceLoader` 领域端口，`domain/` 对 `adapters/`、`services/`、`evaluation/` 保持零反向依赖；
- **4 套 DRF 场景预设、指数饱和标尺与局部重跑**：提供 `balanced`（均衡全量基线，默认 `36/36` 规则，阈值 `30/65`）、`security_focus`（DRF 安全与鉴权专项，`18/36` 规则，阈值 `25/55`）、`release_migration`（发布兼容与迁移护航，`16/36` 规则，阈值 `30/60`）、`daily_review`（日常研发与代码健康，`20/36` 规则，阈值 `35/65`）；采用分母无关的指数饱和百分制（`exp_saturation_v1`，锚点 `k=12`）、三级快照缓存（`full_run` / `rules_rerun` / `rescore_only`）与服务端统一 Markdown/JSON 报告导出；
- **FastAPI `/api/v1` + OpenAPI 后端与开发者 CLI**：HTTP 层基于 FastAPI + Pydantic v2 + Uvicorn 输出标准 `/api/v1/*` 契约、统一错误载荷（`{"error": {"code", "message", "status", "details"}}`）与完整 `/docs` OpenAPI 文档；新增面向日常研发与 CI 门禁的统一 CLI（`prisk check base..head` 与 `prisk serve`）；前端按组件域拆分并升级为 GitHub Primer 风格原地切换分支、Diff 行内风险批注卡片与 `1/N` 证据步进器审查流；
- **离线实证与基准验证**：36 条活跃规则闭集黄金验证集 `118 / 118` 全量通过；v2.0 多 DRF 开源仓 240 条全新隔离 PR 实证资产（NetBox / DefectDojo / InvenTree）保存于 [`docs/evaluation/formal-v2.0/`](docs/evaluation/formal-v2.0/README.md)（v1.4 152 条冻结资产位于 [`docs/evaluation/formal-v1.4/`](docs/evaluation/formal-v1.4/README.md)）。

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
│  │  └─ cli/               正式命令行入口（main / check_cli / serve_cli / web_cli / eval_cli）
│  ├─ data/                 规则登记册（rule-registry.json）与 36 条多仓精选 DRF 体验样本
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

## 启动本地工作台与日常 CLI

启动 FastAPI 只读 API（默认监听 `127.0.0.1:8765`，提供 `/api/v1/*` 端点与 OpenAPI 文档 `http://127.0.0.1:8765/docs`）：

```powershell
uv run --project backend prisk serve
```

如需一键同时拉起后端 API 与前端开发服务器（可加 `--open` 就绪后自动打开浏览器）：

```powershell
uv run --project backend prisk serve --with-frontend --open
```

在本地终端或 CI 流水线执行分支变更门禁检查（默认 `--fail-on high`，退出码 `0` 通过 / `1` 触发门禁 / `2` 运行错误）：

```powershell
uv run --project backend prisk check main..HEAD
uv run --project backend prisk check main..HEAD --preset security_focus --format markdown --output audit.md
```

如需单独启动前端：

```powershell
npm --prefix frontend run start
```

打开 <http://localhost:3000>，可加载随仓提供的 36 条多仓精选 DRF 交互体验样本（覆盖 NetBox / DefectDojo / InvenTree），或输入本地仓库路径后选择基准分支和目标分支开始审查。开发模式可使用：

```powershell
npm --prefix frontend run dev
```

## 测试与检查

```powershell
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench
npm --prefix frontend run check:types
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
→ 36 条三态活跃研究规则评估（domain/rules，prisk.rules.v2）
→ 单轨指数饱和复核评分 + Gatekeeper 一票抬升 + config.snapshot.v2 固化（domain/scoring）
```

FastAPI 端点（统一 `/api/v1` 边界，OpenAPI 契约见 `/docs`）：

```text
GET    /api/v1/health
GET    /api/v1/cache/stats
DELETE /api/v1/cache
GET    /api/v1/config/presets
GET    /api/v1/rules/catalog
GET    /api/v1/samples
GET    /api/v1/samples/{pr_number}
POST   /api/v1/samples/{pr_number}/analyze
POST   /api/v1/projects/load
GET    /api/v1/projects/{project_id}/branches
POST   /api/v1/analysis/branches
POST   /api/v1/reports/export
```

## 命令行入口

- **开发者统一 CLI（`prisk` / `python -m prisk`）**：
  - `prisk check base..head`：本地终端与 CI 门禁只读三点 Diff 审计（支持 `text` / `json` / `markdown`、`--preset`、`--config`、`--fail-on`、`--max-score`）
  - `prisk serve`：基于 Uvicorn 启动 FastAPI `/api/v1` 应用，可选 `--with-frontend` 联动启动前端工作台（`python -m prisk.cli.web_cli` 保留为兼容代理）
- **实证评估与黄金基准**：`python -m prisk.cli.eval_cli`（`golden-bench`、`sync-exclusion`、`check-isolation`、`run-batch`、`v2-report`、`aggregate`、`calibration-report`、`distribution-audit`、`build-samples`）

离线体验样本默认使用仓库内跟踪的 `backend/data/samples/drf-samples.jsonl.gz`（36 条多仓精选 DRF 真实 PR，含全量 36 规则三态与零配置基类解析快照），不读取冻结文档目录或上一级笔记工作区。

## 当前边界

- 只分析本地已有的 Git 提交，不负责 clone 或 fetch，不纳入未提交工作区改动；
- 仅支持基于同仓静态继承链与局部 AST/Diff 的确定性检测，不执行跨函数运行时数据流/污点分析，缺少框架上下文或遇到动态表达式时保守输出 `Unanalyzed`；
- 在 `v2.0` 三仓 240 条全新隔离 DRF PR 实证与独立三仓历史提交稀缺规则专项探测中，34 / 36 条活跃规则已完成真实开源切片实证并晋升为 `validated`（全库 `34 validated / 2 implemented`），仅余 2 条在三仓主干历史自然零出现的规则（`auth.drf_throttle_bypassed`、`code.tls_verification_disabled`）诚实保持 `implemented`，全集 240 条 PR 保持 0 误报并通过 118 / 118 闭集黄金集；
- 评分与等级表示启发式人工复核优先级，不代表线上缺陷概率，未进行全集人工缺陷召回率标注或开发者盲测。
