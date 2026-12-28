"""Native Django / DRF framework base sets and single-expression base classification.

This module defines the closed native Django and Django REST Framework base-class
sets used across AST structure extraction and framework-gated domain rules. It
contains zero repository-specific hardcoded classes (such as NetBox subclasses);
project-specific custom bases are resolved via zero-config static inheritance
tracing (``base_resolver.py``) or optional project configuration (``.prisk.toml``).
"""

from __future__ import annotations

from typing import Any


NATIVE_SERIALIZER_BASES: frozenset[str] = frozenset({
    "BaseSerializer",
    "Serializer",
    "ModelSerializer",
    "HyperlinkedModelSerializer",
    "ListSerializer",
})

NATIVE_VIEWSET_BASES: frozenset[str] = frozenset({
    "ViewSetMixin",
    "ViewSet",
    "GenericViewSet",
    "ModelViewSet",
    "ReadOnlyModelViewSet",
})

NATIVE_GENERIC_VIEW_BASES: frozenset[str] = frozenset({
    "GenericAPIView",
    "CreateAPIView",
    "ListAPIView",
    "RetrieveAPIView",
    "DestroyAPIView",
    "UpdateAPIView",
    "ListCreateAPIView",
    "RetrieveUpdateAPIView",
    "RetrieveDestroyAPIView",
    "RetrieveUpdateDestroyAPIView",
})

NATIVE_API_VIEW_BASES: frozenset[str] = frozenset({
    "APIView",
})

NATIVE_LIST_VIEW_BASES: frozenset[str] = frozenset({
    "ModelViewSet",
    "ReadOnlyModelViewSet",
    "GenericViewSet",
    "GenericAPIView",
    "ListAPIView",
    "ListCreateAPIView",
})

NATIVE_MODEL_SERIALIZER_BASES: frozenset[str] = frozenset({
    "ModelSerializer",
    "HyperlinkedModelSerializer",
})

NATIVE_QUERYSET_VIEW_BASES: frozenset[str] = NATIVE_VIEWSET_BASES | NATIVE_GENERIC_VIEW_BASES

NATIVE_MODEL_BASES: frozenset[str] = frozenset({
    "Model",
    "AbstractBaseUser",
    "AbstractUser",
})

NATIVE_PYDANTIC_MODEL_BASES: frozenset[str] = frozenset({
    "BaseModel",
})

NATIVE_PYDANTIC_SETTINGS_BASES: frozenset[str] = frozenset({
    "BaseSettings",
})

NATIVE_SQLALCHEMY_MODEL_BASES: frozenset[str] = frozenset({
    "DeclarativeBase",
    "DeclarativeBaseNoMeta",
})

SQLALCHEMY_DECLARATIVE_FACTORIES: frozenset[str] = frozenset({
    "declarative_base",
    "generate_base",
})

NATIVE_FRAMEWORK_BASES: frozenset[str] = (
    NATIVE_SERIALIZER_BASES
    | NATIVE_VIEWSET_BASES
    | NATIVE_GENERIC_VIEW_BASES
    | NATIVE_API_VIEW_BASES
    | NATIVE_MODEL_BASES
    | NATIVE_PYDANTIC_MODEL_BASES
    | NATIVE_PYDANTIC_SETTINGS_BASES
    | NATIVE_SQLALCHEMY_MODEL_BASES
)

NON_FRAMEWORK_BUILTIN_BASES: frozenset[str] = frozenset({
    "object",
    "str",
    "int",
    "float",
    "bytes",
    "bytearray",
    "bool",
    "dict",
    "list",
    "set",
    "frozenset",
    "tuple",
    "ABC",
    "Protocol",
    "Generic",
    "Enum",
    "IntEnum",
    "StrEnum",
    "Flag",
    "IntFlag",
    "NamedTuple",
    "TypedDict",
    "Exception",
    "BaseException",
    "ValueError",
    "TypeError",
    "RuntimeError",
    "KeyError",
    "AttributeError",
    "PermissionError",
    "OSError",
})

