# Prisk v2.2 自有 FastAPI Monorepo 独立试跑案例（`EiheiZone`）

> **物理隔离与脱敏声明**
>
> - 本案例是对自有生产风格 FastAPI Monorepo 项目（公开 Git 仓库 `Zhang-huanzhi/EiheiZone` 的临时只读 `--bare` 克隆快照）开展的**真实开发场景可用性试跑（Dogfooding）**，其样本与指标**完全独立**于 [`runs/v2.2-public-3repo-240/`](../runs/v2.2-public-3repo-240/v22-empirical-report-240.md) 的公开 240 PR 外部无偏实证，绝不混入公开实证统计。
> - 全程以只读方式分析已提交历史，未修改目标仓库工作区或 Git 状态；本文仅记录脱敏后的相对路径、提交摘要、规则状态与结构化指标，不包含任何本机绝对路径、环境变量值、私有凭据或个人业务数据。

---

## 1. 被测项目画像与试跑口径

- **仓库标识与快照**：`Zhang-huanzhi/EiheiZone`（`main` 分支 `HEAD` 锚点 `6305da43a2af`，总计 `65` 次提交、`54` 次 `--first-parent` 主干提交；另有 1 条纯文档分支 `docs/009-v15-archive-and-prisk-workflow`）。
- **Monorepo 目录结构**：前后端分离 Monorepo，后端清单位于深度 1 子目录 `backend/pyproject.toml` 与 `backend/alembic.ini`；`HEAD` 快照含 `122` 个 Python 文件、`11` 个 Alembic 迁移版本（`backend/alembic/versions/*.py`）、`38` 个 Pydantic `BaseModel`、`17` 个 SQLAlchemy 2.0 ORM 模型与 `1` 个 `BaseSettings` 配置类（`backend/app/core/config.py:Settings`）。
- **依赖栈声明（`backend/pyproject.toml`）**：`fastapi[standard]`、`pydantic-settings`、`sqlalchemy>=2.0`、`alembic`、`psycopg[binary]`、`pwdlib[argon2]`、`pillow`、`tzdata`。
- **试跑样本范围**：全量覆盖主干 `--first-parent` 中触及 `.py` 或依赖/迁移清单的 **全部 `30` 笔提交**（时间跨度 `2026-07-21` 至 `2026-11-11`），零配置执行 `analyze_branches(..., preset="balanced")` 并使用同一 `AnalysisSnapshotCache` 连续切换 4 套命名预设（`balanced`、`security_focus`、`release_migration`、`daily_review`）。

---

## 2. 零配置栈探测、零误启用与四层状态守恒

| 核验维度 | 试跑实测结果（`n = 30` 提交） | 结论 |
| :--- | :--- | :---: |
| Monorepo 深度 1 零配置识别 | `30 / 30` 均经 `source = "manifest"` 从 `backend/pyproject.toml` 识别 | **通过** |
| 激活规则包组合 | `30 / 30` 精确激活 `alembic, fastapi, pydantic, python, sqlalchemy, workflow`（6 包，34 条活跃规则） | **通过** |
| `django` / `drf` 零误启用 | `skipped_packs = ["django", "drf"]`，`excluded_by_stack_count = 23`；进入 `rule_outcomes` 与产出的 Findings 严格为 **`0`** | **通过** |
| 四层状态数量守恒 | `30 / 30` 满足 `57 == active_pack_rules + excluded_by_stack`、`34 == enabled + disabled` 与 `enabled == hit + not_found + unanalyzed` | **通过** |
| 未覆盖依赖诚实披露 | `detected_unsupported_deps` 随依赖演进准确披露 `psycopg`（30）、`tzdata`（30）、`pwdlib`（28）、`pillow`（16） | **通过** |
| 三级快照缓存复用 | 90 次预设切换全部命中 Tier 1（`rules_rerun = 90 / 90`），零重复 Diff/AST 解析 | **通过** |

---

## 3. 蓝图第 8 节关键 FastAPI 真实写法覆盖核验

