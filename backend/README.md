# Prisk-System Backend

本目录是独立的 Python 3.12+ 后端工作区（FastAPI + Pydantic v2 + Uvicorn），使用 `pyproject.toml` 与 `uv.lock` 管理单一虚拟环境 `backend/.venv`：

- `prisk/`：应用包，按 `domain/`（含 `rules/core/` 与 8 个 `rules/packs/` 插件规则包）、`services/`、`adapters/`、`evaluation/`、`cli/` 严格分层（CLI `--version` 与 API 版本均为 `2.2.0`）；
- `data/`：规则单一数据源 `rules/rule-registry.json`（`rule-registry.v2`，57 条活跃规则 + 5 条 `draft`）与 48 条双栈精选展示样本 `samples/drf-samples.jsonl.gz`（36 Django/DRF + 12 FastAPI）；
- `scripts/`：契约与文档同步脚本（`export_openapi.py`、`generate_rules_manual.py`）；
- `tests/`：按领域、插件契约、服务、接口契约、CLI 与离线评估分层的测试套件。

从仓库根目录运行：

```powershell
uv sync --project backend --locked --extra dev
uv run --project backend prisk serve
uv run --project backend prisk check main..HEAD --repo /path/to/python-repo
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
```
