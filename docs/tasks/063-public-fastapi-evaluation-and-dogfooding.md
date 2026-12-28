---
task_id: "063"
target_version: "v2.2.0"
title: "公开 FastAPI 开源仓独立实证与 eiheizone 真实项目试跑"
status: "Accepted"
branch: "exp/063-public-fastapi-evaluation-and-dogfooding"
date: "2026-12-28"
---

# 063：公开 FastAPI 开源仓独立实证与 eiheizone 真实项目试跑（Public FastAPI Evaluation & Dogfooding）

> - **变更规模**：扩展多包 `v22-report` 实证评估管线；在隔离目录 `docs/evaluation/formal-v2.2/` 完成 `Netflix/dispatch` 与 `polarsource/polar` 120 条公开 FastAPI PR 独立实证、命中切片审阅、定向误报收敛与稀缺新规则历史探测；物理隔离记录 `eiheizone` Monorepo 真实试跑案例
> - **改动边界**：核心引擎与评分模块 6 个文件 0 行改动；冻结目录（`docs/versions/`、`docs/evaluation/formal-v2.0/`、`backend/data/samples/`）0 改动；不拟合 DRF 分数目标反调权重
> - **验证结果**：公开 120 PR 实证全量通过（`120/120` 零配置 6-Pack 识别、`0` `django`/`drf` 误启用、`120/120` 四层守恒、12 项定向收敛降噪 −57.0%、`missing_framework_context` 压降 −55.5%）；独立 `EiheiZone` 30 笔提交试跑通过（`30/30` 深度 1 识别与守恒）；17/21 条新规则晋升 `validated`；核心引擎 6 文件 0 行改动；后端 `328/328` 单测（含 57 规则 `183/183` 黄金集）、前端 `21/21` 单测与 `check:types`/`lint`/`typecheck`/`build` 全部通过

## 1. 目标与边界（Goals & Scope）

Batch 1–3 与 Task 062 已落地三轴正交规则体系、`PackManifest` 插件化骨架、零配置栈探测、4 个 FastAPI 生态规则包（21 条新规则 + 2 条新 Gatekeeper）及工作台栈透明化，但 21 条新规则目前仅通过闭集黄金基准（183 / 183），尚未在真实公开 FastAPI 仓库与真实 Monorepo 工程中验证栈探测准确率、误报边界、跨范式盲区结构与评分分布。本任务完成 `v2.2.0` 的实证评估闭环。

### 做什么（In Scope）

- **升级评估工具链以支持多规则包实证**：
  - 在 `metrics.py` 中使 `score_rule_record` 按记录的 `config_snapshot.active_packs` 自动定界重算，修复 `extract_hit_slices` 对 `rule-registry.v2` 三轴元数据的兼容；
  - 新增 `build_v22_validation_report`、`render_v22_validation_markdown` 与 `eval_cli v22-report`，统一产出栈探测准确率、零误启用核验、四层状态守恒、4 预设区分度、21 条新规则体检及与 `formal-v2.0`（DRF 240 PR）的跨范式对比。
- **公开开源 FastAPI 独立实证（`docs/evaluation/formal-v2.2/`）**：
  - 对 `Netflix/dispatch`（根 `pyproject.toml`，领域模块化）与 `polarsource/polar`（Monorepo `server/pyproject.toml`，SQLAlchemy 2.0 + Pydantic v2）两仓各按确定性种子抽样 60 条隔离 PR（45 无偏随机 + 15 靶向，共 120 PR）；
  - 基于本地 `--bare` 克隆仓执行零配置批跑、全量真实命中切片审阅与明确机械误报定向收敛（限 `packs/*`，补齐回归单测与黄金集后全量复跑）；
  - 对 120 PR 无偏/靶向池 0 命中的稀缺新规则在两仓主干历史执行独立存在性探测，按真阳性切片审慎将验证通过的新规则从 `implemented` 晋升至 `validated`，同步更新规则卡片与规则手册。
- **自有 Monorepo 项目独立试跑（`eiheizone`）**：
  - 只读审验 `EiheiZone` 仓库（临时只读 `--bare` 克隆）的关键提交与分支（覆盖 `backend/pyproject.toml` Monorepo 探测、同步 `def` 路由、泛型 `Page[T]` 响应模型、自定义鉴权/CSRF `Depends(...)`、`BaseSettings` 与 Alembic 迁移），在 `docs/evaluation/formal-v2.2/dogfooding/eiheizone-case-study.md` 物理分开、严格脱敏记录。

