"""CLI and service integration tests for Task 031 formal evaluation toolchain."""

from __future__ import annotations

import base64
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from prisk.cli.eval_cli import main as eval_main
from prisk.evaluation.runner import materialize_two_commit_repo


def _encode_b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _build_mock_gh(repo: str = "saleor/saleor") -> Any:
    """Create a deterministic in-memory GitHub REST response stub for `sample` & `materialize`."""
    sha_base = "1" * 40
    sha_head = "2" * 40
    sha_merge = "3" * 40

    pr_catalog: dict[int, dict[str, Any]] = {
        19: {
            "number": 19,
            "title": "Historical v1.0 excluded PR",
            "html_url": f"https://github.com/{repo}/pull/19",
            "user": {"login": "alice", "type": "User"},
            "merged_at": "2023-05-01T00:00:00Z",
            "base": {"sha": sha_base},
            "head": {"sha": sha_head},
            "merge_commit_sha": sha_merge,
            "changed_files": 2,
            "additions": 10,
            "deletions": 2,
            "files": [{"filename": "app/views.py", "status": "modified"}],
        },
        401: {
            "number": 401,
            "title": "chore(deps): bump django",
            "html_url": f"https://github.com/{repo}/pull/401",
            "user": {"login": "dependabot[bot]", "type": "Bot"},
            "merged_at": "2023-05-02T00:00:00Z",
            "base": {"sha": sha_base},
            "head": {"sha": sha_head},
            "merge_commit_sha": sha_merge,
            "changed_files": 1,
            "additions": 2,
            "deletions": 2,
            "files": [{"filename": "pyproject.toml", "status": "modified"}],
        },
        402: {
            "number": 402,
            "title": "Release v4.2.0",
            "html_url": f"https://github.com/{repo}/pull/402",
            "user": {"login": "maintainer", "type": "User"},
            "merged_at": "2023-05-03T00:00:00Z",
            "base": {"sha": sha_base},
            "head": {"sha": sha_head},
            "merge_commit_sha": sha_merge,
            "changed_files": 3,
            "additions": 5,
            "deletions": 1,
            "files": [{"filename": "app/version.py", "status": "modified"}],
        },
        403: {
            "number": 403,
            "title": "Update README docs",
            "html_url": f"https://github.com/{repo}/pull/403",
            "user": {"login": "bob", "type": "User"},
            "merged_at": "2023-05-04T00:00:00Z",
            "base": {"sha": sha_base},
            "head": {"sha": sha_head},
            "merge_commit_sha": sha_merge,
            "changed_files": 1,
            "additions": 8,
            "deletions": 1,
            "files": [{"filename": "README.md", "status": "modified"}],
        },
        404: {
            "number": 404,
            "title": "Update checkout endpoint",
            "html_url": f"https://github.com/{repo}/pull/404",
            "user": {"login": "carol", "type": "User"},
            "merged_at": "2023-05-05T00:00:00Z",
            "base": {"sha": sha_base},
            "head": {"sha": sha_head},
            "merge_commit_sha": sha_merge,
            "changed_files": 2,
            "additions": 12,
            "deletions": 4,
            "files": [
                {"filename": "saleor/checkout/views.py", "status": "modified"},
                {"filename": "saleor/legacy_mod.py", "status": "renamed", "previous_filename": "saleor/old_mod.py"},
            ],
        },
        405: {
            "number": 405,
            "title": "Add large inventory sync",
            "html_url": f"https://github.com/{repo}/pull/405",
            "user": {"login": "dave", "type": "User"},
            "merged_at": "2023-05-06T00:00:00Z",
            "base": {"sha": sha_base},
            "head": {"sha": sha_head},
            "merge_commit_sha": sha_merge,
            "changed_files": 25,
            "additions": 120,
            "deletions": 10,
            "files": [{"filename": "saleor/inventory/service.py", "status": "added"}],
        },
    }

    contents: dict[tuple[str, str], str] = {
        ("saleor/checkout/views.py", sha_base): _encode_b64("def checkout(request):\n    return 1\n"),
        ("saleor/checkout/views.py", sha_merge): _encode_b64(
            "def checkout(request, coupon=None):\n    try:\n        return int(coupon or 0)\n    except:\n        pass\n"
        ),
        ("saleor/old_mod.py", sha_base): _encode_b64("A = 1\nB = 2\nC = 3\nD = 4\nVALUE = 1\n"),
        ("saleor/legacy_mod.py", sha_merge): _encode_b64("A = 1\nB = 2\nC = 3\nD = 4\nVALUE = 2\n"),
    }

    def runner(args: list[str]) -> Any:
        endpoint = args[1] if len(args) > 1 and args[0] == "api" else args[0]
        if endpoint.startswith("search/issues?"):
            return {"items": [{"number": n} for n in sorted(pr_catalog)]}
        for num, detail in pr_catalog.items():
            if endpoint == f"repos/{repo}/pulls/{num}":
                return detail
            if endpoint.startswith(f"repos/{repo}/pulls/{num}/files"):
                return detail["files"]
            if endpoint == f"repos/{repo}/commits/{sha_merge}":
                return {"sha": sha_merge, "parents": [{"sha": sha_base}]}
        if f"repos/{repo}/contents/" in endpoint:
            path_part, ref_part = endpoint.split("contents/", 1)[1].split("?ref=", 1)
            encoded = contents.get((path_part, ref_part))
            if encoded is None:
                raise RuntimeError(f"missing content for {path_part}@{ref_part}")
            return {"encoding": "base64", "content": encoded}
        raise RuntimeError(f"unexpected gh api call: {endpoint}")

    return runner