| 真实工程模式 | `HEAD` 与历史实况 | 对应规则实测表现 |
| :--- | :--- | :--- |
| **同步 `def` 端点为主** | `62` 个同步 `def` 路由 + `1` 个 `async def` 路由；历史共 `13` 笔提交修改 `router.py` | 同步与异步路由均正常解析，`code.fastapi_blocking_call_in_async_route` 与 `api.fastapi_route_contract_changed` **0 误报** |
| **泛型 `response_model=Page[T]`** | `10` 处泛型响应模型（含 `Page[PostResponse]`、`Page[QAResponse]`、`Page[ExpenditureResponse]`、`Page[PostCommentResponse]`、`list[MemberSummaryCardResponse]`、`dict[str, object]`），覆盖 `7` 笔历史提交 | `ast.Subscript` 泛型解析正常，`api.fastapi_response_model_removed` **0 误报** |
| **自定义鉴权与 CSRF `Depends(...)`** | `require_family_access`（34 处）、`get_current_user`（5 处）、`require_owner`（5 处）、`get_current_user_optional`（2 处），覆盖 `13` 笔鉴权提交与 `17` 笔 CSRF 相关提交 | 正常加权与演进未产生假警，`auth.fastapi_auth_dependency_removed` **0 误报** |
| **Alembic 迁移演进** | `backend/alembic/versions/` 共 `11` 个修订文件（10 笔增量建表/加列迁移 + 1 笔破坏性删列迁移） | 10 笔增量迁移全部静默 `NotFound`；1 笔真实删列迁移（`b2c3d4e5f6a7_multi_answer_qas.py`）精准触发 `data.alembic_destructive_migration` Gatekeeper 与 `data.alembic_raw_sql_or_unique_lock` |
| **`BaseSettings` 配置演进** | `backend/app/core/config.py:Settings`（`150` 行 / `5,237` 字符），历史共 `9` 笔提交修改 | Task `064` 补齐超 2,000 字符 Pydantic 大类逐字段回退后已全面解锁（`unsupported_structure_details` 由 `15 → 4`），并在 `145c956ed4` 精准检出 `cookie_secure=False` |

---

## 4. 四套预设分流表现与典型提交复盘

在 `30` 笔提交中，代码库测试协同度极高（`29 / 30` 笔同步修改测试，仅 `1` 笔纯 IDE 告警清理触发 `workflow.test_collaboration_gap`）；`4` 套预设给出清晰差异化的审阅视角：

| 预设 ID | 非零分提交数 | Low / Med / High | Gatekeeper 触发 | 审阅视角特征 |
| :--- | :---: | :---: | :---: | :--- |
| `balanced` | 12 / 30 | 29 / 0 / 1 | 1 (`58871ec51c`) | 综合均衡：仅将破坏性多表重构迁移置顶为 High |
| `security_focus` | 1 / 30 | 29 / 1 / 0 | 0 | 安全审阅：合法 CSRF 令牌零误报，解锁超大 `Settings` 后精准检出 `145c956ed4` 的 `cookie_secure=False` |
| `release_migration` | 3 / 30 | 29 / 0 / 1 | 1 (`58871ec51c`) | 发布/迁移护栏：仅聚焦 1 笔破坏性数据迁移与 2 笔 Schema 变更 |
| `daily_review` | 9 / 30 | 29 / 1 / 0 | 0 | 日常可读性：凭借 `max_depth = 3` 额外检出深层控制流嵌套 |

### 典型提交逐项复盘

| 提交（日期） | 变更概要 | `balanced` / `security` / `release` / `daily` | 命中规则与人工复核结论 |
| :--- | :--- | :---: | :--- |
| **`58871ec51c`** (`2026-11-11`) | 多回答问答主题重构（#36） | **`74 (H)`** / `0 (L)` / **`66 (H)`** / `0 (L)` *(GK)* | **全真阳性标杆案例**：单提交同时精准捕获 ① `data.alembic_destructive_migration`（Gatekeeper，3 处 `op.drop_column` 删除 `qas.answer`/`answered_by`/`answered_at`）；② `data.alembic_raw_sql_or_unique_lock`（1 处历史数据回填 `INSERT INTO qa_answers` + 3 处 `ALTER TABLE qas DROP CONSTRAINT` 原生 SQL）；③ `data.sqlalchemy_column_removed_or_renamed`（精确识别 `QA` 列变更 `['answer', 'answered_at', 'answered_by'] → ['is_proxy']`）；④ `api.pydantic_validator_removed_or_weakened`（`QAResponse.answered_by_display_name` 放宽移除 `min_length=1`）。且新建子表 `QAAnswer` 的 `ondelete="CASCADE"` 依设计不误报。 |
| **`f2f1b2b8e9`** (`2026-10-29`) | 图片编辑与媒体自动清理（#28） | `15 (L)` / `0 (L)` / `0 (L)` / **`44 (M)`** | **预设阈值分流案例**：`balanced` 仅检出 `code.global_mutable_state`（`EVENT_TITLES` 字典常量）；`daily_review` 启用更严格的 `code.deep_control_flow`（`max_depth = 3`），额外捕获 `backend/app/modules/posts/image_service.py:279` 嵌套深度 4 的控制流，将其抬升至 `Medium` 供日常可读性复核。 |
| **`145c956ed4`** (`2026-07-24`) | 会话认证与双提交 CSRF 实现 | `28 (L)` / **`28 (M)`** / `0 (L)` / `0 (L)` | **收敛与增强复验案例**：OWASP `csrf_token` 豁免后 `CsrfResponse`/`LoginResponse` 2 条安全误报归零；Task `064` 解锁超 2,000 字符 `Settings` 大类解析后，准确检出新增的 `cookie_secure: bool = False`（`security_focus` 精准标为 `28 Med`），且未改动校验器 `validate_timezone` 0 误报。 |
| **`2980b8fdc0`** (`2026-11-08`) / **`8de5b56fdc`** (`2026-08-09`) | 图库缩略图优化（#34）/ 帖子权限（#2） | `28 (L)` / `0 (L)` / `28 (L)` / `28 or 0 (L)` | 分别在 `MemberImageResponse` 新增 `thumbnail_url`、在 `PostResponse` 新增 `author_id`/`author_display_name`，触发 `api.pydantic_required_field_added`（属 `BaseModel` 构造契约提醒，未抬升至重点风险）。 |

