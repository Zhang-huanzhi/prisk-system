# Prisk-System 本地运维与使用手册

Prisk-System（**后端代码变更风险分析与审查系统**）是纯本地、只读的 Django / DRF Git 分支静态变更审查工具，不依赖外部数据库、云端服务或账号系统。本手册覆盖 3 分钟环境初始化、`prisk serve` 四模块工作台与演示动线、`prisk check` 日常及 CI 用法、可选 `.prisk.toml` 配置以及全量校验命令。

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

## 2. 启动四模块本地工作台（`prisk serve`）

### 一键联动启动后端与前端工作台（推荐）

自动拉起 FastAPI `/api/v1`（`127.0.0.1:8765`）与 Next.js 工作台（`localhost:3000`），服务就绪后自动打开浏览器；按 `Ctrl+C` 时完整回收前后端进程树：

```powershell
uv run --project backend prisk serve --with-frontend --open
```

打开 <http://localhost:3000> 后可按四模块动线体验（内置 **36 条展示用 DRF 样本**，零外部克隆依赖；正式实证评估集 240 条独立冻结于 `docs/evaluation/formal-v2.0/`）：

| 步骤 | 路由 / 案例入口 | 说明 |
| :---: | :--- | :--- |
| ① 系统介绍 | `/?view=intro` | 正式品牌名、首屏真实报告预览与四步端到端原理 |
| ② 规则知识库 | `/?view=kb&rule=data.django_destructive_migration` | 独立查阅 36 条活跃规则卡片、5 维筛选、正反例 Diff 与复核清单 |
| ③ 评分模型与策略 | `/?view=scoring` | 指数饱和曲线（`k=12`）、`Gatekeeper` 双情形对照、无副作用预设比较与交互试算 |
| ④ 代码审查工作台 | `/?view=workbench&pr=4188` | DefectDojo `#4188`（`71/100` 优先复核 + 红线，达阈值且命中红线） |
| ⑤ 对照案例速切 | `#2890` / `#3757` / `#5992` | `#2890`（InvenTree `34/100` 低分红线抬升）、`#3757`（DefectDojo `44/100` 中危）、`#5992`（NetBox `0/100` 常规对照） |

也可随时在工作台中输入任意本地 Git 仓库路径，选择 `base` 与 `head` 分支开始只读审查。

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
- 健康检查：`http://127.0.0.1:8765/api/v1/health`（返回 `version: "2.1.0"`）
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

`prisk check` 直接在终端或 CI 中对本地已提交的三点 Diff（`base...head`）执行零配置审计：

```powershell
# 查看 CLI 版本号（prisk 2.1.0）
uv run --project backend prisk --version

# 在目标仓库内检查 main..HEAD（默认 balanced 预设，--fail-on high）
uv run --project backend prisk check main..HEAD --repo /path/to/drf-repo

# 安全与鉴权专项审查，输出 Markdown 报告文件
uv run --project backend prisk check main..HEAD --repo /path/to/drf-repo `
  --preset security_focus --format markdown --output audit.md

# 发布与迁移门禁：任一 medium/high 或分值 > 50 即阻断，并输出 JSON 报告
uv run --project backend prisk check main..HEAD --repo /path/to/drf-repo `
  --preset release_migration --fail-on medium --max-score 50 --format json --output report.json

# 展开全部 36 条规则三态终态并临时启用/禁用单条规则
uv run --project backend prisk check --base main --head feature/auth --repo /path/to/drf-repo `
  --show-outcomes --disable-rule workflow.test_collaboration_gap
```

**常用选项与退出码契约**：
- 提交范围：支持位置参数 `base..head`、`base...head`、`base`（默认 `head=HEAD`），或显式 `--base` / `--head`；
- 预设与策略：`--preset balanced|security_focus|release_migration|daily_review`、`--config <policy.json>`、`--project-config <path>`、`--enable-rule` / `--disable-rule`；
- 输出格式：`--format text|json|markdown`、`--output <file>`、`--show-outcomes`、`--no-color`（同时尊重 `NO_COLOR` 环境变量）；
- 门禁阻断：`--fail-on high|medium|gatekeeper|none`（默认 `high`）、`--max-score 0..100`；
- 退出码：**`0`** 门禁通过 · **`1`** 触发门禁阻断 · **`2`** 参数、配置或 Git 仓库错误。

---

## 4. 可选项目框架配置（`.prisk.toml`）

绝大多数仓内自定义 DRF/Django 基类在零配置模式下即可自动跨文件静态解析。仅当项目继承了**第三方已安装包基类**或使用非标准源码根时，在目标仓库根目录按需添加 `.prisk.toml`（或在 `pyproject.toml` 中增加 `[tool.prisk.framework]` 段）：

```toml
# .prisk.toml（完全可选）
[framework]
max_depth = 6
source_roots = ["src", "backend"]

[framework.base_mappings]
VendorModelViewSet = "ModelViewSet"
ThirdPartyModelSerializer = "ModelSerializer"
ExternalBaseModel = "Model"
```

自动发现顺序：`--project-config` 显式参数 → 工作区 `.prisk.toml` → 工作区 `pyproject.toml [tool.prisk]` → 目标 `head` 快照 `.prisk.toml` → 目标 `head` 快照 `pyproject.toml [tool.prisk]` → 零配置默认模式。完整基类闭集见 [Django / DRF 框架基类解析规范](rules/known-framework-bases.md)。

---

## 5. 契约同步与全量回归检查

### 同步生成物

- 修改 FastAPI Pydantic Schema 或路由后，刷新 OpenAPI 契约与前端类型：

```powershell
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py
npm --prefix frontend run gen:types
```

- 修改规则登记册（`rule-registry.json`）、运行时绑定（`registry.py`）或场景预设（`config.py`）后，刷新 DRF 规则参考手册：

```powershell
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py
```

- 修改黄金基准正反例并需同步规则知识库中的精简示例 Diff 时，运行：

```powershell
backend/.venv/Scripts/python.exe frontend/scripts/export_rule_examples.py
```

### 分级验证与全量回归命令

日常开发按 [开发流程检查门槛（L0–L3）](standards/development-process.md#检查门槛) 选择对应检查范围，无需每次机械全跑：

```powershell
# 契约与手册一致性（按改动范围选用）
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check

# L1 局部后端快速核查（仅改动 API 契约或前端展示时）
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m unittest `
  tests.api.test_fastapi_routes tests.services.test_sample_service tests.domain.test_architecture_boundaries

# L2/L3 后端全量单测（内置 GoldenBenchmarkTests 已执行全部黄金用例，无需再重复跑 golden-bench）
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend

# 独立导出或单独运行闭集黄金基准（仅需单独跑基准或输出报告时执行）
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench

# 前端单测、类型契约、静态检查与生产构建
node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs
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
