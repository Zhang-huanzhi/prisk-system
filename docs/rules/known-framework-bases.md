# 框架基类零配置解析规范

本页定义 Prisk-System 的框架基类身份判定闭集、零配置静态继承链解析边界与可选项目配置机制（覆盖 Django / DRF、Pydantic 与 SQLAlchemy）。

`backend/prisk/domain/ast/framework_bases.py` **不硬编码任何特定业务仓库的私有基类**，仅保留原生框架与标准生态基类闭集；仓库内部的二次封装基类由 `backend/prisk/domain/ast/base_resolver.py` 在零配置下自动静态追踪，第三方依赖包或动态继承等静态不可达场景则通过完全可选的 `.prisk.toml` / `pyproject.toml` 声明覆盖。

---

## 1. 原生框架基类分层闭集

| 语义分组 | 原生基类闭集 | 适用规则 / 规则包 |
| :--- | :--- | :--- |
| **DRF Serializer 族** (`NATIVE_SERIALIZER_BASES`) | `BaseSerializer`、`Serializer`、`ModelSerializer`、`HyperlinkedModelSerializer`、`ListSerializer` | `drf`：`api.drf_public_parameter_added`、`api.drf_public_parameter_removed`、`auth.drf_serializer_readonly_relaxed`（`NATIVE_MODEL_SERIALIZER_BASES` 另用于 `api.drf_serializer_fields_all_exposed`） |
| **DRF ViewSet 族** (`NATIVE_VIEWSET_BASES`) | `ViewSetMixin`、`ViewSet`、`GenericViewSet`、`ModelViewSet`、`ReadOnlyModelViewSet` | `drf`：`api.drf_viewset_action_changed`、`auth.drf_queryset_scope_tighten_bypassed` |
| **DRF 通用视图族** (`NATIVE_GENERIC_VIEW_BASES`) | `GenericAPIView`、`CreateAPIView`、`ListAPIView`、`RetrieveAPIView`、`DestroyAPIView`、`UpdateAPIView`、`ListCreateAPIView`、`RetrieveUpdateAPIView`、`RetrieveDestroyAPIView`、`RetrieveUpdateDestroyAPIView` | `drf`：`auth.drf_queryset_scope_tighten_bypassed`（与 ViewSet 族共同构成 `NATIVE_QUERYSET_VIEW_BASES`）；列表视图子集 `NATIVE_LIST_VIEW_BASES` 用于 `api.drf_pagination_disabled` |
| **DRF APIView 基类** (`NATIVE_API_VIEW_BASES`) | `APIView` | 作为已知原生基类记录，不触发 ViewSet 或 `get_queryset` 规则 |
| **Django Model 族** (`NATIVE_MODEL_BASES`) | `Model`、`AbstractBaseUser`、`AbstractUser` | `django`：`data.django_field_rename_without_db_column`、`data.django_cascade_delete_introduced`、`data.django_unique_constraint_added` |
| **Pydantic Model / Settings 族** (`NATIVE_PYDANTIC_MODEL_BASES` / `NATIVE_PYDANTIC_SETTINGS_BASES`) | `BaseModel`、`BaseSettings` | `pydantic`：`api.pydantic_required_field_added`、`api.pydantic_field_removed_or_type_changed`、`api.pydantic_validator_removed_or_weakened`、`auth.pydantic_sensitive_field_exposed`、`config.pydantic_settings_weakened` |
| **SQLAlchemy ORM 基类与声明工厂** (`NATIVE_SQLALCHEMY_MODEL_BASES` / `SQLALCHEMY_DECLARATIVE_FACTORIES`) | `DeclarativeBase`、`DeclarativeBaseNoMeta`，以及 `Base = declarative_base()` / `generate_base()` / `@as_declarative()` 声明式工厂 | `sqlalchemy`：`data.sqlalchemy_non_null_tightened`、`data.sqlalchemy_cascade_delete_introduced`、`data.sqlalchemy_unique_constraint_added`、`data.sqlalchemy_column_removed_or_renamed`（亦直接认可含 `__tablename__` 的具体表模型） |
| **非框架内建基类** (`NON_FRAMEWORK_BUILTIN_BASES`) | `object`、`str`、`int`、`dict`、`list`、`ABC`、`Protocol`、`Generic`、`Enum`、`IntEnum`、`StrEnum`、`Flag`、`IntFlag`、`NamedTuple`、`TypedDict`、`Exception`、`BaseException` 等 | 静态确认为非框架类，不产生 `missing_framework_context` 误报缺口 |
| **标准非目标生态基类** (`NON_TARGET_STANDARD_BASES`) | 标准 Django / DRF / unittest、通用 Django 生态（`django_filters`、`django_tables2`、`import_export`、`django_test_migrations`、`drf_yasg`/`drf_spectacular`）及 Starlette / httpx / SQLAlchemy 非模型基类（如 `BaseHTTPMiddleware`、`TypeDecorator`、`Auth` 等） | 当显式来源于标准生态模块或属于无歧义标准名时，静态确认为 `non_framework`（含其仓内子类），防止测试、表单、中间件、类型装饰器等非目标类污染 `missing_framework_context` |

