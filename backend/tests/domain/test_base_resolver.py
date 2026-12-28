"""Unit tests for native DRF/Django base sets and zero-config static base resolver."""

from __future__ import annotations

import ast
import unittest

from prisk.domain.ast import (
    BaseResolutionEngine,
    FrameworkConfig,
    NATIVE_FRAMEWORK_BASES,
    NATIVE_GENERIC_VIEW_BASES,
    NATIVE_MODEL_BASES,
    NATIVE_QUERYSET_VIEW_BASES,
    NATIVE_SERIALIZER_BASES,
    NATIVE_VIEWSET_BASES,
    parse_python_source,
)
from prisk.domain.ports import SourceAccessError


class _MemoryRepo:
    def __init__(self, files: dict[str, str]) -> None:
        self.files = dict(files)
        self.calls: list[str] = []

    def load(self, sha: str, rel_path: str) -> str:
        self.calls.append(rel_path)
        if rel_path not in self.files:
            raise SourceAccessError(f"missing {sha}:{rel_path}")
        return self.files[rel_path]


def _parse_and_resolve(
    files: dict[str, str],
    target_path: str,
    *,
    framework_config: FrameworkConfig | None = None,
) -> tuple[dict[str, dict], _MemoryRepo]:
    repo = _MemoryRepo(files)
    engine = BaseResolutionEngine(
        source_loader=repo.load,
        sha="head123",
        framework_config=framework_config,
    )
    parsed = parse_python_source(files[target_path], target_path, "head", base_resolver=engine)
    by_name = {
        node["qualified_name"]: node["details"]
        for node in parsed["nodes"]
        if node["kind"] == "class"
    }
    return by_name, repo


class NativeBaseClosureTests(unittest.TestCase):
    def test_native_drf_and_django_sets_cover_expected_classes(self) -> None:
        for name in ("BaseSerializer", "Serializer", "ModelSerializer", "HyperlinkedModelSerializer", "ListSerializer"):
            self.assertIn(name, NATIVE_SERIALIZER_BASES)
        for name in ("ViewSetMixin", "ViewSet", "GenericViewSet", "ModelViewSet", "ReadOnlyModelViewSet"):
            self.assertIn(name, NATIVE_VIEWSET_BASES)
        for name in (
            "GenericAPIView",
            "ListAPIView",
            "CreateAPIView",
            "RetrieveAPIView",
            "UpdateAPIView",
            "DestroyAPIView",
            "ListCreateAPIView",
            "RetrieveUpdateAPIView",
            "RetrieveDestroyAPIView",
            "RetrieveUpdateDestroyAPIView",
        ):
            self.assertIn(name, NATIVE_GENERIC_VIEW_BASES)
            self.assertIn(name, NATIVE_QUERYSET_VIEW_BASES)
        for name in ("Model", "AbstractBaseUser", "AbstractUser"):
            self.assertIn(name, NATIVE_MODEL_BASES)
        self.assertIn("APIView", NATIVE_FRAMEWORK_BASES)
        self.assertNotIn("APIView", NATIVE_QUERYSET_VIEW_BASES)
        self.assertNotIn("NetBoxModelViewSet", NATIVE_FRAMEWORK_BASES)
        self.assertNotIn("PrimaryModelSerializer", NATIVE_FRAMEWORK_BASES)
        self.assertNotIn("NetBoxModel", NATIVE_FRAMEWORK_BASES)


