"""End-to-end closed-set golden benchmark suite for all 24 implemented Prisk rules.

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

from ..domain.config import PRESET_BALANCED
from .branch_analysis import analyze_branches

BENCHMARK_SCHEMA_VERSION = "prisk.golden-benchmark.v1"

RULE_FAMILY_BY_ID: dict[str, str] = {
    # code_smell (9)
    "code.swallowed_exception": "code_smell",
    "code.bare_exception": "code_smell",
    "code.dynamic_execution": "code_smell",
    "code.hardcoded_secret": "code_smell",
    "code.unmanaged_open": "code_smell",
    "code.deep_control_flow": "code_smell",
    "code.global_mutable_state": "code_smell",
    "code.assert_in_production": "code_smell",
    "code.mutable_default_argument": "code_smell",
    # backend_contract (11)
    "api.drf_public_parameter_added": "backend_contract",
    "api.drf_public_parameter_removed": "backend_contract",
    "api.django_url_pattern_changed": "backend_contract",
    "api.drf_viewset_action_changed": "backend_contract",
    "auth.drf_permission_decorator_removed": "backend_contract",
    "auth.drf_permission_policy_downgrade": "backend_contract",
    "data.django_raw_sql_execution": "backend_contract",
    "config.django_sensitive_settings_changed": "backend_contract",
    "auth.django_csrf_exempt_added": "backend_contract",
    "auth.drf_queryset_scope_tighten_bypassed": "backend_contract",
    "data.django_signal_receiver_leak": "backend_contract",
    # breaking_impact (4)
    "workflow.test_collaboration_gap": "breaking_impact",
    "data.django_destructive_migration": "breaking_impact",
    "data.django_non_null_constraint_tightened": "breaking_impact",
    "data.django_field_rename_without_db_column": "breaking_impact",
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
        "test_collaboration_enabled": False,
        "test_collaboration_weight": 0,
        "thresholds": {"medium": 30, "high": 65},
    }


def build_golden_cases() -> list[GoldenCase]:
    """Return the complete closed-set golden benchmark covering all 24 implemented rules."""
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
            expected_reasons=("unsupported_stage04_details",),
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
            expected_reasons=("unsupported_stage04_details",),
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
            expected_reasons=("unsupported_stage04_details",),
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
            expected_reasons=("unsupported_stage04_details",),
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
            expected_reasons=("unsupported_stage04_details",),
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
    config = case.config_override or {
        "preset": PRESET_BALANCED,
        "enabled_rules": list(IMPLEMENTED_RESEARCH_RULE_IDS),
    }
    report = analyze_branches(
        repo,
        base_sha,
        head_sha,
        project={"name": "golden-benchmark", "path": str(repo)},
        config=config,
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
        "pipeline": "analyze_branches (stage08.branch-report.v1)",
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
        "## 3. 24 条研究规则逐条闭集核验表",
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