# Standard Django / DRF / unittest classes that are statically known NOT to be
# DRF API views/viewsets, DRF serializers, or Django ORM models.
NON_TARGET_STANDARD_BASES: frozenset[str] = frozenset({
    # Django migrations
    "Migration",
    # Django / unittest / DRF test cases
    "TestCase",
    "SimpleTestCase",
    "TransactionTestCase",
    "LiveServerTestCase",
    "StaticLiveServerTestCase",
    "APITestCase",
    "APISimpleTestCase",
    "APITransactionTestCase",
    "APILiveServerTestCase",
    "IsolatedAsyncioTestCase",
    # Django forms & formsets
    "BaseForm",
    "Form",
    "BaseModelForm",
    "ModelForm",
    "BaseFormSet",
    "BaseModelFormSet",
    "BaseInlineFormSet",
    # Django admin
    "ModelAdmin",
    "InlineModelAdmin",
    "TabularInline",
    "StackedInline",
    "AdminSite",
    "SimpleListFilter",
    "ListFilter",
    # Django management commands & app configs
    "BaseCommand",
    "LabelCommand",
    "AppCommand",
    "AppConfig",
    # Django classic HTML views & mixins (non-DRF)
    "View",
    "TemplateView",
    "RedirectView",
    "DetailView",
    "ListView",
    "FormView",
    "CreateView",
    "UpdateView",
    "DeleteView",
    "TemplateResponseMixin",
    "ContextMixin",
    "SingleObjectMixin",
    "MultipleObjectMixin",
    # Django ORM helpers / auth backends / middleware / storage / widgets
    "Manager",
    "QuerySet",
    "TextChoices",
    "IntegerChoices",
    "Choices",
    "BaseBackend",
    "ModelBackend",
    "MiddlewareMixin",
    "Storage",
    "FileSystemStorage",
    "Widget",
    "Field",
    "CharField",
    "IntegerField",
    "BooleanField",
    "ChoiceField",
    "ModelChoiceField",
    "ModelMultipleChoiceField",
    # DRF non-view / non-serializer framework components
    "BasePermission",
    "BaseAuthentication",
    "BaseThrottle",
    "SimpleRateThrottle",
    "UserRateThrottle",
    "AnonRateThrottle",
    "BasePagination",
    "PageNumberPagination",
    "LimitOffsetPagination",
    "CursorPagination",
    "BaseFilterBackend",
    "BaseRenderer",
    "BaseParser",
    "BaseRouter",
    "SimpleRouter",
    "DefaultRouter",
    "BaseMetadata",
    "AutoSchema",
    # Common third-party Django / DRF ecosystem non-target base classes
    "FilterSet",
    "BaseFilterSet",
    "CharFilter",
    "MultipleChoiceFilter",
    "BooleanFilter",
    "NumberFilter",
    "DateFilter",
    "DateTimeFilter",
    "UUIDFilter",
    "Table",
    "BaseTable",
    "Resource",
    "ModelResource",
    "ImportExportModelAdmin",
    "ImportMixin",
    "ExportMixin",
    "MigratorTestCase",
    "SwaggerAutoSchema",
    "OpenApiAuthenticationExtension",
    "OpenApiSerializerExtension",
    # Python stdlib common base classes
    "UserDict",
    "UserList",
    "UserString",
    "Mapping",
    "MutableMapping",
    "Sequence",
    "MutableSequence",
    "Set",
    "MutableSet",
    "ContextDecorator",
    "AbstractContextManager",
    "JSONEncoder",
    "JSONDecoder",
    "Thread",
    "Process",
    "Formatter",
    "Handler",
    "Filter",
    "HTMLParser",
    # SQLAlchemy / FastAPI / Starlette / httpx non-model standard bases
    "AsyncAttrs",
    "TypeDecorator",
    "SQLAlchemyError",
    "StaticFiles",
    "BaseHTTPMiddleware",
    "APIRoute",
    "APIRouter",
    "AsyncHTTPTransport",
    "HTTPTransport",
    "BaseTransport",
})

UNAMBIGUOUS_NON_TARGET_BARE_BASES: frozenset[str] = frozenset({
    "Migration",
    "TestCase",
    "SimpleTestCase",
    "TransactionTestCase",
    "LiveServerTestCase",
    "APITestCase",
    "APISimpleTestCase",
    "APITransactionTestCase",
    "ModelForm",
    "ModelAdmin",
    "TabularInline",
    "StackedInline",
    "BaseCommand",
    "AppConfig",
    "TextChoices",
    "IntegerChoices",
    "FilterSet",
    "BaseFilterSet",
    "ModelResource",
    "ImportExportModelAdmin",
    "MigratorTestCase",
    "SwaggerAutoSchema",
})

NATIVE_FRAMEWORK_MODULE_PREFIXES: tuple[str, ...] = (
    "rest_framework",
    "django.db.models",
    "django.contrib.auth.models",
    "django.contrib.gis.db.models",
    "pydantic",
    "pydantic_settings",
    "sqlalchemy",
)

