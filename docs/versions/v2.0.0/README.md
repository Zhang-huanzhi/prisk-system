# Prisk-System v2.0.0 版本基线与冻结归档

| 项目 | 内容 |
| --- | --- |
| 版本 | v2.0.0 |
| 阶段定位 | 全栈架构去历史化、DRF 零配置基类解析、36 条活跃规则与多仓实证闭环 |
| 状态 | Frozen / Release Closure |
| 归档任务 | Task 039（v1.4 衔接）及 Task 040–046，归档于 [tasks/](tasks/) |

本目录冻结归档 Prisk-System `v2.0.0` 的全部工程重构、规则库扩容、DRF 零配置基类解析、场景预设与指数饱和标尺重塑、三仓 240 条隔离 PR 实证评估及 36 条多仓精选交互样本交付记录。本目录冻结后不回写新行为，后续维护或扩展任务在 `docs/tasks/` 中新建。

---

## 一、 版本核心成果

1. **后端去历史化、纯领域分层与 FastAPI `/api/v1` 标准化（Task 040、041）**：
   - 彻底清理早期 `v1.0` 演示规则、`legacy_baseline`、`stage03..08` 编号与双轨协同字段，重建 `domain/`（零外层 import）、`services/`、`adapters/`、`evaluation/`（与在线核心完全解耦）与 `cli/` 分层，引入 `LanguageParser` / `ParserRegistry` 多语言解析协议与 `DiffProvider` / `SourceLoader` 纯领域端口。
   - HTTP 层迁移至 FastAPI + Pydantic v2 + Uvicorn，标准化 12 个 `/api/v1/*` 强类型端点、统一错误结构与 `/docs` OpenAPI 文档；交付统一开发者 CLI（`prisk check base..head` 与 `prisk serve --with-frontend --open`）。

2. **前端工作台模块化与前后端 OpenAPI 强类型同步（Task 040、042）**：
   - 拆解单体前端为模块化架构（`types/`、`lib/`、`hooks/`、`components/{layout,source,overview,code-review,rules,policy,shared}/`），保持 GitHub Primer 视觉规范并落地顶栏原地切换分支、Diff 行内风险批注卡片、`1/N` 证据步进器与大 PR「规则 → 文件 → 节点」两级折叠聚合。
   - 打通 FastAPI `/api/v1` → [`docs/schemas/openapi-v1.json`](../../schemas/openapi-v1.json) → `frontend/src/types/generated/openapi.ts` 自动生成与双端漂移守卫。

3. **零配置 DRF/Django 基类自动解析与可选项目配置（Task 043）**：
   - 彻底移除领域层中对 NetBox 私有基类的硬编码，补全原生 Django / DRF 分层闭集及非目标生态标准基类闭集。
   - 落地纯领域静态继承链解析器 `BaseResolutionEngine`，零配置自动追踪同文件与仓内跨文件导入及 `__init__.py` 重导出，严格守住三态诚实性（绝不按类名后缀猜测）；新增基于 Python 3.12 标准库 `tomllib` 的完全可选 `.prisk.toml` / `pyproject.toml [tool.prisk]` 配置机制。

4. **36 条 DRF/Django/后端规则扩容、噪声治理与预设/标尺重塑（Task 044、045）**：
   - 新增 12 条高频高危 DRF/Django/Python 后端规则（活跃规则由 24 条扩容至 **36 条**），治理 5 条历史规则噪声与盲区并使 `code.global_mutable_state` 收敛后恢复默认启用；闭集黄金基准扩容至 **`118 / 118`** 全部通过。
   - 废除名不副实的 `framework_upgrade`，重塑 4 套真正拉开子集与权重区分度的 DRF 场景预设（`balanced` 36 规则、`security_focus` 18 规则、`release_migration` 16 规则、`daily_review` 20 规则）；引入分母无关的指数饱和百分制（`exp_saturation_v1`，锚点 `k=12`）与严格受 `enabled_rules` 约束的 Gatekeeper 精准门控。

