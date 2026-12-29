---
task_id: "065"
target_version: "v2.2.0"
title: "工作台可读性打磨与高频线索聚合收敛"
status: "Accepted"
branch: "fix/065-ux-clarity-and-finding-triage"
date: "2026-12-29"
---

# 065：工作台可读性打磨与高频线索聚合收敛（UX Clarity & Finding Triage Polish）

> - **变更规模**：收敛 `code.deep_control_flow` 单作用域告警膨胀并扩充离线交互样本包至 **48 条双栈 PR**（36 条 Django/DRF + 12 条 Apache-2.0 FastAPI）；修复规则知识库筛选矩阵对齐与「理论与标准依据」语义可读性；清理规则元数据占位与内部编号；升级代码审查线索步进器优先级排序；重构实证验证、工作台概览、规则评估表、评分模型、审查入口页与样本抽屉为渐进式披露与双栈对等展示
> - **改动边界**：不改变评分公式、Preset 规则启用清单、既定 `rule_id` 及已冻结的 `docs/versions/` 与 `docs/evaluation/` 历史实证资产
> - **验证结果**：后端全量 `unittest` 334/334 通过（含闭集黄金基准 57 规则 / 183 用例 100%）；规则手册与 OpenAPI 契约校验通过；前端 27/27 单测、`check:types`、`lint`、`typecheck`、`build` 全量通过

## 1. 目标与边界（Goals & Scope）

在 `v2.2.0` 收工归档前的前端走查中，发现规则知识库与代码审查工作台存在若干影响外部读者理解与人工复核效率的问题：二级筛选控件未对齐 2 列矩形矩阵、「理论与标准依据」裸露机读枚举且缺乏中文语境与权威外链、单条中危规则 `code.deep_control_flow` 在深层函数内按语句级联产出数十条重复线索并淹没高危 Gatekeeper 步进顺序。本任务承载 `v2.2.0` 归档前的体验打磨与线索降噪收敛，并保留在同一分支承接后续走查发现的同类问题。

### 做什么（In Scope）

- **高频控制流嵌套规则聚合收敛（方案 B）**：
  - 将 `code.deep_control_flow` 从“每个超限控制流语句一条 Finding”收敛为**按文件内作用域（`qualified_name`）聚合**，每个超限函数/作用域仅产出 1 条 Finding，锚定最深超限节点并在证据中记录 `over_depth_node_count` 与 `over_depth_lines`。
  - 过滤 `is_elif` 分支节点以避免同一 `if/else-if` 链重复计数；修正「超过固定阈值 4」与可配置阈值建议自相矛盾的提示文案。
  - 基于内嵌 `threshold_structure` 同步刷新 `backend/data/samples/drf-samples.jsonl.gz` 中受影响的 `code.deep_control_flow` 线索，保持全量 36 条 PR 的评分、风险等级与 Gatekeeper 抬升不变。
- **规则元数据清理与「理论与标准依据」可读性升级**：
  - 清理 `backend/data/rules/rule-registry.json` 中 4 条 `draft` 规则的 `"待补充..."` 占位引用及 5 条偏内部工程备忘口吻的引用，并同步运行 `backend/scripts/generate_rules_manual.py` 刷新规则手册。
  - 在前端新增结构化依据解析模块，将 12 种 `basis.kind` 映射为中文依据类别与简短说明，按来源对 `references` 分类打标（安全标准、官方文档、静态工具标杆、学术文献与规范），并为 CWE、OWASP、PEP、DOI、Bandit/Ruff/Pylint 及主流框架文档自动附带中文导读与可点击外链。
  - 同步中文化详情页相邻折叠面板中裸露的技术枚举（`risk_nature`、`dependency_level`、`target_layer`、`evidence_types`、`validation_obligation.level`）。
- **知识库筛选布局与代码审查步进体验**：
  - 补齐 `RuleKnowledgeBase.tsx` 中下拉筛选控件的 `w-full` 宽度约束，使「更多筛选」展开项与上方 2×2 筛选矩阵左右边界完全齐平。
  - 升级 `flattenJumpableEvidence` 与默认聚焦文件选择逻辑，按 **Gatekeeper 优先 → 严重度降序 → 文件路径与行号** 排序；明确侧栏命中统计的「规则数 / 线索数」语义。