class ZeroConfigBaseResolverTests(unittest.TestCase):
    def test_same_file_import_aliases_and_multi_level_inheritance(self) -> None:
        src = """
from rest_framework.viewsets import ModelViewSet as DRFBaseVS
from rest_framework import generics as drf_generics
from rest_framework.serializers import HyperlinkedModelSerializer as HMS

class ProjectBaseViewSet(DRFBaseVS):
    pass

class TenantViewSet(ProjectBaseViewSet):
    pass

class DeviceListView(drf_generics.ListCreateAPIView):
    pass

class DeviceHyperSerializer(HMS):
    pass

class PlainHelper(object):
    pass

class ChildHelper(PlainHelper):
    pass
"""
        parsed = parse_python_source(src, "app/api/views.py", "head")
        by_name = {
            node["name"]: node["details"]
            for node in parsed["nodes"]
            if node["kind"] == "class"
        }
        self.assertEqual(by_name["TenantViewSet"]["native_or_mapped_bases"], ["ModelViewSet"])
        self.assertEqual(by_name["TenantViewSet"]["resolved_bases"][0]["status"], "auto_resolved")
        self.assertEqual(by_name["DeviceListView"]["native_or_mapped_bases"], ["ListCreateAPIView"])
        self.assertEqual(by_name["DeviceListView"]["resolved_bases"][0]["status"], "native")
        self.assertEqual(by_name["DeviceHyperSerializer"]["native_or_mapped_bases"], ["HyperlinkedModelSerializer"])
        self.assertEqual(by_name["ChildHelper"]["native_or_mapped_bases"], [])
        self.assertEqual(by_name["ChildHelper"]["unlisted_last_segments"], [])
        self.assertEqual(by_name["ChildHelper"]["resolved_bases"][0]["status"], "non_framework")

    def test_cross_file_netbox_style_reexport_and_auto_source_root(self) -> None:
        files = {
            "netbox/netbox/api/viewsets/model.py": (
                "from rest_framework.viewsets import ModelViewSet\n"
                "class NetBoxModelViewSet(ModelViewSet):\n"
                "    pass\n"
            ),
            "netbox/netbox/api/viewsets/__init__.py": (
                "from .model import NetBoxModelViewSet\n"
            ),
            "netbox/netbox/api/serializers/primary.py": (
                "from rest_framework import serializers\n"
                "class PrimaryModelSerializer(serializers.ModelSerializer):\n"
                "    pass\n"
            ),
            "netbox/netbox/models/__init__.py": (
                "from django.db import models\n"
                "class NetBoxModel(models.Model):\n"
                "    class Meta:\n"
                "        abstract = True\n"
            ),
            "netbox/dcim/api/views.py": (
                "from netbox.api.viewsets import NetBoxModelViewSet\n"
                "from netbox.api.serializers.primary import PrimaryModelSerializer\n"
                "from netbox.models import NetBoxModel\n"
                "\n"
                "class DeviceViewSet(NetBoxModelViewSet):\n"
                "    pass\n"
                "\n"
                "class DeviceSerializer(PrimaryModelSerializer):\n"
                "    pass\n"
                "\n"
                "class Device(NetBoxModel):\n"
                "    pass\n"
            ),
        }
        classes, _ = _parse_and_resolve(files, "netbox/dcim/api/views.py")
        self.assertEqual(classes["DeviceViewSet"]["native_or_mapped_bases"], ["ModelViewSet"])
        self.assertEqual(classes["DeviceViewSet"]["resolved_bases"][0]["status"], "auto_resolved")
        self.assertEqual(classes["DeviceViewSet"]["unlisted_last_segments"], [])

        self.assertEqual(classes["DeviceSerializer"]["native_or_mapped_bases"], ["ModelSerializer"])
        self.assertEqual(classes["DeviceSerializer"]["resolved_bases"][0]["status"], "auto_resolved")

        self.assertEqual(classes["Device"]["native_or_mapped_bases"], ["Model"])
        self.assertEqual(classes["Device"]["resolved_bases"][0]["status"], "auto_resolved")

    def test_relative_import_and_dotted_module_access(self) -> None:
        files = {
            "backend/core/base_views.py": (
                "from rest_framework.generics import GenericAPIView\n"
                "class AuditedGenericView(GenericAPIView):\n"
                "    pass\n"
            ),
            "backend/core/__init__.py": "",
            "backend/orders/views.py": (
                "from ..core import base_views\n"
                "class OrderView(base_views.AuditedGenericView):\n"
                "    pass\n"
            ),
        }
        classes, _ = _parse_and_resolve(files, "backend/orders/views.py")
        self.assertEqual(classes["OrderView"]["native_or_mapped_bases"], ["GenericAPIView"])
        self.assertEqual(classes["OrderView"]["resolved_bases"][0]["status"], "auto_resolved")

    def test_never_guesses_from_suffix_on_external_or_wildcard_bases(self) -> None:
        files = {
            "app/views.py": (
                "from third_party_sdk.api import MagicModelViewSet\n"
                "from some_pkg.helpers import *\n"
                "\n"
                "class ExternalVS(MagicModelViewSet):\n"
                "    pass\n"
                "\n"
                "class WildcardSerializer(UnknownModelSerializer):\n"
                "    pass\n"
            ),
        }
        classes, _ = _parse_and_resolve(files, "app/views.py")
        self.assertEqual(classes["ExternalVS"]["native_or_mapped_bases"], [])
        self.assertEqual(classes["ExternalVS"]["unlisted_last_segments"], ["MagicModelViewSet"])
        self.assertEqual(classes["ExternalVS"]["resolved_bases"][0]["detail"], "external_module")

        self.assertEqual(classes["WildcardSerializer"]["native_or_mapped_bases"], [])
        self.assertEqual(classes["WildcardSerializer"]["unlisted_last_segments"], ["UnknownModelSerializer"])
        self.assertEqual(classes["WildcardSerializer"]["resolved_bases"][0]["detail"], "wildcard_import")

    def test_cycle_detection_and_max_depth_limit(self) -> None:
        files = {
            "app/a.py": (
                "from .b import BaseB\n"
                "class BaseA(BaseB):\n"
                "    pass\n"
            ),
            "app/b.py": (
                "from .a import BaseA\n"
                "class BaseB(BaseA):\n"
                "    pass\n"
            ),
            "app/deep.py": (
                "from rest_framework.viewsets import ModelViewSet\n"
                "class L0(ModelViewSet): pass\n"
                "class L1(L0): pass\n"
                "class L2(L1): pass\n"
                "class L3(L2): pass\n"
                "class L4(L3): pass\n"
            ),
        }
        cycle_classes, _ = _parse_and_resolve(files, "app/a.py")
        self.assertEqual(cycle_classes["BaseA"]["native_or_mapped_bases"], [])
        self.assertEqual(cycle_classes["BaseA"]["unlisted_last_segments"], ["BaseB"])
        self.assertEqual(cycle_classes["BaseA"]["resolved_bases"][0]["detail"], "cycle_detected")

        shallow_cfg = FrameworkConfig(max_depth=2)
        deep_classes, _ = _parse_and_resolve(files, "app/deep.py", framework_config=shallow_cfg)
        self.assertEqual(deep_classes["L2"]["native_or_mapped_bases"], ["ModelViewSet"])
        self.assertEqual(deep_classes["L4"]["native_or_mapped_bases"], [])
        self.assertEqual(deep_classes["L4"]["resolved_bases"][0]["detail"], "max_depth_exceeded")

    def test_project_config_resolves_third_party_base(self) -> None:
        files = {
            "app/views.py": (
                "from vendor_sdk import VendorModelViewSet\n"
                "class LocalVendorVS(VendorModelViewSet):\n"
                "    pass\n"
            ),
        }
        cfg = FrameworkConfig(
            base_mappings={"VendorModelViewSet": "ModelViewSet"},
            config_source="workspace:.prisk.toml",
        )
        classes, _ = _parse_and_resolve(files, "app/views.py", framework_config=cfg)
        self.assertEqual(classes["LocalVendorVS"]["native_or_mapped_bases"], ["ModelViewSet"])
        self.assertEqual(classes["LocalVendorVS"]["resolved_bases"][0]["status"], "project_configured")
        self.assertEqual(classes["LocalVendorVS"]["unlisted_last_segments"], [])

    def test_standard_django_drf_non_target_bases_resolve_as_non_framework(self) -> None:
        files = {
            "core/testing.py": (
                "from django.test import TestCase\n"
                "from rest_framework.test import APITestCase\n"
                "class ProjectTestCase(TestCase): pass\n"
                "class ProjectAPITestCase(APITestCase): pass\n"
            ),
            "app/mixed.py": (
                "from django.db import migrations\n"
                "from django.forms import ModelForm\n"
                "from django.contrib.admin import ModelAdmin\n"
                "from django.core.management.base import BaseCommand\n"
                "from django.apps import AppConfig\n"
                "from django.views import View\n"
                "from core.testing import ProjectTestCase, ProjectAPITestCase\n"
                "from external_pkg import CustomExternalViewSet\n"
                "\n"
                "class Migration(migrations.Migration): pass\n"
                "class DeviceForm(ModelForm): pass\n"
                "class DeviceAdmin(ModelAdmin): pass\n"
                "class SyncCommand(BaseCommand): pass\n"
                "class MyAppConfig(AppConfig): pass\n"
                "class HtmlPageView(View): pass\n"
                "class MyUnitTests(ProjectTestCase): pass\n"
                "class MyApiTests(ProjectAPITestCase): pass\n"
                "class ExternalVS(CustomExternalViewSet): pass\n"
            ),
        }
        classes, _ = _parse_and_resolve(files, "app/mixed.py")
        for cls_name in (
            "Migration",
            "DeviceForm",
            "DeviceAdmin",
            "SyncCommand",
            "MyAppConfig",
            "HtmlPageView",
            "MyUnitTests",
            "MyApiTests",
        ):
            self.assertEqual(classes[cls_name]["unlisted_last_segments"], [], cls_name)
            self.assertEqual(classes[cls_name]["resolved_bases"][0]["status"], "non_framework", cls_name)
        # Unknown third-party external class still honestly remains unlisted
        self.assertEqual(classes["ExternalVS"]["unlisted_last_segments"], ["CustomExternalViewSet"])
        self.assertEqual(classes["ExternalVS"]["resolved_bases"][0]["status"], "unlisted")

    def test_common_django_ecosystem_non_target_bases_resolve_as_non_framework(self) -> None:
        files = {
            "app/filters.py": (
                "import django_filters\n"
                "class BaseAppFilter(django_filters.FilterSet): pass\n"
                "class EndpointFilter(BaseAppFilter): pass\n"
            ),
            "app/tables.py": (
                "import django_tables2 as tables\n"
                "from import_export import resources\n"
                "from django_test_migrations.contrib.unittest_case import MigratorTestCase\n"
                "from drf_yasg.inspectors import SwaggerAutoSchema\n\n"
                "class DeviceTable(tables.Table): pass\n"
                "class DeviceResource(resources.ModelResource): pass\n"
                "class MigrationCheckTest(MigratorTestCase): pass\n"
                "class CustomSchema(SwaggerAutoSchema): pass\n"
            ),
        }
        filter_classes, _ = _parse_and_resolve(files, "app/filters.py")
        self.assertEqual(filter_classes["EndpointFilter"]["unlisted_last_segments"], [])
        self.assertEqual(filter_classes["EndpointFilter"]["resolved_bases"][0]["status"], "non_framework")

        table_classes, _ = _parse_and_resolve(files, "app/tables.py")
        for cls_name in ("DeviceTable", "DeviceResource", "MigrationCheckTest", "CustomSchema"):
            self.assertEqual(table_classes[cls_name]["unlisted_last_segments"], [], cls_name)
            self.assertEqual(table_classes[cls_name]["resolved_bases"][0]["status"], "non_framework", cls_name)

    def test_sqlalchemy_declarative_base_2_0_and_1_4_factory_cross_file_resolution(self) -> None:
        files = {
            "app/db_v2.py": (
                "from sqlalchemy.ext.asyncio import AsyncAttrs\n"
                "from sqlalchemy.orm import DeclarativeBase\n\n"
                "class AppBase(AsyncAttrs, DeclarativeBase):\n"
                "    pass\n"
            ),
            "app/db_v1.py": (
                "from sqlalchemy.orm import declarative_base\n\n"
                "LegacyBase = declarative_base()\n"
            ),
            "app/models.py": (
                "from app.db_v2 import AppBase\n"
                "from app.db_v1 import LegacyBase\n\n"
                "class UserV2(AppBase):\n"
                "    pass\n\n"
                "class UserV1(LegacyBase):\n"
                "    pass\n"
            ),
        }
        classes, _ = _parse_and_resolve(files, "app/models.py")
        self.assertEqual(classes["UserV2"]["native_or_mapped_bases"], ["DeclarativeBase"])
        self.assertEqual(classes["UserV2"]["resolved_bases"][0]["status"], "auto_resolved")
        self.assertEqual(classes["UserV1"]["native_or_mapped_bases"], ["DeclarativeBase"])
        self.assertEqual(classes["UserV1"]["resolved_bases"][0]["status"], "auto_resolved")

    def test_package_init_barrel_wildcard_reexport_and_fastapi_standard_non_target_bases(self) -> None:
        files = {
            "app/routes/_base/__init__.py": "from .base_controllers import *\n",
            "app/routes/_base/base_controllers.py": (
                "from abc import ABC\n\n"
                "class _BaseController(ABC):\n"
                "    pass\n\n"
                "class BaseAdminController(_BaseController):\n"
                "    pass\n"
            ),
            "app/routes/admin.py": (
                "from starlette.staticfiles import StaticFiles\n"
                "from sqlalchemy.types import TypeDecorator\n"
                "from httpx import AsyncHTTPTransport\n"
                "from app.routes._base import BaseAdminController\n\n"
                "class AdminAboutController(BaseAdminController):\n"
                "    pass\n\n"
                "class SPAStaticFiles(StaticFiles):\n"
                "    pass\n\n"
                "class GUID(TypeDecorator):\n"
                "    pass\n\n"
                "class SafeTransport(AsyncHTTPTransport):\n"
                "    pass\n"
            ),
        }
        classes, _ = _parse_and_resolve(files, "app/routes/admin.py")
        for cls_name in ("AdminAboutController", "SPAStaticFiles", "GUID", "SafeTransport"):
            self.assertEqual(classes[cls_name]["unlisted_last_segments"], [], cls_name)
            self.assertEqual(classes[cls_name]["resolved_bases"][0]["status"], "non_framework", cls_name)


if __name__ == "__main__":
    unittest.main()
