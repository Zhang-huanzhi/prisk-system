---
task_id: "041"
target_version: "v2.0.0"
title: "FastAPI /api/v1 接口层标准化与开发者统一 CLI"
status: "Accepted"
branch: "feat/041-fastapi-boundary-and-developer-cli"
date: "2026-12-10"
---

# 041：FastAPI `/api/v1` 接口层标准化与开发者统一 CLI

## 1. 背景与目标

Task 040 已移除手写 `http_server.py` 并将后端 HTTP 服务初步迁移至 FastAPI，但对外接口与日常研发入口仍存在以下缺口：

1. 现有路由挂载在非版本化的 `/api/*`，`schemas.py` 仅覆盖请求载荷，响应均为未建模的 `dict[str, Any]`，导致 OpenAPI 文档缺少强类型响应与错误结构；
2. 错误响应不完全一致：`HTTPException`（如 `samples_unavailable`）、未知路由 `404`、错误方法 `405` 及兜底 `500` 异常仍返回 FastAPI 默认 `{"detail": ...}`，未统一收口为 `{"error": ...}`；
3. `backend/pyproject.toml` 未声明 `prisk` 命令入口，缺少面向本地终端审查与 CI 门禁检查的 `prisk check base..head` 以及统一启动入口 `prisk serve`。

本任务面向 **`v2.0.0`** 完成以下目标：
- 将 FastAPI 接口层全面标准化至 `/api/v1/*`，补全 Pydantic v2 请求/响应 Schema、统一错误响应契约（`ErrorResponse`）与完整 OpenAPI 文档；
- 交付统一的开发者 CLI（`prisk check` 与 `prisk serve`），同步保持 `prisk.cli.web_cli` 兼容与 `prisk.cli.eval_cli` 离线隔离。

## 2. 范围与边界

### 纳入范围

1. **FastAPI `/api/v1/*` 契约标准化**：
   - 将全部 12 个端点统一挂载在 `/api/v1/*`（不保留旧 `/api/*` 重复路由）；
   - 新增统一异常与错误载荷模块（`adapters/api/errors.py`），统一映射 `ApiException`、`ProjectError`、`KeyError`、`ValueError`、`RequestValidationError`、`StarletteHTTPException` 与未捕获 `Exception`；
   - 补全 `adapters/api/schemas.py` 全部 Pydantic v2 响应模型与请求校验规则，并在路由层声明 `response_model`、`summary` 与错误 `responses`；
   - 同步更新前端 `frontend/src/lib/api.ts` 与 `frontend/next.config.ts`（支持 `PRISK_API_ORIGIN` 环境变量）。
2. **开发者统一 CLI**：
   - 在 `backend/pyproject.toml` 声明 `[project.scripts] prisk = "prisk.cli.main:main"` 并新增 `backend/prisk/__main__.py`；
   - 新增 `prisk check`（支持 `base..head` / `base...head` / `--base` / `--head`、`--repo` 自动向上定位 Git 根目录、`--preset`、`--config`、`--enable-rule` / `--disable-rule`、`--format text|json|markdown`、`--output`、`--fail-on high|medium|gatekeeper|none`、`--max-score`、退出码 `0/1/2`）；
   - 新增 `prisk serve`（默认启动 FastAPI 后端，支持 `--host`/`--port`/`--samples`/`--no-samples`/`--reload`/`--with-frontend`/`--frontend-port`），保留 `prisk.cli.web_cli` 作为兼容代理。
3. **契约测试与文档同步**：
   - 升级 `backend/tests/api/test_fastapi_routes.py` 并新增 `backend/tests/cli/test_developer_cli.py`；
   - 同步更新 `README.md`、`docs/architecture.md`、`docs/operations.md` 与 `docs/tasks/README.md`。

### 不做事项（技术边界）

- 不改动 24 条研究规则的 AST/Diff 检测语义、三态契约（`Hit` / `NotFound` / `Unanalyzed`）、4 套校准预设权重及 Gatekeeper 触发逻辑；
- 不将离线实证评估（`prisk.cli.eval_cli`）并入在线 `prisk` 开发者入口；
- 不分析未提交工作区，不执行 `checkout` / `fetch` / `merge` / `pull` 等仓库状态变更操作；
- 不引入数据库持久化、云端认证或 SARIF / 外部 CI 平台插件依赖。