---

## 2. 零配置静态继承链解析边界

引擎在**严守三态诚实性、绝不依据类名后缀（如 `*ViewSet`、`*Serializer`）瞎猜**的前提下，按以下优先级自动解析每个 Python 类的基类：

1. **可选项目配置显式映射**：命中 `.prisk.toml` 或 `pyproject.toml` 中的 `[framework.base_mappings]`（支持完整表达式或末段标识符精确匹配）；
2. **显式原生框架导入（含 `import ... as ...` 别名）**：识别来自 `rest_framework.*`、`django.db.models*`、`django.contrib.auth.models*`、`django.contrib.gis.db.models*`、`pydantic*`、`pydantic_settings*`、`sqlalchemy.orm*` 的原生类、声明式工厂及其本地别名；
3. **同文件类定义与别名追踪**：追踪当前文件内多层父类继承、顶层类别名赋值及 `Base = declarative_base()` 工厂赋值；
4. **仓内跨文件按需静态追踪**：通过只读 `SourceLoader` 端口读取同一提交快照中的相对导入、绝对导入（支持基于变更路径自动推断 `src/`、`backend/`、`server/`、`app/` 及项目包根）与 `__init__.py` 显式/包内通配重导出链；
   - 默认受最大深度 `max_depth = 6`、单侧最大外部文件预算 `max_files_per_side = 64` 与循环继承检测保护；
   - 若所有父类均静态终止于无父类普通类、`NON_FRAMEWORK_BUILTIN_BASES` 或显式确认的标准非目标生态基类（`NON_TARGET_STANDARD_BASES`），则标记为 `non_framework`，不制造虚假缺口；
5. **诚实降级**：第三方已安装包（仓库内无源码）、外部星号导入、动态调用基类、循环继承或超出深度预算时，标记为 `unlisted` / `unreadable`，由规则层输出 `Unanalyzed (missing_framework_context)`。

---

## 3. 可选项目进阶配置（默认无感）

大多数二次封装在仓库内部的自定义基类（例如 NetBox 的 `NetBoxModelViewSet` / `PrimaryModelSerializer` 或 FastAPI / SQLAlchemy 项目的自定义 `Base` / `APISchema`）无需任何配置即可由零配置解析器自动追踪。

仅当项目继承了**第三方依赖包基类**、存在非标准源码根或需显式覆写激活规则包时，才按需在被分析仓库根目录放置 `.prisk.toml`（或在 `pyproject.toml` 中增加 `[tool.prisk]` 段）：

```toml
# .prisk.toml（完全可选；或在 pyproject.toml 中写作 [tool.prisk.*]）
[packs]
enabled = ["fastapi", "pydantic", "sqlalchemy", "alembic"]

[framework]
max_depth = 6
source_roots = ["src", "backend", "server"]

[framework.base_mappings]
# 仅在第三方包或静态不可达场景按需声明，右侧必须属于原生框架基类闭集
VendorModelViewSet = "ModelViewSet"
ThirdPartyModelSerializer = "ModelSerializer"
ExternalBaseModel = "Model"
ExternalSchema = "BaseModel"
```

发现优先级：`--project-config` 显式参数 → 工作区 `.prisk.toml` → 工作区 `pyproject.toml [tool.prisk]` → 目标 `head` 提交快照 `.prisk.toml` → 目标 `head` 提交快照 `pyproject.toml [tool.prisk]` → 默认零配置模式。

---

## 4. 与规则 Hit 的关系

基类身份解析只决定“该类是否落入对应规则的适用表面”，**不单独产生 Hit**：

- `api.drf_public_parameter_added` 上省略 `required` 的字段仍按规则契约记 `Unanalyzed`；写出 `required=True` 且无 `default=` 才命中；
- `auth.drf_queryset_scope_tighten_bypassed` 仍要求 `get_queryset` 实际返回未过滤的 `objects.all()`；方法名（如 `restrict_queryset`）本身不构成基类身份，去除该方法但未返回 `objects.all()` 时仍按规则原条件记 `Unanalyzed`；
- Pydantic / SQLAlchemy 规则同样仅在识别出目标模型继承链或显式 `__tablename__` 后再评估具体字段、约束与配置变化。