NON_TARGET_STANDARD_MODULE_PREFIXES: tuple[str, ...] = (
    "django.db.migrations",
    "django.forms",
    "django.test",
    "django.contrib.admin",
    "django.contrib.auth.backends",
    "django.contrib.auth.forms",
    "django.contrib.auth.mixins",
    "django.core.management",
    "django.core.files.storage",
    "django.apps",
    "django.views",
    "django.utils",
    "django.db.models",
    "rest_framework.test",
    "rest_framework.permissions",
    "rest_framework.authentication",
    "rest_framework.throttling",
    "rest_framework.pagination",
    "rest_framework.filters",
    "rest_framework.renderers",
    "rest_framework.parsers",
    "rest_framework.routers",
    "rest_framework.fields",
    "rest_framework.schemas",
    "django_filters",
    "django_tables2",
    "import_export",
    "django_test_migrations",
    "drf_yasg",
    "drf_spectacular",
    "unittest",
    "abc",
    "enum",
    "typing",
    "collections",
    "contextlib",
    "json",
    "logging",
    "threading",
    "multiprocessing",
    "html.parser",
    "starlette",
    "fastapi.routing",
    "fastapi.staticfiles",
    "fastapi.middleware",
    "httpx",
    "sqlalchemy.types",
    "sqlalchemy.exc",
)

SENSITIVE_SETTING_NAMES: frozenset[str] = frozenset({
    "SECRET_KEY",
    "SECRET_KEY_FALLBACKS",
    "DEBUG",
    "ALLOWED_HOSTS",
    "DATABASES",
    "CSRF_COOKIE_SECURE",
    "SESSION_COOKIE_SECURE",
})

DRF_GLOBAL_SETTING_NAMES: frozenset[str] = frozenset({
    "REST_FRAMEWORK",
    "CORS_ALLOW_ALL_ORIGINS",
    "CORS_ORIGIN_ALLOW_ALL",
})

MIGRATION_DECLARATIVE_ATTRS: frozenset[str] = frozenset({
    "operations",
    "dependencies",
    "replaces",
    "run_before",
})

DJANGO_DECLARATIVE_CLASS_ATTRS: frozenset[str] = frozenset({
    # DRF View / ViewSet / APIView declarative configuration
    "permission_classes",
    "authentication_classes",
    "throttle_classes",
    "renderer_classes",
    "parser_classes",
    "filter_backends",
    "filterset_fields",
    "filter_fields",
    "search_fields",
    "ordering_fields",
    "ordering_field_aliases",
    "ordering",
    "http_method_names",
    "lookup_field",
    "fixtures",
    "csv_headers",
    "permission_map",
    "required_attributes",
    "required_overrides",
    "extra_unique_fields",
    "field_prefix",
    # Django Admin / Form / ModelAdmin / Field declarative configuration
    "list_display",
    "list_display_links",
    "list_filter",
    "list_editable",
    "list_select_related",
    "fieldsets",
    "add_fieldsets",
    "readonly_fields",
    "raw_id_fields",
    "autocomplete_fields",
    "filter_horizontal",
    "filter_vertical",
    "inlines",
    "actions",
    "fields",
    "exclude",
    "field_order",
    "default_validators",
    "default_error_messages",
    "error_messages",
    "prepopulated_fields",
    "date_hierarchy",
    "extra_kwargs",
    "read_only_fields",
    "required_fields",
    "validators",
    "indexes",
    "constraints",
    "unique_together",
    "index_together",
    "permissions",
    "default_permissions",
})

MODULE_DECLARATIVE_CONTAINER_NAMES: frozenset[str] = frozenset({
    "urlpatterns",
    "url_patterns",
    "apipatterns",
    "__all__",
    "__slots__",
})


def is_native_framework_module(module_name: str | None) -> bool:
    """Return True when ``module_name`` belongs to native DRF or Django model packages."""
    if not module_name:
        return False
    cleaned = module_name.strip()
    return any(
        cleaned == prefix or cleaned.startswith(f"{prefix}.")
        for prefix in NATIVE_FRAMEWORK_MODULE_PREFIXES
    )


def is_non_target_standard_module(module_name: str | None) -> bool:
    """Return True when ``module_name`` belongs to standard Python/Django/DRF non-target packages."""
    if not module_name:
        return False
    cleaned = module_name.strip()
    return any(
        cleaned == prefix or cleaned.startswith(f"{prefix}.")
        for prefix in NON_TARGET_STANDARD_MODULE_PREFIXES
    )


def strip_generic_args(expression: str | None) -> str | None:
    """Strip trailing generic type arguments (e.g. ``Generic[T]`` -> ``Generic``)."""
    if not isinstance(expression, str):
        return None
    text = expression.strip()
    if not text:
        return None
    if "[" in text:
        text = text.split("[", 1)[0].strip()
    return text or None


def last_segment(expression: str | None) -> str | None:
    """Return the final dotted identifier segment, or None when unreadable/dynamic."""
    text = strip_generic_args(expression)
    if text is None:
        return None
    if "(" in text or ")" in text:
        return None
    normalized = text.replace("\\", "/")
    parts = [part.strip() for part in normalized.split(".")]
    if not parts or any(not part or not part.isidentifier() for part in parts):
        return None
    return parts[-1]


