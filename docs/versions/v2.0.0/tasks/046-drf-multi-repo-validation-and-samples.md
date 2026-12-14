---
task_id: "046"
target_version: "v2.0.0"
title: "多 DRF 开源仓实证复验与内置体验样本刷新"
status: "Accepted"
branch: "exp/046-drf-multi-repo-validation-and-samples"
date: "2026-12-13"
---

# 046：多 DRF 开源仓实证复验与内置体验样本刷新

## 1. 背景与目标

前序 Task `043`–`045` 已落地零配置跨文件 DRF/Django 基类自动解析（移除全部 NetBox 私有硬编码）、36 条活跃规则库扩容与 5 条历史噪声治理、以及 4 套 DRF 场景预设与 `exp_saturation_v1` 指数饱和评分标尺。为在真实开源 DRF 工程语料中量化检验 v2.0 升级成效并同步随仓开箱体验，本任务目标如下：

1. **三仓大样本全量重抽样与本地 Bare 仓 A/B 实证**：在 `netbox-community/netbox`（深度自定义基类封装）、`DefectDojo/django-DefectDojo`（大型 DRF 安全平台）与 `inventree/InvenTree`（标准风格 DRF）三仓各全新抽样 **80 条严格隔离 PR（60 无偏随机 + 20 靶向高危，合计 240 条）**，基于完整提交树运行 `--disable-cross-file-resolution` 单文件基线与默认零配置多跳解析的受控 A/B 消融，量化 1–2 跳解析对 `missing_framework_context` 盲区的压降效果；
2. **新规则命中切片审阅与定向误报收敛**：对 12 条新增规则与恢复默认启用的 `code.global_mutable_state` 真实命中代码切片逐类核查，针对跨仓暴露的机械误报与迁移目录漏检实施定向收敛并全量重跑复验，产出 v2.0 实证评估简报；
3. **多仓精选 DRF 内置离线体验样本刷新**：按新 Schema（全量 36 条活跃规则 + 零配置 `framework_resolution` + `exp_saturation_v1` + 完整行级 Diff）精选 36 条三仓典型 PR（12×3）打包随仓交付，同步升级后端样本服务、OpenAPI 契约与前端工作台样本交互体验。

## 2. 范围与边界

### 纳入范围

- **性能优化与本地 Bare 仓评估管线**：
  - `backend/prisk/adapters/git_client.py`：`LocalGitProvider` 引入持久化 `git cat-file --batch` 通道与内存缓存；
  - `backend/prisk/domain/ast/python_parser.py`：引入线程局部 $O(1)$ 行缓存替代每次调用重新切分整文件的 `ast.get_source_segment`，大 PR AST 提取提速 40× 以上；
  - `backend/prisk/domain/ast/extractor.py`、`services/analysis_service.py`、`evaluation/runner.py`、`evaluation/metrics.py`、`cli/eval_cli.py`：支持 `--local-repo` 本地 `--bare` 仓完整提交树批跑、`--disable-cross-file-resolution` A/B 消融、v2.0 多仓实证报告（`eval_cli v2-report`）与独立缓存 `threshold_structure` 打包；
- **独立 v2.0 多仓实证资产（`docs/evaluation/formal-v2.0/`）**：240 条全量重抽样隔离数据集、A/B 批跑报告、透明切片审阅清单、v2.0 实证评估简报与 36 条精选样本清单；
- **定向误报与盲区收敛**：
  - `backend/prisk/domain/ast/framework_bases.py` & `domain/ast/base_resolver.py`：引入标准非目标生态基类闭集 `NON_TARGET_STANDARD_BASES`（`Migration`、`TestCase`、`APITestCase`、`Form`、`ModelForm`、`ModelAdmin`、`BaseCommand`、`AppConfig`、经典 HTML `View`、`Manager`、`QuerySet` 等），使其及仓内子类归类为 `non_framework` 而非污染 `unlisted` 与 `missing_framework_context`；
  - `backend/prisk/domain/rules/base.py`、`domain/diff/path_classifier.py`、`domain/rules/code.py`、`domain/rules/drf_auth_rules.py`：识别 `*_migrations/` 自定义迁移目录（如 DefectDojo `dojo/db_migrations/`）与 Django 标准单文件测试命名 `<app>/tests.py`；扩展 `code.global_mutable_state` 声明式类属性/URL 路由列表/常量查找表白名单；屏蔽 `auth.drf_authentication_bypassed` / `throttle_bypassed` 测试路径误报，并在 `auth.drf_serializer_readonly_relaxed` 中识别 DRF 原生固有只读字段（`ReadOnlyField`/`SerializerMethodField`/`HiddenField`）；
  - `backend/data/rules/rule-registry.json` 与 11 张规则卡片：将完成 240 PR 实证或三仓历史提交真阳性切片验证的 11 条规则晋升至 `validated`（全库 `34 validated / 2 implemented / 5 draft`）；
