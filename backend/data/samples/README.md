# Prisk 多技术栈交互式演示样本包（Django / DRF + FastAPI）

本目录存放随仓交付的 `drf-samples.jsonl.gz`（为保持默认路径兼容沿用该文件名，Schema `prisk.sample-bundle.v2`），收录来自五个开源仓库共 **48 条展示用典型 PR**（36 条 Django / DRF + 12 条 FastAPI 生态）：

### Django / DRF 仓库（36 条）

与历史 136 条排除集及 `v1.4` 正式集物理隔离（按 `Task 053` 收紧后的覆盖边界与 `Task 065` 控制流作用域聚合口径构建）：

- **`netbox-community/netbox`**（Apache-2.0）：12 条（覆盖破坏性/不可逆迁移、非空收紧、唯一约束、ViewSet 动作与参数变更、路由删除、无超时 HTTP 请求，以及 140+ 类零配置自动解析的低危常规对照 `#5992`）；
- **`DefectDojo/django-DefectDojo`**（BSD-3-Clause）：12 条（覆盖 `db_migrations/` 破坏性/不可逆迁移、高危对照 `#4188`、中危对照 `#3757`、字段改名缺 `db_column`、Serializer `fields="__all__"`、`@user_passes_test` 鉴权装饰器移除、`get_queryset` 全表返回聚合及 `@csrf_exempt`）；
- **`inventree/InvenTree`**（MIT）：12 条（覆盖破坏性迁移与低分红线抬升对照 `#2890`、唯一约束、非空收紧、无超时外部请求、公开参数/路由变更及跨文件 `InvenTreeModelSerializer` 自动解析）。

### FastAPI 生态仓库（12 条，均选 Apache-2.0 许可仓库）

抽选自 [`docs/evaluation/formal-v2.2/`](../../../docs/evaluation/formal-v2.2/README.md) 公开实证队列（排除 AGPL-3.0 许可仓库以避免随仓分发差异代码合规风险）：

- **`Netflix/dispatch`**（Apache-2.0，根级 `pyproject.toml`）：6 条（`#2800` 高危破坏性迁移 + 级联删除 + Pydantic 契约变更、`#2913` 低分红线抬升与控制流深度、`#3545` 级联删除与必填字段、`#2472` `response_model=None` 移除、`#2226` 路由契约变更、`#2966` 常规 0 分对照）；
- **`polarsource/polar`**（Apache-2.0，Monorepo `server/pyproject.toml`）：6 条（`#1237` 紧凑高危破坏性迁移 + SQLAlchemy 列变更 + Pydantic 契约、`#2988` 高危非空收紧与表锁、`#1380` 不可逆迁移与原始 SQL、`#8173` / `#8183` Pydantic 字段与静默吞异常对照、`#2989` 常规 0 分对照）。

> **样本定位区分**：本样本包（**48 条**）仅用于 Web 工作台免克隆交互体验与演示；正式双栈实证评估资产冻结于 [`docs/evaluation/formal-v2.0/`](../../../docs/evaluation/formal-v2.0/README.md)（DRF 240 条）与 [`docs/evaluation/formal-v2.2/`](../../../docs/evaluation/formal-v2.2/README.md)（FastAPI 240 条），两者不混用统计。

## 关键统计（默认 `balanced` 预设）

- **样本数与分级**：`48 / 48 ok`，`high 13 / medium 19 / low 16`（`gatekeeper_lift_prs = 12`）；
  - Django / DRF（36 条，激活 4 包 36 条规则）：`high 9 / medium 13 / low 14`，`gatekeeper_lift_prs = 9`；
  - FastAPI 生态（12 条，依赖清单自动探测激活 6 包 34 条规则）：`high 4 / medium 6 / low 2`，`gatekeeper_lift_prs = 3`。

## 内嵌内容与用途

- 完整行级 Diff（`files[].hunks`，单文件上限 600 行，支持行内风险定位与独立滚动审查）；
- 按每条 PR 所属技术栈全量预录的活跃规则原始命中与完整三态终态（`Hit / NotFound / Unanalyzed`，`recorded`）；
- 技术栈自动探测与基类解析诊断快照（DRF 样本含 `summary.framework_resolution`；FastAPI 样本含 `summary.pack_resolution` 依赖清单与未覆盖依赖列表）；
- 轻量 `threshold_structure` 节点（支持前端实时调整 `max_depth` / `min_length` 触发 Tier 1 规则重跑）；
- 运行时默认以 `balanced` 预设（`exp_saturation_v1` 指数饱和标尺、`30/65` 阈值）实时重算，并支持切换 4 套场景预设、按技术栈或仓库筛选以及跨技术栈无损切换。

## 可复现重建命令

```powershell
$env:PYTHONPATH = "backend"
# 1. 重建 Django / DRF 36 条样本
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli build-samples `
  docs/evaluation/formal-v2.0/runs/v2.0-multi-repo/curated-samples.jsonl `
  --local-repo "netbox-community/netbox=<PATH_TO_NETBOX_BARE_GIT>" `
  --local-repo "DefectDojo/django-DefectDojo=<PATH_TO_DEFECTDOJO_BARE_GIT>" `
  --local-repo "inventree/InvenTree=<PATH_TO_INVENTREE_BARE_GIT>" `
  --output backend/data/samples/drf-samples.jsonl.gz `
  --no-resume

# 2. 按同样 build-samples 管线从 Netflix/dispatch 与 polarsource/polar 本地裸仓生成 12 条 FastAPI 样本并合并写入
```
