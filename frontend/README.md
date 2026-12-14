# Prisk-System Frontend

本目录是独立的 Next.js + React + TypeScript + Tailwind CSS v4 交互审查工作台，包含组件、Hook、基于 OpenAPI 自动生成的强类型契约及 npm 锁文件。前端仅通过 `next.config.ts` 的 `/api/*` rewrite 代理对接本地 FastAPI `/api/v1` 服务（`PRISK_API_ORIGIN`，默认 `http://127.0.0.1:8765`），不直接读取 Git 仓库或磁盘文件。

从仓库根目录运行：

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

检查与构建命令：

```powershell
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

如需一键同时启动后端 API 与前端工作台，请运行 `uv run --project backend prisk serve --with-frontend --open`。