5. **三仓 240 条隔离 PR 实证复验、稀缺规则历史探测与 36 条精选样本包（Task 046）**：
   - 在 `netbox-community/netbox`、`DefectDojo/django-DefectDojo` 与 `inventree/InvenTree` 三仓全新抽取 **240 条** 物理隔离 PR（`240 / 240 ok`）完成受控 A/B 消融，零配置跨文件解析自动追踪 **415** 个仓内自定义类，将 `unlisted` 未解析类压降 **39.9%**、`missing_framework_context` 规则盲区压降 **24.2%**；实证资产冻结于 [`docs/evaluation/formal-v2.0/`](../../evaluation/formal-v2.0/README.md)。
   - 结合 240 PR 切片审阅与独立三仓主干历史稀缺规则探测（6 / 8 条获 19 笔真实提交实证），全库 **34 / 36** 条活跃规则晋升为 `validated`（仅余 2 条三仓自然零出现规则诚实保持 `implemented`）。
   - 随仓交付 36 条三仓精选 DRF 交互体验样本包 [`backend/data/samples/drf-samples.jsonl.gz`](../../../backend/data/samples/README.md)。

6. **文档去历史化、单一数据源规则手册与版本收工（Task 047）**：
   - 重写英文根 `README.md`、中文 `docs/architecture.md` 与 `docs/operations.md`，以基于 `RuleSpec` + `PRESETS` 自动生成的 [DRF 规则参考手册](../../rules/README.md)（配合 `generate_rules_manual.py --check` 漂移守卫）取代手工拼凑的旧状态看板，并完成本冻结归档。

---

## 二、 特别说明：Task 039 衔接性质

Task 039（`v1.4 阶段里程碑冻结归档与全仓文档对齐`）属于 `v1.4.0` 的收尾归档任务，因 `docs/versions/v1.4.0/` 冻结后不回写新文件，沿用 `v1.3.0`（Task `025`）与 `v1.4.0`（Task `030`）的归档惯例，本次将 Task `039` 连同 `v2.0.0` 的 Task `040`–`046` 一并迁入本目录 `tasks/`，保持全仓已归档任务编号（`001`–`046`）连续完整。

---

## 三、 归档任务索引（Task 039–046）

| 任务 | 标题 | 分支 | 状态 | 目标版本 |
| :---: | :--- | :--- | :---: | :---: |
| 039 | [v1.4 阶段里程碑冻结归档与全仓文档对齐](tasks/039-v14-milestone-closure.md) | `docs/039-v14-milestone-closure` | Accepted | v1.4.0 |
| 040 | [v2.0.0 全方面架构去历史化、FastAPI 迁移与前端交互重构](tasks/040-v2-architecture-and-ux-overhaul.md) | `refactor/040-v2-architecture-and-ux-overhaul` | Accepted | v2.0.0 |
| 041 | [FastAPI /api/v1 接口层标准化与开发者统一 CLI](tasks/041-fastapi-boundary-and-developer-cli.md) | `feat/041-fastapi-boundary-and-developer-cli` | Accepted | v2.0.0 |
| 042 | [前端工作台模块化深化、前后端类型契约打通与大 PR 证据聚合](tasks/042-frontend-workbench-modularization.md) | `refactor/042-frontend-workbench-modularization` | Accepted | v2.0.0 |
| 043 | [DRF 零配置基类自动解析与可选项目配置](tasks/043-drf-zero-config-base-resolution.md) | `feat/043-drf-zero-config-base-resolution` | Accepted | v2.0.0 |
| 044 | [DRF 核心高价值规则库补齐与噪声治理](tasks/044-drf-core-rules-expansion.md) | `feat/044-drf-core-rules-expansion` | Accepted | v2.0.0 |
| 045 | [DRF 场景预设重塑与评分标尺优化](tasks/045-drf-presets-and-scoring-refinement.md) | `feat/045-drf-presets-and-scoring-refinement` | Accepted | v2.0.0 |
| 046 | [多 DRF 开源仓实证复验与内置体验样本刷新](tasks/046-drf-multi-repo-validation-and-samples.md) | `exp/046-drf-multi-repo-validation-and-samples` | Accepted | v2.0.0 |

归档任务原件见 [tasks/](tasks/) 子目录；核心实证与工程指标见 [v2.0.0 基线摘要](00-baseline-summary.md)。
