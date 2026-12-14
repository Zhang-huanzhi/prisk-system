# Prisk v2.0 多 DRF 开源仓实证评估资产（`formal-v2.0`）

> 状态：已随 [`docs/versions/v2.0.0/`](../../versions/v2.0.0/README.md) 冻结归档，不再回写实验数据。

本目录保存 Task `046` 针对 Prisk `v2.0.0`（零配置跨文件基类解析、36 条活跃规则、4 套 DRF 场景预设与 `exp_saturation_v1` 指数饱和评分标尺）的多仓库独立实证评估资产，与已冻结的 [`formal-v1.4/`](../formal-v1.4/README.md) 和 [`pilot-v1.1/`](../pilot-v1.1/README.md) 保持严格物理隔离。

## 目录结构

- [`protocol.md`](protocol.md)：三仓全量重抽样协议、物理隔离红线、本地 Bare 仓 A/B 消融方法与切片审阅口径。
- `datasets/`：三仓（`netbox-community/netbox`、`DefectDojo/django-DefectDojo`、`inventree/InvenTree`）全新抽取的 240 条隔离 PR 候选集与抽样清单（每仓 `60` 无偏随机 + `20` 靶向高危）。
- `runs/v2.0-multi-repo/`：
  - `reports-240-v2.jsonl`：默认零配置全量 36 规则批跑报告；
  - `reports-240-single-file.jsonl`：禁用跨文件基类追踪（`--disable-cross-file-resolution`）的单文件 A/B 对照基线；
  - `hit-slices-review.md`：真实命中代码切片透明审阅清单；
  - `rare-rules-existence-probe.json`：独立于 240 PR 无偏池的三仓主干历史稀缺高危新增规则存在性探测证据（6 / 8 条稀缺规则获 19 笔真实提交切片实证）；
  - `v2-empirical-report.md` / `.json`：v2.0 实证评估简报（盲区压降、新规则命中与误报审阅、稀缺规则历史存在性实证、4 预设区分度与评分分布）；
  - `curated-samples-manifest.json`：随仓 36 条多仓精选 DRF 体验样本的筛选矩阵与场景覆盖清单。