def dotted_parts(expression: str | None) -> list[str] | None:
    """Split a static dotted base expression into validated identifier segments."""
    text = strip_generic_args(expression)
    if text is None or "(" in text or ")" in text:
        return None
    parts = [part.strip() for part in text.split(".")]
    if not parts or any(not part or not part.isidentifier() for part in parts):
        return None
    return parts


def lookup_custom_base(
    expression: str | None,
    custom_base_map: dict[str, str] | None,
) -> str | None:
    """Match an optional project-configured mapping by exact expression or last segment."""
    if not custom_base_map:
        return None
    clean = strip_generic_args(expression)
    if clean and clean in custom_base_map:
        return custom_base_map[clean]
    segment = last_segment(expression)
    if segment and segment in custom_base_map:
        return custom_base_map[segment]
    return None


def resolve_framework_base(
    expression: str | None,
    *,
    custom_base_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Resolve one base expression against optional project mappings and native DRF/Django sets."""
    segment = last_segment(expression)
    if segment is None:
        return {
            "status": "unreadable",
            "last_segment": None,
            "native_base": None,
            "native_bases": [],
            "source": "unreadable",
        }
    mapped = lookup_custom_base(expression, custom_base_map)
    if mapped is not None:
        return {
            "status": "project_configured",
            "last_segment": segment,
            "native_base": mapped,
            "native_bases": [mapped],
            "source": "project_configured",
        }
    if segment in NATIVE_FRAMEWORK_BASES:
        return {
            "status": "native",
            "last_segment": segment,
            "native_base": segment,
            "native_bases": [segment],
            "source": "native",
        }
    if segment in NON_FRAMEWORK_BUILTIN_BASES:
        return {
            "status": "non_framework",
            "last_segment": segment,
            "native_base": None,
            "native_bases": [],
            "source": "builtin",
        }
    return {
        "status": "unlisted",
        "last_segment": segment,
        "native_base": None,
        "native_bases": [],
        "source": "unlisted",
    }


def resolve_class_bases(
    base_expressions: list[str | None] | None,
    *,
    custom_base_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Resolve every class base expression without cross-file context."""
    expressions = list(base_expressions or [])
    resolved = [resolve_framework_base(item, custom_base_map=custom_base_map) for item in expressions]
    return aggregate_resolved_bases(expressions, resolved)


def aggregate_resolved_bases(
    expressions: list[str | None],
    resolved: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate per-base resolution records into the canonical class details payload."""
    native_or_mapped: list[str] = []
    seen_natives: set[str] = set()
    for item in resolved:
        candidates = item.get("native_bases")
        if isinstance(candidates, list) and candidates:
            for base_name in candidates:
                if isinstance(base_name, str) and base_name and base_name not in seen_natives:
                    seen_natives.add(base_name)
                    native_or_mapped.append(base_name)
        else:
            single = item.get("native_base")
            if isinstance(single, str) and single and single not in seen_natives:
                seen_natives.add(single)
                native_or_mapped.append(single)

    unlisted = [
        str(item["last_segment"])
        for item in resolved
        if item.get("status") == "unlisted" and item.get("last_segment")
    ]
    unreadable = any(item.get("status") == "unreadable" for item in resolved)
    return {
        "base_expressions": expressions,
        "resolved_bases": resolved,
        "native_or_mapped_bases": native_or_mapped,
        "unlisted_last_segments": unlisted,
        "has_unreadable_base": unreadable,
    }


def classify_class_framework_bases(
    klass: dict[str, Any],
    target_natives: frozenset[str],
) -> dict[str, Any]:
    """Classify a class AST node against ``target_natives`` using pre-resolved details when available."""
    details = klass.get("details") if isinstance(klass.get("details"), dict) else {}
    if (
        isinstance(details.get("resolved_bases"), list)
        and isinstance(details.get("native_or_mapped_bases"), list)
    ):
        resolved_payload = details
    else:
        bases = details.get("base_expressions") or details.get("bases") or []
        resolved_payload = resolve_class_bases(list(bases) if isinstance(bases, list) else [])

    natives = set(resolved_payload.get("native_or_mapped_bases") or [])
    matched = natives & target_natives
    if matched:
        return {"status": "applicable", "bases": matched, "all_natives": natives}
    if resolved_payload.get("unlisted_last_segments") or resolved_payload.get("has_unreadable_base"):
        return {"status": "framework", "bases": natives, "all_natives": natives}
    return {"status": "out", "bases": natives, "all_natives": natives}