### 不做什么（Out of Scope）

- **核心文件零改动**：不修改 `core/{engine,registry,pack_registry,stack_detector}.py` 与 `scoring/{config,gatekeeper}.py`。
- **不拟合目标分布反调权重**：新规则沿用先验严重度默认权重与 `exp_saturation_v1`（k=12，30/65 阈值），仅优先通过收紧过宽 AST 条件治噪，不反向调权拟合 DRF 分布。
- **不动冻结资产与内置体验样本**：不修改 `docs/versions/`、`docs/evaluation/pilot-v1.1/`、`docs/evaluation/formal-v1.4/`、`docs/evaluation/formal-v2.0/` 与 `backend/data/samples/drf-samples.jsonl.gz`。
- **不混用统计与不落盘隐私**：不将 `eiheizone` 案例混入公开 120 PR 统计，不向仓库写入临时克隆仓、本机绝对路径、私有凭证或敏感业务数据。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

**多包评估指标管线**在离线评估层显式感知 `active_packs`：`score_rule_record` 在未显式传入 `active_packs` 时优先从每条批跑报告的 `config_snapshot.active_packs` 还原规则池，确保对 FastAPI 语料离线重算 4 套场景预设时与在线分析数学等价；`v22-report` 从单一 `reports-120-v22.jsonl` 确定性聚合栈路由准确率、`django`/`drf` 零误启用计数、四层状态守恒、21 条新规则覆盖与 `Unanalyzed` 两子层结构，并以只读方式载入 `formal-v2.0/runs/v2.0-multi-repo/reports-240-v2.jsonl` 计算通用层（`python` + `workflow`）跨范式复用对比。

**公开双仓双轨抽样与稀缺规则探测**复刻 `formal-v2.0` 的物理隔离口径：两仓均采用 `track_a_random`（45 条）与 `track_b_targeted`（15 条，严格排除本仓随机轨道已选 PR）双轨抽样，总计 120 条隔离 PR；对抽样池中自然 0 命中的稀缺高危新规则，在两仓本地 `--bare` 主干 `--first-parent` 历史上独立开展关键词存在性探测并人工核验每条代码切片，探测证据单独固化于 `rare-rules-existence-probe.json`，绝不污染无偏自然命中率。

