# Prisk-System Frontend

本目录是独立的 Next.js 16 + React 19 + TypeScript + Tailwind CSS v4 五模块交互审查前端（系统介绍 / 规则知识库 / 评分模型与策略 / 实证验证 / 代码审查工作台），包含组件、Hook、基于 OpenAPI 自动生成的强类型契约、规则示例与实证快照导出脚本、4 套 Node 单元测试及 npm 锁文件。前端仅通过 `next.config.ts` 的 `/api/*` rewrite 代理对接本地 FastAPI `/api/v1` 服务（`PRISK_API_ORIGIN`，默认 `http://127.0.0.1:8765`），不直接读取 Git 仓库或磁盘文件。

从仓库根目录运行：

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

检查、测试与构建命令：

```powershell
node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs frontend/tests/evaluation-view.test.mjs
backend/.venv/Scripts/python.exe frontend/scripts/export_evaluation_summary.py --check
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

如需从黄金基准或冻结实证产物刷新静态前端数据（`src/lib/rule-examples.json` / `src/lib/evaluation-summary.json`）：

```powershell
backend/.venv/Scripts/python.exe frontend/scripts/export_rule_examples.py
backend/.venv/Scripts/python.exe frontend/scripts/export_evaluation_summary.py
```

如需一键同时启动后端 API 与前端工作台，请运行 `uv run --project backend prisk serve --with-frontend --open`。
