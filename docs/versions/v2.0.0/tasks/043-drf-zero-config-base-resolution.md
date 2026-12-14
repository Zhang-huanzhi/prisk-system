---
task_id: "043"
target_version: "v2.0.0"
title: "DRF 零配置基类自动解析与可选项目配置"
status: "Accepted"
branch: "feat/043-drf-zero-config-base-resolution"
date: "2026-12-11"
---

# 043：DRF 零配置基类自动解析与可选项目配置

## 1. 背景与目标

`v2.0.0` 完成了后端领域分层、FastAPI `/api/v1` 契约标准化与前端工作台模块化，但框架基类识别仍遗留两项制约跨项目泛化的瓶颈：

1. **通用领域层硬编码 NetBox 私有基类且原生 DRF 基类闭集不全**：`backend/prisk/domain/ast/framework_bases.py` 仍在 `KNOWN_FRAMEWORK_BASE_MAP` 中写死 `PrimaryModelSerializer`、`NetBoxModelViewSet`、`NetBoxModel`，且 `NATIVE_FRAMEWORK_BASES` 仅覆盖 7 个基类，遗漏 `HyperlinkedModelSerializer`、`BaseSerializer`、`ListSerializer`、`ViewSetMixin`、`APIView`、`GenericAPIView` 及 `rest_framework.generics.*` 通用视图。
2. **真实 DRF 项目二次封装基类导致大面积 `missing_framework_context` 盲区**：5 条受框架身份门控的高价值规则仅做单文件字面闭集匹配；任何团队抽取的自定义基类均落入 `Unanalyzed (missing_framework_context)`，既无法在脱离硬编码后识别 NetBox 自身基类，也无法适配任意未知 Django / DRF 仓库。

本任务目标：
- **清理 NetBox 硬编码并补全原生 DRF / Django 基类分层闭集**，按 DRF 语义精确对齐 5 条规则适用面；
- **落地严格静态证据主义的零配置自动解析引擎**：支持同文件 `import` 别名、同文件多层继承、仓内跨文件相对/绝对导入、`__init__.py` 重导出与源码根自动探测，受深度、文件预算与环检测保护，绝不做类名后缀猜测；
- **提供完全可选的项目进阶配置**：基于 Python 3.12 标准库 `tomllib` 支持 `.prisk.toml` 与 `pyproject.toml` 中的 `[tool.prisk.framework]`（默认无感，优先工作区、回退目标提交快照，并入快照缓存键）；
- **打通 CLI、FastAPI `/api/v1` OpenAPI 契约与前端工作台概览展示**。

## 2. 范围与边界

### 纳入范围

- 重构 `backend/prisk/domain/ast/framework_bases.py` 并新增 `backend/prisk/domain/ast/base_resolver.py`；
- 更新 `python_parser.py`、`extractor.py` 及 `api.py` / `auth.py` / `data.py` 消费预解析基类与分层原生集合；
- 新增 `backend/prisk/adapters/project_config.py`，集成至 `analysis_service.py`、`check_cli.py` 与 `report_export.py`；
- 扩展 FastAPI Pydantic 响应模型，重新生成 `docs/schemas/openapi-v1.json` 与 `frontend/src/types/generated/openapi.ts`；
- 在前端工作台概览页新增 `FrameworkResolutionCard.tsx` 展示自动解析统计与项目配置状态；
- 新增架构边界守卫（禁止 `framework_bases.py` 出现 NetBox 硬编码）、单元测试与端到端 Git 仓库测试，并同步活跃文档。

### 不做事项（技术边界）

- 不采用类名后缀启发式猜测（如仅凭 `*ViewSet` / `*Serializer` 命名直接归类），无法静态证明且未显式配置的基类仍诚实返回 `Unanalyzed (missing_framework_context)`；
- 不解析虚拟环境或第三方已安装包（`site-packages`）源码，此类外部基类通过可选项目配置 `[framework.base_mappings]` 显式声明；
- 不修改 24 条研究规则的评分权重、预设基线、Gatekeeper 条件及 48 条冻结 NetBox 样本数据；
- 不在前端新增在线编辑 `.prisk.toml` 的写操作表单（严格维持本地只读分析定位）。