def _run_cli(func: Any, argv: list[str], **kwargs: Any) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        code = func(argv, **kwargs)
    return code, stdout_buf.getvalue(), stderr_buf.getvalue()


class EvalCliTests(unittest.TestCase):
    def test_sync_exclusion_check_and_isolation_gate(self) -> None:
        code, stdout, stderr = _run_cli(eval_main, ["sync-exclusion", "--check"])
        self.assertEqual(code, 0, stderr)
        payload = json.loads(stdout)
        self.assertEqual(payload["count"], 136)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            overlap_file = tmp_path / "bad.jsonl"
            overlap_file.write_text(
                json.dumps({
                    "repo": "netbox-community/netbox",
                    "pr_number": 23175,
                    "track": "track_a_random",
                    "base_sha": "a" * 40,
                    "head_sha": "b" * 40,
                }) + "\n",
                encoding="utf-8",
            )
            bad_code, bad_stdout, _ = _run_cli(eval_main, ["check-isolation", str(overlap_file), "--require-track"])
            self.assertEqual(bad_code, 1)
            self.assertFalse(json.loads(bad_stdout)["ok"])

            clean_a = tmp_path / "track_a.jsonl"
            clean_b = tmp_path / "track_b.jsonl"
            clean_a.write_text(
                json.dumps({
                    "repo": "netbox-community/netbox",
                    "pr_number": 31001,
                    "track": "track_a_random",
                    "base_sha": "a" * 40,
                    "head_sha": "b" * 40,
                }) + "\n",
                encoding="utf-8",
            )
            clean_b.write_text(
                json.dumps({
                    "repo": "netbox-community/netbox",
                    "pr_number": 31001,
                    "track": "track_b_targeted",
                    "base_sha": "a" * 40,
                    "head_sha": "b" * 40,
                }) + "\n",
                encoding="utf-8",
            )
            ok_code, ok_stdout, _ = _run_cli(eval_main, ["check-isolation", str(clean_a), "--require-track"])
            self.assertEqual(ok_code, 0)
            self.assertTrue(json.loads(ok_stdout)["ok"])

            # Cross-file duplicate PR number between Track A and Track B must be rejected.
            dup_code, dup_stdout, _ = _run_cli(eval_main, ["check-isolation", str(clean_a), str(clean_b), "--require-track"])
            self.assertEqual(dup_code, 1)
            self.assertFalse(json.loads(dup_stdout)["ok"])

    def test_sample_dry_run_and_write_with_mock_gh_and_exclude_from(self) -> None:
        stub = _build_mock_gh("netbox-community/netbox")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_jsonl = tmp_path / "track_a.jsonl"
            out_manifest = tmp_path / "track_a_manifest.json"
            dry_code, dry_out, dry_err = _run_cli(
                eval_main,
                [
                    "sample",
                    "--repo", "netbox-community/netbox",
                    "--track", "track_a_random",
                    "--count", "2",
                    "--window", "2023-01-01..2023-12-31",
                    "--dry-run",
                    "--output", str(out_jsonl),
                ],
                gh_runner=stub,
            )
            self.assertEqual(dry_code, 0, dry_err)
            dry_payload = json.loads(dry_out)
            self.assertTrue(dry_payload["dry_run"])
            self.assertEqual(dry_payload["preview_pr_numbers"], [404, 405])
            self.assertFalse(out_jsonl.exists())

            write_code, write_out, write_err = _run_cli(
                eval_main,
                [
                    "sample",
                    "--repo", "netbox-community/netbox",
                    "--track", "track_a_random",
                    "--count", "1",
                    "--window", "2023-01-01..2023-12-31",
                    "--output", str(out_jsonl),
                    "--manifest", str(out_manifest),
                ],
                gh_runner=stub,
            )
            self.assertEqual(write_code, 0, write_err)
            manifest = json.loads(out_manifest.read_text(encoding="utf-8"))
            self.assertEqual(manifest["selected_count"], 1)
            self.assertTrue(manifest["isolation"]["ok"])
            first_selected = json.loads(out_jsonl.read_text(encoding="utf-8").strip())["pr_number"]

            # Track B excluding Track A picks the remaining eligible PR without overlap.
            track_b_jsonl = tmp_path / "track_b.jsonl"
            b_code, _, b_err = _run_cli(
                eval_main,
                [
                    "sample",
                    "--repo", "netbox-community/netbox",
                    "--track", "track_b_targeted",
                    "--term", "checkout",
                    "--count", "2",
                    "--window", "2023-01-01..2023-12-31",
                    "--exclude-from", str(out_jsonl),
                    "--output", str(track_b_jsonl),
                ],
                gh_runner=stub,
            )
            self.assertEqual(b_code, 0, b_err)
            b_numbers = [json.loads(line)["pr_number"] for line in track_b_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertNotIn(first_selected, b_numbers)
            self.assertEqual(len(b_numbers), 1)

    def test_run_batch_stage08_resume_blob_fallback_and_hit_slices_export(self) -> None:
        sha_base = "a" * 40
        sha_head = "b" * 40
        sha_merge = "c" * 40
        blob_sha = "d" * 40
        repo = "DefectDojo/django-DefectDojo"

        def mock_gh(args: list[str]) -> Any:
            endpoint = args[1]
            if endpoint == f"repos/{repo}/pulls/8801":
                return {"number": 8801, "merge_commit_sha": sha_merge}
            if endpoint == f"repos/{repo}/commits/{sha_merge}":
                return {"sha": sha_merge, "parents": [{"sha": sha_base}]}
            if endpoint == f"repos/{repo}/pulls/8801/files?per_page=100":
                return [
                    {"filename": "dojo/api_v2/views.py", "status": "modified"},
                    {"filename": "dojo/static/logo.png", "status": "added"},
                ]
            if endpoint.startswith(f"repos/{repo}/contents/dojo/api_v2/views.py"):
                if f"ref={sha_base}" in endpoint:
                    # Simulate >1MB contents API response forcing git/blobs/{sha} fallback
                    return {"encoding": "none", "sha": blob_sha}
                return {
                    "encoding": "base64",
                    "content": _encode_b64(
                        "from rest_framework.permissions import AllowAny\n"
                        "class FindingViewSet:\n"
                        "    permission_classes = [AllowAny]\n"
                        "    def run(self):\n"
                        "        try:\n"
                        "            return 1\n"
                        "        except:\n"
                        "            pass\n"
                    ),
                }
            if endpoint == f"repos/{repo}/git/blobs/{blob_sha}":
                return {
                    "encoding": "base64",
                    "content": _encode_b64(
                        "from rest_framework.permissions import IsAuthenticated\n"
                        "class FindingViewSet:\n"
                        "    permission_classes = [IsAuthenticated]\n"
                    ),
                }
            if endpoint.startswith(f"repos/{repo}/contents/dojo/static/logo.png"):
                raise RuntimeError("binary asset unavailable")
            raise AssertionError(f"Unexpected mock gh call: {args}")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            dataset_jsonl = tmp_path / "defectdojo.jsonl"
            dataset_jsonl.write_text(
                json.dumps({
                    "repo": repo,
                    "pr_number": 8801,
                    "track": "external_control",
                    "cohort": "defectdojo_drf",
                    "title": "Open endpoint for testing",
                    "url": f"https://github.com/{repo}/pull/8801",
                    "base_sha": sha_base,
                    "head_sha": sha_head,
                    "merge_commit_sha": sha_merge,
                }) + "\n",
                encoding="utf-8",
            )
            reports_jsonl = tmp_path / "reports.jsonl"
            code, out, err = _run_cli(
                eval_main,
                ["run-batch", str(dataset_jsonl), "--preset", "balanced", "--output", str(reports_jsonl)],
                gh_runner=mock_gh,
            )
            self.assertEqual(code, 0, err)
            batch_summary = json.loads(out)
            self.assertEqual(batch_summary["ok_prs"], 1)
            self.assertEqual(batch_summary["newly_ok_prs"], 1)
            self.assertEqual(batch_summary["reused_ok_prs"], 0)

            # Second run-batch with resume reuses cached ok record without invoking gh_runner
            def fail_gh(args: list[str]) -> Any:
                raise AssertionError(f"Should not call gh during resume: {args}")

            code2, out2, err2 = _run_cli(
                eval_main,
                ["run-batch", str(dataset_jsonl), "--preset", "balanced", "--output", str(reports_jsonl)],
                gh_runner=fail_gh,
            )
            self.assertEqual(code2, 0, err2)
            batch_summary2 = json.loads(out2)
            self.assertEqual(batch_summary2["reused_ok_prs"], 1)
            self.assertEqual(batch_summary2["newly_ok_prs"], 0)

            # Aggregate directly from --reports and export transparent Hit slices
            agg_json = tmp_path / "health.json"
            agg_md = tmp_path / "health.md"
            slices_md = tmp_path / "hit-slices.md"
            ca, _, ea = _run_cli(
                eval_main,
                [
                    "aggregate",
                    "--reports", str(reports_jsonl),
                    "--preset", "security_focus",
                    "--preset", "balanced",
                    "--json-output", str(agg_json),
                    "--markdown-output", str(agg_md),
                    "--hit-slices-output", str(slices_md),
                ],
            )
            self.assertEqual(ca, 0, ea)
            agg_data = json.loads(agg_json.read_text(encoding="utf-8"))
            self.assertIn("defectdojo_drf", agg_data["outcomes"]["by_cohort"])
            self.assertEqual(agg_data["outcomes"]["gatekeeper_lift_prs"], 1)
            self.assertTrue(slices_md.is_file())
            slices_text = slices_md.read_text(encoding="utf-8")
            self.assertIn("auth.drf_permission_policy_downgrade", slices_text)
            self.assertIn("permission_classes = [AllowAny]", slices_text)

            # compare-presets directly on --reports
            cmp_json = tmp_path / "cmp.json"
            cc, _, ec = _run_cli(
                eval_main,
                ["compare-presets", "--reports", str(reports_jsonl), "--json-output", str(cmp_json)],
            )
            self.assertEqual(cc, 0, ec)
            self.assertEqual(len(json.loads(cmp_json.read_text(encoding="utf-8"))["runs"]), 4)

            # calibration-report directly on --reports
            cal_json = tmp_path / "calibration.json"
            cal_md = tmp_path / "calibration.md"
            ccal, _, ecal = _run_cli(
                eval_main,
                [
                    "calibration-report",
                    "--reports", str(reports_jsonl),
                    "--json-output", str(cal_json),
                    "--markdown-output", str(cal_md),
                ],
            )
            self.assertEqual(ccal, 0, ecal)
            cal_data = json.loads(cal_json.read_text(encoding="utf-8"))
            self.assertEqual(cal_data["schema_version"], "prisk.eval.calibration.v1")
            self.assertEqual(cal_data["gatekeeper_ablation"]["net_upgraded_prs"], 1)
            self.assertIn("Gatekeeper 一票抬升单刀消融", cal_md.read_text(encoding="utf-8"))

            # build-samples produces a compressed full-diff interactive sample bundle
            bundle_gz = tmp_path / "samples.jsonl.gz"
            cb, bout, berr = _run_cli(
                eval_main,
                ["build-samples", str(dataset_jsonl), "--output", str(bundle_gz)],
                gh_runner=mock_gh,
            )
            self.assertEqual(cb, 0, berr)
            bundle_summary = json.loads(bout)
            self.assertEqual(bundle_summary["ok_prs"], 1)
            self.assertTrue(bundle_gz.is_file())

            # distribution-audit directly on --reports
            dist_json = tmp_path / "dist.json"
            dist_md = tmp_path / "dist.md"
            cd, dout, derr = _run_cli(
                eval_main,
                [
                    "distribution-audit",
                    "--reports", str(reports_jsonl),
                    "--trials", "3",
                    "--json-output", str(dist_json),
                    "--markdown-output", str(dist_md),
                ],
            )
            self.assertEqual(cd, 0, derr)
            dist_payload = json.loads(dist_json.read_text(encoding="utf-8"))
            self.assertEqual(dist_payload["schema_version"], "prisk.eval.distribution-audit.v1")
            self.assertIn("右偏长尾", dist_md.read_text(encoding="utf-8"))

            # v22-report directly on --reports
            v22_json = tmp_path / "v22.json"
            v22_md = tmp_path / "v22.md"
            v22_slices = tmp_path / "v22_slices.md"
            cv22, v22out, v22err = _run_cli(
                eval_main,
                [
                    "v22-report",
                    "--reports", str(reports_jsonl),
                    "--json-output", str(v22_json),
                    "--markdown-output", str(v22_md),
                    "--hit-slices-output", str(v22_slices),
                ],
            )
            self.assertEqual(cv22, 0, v22err)
            v22_cli_summary = json.loads(v22out)
            self.assertEqual(v22_cli_summary["schema_version"], "prisk.eval.v22-validation.v1")
            self.assertTrue(v22_json.is_file())
            self.assertTrue(v22_md.is_file())
            self.assertTrue(v22_slices.is_file())

            # Isolation gate blocks excluded NetBox historical PR #19
            bad_jsonl = tmp_path / "bad.jsonl"
            bad_jsonl.write_text(
                json.dumps({
                    "repo": "netbox-community/netbox",
                    "pr_number": 19,
                    "track": "track_a_random",
                    "base_sha": sha_base,
                    "head_sha": sha_head,
                }) + "\n",
                encoding="utf-8",
            )
            bad_code, _, _ = _run_cli(
                eval_main,
                ["run-batch", str(bad_jsonl), "--output", str(tmp_path / "bad_out.jsonl")],
                gh_runner=fail_gh,
            )
            self.assertEqual(bad_code, 1)


if __name__ == "__main__":
    unittest.main()
