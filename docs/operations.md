# Prisk-System 本地运维手册

Prisk-System 是本地离线工具，不包含云端部署、数据库、账号或生产服务器运维。

## 初始化

```powershell
uv sync --project backend --locked
npm --prefix frontend ci
```

如需运行后端 FastAPI 接口契约测试（依赖 `httpx`）：

```powershell
uv sync --project backend --locked --extra dev
```

## 启动与日常 CLI

API（FastAPI `/api/v1` + Uvicorn，默认监听 `127.0.0.1:8765`）：

```powershell
uv run --project backend prisk serve
# 或一键联动启动前端工作台并自动打开浏览器：
uv run --project backend prisk serve --with-frontend --open
```

API 启动后提供：

- 健康检查：`http://127.0.0.1:8765/api/v1/health`
- OpenAPI 交互文档：`http://127.0.0.1:8765/docs`（`/redoc`、`/openapi.json`）
- 离线体验样本：默认加载随仓交付的 `backend/data/samples/drf-samples.jsonl.gz`（36 条多仓精选 DRF 真实 PR，覆盖 NetBox / DefectDojo / InvenTree，完整对齐 36 条活跃规则与零配置基类解析快照；可通过 `--no-samples` 禁用），不读取冻结文档目录或上一级笔记工作区。

本地终端与 CI 门禁检查（只读三点 Diff，零配置自动解析仓内 DRF 自定义基类）：

```powershell
uv run --project backend prisk check main..HEAD
uv run --project backend prisk check main..HEAD --preset security_focus --fail-on high --format json
# 可选：显式指定第三方基类映射配置文件（默认自动发现仓库根目录 .prisk.toml 或 pyproject.toml [tool.prisk]）
uv run --project backend prisk check main..HEAD --project-config .prisk.toml
```

旧入口 `uv run --project backend python -m prisk.cli.web_cli` 保留为 `prisk serve` 兼容代理。

前端（如需独立启动）：

```powershell
npm --prefix frontend run dev
```

生产构建检查后可使用 `npm --prefix frontend run start`。

在 PyCharm 中选择 `Prisk Full Stack` 可同时启动后端 API 和前端开发服务器；也可以分别运行 `Prisk Backend API` 与 `Prisk Frontend Dev`。

## 检查与验证

修改 FastAPI Pydantic Schema 后，同步导出 OpenAPI 契约并刷新前端 TypeScript 类型：

```powershell
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py
npm --prefix frontend run gen:types
```

全量检查与回归命令：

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

`eval_cli` 的输入和输出路径均由命令参数显式指定；生成产物写入调用方指定路径，仓库不保留大型临时实验数据或旧版演示报告目录。

## 工作区保护

- 不对被分析仓库执行 checkout、fetch、merge、pull、reset 或其他状态修改；
- 不把工作区未提交改动纳入分支审计；
- `.venv`、`.uv-cache`、`frontend/node_modules`、`frontend/.next`、npm 缓存、`backend/tests/_tmp` 和 `backend/tests/_runtime` 不进入 Git；
- 不把本地凭证、完整实验仓库或 API 缓存复制进代码仓库；运行时冻结样本只保留已脱敏、可复核的必要产物；
- 恢复时重新克隆代码仓库、运行 `uv sync --project backend --locked` 和 `npm --prefix frontend ci`；真实评估数据由调用方显式传入，不要求存在上级笔记工作区。