- **全站渐进式披露与阅读导向重构（P0–P2）**：
  - 抽离通用折叠组件 `DisclosureSection`，统一「默认展示核心结论与一行摘要、按需展开明细」的交互语法。
  - **实证验证页（P0）**：保留顶部 4 张精简 KPI 卡片，将原 6 块垂直长瀑布流拆分为 4 个专题 Tab（`01 核心结论与对照` / `02 规则检验矩阵 (57)` / `03 策略区分度与红线` / `04 实际项目案例`）；将分仓详表、17 项优化明细、通用规则双框架命中表、验证原则与实验局限、两两策略对比及未覆盖依赖收纳为默认折叠面板；规则检验矩阵默认展示前 15 行（筛选时自动全量显示）。
  - **工作台概览与规则表（P1）**：概览 Hero 算分公式收为默认折叠展开条；右列「分析覆盖与未覆盖范围」首屏仅保留三态瓷砖与激活规则包紧凑摘要，将长段边界说明、文件构成表、未覆盖依赖与静态边界分组原因收纳进可展开面板（解析降级时高亮提醒）；规则评估表上方 4 列状态释义条改为按需展开。
  - **评分模型与规则卡片（P2）**：评分模型页拆分为 3 个专题 Tab（`01 算分曲线与拆解` / `02 交互试算沙盒` / `03 红线机制与策略对照`），并将 5 条红线规则定义卡片收进默认折叠区；规则详情页中部「规则检验记录」压为单行摘要条，按需展开 4 格统计。
- **双框架并列表述与审查入口页重构**：
  - 移除实证验证页与规则检验矩阵中的「FastAPI 生态新增」「新增规则」「`v2.2`」等版本叙事标签，改为 `通用基础 (13)` / `Django / DRF (23)` / `FastAPI 生态 (21)` 对等分组表述，消除主次偏置。
  - 重构 `WelcomeLauncher` 使其在宽度（`max-w-[1440px]`）、页头风格、卡片双列比例（`01` 本地仓库 + 3 步引导 / `02` 开源 PR 案例 + 紧凑分布条）与 4 张典型案例卡片排版上与全站统一；在工作台顶栏 `TopContextBar` 新增「审查入口」返回按钮，并在入口页提供无损「返回当前审查」按钮，解决分析具体 PR/分支后无法回到入口页的问题。
- **工作台瘦身、策略手风琴与元数据内部编号清理**：
  - 移除 `PrHeaderBar` 中与侧栏/概览重复的整行规则包条（未覆盖依赖以轻量胶囊并入元信息行，点击自动展开概览覆盖明细），移除工作台内部常驻的典型案例速切条以释放代码审查 Diff 垂直视口。
  - 将 `PolicyTab` 下方的 `RuleWeightsMatrix` 改造为按关注域默认折叠的手风琴分组，补充顶部规则搜索与一键展开/折叠，消除与右侧阈值栏的高度失衡。
  - 修复在打开 `WelcomeLauncher` 后切到其他模块再点「继续审查」仍停留在入口页的状态问题（`openView("workbench")`、`openTab` 与 `GlobalHeader` 的继续审查入口统一收起 `launcherOpen`）。
  - 清洗 `rule-registry.json` 中 61 条规则残留的 161 处内部开发排期编号（`Task 0xx`、`004`/`011`/`014`/`016`/`017`、`stage04.v1` 及过时的「不生成运行时 Finding」描述），同步重生成规则手册并补充单测守卫；统一移除顶栏/页脚过期的 `v2.1` 字样、导航栏 `57` 冗余角标及饱和曲线、样本抽屉的旧口径文案。