## 3. 技术方案与契约设计

### 核心方案

- **语义分层原生闭集（`framework_bases.py`）**：
  - Serializer 族：`BaseSerializer`、`Serializer`、`ModelSerializer`、`HyperlinkedModelSerializer`、`ListSerializer`；
  - ViewSet 族：`ViewSetMixin`、`ViewSet`、`GenericViewSet`、`ModelViewSet`、`ReadOnlyModelViewSet`；
  - DRF 通用视图族：`GenericAPIView` 及 9 个 `rest_framework.generics.*` 复合视图（与 ViewSet 族共同构成 `NATIVE_QUERYSET_VIEW_BASES`，供 `auth.drf_queryset_scope_tighten_bypassed` 使用）；
  - APIView 基类：`APIView`（归入 `NATIVE_API_VIEW_BASES`）；
  - Django Model 族：`Model`、`AbstractBaseUser`、`AbstractUser`；
  - 非框架内建基类：`object`、`ABC`、`Protocol`、`Generic`、`Enum`、`IntEnum`、`StrEnum`、`NamedTuple`、`TypedDict`、`Exception`、`BaseException`。
- **零配置静态继承链解析器（`base_resolver.py`）**：
  - 仅依赖纯领域端口 `SourceLoader(sha, rel_path)`，零外层依赖；
  - 解析优先级：项目显式配置映射 → 显式原生框架导入（含别名）→ 同文件类定义/别名递归追踪 → 仓内跨文件相对/绝对导入与 `__init__.py` 重导出递归追踪（支持源码根自动推断）→ 无冲突裸原生/内建基类 → 诚实返回 `unlisted`；
  - 全部基类静态证明终止于无父类普通类或 `NON_FRAMEWORK_BUILTIN_BASES` 时标记 `non_framework`，避免普通业务 Mixin 触发误报缺口；
  - 内置 `max_depth`（默认 6，上限 15）、`max_files_per_side`（默认 64）、循环继承 `visited` 集合保护及单次解析内按 `(sha, path)` 缓存的轻量模块摘要。
- **可选项目配置（`adapters/project_config.py`）**：
  - 零新增依赖（Python 3.12 `tomllib`）；
  - 发现顺序：显式 `--project-config` → 工作区 `.prisk.toml` → 工作区 `pyproject.toml [tool.prisk]` → `head_sha` 快照 `.prisk.toml` → `head_sha` 快照 `pyproject.toml [tool.prisk]` → 默认零配置 `none`；
  - 配置指纹并入 `AnalysisSnapshotCache` 缓存键，确保调整 `.prisk.toml` 后自动失效旧 AST 快照。

### 契约与兼容性

- **API / OpenAPI 契约**：`ReportSummaryModel` 新增可选字段 `framework_resolution: FrameworkResolutionSummaryModel | None = None`，向后兼容冻结样本报告与已有调用方；
- **评分与规则基线**：24 条规则总数、默认 `balanced` 配置指纹及 `golden-bench` 闭集语义保持稳定；
- **CLI 契约**：`prisk check` 新增可选 `--project-config <PATH>`，不传时自动零配置运行。

## 4. 交付物与改动清单

### 后端实现
- `backend/prisk/domain/ast/framework_bases.py`：移除硬编码 NetBox 基类映射，补全原生 Django / DRF 分层闭集与 `classify_class_framework_bases` 共享助手；
- `backend/prisk/domain/ast/base_resolver.py`（新增）：实现纯领域零配置静态继承链解析器 `BaseResolutionEngine`、`FrameworkConfig` 与 `summarize_framework_resolution`；
- `backend/prisk/domain/ast/python_parser.py`、`extractor.py`、`__init__.py`：将同文件与跨文件基类解析接入 AST 提取管线，并在结构摘要中汇总 `framework_resolution`；
- `backend/prisk/domain/rules/api.py`、`auth.py`、`data.py`：统一消费预解析基类与分层原生集合，`auth.drf_queryset_scope_tighten_bypassed` 覆盖 `GenericAPIView` / `generics.*`；
- `backend/prisk/adapters/project_config.py`（新增）：基于标准库 `tomllib` 实现 `.prisk.toml` / `pyproject.toml [tool.prisk]` 自动发现与严格校验；
- `backend/prisk/services/analysis_service.py`：接入项目配置加载、缓存键指纹隔离与报告 `summary.framework_resolution` 透传；
- `backend/prisk/cli/check_cli.py`、`backend/prisk/domain/scoring/report_export.py`：新增 `--project-config` 参数、终端与 Markdown 框架基类解析摘要；
- `backend/prisk/adapters/api/schemas.py`、`docs/schemas/openapi-v1.json`：新增 `FrameworkResolutionSummaryModel` / `FrameworkResolutionExampleModel` 并同步导出 OpenAPI 契约。

