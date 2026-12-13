# Prisk v2.0 多仓精选 DRF 交互式体验样本包

本目录存放随仓交付的 `drf-samples.jsonl.gz`（Schema `prisk.sample-bundle.v2`），收录来自三个真实开源 DRF 仓库、且与历史 136 条排除集及 `v1.4` 正式集严格物理隔离的 **36 条典型 PR**：

- **`netbox-community/netbox`**（Apache-2.0）：12 条（覆盖破坏性/不可逆迁移、非空收紧、唯一约束、ViewSet 动作与参数变更、路由删除、无超时 HTTP 请求、以及 140 类零配置自动解析的低危对照 `#5992`）；
- **`DefectDojo/django-DefectDojo`**（BSD-3-Clause）：12 条（覆盖 `db_migrations/` 破坏性/不可逆迁移、字段改名缺 `db_column`、Serializer `fields="__all__"`、`@user_passes_test` 鉴权装饰器移除、`get_queryset` 全表返回聚合、 `@csrf_exempt` 及低危对照）；
- **`inventree/InvenTree`**（MIT）：12 条（覆盖破坏性迁移、唯一约束、非空收紧、无超时外部请求、公开参数/路由变更、跨文件 `InvenTreeModelSerializer` 自动解析及低危对照）。

## 设计目的

- 为 Web 工作台首页 **「多仓精选 DRF 体验样本」** 提供开箱即用、零外部 Git 仓库依赖的完整 v2.0 体验；
- 每条 PR 均内嵌：
  - 完整行级 Diff（`files[].hunks`，单文件上限 600 行，支持行内风险定位与代码审查）；
  - 全量 **36 条活跃规则** 原始命中与完整三态终态（`Hit / NotFound / Unanalyzed`，`recorded`）；
  - 零配置跨文件基类解析诊断快照（`summary.framework_resolution`），开箱即可在概览页查看三仓自动追踪的继承链路；
  - 轻量 `threshold_structure` 节点（支持前端实时调整 `max_depth` / `min_length` 触发 Tier 1 规则重跑）；
  - 运行时默认以 `balanced` 预设（`exp_saturation_v1` 指数饱和标尺、`30/65` 阈值）实时重算，并支持切换 4 套 DRF 场景预设与按仓库筛选。

## 可复现重建命令

```powershell
$env:PYTHONPATH = "backend"
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli build-samples `
  docs/evaluation/formal-v2.0/runs/v2.0-multi-repo/curated-samples.jsonl `
  --local-repo "netbox-community/netbox=<PATH_TO_NETBOX_BARE_GIT>" `
  --local-repo "DefectDojo/django-DefectDojo=<PATH_TO_DEFECTDOJO_BARE_GIT>" `
  --local-repo "inventree/InvenTree=<PATH_TO_INVENTREE_BARE_GIT>" `
  --output backend/data/samples/drf-samples.jsonl.gz `
  --no-resume
```