- **多仓精选 DRF 体验样本包与全栈同步**：
  - 生成 `backend/data/samples/drf-samples.jsonl.gz`（36 条，12 NetBox + 12 DefectDojo + 12 InvenTree）与 `README.md`，移除旧单仓 `backend/data/netbox-samples/`；
  - 更新 `paths.py`、`serve_cli.py`、`sample_service.py`、`schemas.py`、`routers/samples.py`、`openapi-v1.json`、`frontend/src/types/generated/openapi.ts` 及前端样本工作台组件（`WelcomeLauncher.tsx`、`SampleDrawer.tsx`、`TopContextBar.tsx`、`PrHeaderBar.tsx`、`formatters.ts`）。

### 不做事项（技术边界）

- 不修改已冻结的 `docs/versions/` 与 `docs/evaluation/formal-v1.4/` 历史归档产物；
- 不引入类名后缀启发式猜测或第三方依赖包（`site-packages`）源码扫描；
- 不改变 `/api/v1/samples/{pr_number}` 路径契约与 `exp_saturation_v1` 评分锚点（`k=12`）；
- 对在三仓 240 PR 语料及全量主干历史中均自然零出现的 2 条稀缺高危新增规则（`auth.drf_throttle_bypassed`、`code.tls_verification_disabled`）不跳过真阳性实证直接晋升 `validated`，诚实保持 `implemented` 并记录 0 误报与 118/118 闭集通过事实。

## 3. 技术方案与契约设计

### 核心方案

- **零配置跨文件解析 A/B 控制变量设计**：在同一批 240 条三仓 PR 与同一份本地 `--bare` 克隆仓上分别执行 `disable_cross_file_resolution=True`（单文件基线）与默认零配置多跳解析，严格隔离跨文件 1–2+ 跳继承追踪对 `unlisted` 基类数与 `missing_framework_context` 规则结果的净贡献。
- **跨仓误报与盲区收敛闭环**：
  - 首轮 240 PR 切片审阅暴露三类跨仓机械问题：① DefectDojo 自定义迁移目录 `dojo/db_migrations/` 导致 38 条 `code.global_mutable_state` 误报并漏检真实 `RemoveField` 删列迁移；② InvenTree/NetBox/DefectDojo 存在大量声明式 `UPPER_SNAKE_CASE` 常量表与 `*_urls`/`apipatterns` 路由列表；③ Django 标准 `<app>/tests.py` 未被分类为测试路径导致 `code.hardcoded_secret` 误报测试夹具。
  - 收敛复跑后，`code.global_mutable_state` 告警由 **56 PR / 144 条（20.0% 随机率）** 降至 **11 PR / 14 条（3.3% 随机率，降噪 90.3%）**；DefectDojo 真实破坏性迁移与不可逆迁移被成功解锁（`data.django_destructive_migration` 6→9 PR、`data.django_irreversible_migration` 1→2 PR）；`code.hardcoded_secret` 在 240 PR 达成 **0 误报**。
- **多仓精选体验样本包（`prisk.sample-bundle.v2`）**：每仓精选 12 条（`8` 随机 + `4` 靶向，共 36 条，全局唯一 `pr_number`），通过局部隔离 `AnalysisSnapshotCache` 准确提取 `threshold_structure`，内嵌全量 36 条活跃规则终态、零配置 `summary.framework_resolution` 与行级 Diff。