- **双栈离线样本包扩充（Django / DRF 36 + FastAPI 12 = 48 条）**：
  - 从公开 Apache-2.0 许可的 FastAPI 仓库 `Netflix/dispatch`（6 条：`#2226`、`#2472`、`#2800`、`#2913`、`#2966`、`#3545`）与 `polarsource/polar`（6 条：`#1237`、`#1380`、`#2988`、`#2989`、`#8173`、`#8183`）按标准 `build_sample_bundle` 管线构建 12 条 FastAPI 样本并合入 `backend/data/samples/drf-samples.jsonl.gz`（排除 AGPL-3.0 仓库避免随仓分发许可冲突，保持原路径向后兼容）。
  - 升级 `SampleBundleData` 按每条 PR 自身记录的 `summary.pack_resolution.active_packs`（无记录的 DRF 样本回退至 4 包基线）运行评分与三态筛选，并支持跨技术栈切换样本 PR 时自动重投影目标栈预设而不触发未激活规则包报错；在 OpenAPI `SamplePRItemModel` 新增可选字段 `active_packs` 并同步刷新 `docs/schemas/openapi-v1.json` 与 `frontend/src/types/generated/openapi.ts`。
  - 升级前端 `SampleDrawer`、`WelcomeLauncher`、`workbench-insights.ts` 与 `useWorkbench.ts`：新增 `全部 / Django·DRF / FastAPI` 技术栈分段筛选、样本条目技术栈角标、`Dispatch / Polar` 仓库简称与双栈典型演示案例速览（支持 `双栈精选` / `Django / DRF` / `FastAPI` 一键切换）。

### 不做什么（Out of Scope）

- **不回写已冻结实证资产**：不修改 `docs/evaluation/formal-v2.0/`、`docs/evaluation/formal-v2.2/` 及 `docs/versions/` 中的历史数据与归档记录；本次对 `code.deep_control_flow` 的 Finding 聚合变化仅作用于当前运行时与交互样本包，并在第 4 节说明与历史实证计数的口径差异。
- **不改变评分与三态契约**：评分引擎已按规则 ID 去重计权，本次不调整权重、饱和锚点、阈值或 `Hit / NotFound / Unanalyzed` 枚举定义。
- **不混入版本归档动作**：版本号升级与 `v2.2.0` 冻结归档留待本分支合入后另开收工任务执行。

## 2. 设计与取舍（Design & Trade-offs）

### 核心设计（Core Design）

- **作用域级控制流聚合**：在 [`backend/prisk/domain/rules/packs/python/quality.py`](../../backend/prisk/domain/rules/packs/python/quality.py) 中，先按节点保留原有的 `control_ok` 与 `trace` 统计（确保解析缺口与 `Unanalyzed` 语义不变），跳过 `details.is_elif == True` 的同层分支节点，随后在同一文件内对具名作用域（非空 `qualified_name`，如函数、方法或 `<module>`）分组。每组选取 `nesting_depth` 最大（深度相同时按最早 `start_line`、`end_line`、`node_id` 确定性破平）的节点作为主证据锚点，附加 `over_depth_node_count` 与 `over_depth_lines` 字段；无 `qualified_name` 的旧版合成夹具节点维持按 `node_id` 独立输出以保持向后兼容。
- **前端依据结构化解析**：新增 [`frontend/src/lib/rule-basis.ts`](../../frontend/src/lib/rule-basis.ts) 维护 12 种 `basis.kind` 中文标签与说明、常见 CWE/OWASP 编号中文释义以及确定性外链规则（MITRE CWE、OWASP、PEP、DOI、Bandit/Ruff/Pylint 与框架官方文档入口），不改动 OpenAPI 契约即可把纯英文参考字符串转化为结构化、可核验的阅读卡片。
- **高危优先的线索步进**：[`flattenJumpableEvidence`](../../frontend/src/lib/formatters.ts) 接收 `catalogMap` 并结合 `score_basis.gatekeeper_finding_rule_ids` 识别 Gatekeeper 规则，统一按 Gatekeeper 优先、严重度降序（Critical → High → Medium → Low）、文件路径与首行升序排列；[`useEvidenceNavigation`](../../frontend/src/hooks/useEvidenceNavigation.ts) 默认落焦到排序后的首条高危证据所在文件。

### 核心契约与不变量（Contracts & Invariants）

| 维度 | 必须成立的不变量 |
| :--- | :--- |
| 评分与门禁不变 | 36 条既有离线 DRF 样本的 `score`、`risk_level` 分布（9 High / 13 Medium / 14 Low）与 `gatekeeper_lift_prs`（9）保持完全一致；合入 12 条 FastAPI 样本后总计 48 条（13 High / 19 Medium / 16 Low，12 Gatekeeper 抬升）且零 PR 编号冲突 |
| 三态语义不变 | `code.deep_control_flow` 仅收敛 Hit 后的 Finding 数量，不改变 `Hit / NotFound / Unanalyzed` 终态及 `unsupported_structure_details` 退避条件；FastAPI 样本按 6 包 34 条规则记录完整三态且 23 条非适用栈规则归入 `excluded_by_stack` |
| API 向后兼容 | `over_depth_node_count` / `over_depth_lines` 通过 `EvidenceModel` 的 `extra="allow"` 透传；`SamplePRItemModel.active_packs` 带默认空列表，OpenAPI 3.1.0 契约向后兼容 |

