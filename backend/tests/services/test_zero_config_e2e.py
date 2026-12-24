"""End-to-end Git repository tests for zero-config DRF base resolution and optional .prisk.toml."""

from __future__ import annotations

import shutil
import unittest

from prisk.services.analysis_cache import AnalysisSnapshotCache
from prisk.services.analysis_service import analyze_branches
from tests.support import git, make_temp_dir


class ZeroConfigBranchAnalysisE2ETests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = make_temp_dir("prisk-zero-cfg-e2e-")
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")

    def tearDown(self) -> None:
        shutil.rmtree(self.repo, ignore_errors=True)

    def _outcome_map(self, report: dict) -> dict[str, dict]:
        return {item["rule_id"]: item for item in report.get("rule_outcomes", [])}

    def test_zero_config_resolves_multi_level_custom_drf_bases_across_files(self) -> None:
        # Build a realistic DRF project with nested custom base classes and NO .prisk.toml
        (self.repo / "src" / "core" / "api").mkdir(parents=True)
        (self.repo / "src" / "core" / "__init__.py").write_text("", encoding="utf-8")
        (self.repo / "src" / "core" / "models.py").write_text(
            "from django.db import models\n"
            "class AuditBaseModel(models.Model):\n"
            "    class Meta:\n"
            "        abstract = True\n",
            encoding="utf-8",
        )
        (self.repo / "src" / "core" / "api" / "base.py").write_text(
            "from rest_framework.viewsets import ModelViewSet\n"
            "from rest_framework.serializers import ModelSerializer\n"
            "from rest_framework.generics import ListCreateAPIView\n"
            "\n"
            "class TenantModelViewSet(ModelViewSet):\n"
            "    pass\n"
            "\n"
            "class BaseResourceSerializer(ModelSerializer):\n"
            "    pass\n"
            "\n"
            "class TenantListCreateView(ListCreateAPIView):\n"
            "    pass\n",
            encoding="utf-8",
        )
        (self.repo / "src" / "core" / "api" / "__init__.py").write_text(
            "from .base import TenantModelViewSet, BaseResourceSerializer, TenantListCreateView\n",
            encoding="utf-8",
        )

        (self.repo / "src" / "inventory").mkdir(parents=True)
        (self.repo / "src" / "inventory" / "models.py").write_text(
            "from django.db import models\n"
            "from core.models import AuditBaseModel\n"
            "\n"
            "class Asset(AuditBaseModel):\n"
            "    old_code = models.CharField(max_length=32)\n",
            encoding="utf-8",
        )
        (self.repo / "src" / "inventory" / "views.py").write_text(
            "from rest_framework.decorators import action\n"
            "from rest_framework import serializers\n"
            "from core.api import TenantModelViewSet, BaseResourceSerializer, TenantListCreateView\n"
            "\n"
            "class AssetSerializer(BaseResourceSerializer):\n"
            "    name = serializers.CharField(required=True)\n"
            "\n"
            "class AssetViewSet(TenantModelViewSet):\n"
            "    def get_queryset(self):\n"
            "        return Asset.objects.filter(active=True)\n"
            "\n"
            "class AssetGenericListView(TenantListCreateView):\n"
            "    def get_queryset(self):\n"
            "        return Asset.objects.filter(active=True)\n",
            encoding="utf-8",
        )

        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "base")
        git(self.repo, "checkout", "-b", "feature/drf-changes")

        # Introduce changes across Model, Serializer, ViewSet, and GenericAPIView subclasses
        (self.repo / "src" / "inventory" / "models.py").write_text(
            "from django.db import models\n"
            "from core.models import AuditBaseModel\n"
            "\n"
            "class Asset(AuditBaseModel):\n"
            "    asset_code = models.CharField(max_length=32)\n",
            encoding="utf-8",
        )
        (self.repo / "src" / "inventory" / "views.py").write_text(
            "from rest_framework.decorators import action\n"
            "from rest_framework import serializers\n"
            "from core.api import TenantModelViewSet, BaseResourceSerializer, TenantListCreateView\n"
            "\n"
            "class AssetSerializer(BaseResourceSerializer):\n"
            "    name = serializers.CharField(required=True)\n"
            "    serial = serializers.CharField(required=True)\n"
            "\n"
            "class AssetViewSet(TenantModelViewSet):\n"
            "    @action(detail=True, methods=['post'])\n"
            "    def archive(self, request, pk=None):\n"
            "        return None\n"
            "\n"
            "    def get_queryset(self):\n"
            "        return Asset.objects.all()\n"
            "\n"
            "class AssetGenericListView(TenantListCreateView):\n"
            "    def get_queryset(self):\n"
            "        return Asset.objects.all()\n",
            encoding="utf-8",
        )
        git(self.repo, "commit", "-am", "feature")

        cache = AnalysisSnapshotCache()
        report = analyze_branches(self.repo, "main", "feature/drf-changes", cache=cache)
        outcomes = self._outcome_map(report)

        self.assertEqual(outcomes["api.drf_public_parameter_added"]["state"], "Hit")
        self.assertEqual(outcomes["api.drf_viewset_action_changed"]["state"], "Hit")
        self.assertEqual(outcomes["auth.drf_queryset_scope_tighten_bypassed"]["state"], "Hit")
        self.assertEqual(outcomes["data.django_field_rename_without_db_column"]["state"], "Hit")

        # Both TenantModelViewSet and TenantListCreateView (GenericAPIView family) should produce queryset findings
        qs_findings = [
            f for f in report["findings"]
            if f["rule_id"] == "auth.drf_queryset_scope_tighten_bypassed"
        ]
        self.assertEqual(len(qs_findings), 2)

        fw_res = report["summary"]["framework_resolution"]
        self.assertEqual(fw_res["config_source"], "none")
        self.assertGreaterEqual(fw_res["auto_resolved"], 4)
        self.assertEqual(fw_res["unresolved"], 0)

    def test_third_party_base_unanalyzed_until_optional_prisk_toml_added_and_cache_isolated(self) -> None:
        (self.repo / "app").mkdir()
        (self.repo / "app" / "views.py").write_text(
            "from vendor_drf_sdk import VendorModelViewSet\n"
            "\n"
            "class OrderViewSet(VendorModelViewSet):\n"
            "    def get_queryset(self):\n"
            "        return Order.objects.filter(owner=self.request.user)\n",
            encoding="utf-8",
        )
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "base")
        git(self.repo, "checkout", "-b", "feature/vendor-qs")

        (self.repo / "app" / "views.py").write_text(
            "from vendor_drf_sdk import VendorModelViewSet\n"
            "\n"
            "class OrderViewSet(VendorModelViewSet):\n"
            "    def get_queryset(self):\n"
            "        return Order.objects.all()\n",
            encoding="utf-8",
        )
        git(self.repo, "commit", "-am", "feature")

        cache = AnalysisSnapshotCache()

        # 1. Zero-config run with DRF pack active: external package base stays honestly Unanalyzed (no suffix guessing)
        report_zero = analyze_branches(self.repo, "main", "feature/vendor-qs", packs=("drf",), cache=cache)
        outcomes_zero = self._outcome_map(report_zero)
        self.assertEqual(outcomes_zero["auth.drf_queryset_scope_tighten_bypassed"]["state"], "Unanalyzed")
        reasons = [r["reason"] for r in outcomes_zero["auth.drf_queryset_scope_tighten_bypassed"]["reasons"]]
        self.assertIn("missing_framework_context", reasons)
        self.assertEqual(report_zero["summary"]["framework_resolution"]["config_source"], "none")
        self.assertIn("VendorModelViewSet", report_zero["summary"]["framework_resolution"]["unresolved_bases"])

        # 2. Add optional .prisk.toml in workspace -> cache key changes automatically -> rule hits
        (self.repo / ".prisk.toml").write_text(
            '[framework.base_mappings]\nVendorModelViewSet = "ModelViewSet"\n',
            encoding="utf-8",
        )
        report_cfg = analyze_branches(self.repo, "main", "feature/vendor-qs", packs=("drf",), cache=cache)
        self.assertFalse(report_cfg["snapshot_meta"]["cache_hit"])
        outcomes_cfg = self._outcome_map(report_cfg)
        self.assertEqual(outcomes_cfg["auth.drf_queryset_scope_tighten_bypassed"]["state"], "Hit")
        self.assertEqual(report_cfg["summary"]["framework_resolution"]["config_source"], "workspace:.prisk.toml")
        self.assertEqual(report_cfg["summary"]["framework_resolution"]["project_configured"], 1)
        self.assertEqual(report_cfg["summary"]["framework_resolution"]["unresolved"], 0)


if __name__ == "__main__":
    unittest.main()