**自有项目物理隔离试跑**将 `eiheizone` 的只读分析独立写入 `dogfooding/eiheizone-case-study.md`，重点验证 Monorepo 深度 1 依赖探测、同步端点、泛型响应模型与自定义依赖命名的真实可用性；如试跑暴露明确机械误报，则同步在规则包内收敛并连带重跑 120 PR 公开语料保持行为一致。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 插件边界 | 6 个核心引擎与评分文件 0 行改动；定向误报收敛仅发生在对应规则包或通用语法/测试层 |
| 历史兼容 | `V2_1_BASELINE_PACKS` 下 DRF 118 条黄金用例及 4 套 DRF 预设 `legacy_v2_digest` 零变化；已冻结目录 0 改动 |
| 栈隔离 | 120 条公开 FastAPI PR 中 `django` 与 `drf` 规则进入 `rule_outcomes` 的次数严格为 0 |
| 四层守恒 | 每条 OK PR 均满足 `57 == active_pack_rules + excluded_by_stack`、`active_pack_rules == enabled + disabled`、`enabled == hit + not_found + unanalyzed` |
| 数据隔离与脱敏 | 公开 120 PR 统计与 `eiheizone` 案例物理隔离；文档与报告中零本机绝对路径、零私有凭据 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| 选定 **`Netflix/dispatch` + `polarsource/polar`** 作为公开实证双仓 | 使用蓝图初拟示例 `fastapi/full-stack-fastapi-template` | 模板仓已转向 SQLModel（非本期范围）且真实业务 PR 密度低；`dispatch` + `polar` 均为 Apache-2.0 大型真实生产应用，且恰好形成根 `pyproject.toml` 与 Monorepo `server/pyproject.toml` 对照；代价是两仓体积较大，需在临时目录维护一次性 `--bare` 克隆 |
| 沿用 Task 046 口径：**抽样池审阅 + 主干历史稀缺探测**决定 `validated` 晋升 | 仅凭 120 PR 抽样池判定，或延迟至 Task 064 统一处理 | 诸如 `cors_wildcard_credentials`、`sqlalchemy_raw_sql_execution` 等高危反模式在成熟项目随机 PR 中天然极稀缺，独立主干历史探测可在不污染无偏命中率的前提下提供真实真阳性证据；代价是需额外维护一份独立的探测 JSON 与人工切片复核 |
| 保持 **`backend/data/samples/drf-samples.jsonl.gz` 冻结不动** | 在本任务同步扩充 FastAPI 离线体验样本并改动样本服务与前端 | 聚焦实证评估本身，避免与 Task 062 已收口的展示面契约耦合，降低回归面；代价是 Web 工作台免克隆体验模式仍仅含 DRF 样本，FastAPI 多包透明化需通过本地仓库模式体验 |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| 多包实证评估管线 | [metrics.py](../../backend/prisk/evaluation/metrics.py)、[runner.py](../../backend/prisk/evaluation/runner.py)、[eval_cli.py](../../backend/prisk/cli/eval_cli.py) | `score_rule_record` 按 `active_packs` 自动定界、`extract_hit_slices` 适配 `rule-registry.v2`、`sample` 前置 Bot 过滤，以及 `eval_cli v22-report` 一键聚合与跨范式对比 |
| 公开 120 PR 实证资产 | [formal-v2.2/README.md](../evaluation/formal-v2.2/README.md)、[protocol.md](../evaluation/formal-v2.2/protocol.md)、[v22-empirical-report.md](../evaluation/formal-v2.2/runs/v2.2-public-fastapi/v22-empirical-report.md)、[hit-slices-review.md](../evaluation/formal-v2.2/runs/v2.2-public-fastapi/hit-slices-review.md)、[rare-rules-existence-probe.json](../evaluation/formal-v2.2/runs/v2.2-public-fastapi/rare-rules-existence-probe.json) | `Netflix/dispatch`（60 PR）+ `polarsource/polar`（60 PR）隔离数据集、全量批跑报告、202 条真实切片透明审阅与 9 条稀缺新规则独立主干存在性探测证据 |
| 自有 Monorepo 试跑案例 | [eiheizone-case-study.md](../evaluation/formal-v2.2/dogfooding/eiheizone-case-study.md) | 物理隔离、严格脱敏的 `Zhang-huanzhi/EiheiZone` 30 笔主干提交试跑案例（含深度 1 探测、62 同步路由、泛型 `Page[T]`、自定义鉴权/CSRF 与 Alembic 删列 Gatekeeper 验证） |
| 规则包与通用语法收敛 | [packs/fastapi/](../../backend/prisk/domain/rules/packs/fastapi/)、[packs/pydantic/](../../backend/prisk/domain/rules/packs/pydantic/)、[packs/sqlalchemy/](../../backend/prisk/domain/rules/packs/sqlalchemy/)、[packs/alembic/migrations.py](../../backend/prisk/domain/rules/packs/alembic/migrations.py)、[packs/python/quality.py](../../backend/prisk/domain/rules/packs/python/quality.py)、[python_parser.py](../../backend/prisk/domain/ast/python_parser.py)、[framework_bases.py](../../backend/prisk/domain/ast/framework_bases.py)、[path_classifier.py](../../backend/prisk/domain/diff/path_classifier.py) | 12 项机械误报与盲区定向收敛（`Annotated` 依赖别名、端点整删边界、无体 `DELETE`/`Response`、`add_middleware` 非 Web 过滤、`revisions/<branch>/versions/` 路径、SQLAlchemy `tagflow.text`/纯增列/2000 字符截断对齐、Pydantic PEP 604/585 与 `csrf_token` 豁免、`(str, Enum)` 内置基类） |
| 规则晋升与参考手册 | [rule-registry.json](../../backend/data/rules/rule-registry.json)、[docs/rules/README.md](../rules/README.md) | 17 / 21 条经真实切片验证的新规则晋升至 `validated`（全库 `51 validated / 6 implemented / 5 draft`），同步更新 17 张规则卡片与自动生成参考手册 |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_fastapi_pack.py](../../backend/tests/domain/rules/test_fastapi_pack.py)、[test_pydantic_pack.py](../../backend/tests/domain/rules/test_pydantic_pack.py)、[test_sqlalchemy_pack.py](../../backend/tests/domain/rules/test_sqlalchemy_pack.py)、[test_alembic_pack.py](../../backend/tests/domain/rules/test_alembic_pack.py)、[test_noise_governance.py](../../backend/tests/domain/rules/test_noise_governance.py) | 为 12 项真实生态机械误报与盲区收敛补充回归单元测试，锁定所有新修复边界 |
| [test_evaluation_metrics.py](../../backend/tests/evaluation/test_evaluation_metrics.py)、[test_eval_cli.py](../../backend/tests/evaluation/test_eval_cli.py) | 新增多包自动定界重算、`rule-registry.v2` 切片元数据读取及 `eval_cli v22-report` 端到端测试 |
| [test_rule_registry.py](../../backend/tests/services/test_rule_registry.py) | 随 17 条新规则晋升 `validated`，将注册表生命周期断言更新为 `51 validated / 6 implemented / 5 draft` |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| 核心引擎零改动 | `git diff --stat` 检查 `core/{engine,registry,pack_registry,stack_detector}.py` 与 `scoring/{config,gatekeeper}.py` | 通过（0 行改动） |
| 冻结目录零改动 | `git diff --stat` 检查 `docs/versions`、`pilot-v1.1`、`formal-v1.4`、`formal-v2.0`、`backend/data/samples` | 通过（0 行改动） |
| 数据集物理隔离 | `eval_cli check-isolation docs/evaluation/formal-v2.2/datasets/*.jsonl --require-track` | 通过（120 条唯一隔离 PR，与 136 条历史排除集 0 重叠） |
| 公开 120 PR 实证复跑 | `eval_cli run-batch --no-resume` + `eval_cli v22-report` | 通过（`120/120` OK、0 误启用、`120/120` 四层守恒、`Mean=15.76 / P50=8.0 / P90=39.0 / Max=79`、总告警 `470→202`、`missing_framework_context` `146→65`） |
| `EiheiZone` 独立试跑 | 只读分析主干全部 30 笔 Python/清单提交（4 预设 × 30 提交） | 通过（`30/30` 深度 1 识别、0 误启用、`30/30` 四层守恒、`90/90` Tier 1 缓存复用、`missing_framework_context=0`） |
| 规则手册与 OpenAPI | `generate_rules_manual.py --check`、`export_openapi.py --check` | 通过（内容一致） |
| DRF 历史投影兼容 | 校验 `V2_1_BASELINE_PACKS` 4 套预设 `legacy_v2_digest` | 通过（4 套摘要与基线逐字一致） |
| 后端全量单测与黄金集 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（`328 / 328` OK，内含 57 规则 `183 / 183` 黄金基准 100% 通过） |
| 前端单测、契约与构建 | `node --test` 3 套件 + `npm --prefix frontend run check:types` / `lint` / `typecheck` / `build` | 通过（`21 / 21` 单测通过，0 错误，Next.js 构建成功） |
| 脱敏与空白检查 | 绝对路径/凭据正则扫描 + `git diff --check` | 通过（0 泄露，0 空白错误） |