### 核心实证数据摘要（240 条隔离 DRF PR，收敛后最终批跑）

- **物理隔离与稳定性**：`240 / 240 ok`（0 失败），与 136 条永久排除清单及 152 条 v1.4 正式集重叠 `0`、内部重复 `0`。
- **零配置跨文件解析盲区压降（A/B 对照，含标准非目标生态基类闭集）**：
  - 零硬编码自动追踪 **415 个** 仓内自定义类（NetBox `253`、InvenTree `121`、DefectDojo `41`），代表链路含 `InvenTreeModelSerializer → ModelSerializer`（31×）、`PrefetchDojoModelViewSet → DojoModelViewSet → ModelViewSet`（14×）、`PrimaryModel → NetBoxModel → Model`（9×）、`WritableNestedSerializer → BaseModelSerializer → ModelSerializer`（7×）；
  - 全集 `unlisted` 未解析类由 `1174 → 706`（**−39.9%**；DefectDojo **−65.6%** [90→31]、NetBox **−41.3%** [750→440]、InvenTree **−29.6%** [334→235]；相比未引入标准非目标生态基类前的 1353 进一步压降 47.8%）；
  - 全集 `missing_framework_context` 规则×PR 由 `624 → 473`（**−24.2%**；DefectDojo **−35.9%**、InvenTree **−28.1%**、NetBox **−15.7%**），其中 **46** 条由 `Unanalyzed` 转化为确定 `NotFound`。
- **新增规则真阳性审阅与稀缺规则独立历史提交探测**：
  - 240 PR 隔离池内触发的 4 条新增规则与治噪规则均经全量切片核查零机械误报——`data.django_unique_constraint_added`（8 PR / 14 条）、`api.drf_serializer_fields_all_exposed`（5 PR / 7 条）、`data.django_irreversible_migration`（2 PR / 3 条）、`code.http_request_without_timeout`（2 PR / 2 条）、`code.global_mutable_state`（11 PR / 14 条，3.3% 随机率）；
  - 针对 240 PR 中 0 命中的 8 条稀缺高危规则，在三仓本地完整主干历史执行独立存在性探测（[`rare-rules-existence-probe.json`](../evaluation/formal-v2.0/runs/v2.0-multi-repo/rare-rules-existence-probe.json)），其中 **6 / 8 条规则获 19 笔真实历史提交真阳性实证**（`api.drf_pagination_disabled` 6 笔、`auth.drf_serializer_readonly_relaxed` 5 笔、`code.unsafe_subprocess_or_deserialization` 4 笔、`auth.drf_authentication_bypassed` 2 笔、`config.drf_global_settings_weakened` 1 笔、`data.django_cascade_delete_introduced` 1 笔），并同步收敛 2 类边缘误报（测试路径 `authentication_classes=()` 与 `SerializerMethodField`/`ReadOnlyField`）。
- **4 套预设区分度与 `exp_saturation_v1` 分布**：
  - `balanced` 全集 `Mean=11.72 / P50=8.0 / P90=34.0 / Max=71`（`Skewness=+1.694`），分流 `Low 209 / Med 22 / High 9`（Gatekeeper 触发 `9` 条、独立净抬升 **`8 / 9`** 条）；
  - 4 套预设（`balanced` / `security_focus` / `release_migration` / `daily_review`）全部 6 对两两比较分级差异率 **`5.0%–12.9%`**，平均绝对分差 **`4.51–14.65` 分**，安全/日常预设零迁移 Gatekeeper 幽灵抬升。

### 契约与兼容性

- `SampleCountsModel` 新增可选字段 `repos: dict[str, int]`，`sample_source` 升级为 `drf-multi-repo-v2`；
- `paths.py` 新增 `default_samples_path()` 并保留 `netbox_samples_path()` 兼容别名；
- `docs/schemas/openapi-v1.json` 与 `frontend/src/types/generated/openapi.ts` 保持强类型同步，零破坏性变更。

