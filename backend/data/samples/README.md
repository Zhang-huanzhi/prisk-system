# Prisk 多仓精选 DRF 交互式演示样本包

本目录存放随仓交付的 `drf-samples.jsonl.gz`（Schema `prisk.sample-bundle.v2`），收录来自三个真实开源 DRF 仓库、且与历史 136 条排除集及 `v1.4` 正式集严格物理隔离的 **36 条展示用典型 PR**（最近在 `Task 053` 按收紧后的静态覆盖边界口径全量重建）：

- **`netbox-community/netbox`**（Apache-2.0）：12 条（覆盖破坏性/不可逆迁移、非空收紧、唯一约束、ViewSet 动作与参数变更、路由删除、无超时 HTTP 请求，以及 140+ 类零配置自动解析的低危常规对照 `#5992`）；
- **`DefectDojo/django-DefectDojo`**（BSD-3-Clause）：12 条（覆盖 `db_migrations/` 破坏性/不可逆迁移、高危对照 `#4188`、中危对照 `#3757`、字段改名缺 `db_column`、Serializer `fields="__all__"`、`@user_passes_test` 鉴权装饰器移除、`get_queryset` 全表返回聚合及 `@csrf_exempt`）；
- **`inventree/InvenTree`**（MIT）：12 条（覆盖破坏性迁移与低分红线抬升对照 `#2890`、唯一约束、非空收紧、无超时外部请求、公开参数/路由变更及跨文件 `InvenTreeModelSerializer` 自动解析）。

> **样本定位区分**：本样本包（**36 条**）仅用于 Web 工作台免克隆交互体验、答辩演示与归档截图；正式实证评估规模为冻结于 [`docs/evaluation/formal-v2.0/`](../../../docs/evaluation/formal-v2.0/README.md) 的 **240 条**三仓隔离 PR（`v2.0.0` 基线），两者不混用统计。

## 关键统计（`Task 053` 重建后，默认 `balanced` 预设）

- **样本数与分级**：`36 / 36 ok`，`high 9 / medium 13 / low 14`（`gatekeeper_lift_prs = 9`）；
- **缺口收敛**：`summary.unanalyzed` 总项数由 `565 → 175`（`−69.0%`），其中 `path_classification_unavailable` `186 → 0`、`unsupported_structure_details` `142 → 15`、`missing_framework_context` `237 → 160`。

## 内嵌内容与用途

- 完整行级 Diff（`files[].hunks`，单文件上限 600 行，支持行内风险定位与独立滚动审查）；
- 全量 **36 条活跃规则** 原始命中与完整三态终态（`Hit / NotFound / Unanalyzed`，`recorded`）；
- 零配置跨文件基类解析诊断快照（`summary.framework_resolution`）；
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