### 新增 / 变更规则清单（Rule Changes）

本次不新增或删除规则，也不修改任何先验权重或 Gatekeeper 绑定；仅依据真实公开 PR 切片（12 条）与独立主干历史真阳性探测切片（5 条）将 17 / 21 条 `v2.2` 新规则的生命周期由 `implemented` 晋升至 `validated`，其余 4 条保持 `implemented`：

| 规则 ID | 规则包 / 域 | 语义标签 | 状态 / 权重 | 实证依据 |
| :--- | :---: | :---: | :---: | :--- |
| `api.fastapi_route_contract_changed` | fastapi / api | compatibility · breaking | `implemented → validated` · 4 | 120 PR 3 PR / 6 条真阳性切片 |
| `api.fastapi_response_model_removed` | fastapi / api | security · none | `implemented → validated` · 4 | 120 PR 1 PR 真阳性（`dispatch#2472`） |
| `api.fastapi_router_or_middleware_removed` | fastapi / api | compatibility · breaking | `implemented → validated` · 4 | 历史探测 8 笔真阳性（dispatch 5 / polar 3） |
| `auth.fastapi_auth_dependency_removed` | fastapi / auth | security · breaking | `implemented → validated` · 4 (GK) | 历史探测 2 笔真阳性（`polar@13d4f075`、`dispatch@a64cbd9c`） |
| `auth.fastapi_router_dependencies_weakened` | fastapi / auth | security · none | `implemented → validated` · 4 | 历史探测 2 笔真阳性（polar 2） |
| `api.pydantic_required_field_added` | pydantic / api | compatibility · breaking | `implemented → validated` · 4 | 120 PR 11 PR / 16 条真阳性切片 |
| `api.pydantic_field_removed_or_type_changed` | pydantic / api | compatibility · breaking | `implemented → validated` · 4 | 120 PR 8 PR / 30 条真阳性切片 |
| `api.pydantic_validator_removed_or_weakened` | pydantic / api | reliability · contract_change | `implemented → validated` · 3 | 120 PR 1 PR 真阳性 + `EiheiZone` 1 笔复验 |
| `data.sqlalchemy_non_null_tightened` | sqlalchemy / data | compatibility · breaking | `implemented → validated` · 4 | 120 PR 1 PR 真阳性（polar） |
| `data.sqlalchemy_cascade_delete_introduced` | sqlalchemy / data | reliability · breaking | `implemented → validated` · 4 | 120 PR 3 PR / 3 条真阳性切片（dispatch） |
| `data.sqlalchemy_column_removed_or_renamed` | sqlalchemy / data | compatibility · breaking | `implemented → validated` · 4 | 120 PR 3 PR / 3 条真阳性切片 + `EiheiZone` 1 笔复验 |
| `data.sqlalchemy_raw_sql_execution` | sqlalchemy / data | security · none | `implemented → validated` · 4 | 历史探测 3 笔真阳性（dispatch 2 / polar 1） |
| `data.sqlalchemy_unique_constraint_added` | sqlalchemy / data | compatibility · breaking | `implemented → validated` · 4 | 历史探测 8 笔真阳性（dispatch 5 / polar 3） |
| `data.alembic_destructive_migration` | alembic / data | reliability · breaking | `implemented → validated` · 5 (GK) | 120 PR 3 PR 真阳性（含 `dispatch#2913` 独立净抬升）+ `EiheiZone` 1 笔复验 |
| `data.alembic_irreversible_migration` | alembic / data | reliability · breaking | `implemented → validated` · 3 | 120 PR 3 PR / 3 条真阳性切片 |
| `data.alembic_non_null_constraint_tightened` | alembic / data | compatibility · breaking | `implemented → validated` · 4 | 120 PR 1 PR 真阳性（polar） |
| `data.alembic_raw_sql_or_unique_lock` | alembic / data | reliability · breaking | `implemented → validated` · 4 | 120 PR 5 PR / 5 条真阳性切片 + `EiheiZone` 1 笔复验 |
| `code.fastapi_blocking_call_in_async_route` | fastapi / code | reliability · none | `implemented`（维持）· 4 | 120 PR 与历史探测 0 命中 / 0 误报，闭集黄金集通过 |
| `config.fastapi_cors_wildcard_credentials` | fastapi / config | security · none | `implemented`（维持）· 5 | 120 PR 与历史探测 0 命中 / 0 误报，闭集黄金集通过 |
| `auth.pydantic_sensitive_field_exposed` | pydantic / auth | security · none | `implemented`（维持）· 4 | 120 PR 与历史探测 0 命中 / 0 误报（已豁免 `csrf_token`），闭集黄金集通过 |
| `config.pydantic_settings_weakened` | pydantic / config | security · none | `implemented`（维持）· 4 | 120 PR 与历史探测 0 命中 / 0 误报，闭集黄金集通过 |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

后续承接聚焦 `v2.2.0` 里程碑收工归档（含版本号统一升至 `2.2.0`、`docs/architecture.md` 与对外 README 刷新，以及将蓝图与活动任务记录迁入 `docs/versions/v2.2.0/`），以及未来按通用机制改进两类实证发现的静态能力：为 `pydantic` 规则包补齐类似 `sqlalchemy` 的超 2,000 字符大类逐 `field` 节点回退解析（覆盖大型 `BaseSettings` 类），以及评估在后续版本中区分响应模型与请求模型对 `api.pydantic_required_field_added` 的提示粒度。

当前客观存在的静态边界包括：跨文件私有自定义 `Annotated` 鉴权别名若不含通用鉴权词元（如 `polar@c40154a4` 的 `WebUser`）超出单文件依赖语义识别范围；4 条高危反模式新规则（`code.fastapi_blocking_call_in_async_route`、`config.fastapi_cors_wildcard_credentials`、`auth.pydantic_sensitive_field_exposed`、`config.pydantic_settings_weakened`）在成熟生产仓主干历史中天然极稀缺，当前以 0 误报与闭集黄金集通过状态保持 `implemented`，留待更广泛开源语料继续积累真实切片验证。