### 前端实现
- `frontend/src/types/generated/openapi.ts`、`frontend/src/types/audit.ts`：重新生成并导出框架基类解析强类型；
- `frontend/src/components/overview/FrameworkResolutionCard.tsx`（新增）、`OverviewTab.tsx`：在本地分支审计概览页展示项目配置加载状态、解析分类统计、追踪链路示例与未解析基类引导（冻结样本模式自动隐藏）。

### 测试与文档
- `backend/tests/domain/test_architecture_boundaries.py`：新增 `test_framework_bases_has_zero_netbox_hardcoding` 静态守卫；
- `backend/tests/domain/test_base_resolver.py`（新增）：覆盖原生闭集、import 别名、多层同文件/跨文件继承、`__init__.py` 重导出、源码根自动推断、环检测、深度上限、星号导入与无后缀猜测原则；
- `backend/tests/adapters/test_project_config.py`（新增）：覆盖零配置回退、工作区/提交优先级与严格校验错误；
- `backend/tests/services/test_zero_config_e2e.py`（新增）：真实临时 Git 仓库端到端验证 5 条规则零配置命中、第三方基类诚实 `Unanalyzed` 及加入 `.prisk.toml` 后自动失效缓存并准确命中；
- `backend/tests/domain/rules/test_alignment_contracts.py`、`backend/tests/services/test_rule_registry.py`、`backend/tests/cli/test_developer_cli.py`：同步更新旧硬编码断言并新增 CLI `--project-config` 测试；
- `docs/rules/known-framework-bases.md`、`docs/architecture.md`、`docs/operations.md`、`docs/tasks/README.md`：同步更新为 Task 043 实现事实。

## 5. 验证与验收

| 验证项 | 执行命令 | 结果 |
| :--- | :--- | :--- |
| OpenAPI 契约一致性检查 | `backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py --check` | **通过** |
| 前端 OpenAPI TypeScript 契约检查 | `npm --prefix frontend run check:types` | **通过** |
| 后端全量单元测试 | `backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -t backend` | `Ran 238 tests` — **OK**（0 失败，0 错误） |
| 24 条研究规则闭集黄金基准 | `$env:PYTHONPATH = "backend"; backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` | **79 / 79**（`rules_covered: 24`, `pass_rate: 1.0`, `all_passed: true`） |
| 前端静态检查 | `npm --prefix frontend run lint` | **通过**（0 error, 0 warning） |
| 前端类型检查 | `npm --prefix frontend run typecheck` | **通过**（0 error） |
| 前端生产构建 | `npm --prefix frontend run build` | **通过**（Next.js 16.2.12 Turbopack 编译与预渲染成功） |
| 工作区空白字符检查 | `git diff --check` | **通过**（0 错误） |

## 6. 已知限制与残余风险

- **第三方外部依赖基类**：静态分析不扫描本地虚拟环境或 `site-packages`，继承自外部安装包的自定义基类在未配置 `.prisk.toml` 时仍按三态原则诚实返回 `Unanalyzed (missing_framework_context)`。
- **动态继承与星号导入**：通过函数动态构造基类（如 `class Foo(make_base()):`）或 `from pkg import *` 引入的基类无法静态证明继承链，仍诚实降级为 `Unanalyzed`。
- **深度与文件读取预算**：默认最大继承深度 `6`、单侧最多按需加载 `64` 个仓内依赖文件；极端深层继承体系可通过 `.prisk.toml` 调整 `max_depth`（上限 15）与 `source_roots`。
