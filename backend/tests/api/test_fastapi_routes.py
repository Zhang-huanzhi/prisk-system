"""FastAPI /api/v1 contract tests covering all REST routes, unified errors, and OpenAPI docs."""

from __future__ import annotations

import shutil
import unittest

from fastapi.testclient import TestClient

from prisk.adapters.api import create_app
from prisk.domain.scoring import PRESET_BALANCED, PRESET_RELEASE_MIGRATION, PRESET_SECURITY_FOCUS
from prisk.paths import netbox_samples_path
from prisk.services.analysis_cache import AnalysisSnapshotCache
from prisk.services.sample_service import SampleBundleData
from tests.support import git, make_temp_dir


class FastApiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_bundle = SampleBundleData(netbox_samples_path())

    def setUp(self) -> None:
        self.repo = make_temp_dir("prisk-fastapi-")
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")
        (self.repo / "app").mkdir()
        (self.repo / "app" / "views.py").write_text("def list_items():\n    return []\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "base")
        git(self.repo, "checkout", "-b", "feature/api")
        (self.repo / "app" / "views.py").write_text(
            "def list_items(limit=10):\n    try:\n        return []\n    except Exception:\n        pass\n",
            encoding="utf-8",
        )
        git(self.repo, "commit", "-am", "feature")
        self.cache = AnalysisSnapshotCache()
        self.app = create_app(sample_bundle=self.sample_bundle, cache=self.cache)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.repo, ignore_errors=True)

    def _assert_unified_error(
        self,
        response,
        *,
        expected_status: int,
        expected_code: str | None = None,
    ) -> dict:
        self.assertEqual(response.status_code, expected_status)
        body = response.json()
        self.assertIn("error", body)
        self.assertNotIn("detail", body)
        err = body["error"]
        self.assertEqual(err["status"], expected_status)
        self.assertIsInstance(err["code"], str)
        self.assertTrue(err["code"])
        self.assertIsInstance(err["message"], str)
        self.assertTrue(err["message"])
        self.assertIsInstance(err["details"], list)
        if expected_code is not None:
            self.assertEqual(err["code"], expected_code)
        return err

    def test_system_config_and_openapi_endpoints(self) -> None:
        r_health = self.client.get("/api/v1/health")
        self.assertEqual(r_health.status_code, 200)
        health = r_health.json()
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["version"], "2.1.0")
        self.assertEqual(health["api_version"], "v1")
        self.assertEqual(health["samples_loaded"], 48)

        r_presets = self.client.get("/api/v1/config/presets")
        self.assertEqual(r_presets.status_code, 200)
        body = r_presets.json()
        self.assertEqual(body["default_preset"], PRESET_BALANCED)
        self.assertEqual(len(body["presets"]), 4)

        r_cat = self.client.get("/api/v1/rules/catalog")
        self.assertEqual(r_cat.status_code, 200)
        cat = r_cat.json()
        self.assertEqual(cat["count"], 57)
        self.assertEqual(len(cat["rules"]), 57)
        self.assertEqual(len(cat["packs"]), 8)
        self.assertEqual(sum(p["rule_count"] for p in cat["packs"]), 57)
        self.assertEqual(sum(p["gatekeeper_count"] for p in cat["packs"]), 5)
        pack_by_id = {p["pack_id"]: p for p in cat["packs"]}
        self.assertEqual(
            set(pack_by_id.keys()),
            {"python", "workflow", "django", "drf", "fastapi", "pydantic", "sqlalchemy", "alembic"},
        )
        self.assertTrue(pack_by_id["python"]["always_on"])
        self.assertTrue(pack_by_id["workflow"]["always_on"])
        self.assertEqual(pack_by_id["drf"]["requires"], ["django"])
        self.assertEqual(
            set(cat["quality_attrs"].keys()),
            {"security", "compatibility", "reliability", "maintainability", "process"},
        )
        self.assertEqual(
            set(cat["breaking_impacts"].keys()),
            {"breaking", "contract_change", "none"},
        )
        self.assertTrue(all(rule["name"] and rule["domain_label"] for rule in cat["rules"]))
        for rule in cat["rules"]:
            self.assertTrue(rule["version"])
            self.assertTrue(rule["owner"])
            self.assertIn(rule["pack"], pack_by_id)
            self.assertIn(rule["quality_attr"], cat["quality_attrs"])
            self.assertIn(rule["breaking_impact"], cat["breaking_impacts"])
            self.assertEqual(rule["language"], "python")
            self.assertIsInstance(rule["requires"], list)
            self.assertTrue(rule["applicability"])
            self.assertTrue(rule["target_layer"])
            self.assertTrue(rule["evidence_types"])
            self.assertTrue(rule["rationale"]["observed_problem"])
            self.assertTrue(rule["rationale"]["why_worth_detecting"])
            self.assertTrue(rule["definition"]["target"])
            self.assertTrue(rule["definition"]["trigger"])
            self.assertTrue(rule["definition"]["non_trigger"])
            self.assertIsInstance(rule["definition"]["trigger_features"], list)
            self.assertTrue(rule["basis"]["kind"])
            self.assertGreaterEqual(len(rule["basis"]["references"]), 2)
            self.assertTrue(rule["limitations_detail"]["manual_review"])
            self.assertTrue(rule["validation_obligation"]["level"])
            self.assertEqual(
                set(rule["preset_membership"].keys()),
                {"balanced", "security_focus", "release_migration", "daily_review"},
            )

        r_detail = self.client.get("/api/v1/rules/auth.drf_authentication_bypassed")
        self.assertEqual(r_detail.status_code, 200)
        detail = r_detail.json()
        self.assertEqual(detail["status"], "ok")
        self.assertEqual(detail["rule"]["rule_id"], "auth.drf_authentication_bypassed")
        catalog_by_id = {rule["rule_id"]: rule for rule in cat["rules"]}
        self.assertEqual(detail["rule"], catalog_by_id["auth.drf_authentication_bypassed"])

        r_missing_rule = self.client.get("/api/v1/rules/unknown.nonexistent_rule")
        self._assert_unified_error(
            r_missing_rule,
            expected_status=404,
            expected_code="rule_not_found",
        )

        r_openapi = self.client.get("/openapi.json")
        self.assertEqual(r_openapi.status_code, 200)
        spec = r_openapi.json()
        self.assertEqual(spec["info"]["version"], "2.1.0")
        expected_paths = {
            "/api/v1/health",
            "/api/v1/cache/stats",
            "/api/v1/cache",
            "/api/v1/config/presets",
            "/api/v1/rules/catalog",
            "/api/v1/rules/{rule_id}",
            "/api/v1/samples",
            "/api/v1/samples/{pr_number}",
            "/api/v1/samples/{pr_number}/analyze",
            "/api/v1/projects/load",
            "/api/v1/projects/{project_id}/branches",
            "/api/v1/analysis/branches",
            "/api/v1/reports/export",
        }
        self.assertEqual(set(spec["paths"].keys()), expected_paths)
        schemas = spec["components"]["schemas"]
        for schema_name in (
            "ErrorResponse",
            "HealthResponse",
            "PresetsResponse",
            "RuleCatalogResponse",
            "RuleDetailResponse",
            "ProjectLoadResponse",
            "BranchReportResponse",
            "SampleDatasetResponse",
            "SampleReportResponse",
        ):
            self.assertIn(schema_name, schemas)

    def test_samples_endpoints_and_report_export(self) -> None:
        r_list = self.client.get("/api/v1/samples")
        self.assertEqual(r_list.status_code, 200)
        ds = r_list.json()
        self.assertEqual(ds["counts"]["analyzable"], 48)
        self.assertEqual(len(ds["counts"]["repos"]), 5)
        default_pr = ds["default_pr_number"]
        self.assertIsNotNone(default_pr)
        self.assertTrue(all(isinstance(item.get("active_packs"), list) and item["active_packs"] for item in ds["prs"]))

        r_sec = self.client.get(f"/api/v1/samples?preset={PRESET_SECURITY_FOCUS}")
        self.assertEqual(r_sec.status_code, 200)
        self.assertEqual(r_sec.json()["default_preset"], PRESET_SECURITY_FOCUS)

        r_bad = self.client.get("/api/v1/samples?preset=nonexistent")
        self._assert_unified_error(r_bad, expected_status=400, expected_code="invalid_request")

        r_drf = self.client.get("/api/v1/samples/4188")
        self.assertEqual(r_drf.status_code, 200)
        report = r_drf.json()
        self.assertEqual(report["pr_number"], 4188)
        self.assertEqual(len(report["rule_outcomes"]), 36)
        pack_res = report["summary"]["pack_resolution"]
        self.assertIsNotNone(pack_res)
        self.assertEqual(pack_res["active_packs"], ["python", "workflow", "django", "drf"])
        self.assertEqual(pack_res["excluded_by_stack_count"], 21)
        self.assertEqual(pack_res["source"], "explicit")

        r_fastapi = self.client.get("/api/v1/samples/1237")
        self.assertEqual(r_fastapi.status_code, 200)
        fa_report = r_fastapi.json()
        self.assertEqual(fa_report["pr_number"], 1237)
        self.assertEqual(len(fa_report["rule_outcomes"]), 34)
        fa_pack_res = fa_report["summary"]["pack_resolution"]
        self.assertEqual(fa_pack_res["excluded_by_stack_count"], 23)
        self.assertEqual(fa_pack_res["source"], "manifest")
        self.assertIn("server/pyproject.toml", fa_pack_res["manifest_files"])

        r_missing = self.client.get("/api/v1/samples/999999")
        self._assert_unified_error(r_missing, expected_status=404, expected_code="not_found")

        r_re = self.client.post(
            "/api/v1/samples/4188/analyze",
            json={"config": {"preset": PRESET_RELEASE_MIGRATION}},
        )
        self.assertEqual(r_re.status_code, 200)
        self.assertEqual(r_re.json()["config_snapshot"]["preset"], PRESET_RELEASE_MIGRATION)
        self.assertEqual(r_re.json()["config_snapshot"]["enabled_rule_count"], 16)

        r_fa_re = self.client.post(
            "/api/v1/samples/1237/analyze",
            json={"config": {"preset": PRESET_RELEASE_MIGRATION}},
        )
        self.assertEqual(r_fa_re.status_code, 200)
        self.assertEqual(r_fa_re.json()["config_snapshot"]["preset"], PRESET_RELEASE_MIGRATION)
        self.assertTrue(r_fa_re.json()["score_basis"]["gatekeeper_lift"])

        r_md = self.client.post("/api/v1/reports/export", json={"format": "md", "report": report})
        self.assertEqual(r_md.status_code, 200)
        self.assertIn(report["config_snapshot"]["config_digest"], r_md.text)

        r_json = self.client.post("/api/v1/reports/export", json={"format": "json", "report": report})
        self.assertEqual(r_json.status_code, 200)
        self.assertIn("config_snapshot", r_json.json())

    def test_projects_branch_analysis_cache_and_validation(self) -> None:
        r_bad_load = self.client.post("/api/v1/projects/load", json={})
        err_422 = self._assert_unified_error(r_bad_load, expected_status=422, expected_code="validation_error")
        self.assertGreaterEqual(len(err_422["details"]), 1)
        self.assertEqual(err_422["details"][0]["loc"], "body.path")

        r_load = self.client.post("/api/v1/projects/load", json={"path": str(self.repo)})
        self.assertEqual(r_load.status_code, 200)
        pid = r_load.json()["project"]["project_id"]

        r_branches = self.client.get(f"/api/v1/projects/{pid}/branches")
        self.assertEqual(r_branches.status_code, 200)
        self.assertEqual({b["ref"] for b in r_branches.json()["project"]["branches"]}, {"main", "feature/api"})

        r1 = self.client.post(
            "/api/v1/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "feature/api"},
        )
        self.assertEqual(r1.status_code, 200)
        self.assertFalse(r1.json()["snapshot_meta"]["cache_hit"])

        r2 = self.client.post(
            "/api/v1/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "feature/api"},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertTrue(r2.json()["snapshot_meta"]["cache_hit"])
        self.assertEqual(r2.json()["snapshot_meta"]["rerun_tier"], "rescore_only")

        r3 = self.client.post(
            "/api/v1/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "feature/api", "refresh": True},
        )
        self.assertEqual(r3.status_code, 200)
        self.assertFalse(r3.json()["snapshot_meta"]["cache_hit"])

        r_same = self.client.post(
            "/api/v1/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "main"},
        )
        self._assert_unified_error(r_same, expected_status=400, expected_code="same_ref")

        r_inactive = self.client.post(
            "/api/v1/analysis/branches",
            json={
                "project_id": pid,
                "base_ref": "main",
                "head_ref": "feature/api",
                "config": {"packs": [], "enable_rules": ["auth.drf_permission_policy_downgrade"]},
            },
        )
        err_inactive = self._assert_unified_error(r_inactive, expected_status=400, expected_code="invalid_request")
        self.assertIn("--pack drf", err_inactive["message"])

        r_pack = self.client.post(
            "/api/v1/analysis/branches",
            json={
                "project_id": pid,
                "base_ref": "main",
                "head_ref": "feature/api",
                "config": {"packs": ["drf"]},
            },
        )
        self.assertEqual(r_pack.status_code, 200)
        pack_snap = r_pack.json()["config_snapshot"]
        self.assertEqual(pack_snap["schema_version"], "config.snapshot.v3")
        self.assertEqual(pack_snap["active_packs"], ["python", "workflow", "django", "drf"])
        self.assertEqual(r_pack.json()["summary"]["pack_resolution"]["source"], "cli_or_api")

        r_bad_thresh = self.client.post(
            "/api/v1/analysis/branches",
            json={
                "project_id": pid,
                "base_ref": "main",
                "head_ref": "feature/api",
                "config": {"thresholds": {"medium": 20, "high": 10}},
            },
        )
        self._assert_unified_error(r_bad_thresh, expected_status=422, expected_code="validation_error")

        r_bad_weight = self.client.post(
            "/api/v1/analysis/branches",
            json={
                "project_id": pid,
                "base_ref": "main",
                "head_ref": "feature/api",
                "config": {"rule_weights": {"code.swallowed_exception": 9}},
            },
        )
        self._assert_unified_error(r_bad_weight, expected_status=422, expected_code="validation_error")

        r_stats = self.client.get("/api/v1/cache/stats")
        self.assertEqual(r_stats.status_code, 200)
        self.assertGreaterEqual(r_stats.json()["cache"]["hits"], 1)

        r_clear = self.client.delete("/api/v1/cache")
        self.assertEqual(r_clear.status_code, 200)
        self.assertEqual(r_clear.json()["cache"]["size"], 0)

    def test_unified_error_envelope_for_http_and_unmounted_routes(self) -> None:
        r_legacy = self.client.get("/api/health")
        self._assert_unified_error(r_legacy, expected_status=404, expected_code="not_found")

        r_unknown = self.client.get("/api/v1/not-a-real-endpoint")
        self._assert_unified_error(r_unknown, expected_status=404, expected_code="not_found")

        r_method = self.client.post("/api/v1/health")
        self._assert_unified_error(r_method, expected_status=405, expected_code="method_not_allowed")

        r_missing_proj = self.client.get("/api/v1/projects/nonexistent/branches")
        self._assert_unified_error(r_missing_proj, expected_status=404, expected_code="project_not_loaded")

        no_sample_client = TestClient(create_app(sample_bundle=None))
        try:
            r_unavail = no_sample_client.get("/api/v1/samples")
            self._assert_unified_error(r_unavail, expected_status=503, expected_code="samples_unavailable")
        finally:
            no_sample_client.close()


if __name__ == "__main__":
    unittest.main()
