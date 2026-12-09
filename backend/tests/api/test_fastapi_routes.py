"""FastAPI contract tests covering all v2.0 HTTP routes, validation, errors, and OpenAPI."""

from __future__ import annotations

import shutil
import unittest

from fastapi.testclient import TestClient

from prisk.adapters.api import create_app
from prisk.domain.scoring import PRESET_BALANCED, PRESET_FRAMEWORK_UPGRADE, PRESET_SECURITY_FOCUS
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

    def test_system_config_and_openapi_endpoints(self) -> None:
        r_health = self.client.get("/api/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertEqual(r_health.json()["version"], "2.0.0")
        self.assertEqual(r_health.json()["samples_loaded"], 48)

        r_presets = self.client.get("/api/config/presets")
        self.assertEqual(r_presets.status_code, 200)
        body = r_presets.json()
        self.assertEqual(body["default_preset"], PRESET_BALANCED)
        self.assertEqual(len(body["presets"]), 4)

        r_cat = self.client.get("/api/rules/catalog")
        self.assertEqual(r_cat.status_code, 200)
        cat = r_cat.json()
        self.assertEqual(cat["count"], 24)
        self.assertEqual(len(cat["rules"]), 24)
        self.assertTrue(all(rule["name"] and rule["domain_label"] for rule in cat["rules"]))

        r_openapi = self.client.get("/openapi.json")
        self.assertEqual(r_openapi.status_code, 200)
        self.assertEqual(r_openapi.json()["info"]["version"], "2.0.0")

    def test_samples_endpoints_and_report_export(self) -> None:
        r_list = self.client.get("/api/samples")
        self.assertEqual(r_list.status_code, 200)
        ds = r_list.json()
        self.assertEqual(ds["counts"]["analyzable"], 48)

        r_sec = self.client.get(f"/api/samples?preset={PRESET_SECURITY_FOCUS}")
        self.assertEqual(r_sec.status_code, 200)
        self.assertEqual(r_sec.json()["default_preset"], PRESET_SECURITY_FOCUS)

        r_bad = self.client.get("/api/samples?preset=nonexistent")
        self.assertEqual(r_bad.status_code, 400)
        self.assertIn("error", r_bad.json())

        r_pr = self.client.get("/api/samples/9615")
        self.assertEqual(r_pr.status_code, 200)
        report = r_pr.json()
        self.assertEqual(report["pr_number"], 9615)
        self.assertEqual(len(report["rule_outcomes"]), 23)

        r_missing = self.client.get("/api/samples/999999")
        self.assertEqual(r_missing.status_code, 404)

        r_re = self.client.post(
            "/api/samples/9615/analyze",
            json={"config": {"preset": PRESET_FRAMEWORK_UPGRADE}},
        )
        self.assertEqual(r_re.status_code, 200)
        self.assertEqual(r_re.json()["config_snapshot"]["preset"], PRESET_FRAMEWORK_UPGRADE)

        r_md = self.client.post("/api/reports/export", json={"format": "md", "report": report})
        self.assertEqual(r_md.status_code, 200)
        self.assertIn(report["config_snapshot"]["config_digest"], r_md.text)

        r_json = self.client.post("/api/reports/export", json={"format": "json", "report": report})
        self.assertEqual(r_json.status_code, 200)
        self.assertIn("config_snapshot", r_json.json())

    def test_projects_branch_analysis_cache_and_validation(self) -> None:
        r_bad_load = self.client.post("/api/projects/load", json={})
        self.assertEqual(r_bad_load.status_code, 422)

        r_load = self.client.post("/api/projects/load", json={"path": str(self.repo)})
        self.assertEqual(r_load.status_code, 200)
        pid = r_load.json()["project"]["project_id"]

        r_branches = self.client.get(f"/api/projects/{pid}/branches")
        self.assertEqual(r_branches.status_code, 200)
        self.assertEqual({b["ref"] for b in r_branches.json()["project"]["branches"]}, {"main", "feature/api"})

        r1 = self.client.post(
            "/api/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "feature/api"},
        )
        self.assertEqual(r1.status_code, 200)
        self.assertFalse(r1.json()["snapshot_meta"]["cache_hit"])

        r2 = self.client.post(
            "/api/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "feature/api"},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertTrue(r2.json()["snapshot_meta"]["cache_hit"])
        self.assertEqual(r2.json()["snapshot_meta"]["rerun_tier"], "rescore_only")

        r3 = self.client.post(
            "/api/analysis/branches",
            json={"project_id": pid, "base_ref": "main", "head_ref": "feature/api", "refresh": True},
        )
        self.assertEqual(r3.status_code, 200)
        self.assertFalse(r3.json()["snapshot_meta"]["cache_hit"])

        r_stats = self.client.get("/api/cache/stats")
        self.assertEqual(r_stats.status_code, 200)
        self.assertGreaterEqual(r_stats.json()["cache"]["hits"], 1)

        r_clear = self.client.delete("/api/cache")
        self.assertEqual(r_clear.status_code, 200)
        self.assertEqual(r_clear.json()["cache"]["size"], 0)


if __name__ == "__main__":
    unittest.main()