### 取舍（Trade-off）

| 决策（选了什么） | 放弃的方案 | 原因与已知代价 |
| :--- | :--- | :--- |
| 后端按作用域聚合 `code.deep_control_flow` 并刷新离线样本 | 仅在前端行内卡片做视觉折叠，保留后端 32 条原始 Finding | 后端收敛直接消除 CLI、导出报告、API 与前端多端一致的告警轰炸（如 PR #4188 由 32 条收敛至 6 条）；代价是该规则的 Finding 条数口径与此前冻结的 `formal-v2.0`/`formal-v2.2` 历史实验计数不再逐条相等（规则级命中 PR 数与去重评分不变） |
| 在前端通过纯函数解析标准编号并生成中文导读与官方外链 | 修改 `rule-metadata.schema.json` 将 `references` 改为对象数组 | 保持 `rule-registry.v2` 与 OpenAPI 契约完全稳定、零迁移成本；代价是极少数自定义文本引用若无标准编号则仅归类展示、不强行拼接可能失效的深层 URL |

## 3. 验证与关键变更（Verification & Key Changes）

### 关键入口（Key Entry Points）

| 模块 | 入口文件 | 说明 |
| :--- | :--- | :--- |
| 控制流嵌套聚合 | [quality.py](../../backend/prisk/domain/rules/packs/python/quality.py) | 跳过 `is_elif` 同层重复节点；新增 `_aggregate_deep_control_flow` 按具名作用域聚合为单条 Finding，锚定最深节点并附加 `over_depth_node_count` / `over_depth_lines`；修正「固定阈值 4」为「默认阈值 4」 |
| 规则元数据与双栈离线样本 | [rule-registry.json](../../backend/data/rules/rule-registry.json) / [drf-samples.jsonl.gz](../../backend/data/samples/drf-samples.jsonl.gz) / [sample_service.py](../../backend/prisk/services/sample_service.py) | 清理 4 条 `draft` 占位引用及 161 处内部编号并刷新规则手册；合入 12 条 Apache-2.0 FastAPI PR（`Netflix/dispatch` 6 + `polarsource/polar` 6）至 48 条双栈样本包；升级 `SampleBundleData` 支持按 PR `active_packs` 动态隔离与跨栈配置无损切换，同步扩展 OpenAPI `SamplePRItemModel.active_packs` |
| 依据结构化解析与详情页 | [rule-basis.ts](../../frontend/src/lib/rule-basis.ts) / [RuleDetailContent.tsx](../../frontend/src/components/rules/RuleDetailContent.tsx) | 映射 12 种 `basis.kind` 中文来源与说明；按安全标准/官方文档/工具标杆/规范文献解析 `references` 并生成中文导读与权威外链；同步中文化相邻折叠区技术枚举 |
| 筛选矩阵与高危优先步进 | [RuleKnowledgeBase.tsx](../../frontend/src/components/rules/RuleKnowledgeBase.tsx) / [formatters.ts](../../frontend/src/lib/formatters.ts) / [useEvidenceNavigation.ts](../../frontend/src/hooks/useEvidenceNavigation.ts) | 补齐筛选 `<select>` 的 `w-full` 对齐 2 列矩形矩阵；升级 `flattenJumpableEvidence` 与默认落焦按 Gatekeeper → 严重度 → 文件与行号排序；优化侧栏「规则 · 线索」角标与深度特征展示 |
| 全站渐进式披露与导向布局 | [DisclosureSection.tsx](../../frontend/src/components/shared/DisclosureSection.tsx) / [EvaluationPage.tsx](../../frontend/src/components/evaluation/EvaluationPage.tsx) / [OverviewTab.tsx](../../frontend/src/components/overview/OverviewTab.tsx) / [ScoringModelPage.tsx](../../frontend/src/components/scoring/ScoringModelPage.tsx) | 新增统一可折叠披露组件；重构实证验证（4 Tab）、评分模型（3 Tab）、工作台概览与规则表及规则卡片检验区的信息层次，并去除 FastAPI “新增/v2.2”标签使双栈并列表述 |
| 审查入口页与双栈样本抽屉 | [WelcomeLauncher.tsx](../../frontend/src/components/source/WelcomeLauncher.tsx) / [SampleDrawer.tsx](../../frontend/src/components/source/SampleDrawer.tsx) / [TopContextBar.tsx](../../frontend/src/components/layout/TopContextBar.tsx) / [PrHeaderBar.tsx](../../frontend/src/components/layout/PrHeaderBar.tsx) / [RuleWeightsMatrix.tsx](../../frontend/src/components/policy/RuleWeightsMatrix.tsx) | 对齐全站视觉体系重构审查入口页并支持往返切换与双栈典型案例速览；样本抽屉新增 `全部 / Django·DRF / FastAPI` 分段筛选与技术栈角标；精简工作台顶栏重复条释放代码区视口；策略权重矩阵改为可搜索手风琴分组 |

