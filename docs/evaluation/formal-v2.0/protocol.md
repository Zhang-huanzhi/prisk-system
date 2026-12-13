# Prisk v2.0 多 DRF 开源仓实证评估协议（`protocol.md`）

## 1. 评估目标与边界

本轮实证围绕 Prisk `v2.0.0` 的四项核心升级展开量化检验：

1. **零配置跨文件基类自动解析对盲区的压降（Task `043`）**：在彻底移除 NetBox 私有硬编码后，基于三仓完整本地 `--bare` Git 提交树运行严格控制变量 A/B 对比（`--disable-cross-file-resolution` 单文件基线 vs 默认零配置多跳解析），直接统计 `unlisted` 基类数、`missing_framework_context` 规则×PR 次数降幅以及从盲区转化为真实 `Hit` / `NotFound` 的数量；
2. **新增 12 条 DRF/Django/安全规则与治噪规则的真实体检（Task `044`）**：在三仓 180 条无偏随机 PR 上观测自然触发率与误报倾向，在 60 条靶向高危 PR 上验证稀缺高危场景捕获能力，并逐类审阅全部真实 `Hit` 代码切片；
3. **4 套 DRF 场景预设区分度与 `exp_saturation_v1` 分布审计（Task `045`）**：在 240 条多仓语料上量化 `balanced` / `security_focus` / `release_migration` / `daily_review` 两两分级差异率与平均绝对分差，核验 `exp_saturation_v1` 得分展开与 Gatekeeper 独立净抬升；
4. **多仓精选 DRF 离线体验样本包构建**：从三仓实证池挑选覆盖迁移、鉴权、Serializer、路由、安全异味、零配置跨文件解析与低危对照的 36 条典型 PR，随仓交付 `backend/data/samples/drf-samples.jsonl.gz`。

## 2. 三仓组合与全量重抽样设计（目标 240 PR）

| 仓库 (`repo`) | 许可证 | 架构代表性 | 无偏随机 (`track_a_random`) | 靶向高危 (`track_b_targeted`) | 合计 |
| :--- | :---: | :--- | :---: | :---: | :---: |
| **`netbox-community/netbox`** | Apache-2.0 | 深度自定义基类封装（`NetBoxModelViewSet` / `PrimaryModelSerializer` / `NetBoxModel`） | **60** | **20** | **80** |
| **`DefectDojo/django-DefectDojo`** | BSD-3-Clause | 大型 DRF 安全管理平台（权限、配置、迁移、外部请求密集） | **60** | **20** | **80** |
| **`inventree/InvenTree`** | MIT | 标准风格 Django + DRF（`generics.*` + `ModelViewSet` + `ModelSerializer` + 1–2 跳项目 Mixin） | **60** | **20** | **80** |
| **合计** | — | **3 个真实开源 DRF 仓库** | **180** | **60** | **240** |

### 物理隔离与去重红线

1. **历史永久排除**：NetBox 严格通过 `eval_cli check-isolation` 排除 `docs/evaluation/formal-v1.4/exclusion-list.json` 中的全部 136 条历史 PR（`v1.0.0` 120 + `v1.1.0` 16）；
2. **与 v1.4 正式集隔离**：NetBox 与 DefectDojo 抽样时额外传入 `--exclude-from docs/evaluation/formal-v1.4/runs/v1.4-formal-scaleup/reports-152.jsonl`，确保本轮 240 条 PR 均为全新未见样本；
3. **跨轨道去重**：每仓 `track_b_targeted` 抽样时额外排除本仓 `track_a_random` 已入选 PR，杜绝随机集与靶向集交叉污染；
4. **纳入标准**：已合并 PR（`is:pr is:merged`）、至少改动 1 个 `.py` 文件、非 Bot 与非 `Release ` 合并单、具备合法 40 位 SHA 与 `merge_commit_sha`、单 PR 变更文件数 `<= 80`。

### 分层与靶向参数

- **确定性种子**：`seed = 20261213`；
- **随机轨道时间窗（4 窗分层）**：`2021-01-01..2022-06-30`、`2022-07-01..2023-12-31`、`2024-01-01..2025-06-30`、`2025-07-01..2026-12-13`；
- **靶向轨道检索词**：覆盖迁移与 DRF 核心高危主题（`migrations`、`permission_classes`、`ModelSerializer`、`RunPython`、`requests` / `REST_FRAMEWORK` / `csrf_exempt`）。

## 3. 执行与复现口径

- 全部 240 条 PR 在本地完整 `--bare` 克隆仓上执行 `eval_cli run-batch --local-repo ...`，直接消费 `merge_commit^1..merge_commit` 完整提交树；
- A/B 对照在同一批 240 条 PR 与同一份本地仓上分别运行默认零配置与 `--disable-cross-file-resolution`，确保差异严格归因于跨文件 1–2+ 跳继承解析；
- 若切片审阅发现明确机械误报，实施定向 AST 规则收敛、补齐单元测试与黄金基准后，全量重跑 240 条 PR 刷新最终简报。
