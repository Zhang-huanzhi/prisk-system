"""End-to-end closed-set golden benchmark suite for all 36 active Prisk rules.

Every case materializes an isolated two-commit pair (base_sha -> head_sha) in a
temporary Git repository and runs the full ``analyze_branches`` pipeline to verify:
- Positive (Hit) + non-empty finding evidence slices
- Negative (NotFound) without false-positive findings
- Out-of-scope / missing-context backoff (Unanalyzed + expected reason code)
- Gatekeeper lift under low-score configurations
- Runtime rule_thresholds responsiveness (max_depth, min_length)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..domain.scoring import PRESET_BALANCED, V2_1_BASELINE_PACKS
from ..services.analysis_service import analyze_branches

BENCHMARK_SCHEMA_VERSION = "prisk.golden-benchmark.v1"

RULE_FAMILY_BY_ID: dict[str, str] = {
    # code_smell (12)
    "code.swallowed_exception": "code_smell",
    "code.bare_exception": "code_smell",
    "code.dynamic_execution": "code_smell",
    "code.hardcoded_secret": "code_smell",
    "code.unmanaged_open": "code_smell",
    "code.deep_control_flow": "code_smell",
    "code.global_mutable_state": "code_smell",
    "code.assert_in_production": "code_smell",
    "code.mutable_default_argument": "code_smell",
    "code.http_request_without_timeout": "code_smell",
    "code.tls_verification_disabled": "code_smell",
    "code.unsafe_subprocess_or_deserialization": "code_smell",
    "code.fastapi_blocking_call_in_async_route": "code_smell",
    # backend_contract (24)
    "api.drf_public_parameter_added": "backend_contract",
    "api.drf_public_parameter_removed": "backend_contract",
    "api.django_url_pattern_changed": "backend_contract",
    "api.drf_viewset_action_changed": "backend_contract",
    "api.drf_serializer_fields_all_exposed": "backend_contract",
    "api.drf_pagination_disabled": "backend_contract",
    "auth.drf_permission_decorator_removed": "backend_contract",
    "auth.drf_permission_policy_downgrade": "backend_contract",
    "auth.drf_authentication_bypassed": "backend_contract",
    "auth.drf_throttle_bypassed": "backend_contract",
    "auth.drf_serializer_readonly_relaxed": "backend_contract",
    "data.django_raw_sql_execution": "backend_contract",
    "config.django_sensitive_settings_changed": "backend_contract",
    "config.drf_global_settings_weakened": "backend_contract",
    "auth.django_csrf_exempt_added": "backend_contract",
    "auth.drf_queryset_scope_tighten_bypassed": "backend_contract",
    "data.django_signal_receiver_leak": "backend_contract",
    "auth.fastapi_auth_dependency_removed": "backend_contract",
    "auth.fastapi_router_dependencies_weakened": "backend_contract",
    "api.fastapi_response_model_removed": "backend_contract",
    "config.fastapi_cors_wildcard_credentials": "backend_contract",
    "auth.pydantic_sensitive_field_exposed": "backend_contract",
    "api.pydantic_validator_removed_or_weakened": "backend_contract",
    "config.pydantic_settings_weakened": "backend_contract",
    "data.sqlalchemy_raw_sql_execution": "backend_contract",
    # breaking_impact (19)
    "workflow.test_collaboration_gap": "breaking_impact",
    "data.django_destructive_migration": "breaking_impact",
    "data.django_non_null_constraint_tightened": "breaking_impact",
    "data.django_field_rename_without_db_column": "breaking_impact",
    "data.django_irreversible_migration": "breaking_impact",
    "data.django_unique_constraint_added": "breaking_impact",
    "data.django_cascade_delete_introduced": "breaking_impact",
    "api.fastapi_route_contract_changed": "breaking_impact",
    "api.fastapi_router_or_middleware_removed": "breaking_impact",
    "api.pydantic_required_field_added": "breaking_impact",
    "api.pydantic_field_removed_or_type_changed": "breaking_impact",
    "data.sqlalchemy_non_null_tightened": "breaking_impact",
    "data.sqlalchemy_cascade_delete_introduced": "breaking_impact",
    "data.sqlalchemy_unique_constraint_added": "breaking_impact",
    "data.sqlalchemy_column_removed_or_renamed": "breaking_impact",
    "data.alembic_destructive_migration": "breaking_impact",
    "data.alembic_irreversible_migration": "breaking_impact",
    "data.alembic_non_null_constraint_tightened": "breaking_impact",
    "data.alembic_raw_sql_or_unique_lock": "breaking_impact",
}

IMPLEMENTED_RESEARCH_RULE_IDS: tuple[str, ...] = tuple(RULE_FAMILY_BY_ID.keys())


@dataclass(frozen=True)
class GoldenCase:
    case_id: str
    rule_id: str
    kind: str  # positive | negative | unanalyzed | gatekeeper | threshold
    description: str
    base_files: dict[str, str]
    head_files: dict[str, str]
    expected_state: str  # Hit | NotFound | Unanalyzed
    expected_reasons: tuple[str, ...] = ()
    config_override: dict[str, Any] | None = None
    expected_gatekeeper_lift: bool | None = None
    expected_risk_level: str | None = None
    packs: tuple[str, ...] | None = None


def _low_score_config_for(rule_id: str) -> dict[str, Any]:
    """Low-score config where normal point score stays Low unless Gatekeeper lifts it."""
    return {
        "preset": PRESET_BALANCED,
        "enabled_rules": [rule_id, "code.swallowed_exception", "code.bare_exception"],
        "rule_weights": {
            rule_id: 1,
            "code.swallowed_exception": 5,
            "code.bare_exception": 5,
        },
        "thresholds": {"medium": 30, "high": 65},
    }


def build_golden_cases() -> list[GoldenCase]:
    """Return the complete closed-set golden benchmark covering all 36 active rules."""
    cases: list[GoldenCase] = [
        # ======================================================================
        # A. code_smell (9 rules x 3 = 27 cases)
        # ======================================================================
        # 1. code.swallowed_exception
        GoldenCase(
            case_id="code.swallowed_exception.positive",
            rule_id="code.swallowed_exception",
            kind="positive",
            description="新增 except ValueError: pass 应命中 Hit",
            base_files={"app/service.py": "def run():\n    return 1\n"},
            head_files={
                "app/service.py": (
                    "def run():\n"
                    "    try:\n"
                    "        return 1\n"
                    "    except ValueError:\n"
                    "        pass\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.swallowed_exception.negative",
            rule_id="code.swallowed_exception",
            kind="negative",
            description="except 分支记录日志并重新抛出应为 NotFound",
            base_files={"app/service.py": "def run():\n    return 1\n"},
            head_files={
                "app/service.py": (
                    "def run():\n"
                    "    try:\n"
                    "        return 1\n"
                    "    except ValueError:\n"
                    "        raise\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.swallowed_exception.unanalyzed",
            rule_id="code.swallowed_exception",
            kind="unanalyzed",
            description="head 源码语法错误时必须诚实退避为 Unanalyzed",
            base_files={"app/service.py": "def run():\n    return 1\n"},
            head_files={"app/service.py": "def run(:\n    pass\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 2. code.bare_exception
        GoldenCase(
            case_id="code.bare_exception.positive",
            rule_id="code.bare_exception",
            kind="positive",
            description="新增裸 except: 应命中 Hit",
            base_files={"app/service.py": "def run():\n    return 1\n"},
            head_files={
                "app/service.py": (
                    "def run():\n"
                    "    try:\n"
                    "        return 1\n"
                    "    except:\n"
                    "        raise\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.bare_exception.negative",
            rule_id="code.bare_exception",
            kind="negative",
            description="新增 except Exception: 按 PEP 8 契约应为 NotFound",
            base_files={"app/service.py": "def run():\n    return 1\n"},
            head_files={
                "app/service.py": (
                    "def run():\n"
                    "    try:\n"
                    "        return 1\n"
                    "    except Exception:\n"
                    "        raise\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.bare_exception.unanalyzed",
            rule_id="code.bare_exception",
            kind="unanalyzed",
            description="head 源码语法错误时应退避为 Unanalyzed",
            base_files={"app/service.py": "def run():\n    return 1\n"},
            head_files={"app/service.py": "try:\n    run(\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 3. code.dynamic_execution
        GoldenCase(
            case_id="code.dynamic_execution.positive",
            rule_id="code.dynamic_execution",
            kind="positive",
            description="新增直接名称 eval() 调用应命中 Hit",
            base_files={"app/calc.py": "def compute(expr):\n    return expr\n"},
            head_files={"app/calc.py": "def compute(expr):\n    return eval(expr)\n"},
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.dynamic_execution.negative",
            rule_id="code.dynamic_execution",
            kind="negative",
            description="compile() 调用不在 Hit 闭集内应为 NotFound",
            base_files={"app/calc.py": "def compute(expr):\n    return expr\n"},
            head_files={"app/calc.py": "def compute(expr):\n    return compile(expr, '<expr>', 'eval')\n"},
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.dynamic_execution.unanalyzed",
            rule_id="code.dynamic_execution",
            kind="unanalyzed",
            description="head 源码解析失败应退避为 Unanalyzed",
            base_files={"app/calc.py": "def compute(expr):\n    return expr\n"},
            head_files={"app/calc.py": "def compute(expr:\n    return eval(expr)\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 4. code.hardcoded_secret
        GoldenCase(
            case_id="code.hardcoded_secret.positive",
            rule_id="code.hardcoded_secret",
            kind="positive",
            description="凭据名绑定长度>=8的非占位符字面量应命中 Hit",
            base_files={"app/client.py": "TIMEOUT = 10\n"},
            head_files={"app/client.py": 'TIMEOUT = 10\napi_key = "sk_live_99887766"\n'},
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.hardcoded_secret.negative",
            rule_id="code.hardcoded_secret",
            kind="negative",
            description="占位符字面量与环境变量读取应为 NotFound",
            base_files={"app/client.py": "import os\nTIMEOUT = 10\n"},
            head_files={
                "app/client.py": (
                    "import os\n"
                    "TIMEOUT = 10\n"
                    'api_key = "changeme"\n'
                    'secret_key = os.environ.get("SECRET_KEY")\n'
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.hardcoded_secret.unanalyzed",
            rule_id="code.hardcoded_secret",
            kind="unanalyzed",
            description="head 源码解析失败应退避为 Unanalyzed",
            base_files={"app/client.py": "TIMEOUT = 10\n"},
            head_files={"app/client.py": 'api_key = "unterminated\n'},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        GoldenCase(
            case_id="code.hardcoded_secret.test_file_skipped",
            rule_id="code.hardcoded_secret",
            kind="negative",
            description="测试文件中的凭据夹具字面量不应触发 Hit",
            base_files={"tests/test_client.py": "TIMEOUT = 10\n"},
            head_files={"tests/test_client.py": 'TIMEOUT = 10\nsecret_key = "secret+/access"\n'},
            expected_state="NotFound",
        ),
        # 5. code.unmanaged_open
        GoldenCase(
            case_id="code.unmanaged_open.positive",
            rule_id="code.unmanaged_open",
            kind="positive",
            description="未用 with 管理的 Path(...).open() 应命中 Hit",
            base_files={"app/io_util.py": "from pathlib import Path\n"},
            head_files={
                "app/io_util.py": (
                    "from pathlib import Path\n\n"
                    "def read_cfg():\n"
                    '    fh = Path("config.ini").open("r")\n'
                    "    return fh.read()\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.unmanaged_open.negative",
            rule_id="code.unmanaged_open",
            kind="negative",
            description="作为 with 上下文表达式的 open() 应为 NotFound",
            base_files={"app/io_util.py": "def read_cfg():\n    return ''\n"},
            head_files={
                "app/io_util.py": (
                    "def read_cfg():\n"
                    '    with open("config.ini", "r") as fh:\n'
                    "        return fh.read()\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.unmanaged_open.unanalyzed",
            rule_id="code.unmanaged_open",
            kind="unanalyzed",
            description="名字接收者 path.open() 无法确认类型时应退避为 Unanalyzed",
            base_files={"app/io_util.py": "def read_cfg(target):\n    return ''\n"},
            head_files={
                "app/io_util.py": (
                    "def read_cfg(target):\n"
                    '    fh = target.open("r")\n'
                    "    return fh.read()\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 6. code.deep_control_flow
        GoldenCase(
            case_id="code.deep_control_flow.positive",
            rule_id="code.deep_control_flow",
            kind="positive",
            description="函数内 5 层嵌套超过默认阈值 4 应命中 Hit",
            base_files={"app/logic.py": "def check(a, b, c, d, e):\n    return False\n"},
            head_files={
                "app/logic.py": (
                    "def check(a, b, c, d, e):\n"
                    "    if a:\n"
                    "        if b:\n"
                    "            if c:\n"
                    "                if d:\n"
                    "                    if e:\n"
                    "                        return True\n"
                    "    return False\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.deep_control_flow.negative",
            rule_id="code.deep_control_flow",
            kind="negative",
            description="函数内 4 层嵌套未超过默认阈值 4 应为 NotFound",
            base_files={"app/logic.py": "def check(a, b, c, d):\n    return False\n"},
            head_files={
                "app/logic.py": (
                    "def check(a, b, c, d):\n"
                    "    if a:\n"
                    "        if b:\n"
                    "            if c:\n"
                    "                if d:\n"
                    "                    return True\n"
                    "    return False\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.deep_control_flow.unanalyzed",
            rule_id="code.deep_control_flow",
            kind="unanalyzed",
            description="head 源码语法错误时应退避为 Unanalyzed",
            base_files={"app/logic.py": "def check(a):\n    return a\n"},
            head_files={"app/logic.py": "def check(a):\n    if a\n        return True\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 7. code.global_mutable_state
        GoldenCase(
            case_id="code.global_mutable_state.positive",
            rule_id="code.global_mutable_state",
            kind="positive",
            description="模块级新增可变字典绑定应命中 Hit",
            base_files={"app/state.py": "TIMEOUT = 30\n"},
            head_files={"app/state.py": "TIMEOUT = 30\nRUNTIME_CACHE = {}\n"},
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.global_mutable_state.negative",
            rule_id="code.global_mutable_state",
            kind="negative",
            description="模块级不可变元组与函数内局部列表应为 NotFound",
            base_files={"app/state.py": "TIMEOUT = 30\n"},
            head_files={
                "app/state.py": (
                    "TIMEOUT = 30\n"
                    "ALLOWED_MODES = ('a', 'b')\n\n"
                    "def build():\n"
                    "    items = []\n"
                    "    return items\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.global_mutable_state.unanalyzed",
            rule_id="code.global_mutable_state",
            kind="unanalyzed",
            description="head 源码解析失败应退避为 Unanalyzed",
            base_files={"app/state.py": "TIMEOUT = 30\n"},
            head_files={"app/state.py": "CACHE = {\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 8. code.assert_in_production
        GoldenCase(
            case_id="code.assert_in_production.positive",
            rule_id="code.assert_in_production",
            kind="positive",
            description="生产路径 app/views.py 新增 assert 语句应命中 Hit",
            base_files={"app/views.py": "def handle(user):\n    return user\n"},
            head_files={
                "app/views.py": (
                    "def handle(user):\n"
                    "    assert user.is_authenticated\n"
                    "    return user\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.assert_in_production.negative",
            rule_id="code.assert_in_production",
            kind="negative",
            description="测试路径 app/tests/test_views.py 中的 assert 应为 NotFound",
            base_files={"app/tests/test_views.py": "def test_ok():\n    pass\n"},
            head_files={
                "app/tests/test_views.py": (
                    "def test_ok():\n"
                    "    assert 1 == 1\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.assert_in_production.unanalyzed",
            rule_id="code.assert_in_production",
            kind="unanalyzed",
            description="生产文件语法错误导致 AST 缺失时应退避为 Unanalyzed",
            base_files={"app/views.py": "def handle(user):\n    return user\n"},
            head_files={"app/views.py": "def handle(user:\n    assert user\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 9. code.mutable_default_argument
        GoldenCase(
            case_id="code.mutable_default_argument.positive",
            rule_id="code.mutable_default_argument",
            kind="positive",
            description="函数新增可变列表默认参数应命中 Hit",
            base_files={"app/helper.py": "def collect(item):\n    return [item]\n"},
            head_files={
                "app/helper.py": (
                    "def collect(item, bucket=[]):\n"
                    "    bucket.append(item)\n"
                    "    return bucket\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.mutable_default_argument.negative",
            rule_id="code.mutable_default_argument",
            kind="negative",
            description="使用 None 默认参数与函数体内初始化应为 NotFound",
            base_files={"app/helper.py": "def collect(item):\n    return [item]\n"},
            head_files={
                "app/helper.py": (
                    "def collect(item, bucket=None):\n"
                    "    bucket = [] if bucket is None else bucket\n"
                    "    bucket.append(item)\n"
                    "    return bucket\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.mutable_default_argument.unanalyzed",
            rule_id="code.mutable_default_argument",
            kind="unanalyzed",
            description="head 源码语法错误应退避为 Unanalyzed",
            base_files={"app/helper.py": "def collect(item):\n    return [item]\n"},
            head_files={"app/helper.py": "def collect(item, bucket=[):\n    return bucket\n"},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),

        # ======================================================================
        # B. backend_contract (11 rules x 3 = 33 cases)
        # ======================================================================
        # 10. api.drf_public_parameter_added
        GoldenCase(
            case_id="api.drf_public_parameter_added.positive",
            rule_id="api.drf_public_parameter_added",
            kind="positive",
            description="ModelSerializer 新增显式 required=True 且无 default 字段应命中 Hit",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    name = serializers.CharField()\n"
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    name = serializers.CharField()\n"
                    "    code = serializers.CharField(required=True)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.drf_public_parameter_added.negative",
            rule_id="api.drf_public_parameter_added",
            kind="negative",
            description="ModelSerializer 新增可选字段 required=False 应为 NotFound",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    name = serializers.CharField()\n"
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    name = serializers.CharField()\n"
                    '    note = serializers.CharField(required=False, default="")\n'
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.drf_public_parameter_added.unanalyzed",
            rule_id="api.drf_public_parameter_added",
            kind="unanalyzed",
            description="未在基类映射表中的自定义 Serializer 基类应退避为 Unanalyzed",
            base_files={
                "app/serializers.py": (
                    "class ItemSerializer(RackBaseSerializer):\n"
                    "    name = serializers.CharField()\n"
                )
            },
            head_files={
                "app/serializers.py": (
                    "class ItemSerializer(RackBaseSerializer):\n"
                    "    name = serializers.CharField()\n"
                    "    code = serializers.CharField(required=True)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 11. api.drf_public_parameter_removed
        GoldenCase(
            case_id="api.drf_public_parameter_removed.positive",
            rule_id="api.drf_public_parameter_removed",
            kind="positive",
            description="ModelSerializer 的 Meta.fields 删除已有字段应命中 Hit",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    '        fields = ("id", "name", "legacy_code")\n'
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    '        fields = ("id", "name")\n'
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.drf_public_parameter_removed.negative",
            rule_id="api.drf_public_parameter_removed",
            kind="negative",
            description="ModelSerializer 仅新增字段而不移除既有字段应为 NotFound",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    '        fields = ("id", "name")\n'
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    '        fields = ("id", "name", "extra")\n'
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.drf_public_parameter_removed.unanalyzed",
            rule_id="api.drf_public_parameter_removed",
            kind="unanalyzed",
            description="Meta.fields 使用动态变量无法静态展开时应退避为 Unanalyzed",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    '        fields = ("id", "name")\n'
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class ItemSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = BASE_FIELDS\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 12. api.django_url_pattern_changed
        GoldenCase(
            case_id="api.django_url_pattern_changed.positive",
            rule_id="api.django_url_pattern_changed",
            kind="positive",
            description="Django urlpatterns 修改 path 路由字符串应命中 Hit",
            base_files={
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('items/', views.ItemView.as_view(), name='item-list'),\n"
                    "]\n"
                )
            },
            head_files={
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('v2/items/', views.ItemView.as_view(), name='item-list'),\n"
                    "]\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.django_url_pattern_changed.negative",
            rule_id="api.django_url_pattern_changed",
            kind="negative",
            description="path 路由 route/view/name 语义未变仅改引号风格应为 NotFound",
            base_files={
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('items/', views.ItemView.as_view(), name='item-list'),\n"
                    "]\n"
                )
            },
            head_files={
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    '    path("items/", views.ItemView.as_view(), name="item-list"),\n'
                    "]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.django_url_pattern_changed.unanalyzed",
            rule_id="api.django_url_pattern_changed",
            kind="unanalyzed",
            description="涉及 include() 跨文件路由分发时应退避为 Unanalyzed",
            base_files={
                "app/urls.py": (
                    "from django.urls import include, path\n\n"
                    "urlpatterns = []\n"
                )
            },
            head_files={
                "app/urls.py": (
                    "from django.urls import include, path\n\n"
                    "urlpatterns = [\n"
                    "    path('sub/', include('sub.urls')),\n"
                    "]\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 13. api.drf_viewset_action_changed
        GoldenCase(
            case_id="api.drf_viewset_action_changed.positive",
            rule_id="api.drf_viewset_action_changed",
            kind="positive",
            description="ModelViewSet 新增 @action 动作方法应命中 Hit",
            base_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.decorators import action\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def list(self, request):\n"
                    "        return []\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.decorators import action\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def list(self, request):\n"
                    "        return []\n\n"
                    "    @action(detail=True, methods=['post'])\n"
                    "    def archive(self, request, pk=None):\n"
                    "        return {'ok': True}\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.drf_viewset_action_changed.negative",
            rule_id="api.drf_viewset_action_changed",
            kind="negative",
            description="ModelViewSet 标准动作 list 仅改函数体、动作集合不变应为 NotFound",
            base_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def list(self, request):\n"
                    "        return [1]\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def list(self, request):\n"
                    "        return [1, 2]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.drf_viewset_action_changed.unanalyzed",
            rule_id="api.drf_viewset_action_changed",
            kind="unanalyzed",
            description="未映射自定义 ViewSet 基类新增 @action 应退避为 Unanalyzed",
            base_files={
                "app/views.py": (
                    "from rest_framework.decorators import action\n\n"
                    "class ItemViewSet(CustomProjectViewSet):\n"
                    "    def list(self, request):\n"
                    "        return []\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework.decorators import action\n\n"
                    "class ItemViewSet(CustomProjectViewSet):\n"
                    "    def list(self, request):\n"
                    "        return []\n\n"
                    "    @action(detail=True, methods=['post'])\n"
                    "    def archive(self, request, pk=None):\n"
                    "        return {'ok': True}\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 14. auth.drf_permission_decorator_removed
        GoldenCase(
            case_id="auth.drf_permission_decorator_removed.positive",
            rule_id="auth.drf_permission_decorator_removed",
            kind="positive",
            description="全量可见文件移除视图函数上的 @permission_classes 装饰器应命中 Hit",
            base_files={
                "app/views.py": (
                    "@permission_classes([IsAuthenticated])\n"
                    "def item_detail(request):\n"
                    "    return {'v': 1}\n"
                )
            },
            head_files={
                "app/views.py": (
                    "def item_detail(request, pk=None):\n"
                    "    return {'v': 2, 'pk': pk}\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.drf_permission_decorator_removed.negative",
            rule_id="auth.drf_permission_decorator_removed",
            kind="negative",
            description="保留 @permission_classes 装饰器仅改非权限装饰器 @api_view 应为 NotFound",
            base_files={
                "app/views.py": (
                    "@api_view(['GET'])\n"
                    "@permission_classes([IsAuthenticated])\n"
                    "def item_detail(request):\n"
                    "    return {'ok': True}\n"
                )
            },
            head_files={
                "app/views.py": (
                    "@api_view(['GET', 'POST'])\n"
                    "@permission_classes([IsAuthenticated])\n"
                    "def item_detail(request):\n"
                    "    return {'ok': True}\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.drf_permission_decorator_removed.unanalyzed",
            rule_id="auth.drf_permission_decorator_removed",
            kind="unanalyzed",
            description="移除装饰器但同文件 head 存在 permission_classes 赋值按契约应退避为 Unanalyzed",
            base_files={
                "app/views.py": (
                    "@permission_classes([IsAuthenticated])\n"
                    "def item_detail(request):\n"
                    "    return {'ok': True}\n"
                )
            },
            head_files={
                "app/views.py": (
                    "class OtherView:\n"
                    "    permission_classes = [IsAuthenticated]\n\n"
                    "def item_detail(request):\n"
                    "    return {'ok': True}\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 15. auth.drf_permission_policy_downgrade (Gatekeeper)
        GoldenCase(
            case_id="auth.drf_permission_policy_downgrade.positive",
            rule_id="auth.drf_permission_policy_downgrade",
            kind="positive",
            description="permission_classes 由 [IsAuthenticated] 改为 [AllowAny] 应命中 Hit",
            base_files={
                "app/views.py": (
                    "from rest_framework.permissions import AllowAny, IsAuthenticated\n\n"
                    "class ItemView:\n"
                    "    permission_classes = [IsAuthenticated]\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework.permissions import AllowAny, IsAuthenticated\n\n"
                    "class ItemView:\n"
                    "    permission_classes = [AllowAny]\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.drf_permission_policy_downgrade.negative",
            rule_id="auth.drf_permission_policy_downgrade",
            kind="negative",
            description="permission_classes 在非 AllowAny 具名权限类间切换应为 NotFound",
            base_files={
                "app/views.py": (
                    "from rest_framework.permissions import IsAdminUser, IsAuthenticated\n\n"
                    "class ItemView:\n"
                    "    permission_classes = [IsAuthenticated]\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework.permissions import IsAdminUser, IsAuthenticated\n\n"
                    "class ItemView:\n"
                    "    permission_classes = [IsAdminUser]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.drf_permission_policy_downgrade.unanalyzed",
            rule_id="auth.drf_permission_policy_downgrade",
            kind="unanalyzed",
            description="permission_classes 使用按位布尔组合表达式应退避为 Unanalyzed",
            base_files={
                "app/views.py": (
                    "class ItemView:\n"
                    "    permission_classes = [IsAuthenticated]\n"
                )
            },
            head_files={
                "app/views.py": (
                    "class ItemView:\n"
                    "    permission_classes = [IsAuthenticated | ReadOnly]\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 16. data.django_raw_sql_execution
        GoldenCase(
            case_id="data.django_raw_sql_execution.positive",
            rule_id="data.django_raw_sql_execution",
            kind="positive",
            description="新增 Model.objects.raw(...) 原生 SQL 调用应命中 Hit",
            base_files={"app/repo.py": "def load_items(Item):\n    return Item.objects.all()\n"},
            head_files={
                "app/repo.py": (
                    "def load_items(Item):\n"
                    '    return Item.objects.raw("SELECT * FROM app_item")\n'
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_raw_sql_execution.negative",
            rule_id="data.django_raw_sql_execution",
            kind="negative",
            description="标准 ORM filter 查询应为 NotFound",
            base_files={"app/repo.py": "def load_items(Item):\n    return Item.objects.all()\n"},
            head_files={
                "app/repo.py": (
                    "def load_items(Item):\n"
                    "    return Item.objects.filter(active=True)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_raw_sql_execution.unanalyzed",
            rule_id="data.django_raw_sql_execution",
            kind="unanalyzed",
            description="head 源码语法错误时应退避为 Unanalyzed",
            base_files={"app/repo.py": "def load_items(Item):\n    return Item.objects.all()\n"},
            head_files={"app/repo.py": 'def load_items(Item):\n    return Item.objects.raw("SELECT\n'},
            expected_state="Unanalyzed",
            expected_reasons=("syntax_error",),
        ),
        # 17. config.django_sensitive_settings_changed
        GoldenCase(
            case_id="config.django_sensitive_settings_changed.positive",
            rule_id="config.django_sensitive_settings_changed",
            kind="positive",
            description="settings.py 将 DEBUG = False 放宽为 DEBUG = True 应命中 Hit",
            base_files={"app/settings.py": "DEBUG = False\n"},
            head_files={"app/settings.py": "DEBUG = True\n"},
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="config.django_sensitive_settings_changed.negative",
            rule_id="config.django_sensitive_settings_changed",
            kind="negative",
            description="settings.py 将 DEBUG = True 收紧为 DEBUG = False 应为 NotFound",
            base_files={"app/settings.py": "DEBUG = True\n"},
            head_files={"app/settings.py": "DEBUG = False\n"},
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="config.django_sensitive_settings_changed.unanalyzed",
            rule_id="config.django_sensitive_settings_changed",
            kind="unanalyzed",
            description="settings.py 将 DEBUG 赋值为动态变量无法判断方向应退避为 Unanalyzed",
            base_files={"app/settings.py": "DEBUG = flag_a\n"},
            head_files={"app/settings.py": "DEBUG = flag_b\n"},
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 18. auth.django_csrf_exempt_added
        GoldenCase(
            case_id="auth.django_csrf_exempt_added.positive",
            rule_id="auth.django_csrf_exempt_added",
            kind="positive",
            description="视图函数新增 @csrf_exempt 装饰器应命中 Hit",
            base_files={"app/views.py": "def webhook(request):\n    return 'ok'\n"},
            head_files={
                "app/views.py": (
                    "from django.views.decorators.csrf import csrf_exempt\n\n"
                    "@csrf_exempt\n"
                    "def webhook(request):\n"
                    "    return 'ok'\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.django_csrf_exempt_added.negative",
            rule_id="auth.django_csrf_exempt_added",
            kind="negative",
            description="视图函数新增非 csrf_exempt 调用装饰器 @api_view(['POST']) 应为 NotFound",
            base_files={"app/views.py": "def webhook(request):\n    return 'ok'\n"},
            head_files={
                "app/views.py": (
                    "from rest_framework.decorators import api_view\n\n"
                    "@api_view(['POST'])\n"
                    "def webhook(request):\n"
                    "    return 'ok'\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.django_csrf_exempt_added.unanalyzed",
            rule_id="auth.django_csrf_exempt_added",
            kind="unanalyzed",
            description="视图函数新增无法解析别名的裸装饰器 @custom_exempt 应退避为 Unanalyzed",
            base_files={"app/views.py": "def webhook(request):\n    return 'ok'\n"},
            head_files={
                "app/views.py": (
                    "@custom_exempt\n"
                    "def webhook(request):\n"
                    "    return 'ok'\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 19. auth.drf_queryset_scope_tighten_bypassed
        GoldenCase(
            case_id="auth.drf_queryset_scope_tighten_bypassed.positive",
            rule_id="auth.drf_queryset_scope_tighten_bypassed",
            kind="positive",
            description="ModelViewSet 的 get_queryset 从过滤查询退化为 objects.all() 应命中 Hit",
            base_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def get_queryset(self):\n"
                    "        return Item.objects.filter(owner=self.request.user)\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def get_queryset(self):\n"
                    "        return Item.objects.all()\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.drf_queryset_scope_tighten_bypassed.negative",
            rule_id="auth.drf_queryset_scope_tighten_bypassed",
            kind="negative",
            description="ModelViewSet 的 get_queryset 保持按用户过滤应为 NotFound",
            base_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def get_queryset(self):\n"
                    "        return Item.objects.filter(owner=self.request.user)\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    def get_queryset(self):\n"
                    "        return Item.objects.filter(owner=self.request.user, active=True)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.drf_queryset_scope_tighten_bypassed.unanalyzed",
            rule_id="auth.drf_queryset_scope_tighten_bypassed",
            kind="unanalyzed",
            description="未映射自定义基类的 ViewSet 修改 get_queryset 应退避为 Unanalyzed",
            base_files={
                "app/views.py": (
                    "class ItemViewSet(UnknownCustomViewSet):\n"
                    "    def get_queryset(self):\n"
                    "        return Item.objects.filter(owner=self.request.user)\n"
                )
            },
            head_files={
                "app/views.py": (
                    "class ItemViewSet(UnknownCustomViewSet):\n"
                    "    def get_queryset(self):\n"
                    "        return Item.objects.all()\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 20. data.django_signal_receiver_leak
        GoldenCase(
            case_id="data.django_signal_receiver_leak.positive",
            rule_id="data.django_signal_receiver_leak",
            kind="positive",
            description="新增 @receiver(post_save) 且缺少 dispatch_uid 应命中 Hit",
            base_files={"app/signals.py": "from django.dispatch import receiver\n"},
            head_files={
                "app/signals.py": (
                    "from django.db.models.signals import post_save\n"
                    "from django.dispatch import receiver\n\n"
                    "@receiver(post_save, sender=Item)\n"
                    "def on_item_saved(sender, **kwargs):\n"
                    "    return None\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_signal_receiver_leak.negative",
            rule_id="data.django_signal_receiver_leak",
            kind="negative",
            description="新增 @receiver(post_save) 且显式提供 dispatch_uid 应为 NotFound",
            base_files={"app/signals.py": "from django.dispatch import receiver\n"},
            head_files={
                "app/signals.py": (
                    "from django.db.models.signals import post_save\n"
                    "from django.dispatch import receiver\n\n"
                    '@receiver(post_save, sender=Item, dispatch_uid="item_saved_once")\n'
                    "def on_item_saved(sender, **kwargs):\n"
                    "    return None\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_signal_receiver_leak.unanalyzed",
            rule_id="data.django_signal_receiver_leak",
            kind="unanalyzed",
            description="未知自定义信号名注册 @receiver 应退避为 Unanalyzed",
            base_files={"app/signals.py": "from django.dispatch import receiver\n"},
            head_files={
                "app/signals.py": (
                    "from django.dispatch import receiver\n\n"
                    "@receiver(custom_external_signal)\n"
                    "def on_custom(sender, **kwargs):\n"
                    "    return None\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),

        # ======================================================================
        # C. breaking_impact (4 rules x 3 = 12 cases)
        # ======================================================================
        # 21. workflow.test_collaboration_gap
        GoldenCase(
            case_id="workflow.test_collaboration_gap.positive",
            rule_id="workflow.test_collaboration_gap",
            kind="positive",
            description="仅修改生产代码且无任何测试文件变动应命中 Hit",
            base_files={"app/core.py": "def price(x):\n    return x\n"},
            head_files={"app/core.py": "def price(x):\n    return x * 2\n"},
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="workflow.test_collaboration_gap.negative",
            rule_id="workflow.test_collaboration_gap",
            kind="negative",
            description="生产代码与测试文件同步变更应为 NotFound",
            base_files={
                "app/core.py": "def price(x):\n    return x\n",
                "app/tests/test_core.py": "def test_price():\n    assert True\n",
            },
            head_files={
                "app/core.py": "def price(x):\n    return x * 2\n",
                "app/tests/test_core.py": "def test_price():\n    assert 2 == 2\n",
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="workflow.test_collaboration_gap.unanalyzed",
            rule_id="workflow.test_collaboration_gap",
            kind="unanalyzed",
            description="仅修改无法归类的自定义无后缀路径应退避为 Unanalyzed",
            base_files={"scripts/deploy": "echo v1\n"},
            head_files={"scripts/deploy": "echo v2\n"},
            expected_state="Unanalyzed",
            expected_reasons=("path_classification_unavailable",),
        ),
        # 22. data.django_destructive_migration (Gatekeeper)
        GoldenCase(
            case_id="data.django_destructive_migration.positive",
            rule_id="data.django_destructive_migration",
            kind="positive",
            description="migrations 目录新增 DeleteModel 破坏性操作应命中 Hit",
            base_files={"app/migrations/__init__.py": ""},
            head_files={
                "app/migrations/__init__.py": "",
                "app/migrations/0002_drop_legacy.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    '        migrations.DeleteModel(name="LegacyItem"),\n'
                    "    ]\n"
                ),
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_destructive_migration.negative",
            rule_id="data.django_destructive_migration",
            kind="negative",
            description="migrations 目录仅执行安全 AddField 操作应为 NotFound",
            base_files={"app/migrations/__init__.py": ""},
            head_files={
                "app/migrations/__init__.py": "",
                "app/migrations/0002_add_tag.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.AddField(\n"
                    '            model_name="item",\n'
                    '            name="tag",\n'
                    '            field=models.CharField(default="", max_length=20),\n'
                    "        ),\n"
                    "    ]\n"
                ),
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_destructive_migration.unanalyzed",
            rule_id="data.django_destructive_migration",
            kind="unanalyzed",
            description="migrations 目录中 RunSQL 不做 SQL 文本分类应退避为 Unanalyzed",
            base_files={"app/migrations/__init__.py": ""},
            head_files={
                "app/migrations/__init__.py": "",
                "app/migrations/0002_run_sql.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    '        migrations.RunSQL("DROP TABLE legacy_item;"),\n'
                    "    ]\n"
                ),
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 23. data.django_non_null_constraint_tightened
        GoldenCase(
            case_id="data.django_non_null_constraint_tightened.positive",
            rule_id="data.django_non_null_constraint_tightened",
            kind="positive",
            description="模型字段由 null=True 收紧为 null=False 且无 default= 应命中 Hit",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    tag = models.CharField(max_length=50, null=True)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    tag = models.CharField(max_length=50, null=False)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_non_null_constraint_tightened.negative",
            rule_id="data.django_non_null_constraint_tightened",
            kind="negative",
            description="模型字段收紧为 null=False 但提供了 default= 应为 NotFound",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    tag = models.CharField(max_length=50, null=True)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    '    tag = models.CharField(max_length=50, null=False, default="")\n'
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_non_null_constraint_tightened.many_to_many_not_found",
            rule_id="data.django_non_null_constraint_tightened",
            kind="negative",
            description="迁移 AddField 使用 ManyToManyField 不产生非空列约束应为 NotFound",
            base_files={"app/migrations/0002_tags.py": "from django.db import migrations\n"},
            head_files={
                "app/migrations/0002_tags.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.AddField(\n"
                    "            model_name='asset',\n"
                    "            name='tags',\n"
                    "            field=models.ManyToManyField(blank=True, to='app.Tag'),\n"
                    "        ),\n"
                    "    ]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_non_null_constraint_tightened.squashed_migration_not_found",
            rule_id="data.django_non_null_constraint_tightened",
            kind="negative",
            description="squashed 合并迁移中的 AddField 不应触发非空收紧 Hit",
            base_files={"app/migrations/0002_squashed_0010.py": "from django.db import migrations\n"},
            head_files={
                "app/migrations/0002_squashed_0010.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    replaces = [('app', '0001_initial')]\n"
                    "    operations = [\n"
                    "        migrations.AddField(\n"
                    "            model_name='asset',\n"
                    "            name='owner',\n"
                    "            field=models.ForeignKey(on_delete=models.CASCADE, to='app.User'),\n"
                    "        ),\n"
                    "    ]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_non_null_constraint_tightened.unanalyzed",
            rule_id="data.django_non_null_constraint_tightened",
            kind="unanalyzed",
            description="模型字段 null 参数改为动态变量无法判定布尔方向应退避为 Unanalyzed",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    tag = models.CharField(max_length=50, null=True)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    tag = models.CharField(max_length=50, null=ALLOW_NULL)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 24. data.django_field_rename_without_db_column
        GoldenCase(
            case_id="data.django_field_rename_without_db_column.positive",
            rule_id="data.django_field_rename_without_db_column",
            kind="positive",
            description="Django Model 字段重命名且未提供 db_column= 应命中 Hit",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    old_code = models.CharField(max_length=20)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    new_code = models.CharField(max_length=20)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_field_rename_without_db_column.negative",
            rule_id="data.django_field_rename_without_db_column",
            kind="negative",
            description="Django Model 字段重命名并保留 db_column='old_code' 应为 NotFound",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    "    old_code = models.CharField(max_length=20)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(models.Model):\n"
                    '    new_code = models.CharField(max_length=20, db_column="old_code")\n'
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_field_rename_without_db_column.unanalyzed",
            rule_id="data.django_field_rename_without_db_column",
            kind="unanalyzed",
            description="未映射自定义模型基类重命名字段应退避为 Unanalyzed",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(CustomProjectBaseModel):\n"
                    "    old_code = models.CharField(max_length=20)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Asset(CustomProjectBaseModel):\n"
                    "    new_code = models.CharField(max_length=20)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),

        # ======================================================================
        # D. Gatekeeper lift cases (2 cases)
        # ======================================================================
        GoldenCase(
            case_id="gatekeeper.django_destructive_migration",
            rule_id="data.django_destructive_migration",
            kind="gatekeeper",
            description="低分配置下命中 DeleteModel 应触发 gatekeeper_lift 并将风险等级抬升为 high",
            base_files={"app/migrations/__init__.py": ""},
            head_files={
                "app/migrations/__init__.py": "",
                "app/migrations/0003_drop.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    '        migrations.RemoveField(model_name="asset", name="legacy"),\n'
                    "    ]\n"
                ),
            },
            expected_state="Hit",
            config_override=_low_score_config_for("data.django_destructive_migration"),
            expected_gatekeeper_lift=True,
            expected_risk_level="high",
        ),
        GoldenCase(
            case_id="gatekeeper.drf_permission_policy_downgrade",
            rule_id="auth.drf_permission_policy_downgrade",
            kind="gatekeeper",
            description="低分配置下命中 AllowAny 降级应触发 gatekeeper_lift 并将风险等级抬升为 high",
            base_files={
                "app/views.py": (
                    "class ItemView:\n"
                    "    permission_classes = [IsAuthenticated]\n"
                )
            },
            head_files={
                "app/views.py": (
                    "class ItemView:\n"
                    "    permission_classes = []\n"
                )
            },
            expected_state="Hit",
            config_override=_low_score_config_for("auth.drf_permission_policy_downgrade"),
            expected_gatekeeper_lift=True,
            expected_risk_level="high",
        ),

        # ======================================================================
        # E. Runtime rule_thresholds responsiveness (2 cases)
        # ======================================================================
        GoldenCase(
            case_id="threshold.deep_control_flow_relaxed",
            rule_id="code.deep_control_flow",
            kind="threshold",
            description="将 rule_thresholds.max_depth 调至 6 后，5 层嵌套由 Hit 转为 NotFound",
            base_files={"app/logic.py": "def check(a, b, c, d, e):\n    return False\n"},
            head_files={
                "app/logic.py": (
                    "def check(a, b, c, d, e):\n"
                    "    if a:\n"
                    "        if b:\n"
                    "            if c:\n"
                    "                if d:\n"
                    "                    if e:\n"
                    "                        return True\n"
                    "    return False\n"
                )
            },
            expected_state="NotFound",
            config_override={
                "preset": PRESET_BALANCED,
                "rule_thresholds": {"code.deep_control_flow": {"max_depth": 6}},
            },
        ),
        GoldenCase(
            case_id="threshold.hardcoded_secret_min_length",
            rule_id="code.hardcoded_secret",
            kind="threshold",
            description="将 rule_thresholds.min_length 调至 16 后，10 字符字面量由 Hit 转为 NotFound",
            base_files={"app/client.py": "TIMEOUT = 10\n"},
            head_files={"app/client.py": 'TIMEOUT = 10\napi_key = "short_1234"\n'},
            expected_state="NotFound",
            config_override={
                "preset": PRESET_BALANCED,
                "rule_thresholds": {"code.hardcoded_secret": {"min_length": 16}},
            },
        ),

        # ======================================================================
        # F. Task 044 Expansion Rules (12 rules x 3 + Gatekeeper & Noise Governance)
        # ======================================================================
        # 25. api.drf_serializer_fields_all_exposed
        GoldenCase(
            case_id="api.drf_serializer_fields_all_exposed.positive",
            rule_id="api.drf_serializer_fields_all_exposed",
            kind="positive",
            description="ModelSerializer Meta.fields 使用 '__all__' 应命中 Hit",
            base_files={"app/serializers.py": "from rest_framework import serializers\n"},
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class UserSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = '__all__'\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.drf_serializer_fields_all_exposed.negative",
            rule_id="api.drf_serializer_fields_all_exposed",
            kind="negative",
            description="ModelSerializer Meta.fields 使用显式白名单应为 NotFound",
            base_files={"app/serializers.py": "from rest_framework import serializers\n"},
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class UserSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'username')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.drf_serializer_fields_all_exposed.unanalyzed",
            rule_id="api.drf_serializer_fields_all_exposed",
            kind="unanalyzed",
            description="未解析自定义 Serializer 基类使用 fields='__all__' 应退避为 Unanalyzed",
            base_files={"app/serializers.py": "from ext_pkg import CustomModelSerializer\n"},
            head_files={
                "app/serializers.py": (
                    "from ext_pkg import CustomModelSerializer\n\n"
                    "class UserSerializer(CustomModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = '__all__'\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 26. api.drf_pagination_disabled
        GoldenCase(
            case_id="api.drf_pagination_disabled.positive",
            rule_id="api.drf_pagination_disabled",
            kind="positive",
            description="ModelViewSet 显式设置 pagination_class = None 应命中 Hit",
            base_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class OrderViewSet(viewsets.ModelViewSet):\n"
                    "    pass\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class OrderViewSet(viewsets.ModelViewSet):\n"
                    "    pagination_class = None\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.drf_pagination_disabled.negative",
            rule_id="api.drf_pagination_disabled",
            kind="negative",
            description="ModelViewSet 指定具体分页类应为 NotFound",
            base_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.pagination import PageNumberPagination\n\n"
                    "class OrderViewSet(viewsets.ModelViewSet):\n"
                    "    pagination_class = None\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.pagination import PageNumberPagination\n\n"
                    "class OrderViewSet(viewsets.ModelViewSet):\n"
                    "    pagination_class = PageNumberPagination\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.drf_pagination_disabled.unanalyzed",
            rule_id="api.drf_pagination_disabled",
            kind="unanalyzed",
            description="未解析外部基类设置 pagination_class = None 应退避为 Unanalyzed",
            base_files={"app/views.py": "from ext_pkg import ExternalListView\n"},
            head_files={
                "app/views.py": (
                    "from ext_pkg import ExternalListView\n\n"
                    "class OrderView(ExternalListView):\n"
                    "    pagination_class = None\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 27. auth.drf_authentication_bypassed
        GoldenCase(
            case_id="auth.drf_authentication_bypassed.positive",
            rule_id="auth.drf_authentication_bypassed",
            kind="positive",
            description="视图显式设置 authentication_classes = [] 应命中 Hit",
            base_files={
                "app/views.py": (
                    "from rest_framework.views import APIView\n\n"
                    "class HookView(APIView):\n"
                    "    pass\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework.views import APIView\n\n"
                    "class HookView(APIView):\n"
                    "    authentication_classes = []\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.drf_authentication_bypassed.negative",
            rule_id="auth.drf_authentication_bypassed",
            kind="negative",
            description="视图配置具体认证类 TokenAuthentication 应为 NotFound",
            base_files={
                "app/views.py": (
                    "from rest_framework.views import APIView\n\n"
                    "class HookView(APIView):\n"
                    "    pass\n"
                )
            },
            head_files={
                "app/views.py": (
                    "from rest_framework.views import APIView\n"
                    "from rest_framework.authentication import TokenAuthentication\n\n"
                    "class HookView(APIView):\n"
                    "    authentication_classes = [TokenAuthentication]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.drf_authentication_bypassed.unanalyzed",
            rule_id="auth.drf_authentication_bypassed",
            kind="unanalyzed",
            description="authentication_classes 使用动态函数调用应退避为 Unanalyzed",
            base_files={"app/views.py": "class HookView:\n    pass\n"},
            head_files={"app/views.py": "class HookView:\n    authentication_classes = get_auth_classes()\n"},
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 28. auth.drf_throttle_bypassed
        GoldenCase(
            case_id="auth.drf_throttle_bypassed.positive",
            rule_id="auth.drf_throttle_bypassed",
            kind="positive",
            description="视图显式清空 throttle_classes = () 应命中 Hit",
            base_files={"app/views.py": "class SearchView:\n    pass\n"},
            head_files={"app/views.py": "class SearchView:\n    throttle_classes = ()\n"},
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.drf_throttle_bypassed.negative",
            rule_id="auth.drf_throttle_bypassed",
            kind="negative",
            description="视图配置具体限流类 UserRateThrottle 应为 NotFound",
            base_files={"app/views.py": "class SearchView:\n    pass\n"},
            head_files={"app/views.py": "class SearchView:\n    throttle_classes = [UserRateThrottle]\n"},
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.drf_throttle_bypassed.unanalyzed",
            rule_id="auth.drf_throttle_bypassed",
            kind="unanalyzed",
            description="throttle_classes 使用动态变量引用应退避为 Unanalyzed",
            base_files={"app/views.py": "class SearchView:\n    pass\n"},
            head_files={"app/views.py": "class SearchView:\n    throttle_classes = DEFAULT_THROTTLES\n"},
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 29. auth.drf_serializer_readonly_relaxed
        GoldenCase(
            case_id="auth.drf_serializer_readonly_relaxed.positive",
            rule_id="auth.drf_serializer_readonly_relaxed",
            kind="positive",
            description="ModelSerializer Meta.read_only_fields 移除受保护字段 role 应命中 Hit",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class AccountSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'email', 'role')\n"
                    "        read_only_fields = ('id', 'role')\n"
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class AccountSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'email', 'role')\n"
                    "        read_only_fields = ('id',)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.drf_serializer_readonly_relaxed.negative",
            rule_id="auth.drf_serializer_readonly_relaxed",
            kind="negative",
            description="ModelSerializer Meta.read_only_fields 新增受保护字段应为 NotFound",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class AccountSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'email', 'role')\n"
                    "        read_only_fields = ('id',)\n"
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class AccountSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'email', 'role')\n"
                    "        read_only_fields = ('id', 'role')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.drf_serializer_readonly_relaxed.unanalyzed",
            rule_id="auth.drf_serializer_readonly_relaxed",
            kind="unanalyzed",
            description="Meta.read_only_fields 使用动态变量时应退避为 Unanalyzed",
            base_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class AccountSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        read_only_fields = ('id', 'role')\n"
                )
            },
            head_files={
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class AccountSerializer(serializers.ModelSerializer):\n"
                    "    class Meta:\n"
                    "        read_only_fields = DYNAMIC_RO\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 30. config.drf_global_settings_weakened
        GoldenCase(
            case_id="config.drf_global_settings_weakened.positive",
            rule_id="config.drf_global_settings_weakened",
            kind="positive",
            description="REST_FRAMEWORK 全局 DEFAULT_PERMISSION_CLASSES 降级为 AllowAny 应命中 Hit",
            base_files={
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],\n"
                    "}\n"
                )
            },
            head_files={
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],\n"
                    "}\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="config.drf_global_settings_weakened.negative",
            rule_id="config.drf_global_settings_weakened",
            kind="negative",
            description="REST_FRAMEWORK 向收紧方向启用 IsAuthenticated 应为 NotFound",
            base_files={
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],\n"
                    "}\n"
                )
            },
            head_files={
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],\n"
                    "}\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="config.drf_global_settings_weakened.unanalyzed",
            rule_id="config.drf_global_settings_weakened",
            kind="unanalyzed",
            description="REST_FRAMEWORK 含 **解包时应退避为 Unanalyzed",
            base_files={"config/settings.py": "BASE_DRF = {}\n"},
            head_files={
                "config/settings.py": (
                    "BASE_DRF = {}\n"
                    "REST_FRAMEWORK = {**BASE_DRF, 'DEFAULT_PAGINATION_CLASS': None}\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        GoldenCase(
            case_id="gatekeeper.drf_global_settings_permission_weakened",
            rule_id="config.drf_global_settings_weakened",
            kind="gatekeeper",
            description="全局 DEFAULT_PERMISSION_CLASSES 降级为 AllowAny 在低分配置下应由 Gatekeeper 一票抬升至 High",
            base_files={
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],\n"
                    "}\n"
                )
            },
            head_files={
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],\n"
                    "}\n"
                )
            },
            expected_state="Hit",
            config_override=_low_score_config_for("config.drf_global_settings_weakened"),
            expected_gatekeeper_lift=True,
            expected_risk_level="high",
        ),
        # 31. data.django_irreversible_migration
        GoldenCase(
            case_id="data.django_irreversible_migration.positive",
            rule_id="data.django_irreversible_migration",
            kind="positive",
            description="migrations/ 中 RunPython 缺少 reverse_code 应命中 Hit",
            base_files={"app/migrations/0002_backfill.py": "from django.db import migrations\n"},
            head_files={
                "app/migrations/0002_backfill.py": (
                    "from django.db import migrations\n\n"
                    "def forwards(apps, schema_editor):\n"
                    "    pass\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [migrations.RunPython(forwards)]\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_irreversible_migration.negative",
            rule_id="data.django_irreversible_migration",
            kind="negative",
            description="migrations/ 中 RunPython 传入 RunPython.noop 应为 NotFound",
            base_files={"app/migrations/0002_backfill.py": "from django.db import migrations\n"},
            head_files={
                "app/migrations/0002_backfill.py": (
                    "from django.db import migrations\n\n"
                    "def forwards(apps, schema_editor):\n"
                    "    pass\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_irreversible_migration.unanalyzed",
            rule_id="data.django_irreversible_migration",
            kind="unanalyzed",
            description="migrations/ 中 RunPython 使用 **kwargs 动态传参应退避为 Unanalyzed",
            base_files={"app/migrations/0002_backfill.py": "from django.db import migrations\n"},
            head_files={
                "app/migrations/0002_backfill.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [migrations.RunPython(forwards, **opts)]\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 32. data.django_unique_constraint_added
        GoldenCase(
            case_id="data.django_unique_constraint_added.positive",
            rule_id="data.django_unique_constraint_added",
            kind="positive",
            description="迁移文件 AddConstraint 新增 UniqueConstraint 应命中 Hit",
            base_files={"app/migrations/0003_unique.py": "from django.db import migrations, models\n"},
            head_files={
                "app/migrations/0003_unique.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.AddConstraint(\n"
                    "            model_name='item',\n"
                    "            constraint=models.UniqueConstraint(fields=('code',), name='uniq_code'),\n"
                    "        ),\n"
                    "    ]\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_unique_constraint_added.negative",
            rule_id="data.django_unique_constraint_added",
            kind="negative",
            description="迁移文件 CreateModel 新建表包含 unique=True 应为 NotFound",
            base_files={"app/migrations/0001_initial.py": "from django.db import migrations, models\n"},
            head_files={
                "app/migrations/0001_initial.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.CreateModel(\n"
                    "            name='Item',\n"
                    "            fields=[('code', models.CharField(max_length=32, unique=True))],\n"
                    "        ),\n"
                    "    ]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_unique_constraint_added.unanalyzed",
            rule_id="data.django_unique_constraint_added",
            kind="unanalyzed",
            description="迁移 AddField 的 unique= 为动态变量应退避为 Unanalyzed",
            base_files={"app/migrations/0003_unique.py": "from django.db import migrations, models\n"},
            head_files={
                "app/migrations/0003_unique.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.AddField(\n"
                    "            model_name='item',\n"
                    "            name='code',\n"
                    "            field=models.CharField(max_length=32, unique=IS_UNIQUE),\n"
                    "        ),\n"
                    "    ]\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 33. data.django_cascade_delete_introduced
        GoldenCase(
            case_id="data.django_cascade_delete_introduced.positive",
            rule_id="data.django_cascade_delete_introduced",
            kind="positive",
            description="已有 Model ForeignKey 从 on_delete=PROTECT 改为 CASCADE 应命中 Hit",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Order(models.Model):\n"
                    "    owner = models.ForeignKey('User', on_delete=models.PROTECT)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Order(models.Model):\n"
                    "    owner = models.ForeignKey('User', on_delete=models.CASCADE)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.django_cascade_delete_introduced.negative",
            rule_id="data.django_cascade_delete_introduced",
            kind="negative",
            description="已有 Model ForeignKey 从 CASCADE 收紧为 PROTECT 应为 NotFound",
            base_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Order(models.Model):\n"
                    "    owner = models.ForeignKey('User', on_delete=models.CASCADE)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Order(models.Model):\n"
                    "    owner = models.ForeignKey('User', on_delete=models.PROTECT)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.django_cascade_delete_introduced.unanalyzed",
            rule_id="data.django_cascade_delete_introduced",
            kind="unanalyzed",
            description="未解析外部 Model 基类更改 on_delete 应退避为 Unanalyzed",
            base_files={
                "app/models.py": (
                    "from ext_pkg import ExternalBaseModel\n"
                    "from django.db import models\n\n"
                    "class Order(ExternalBaseModel):\n"
                    "    owner = models.ForeignKey('User', on_delete=models.PROTECT)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from ext_pkg import ExternalBaseModel\n"
                    "from django.db import models\n\n"
                    "class Order(ExternalBaseModel):\n"
                    "    owner = models.ForeignKey('User', on_delete=models.CASCADE)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 34. code.http_request_without_timeout
        GoldenCase(
            case_id="code.http_request_without_timeout.positive",
            rule_id="code.http_request_without_timeout",
            kind="positive",
            description="生产代码调用 requests.get 未指定 timeout 应命中 Hit",
            base_files={"app/gateway.py": "import requests\n"},
            head_files={
                "app/gateway.py": (
                    "import requests\n\n"
                    "def fetch(url):\n"
                    "    return requests.get(url)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.http_request_without_timeout.negative",
            rule_id="code.http_request_without_timeout",
            kind="negative",
            description="requests.get 显式设置 timeout=(3, 10) 与 httpx.get 省略 timeout 应为 NotFound",
            base_files={"app/gateway.py": "import requests\nimport httpx\n"},
            head_files={
                "app/gateway.py": (
                    "import requests\nimport httpx\n\n"
                    "def fetch(url):\n"
                    "    requests.get(url, timeout=(3, 10))\n"
                    "    return httpx.get(url)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.http_request_without_timeout.unanalyzed",
            rule_id="code.http_request_without_timeout",
            kind="unanalyzed",
            description="requests.get 使用 **kwargs 无法确认 timeout 应退避为 Unanalyzed",
            base_files={"app/gateway.py": "import requests\n"},
            head_files={
                "app/gateway.py": (
                    "import requests\n\n"
                    "def fetch(url, **opts):\n"
                    "    return requests.get(url, **opts)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 35. code.tls_verification_disabled
        GoldenCase(
            case_id="code.tls_verification_disabled.positive",
            rule_id="code.tls_verification_disabled",
            kind="positive",
            description="生产代码调用 requests.post(..., verify=False) 应命中 Hit",
            base_files={"app/gateway.py": "import requests\n"},
            head_files={
                "app/gateway.py": (
                    "import requests\n\n"
                    "def send(url):\n"
                    "    return requests.post(url, timeout=5, verify=False)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.tls_verification_disabled.negative",
            rule_id="code.tls_verification_disabled",
            kind="negative",
            description="requests.post 使用 verify=True 或 CA 路径应为 NotFound",
            base_files={"app/gateway.py": "import requests\n"},
            head_files={
                "app/gateway.py": (
                    "import requests\n\n"
                    "def send(url):\n"
                    "    return requests.post(url, timeout=5, verify='/etc/ssl/ca.pem')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.tls_verification_disabled.unanalyzed",
            rule_id="code.tls_verification_disabled",
            kind="unanalyzed",
            description="requests.post 的 verify= 为动态变量应退避为 Unanalyzed",
            base_files={"app/gateway.py": "import requests\n"},
            head_files={
                "app/gateway.py": (
                    "import requests\n\n"
                    "def send(url, verify_ssl):\n"
                    "    return requests.post(url, timeout=5, verify=verify_ssl)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 36. code.unsafe_subprocess_or_deserialization
        GoldenCase(
            case_id="code.unsafe_subprocess_or_deserialization.positive",
            rule_id="code.unsafe_subprocess_or_deserialization",
            kind="positive",
            description="生产代码调用 subprocess.run(..., shell=True) 应命中 Hit",
            base_files={"app/runner.py": "import subprocess\n"},
            head_files={
                "app/runner.py": (
                    "import subprocess\n\n"
                    "def run_cmd(cmd):\n"
                    "    return subprocess.run(cmd, shell=True)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.unsafe_subprocess_or_deserialization.negative",
            rule_id="code.unsafe_subprocess_or_deserialization",
            kind="negative",
            description="subprocess.run 使用参数列表且 yaml.safe_load 应为 NotFound",
            base_files={"app/runner.py": "import subprocess\nimport yaml\n"},
            head_files={
                "app/runner.py": (
                    "import subprocess\nimport yaml\n\n"
                    "def run_cmd(raw):\n"
                    "    subprocess.run(['echo', 'ok'], shell=False)\n"
                    "    return yaml.safe_load(raw)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.unsafe_subprocess_or_deserialization.unanalyzed",
            rule_id="code.unsafe_subprocess_or_deserialization",
            kind="unanalyzed",
            description="subprocess.run 的 shell= 为动态变量应退避为 Unanalyzed",
            base_files={"app/runner.py": "import subprocess\n"},
            head_files={
                "app/runner.py": (
                    "import subprocess\n\n"
                    "def run_cmd(cmd, use_shell):\n"
                    "    return subprocess.run(cmd, shell=use_shell)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # Noise-governance regression golden cases
        GoldenCase(
            case_id="code.global_mutable_state.django_declarative_skipped",
            rule_id="code.global_mutable_state",
            kind="negative",
            description="Django/DRF 声明式类属性（Meta.fields、ViewSet.permission_classes、Migration.operations）应为 NotFound",
            base_files={"app/views.py": "from rest_framework import viewsets\n"},
            head_files={
                "app/views.py": (
                    "from rest_framework import viewsets\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    permission_classes = [IsAuthenticated]\n"
                    "    search_fields = ['name', 'code']\n"
                    "    class Meta:\n"
                    "        fields = ['id', 'name']\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.django_url_pattern_changed.route_added_skipped",
            rule_id="api.django_url_pattern_changed",
            kind="negative",
            description="纯新增独立路由（route_added）经噪声治理后应为 NotFound",
            base_files={
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('items/', views.ItemView.as_view(), name='item-list'),\n"
                    "]\n"
                )
            },
            head_files={
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('items/', views.ItemView.as_view(), name='item-list'),\n"
                    "    path('orders/', views.OrderView.as_view(), name='order-list'),\n"
                    "]\n"
                )
            },
            expected_state="NotFound",
        ),
        # ======================================================================
        # F. FastAPI Rule Pack (7 rules x 3 + 1 Gatekeeper = 22 cases)
        # ======================================================================
        # 37. auth.fastapi_auth_dependency_removed
        GoldenCase(
            case_id="auth.fastapi_auth_dependency_removed.positive",
            rule_id="auth.fastapi_auth_dependency_removed",
            kind="positive",
            description="移除 FastAPI 路由的 Depends(get_current_user) 鉴权依赖应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter()\n\n"
                    "@router.delete('/items/{item_id}')\n"
                    "def delete_item(item_id: int, user=Depends(get_current_user)):\n"
                    "    return {'deleted': item_id}\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter()\n\n"
                    "@router.delete('/items/{item_id}')\n"
                    "def delete_item(item_id: int):\n"
                    "    return {'deleted': item_id}\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.fastapi_auth_dependency_removed.negative",
            rule_id="auth.fastapi_auth_dependency_removed",
            kind="negative",
            description="保留鉴权依赖并仅移除数据库连接 Depends(get_db) 应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/items')\n"
                    "def list_items(user=Depends(get_current_user), db=Depends(get_db)):\n"
                    "    return [user]\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/items')\n"
                    "def list_items(user=Depends(get_current_user)):\n"
                    "    return [user]\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.fastapi_auth_dependency_removed.unanalyzed",
            rule_id="auth.fastapi_auth_dependency_removed",
            kind="unanalyzed",
            description="路由装饰器使用 **kwargs 动态解包时应退避为 Unanalyzed",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/items', **ROUTE_OPTS)\n"
                    "def list_items():\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/items', **ROUTE_OPTS)\n"
                    "def list_items():\n"
                    "    return [1]\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        GoldenCase(
            case_id="gatekeeper.fastapi_auth_dependency_removed",
            rule_id="auth.fastapi_auth_dependency_removed",
            kind="gatekeeper",
            description="低分配置下移除 FastAPI 鉴权依赖应触发 Gatekeeper 一票抬升至 high",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter()\n\n"
                    "@router.post('/admin/reset')\n"
                    "async def reset_system(admin=Depends(require_admin)):\n"
                    "    return {'ok': True}\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter()\n\n"
                    "@router.post('/admin/reset')\n"
                    "async def reset_system():\n"
                    "    return {'ok': True}\n"
                )
            },
            expected_state="Hit",
            config_override=_low_score_config_for("auth.fastapi_auth_dependency_removed"),
            expected_gatekeeper_lift=True,
            expected_risk_level="high",
        ),
        # 38. auth.fastapi_router_dependencies_weakened
        GoldenCase(
            case_id="auth.fastapi_router_dependencies_weakened.positive",
            rule_id="auth.fastapi_router_dependencies_weakened",
            kind="positive",
            description="APIRouter(dependencies=[Depends(require_auth)]) 被清空应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter(prefix='/admin', dependencies=[Depends(require_auth)])\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter(prefix='/admin', dependencies=[])\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.fastapi_router_dependencies_weakened.negative",
            rule_id="auth.fastapi_router_dependencies_weakened",
            kind="negative",
            description="APIRouter 新增依赖项应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter(prefix='/admin', dependencies=[Depends(require_auth)])\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter, Depends\n\n"
                    "router = APIRouter(prefix='/admin', dependencies=[Depends(require_auth), Depends(validate_csrf)])\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.fastapi_router_dependencies_weakened.unanalyzed",
            rule_id="auth.fastapi_router_dependencies_weakened",
            kind="unanalyzed",
            description="APIRouter dependencies 传入动态变量时应退避为 Unanalyzed",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter(prefix='/admin', dependencies=BASE_DEPS)\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter(prefix='/admin', dependencies=NEW_DEPS)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 39. api.fastapi_route_contract_changed
        GoldenCase(
            case_id="api.fastapi_route_contract_changed.positive",
            rule_id="api.fastapi_route_contract_changed",
            kind="positive",
            description="既有路由修改路径且新增无默认值必填参数应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts')\n"
                    "def list_posts(limit: int = 20):\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/v2/posts')\n"
                    "def list_posts(tenant_id: str, limit: int = 20):\n"
                    "    return []\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.fastapi_route_contract_changed.negative",
            rule_id="api.fastapi_route_contract_changed",
            kind="negative",
            description="既有路由仅新增带默认值可选查询参数应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts')\n"
                    "def list_posts(limit: int = 20):\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts')\n"
                    "def list_posts(limit: int = 20, offset: int = 0):\n"
                    "    return []\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.fastapi_route_contract_changed.unanalyzed",
            rule_id="api.fastapi_route_contract_changed",
            kind="unanalyzed",
            description="路由路径使用动态 f-string 表达式时应退避为 Unanalyzed",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get(f'{PREFIX}/posts')\n"
                    "def list_posts():\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get(f'{NEW_PREFIX}/posts')\n"
                    "def list_posts():\n"
                    "    return []\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 40. api.fastapi_response_model_removed
        GoldenCase(
            case_id="api.fastapi_response_model_removed.positive",
            rule_id="api.fastapi_response_model_removed",
            kind="positive",
            description="既有路由移除泛型 response_model=Page[PostResponse] 应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts', response_model=Page[PostResponse])\n"
                    "def list_posts():\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts')\n"
                    "def list_posts():\n"
                    "    return []\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.fastapi_response_model_removed.negative",
            rule_id="api.fastapi_response_model_removed",
            kind="negative",
            description="保留泛型 response_model=Page[PostResponse] 仅修改函数体应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts', response_model=Page[PostResponse])\n"
                    "def list_posts():\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts', response_model=Page[PostResponse])\n"
                    "def list_posts():\n"
                    "    return fetch_posts()\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.fastapi_response_model_removed.unanalyzed",
            rule_id="api.fastapi_response_model_removed",
            kind="unanalyzed",
            description="装饰器通过 **kwargs 透传配置时应退避为 Unanalyzed",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts', **DECORATOR_KWARGS)\n"
                    "def list_posts():\n"
                    "    return []\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/posts', **DECORATOR_KWARGS)\n"
                    "def list_posts():\n"
                    "    return [1]\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 41. code.fastapi_blocking_call_in_async_route
        GoldenCase(
            case_id="code.fastapi_blocking_call_in_async_route.positive",
            rule_id="code.fastapi_blocking_call_in_async_route",
            kind="positive",
            description="async def 路由内直接调用 requests.get 应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "import requests\n"
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/proxy')\n"
                    "async def proxy():\n"
                    "    return {'ok': True}\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "import requests\n"
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/proxy')\n"
                    "async def proxy():\n"
                    "    resp = requests.get('https://example.com', timeout=5)\n"
                    "    return {'status': resp.status_code}\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="code.fastapi_blocking_call_in_async_route.negative",
            rule_id="code.fastapi_blocking_call_in_async_route",
            kind="negative",
            description="同步 def 路由调用 requests.get（由线程池执行）应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/routes.py": (
                    "import requests\n"
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/proxy')\n"
                    "def proxy():\n"
                    "    return {'ok': True}\n"
                )
            },
            head_files={
                "app/routes.py": (
                    "import requests\n"
                    "from fastapi import APIRouter\n\n"
                    "router = APIRouter()\n\n"
                    "@router.get('/proxy')\n"
                    "def proxy():\n"
                    "    resp = requests.get('https://example.com', timeout=5)\n"
                    "    return {'status': resp.status_code}\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="code.fastapi_blocking_call_in_async_route.unanalyzed",
            rule_id="code.fastapi_blocking_call_in_async_route",
            kind="unanalyzed",
            description="仅修改非路由普通函数时应退避为 Unanalyzed (context_not_established)",
            packs=("python", "workflow", "fastapi"),
            base_files={"app/utils.py": "def helper():\n    return 1\n"},
            head_files={"app/utils.py": "def helper():\n    return 2\n"},
            expected_state="Unanalyzed",
            expected_reasons=("context_not_established",),
        ),
        # 42. config.fastapi_cors_wildcard_credentials
        GoldenCase(
            case_id="config.fastapi_cors_wildcard_credentials.positive",
            rule_id="config.fastapi_cors_wildcard_credentials",
            kind="positive",
            description="CORSMiddleware 同时配置 allow_origins=['*'] 与 allow_credentials=True 应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n"
                    "from fastapi.middleware.cors import CORSMiddleware\n\n"
                    "app = FastAPI()\n"
                )
            },
            head_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n"
                    "from fastapi.middleware.cors import CORSMiddleware\n\n"
                    "app = FastAPI()\n"
                    "app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="config.fastapi_cors_wildcard_credentials.negative",
            rule_id="config.fastapi_cors_wildcard_credentials",
            kind="negative",
            description="CORSMiddleware 配置显式域名白名单与 allow_credentials=True 应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n"
                    "from fastapi.middleware.cors import CORSMiddleware\n\n"
                    "app = FastAPI()\n"
                )
            },
            head_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n"
                    "from fastapi.middleware.cors import CORSMiddleware\n\n"
                    "app = FastAPI()\n"
                    "app.add_middleware(CORSMiddleware, allow_origins=['https://app.example.com'], allow_credentials=True)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="config.fastapi_cors_wildcard_credentials.unanalyzed",
            rule_id="config.fastapi_cors_wildcard_credentials",
            kind="unanalyzed",
            description="CORSMiddleware allow_origins 来自外部动态配置变量时应退避为 Unanalyzed",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n"
                    "from fastapi.middleware.cors import CORSMiddleware\n\n"
                    "app = FastAPI()\n"
                )
            },
            head_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n"
                    "from fastapi.middleware.cors import CORSMiddleware\n\n"
                    "app = FastAPI()\n"
                    "app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 43. api.fastapi_router_or_middleware_removed
        GoldenCase(
            case_id="api.fastapi_router_or_middleware_removed.positive",
            rule_id="api.fastapi_router_or_middleware_removed",
            kind="positive",
            description="移除 include_router 挂载应命中 Hit",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n\n"
                    "app = FastAPI()\n"
                    "app.include_router(users_router, prefix='/api/v1')\n"
                    "app.include_router(billing_router, prefix='/api/v1')\n"
                )
            },
            head_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n\n"
                    "app = FastAPI()\n"
                    "app.include_router(users_router, prefix='/api/v1')\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.fastapi_router_or_middleware_removed.negative",
            rule_id="api.fastapi_router_or_middleware_removed",
            kind="negative",
            description="纯新增 include_router 挂载应为 NotFound",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n\n"
                    "app = FastAPI()\n"
                    "app.include_router(users_router, prefix='/api/v1')\n"
                )
            },
            head_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n\n"
                    "app = FastAPI()\n"
                    "app.include_router(users_router, prefix='/api/v1')\n"
                    "app.include_router(billing_router, prefix='/api/v1')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.fastapi_router_or_middleware_removed.unanalyzed",
            rule_id="api.fastapi_router_or_middleware_removed",
            kind="unanalyzed",
            description="include_router 使用 **kwargs 解包传参时应退避为 Unanalyzed",
            packs=("python", "workflow", "fastapi"),
            base_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n\n"
                    "app = FastAPI()\n"
                    "app.include_router(users_router, **ROUTER_KWARGS)\n"
                )
            },
            head_files={
                "app/main.py": (
                    "from fastapi import FastAPI\n\n"
                    "app = FastAPI()\n"
                    "app.include_router(users_router, **NEW_ROUTER_KWARGS)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # ======================================================================
        # G. Pydantic Rule Pack (5 rules x 3 = 15 cases)
        # ======================================================================
        # 44. api.pydantic_required_field_added
        GoldenCase(
            case_id="api.pydantic_required_field_added.positive",
            rule_id="api.pydantic_required_field_added",
            kind="positive",
            description="既有 BaseModel 新增无默认值必填字段应命中 Hit",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class OrderCreate(BaseModel):\n"
                    "    item_id: int\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class OrderCreate(BaseModel):\n"
                    "    item_id: int\n"
                    "    currency: str\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.pydantic_required_field_added.negative",
            rule_id="api.pydantic_required_field_added",
            kind="negative",
            description="既有 BaseModel 仅新增带默认值的可选字段应为 NotFound",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class OrderCreate(BaseModel):\n"
                    "    item_id: int\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class OrderCreate(BaseModel):\n"
                    "    item_id: int\n"
                    "    currency: str = 'USD'\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.pydantic_required_field_added.unanalyzed",
            rule_id="api.pydantic_required_field_added",
            kind="unanalyzed",
            description="未知第三方自定义基类无法解析到 BaseModel 时应退避为 Unanalyzed",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from third_party_sdk import ExternalSchema\n\n"
                    "class OrderCreate(ExternalSchema):\n"
                    "    item_id: int\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from third_party_sdk import ExternalSchema\n\n"
                    "class OrderCreate(ExternalSchema):\n"
                    "    item_id: int\n"
                    "    currency: str\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 45. api.pydantic_field_removed_or_type_changed
        GoldenCase(
            case_id="api.pydantic_field_removed_or_type_changed.positive",
            rule_id="api.pydantic_field_removed_or_type_changed",
            kind="positive",
            description="既有 BaseModel 删除字段或变更类型注解应命中 Hit",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class UserOut(BaseModel):\n"
                    "    id: int\n"
                    "    username: str\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class UserOut(BaseModel):\n"
                    "    id: str\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.pydantic_field_removed_or_type_changed.negative",
            rule_id="api.pydantic_field_removed_or_type_changed",
            kind="negative",
            description="既有 BaseModel 仅将字段类型向后兼容扩宽为 str | None 应为 NotFound",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class UserOut(BaseModel):\n"
                    "    id: int\n"
                    "    nickname: str\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class UserOut(BaseModel):\n"
                    "    id: int\n"
                    "    nickname: str | None = None\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.pydantic_field_removed_or_type_changed.unanalyzed",
            rule_id="api.pydantic_field_removed_or_type_changed",
            kind="unanalyzed",
            description="未解析第三方基类时应退避为 Unanalyzed",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from ext_lib import CustomModel\n\n"
                    "class UserOut(CustomModel):\n"
                    "    id: int\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from ext_lib import CustomModel\n\n"
                    "class UserOut(CustomModel):\n"
                    "    id: str\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 46. auth.pydantic_sensitive_field_exposed
        GoldenCase(
            case_id="auth.pydantic_sensitive_field_exposed.positive",
            rule_id="auth.pydantic_sensitive_field_exposed",
            kind="positive",
            description="响应模型 UserResponse 新增 hashed_password 字段应命中 Hit",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class UserResponse(BaseModel):\n"
                    "    id: int\n"
                    "    email: str\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel\n\n"
                    "class UserResponse(BaseModel):\n"
                    "    id: int\n"
                    "    email: str\n"
                    "    hashed_password: str\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="auth.pydantic_sensitive_field_exposed.negative",
            rule_id="auth.pydantic_sensitive_field_exposed",
            kind="negative",
            description="响应模型使用 Field(exclude=True) 屏蔽敏感字段应为 NotFound",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class UserResponse(BaseModel):\n"
                    "    id: int\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class UserResponse(BaseModel):\n"
                    "    id: int\n"
                    "    hashed_password: str = Field(exclude=True)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="auth.pydantic_sensitive_field_exposed.unanalyzed",
            rule_id="auth.pydantic_sensitive_field_exposed",
            kind="unanalyzed",
            description="未解析自定义基类的响应类应退避为 Unanalyzed",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from ext_lib import ExternalResponse\n\n"
                    "class UserResponse(ExternalResponse):\n"
                    "    id: int\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from ext_lib import ExternalResponse\n\n"
                    "class UserResponse(ExternalResponse):\n"
                    "    id: int\n"
                    "    password: str\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 47. api.pydantic_validator_removed_or_weakened
        GoldenCase(
            case_id="api.pydantic_validator_removed_or_weakened.positive",
            rule_id="api.pydantic_validator_removed_or_weakened",
            kind="positive",
            description="移除 @field_validator 或放宽 Field(max_length) 应命中 Hit",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field, field_validator\n\n"
                    "class PostCreate(BaseModel):\n"
                    "    title: str = Field(min_length=3, max_length=100)\n\n"
                    "    @field_validator('title')\n"
                    "    @classmethod\n"
                    "    def clean_title(cls, v: str) -> str:\n"
                    "        return v.strip()\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class PostCreate(BaseModel):\n"
                    "    title: str = Field(min_length=1, max_length=500)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="api.pydantic_validator_removed_or_weakened.negative",
            rule_id="api.pydantic_validator_removed_or_weakened",
            kind="negative",
            description="收紧 Field(min_length/max_length) 边界应为 NotFound",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class PostCreate(BaseModel):\n"
                    "    title: str = Field(min_length=1, max_length=500)\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class PostCreate(BaseModel):\n"
                    "    title: str = Field(min_length=3, max_length=120)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="api.pydantic_validator_removed_or_weakened.unanalyzed",
            rule_id="api.pydantic_validator_removed_or_weakened",
            kind="unanalyzed",
            description="Field 约束传入外部动态变量时应退避为 Unanalyzed",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class PostCreate(BaseModel):\n"
                    "    title: str = Field(max_length=OLD_MAX)\n"
                )
            },
            head_files={
                "app/schemas.py": (
                    "from pydantic import BaseModel, Field\n\n"
                    "class PostCreate(BaseModel):\n"
                    "    title: str = Field(max_length=NEW_MAX)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 48. config.pydantic_settings_weakened
        GoldenCase(
            case_id="config.pydantic_settings_weakened.positive",
            rule_id="config.pydantic_settings_weakened",
            kind="positive",
            description="BaseSettings 将 cookie_secure 改为 False 且开启 debug=True 应命中 Hit",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/config.py": (
                    "from pydantic_settings import BaseSettings\n\n"
                    "class Settings(BaseSettings):\n"
                    "    debug: bool = False\n"
                    "    cookie_secure: bool = True\n"
                )
            },
            head_files={
                "app/config.py": (
                    "from pydantic_settings import BaseSettings\n\n"
                    "class Settings(BaseSettings):\n"
                    "    debug: bool = True\n"
                    "    cookie_secure: bool = False\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="config.pydantic_settings_weakened.negative",
            rule_id="config.pydantic_settings_weakened",
            kind="negative",
            description="BaseSettings 收紧配置（debug: True→False, cookie_secure: False→True）应为 NotFound",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/config.py": (
                    "from pydantic_settings import BaseSettings\n\n"
                    "class Settings(BaseSettings):\n"
                    "    debug: bool = True\n"
                    "    cookie_secure: bool = False\n"
                )
            },
            head_files={
                "app/config.py": (
                    "from pydantic_settings import BaseSettings\n\n"
                    "class Settings(BaseSettings):\n"
                    "    debug: bool = False\n"
                    "    cookie_secure: bool = True\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="config.pydantic_settings_weakened.unanalyzed",
            rule_id="config.pydantic_settings_weakened",
            kind="unanalyzed",
            description="BaseSettings 安全字段使用动态表达式无法静态求值时应退避为 Unanalyzed",
            packs=("python", "workflow", "pydantic"),
            base_files={
                "app/config.py": (
                    "from pydantic_settings import BaseSettings\n\n"
                    "class Settings(BaseSettings):\n"
                    "    debug: bool = False\n"
                )
            },
            head_files={
                "app/config.py": (
                    "from pydantic_settings import BaseSettings\n\n"
                    "class Settings(BaseSettings):\n"
                    "    debug: bool = compute_debug_flag()\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 49. data.sqlalchemy_raw_sql_execution
        GoldenCase(
            case_id="data.sqlalchemy_raw_sql_execution.positive",
            rule_id="data.sqlalchemy_raw_sql_execution",
            kind="positive",
            description="text(f'SELECT ...') 动态拼接 SQL 应命中 Hit",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/repo.py": (
                    "from sqlalchemy import select\n\n"
                    "def find_user(session, username: str):\n"
                    "    return session.execute(select(User)).scalars().all()\n"
                )
            },
            head_files={
                "app/repo.py": (
                    "from sqlalchemy import text\n\n"
                    "def find_user(session, username: str):\n"
                    "    return session.execute(text(f\"SELECT * FROM users WHERE name = '{username}'\")).all()\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_raw_sql_execution.negative",
            rule_id="data.sqlalchemy_raw_sql_execution",
            kind="negative",
            description="纯字面量探活 text('SELECT 1') 与参数化静态 text('... :name') 及 ORM select() 应为 NotFound",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/repo.py": (
                    "from sqlalchemy import select, text\n\n"
                    "def health(session):\n"
                    "    return True\n"
                )
            },
            head_files={
                "app/repo.py": (
                    "from sqlalchemy import select, text\n\n"
                    "def health(session, username: str):\n"
                    "    session.execute(text('SELECT 1'))\n"
                    "    session.execute(select(User))\n"
                    "    return session.execute(text('SELECT * FROM users WHERE name = :name'), {'name': username}).all()\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_raw_sql_execution.unanalyzed",
            rule_id="data.sqlalchemy_raw_sql_execution",
            kind="unanalyzed",
            description="text(sql_var) 传入不可静态求值的外部变量应退避为 Unanalyzed",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/repo.py": (
                    "from sqlalchemy import text\n\n"
                    "def run_query(session, sql_var: str):\n"
                    "    return None\n"
                )
            },
            head_files={
                "app/repo.py": (
                    "from sqlalchemy import text\n\n"
                    "def run_query(session, sql_var: str):\n"
                    "    return session.execute(text(sql_var)).all()\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 50. data.sqlalchemy_non_null_tightened
        GoldenCase(
            case_id="data.sqlalchemy_non_null_tightened.positive",
            rule_id="data.sqlalchemy_non_null_tightened",
            kind="positive",
            description="既有 SQLAlchemy 2.0 ORM 模型新增无 server_default 的非空 Mapped 列应命中 Hit",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    tenant_code: Mapped[str] = mapped_column(String(32), nullable=False)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_non_null_tightened.negative",
            rule_id="data.sqlalchemy_non_null_tightened",
            kind="negative",
            description="既有 SQLAlchemy 模型新增带 server_default 的非空列应为 NotFound",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    tenant_code: Mapped[str] = mapped_column(String(32), nullable=False, server_default='default')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_non_null_tightened.unanalyzed",
            rule_id="data.sqlalchemy_non_null_tightened",
            kind="unanalyzed",
            description="无 __tablename__ 且继承未知外部 ORM 基类的模型应退避为 Unanalyzed",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from third_party_orm import ExternalBase\n"
                    "from sqlalchemy import Column, Integer\n\n"
                    "class User(ExternalBase):\n"
                    "    id = Column(Integer, primary_key=True)\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from third_party_orm import ExternalBase\n"
                    "from sqlalchemy import Column, Integer, String\n\n"
                    "class User(ExternalBase):\n"
                    "    id = Column(Integer, primary_key=True)\n"
                    "    tenant_code = Column(String(32), nullable=False)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 51. data.sqlalchemy_cascade_delete_introduced
        GoldenCase(
            case_id="data.sqlalchemy_cascade_delete_introduced.positive",
            rule_id="data.sqlalchemy_cascade_delete_introduced",
            kind="positive",
            description="既有 ORM 模型外键 ondelete 从 RESTRICT 降级为 CASCADE 应命中 Hit",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import ForeignKey\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class Order(Base):\n"
                    "    __tablename__ = 'orders'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='RESTRICT'))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import ForeignKey\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class Order(Base):\n"
                    "    __tablename__ = 'orders'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'))\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_cascade_delete_introduced.negative",
            rule_id="data.sqlalchemy_cascade_delete_introduced",
            kind="negative",
            description="既有 ORM 模型外键改为 SET NULL 保护策略应为 NotFound",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import ForeignKey\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class Order(Base):\n"
                    "    __tablename__ = 'orders'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import ForeignKey\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class Order(Base):\n"
                    "    __tablename__ = 'orders'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_cascade_delete_introduced.unanalyzed",
            rule_id="data.sqlalchemy_cascade_delete_introduced",
            kind="unanalyzed",
            description="ForeignKey ondelete 传入动态变量无法静态判定时应退避为 Unanalyzed",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import ForeignKey\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class Order(Base):\n"
                    "    __tablename__ = 'orders'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='RESTRICT'))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import ForeignKey\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class Order(Base):\n"
                    "    __tablename__ = 'orders'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete=FK_POLICY))\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 52. data.sqlalchemy_unique_constraint_added
        GoldenCase(
            case_id="data.sqlalchemy_unique_constraint_added.positive",
            rule_id="data.sqlalchemy_unique_constraint_added",
            kind="positive",
            description="既有 ORM 模型列新增 unique=True 或 __table_args__ 新增 UniqueConstraint 应命中 Hit",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    email: Mapped[str] = mapped_column(String(255))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    email: Mapped[str] = mapped_column(String(255), unique=True)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_unique_constraint_added.negative",
            rule_id="data.sqlalchemy_unique_constraint_added",
            kind="negative",
            description="既有 ORM 模型仅添加普通非唯一索引 index=True 应为 NotFound",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    email: Mapped[str] = mapped_column(String(255))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    email: Mapped[str] = mapped_column(String(255), index=True)\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_unique_constraint_added.unanalyzed",
            rule_id="data.sqlalchemy_unique_constraint_added",
            kind="unanalyzed",
            description="动态 unique=FLAG 无法静态求值时应退避为 Unanalyzed",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    email: Mapped[str] = mapped_column(String(255))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    email: Mapped[str] = mapped_column(String(255), unique=ENFORCE_UNIQUE)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 53. data.sqlalchemy_column_removed_or_renamed
        GoldenCase(
            case_id="data.sqlalchemy_column_removed_or_renamed.positive",
            rule_id="data.sqlalchemy_column_removed_or_renamed",
            kind="positive",
            description="既有 ORM 模型重命名列属性且未保留原数据库列名应命中 Hit",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    username: Mapped[str] = mapped_column(String(64))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    login_name: Mapped[str] = mapped_column(String(64))\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_column_removed_or_renamed.negative",
            rule_id="data.sqlalchemy_column_removed_or_renamed",
            kind="negative",
            description="属性改名但通过 mapped_column('username', ...) 保留原数据库列名应为 NotFound",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    username: Mapped[str] = mapped_column(String(64))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    login_name: Mapped[str] = mapped_column('username', String(64))\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.sqlalchemy_column_removed_or_renamed.unanalyzed",
            rule_id="data.sqlalchemy_column_removed_or_renamed",
            kind="unanalyzed",
            description="显式列名使用动态变量 name=COL_NAME 无法静态判定时应退避为 Unanalyzed",
            packs=("python", "workflow", "sqlalchemy"),
            base_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    username: Mapped[str] = mapped_column(String(64))\n"
                )
            },
            head_files={
                "app/models.py": (
                    "from sqlalchemy import String\n"
                    "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                    "class Base(DeclarativeBase):\n"
                    "    pass\n\n"
                    "class User(Base):\n"
                    "    __tablename__ = 'users'\n"
                    "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                    "    login_name: Mapped[str] = mapped_column(String(64), name=COL_NAME)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 54. data.alembic_destructive_migration (Gatekeeper)
        GoldenCase(
            case_id="data.alembic_destructive_migration.positive",
            rule_id="data.alembic_destructive_migration",
            kind="positive",
            description="Alembic 迁移 upgrade() 中调用 op.drop_column 应命中 Hit",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0002_drop_legacy.py": (
                    "from alembic import op\n\n"
                    "def upgrade() -> None:\n"
                    "    op.drop_column('users', 'legacy_flag')\n\n"
                    "def downgrade() -> None:\n"
                    "    pass\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.alembic_destructive_migration.negative",
            rule_id="data.alembic_destructive_migration",
            kind="negative",
            description="正常建表迁移仅在 downgrade() 中调用 op.drop_table 应为 NotFound（不误触发 Gatekeeper）",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0001_create_users.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.create_table('users', sa.Column('id', sa.Integer(), primary_key=True))\n\n"
                    "def downgrade() -> None:\n"
                    "    op.drop_table('users')\n"
                )
            },
            expected_state="NotFound",
            expected_gatekeeper_lift=False,
        ),
        GoldenCase(
            case_id="data.alembic_destructive_migration.unanalyzed",
            rule_id="data.alembic_destructive_migration",
            kind="unanalyzed",
            description="非 Alembic 迁移路径调用 op.drop_table 应退避为 Unanalyzed",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "app/db/cleanup.py": (
                    "from alembic import op\n\n"
                    "def cleanup() -> None:\n"
                    "    op.drop_table('temp_cache')\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        GoldenCase(
            case_id="gatekeeper.alembic_destructive_migration",
            rule_id="data.alembic_destructive_migration",
            kind="gatekeeper",
            description="单条 Alembic upgrade() op.drop_table 在低统计分下应触发 Gatekeeper 强制抬升为 high",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "migrations/versions/0003_drop_audit.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.drop_table('audit_events')\n\n"
                    "def downgrade() -> None:\n"
                    "    op.create_table('audit_events', sa.Column('id', sa.Integer(), primary_key=True))\n"
                )
            },
            expected_state="Hit",
            expected_gatekeeper_lift=True,
            expected_risk_level="high",
            config_override={
                "preset": PRESET_BALANCED,
                "enabled_rules": ["data.alembic_destructive_migration"],
                "rule_weights": {"data.alembic_destructive_migration": 1},
            },
        ),
        # 55. data.alembic_irreversible_migration
        GoldenCase(
            case_id="data.alembic_irreversible_migration.positive",
            rule_id="data.alembic_irreversible_migration",
            kind="positive",
            description="Alembic 迁移非空 upgrade() 且 downgrade() 为 pass 应命中 Hit",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0004_irreversible.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.add_column('users', sa.Column('bio', sa.String(200), nullable=True))\n\n"
                    "def downgrade() -> None:\n"
                    "    pass\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.alembic_irreversible_migration.negative",
            rule_id="data.alembic_irreversible_migration",
            kind="negative",
            description="Alembic 迁移包含有效 downgrade() 回滚操作应为 NotFound",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0004_reversible.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.add_column('users', sa.Column('bio', sa.String(200), nullable=True))\n\n"
                    "def downgrade() -> None:\n"
                    "    op.drop_column('users', 'bio')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.alembic_irreversible_migration.unanalyzed",
            rule_id="data.alembic_irreversible_migration",
            kind="unanalyzed",
            description="非迁移路径导入 alembic 并定义 downgrade() 应退避为 Unanalyzed",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "app/db/manual_script.py": (
                    "from alembic import op\n\n"
                    "def downgrade() -> None:\n"
                    "    pass\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("missing_framework_context",),
        ),
        # 56. data.alembic_non_null_constraint_tightened
        GoldenCase(
            case_id="data.alembic_non_null_constraint_tightened.positive",
            rule_id="data.alembic_non_null_constraint_tightened",
            kind="positive",
            description="Alembic upgrade() 执行 op.alter_column(..., nullable=False) 且无 server_default 应命中 Hit",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0005_tighten_null.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.alter_column('users', 'email', existing_type=sa.String(255), nullable=False)\n\n"
                    "def downgrade() -> None:\n"
                    "    op.alter_column('users', 'email', existing_type=sa.String(255), nullable=True)\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.alembic_non_null_constraint_tightened.negative",
            rule_id="data.alembic_non_null_constraint_tightened",
            kind="negative",
            description="Alembic upgrade() 带有 server_default 的非空迁移应为 NotFound",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0005_safe_null.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.add_column('users', sa.Column('role', sa.String(32), nullable=False, server_default='member'))\n\n"
                    "def downgrade() -> None:\n"
                    "    op.drop_column('users', 'role')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.alembic_non_null_constraint_tightened.unanalyzed",
            rule_id="data.alembic_non_null_constraint_tightened",
            kind="unanalyzed",
            description="op.alter_column(..., nullable=IS_REQUIRED) 动态变量无法静态求值应退避为 Unanalyzed",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0005_dynamic_null.py": (
                    "from alembic import op\n\n"
                    "def upgrade() -> None:\n"
                    "    op.alter_column('users', 'email', nullable=IS_REQUIRED)\n\n"
                    "def downgrade() -> None:\n"
                    "    op.alter_column('users', 'email', nullable=True)\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
        # 57. data.alembic_raw_sql_or_unique_lock
        GoldenCase(
            case_id="data.alembic_raw_sql_or_unique_lock.positive",
            rule_id="data.alembic_raw_sql_or_unique_lock",
            kind="positive",
            description="Alembic upgrade() 对已有表执行 op.create_index(..., unique=True) 应命中 Hit",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0006_unique_lock.py": (
                    "from alembic import op\n\n"
                    "def upgrade() -> None:\n"
                    "    op.create_index('ix_users_email', 'users', ['email'], unique=True)\n\n"
                    "def downgrade() -> None:\n"
                    "    op.drop_index('ix_users_email', table_name='users')\n"
                )
            },
            expected_state="Hit",
        ),
        GoldenCase(
            case_id="data.alembic_raw_sql_or_unique_lock.negative",
            rule_id="data.alembic_raw_sql_or_unique_lock",
            kind="negative",
            description="同一 upgrade() 中对 op.create_table 新建表创建唯一索引应为 NotFound",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0006_new_table_index.py": (
                    "from alembic import op\n"
                    "import sqlalchemy as sa\n\n"
                    "def upgrade() -> None:\n"
                    "    op.create_table('api_keys', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('key', sa.String(64)))\n"
                    "    op.create_index('ix_api_keys_key', 'api_keys', ['key'], unique=True)\n\n"
                    "def downgrade() -> None:\n"
                    "    op.drop_index('ix_api_keys_key', table_name='api_keys')\n"
                    "    op.drop_table('api_keys')\n"
                )
            },
            expected_state="NotFound",
        ),
        GoldenCase(
            case_id="data.alembic_raw_sql_or_unique_lock.unanalyzed",
            rule_id="data.alembic_raw_sql_or_unique_lock",
            kind="unanalyzed",
            description="op.create_index(..., unique=FLAG) 动态布尔无法静态判定时应退避为 Unanalyzed",
            packs=("python", "workflow", "alembic"),
            base_files={},
            head_files={
                "alembic/versions/0006_dynamic_unique.py": (
                    "from alembic import op\n\n"
                    "def upgrade() -> None:\n"
                    "    op.create_index('ix_users_email', 'users', ['email'], unique=IS_UNIQUE)\n\n"
                    "def downgrade() -> None:\n"
                    "    op.drop_index('ix_users_email', table_name='users')\n"
                )
            },
            expected_state="Unanalyzed",
            expected_reasons=("unsupported_structure_details",),
        ),
    ]
    return cases


def _git(repo: Path, *args: str, stdin_bytes: bytes | None = None) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Prisk Bench",
        "GIT_AUTHOR_EMAIL": "bench@prisk.local",
        "GIT_COMMITTER_NAME": "Prisk Bench",
        "GIT_COMMITTER_EMAIL": "bench@prisk.local",
    }
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        input=stdin_bytes,
        capture_output=True,
        check=True,
        env=env,
    )
    return proc.stdout.decode("utf-8", errors="replace").strip()


def _bulk_import_commit_pairs(repo: Path, cases: list[GoldenCase]) -> list[tuple[GoldenCase, str, str]]:
    """Create all isolated (base_sha, head_sha) pairs in a single ``git fast-import`` call."""
    chunks: list[bytes] = []
    mark = 1

    def _emit_files(files: dict[str, str]) -> None:
        for rel_path, content in sorted(files.items()):
            norm_path = rel_path.replace("\\", "/").lstrip("/")
            raw = content.encode("utf-8")
            chunks.append(f"M 100644 inline {norm_path}\ndata {len(raw)}\n".encode("utf-8"))
            chunks.append(raw)
            chunks.append(b"\n")

    for idx, case in enumerate(cases):
        base_mark = mark
        head_mark = mark + 1
        mark += 2

        base_msg = f"base:{case.case_id}".encode("utf-8")
        chunks.append(
            f"commit refs/heads/bench/{idx:03d}-base\n"
            f"mark :{base_mark}\n"
            f"committer Prisk Bench <bench@prisk.local> 1700000000 +0000\n"
            f"data {len(base_msg)}\n".encode("utf-8")
        )
        chunks.append(base_msg + b"\n")
        _emit_files(case.base_files)
        chunks.append(b"\n")

        head_msg = f"head:{case.case_id}".encode("utf-8")
        chunks.append(
            f"commit refs/heads/bench/{idx:03d}-head\n"
            f"mark :{head_mark}\n"
            f"committer Prisk Bench <bench@prisk.local> 1700000001 +0000\n"
            f"data {len(head_msg)}\n".encode("utf-8")
        )
        chunks.append(head_msg + b"\n")
        chunks.append(f"from :{base_mark}\ndeleteall\n".encode("utf-8"))
        _emit_files(case.head_files)
        chunks.append(b"\n")

    chunks.append(b"done\n")
    _git(repo, "fast-import", "--quiet", "--done", stdin_bytes=b"".join(chunks))

    ref_output = _git(repo, "show-ref", "--heads")
    refs: dict[str, str] = {}
    for line in ref_output.splitlines():
        if not line.strip():
            continue
        sha, ref_name = line.strip().split(" ", 1)
        refs[ref_name] = sha

    prepared: list[tuple[GoldenCase, str, str]] = []
    for idx, case in enumerate(cases):
        base_sha = refs[f"refs/heads/bench/{idx:03d}-base"]
        head_sha = refs[f"refs/heads/bench/{idx:03d}-head"]
        prepared.append((case, base_sha, head_sha))
    return prepared


def _evaluate_prepared_case(repo: Path, case: GoldenCase, base_sha: str, head_sha: str) -> dict[str, Any]:
    config = case.config_override or {"preset": PRESET_BALANCED}
    report = analyze_branches(
        repo,
        base_sha,
        head_sha,
        project={"name": "golden-benchmark", "path": str(repo)},
        config=config,
        packs=case.packs or V2_1_BASELINE_PACKS,
        refresh=True,
    )
    outcome_map = {item["rule_id"]: item for item in report.get("rule_outcomes", [])}
    actual_outcome = outcome_map.get(case.rule_id, {})
    actual_state = str(actual_outcome.get("state") or "Missing")
    actual_reasons = sorted({
        str(r.get("reason") or "")
        for r in actual_outcome.get("reasons", [])
        if r.get("reason")
    })
    matching_findings = [
        item for item in report.get("findings", []) if item.get("rule_id") == case.rule_id
    ]
    score_basis = report.get("score_basis", {})
    actual_gk_lift = bool(score_basis.get("gatekeeper_lift"))
    actual_risk_level = str(report.get("risk_level") or "")

    errors: list[str] = []
    if actual_state != case.expected_state:
        errors.append(f"state mismatch: expected {case.expected_state}, got {actual_state} (reasons={actual_reasons})")
    if case.expected_state == "Hit":
        if not matching_findings:
            errors.append("expected at least one finding for Hit state")
        else:
            ev_list = matching_findings[0].get("evidence", [])
            if not ev_list:
                errors.append("Hit finding missing evidence entries")
            else:
                first_ev = ev_list[0]
                if not first_ev.get("path"):
                    errors.append("Hit evidence missing path")
    else:
        if matching_findings:
            errors.append(f"unexpected {len(matching_findings)} finding(s) for {case.expected_state} state")
    if case.expected_reasons:
        for reason in case.expected_reasons:
            if reason not in actual_reasons:
                errors.append(f"missing expected unanalyzed reason {reason!r} in {actual_reasons}")
    if case.expected_gatekeeper_lift is not None and actual_gk_lift != case.expected_gatekeeper_lift:
        errors.append(f"gatekeeper_lift mismatch: expected {case.expected_gatekeeper_lift}, got {actual_gk_lift}")
    if case.expected_risk_level is not None and actual_risk_level != case.expected_risk_level:
        errors.append(f"risk_level mismatch: expected {case.expected_risk_level}, got {actual_risk_level}")

    return {
        "case_id": case.case_id,
        "rule_id": case.rule_id,
        "rule_family": RULE_FAMILY_BY_ID[case.rule_id],
        "kind": case.kind,
        "description": case.description,
        "expected_state": case.expected_state,
        "actual_state": actual_state,
        "expected_reasons": list(case.expected_reasons),
        "actual_reasons": actual_reasons,
        "finding_count": len(matching_findings),
        "risk_level": actual_risk_level,
        "gatekeeper_lift": actual_gk_lift,
        "config_digest": report.get("config_snapshot", {}).get("config_digest"),
        "passed": len(errors) == 0,
        "errors": errors,
    }


def run_golden_benchmark(cases: list[GoldenCase] | None = None) -> dict[str, Any]:
    """Execute the full end-to-end closed-set golden benchmark suite."""
    selected = cases if cases is not None else build_golden_cases()
    started = time.perf_counter()
    tmp_root = Path(tempfile.mkdtemp(prefix="prisk-golden-bench-"))
    try:
        _git(tmp_root, "init")
        prepared = _bulk_import_commit_pairs(tmp_root, selected)
        max_workers = min(8, max(1, len(prepared)))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            results = list(
                pool.map(lambda item: _evaluate_prepared_case(tmp_root, item[0], item[1], item[2]), prepared)
            )
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    total = len(results)
    passed = sum(1 for item in results if item["passed"])
    failed = total - passed

    per_rule: list[dict[str, Any]] = []
    for rid in IMPLEMENTED_RESEARCH_RULE_IDS:
        rule_items = [item for item in results if item["rule_id"] == rid]
        by_kind = {item["kind"]: item for item in rule_items}
        per_rule.append({
            "rule_id": rid,
            "rule_family": RULE_FAMILY_BY_ID[rid],
            "cases": len(rule_items),
            "passed": sum(1 for item in rule_items if item["passed"]),
            "positive": by_kind["positive"]["passed"] if "positive" in by_kind else None,
            "negative": by_kind["negative"]["passed"] if "negative" in by_kind else None,
            "unanalyzed": by_kind["unanalyzed"]["passed"] if "unanalyzed" in by_kind else None,
            "unanalyzed_reasons": by_kind["unanalyzed"]["actual_reasons"] if "unanalyzed" in by_kind else [],
            "extra_kinds": [k for k in ("gatekeeper", "threshold") if k in by_kind],
            "all_passed": all(item["passed"] for item in rule_items) and len(rule_items) >= 3,
        })

    by_family: dict[str, dict[str, int]] = {}
    for family in ("code_smell", "backend_contract", "breaking_impact"):
        fam_items = [item for item in results if item["rule_family"] == family]
        by_family[family] = {
            "rules": sum(1 for r in per_rule if r["rule_family"] == family),
            "cases": len(fam_items),
            "passed": sum(1 for item in fam_items if item["passed"]),
        }

    return {
        "schema_version": BENCHMARK_SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pipeline": "analyze_branches (prisk.branch-report.v2)",
        "summary": {
            "rules_covered": len(per_rule),
            "total_cases": total,
            "passed_cases": passed,
            "failed_cases": failed,
            "pass_rate": round(passed / total, 4) if total else 0.0,
            "all_passed": failed == 0,
            "elapsed_ms": elapsed_ms,
        },
        "by_family": by_family,
        "per_rule": per_rule,
        "cases": results,
    }


def render_golden_benchmark_markdown(report: dict[str, Any]) -> str:
    """Render a readable Markdown report suitable for repository archive and thesis tables."""
    summary = report["summary"]
    lines: list[str] = [
        "# Prisk v1.4 端到端闭集黄金验证报告 (`golden-benchmark-report.md`)",
        "",
        "> 本报告由 `backend/.venv/Scripts/python.exe -m prisk.cli.eval_cli golden-bench` 自动运行生成，全部用例在独立临时 Git 仓库构造真实双提交差异并经完整 `analyze_branches()` 管线执行，可随时一键重跑复现。",
        "",
        "## 1. 总览",
        "",
        "| 指标 | 结果 |",
        "| :--- | :--- |",
        f"| Schema | `{report['schema_version']}` |",
        f"| 执行管线 | `{report['pipeline']}` |",
        f"| 生成时间 (UTC) | `{report['generated_at']}` |",
        f"| 覆盖研究规则数 | **{summary['rules_covered']}** 条（全量 `implemented` 研究规则） |",
        f"| 用例通过数 | **{summary['passed_cases']} / {summary['total_cases']}**（通过率 **{summary['pass_rate'] * 100:.1f}%**） |",
        f"| 失败用例数 | **{summary['failed_cases']}** |",
        f"| 总耗时 | `{summary['elapsed_ms']} ms` |",
        "",
        "## 2. 按规则阵营汇总",
        "",
        "| 规则阵营 | 规则数 | 用例数（含 Gatekeeper / 阈值专项） | 通过数 |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for family, stats in report["by_family"].items():
        lines.append(f"| `{family}` | {stats['rules']} | {stats['cases']} | {stats['passed']} / {stats['cases']} |")

    lines.extend([
        "",
        f"## 3. {summary['rules_covered']} 条活跃规则逐条闭集核验表",
        "",
        "| 规则 ID | 阵营 | 正例 (`Hit`) | 反例 (`NotFound`) | 退避 (`Unanalyzed`) | 实测退避原因码 | 专项校验 | 结论 |",
        "| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :---: |",
    ])
    for row in report["per_rule"]:
        pos = "PASS" if row["positive"] else "FAIL"
        neg = "PASS" if row["negative"] else "FAIL"
        una = "PASS" if row["unanalyzed"] else "FAIL"
        reasons = ", ".join(f"`{r}`" for r in row["unanalyzed_reasons"]) or "-"
        extras = ", ".join(row["extra_kinds"]) if row["extra_kinds"] else "-"
        verdict = "PASS" if row["all_passed"] else "FAIL"
        lines.append(
            f"| `{row['rule_id']}` | `{row['rule_family']}` | {pos} | {neg} | {una} | {reasons} | {extras} | **{verdict}** |"
        )

    specials = [c for c in report["cases"] if c["kind"] in ("gatekeeper", "threshold")]
    lines.extend([
        "",
        "## 4. Gatekeeper 一票抬升与可配阈值专项用例",
        "",
        "| 用例 ID | 规则 ID | 类型 | 预期状态 | 实测状态 | 风险等级 | Gatekeeper 抬升 | 结论 |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for item in specials:
        verdict = "PASS" if item["passed"] else "FAIL"
        lines.append(
            f"| `{item['case_id']}` | `{item['rule_id']}` | `{item['kind']}` | `{item['expected_state']}` | "
            f"`{item['actual_state']}` | `{item['risk_level']}` | `{item['gatekeeper_lift']}` | **{verdict}** |"
        )

    failures = [c for c in report["cases"] if not c["passed"]]
    if failures:
        lines.extend(["", "## 5. 失败明细", ""])
        for item in failures:
            lines.append(f"- `{item['case_id']}`: {'; '.join(item['errors'])}")

    lines.append("")
    return "\n".join(lines)
