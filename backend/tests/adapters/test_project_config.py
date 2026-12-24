"""Unit tests for optional .prisk.toml and pyproject.toml [tool.prisk] loader."""

from __future__ import annotations

import shutil
import unittest

from prisk.adapters.git_client import ProjectError
from prisk.adapters.project_config import load_project_config, load_project_framework_config
from prisk.domain.ports import SourceAccessError
from tests.support import make_temp_dir


class ProjectConfigLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = make_temp_dir("prisk-proj-cfg-")

    def tearDown(self) -> None:
        shutil.rmtree(self.repo, ignore_errors=True)

    def test_zero_config_when_no_files_exist(self) -> None:
        cfg = load_project_framework_config(self.repo)
        self.assertEqual(cfg.config_source, "none")
        self.assertEqual(cfg.base_mappings, {})
        self.assertEqual(cfg.source_roots, ())
        self.assertEqual(cfg.fingerprint(), "default")

    def test_pyproject_without_tool_prisk_is_ignored(self) -> None:
        (self.repo / "pyproject.toml").write_text(
            '[project]\nname = "demo"\nversion = "0.1.0"\n',
            encoding="utf-8",
        )
        cfg = load_project_framework_config(self.repo)
        self.assertEqual(cfg.config_source, "none")

    def test_workspace_prisk_toml_takes_priority_over_pyproject_and_commit(self) -> None:
        (self.repo / ".prisk.toml").write_text(
            '[framework]\n'
            'max_depth = 8\n'
            'source_roots = ["src", "services/api"]\n'
            '\n'
            '[framework.base_mappings]\n'
            'ExternalViewSet = "ModelViewSet"\n',
            encoding="utf-8",
        )
        (self.repo / "pyproject.toml").write_text(
            '[tool.prisk.framework.base_mappings]\n'
            'OtherViewSet = "ViewSet"\n',
            encoding="utf-8",
        )

        def fake_commit_loader(sha: str, rel_path: str) -> str:
            if rel_path == ".prisk.toml":
                return '[framework.base_mappings]\nCommitVS = "ReadOnlyModelViewSet"\n'
            raise SourceAccessError("missing")

        cfg = load_project_framework_config(
            self.repo,
            head_sha="abc123",
            source_loader=fake_commit_loader,
        )
        self.assertEqual(cfg.config_source, "workspace:.prisk.toml")
        self.assertEqual(cfg.max_depth, 8)
        self.assertEqual(cfg.source_roots, ("src", "services/api"))
        self.assertEqual(cfg.base_mappings, {"ExternalViewSet": "ModelViewSet"})
        self.assertNotEqual(cfg.fingerprint(), "default")

    def test_workspace_pyproject_tool_prisk_loaded_when_no_dot_prisk_toml(self) -> None:
        (self.repo / "pyproject.toml").write_text(
            '[project]\nname = "demo"\n\n'
            '[tool.prisk.framework]\n'
            'max_depth = 5\n'
            '[tool.prisk.framework.base_mappings]\n'
            'VendorSerializer = "HyperlinkedModelSerializer"\n',
            encoding="utf-8",
        )
        cfg = load_project_framework_config(self.repo)
        self.assertEqual(cfg.config_source, "workspace:pyproject.toml")
        self.assertEqual(cfg.max_depth, 5)
        self.assertEqual(cfg.base_mappings, {"VendorSerializer": "HyperlinkedModelSerializer"})

    def test_commit_snapshot_fallback_when_workspace_has_no_config(self) -> None:
        def commit_loader(sha: str, rel_path: str) -> str:
            if sha == "head999" and rel_path == ".prisk.toml":
                return '[framework.base_mappings]\nCommitCustomModel = "Model"\n'
            raise SourceAccessError("not found")

        cfg = load_project_framework_config(
            self.repo,
            head_sha="head999",
            source_loader=commit_loader,
        )
        self.assertEqual(cfg.config_source, "commit:.prisk.toml")
        self.assertEqual(cfg.base_mappings, {"CommitCustomModel": "Model"})

    def test_validation_rejects_unknown_target_base_and_parent_escape(self) -> None:
        bad_base = self.repo / "bad-base.toml"
        bad_base.write_text(
            '[framework.base_mappings]\nMyBase = "NotARealDRFBase"\n',
            encoding="utf-8",
        )
        with self.assertRaises(ProjectError) as ctx:
            load_project_framework_config(self.repo, explicit_config_path=bad_base)
        self.assertEqual(ctx.exception.code, "invalid_project_config")

        bad_root = self.repo / "bad-root.toml"
        bad_root.write_text(
            '[framework]\nsource_roots = ["../outside"]\n',
            encoding="utf-8",
        )
        with self.assertRaises(ProjectError) as ctx2:
            load_project_framework_config(self.repo, explicit_config_path=bad_root)
        self.assertEqual(ctx2.exception.code, "invalid_project_config")

        bad_depth = self.repo / "bad-depth.toml"
        bad_depth.write_text(
            "[framework]\nmax_depth = 99\n",
            encoding="utf-8",
        )
        with self.assertRaises(ProjectError) as ctx3:
            load_project_framework_config(self.repo, explicit_config_path=bad_depth)
        self.assertEqual(ctx3.exception.code, "invalid_project_config")

    def test_packs_section_parsing_and_validation(self) -> None:
        (self.repo / ".prisk.toml").write_text(
            '[packs]\nenabled = ["drf", "python", "drf"]\n',
            encoding="utf-8",
        )
        cfg = load_project_config(self.repo)
        self.assertEqual(cfg.packs.enabled, ("drf", "python"))
        self.assertEqual(cfg.packs.config_source, "workspace:.prisk.toml")

        (self.repo / ".prisk.toml").unlink()
        (self.repo / "pyproject.toml").write_text(
            '[project]\nname = "demo"\n\n[tool.prisk.packs]\nenabled = []\n',
            encoding="utf-8",
        )
        empty_cfg = load_project_config(self.repo)
        self.assertEqual(empty_cfg.packs.enabled, ())
        self.assertEqual(empty_cfg.packs.config_source, "workspace:pyproject.toml")

        bad_key = self.repo / "bad-packs-key.toml"
        bad_key.write_text('[packs]\ninclude = ["drf"]\n', encoding="utf-8")
        with self.assertRaises(ProjectError) as ctx:
            load_project_config(self.repo, explicit_config_path=bad_key)
        self.assertEqual(ctx.exception.code, "invalid_project_config")

        bad_id = self.repo / "bad-packs-id.toml"
        bad_id.write_text('[packs]\nenabled = ["NotValid"]\n', encoding="utf-8")
        with self.assertRaises(ProjectError) as ctx2:
            load_project_config(self.repo, explicit_config_path=bad_id)
        self.assertEqual(ctx2.exception.code, "invalid_project_config")


if __name__ == "__main__":
    unittest.main()