---

## 5. 试跑反哺的 3 项通用收敛修复（核心引擎 6 文件 0 改动）

本次真实项目试跑额外暴露了 3 处跨项目通用的规则包与语言基类边界问题，均已按通用工程原则修复、补充单测，并同步重跑公开 120 PR 语料保持行为一致：

1. **Python 内置标量/容器基类 `(str, Enum)` 识别（`domain/ast/framework_bases.py`）**：原 `NON_FRAMEWORK_BUILTIN_BASES` 包含 `Enum`/`StrEnum` 但遗漏 `str`/`int` 等内置基类，导致 `EiheiZone` 中 9 个 `class X(str, Enum)` 枚举类产生 `35` 次 `missing_framework_context`。补齐内置类型后，`EiheiZone` 的 `missing_framework_context` 降至 **`0`**，同时将公开 120 PR 的 `missing_framework_context` 进一步从 `88` 压降至 **`65`**。
2. **OWASP Double-Submit `csrf_token` 豁免（`packs/pydantic/models.py`）**：`CsrfResponse.csrf_token` 与 `LoginResponse.csrf_token` 属标准反 CSRF 同步/双提交令牌，设计上即须下发给前端并在请求头回传。将 `csrf_token`/`xsrf_token`/`anti_csrf_token` 纳入精确豁免后，`EiheiZone` 认证提交 2 条安全误报归零，同时服务端密钥 `csrf_secret` 仍保持命中。
3. **SQLAlchemy 大模型跨 2,000 字符截断边界列集合对齐（`packs/sqlalchemy/models.py`）**：提交 `58871ec51c` 中 `class QA` 由超过 2,000 字符（`base` 截断，仅载变更列）缩减至 2,000 字符以内（`head` 完整，含全部列），原先直接做集合差导致 6 个未改动列被误列入 `added_columns`。现引入 `complete` 状态、`class_member_names` 与变更字段交集过滤，既精准修正 `QA` 告警文本（`['answer', 'answered_at', 'answered_by'] → ['is_proxy']`），也防堵了模型跨 2,000 字符增长时的假删列误报。

---

## 6. 诚实记录的当前静态边界（不做项目特化过拟合）

试跑同时暴露了 3 项客观存在的通用静态边界，刻意保留现状而非针对 `EiheiZone` 做特化补丁，供后续版本按通用机制演进：

1. **非字面量字段约束与非标准资源打开（`unsupported_structure_details` = 4）**：Task `064` 补齐超 2,000 字符 Pydantic 大类逐字段回退后，`Settings` 类已全面解锁（`unsupported_structure_details` 由 `15 → 4`），剩余 4 项均属客观静态边界（非字面量常量 `Field(max_length=MAX_TITLE_LENGTH)` 与 Pillow `Image.open`）。
2. **`BaseModel` 响应模型新增必填字段语义区分**：`api.pydantic_required_field_added` 目前统一覆盖所有 `BaseModel` 子类，在 `MemberImageResponse` / `PostResponse` 新增字段时给出 `Low (28)` 提醒（虽对内部 Python 构造调用方有契约影响，但对纯 JSON 消费端通常后向兼容）。
3. **模块级只读配置字面量容器**：`code.global_mutable_state` 在 `7` 笔提交中命中 `10` 处模块级 `set`/`dict` 字面量（如 `ALLOWED_FORMATS`、`_HEIC_BRANDS`、`EVENT_TITLES`、`HTTP_ERROR_CODES`、`convention`），符合该规则“提示复核共享可变容器（可按需固化为 `frozenset`/`MappingProxyType`），不判断是否存在运行时写入”的既定语义，且均保持在 `Low (15)` 不干扰重点分流。