### 既有测试改动（Existing Test Updates）

| 测试文件 | 改动原因 |
| :--- | :--- |
| [test_code_rules.py](../../backend/tests/domain/rules/test_code_rules.py) | 原断言 `"固定阈值 4"` 与可配置 `rule_thresholds.max_depth` 冲突，同步更新为 `"默认阈值 4"`，并补充按作用域聚合、`is_elif` 去重与新增 `elif` 仍单次触发的单元测试 |
| [test_rule_registry.py](../../backend/tests/services/test_rule_registry.py) | 将 `basis.references` 无 `"待补充"` 占位符的守卫从仅活跃规则扩展至全量登记规则（含 `draft`），并补充过时文案守卫 |
| [test_sample_service.py](../../backend/tests/services/test_sample_service.py) / [test_fastapi_routes.py](../../backend/tests/api/test_fastapi_routes.py) | 样本包由 36 条三仓 DRF 扩充为 48 条五仓双栈样本（`multi-stack-v2`），更新总样本数、分仓数与默认 PR 断言，同时保留既有 DRF `#4188`/`#5992` 全量断言并补充 FastAPI `#2800`/`#2913`/`#1237`/`#2989`、跨栈配置切换与 Tier 1 阈值重跑验证 |

### 验证结果（Verification Results）

| 检查项 | 核验方式 | 结果 |
| :--- | :--- | :--- |
| 后端全量单测与黄金基准 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | 通过（334 / 334；内置黄金基准 57 规则 / 183 用例 100%） |
| 规则手册与 OpenAPI 契约 | `generate_rules_manual.py --check`、`export_openapi.py --check` | 通过（均无漂移） |
| 前端单测与构建全套 | `node --test tests/*.test.mjs`、`check:types`、`lint`、`typecheck`、`build` | 通过（27 / 27 单测；Next.js 生产构建成功） |
| 双栈样本与跨栈切换核验 | `SampleBundleData.dataset()` + DRF↔FastAPI 配置切换与 Tier 1 阈值重跑测试 | 通过（48/48 ok：13 High / 19 Medium / 16 Low、12 Gatekeeper；DRF 36 条子集 9/13/14 不变） |
| Git 格式检查 | `git diff --check` | 通过 |

## 4. 遗留与已知边界（Follow-ups & Known Boundaries）

- **与历史冻结实证的 Finding 计数口径差异**：`docs/evaluation/formal-v2.0/` 与 `docs/evaluation/formal-v2.2/` 均已冻结不回写，其中 `code.deep_control_flow` 的历史 Finding 条数按改造前的节点级口径记录；本次按作用域聚合后，该规则的命中 PR 数、三态结果与去重评分口径不变，但单 PR 内该规则的 Finding 条数显著收敛（如 DefectDojo PR #4188 由 32 条收敛至 6 条）。
- **无标准编号引用的外链边界**：前端 `parseRuleReference` 仅对明确可验证的标准编号（CWE / OWASP / PEP / DOI / Bandit / Ruff / Pylint）与主流官方技术文档首页生成外链，不猜测可能失效的深层文档锚点 URL。
