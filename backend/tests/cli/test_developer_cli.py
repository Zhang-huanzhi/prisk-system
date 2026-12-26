"""Tests for the unified developer CLI: ``prisk check`` and ``prisk serve``."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import unittest
from pathlib import Path
from unittest import mock

from prisk.cli import check_cli, main as cli_main, serve_cli, web_cli
from prisk.domain.scoring import PRESET_RELEASE_MIGRATION, PRESET_SECURITY_FOCUS
from tests.support import git, make_temp_dir


class RefRangeParsingTests(unittest.TestCase):
    def test_parse_ref_range_variants(self) -> None:
        self.assertEqual(check_cli.parse_ref_range("main..feature/auth"), ("main", "feature/auth"))
        self.assertEqual(check_cli.parse_ref_range("main...feature/auth"), ("main", "feature/auth"))
        self.assertEqual(check_cli.parse_ref_range("main.."), ("main", "HEAD"))
        self.assertEqual(check_cli.parse_ref_range("main"), ("main", "HEAD"))
        self.assertEqual(check_cli.parse_ref_range(None, base_ref="main", head_ref="dev"), ("main", "dev"))
        self.assertEqual(check_cli.parse_ref_range(None, base_ref="main"), ("main", "HEAD"))

    def test_parse_ref_range_rejects_invalid_combinations(self) -> None:
        with self.assertRaises(ValueError):
            check_cli.parse_ref_range(None)
        with self.assertRaises(ValueError):
            check_cli.parse_ref_range("main..HEAD", base_ref="main")
        with self.assertRaises(ValueError):
            check_cli.parse_ref_range("..HEAD")
        with self.assertRaises(ValueError):
            check_cli.parse_ref_range(None, head_ref="HEAD")


class PriskCheckCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = make_temp_dir("prisk-cli-check-")
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.com")

        (self.repo / "app" / "migrations").mkdir(parents=True)
        (self.repo / "app" / "views.py").write_text("def health():\n    return {'ok': True}\n", encoding="utf-8")
        (self.repo / "app" / "migrations" / "0001_initial.py").write_text(
            "from django.db import migrations\nclass Migration(migrations.Migration):\n    operations = []\n",
            encoding="utf-8",
        )
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "initial")

        # Branch 1: low-risk change
        git(self.repo, "checkout", "-b", "feature/safe")
        (self.repo / "app" / "views.py").write_text(
            "def health():\n    return {'ok': True, 'v': 1}\n",
            encoding="utf-8",
        )
        git(self.repo, "commit", "-am", "safe change")

        # Branch 2: Gatekeeper destructive migration (high risk via gatekeeper_lift)
        git(self.repo, "checkout", "main")
        git(self.repo, "checkout", "-b", "feature/destructive")
        (self.repo / "app" / "migrations" / "0002_drop_legacy.py").write_text(
            "from django.db import migrations\n"
            "class Migration(migrations.Migration):\n"
            "    operations = [\n"
            "        migrations.DeleteModel(name='LegacyAudit'),\n"
            "    ]\n",
            encoding="utf-8",
        )
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "destructive migration")

    def tearDown(self) -> None:
        shutil.rmtree(self.repo, ignore_errors=True)

    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_main.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_check_low_risk_branch_passes_from_subdirectory(self) -> None:
        code, out, err = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo / "app"),
            "--no-color",
        ])
        self.assertEqual(code, check_cli.EXIT_OK, msg=err)
        self.assertIn("Prisk Code Audit", out)
        self.assertIn("Gate: PASS", out)

    def test_check_gatekeeper_branch_respects_fail_on_and_max_score(self) -> None:
        # Default --fail-on high should fail due to Gatekeeper lift
        code_high, out_high, _ = self._run_cli([
            "check",
            "main..feature/destructive",
            "--repo",
            str(self.repo),
            "--no-color",
        ])
        self.assertEqual(code_high, check_cli.EXIT_GATE_FAILED)
        self.assertIn("data.django_destructive_migration", out_high)
        self.assertIn("TRIGGERED", out_high)
        self.assertIn("Gate: FAIL", out_high)

        # --fail-on gatekeeper also fails
        code_gk, _, _ = self._run_cli([
            "check",
            "main...feature/destructive",
            "--repo",
            str(self.repo),
            "--fail-on",
            "gatekeeper",
            "--no-color",
        ])
        self.assertEqual(code_gk, check_cli.EXIT_GATE_FAILED)

        # --fail-on none passes
        code_none, out_none, _ = self._run_cli([
            "check",
            "--base",
            "main",
            "--head",
            "feature/destructive",
            "--repo",
            str(self.repo),
            "--fail-on",
            "none",
            "--no-color",
        ])
        self.assertEqual(code_none, check_cli.EXIT_OK)
        self.assertIn("Gate: PASS", out_none)

        # --fail-on none with --max-score 0 still fails when score > 0
        code_max, _, _ = self._run_cli([
            "check",
            "main..feature/destructive",
            "--repo",
            str(self.repo),
            "--fail-on",
            "none",
            "--max-score",
            "0",
            "--no-color",
        ])
        self.assertEqual(code_max, check_cli.EXIT_GATE_FAILED)

    def test_check_json_markdown_output_and_config_file(self) -> None:
        code_json, out_json, _ = self._run_cli([
            "check",
            "main..feature/destructive",
            "--repo",
            str(self.repo),
            "--preset",
            PRESET_RELEASE_MIGRATION,
            "--format",
            "json",
            "--fail-on",
            "none",
        ])
        self.assertEqual(code_json, check_cli.EXIT_OK)
        parsed = json.loads(out_json)
        self.assertEqual(parsed["schema_version"], "prisk.branch-report.v2")
        self.assertEqual(parsed["config_snapshot"]["preset"], PRESET_RELEASE_MIGRATION)
        self.assertEqual(parsed["risk_level"], "high")
        self.assertTrue(parsed["score_basis"]["gatekeeper_lift"])

        # Save exported JSON report and pass it back via --config + write markdown to --output
        cfg_file = self.repo / "repro-report.json"
        cfg_file.write_text(out_json, encoding="utf-8")
        md_file = self.repo / "out" / "audit.md"

        code_md, out_md, _ = self._run_cli([
            "check",
            "main..feature/destructive",
            "--repo",
            str(self.repo),
            "--config",
            str(cfg_file),
            "--disable-rule",
            "data.django_destructive_migration",
            "--format",
            "markdown",
            "--output",
            str(md_file),
            "--fail-on",
            "high",
        ])
        # Disabling the gatekeeper rule suppresses both finding and structural gatekeeper lift
        self.assertEqual(code_md, check_cli.EXIT_OK)
        self.assertIn("Prisk report written to", out_md)
        md_content = md_file.read_text(encoding="utf-8")
        self.assertIn("## 运行配置快照（可复现封存）", md_content)
        self.assertIn("`release_migration`", md_content)
        self.assertIn("`data.django_destructive_migration`", md_content)

        # security_focus preset disables migration rules by default
        code_sec, out_sec, _ = self._run_cli([
            "check",
            "main..feature/destructive",
            "--repo",
            str(self.repo),
            "--preset",
            PRESET_SECURITY_FOCUS,
            "--format",
            "json",
            "--fail-on",
            "high",
        ])
        self.assertEqual(code_sec, check_cli.EXIT_OK)
        sec_parsed = json.loads(out_sec)
        self.assertEqual(sec_parsed["config_snapshot"]["preset"], PRESET_SECURITY_FOCUS)
        self.assertFalse(sec_parsed["score_basis"]["gatekeeper_lift"])

    def test_check_show_outcomes_and_error_exit_codes(self) -> None:
        code_out, out, _ = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--show-outcomes",
            "--no-color",
        ])
        self.assertEqual(code_out, check_cli.EXIT_OK)
        self.assertIn("Rule Outcomes", out)

        code_same, _, err_same = self._run_cli([
            "check",
            "main..main",
            "--repo",
            str(self.repo),
        ])
        self.assertEqual(code_same, check_cli.EXIT_ERROR)
        self.assertIn("同一个提交", err_same)

    def test_check_pack_override_and_inactive_enable_rule_error(self) -> None:
        # Pure safe branch has no django import in changed file -> always_on only (13 rules).
        code_ok, out_ok, err_ok = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--disable-rule",
            "data.django_destructive_migration",
            "--format",
            "json",
            "--fail-on",
            "none",
        ])
        self.assertEqual(code_ok, check_cli.EXIT_OK, msg=err_ok)
        safe_report = json.loads(out_ok)
        self.assertEqual(safe_report["config_snapshot"]["active_packs"], ["python", "workflow"])
        self.assertEqual(safe_report["config_snapshot"]["excluded_by_stack_count"], 44)
        self.assertEqual(len(safe_report["rule_outcomes"]), 13)

        # Force-enabling a drf rule without --pack drf exits 2 with guidance.
        code_err, _, err_msg = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--enable-rule",
            "auth.drf_permission_policy_downgrade",
        ])
        self.assertEqual(code_err, check_cli.EXIT_ERROR)
        self.assertIn("--pack drf", err_msg)

        # Passing --pack drf expands requires=[django] and succeeds.
        code_pack, out_pack, err_pack = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--pack",
            "drf",
            "--enable-rule",
            "auth.drf_permission_policy_downgrade",
            "--format",
            "json",
            "--fail-on",
            "none",
        ])
        self.assertEqual(code_pack, check_cli.EXIT_OK, msg=err_pack)
        pack_report = json.loads(out_pack)
        self.assertEqual(pack_report["config_snapshot"]["active_packs"], ["python", "workflow", "django", "drf"])
        self.assertEqual(pack_report["config_snapshot"]["pack_resolution_source"], "cli_or_api")

        code_bad_rule, _, err_rule = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--enable-rule",
            "unknown.rule_id",
        ])
        self.assertEqual(code_bad_rule, check_cli.EXIT_ERROR)
        self.assertIn("未知规则 ID", err_rule)

    def test_check_supports_explicit_project_config_flag(self) -> None:
        cfg_file = self.repo / "custom-prisk.toml"
        cfg_file.write_text(
            '[framework.base_mappings]\nVendorBaseViewSet = "ModelViewSet"\n',
            encoding="utf-8",
        )
        code_ok, out_text, _ = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--project-config",
            str(cfg_file),
            "--no-color",
        ])
        self.assertEqual(code_ok, check_cli.EXIT_OK)
        self.assertIn("Framework:", out_text)
        self.assertIn("cli:custom-prisk.toml", out_text)

        bad_cfg = self.repo / "bad-prisk.toml"
        bad_cfg.write_text(
            '[framework.base_mappings]\nVendorBaseViewSet = "InvalidNativeBase"\n',
            encoding="utf-8",
        )
        code_err, _, err_text = self._run_cli([
            "check",
            "main..feature/safe",
            "--repo",
            str(self.repo),
            "--project-config",
            str(bad_cfg),
        ])
        self.assertEqual(code_err, check_cli.EXIT_ERROR)
        self.assertIn("原生 Django/DRF 基类集合", err_text)


class PriskServeCliTests(unittest.TestCase):
    def test_serve_runs_uvicorn_with_app_and_supports_no_samples(self) -> None:
        with mock.patch("prisk.cli.serve_cli.uvicorn.run") as mock_run:
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = cli_main.main(["serve", "--no-samples", "--host", "127.0.0.1", "--port", "9001"])
        self.assertEqual(code, serve_cli.EXIT_OK)
        mock_run.assert_called_once()
        args, kwargs = mock_run.call_args
        self.assertEqual(kwargs["host"], "127.0.0.1")
        self.assertEqual(kwargs["port"], 9001)
        self.assertIsNone(args[0].state.prisk.sample_bundle)
        self.assertIn("/api/v1/health", stdout.getvalue())

    def test_serve_reload_uses_factory_and_web_cli_compatibility(self) -> None:
        with mock.patch("prisk.cli.serve_cli.uvicorn.run") as mock_run:
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = web_cli.main(["--reload", "--no-samples", "--port", "8766"])
        self.assertEqual(code, serve_cli.EXIT_OK)
        mock_run.assert_called_once()
        args, kwargs = mock_run.call_args
        self.assertEqual(args[0], "prisk.adapters.api:create_default_app")
        self.assertTrue(kwargs["factory"])
        self.assertTrue(kwargs["reload"])
        self.assertEqual(kwargs["port"], 8766)

    def test_serve_rejects_invalid_sample_args(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = cli_main.main(["serve", "--samples", "nonexistent-bundle.jsonl.gz"])
        self.assertEqual(code, serve_cli.EXIT_ERROR)
        self.assertIn("样本包文件不存在", stderr.getvalue())

        stderr2 = io.StringIO()
        with contextlib.redirect_stderr(stderr2):
            code2 = cli_main.main(["serve", "--samples", "a.jsonl", "--no-samples"])
        self.assertEqual(code2, serve_cli.EXIT_ERROR)
        self.assertIn("不能同时指定", stderr2.getvalue())

    def test_serve_with_frontend_spawns_and_stops_process(self) -> None:
        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = None
        fake_proc.pid = None
        with (
            mock.patch("prisk.cli.serve_cli._start_frontend_process", return_value=fake_proc) as mock_start,
            mock.patch("prisk.cli.serve_cli.uvicorn.run") as mock_run,
        ):
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = cli_main.main(["serve", "--no-samples", "--with-frontend", "--frontend-port", "3100"])
        self.assertEqual(code, serve_cli.EXIT_OK)
        mock_start.assert_called_once_with(api_host="127.0.0.1", api_port=8765, frontend_port=3100)
        mock_run.assert_called_once()
        fake_proc.terminate.assert_called_once()
        self.assertIn("http://localhost:3100", stdout.getvalue())

    def test_serve_open_schedules_browser_for_docs_or_frontend(self) -> None:
        with (
            mock.patch("prisk.cli.serve_cli._schedule_browser_open") as mock_open,
            mock.patch("prisk.cli.serve_cli.uvicorn.run"),
        ):
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = cli_main.main(["serve", "--no-samples", "--port", "8899", "--open"])
        self.assertEqual(code, serve_cli.EXIT_OK)
        mock_open.assert_called_once()
        kwargs = mock_open.call_args.kwargs
        self.assertEqual(kwargs["port"], 8899)
        self.assertEqual(kwargs["url"], "http://127.0.0.1:8899/docs")

        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = 0
        with (
            mock.patch("prisk.cli.serve_cli._start_frontend_process", return_value=fake_proc),
            mock.patch("prisk.cli.serve_cli._schedule_browser_open") as mock_open_fe,
            mock.patch("prisk.cli.serve_cli.uvicorn.run"),
        ):
            stdout2 = io.StringIO()
            with contextlib.redirect_stdout(stdout2):
                code2 = cli_main.main(
                    ["serve", "--no-samples", "--with-frontend", "--frontend-port", "3123", "--open"]
                )
        self.assertEqual(code2, serve_cli.EXIT_OK)
        mock_open_fe.assert_called_once()
        fe_kwargs = mock_open_fe.call_args.kwargs
        self.assertEqual(fe_kwargs["port"], 3123)
        self.assertEqual(fe_kwargs["url"], "http://localhost:3123")

    def test_start_frontend_requires_node_modules_and_stop_process_kills_windows_tree(self) -> None:
        tmp_root = make_temp_dir("prisk-fe-missing-")
        try:
            (tmp_root / "frontend").mkdir()
            (tmp_root / "frontend" / "package.json").write_text("{}", encoding="utf-8")
            with mock.patch("prisk.cli.serve_cli.project_root", return_value=tmp_root):
                with self.assertRaises(FileNotFoundError) as ctx:
                    serve_cli._start_frontend_process(api_host="127.0.0.1", api_port=8765, frontend_port=3000)
            self.assertIn("npm --prefix frontend ci", str(ctx.exception))
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)

        fake_nt_proc = mock.MagicMock()
        fake_nt_proc.poll.return_value = None
        fake_nt_proc.pid = 43210
        with (
            mock.patch("prisk.cli.serve_cli.os.name", "nt"),
            mock.patch("prisk.cli.serve_cli.subprocess.run") as mock_taskkill,
        ):
            serve_cli._stop_process(fake_nt_proc)
        mock_taskkill.assert_called_once()
        self.assertEqual(mock_taskkill.call_args.args[0], ["taskkill", "/PID", "43210", "/T", "/F"])
        fake_nt_proc.wait.assert_called_once()

    def test_top_level_version_flag(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as ctx:
                cli_main.main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("prisk 2.1.0", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
