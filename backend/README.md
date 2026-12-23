# Prisk-System Backend

本目录是独立的 Python 3.12+ 后端工作区（FastAPI + Pydantic v2 + Uvicorn），使用 `pyproject.toml` 与 `uv.lock` 管理单一虚拟环境 `backend/.venv`：

- `prisk/`：应用包，按 `domain/`、`services/`、`adapters/`、`evaluation/`、`cli/` 严格分层（CLI `--version` 与 API 版本均为 `2.1.0`）；
- `data/`：规则单一数据源 `rules/rule-registry.json` 与 36 条精选 DRF 展示样本 `samples/drf-samples.jsonl.gz`；
- `scripts/`：契约与文档同步脚本（`export_openapi.py`、`generate_rules_manual.py`）；
- `tests/`：按领域、服务、接口契约、CLI 与离线评估分层的测试套件。

从仓库根目录运行：

```powershell
uv sync --project backend --locked --extra dev
uv run --project backend prisk serve
uv run --project backend prisk check main..HEAD --repo /path/to/drf-repo
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
```
