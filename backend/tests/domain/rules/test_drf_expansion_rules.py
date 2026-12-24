"""Comprehensive unit & zero-config cross-file tests for all 12 Task 044 expansion rules."""

from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from prisk.services.analysis_cache import clear_analysis_cache
from prisk.services.analysis_service import analyze_branches
from tests.support import git, make_temp_dir


def _init_repo() -> tuple[Path, Path]:
    root = make_temp_dir("prisk-044-exp-")
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "Prisk Test")
    git(repo, "config", "user.email", "prisk@example.invalid")
    return root, repo


def _commit_files(repo: Path, files: dict[str, str], message: str) -> str:
    for rel, content in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        git(repo, "add", rel)
    git(repo, "commit", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def _analyze(
    repo: Path,
    base: str,
    head: str,
    *,
    config: dict | None = None,
    packs: tuple[str, ...] | None = None,
) -> dict:
    return analyze_branches(repo, base, head, config=config, packs=packs, refresh=True)


def _rule_findings(report: dict, rule_id: str) -> list[dict]:
    return [item for item in report["findings"] if item["rule_id"] == rule_id]


def _rule_outcome(report: dict, rule_id: str) -> dict:
    return next(item for item in report["rule_outcomes"] if item["rule_id"] == rule_id)


class DRFSerializerAndViewExpansionTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def tearDown(self) -> None:
        clear_analysis_cache()

    def test_serializer_fields_all_and_empty_exclude_with_zero_config_base(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "core/serializers.py": (
                    "from rest_framework.serializers import ModelSerializer\n\n"
                    "class BaseAppSerializer(ModelSerializer):\n"
                    "    pass\n"
                ),
                "users/serializers.py": (
                    "from core.serializers import BaseAppSerializer\n\n"
                    "class ProfileSerializer(BaseAppSerializer):\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'name')\n"
                ),
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "users/serializers.py": (
                    "from core.serializers import BaseAppSerializer\n\n"
                    "class ProfileSerializer(BaseAppSerializer):\n"
                    "    class Meta:\n"
                    "        fields = '__all__'\n\n"
                    "class AuditSerializer(BaseAppSerializer):\n"
                    "    class Meta:\n"
                    "        exclude = []\n\n"
                    "class ReadOnlyAllSerializer(BaseAppSerializer):\n"
                    "    class Meta:\n"
                    "        fields = '__all__'\n"
                    "        read_only_fields = '__all__'\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "api.drf_serializer_fields_all_exposed")
        self.assertEqual(len(hits), 2)
        forms = {h["evidence"][0]["exposure_form"] for h in hits}
        self.assertEqual(forms, {"fields_all", "empty_exclude"})

    def test_serializer_readonly_relaxed_across_all_three_surfaces(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class UserSerializer(serializers.ModelSerializer):\n"
                    "    is_staff = serializers.BooleanField(read_only=True)\n\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'is_staff', 'role', 'balance')\n"
                    "        read_only_fields = ('id', 'role')\n"
                    "        extra_kwargs = {'balance': {'read_only': True}}\n"
                ),
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class UserSerializer(serializers.ModelSerializer):\n"
                    "    is_staff = serializers.BooleanField(read_only=False)\n\n"
                    "    class Meta:\n"
                    "        fields = ('id', 'is_staff', 'role', 'balance')\n"
                    "        read_only_fields = ('id',)\n"
                    "        extra_kwargs = {'balance': {'read_only': False}}\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "auth.drf_serializer_readonly_relaxed")
        surfaces = {h["evidence"][0]["relaxation_surface"] for h in hits}
        self.assertEqual(surfaces, {"field_kwarg", "meta_read_only_fields", "meta_extra_kwargs"})

    def test_authentication_and_throttle_bypass_on_decorator_and_action(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.decorators import action, authentication_classes, throttle_classes\n"
                ),
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.decorators import action, authentication_classes, throttle_classes\n\n"
                    "@authentication_classes([])\n"
                    "@throttle_classes(())\n"
                    "def webhook(request):\n"
                    "    return {}\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    @action(detail=False, methods=['post'], authentication_classes=[], throttle_classes=[])\n"
                    "    def callback(self, request):\n"
                    "        return {}\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        self.assertEqual(len(_rule_findings(report, "auth.drf_authentication_bypassed")), 2)
        self.assertEqual(len(_rule_findings(report, "auth.drf_throttle_bypassed")), 2)

    def test_serializer_inherently_readonly_fields_and_test_file_auth_bypass_suppressed(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class FindingSerializer(serializers.ModelSerializer):\n"
                    "    accepted_risks = serializers.PrimaryKeyRelatedField(many=True, read_only=True)\n"
                    "    owner_name = serializers.CharField(read_only=True)\n"
                ),
                "unittests/test_deprecations.py": "from rest_framework.views import APIView\n",
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/serializers.py": (
                    "from rest_framework import serializers\n\n"
                    "class FindingSerializer(serializers.ModelSerializer):\n"
                    "    accepted_risks = serializers.SerializerMethodField()\n"
                    "    owner_name = serializers.ReadOnlyField(source='owner.name')\n"
                ),
                "unittests/test_deprecations.py": (
                    "from rest_framework.views import APIView\n\n"
                    "class DummyDeprecatedView(APIView):\n"
                    "    authentication_classes = ()\n"
                    "    throttle_classes = []\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        self.assertEqual(_rule_findings(report, "auth.drf_serializer_readonly_relaxed"), [])
        self.assertEqual(_rule_outcome(report, "auth.drf_serializer_readonly_relaxed")["state"], "NotFound")
        self.assertEqual(_rule_findings(report, "auth.drf_authentication_bypassed"), [])
        self.assertEqual(_rule_findings(report, "auth.drf_throttle_bypassed"), [])

    def test_pagination_disabled_hits_list_view_and_skips_retrieve_view(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework import generics\n\n"
                    "class OrderListView(generics.ListCreateAPIView):\n"
                    "    pass\n\n"
                    "class OrderDetailView(generics.RetrieveAPIView):\n"
                    "    pass\n"
                ),
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework import generics\n\n"
                    "class OrderListView(generics.ListCreateAPIView):\n"
                    "    pagination_class = None\n\n"
                    "class OrderDetailView(generics.RetrieveAPIView):\n"
                    "    pagination_class = None\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "api.drf_pagination_disabled")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["evidence"][0]["class_name"], "OrderListView")


class DRFGlobalConfigAndMigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def tearDown(self) -> None:
        clear_analysis_cache()

    def test_drf_global_settings_subscript_and_cors_do_not_trigger_gatekeeper(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',\n"
                    "    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.UserRateThrottle'],\n"
                    "}\n"
                    "CORS_ALLOW_ALL_ORIGINS = False\n"
                ),
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "config/settings.py": (
                    "REST_FRAMEWORK = {\n"
                    "    'DEFAULT_PAGINATION_CLASS': None,\n"
                    "    'DEFAULT_THROTTLE_CLASSES': [],\n"
                    "}\n"
                    "REST_FRAMEWORK['DEFAULT_AUTHENTICATION_CLASSES'] = []\n"
                    "CORS_ALLOW_ALL_ORIGINS = True\n"
                ),
            },
            "head",
        )
        low_cfg = {
            "enabled_rules": ["config.drf_global_settings_weakened", "code.bare_exception"],
            "rule_weights": {"config.drf_global_settings_weakened": 1, "code.bare_exception": 5},
            "thresholds": {"medium": 30, "high": 65},
        }
        report = _analyze(repo, base, head, config=low_cfg, packs=("django",))
        hits = _rule_findings(report, "config.drf_global_settings_weakened")
        self.assertEqual(len(hits), 4)
        self.assertFalse(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(report["risk_level"], "low")

    def test_irreversible_runsql_and_squashed_skip(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/migrations/0004_sql.py": "from django.db import migrations\n",
                "app/migrations/0001_squashed_0003.py": "from django.db import migrations\n",
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/migrations/0004_sql.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.RunSQL('UPDATE t SET x = 1'),\n"
                    "        migrations.RunSQL('UPDATE t SET y = 1', reverse_sql=migrations.RunSQL.noop),\n"
                    "    ]\n"
                ),
                "app/migrations/0001_squashed_0003.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    replaces = [('app', '0001_initial')]\n"
                    "    operations = [migrations.RunSQL('UPDATE t SET z = 1')]\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "data.django_irreversible_migration")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["evidence"][0]["missing_parameter"], "reverse_sql")

    def test_unique_constraint_on_existing_model_and_alter_unique_together(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Device(models.Model):\n"
                    "    serial = models.CharField(max_length=64)\n"
                ),
                "app/migrations/0005_ut.py": "from django.db import migrations\n",
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Device(models.Model):\n"
                    "    serial = models.CharField(max_length=64, unique=True)\n"
                ),
                "app/migrations/0005_ut.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.AlterUniqueTogether(name='device', unique_together={('serial', 'site')}),\n"
                    "    ]\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "data.django_unique_constraint_added")
        self.assertEqual(len(hits), 2)

    def test_cascade_delete_skips_brand_new_fk_and_hits_downgrade(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Invoice(models.Model):\n"
                    "    account = models.ForeignKey('Account', on_delete=models.SET_NULL, null=True)\n"
                ),
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/models.py": (
                    "from django.db import models\n\n"
                    "class Invoice(models.Model):\n"
                    "    account = models.ForeignKey('Account', on_delete=models.CASCADE, null=True)\n"
                    "    batch = models.ForeignKey('Batch', on_delete=models.CASCADE)\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "data.django_cascade_delete_introduced")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["evidence"][0]["field_name"], "Invoice.account")


class CodeSecurityExpansionTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def tearDown(self) -> None:
        clear_analysis_cache()

    def test_http_timeout_distinguishes_requests_httpx_and_urllib(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(repo, {"app/net.py": "import requests, httpx, urllib.request\n"}, "base")
        head = _commit_files(
            repo,
            {
                "app/net.py": (
                    "import requests, httpx, urllib.request\n\n"
                    "def run(url):\n"
                    "    requests.get(url)\n"
                    "    requests.post(url, timeout=None)\n"
                    "    httpx.get(url)\n"
                    "    httpx.post(url, timeout=None)\n"
                    "    urllib.request.urlopen(url)\n"
                    "    urllib.request.urlopen(url, None, 5)\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "code.http_request_without_timeout")
        self.assertEqual(len(hits), 4)

    def test_tls_verification_all_forms_and_test_exclusion(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {"app/tls.py": "import ssl, httpx\n", "tests/test_tls.py": "import requests\n"},
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/tls.py": (
                    "import ssl, httpx\n\n"
                    "def insecure(url):\n"
                    "    httpx.Client(verify=False)\n"
                    "    ctx = ssl._create_unverified_context()\n"
                    "    ctx.check_hostname = False\n"
                    "    ctx.verify_mode = ssl.CERT_NONE\n"
                ),
                "tests/test_tls.py": (
                    "import requests\n\n"
                    "def test_ok():\n"
                    "    requests.get('https://localhost', verify=False)\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "code.tls_verification_disabled")
        forms = {h["evidence"][0]["tls_form"] for h in hits}
        self.assertEqual(forms, {"verify_false", "unverified_context", "check_hostname_false", "cert_none"})

    def test_unsafe_subprocess_and_deserialization_variants(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(repo, {"app/ops.py": "import os, pickle, yaml\n"}, "base")
        head = _commit_files(
            repo,
            {
                "app/ops.py": (
                    "import os, pickle, yaml\n\n"
                    "def danger(cmd, blob, text):\n"
                    "    os.system(cmd)\n"
                    "    pickle.loads(blob)\n"
                    "    yaml.load(text)\n"
                    "    yaml.load(text, Loader=yaml.FullLoader)\n"
                    "    yaml.load(text, Loader=yaml.SafeLoader)\n"
                ),
            },
            "head",
        )
        report = _analyze(repo, base, head, packs=("drf",))
        hits = _rule_findings(report, "code.unsafe_subprocess_or_deserialization")
        self.assertEqual(len(hits), 4)
        self.assertEqual(_rule_outcome(report, "code.unsafe_subprocess_or_deserialization")["state"], "Hit")


if __name__ == "__main__":
    unittest.main()
