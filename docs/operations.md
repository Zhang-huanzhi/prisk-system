# Prisk-System 本地运维与使用手册

Prisk-System（**后端代码变更风险分析与审查系统**）是纯本地、只读的 Python 后端（Django / DRF 与 FastAPI 全栈）Git 分支静态变更审查工具，不依赖外部数据库、云端服务或账号系统。本手册覆盖 3 分钟环境初始化、`prisk serve` 五模块工作台与双栈演示动线、`prisk check` 日常及 CI 用法、可选 `.prisk.toml` 配置以及 L0–L3 校验命令。

---

## 1. 环境初始化

环境要求：**Python 3.12+**、[`uv`](https://docs.astral.sh/uv/)、**Node.js 20+** 与 **Git**。

Python 虚拟环境统一管理在 `backend/.venv`（不在仓库根目录创建 `.venv`）：

```powershell
uv sync --project backend --locked
npm --prefix frontend ci
```

如需运行后端 FastAPI 接口契约测试（依赖 `httpx`）：

```powershell
uv sync --project backend --locked --extra dev
```

---

## 2. 启动五模块本地工作台（`prisk serve`）

### 一键联动启动后端与前端工作台（推荐）

自动拉起 FastAPI `/api/v1`（`127.0.0.1:8765`）与 Next.js 工作台（`localhost:3000`），服务就绪后自动打开浏览器；按 `Ctrl+C` 时完整回收前后端进程树：

```powershell
uv run --project backend prisk serve --with-frontend --open
```

打开 <http://localhost:3000> 后可按五模块动线体验（内置 **48 条双栈展示用样本**：36 条 Django/DRF + 12 条 FastAPI，零外部克隆依赖；正式公开实证集 DRF 240 条与 FastAPI 240 条独立冻结于 `docs/evaluation/formal-v2.0/` 与 `formal-v2.2/`）：

| 步骤 | 路由 / 案例入口 | 说明 |
| :---: | :--- | :--- |
| ① 系统介绍 | `/?view=intro` | 正式品牌名、五模块顶栏、首屏真实报告预览与四步端到端原理 |
| ② 规则知识库 | `/?view=kb&rule=data.alembic_destructive_migration` | 独立查阅 57 条活跃规则卡片、8 包三轴正交筛选、结构化标准外链与复核建议 |
| ③ 评分模型与策略 | `/?view=scoring` | 3 专题 Tab：指数饱和曲线（`k=12`）、交互试算沙盒与 5 条 Gatekeeper 规则对照 |
| ④ 实证验证 | `/?view=evaluation` | 4 专题 Tab：183/183 基准集、480 条公开 PR（含 `mealie` 120 PR 独立盲测）、57 规则检出矩阵与 `EiheiZone` 案例 |
| ⑤ 代码审查工作台 | `/?view=workbench` | 双栈审查入口页（本地仓库 + 48 条双栈案例），支持按技术栈切换体验 |
| ⑥ 典型双栈案例速切 | `#2800` / `#2913` / `#1237` / `#2989`（FastAPI）<br/>`#4188` / `#2890` / `#3757` / `#5992`（DRF） | `#2800`（Dispatch `76/100` Alembic 红线 + 6 包 34 规则）、`#2913`（Dispatch `63/100` 低分红线抬升）、`#4188`（DefectDojo `71/100` Django 红线 + 作用域聚合）、`#2890`（InvenTree `34/100` 低分红线抬升）、`#2989` / `#5992`（双栈 0 分常规对照） |

也可随时在工作台中输入任意本地 Git 仓库路径，自动探测 `pyproject.toml` / `requirements*.txt` 并选择 `base` 与 `head` 分支开始只读审查（支持本地仓手动切换规则包与“恢复自动探测”）。

### 仅启动后端 API 服务

```powershell
uv run --project backend prisk serve
```

常用参数：
- `--host 127.0.0.1 --port 8765`：自定义监听地址与端口；
- `--samples <path>` / `--no-samples`：加载自定义 `.jsonl`/`.jsonl.gz` 样本包，或禁用样本仅以本地分支审计模式运行；
- `--reload`：启用 Uvicorn 热重载（本地开发调试）；
- `--open`：不加 `--with-frontend` 时自动打开 OpenAPI 文档（<http://127.0.0.1:8765/docs>）。

服务就绪端点：
- 健康检查：`http://127.0.0.1:8765/api/v1/health`（返回 `version: "2.2.0"`、`samples_loaded: 48`）
- OpenAPI 文档：`http://127.0.0.1:8765/docs`（`/redoc`、`/openapi.json`）

### 独立启动前端或使用 PyCharm

```powershell
# 开发模式（默认代理后端 http://127.0.0.1:8765，可通过 PRISK_API_ORIGIN 覆盖）
npm --prefix frontend run dev

# 生产构建后启动
npm --prefix frontend run build
npm --prefix frontend run start
```

PyCharm 中可直接运行预置配置 `Prisk Full Stack`（或分别运行 `Prisk Backend API` 与 `Prisk Frontend Dev`）。旧入口 `uv run --project backend python -m prisk.cli.web_cli` 仍保留为 `prisk serve` 兼容代理。

---

## 3. 终端审查与 CI 门禁（`prisk check`）

`prisk check` 直接在终端或 CI 中对本地已提交的三点 Diff（`base...head`）执行零配置技术栈探测与静态审计：

```powershell
# 查看 CLI 版本号（prisk 2.2.0）
uv run --project backend prisk --version

# 零配置自动探测技术栈并按 balanced 预设检查 main..HEAD（默认 --fail-on high）
uv run --project backend prisk check main..HEAD --repo /path/to/python-repo

# 安全与鉴权专项审查，输出 Markdown 报告文件
uv run --project backend prisk check main..HEAD --repo /path/to/python-repo `
  --preset security_focus --format markdown --output audit.md

# 显式指定规则包并运行发布与迁移门禁（任一 medium/high 或分值 > 50 即阻断，输出 JSON）
uv run --project backend prisk check main..HEAD --repo /path/to/fastapi-repo `
  --pack fastapi --pack pydantic --pack sqlalchemy --pack alembic `
  --preset release_migration --fail-on medium --max-score 50 --format json --output report.json

# 展开全部已启用规则三态终态并临时启用/禁用单条规则
uv run --project backend prisk check --base main --head feature/auth --repo /path/to/python-repo `
  --show-outcomes --disable-rule workflow.test_collaboration_gap
```

**常用选项与退出码契约**：
- 提交范围：支持位置参数 `base..head`、`base...head`、`base`（默认 `head=HEAD`），或显式 `--base` / `--head`；
- 规则包与策略：`--pack <pack_id>`（可重复指定，自动补齐 `always_on` 与 `requires` 闭包）、`--preset balanced|security_focus|release_migration|daily_review`、`--config <policy.json>`、`--project-config <path>`、`--enable-rule` / `--disable-rule`；
- 输出格式：`--format text|json|markdown`、`--output <file>`、`--show-outcomes`、`--no-color`（同时尊重 `NO_COLOR` 环境变量）；
- 门禁阻断：`--fail-on high|medium|gatekeeper|none`（默认 `high`）、`--max-score 0..100`；
- 退出码：**`0`** 门禁通过 · **`1`** 触发门禁阻断 · **`2`** 参数、配置或 Git 仓库错误。

---

## 4. 可选项目配置（`.prisk.toml`）

绝大多数项目在零配置模式下即可自动探测依赖栈并跨文件静态解析仓内自定义基类。仅当需要**显式锁定激活规则包**、继承**第三方已安装包基类**或使用非标准源码根时，在目标仓库根目录按需添加 `.prisk.toml`（或在 `pyproject.toml` 中增加 `[tool.prisk]` 段）：

```toml
# .prisk.toml（完全可选）
[packs]
enabled = ["fastapi", "pydantic", "sqlalchemy", "alembic"]

[framework]
max_depth = 6
source_roots = ["src", "backend", "server"]

[framework.base_mappings]
VendorModelViewSet = "ModelViewSet"
ThirdPartyModelSerializer = "ModelSerializer"
ExternalBaseModel = "Model"
ExternalSchema = "BaseModel"
```

自动发现顺序：`--project-config` 显式参数 → 工作区 `.prisk.toml` → 工作区 `pyproject.toml [tool.prisk]` → 目标 `head` 快照 `.prisk.toml` → 目标 `head` 快照 `pyproject.toml [tool.prisk]` → 零配置默认模式。完整基类闭集见 [框架基类零配置解析规范](rules/known-framework-bases.md)。

---

## 5. 契约同步与分级回归检查

### 同步生成物

- 修改 FastAPI Pydantic Schema 或路由后，刷新 OpenAPI 契约与前端类型：

```powershell
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py
npm --prefix frontend run gen:types
```

- 修改规则登记册（`rule-registry.json`）、规则包绑定（`packs/*/manifest.py`）或场景预设（`config.py`）后，刷新规则参考手册：

```powershell
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py
```

- 修改黄金基准正反例并需同步规则知识库中的精简示例 Diff 时，运行：

```powershell
backend/.venv/Scripts/python.exe frontend/scripts/export_rule_examples.py
```

- 更新冻结实证报告并需同步前端「实证验证」静态快照（`frontend/src/lib/evaluation-summary.json`）时，运行：

```powershell
backend/.venv/Scripts/python.exe frontend/scripts/export_evaluation_summary.py
```

### 分级验证与全量回归命令

日常开发按 [开发流程检查门槛（L0–L3）](standards/development-process.md#检查门槛) 选择对应检查范围，无需每次机械全跑：

```powershell
# 契约、手册与实证快照一致性（按改动范围选用）
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check
backend/.venv/Scripts/python.exe frontend/scripts/export_evaluation_summary.py --check

# L1 局部后端快速核查（仅改动 API 契约或前端展示时）
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m unittest `
  tests.api.test_fastapi_routes tests.services.test_sample_service tests.domain.test_architecture_boundaries

# L2/L3 后端全量单测（内置 GoldenBenchmarkTests 已执行全部 57 规则 / 183 黄金用例，无需再重复跑 golden-bench）
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend

# 独立导出或单独运行闭集黄金基准（仅需单独跑基准或输出报告时执行）
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench

# 前端单测、类型契约、静态检查与生产构建
node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs frontend/tests/evaluation-view.test.mjs
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build

# 空白与格式检查
git diff --check
```

离线实证 CLI（`python -m prisk.cli.eval_cli`）的输入与输出路径均由调用方显式指定，不向仓库写入临时克隆或大型缓存文件。

---

## 6. 工作区保护与恢复

- 对目标仓库严格只读，不执行 `checkout`、`fetch`、`merge`、`pull`、`reset` 等任何写状态操作，不把未提交工作区纳入审计；
- `.venv`、`.uv-cache`、`frontend/node_modules`、`frontend/.next`、npm 缓存、`backend/tests/_tmp` 与 `backend/tests/_runtime` 均不纳入 Git 跟踪；
- 不将本地凭证、完整实验仓库克隆或 API 缓存提交至仓库；
- 环境恢复仅需重新克隆本仓库并执行 `uv sync --project backend --locked` 与 `npm --prefix frontend ci`。
