# 框架契约规则卡片（`backend_contract`）

本目录保存 **25 条** 面向 Django / DRF 与 FastAPI 生态（FastAPI / Pydantic / SQLAlchemy）的框架契约规则设计卡片，涵盖接口行为（`api`）、认证与权限（`auth`）、应用配置（`config`）及框架数据信号/SQL（`data`）。

完整运行时参数、规则包归属、四套预设权重与触发摘要请以自动生成的 [规则参考手册](../../README.md) 为准，基类零配置追踪规则见 [框架基类零配置解析规范](../../known-framework-bases.md)。

## 接口行为（`api` · 8 条）

- [`api.drf_viewset_action_changed`](api.drf_viewset_action_changed.md) — ViewSet 暴露动作变化（标准动作或 `@action` 增删与配置变更）
- [`api.drf_public_parameter_added`](api.drf_public_parameter_added.md) — 公有接口新增必填参数（Serializer 字段或 `@api_view`/`@action` 必填参数）
- [`api.drf_public_parameter_removed`](api.drf_public_parameter_removed.md) — 公有接口删除既有参数或 Serializer 字段
- [`api.django_url_pattern_changed`](api.django_url_pattern_changed.md) — 路由映射删除或路径/视图/名称变更（纯新增路由不触发）
- [`api.drf_serializer_fields_all_exposed`](api.drf_serializer_fields_all_exposed.md) — `ModelSerializer` 使用 `Meta.fields = "__all__"` 或空 `Meta.exclude`
- [`api.drf_pagination_disabled`](api.drf_pagination_disabled.md) — DRF 列表视图显式设置 `pagination_class = None`
- [`api.fastapi_response_model_removed`](api.fastapi_response_model_removed.md) — FastAPI 路由移除 `response_model` 出参裁剪或显式置为 `None`
- [`api.pydantic_validator_removed_or_weakened`](api.pydantic_validator_removed_or_weakened.md) — Pydantic 校验器或 `Field` 约束移除/放宽

## 认证与权限（`auth` · 10 条）

- [`auth.django_csrf_exempt_added`](auth.django_csrf_exempt_added.md) — 新增 `@csrf_exempt` 或 `method_decorator(csrf_exempt)`
- [`auth.drf_permission_policy_downgrade`](auth.drf_permission_policy_downgrade.md) — DRF 视图或 `@action` 权限显式降级为 `AllowAny` 或空列表（**Gatekeeper**）
- [`auth.drf_permission_decorator_removed`](auth.drf_permission_decorator_removed.md) — 视图上的权限装饰器被移除
- [`auth.drf_queryset_scope_tighten_bypassed`](auth.drf_queryset_scope_tighten_bypassed.md) — ViewSet / `GenericAPIView` 的 `get_queryset` 改为未过滤的 `objects.all()`
- [`auth.drf_authentication_bypassed`](auth.drf_authentication_bypassed.md) — 视图、装饰器或 `@action` 显式清空 `authentication_classes`
- [`auth.drf_throttle_bypassed`](auth.drf_throttle_bypassed.md) — 视图、装饰器或 `@action` 显式清空 `throttle_classes`
- [`auth.drf_serializer_readonly_relaxed`](auth.drf_serializer_readonly_relaxed.md) — 已有 Serializer 撤销 `read_only_fields` / `read_only=True` / `extra_kwargs` 只读保护
- [`auth.fastapi_auth_dependency_removed`](auth.fastapi_auth_dependency_removed.md) — FastAPI 路由鉴权依赖移除或降级为可选（**Gatekeeper**）
- [`auth.fastapi_router_dependencies_weakened`](auth.fastapi_router_dependencies_weakened.md) — FastAPI `APIRouter` 或 `include_router` 依赖列表缩减或清空
- [`auth.pydantic_sensitive_field_exposed`](auth.pydantic_sensitive_field_exposed.md) — Pydantic 响应模型暴露敏感字段（`password` / `secret` / `token` 等）

## 应用配置（`config` · 4 条）

- [`config.django_sensitive_settings_changed`](config.django_sensitive_settings_changed.md) — Django 安全敏感配置向放宽方向变更
- [`config.drf_global_settings_weakened`](config.drf_global_settings_weakened.md) — `REST_FRAMEWORK` 全局安全键或 `CORS_ALLOW_ALL_ORIGINS` 放宽（全局默认权限降级子条件启用 **Gatekeeper**）
- [`config.fastapi_cors_wildcard_credentials`](config.fastapi_cors_wildcard_credentials.md) — FastAPI `CORSMiddleware` 同时开启通配符源与 `allow_credentials=True`
- [`config.pydantic_settings_weakened`](config.pydantic_settings_weakened.md) — Pydantic `BaseSettings` 安全配置默认值放宽

## 框架数据与信号（`data` · 3 条）

- [`data.django_raw_sql_execution`](data.django_raw_sql_execution.md) — 绕过 ORM 的原生 SQL 调用（`raw`、`extra`、`RawSQL`、`cursor.execute`）
- [`data.django_signal_receiver_leak`](data.django_signal_receiver_leak.md) — Django 信号接收器注册缺少 `dispatch_uid`
- [`data.sqlalchemy_raw_sql_execution`](data.sqlalchemy_raw_sql_execution.md) — SQLAlchemy 动态原生 SQL 拼接执行（`text()` / `exec_driver_sql()` / 裸字符串 `execute()`）