## 4. 交付物与改动清单

### 改动文件

- **后端引擎、性能与规则收敛**：
  - `backend/prisk/adapters/git_client.py`：`LocalGitProvider` 持久化 `git cat-file --batch` 与缓存封装；
  - `backend/prisk/domain/ast/python_parser.py`：线程局部 $O(1)$ 源码行切片缓存；
  - `backend/prisk/domain/ast/extractor.py`、`services/analysis_service.py`：新增 `disable_cross_file_resolution` 消融开关与 `LocalGitProvider.close()` 生命周期管理；
  - `backend/prisk/domain/ast/framework_bases.py`、`domain/ast/base_resolver.py`、`domain/rules/base.py`、`domain/diff/path_classifier.py`、`domain/rules/code.py`、`domain/rules/drf_auth_rules.py`：`NON_TARGET_STANDARD_BASES` 标准非目标生态基类闭集、`*_migrations/` 目录、`<app>/tests.py` 测试路径、声明式常量/路由列表收敛、DRF 固有只读字段识别与测试路径认证规则过滤；
- **评估管线与样本服务**：
  - `backend/prisk/evaluation/runner.py`、`evaluation/metrics.py`、`cli/eval_cli.py`：本地 `--bare` 仓模式、`v2-report` 子命令与独立局部缓存样本构建；
  - `backend/prisk/paths.py`、`cli/serve_cli.py`、`services/sample_service.py`、`adapters/api/schemas.py`、`adapters/api/routers/samples.py`：多仓精选 DRF 样本包服务与 OpenAPI 契约同步；
- **数据、前端与文档资产**：
  - `backend/data/samples/drf-samples.jsonl.gz` & `README.md`（新增，取代移除的 `backend/data/netbox-samples/`）；
  - `backend/data/rules/rule-registry.json` 与 11 张晋升规则卡片、`docs/rules/README.md`、`docs/rules/known-framework-bases.md`；
  - `docs/evaluation/formal-v2.0/`（`README.md`、`protocol.md`、6 份隔离数据集与 manifest、`runs/v2.0-multi-repo/` 完整 A/B 批跑产物、切片审阅清单、稀缺规则历史提交存在性探测 JSON 与 v2.0 实证评估简报）；
  - `docs/schemas/openapi-v1.json`、`frontend/src/types/generated/openapi.ts`、`frontend/src/lib/formatters.ts`、`frontend/src/components/source/{WelcomeLauncher,SampleDrawer}.tsx`、`frontend/src/components/layout/{TopContextBar,PrHeaderBar}.tsx`；
  - `backend/tests/`（更新 `test_base_resolver.py`、`test_drf_expansion_rules.py`、`test_evaluation_metrics.py`、`test_noise_governance.py`、`test_rule_registry.py`、`test_sample_service.py`、`test_fastapi_routes.py`）；
  - `README.md`、`docs/architecture.md`、`docs/operations.md`、`docs/tasks/README.md`、`docs/tasks/046-drf-multi-repo-validation-and-samples.md`。

### 规则生命周期变更