## 3. 技术方案与契约设计

### 核心方案

- **REST API 版本化与统一错误契约（`backend/prisk/adapters/api/`）**：
  - 全部 12 个 REST 端点经由 `v1_router = APIRouter(prefix="/api/v1")` 统一注册，OpenAPI 文档暴露于 `/docs`、`/redoc` 与 `/openapi.json`；
  - 统一错误载荷结构固定为：
    ```json
    {
      "error": {
        "code": "string",
        "message": "string",
        "status": 422,
        "details": [{ "loc": "body.path", "message": "Field required", "type": "missing" }]
      }
    }
    ```
  - 响应模型使用 Pydantic v2 显式声明（`HealthResponse`、`CacheStatsResponse`、`PresetsResponse`、`RuleCatalogResponse`、`ProjectLoadResponse`、`ProjectBranchesResponse`、`BranchReportResponse`、`SampleDatasetResponse`、`SampleReportResponse` 与 `ErrorResponse`），同时在各检测器扩展字段载体上设置 `ConfigDict(extra="allow")` 保留完整领域证据。
- **开发者 CLI 架构（`backend/prisk/cli/`）**：
  - 采用标准库 `argparse` 实现零新增第三方依赖的统一命令分发（`main.py` → `check_cli.py` / `serve_cli.py`）；
  - `adapters/git_client.py` 新增 `resolve_repository_root`，使 `prisk check` 在 Git 仓库任意子目录均可只读定位工作树根目录；
  - `prisk check` 直接调用在线应用服务 `analyze_branches` 与统一报告渲染器 `render_json_report` / `render_markdown_report`，通过三点 Diff 只读分析已提交快照；
  - `prisk check` 门禁退出码契约：`0`（通过）、`1`（触发 `--fail-on` 或 `--max-score` 门禁，默认 `--fail-on high`）、`2`（参数、配置或 Git 仓库错误）；
  - `prisk serve` 封装 Uvicorn 启动与默认样本加载逻辑，支持 `--reload`（经由 `create_default_app` 工厂）及 `--with-frontend`（通过 `PRISK_API_ORIGIN` 环境变量向 Next.js 代理传递当前后端监听地址并在退出时回收子进程）。

### 契约与兼容性

- **HTTP API 路径升级**：全部端点从 `/api/*` 升级为 `/api/v1/*`，前端客户端与契约测试同步切换；旧 `/api/*` 路径不再挂载并返回统一 `404` 错误结构。
- **数据 Schema 与评分基线**：`prisk.diff.v2`、`prisk.structure.v2`、`prisk.rules.v2`、`config.snapshot.v2`（默认 `balanced` 指纹 `cf4dddce36803b54`）、`prisk.branch-report.v2` 与 `prisk.sample-report.v2` 保持不变。
- **既有入口兼容**：`python -m prisk.cli.web_cli` 保留为 `prisk serve` 代理，PyCharm 运行配置与既有本地脚本无需修改即可继续运行。

## 4. 交付物与改动清单

### 改动文件

- **FastAPI `/api/v1` 接口层与 Git 适配（`backend/prisk/adapters/`）**：
  - `adapters/api/errors.py`（新增）：`ApiException`、统一 `ErrorResponse` 构造器、`StarletteHTTPException` 映射与可复用 OpenAPI 错误声明；
  - `adapters/api/schemas.py`（修改）：补全 Pydantic v2 请求校验（阈值序关系、权重边界）与全部响应/错误模型；
  - `adapters/api/app.py`、`adapters/api/__init__.py`（修改）：`API_V1_PREFIX = "/api/v1"`、`OPENAPI_TAGS`、全链路统一异常处理器与 `create_default_app` 工厂；
  - `adapters/api/routers/{system,config,samples,projects,analysis,reports}.py`（修改）：切换至 `/api/v1` 挂载并声明 `summary`、`response_model` 与错误 `responses`；
  - `adapters/git_client.py`（修改）：新增只读 `resolve_repository_root`。
