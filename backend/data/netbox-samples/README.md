# Prisk v1.4 冻结 NetBox 交互式体验样本包

本目录存放随仓交付的 `netbox-prs.jsonl.gz`，包含 `v1.4-formal` 正式评估中与历史 136 条样本严格物理隔离的 **48 条真实 NetBox PR**（`netbox_random` 随机抽样 36 条 + `netbox_targeted` 靶向抽样 12 条）。

## 设计目的

- 为 Web 工作台首页 **「加载冻结 NetBox 样本」** 提供开箱即用、零外部 Git 仓库依赖的完整体验；
- 每条 PR 均保留离线净化的 `v1.4` 预录快照，包含：
  - 完整行级 Diff（`files[].hunks`，支持 GitHub 风格代码审查与「定位代码」行级高亮）；
  - 预录的 24 条研究规则原始命中与完整三态终态（`Hit / NotFound / Unanalyzed`，`recorded`）；
  - 轻量 `threshold_structure` 节点（支持在前端实时调整 `max_depth`、`min_length` 触发 Tier 1 规则重跑）；
  - 运行时默认以 `balanced` 预设（`exp_saturation_v1` 指数饱和标尺、`30/65` 阈值）实时重算，并支持切换 4 套 DRF 场景预设与自定义权重重排。

## 可复现重建命令

```powershell
$env:PYTHONPATH = "backend"
backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli build-samples `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-a.jsonl `
  docs/evaluation/formal-v1.4/runs/v1.4-formal/netbox-track-b.jsonl `
  --output backend/data/netbox-samples/netbox-prs.jsonl.gz `
  --no-resume
```
