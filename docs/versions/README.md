# 版本索引

版本目录只收录已经冻结的档案。每个版本说明范围、冻结状态，以及任务索引。

目标系统规格见 [核心蓝图](../blueprint.md)。当前实现见 [架构说明](../architecture.md)。活动任务见 [活动任务](../tasks/README.md)。

## v1.0.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v1.0.0/](v1.0.0/README.md) |
| 范围 | 阶段 01–08 的基线、验收记录和经筛选的可复核产物 |
| 冻结 | Frozen / Baseline |
| 任务索引 | 阶段 01–08 是历史阶段档案，无 T00X 编号任务 |

### 档案文件

- [README](v1.0.0/README.md)
- [基线摘要](v1.0.0/00-baseline-summary.md)
- 阶段 01–08 计划与结论（详见 [v1.0.0 目录](v1.0.0/README.md)）

## v1.1.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v1.1.0/](v1.1.0/README.md) |
| 范围 | 规则知识库全集（26 张规范化规则卡片）、结构可行性筛选（3 分类）、真实 PR 先导摸底协议（16 条 NetBox 样本）、14 条运行时规则显式三态执行（Hit/NotFound/Unanalyzed）、所有者门槛收口决策（`yes with carve-outs`） |
| 冻结 | Frozen / Milestone Archive |
| 任务索引 | 包含 Task 001 至 018 任务记录，归档于 [tasks/](v1.1.0/tasks/) |

### 档案文件

- [README](v1.1.0/README.md)
- [基线摘要](v1.1.0/00-baseline-summary.md)
- [v1.1 迭代入口总结](v1.1.0/v1.1-entry.md)
- [已归档任务 001–018](v1.1.0/tasks/)

## v1.2.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v1.2.0/](v1.2.0/README.md) |
| 范围 | 核心规则实现与三态引擎能力闭环（残余检测器合同对齐、15 条高价值草稿规则检测器分批落地、24 张卡片晋升为 `implemented`、运行时 29 条规则显式三态执行、Gatekeeper 一票抬升、标准任务模板规范化） |
| 冻结 | Frozen / Milestone Archive |
| 任务索引 | 包含 Task 019 至 024 任务记录，归档于 [tasks/](v1.2.0/tasks/) |

### 档案文件

- [README](v1.2.0/README.md)
- [基线摘要](v1.2.0/00-baseline-summary.md)
- [v1.2 迭代入口总结](v1.2.0/v1.2-entry.md)
- [已归档任务 019–024](v1.2.0/tasks/)

## v1.3.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v1.3.0/](v1.3.0/README.md) |
| 范围 | 动态交互工作台、快照局部重跑与可复现审查报告（运行时配置解耦、5 套场景预设体系、规则内部参数动态注入、三级快照局部重跑缓存、可复现配置快照 `config.snapshot.v1` 固化与报告导出、GitHub Primer 审查工作台深度重构） |
| 冻结 | Frozen / Milestone Archive |
| 任务索引 | 包含 Task 025 至 029 任务记录，归档于 [tasks/](v1.3.0/tasks/) |

### 档案文件

- [README](v1.3.0/README.md)
- [基线摘要](v1.3.0/00-baseline-summary.md)
- [v1.3 迭代入口总结](v1.3.0/v1.3-entry.md)
- [已归档任务 025–029](v1.3.0/tasks/)

## v1.4.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v1.4.0/](v1.4.0/README.md) |
| 范围 | 规模型实证打靶、高噪治理与默认权重校准（136 条物理隔离校验、`ADR-0002` 四步务实验证闭环、24 条研究规则三方对齐与 79 用例闭集黄金验证集、152 条跨 3 仓 4 轨实证评估与稳健性审计、`code.global_mutable_state` 默认禁用与两处误报修复、4 套场景预设权重校准固化、23 条规则晋升 `validated`、48 条冻结 NetBox 体验样本包） |
| 冻结 | Frozen / Milestone Archive |
| 任务索引 | 包含 Task 030 至 038 任务记录，归档于 [tasks/](v1.4.0/tasks/) |