- **开发者统一 CLI 与包入口（`backend/`）**：
  - `backend/pyproject.toml`（修改）：声明 `[project.scripts] prisk = "prisk.cli.main:main"`；
  - `backend/prisk/__main__.py`（新增）：支持 `python -m prisk`；
  - `backend/prisk/cli/{main.py, check_cli.py, serve_cli.py}`（新增）：统一顶层 CLI、`prisk check` 终端/CI 门禁引擎与 `prisk serve` 服务/工作台启动器；
  - `backend/prisk/cli/{web_cli.py, __init__.py}`（修改）：`web_cli.py` 委托至 `serve_cli`。
- **前端对齐（`frontend/`）**：
  - `frontend/src/lib/api.ts`（修改）：所有请求迁移至 `/api/v1/*`；
  - `frontend/next.config.ts`（修改）：rewrite 目标支持 `PRISK_API_ORIGIN` 环境变量（默认 `http://127.0.0.1:8765`）。
- **测试与工程文档**：
  - `backend/tests/api/test_fastapi_routes.py`（修改）：升级 `/api/v1/*` 契约、OpenAPI Schema 与 `400/404/405/422/503` 统一错误断言；
  - `backend/tests/cli/{__init__.py, test_developer_cli.py}`（新增）：覆盖 `prisk check` 范围解析、子目录执行、门禁退出码矩阵、多格式输出与配置复现，以及 `prisk serve` / `web_cli` 启动与异常路径；
  - `README.md`、`docs/architecture.md`、`docs/operations.md`、`docs/tasks/041-fastapi-boundary-and-developer-cli.md`、`docs/tasks/README.md`（新增/修改）。

## 5. 验证与验收

### 验收要点

- 全部 12 个 REST 端点位于 `/api/v1/*`，旧 `/api/*` 返回统一 `404` 错误载荷；
- `400` / `404` / `405` / `422` / `503` 均严格输出 `{"error": {"code", "message", "status", "details"}}` 且不泄漏裸 `{"detail": ...}`；
- `/openapi.json` 包含全部 12 个 `/api/v1/*` 路径及具名 Pydantic v2 请求/响应/错误 Schema；
- `prisk.exe check` 在真实 Git 仓库及子目录上支持 `base..head` / `base...head` / `--base` / `--head`、`text` / `json` / `markdown` 与 `--fail-on` / `--max-score` 退出码契约（`0/1/2`）；
- `domain/` 零外层依赖与在线层零 `evaluation` 依赖静态守卫持续通过，24 条研究规则闭集黄金集 `79 / 79` 无回归。

### 执行检查

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| 后端全量单元测试（含 `/api/v1` 契约、开发者 CLI 与架构守卫） | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 217 tests` — **OK**（0 失败，0 错误） |
| 24 条研究规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **79 / 79**（`rules_covered: 24`, `pass_rate: 1.0`, `all_passed: true`） |
| 控制台命令实机冒烟 | `backend/.venv/Scripts/prisk.exe --version; backend/.venv/Scripts/prisk.exe check main~1..main --no-color --fail-on none` | **通过**（输出 `prisk 2.0.0` 与完整终端审计报告，退出码 `0`） |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 前端生产构建 | `npm --prefix frontend run build` | **通过**（Next.js 16.2.12 Turbopack 编译与静态预渲染成功） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

## 6. 已知限制与残余风险

- **静态分析边界**：`prisk check` 与 `/api/v1/analysis/branches` 均保持只读分析已提交 Git 快照（三点 Diff `base...head`），不扫描未提交工作区，也不执行跨文件调用图追踪。
- **结构级 Gatekeeper 保护**：在 `prisk check` 中即使通过 `--disable-rule` 禁用 `data.django_destructive_migration`，评分层的结构级 Gatekeeper 仍会对迁移中的 `DeleteModel` / `RemoveField` 执行一票抬升，如需仅输出报告而不阻断 CI，应显式传 `--fail-on none`。
- **工作台联动前置依赖**：`prisk serve --with-frontend` 依赖本机已安装 Node.js/`npm` 及仓库内 `frontend/` 目录完成 `npm --prefix frontend ci`；在仅安装后端包的纯 CI 环境中应单独运行 `prisk check` 或不带 `--with-frontend` 的 `prisk serve`。