| 规则 ID (`rule_id`) | 所属阵营 (`rule_family`) | 生命周期 (`before → after`) | 默认权重 (`balanced`) | 实证依据 |
| :--- | :--- | :---: | :---: | :--- |
| `code.global_mutable_state` | `code_smell` | `implemented → validated` | `2` | 240 PR 经声明式/迁移/常量收敛后由 144 条降至 14 条（随机率 `3.3%`） |
| `data.django_unique_constraint_added` | `breaking_impact` | `implemented → validated` | `4` | 240 PR 三仓 8 PR / 14 条真实唯一约束命中，切片审阅 0 误报 |
| `api.drf_serializer_fields_all_exposed` | `backend_contract` | `implemented → validated` | `4` | 240 PR 5 PR / 7 条真实 `fields='__all__'` 暴露命中，切片审阅 0 误报 |
| `data.django_irreversible_migration` | `breaking_impact` | `implemented → validated` | `3` | 240 PR NetBox 与 DefectDojo 2 PR / 3 条真实不可逆迁移命中，0 误报 |
| `code.http_request_without_timeout` | `code_smell` | `implemented → validated` | `4` | 240 PR NetBox 与 InvenTree 2 PR / 2 条真实无超时外部请求命中，0 误报 |
| `api.drf_pagination_disabled` | `backend_contract` | `implemented → validated` | `3` | 240 PR 0 误报 + DefectDojo/InvenTree 6 笔真实历史提交真阳性切片验证 |
| `auth.drf_authentication_bypassed` | `backend_contract` | `implemented → validated` | `4` | 240 PR 0 误报 + InvenTree 2 笔生产历史提交真阳性切片验证（并屏蔽测试路径误报） |
| `auth.drf_serializer_readonly_relaxed` | `backend_contract` | `implemented → validated` | `4` | 240 PR 0 误报 + NetBox 5 笔历史提交零配置真阳性验证（并识别原生只读字段） |
| `config.drf_global_settings_weakened` | `backend_contract` | `implemented → validated` | `5` | 240 PR 0 误报 + InvenTree 真实历史提交 `39672d4e` (`CORS_ORIGIN_ALLOW_ALL=True`) 验证 |
| `data.django_cascade_delete_introduced` | `breaking_impact` | `implemented → validated` | `4` | 240 PR 0 误报 + NetBox 真实历史提交 `426805cd` (`PROTECT→CASCADE`) 零配置验证 |
| `code.unsafe_subprocess_or_deserialization` | `code_smell` | `implemented → validated` | `5` | 240 PR 0 误报 + 三仓 4 笔历史提交覆盖 `yaml.load`/`pickle.loads`/`shell=True` 验证 |

## 5. 验证与验收

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| 历史排除清单与 240 PR 物理隔离门禁 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli sync-exclusion --check` & `check-isolation docs/evaluation/formal-v2.0/datasets/*.jsonl --require-track` | **通过**（`240 / 240` 唯一，0 重叠，0 非法记录） |
| 后端全量单元测试（含 36 规则闭集黄金集） | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 259 tests` — **OK**（0 失败，0 错误；黄金基准 **118 / 118**） |
| OpenAPI 契约一致性检查 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | **通过** |
| 前端 OpenAPI TypeScript 契约检查 | `npm --prefix frontend run check:types` | **通过** |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 前端生产构建 | `npm --prefix frontend run build` | **通过**（Next.js 16.2.12 Turbopack 编译与预渲染成功） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

## 6. 已知限制与残余风险

- **极罕见规则零出现边界（仅余 2 条）**：经三仓主干历史专项探测后，36 条活跃规则中已有 **34 条** 完成真实开源代码切片验证（`validated`）；仅余 `auth.drf_throttle_bypassed` 与 `code.tls_verification_disabled` 在三仓主干生产历史中自然零出现（其中 `code.tls_verification_disabled` 正确抑制了 DefectDojo 测试脚本中的 `verify=False` 与 NetBox 被删文件中的旧代码），二者继续诚实保持 `implemented`，依靠 240 PR 零误报与 118/118 闭集黄金基准保障行为忠实度。
- **第三方外部依赖基类边界**：引入 `NON_TARGET_STANDARD_BASES` 后，标准 Django/DRF/unittest 非目标基类已不再污染 `unlisted`（全集降幅达 **−39.9%**，DefectDojo 达 **−65.6%**）；剩余 `unlisted` 基类主要来自外部第三方安装包（如 `django-filters`、`django-tables2`、`mptt`、`polymorphic` 等非仓内源码依赖），按三态诚实原则不做后缀猜测，需时可通过项目 `.prisk.toml` 显式映射。
- **跨仓抽样靶向提升特征**：三仓统一随机/靶向检索词（侧重广义 `migrations`/`ModelSerializer`/`requests`）下，靶向 PR 中包含较多常规功能型迁移与序列化改动，全集靶向提升为 `1.65×`（较单仓强关键词检索更温和），但 9 条 Gatekeeper 触发 PR 全部为真实破坏性删表/删列操作且独立净抬升 `8 / 9`。