### 档案文件

- [README](v1.4.0/README.md)
- [基线摘要](v1.4.0/00-baseline-summary.md)
- [v1.4 迭代入口总结](v1.4.0/v1.4-entry.md)
- [已归档任务 030–038](v1.4.0/tasks/)

## v2.0.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v2.0.0/](v2.0.0/README.md) |
| 范围 | 全栈架构去历史化与 FastAPI `/api/v1` 契约标准化、开发者统一 CLI（`prisk check` / `prisk serve`）、前端模块化与 OpenAPI 强类型同步、零配置跨文件 DRF 基类自动解析与可选 `.prisk.toml`、36 条活跃规则（`34 validated / 2 implemented`）与噪声治理、4 套 DRF 场景预设与 `exp_saturation_v1` 指数饱和标尺、240 条三仓隔离实证与 36 条精选样本包、基于 `RuleSpec` 自动生成的 DRF 规则参考手册 |
| 冻结 | Frozen / Release Closure |
| 任务索引 | 包含 Task 039（v1.4 衔接）及 Task 040–046 任务记录，归档于 [tasks/](v2.0.0/tasks/) |

### 档案文件

- [README](v2.0.0/README.md)
- [基线摘要](v2.0.0/00-baseline-summary.md)
- [已归档任务 039–046](v2.0.0/tasks/)

## v2.1.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v2.1.0/](v2.1.0/README.md) |
| 范围 | 系统展示面与自解释体系升级：全量规则卡片元数据 API（13 个 `/api/v1` 端点）、统一品牌与四模块顶层导航（系统介绍 / 规则知识库 / 评分模型与策略 / 代码审查工作台）、饱和曲线与单次白盒算分透明化、工作台降噪与 4 类典型案例导览、静态覆盖边界收紧与 `Unanalyzed` 双层分层呈现、跨模块可用性回归、前后端版本统一升至 `2.1.0` 与 7 张 `1280×720` 内置样本演示截图 |
| 冻结 | Frozen / Release Closure |
| 任务索引 | 包含 Task 047（`v2.0.0` 最后衔接）及 Task 048–055（含收工归档任务本身），归档于 [tasks/](v2.1.0/tasks/) |

### 档案文件

- [README](v2.1.0/README.md)
- [基线摘要](v2.1.0/00-baseline-summary.md)
- [v2.1 演进蓝图](v2.1.0/v2.1-blueprint.md)
- [演示截图（assets/）](v2.1.0/assets/)
- [已归档任务 047–055](v2.1.0/tasks/)

## v2.2.0

| 项目 | 内容 |
| --- | --- |
| 路径 | [docs/versions/v2.2.0/](v2.2.0/README.md) |
| 范围 | 三轴正交规则体系（`rule-registry.v2`）与 `PackManifest` 插件化骨架、零配置栈探测（含 Monorepo 深度 ≤ 2）与声明式 `PresetSelector`、`config.snapshot.v3` 与 `v2.1.0` 指纹零漂移兼容、FastAPI 现代拼装全栈 4 个新规则包（8 包 57 规则 / 5 Gatekeeper / `183/183` 黄金基准）、FastAPI 3 仓 240 PR 公开实证（含 `mealie` 120 PR 零介入盲测）与 `EiheiZone` 独立试跑、五模块前端（新增「实证验证」）与渐进式披露、48 条双栈内置展示样本、前后端升至 `2.2.0` 与 8 张生产构建演示截图（`1280×720` 视口 / `1024×576` PNG） |
| 冻结 | Frozen / Release Closure |
| 任务索引 | 包含 Task 056 至 066 任务记录（含收工归档任务本身），归档于 [tasks/](v2.2.0/tasks/) |

### 档案文件

- [README](v2.2.0/README.md)
- [基线摘要](v2.2.0/00-baseline-summary.md)
- [v2.2 演进蓝图](v2.2.0/v2.2-blueprint.md)
- [演示截图（assets/）](v2.2.0/assets/)
- [已归档任务 056–066](v2.2.0/tasks/)
