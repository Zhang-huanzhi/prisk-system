"""Regression tests for Task 044 noise governance and blind-spot fixes."""

from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from prisk.services.analysis_cache import clear_analysis_cache
from prisk.services.analysis_service import analyze_branches
from tests.support import git, make_temp_dir


def _init_repo() -> tuple[Path, Path]:
    root = make_temp_dir("prisk-044-noise-")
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


def _findings(report: dict, rule_id: str) -> list[dict]:
    return [item for item in report["findings"] if item["rule_id"] == rule_id]


def _outcome(report: dict, rule_id: str) -> dict:
    return next(item for item in report["rule_outcomes"] if item["rule_id"] == rule_id)


class NoiseGovernanceTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def tearDown(self) -> None:
        clear_analysis_cache()

    def test_global_mutable_state_suppresses_django_declarative_containers_but_catches_real_state(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/migrations/0002_auto.py": "from django.db import migrations\n",
                "app/admin.py": "from django.contrib import admin\n",
                "app/urls.py": "urlpatterns = []\n",
                "app/settings.py": "INSTALLED_APPS = []\n",
                "tests/test_views.py": "DATA = []\n",
                "app/service.py": "LIMIT = 10\n",
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/migrations/0002_auto.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    dependencies = [('app', '0001_initial')]\n"
                    "    operations = []\n"
                ),
                "app/admin.py": (
                    "from django.contrib import admin\n\n"
                    "class OrderAdmin(admin.ModelAdmin):\n"
                    "    list_display = ['id', 'code']\n"
                    "    list_filter = ['status']\n"
                    "    class Meta:\n"
                    "        fields = ['id', 'code']\n"
                ),
                "app/urls.py": "urlpatterns = []\n__all__ = ['urlpatterns']\n",
                "app/settings.py": "INSTALLED_APPS = ['app']\nMIDDLEWARE = ['m1']\n",
                "tests/test_views.py": "DATA = [1, 2, 3]\nFIXTURE_MAP = {'a': 1}\n",
                "app/service.py": (
                    "LIMIT = 10\n"
                    "RUNTIME_CACHE = {}\n\n"
                    "class TokenStore:\n"
                    "    sessions = []\n\n"
                    "def reset():\n"
                    "    global RUNTIME_CACHE\n"
                    "    RUNTIME_CACHE = {}\n"
                ),
            },
            "head",
        )
        report = analyze_branches(repo, base, head, refresh=True)
        hits = _findings(report, "code.global_mutable_state")
        hit_paths = {item["evidence"][0]["path"] for item in hits}
        self.assertEqual(hit_paths, {"app/service.py"})
        self.assertEqual(len(hits), 3)

    def test_url_pattern_ignores_pure_additions_and_hits_removals_or_edits(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('items/', views.ItemView.as_view(), name='items'),\n"
                    "]\n"
                )
            },
            "base",
        )
        head_add = _commit_files(
            repo,
            {
                "app/urls.py": (
                    "from django.urls import path\n"
                    "from . import views\n\n"
                    "urlpatterns = [\n"
                    "    path('items/', views.ItemView.as_view(), name='items'),\n"
                    "    path('orders/', views.OrderView.as_view(), name='orders'),\n"
                    "]\n"
                )
            },
            "pure add",
        )
        report_add = analyze_branches(repo, base, head_add, refresh=True)
        self.assertEqual(_findings(report_add, "api.django_url_pattern_changed"), [])
        self.assertEqual(_outcome(report_add, "api.django_url_pattern_changed")["state"], "NotFound")

    def test_permission_policy_downgrade_hits_action_decorator_and_triggers_gatekeeper(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.decorators import action\n"
                    "from rest_framework.permissions import AllowAny, IsAuthenticated\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])\n"
                    "    def export(self, request, pk=None):\n"
                    "        return {}\n"
                )
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework import viewsets\n"
                    "from rest_framework.decorators import action\n"
                    "from rest_framework.permissions import AllowAny, IsAuthenticated\n\n"
                    "class ItemViewSet(viewsets.ModelViewSet):\n"
                    "    @action(detail=True, methods=['post'], permission_classes=[AllowAny])\n"
                    "    def export(self, request, pk=None):\n"
                    "        return {}\n"
                )
            },
            "head",
        )
        report = analyze_branches(repo, base, head, refresh=True)
        self.assertEqual(len(_findings(report, "auth.drf_permission_policy_downgrade")), 1)
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(report["risk_level"], "high")

    def test_permission_decorator_removed_hits_on_partial_file_edit(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework.decorators import permission_classes\n"
                    "from rest_framework.permissions import IsAuthenticated\n\n"
                    "def helper():\n"
                    "    return 1\n\n"
                    "@permission_classes([IsAuthenticated])\n"
                    "def secret_endpoint(request):\n"
                    "    return helper()\n"
                )
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "app/views.py": (
                    "from rest_framework.decorators import permission_classes\n"
                    "from rest_framework.permissions import IsAuthenticated\n\n"
                    "def helper():\n"
                    "    return 1\n\n"
                    "def secret_endpoint(request):\n"
                    "    return helper()\n"
                )
            },
            "remove decorator only",
        )
        report = analyze_branches(repo, base, head, refresh=True)
        self.assertEqual(len(_findings(report, "auth.drf_permission_decorator_removed")), 1)
        self.assertEqual(_outcome(report, "auth.drf_permission_decorator_removed")["state"], "Hit")

    def test_non_null_migration_excludes_auto_fields_and_auto_now_add(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(repo, {"app/migrations/0002_fields.py": "from django.db import migrations, models\n"}, "base")
        head = _commit_files(
            repo,
            {
                "app/migrations/0002_fields.py": (
                    "from django.db import migrations, models\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    operations = [\n"
                    "        migrations.AddField(model_name='item', name='created_at', field=models.DateTimeField(auto_now_add=True)),\n"
                    "        migrations.AddField(model_name='item', name='updated_at', field=models.DateTimeField(auto_now=True)),\n"
                    "        migrations.AddField(model_name='item', name='id', field=models.BigAutoField(primary_key=True)),\n"
                    "    ]\n"
                )
            },
            "head",
        )
        report = analyze_branches(repo, base, head, refresh=True)
        self.assertEqual(_findings(report, "data.django_non_null_constraint_tightened"), [])
        self.assertEqual(_outcome(report, "data.django_non_null_constraint_tightened")["state"], "NotFound")

    def test_custom_db_migrations_dir_and_django_tests_py_convergence(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "dojo/db_migrations/0172_cleanup.py": "from django.db import migrations\n",
                "app/users/tests.py": "from django.test import TestCase\n",
                "app/constants.py": "VERSION = 1\n",
                "app/urls.py": "from django.urls import path\n",
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "dojo/db_migrations/0172_cleanup.py": (
                    "from django.db import migrations\n\n"
                    "class Migration(migrations.Migration):\n"
                    "    dependencies = [('dojo', '0171_prev')]\n"
                    "    operations = [\n"
                    "        migrations.RemoveField(model_name='finding', name='legacy_col'),\n"
                    "    ]\n"
                ),
                "app/users/tests.py": (
                    "from django.test import TestCase\n"
                    "def create_user():\n"
                    "    return dict(password='custom12345')\n"
                ),
                "app/constants.py": (
                    "VERSION = 1\n"
                    "TREATMENT_CHOICES = [('a', 'Accept')]\n"
                    "SEVERITY_MAPPING = {'high': 'High'}\n"
                ),
                "app/urls.py": (
                    "from django.urls import path\n"
                    "apipatterns = []\n"
                    "report_api_urls = []\n"
                ),
            },
            "head",
        )
        report = analyze_branches(repo, base, head, refresh=True)
        # db_migrations/ recognized as migrations: triggers destructive migration, suppresses global_mutable_state
        self.assertEqual(len(_findings(report, "data.django_destructive_migration")), 1)
        self.assertEqual(_findings(report, "code.global_mutable_state"), [])
        # app/users/tests.py recognized as test file: suppresses hardcoded_secret
        self.assertEqual(_findings(report, "code.hardcoded_secret"), [])

    def test_pydantic_defaults_table_args_and_revisions_suppressed_in_global_mutable_state(self) -> None:
        root, repo = _init_repo()
        self.addCleanup(shutil.rmtree, root, True)
        base = _commit_files(
            repo,
            {
                "pyproject.toml": '[project]\nname="app"\ndependencies=["fastapi","pydantic","sqlalchemy","alembic"]\n',
                "app/models.py": "from pydantic import BaseModel\nclass BaseOut(BaseModel):\n    id: int\n",
            },
            "base",
        )
        head = _commit_files(
            repo,
            {
                "pyproject.toml": '[project]\nname="app"\ndependencies=["fastapi","pydantic","sqlalchemy","alembic"]\n',
                "app/models.py": (
                    "from pydantic import BaseModel\n"
                    "class BaseOut(BaseModel):\n"
                    "    id: int\n"
                    "    tags: list[str] = []\n"
                ),
                "app/messaging/strings.py": "REMIND_AGAIN_OPTIONS = [{'label': '1h'}]\n",
                "app/database/revisions/tenant/versions/0001_rev.py": (
                    "class TempModel:\n"
                    "    __table_args__ = {'schema': 'tenant'}\n"
                ),
            },
            "head",
        )
        report = analyze_branches(repo, base, head, refresh=True)
        self.assertEqual(_findings(report, "code.global_mutable_state"), [])


if __name__ == "__main__":
    unittest.main()
