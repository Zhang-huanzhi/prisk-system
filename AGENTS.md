# Prisk-System 工程协作规范

## 1. 仓库边界

- `Prisk-System/` 为独立 Git 仓库根目录。
- 上一级 `Prisk/` 笔记工作区以及同级目录不属于本仓库，不进行读写。
- `backend/` 为 Python 工作区，包含 `prisk/`、`scripts/`、`data/`、`tests/`、`pyproject.toml` 和 `uv.lock`。
- `frontend/` 为 Next.js 工作区。
- `docs/` 保存工程规范、技术蓝图、任务记录、规则手册与卡片资产、契约 Schema、实证资产与阶段归档。

## 2. 文档职责分工

- `README.md`：英文对外门面与 3 分钟快速上手指南。
- `docs/blueprint.md`：目标系统技术规格原文，定义系统原语与长远边界。
- `docs/architecture.md`：当前工程实现架构与接口契约说明。
- `docs/operations.md`：本地初始化、`prisk serve`/`prisk check` 与验证手册。
- `docs/standards/`：开发流程、任务与分支规范、推进大纲与文档结构。
- `docs/rules/`：基于 `RuleSpec` 自动生成的 DRF 规则参考手册（`README.md`）、卡片模板（`rule-card-template.md`）、规则卡片与基类解析规范（`known-framework-bases.md`）。
- `docs/schemas/`：FastAPI OpenAPI 契约（`openapi-v1.json`）与规则元数据 JSON Schema（`rule-metadata.schema.json`）。
- `docs/evaluation/`：冻结实证资产（`pilot-v1.1`、`formal-v1.4`、`formal-v2.0` 物理隔离）。
- `docs/tasks/`：当前活动任务与标准任务模板。
- `docs/adr/`：长期架构决策记录（仅记易被后续会话推翻的跨模块/长期契约拍板）与轻量模板 `_adr-template.md`。
- `docs/versions/`：已冻结的阶段归档记录（`v1.0.0/`、`v1.1.0/`、`v1.2.0/`、`v1.3.0/`、`v1.4.0/`、`v2.0.0/`、`v2.1.0/`），冻结后不回写新行为。

## 3. 开发与任务工作流

- 任何变更均须对应一条任务记录，文件格式为 `docs/tasks/NNN-short-name.md`。
- 任务须包含 YAML 前言字段：`task_id`、`target_version`、`title`、`status`、`branch`、`date`。
- 分支与任务一对一绑定，命名形式为 `<type>/<三位任务编号>-<短英文名>`（类型限 `feat`, `fix`, `docs`, `refactor`, `chore`, `exp`）。
- **开工门禁（Hard Stop）**：未经用户确认前，禁止修改任何源码或核心文档。开启新任务时，须先建分支并**仅**编写 `docs/tasks/NNN-short-name.md` 第 1–2 节（`status: "In Progress"`），随后停止操作等待用户确认；确认后再实施变更、跑检查并补齐第 3–4 节（仅列关键入口与既有测试改动理由，不罗列全量文件清单）。以下两种情况免二次确认：① 用户已通过 `/plan` 批准等价方案；② 用户明确指令跳过确认直接实施。
- 仅当变更涉及易被后续会话推翻的长期架构或契约拍板时，提议补充一条轻量 ADR（`docs/adr/`）；做架构或契约改动前先查看 `docs/adr/README.md`。
- 规则卡片编写须遵循 `docs/rules/rule-card-template.md` 标准结构，字段及枚举须与 `docs/schemas/rule-metadata.schema.json` 保持一致；修改规则元数据、绑定或预设后同步运行 `backend/scripts/generate_rules_manual.py`。
- 文档记录以事实陈述为主，避免跨任务嵌套递归的免责语句。
- 阶段里程碑收工时，已完成任务文档（自 `v2.1.0` 起含收工归档任务本身）迁入 `docs/versions/<version>/tasks/`，活动阶段蓝图迁入 `docs/versions/<version>/` 根目录。

## 4. 本地环境与执行命令

- Python 环境仅使用 `backend/.venv`，不在仓库根目录创建虚拟环境。
- 本地执行优先使用 `backend/.venv/Scripts/python.exe`。
- 变更完成后按实际改动范围运行对应检查（纯文档任务仅需 `git diff --check` 与链接/边界核查，不机械执行无关的代码测试或构建）：

```powershell
backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py --check
backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend
$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench
node --test frontend/tests/rule-browser.test.mjs frontend/tests/scoring-model.test.mjs frontend/tests/workbench-insights.test.mjs
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
git diff --check
```

## 5. 交付边界

- 不自动执行 `git commit`、`git push`、合并 PR 或创建 Git Tag。
- 提交、推送、合并与打标签均由用户在本地确认并执行。
