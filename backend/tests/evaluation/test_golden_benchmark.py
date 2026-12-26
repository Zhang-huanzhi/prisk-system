"""End-to-end regression tests for the 24-rule closed-set golden benchmark suite."""

from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from prisk.cli.eval_cli import main as eval_cli_main
from prisk.evaluation.golden_benchmark import (
    BENCHMARK_SCHEMA_VERSION,
    IMPLEMENTED_RESEARCH_RULE_IDS,
    build_golden_cases,
    render_golden_benchmark_markdown,
    run_golden_benchmark,
)
from tests.support import make_temp_dir


class GoldenBenchmarkTests(unittest.TestCase):
    """Run the 24-rule golden benchmark once per class for fast, complete regression verification."""

    report: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = build_golden_cases()
        cls.report = run_golden_benchmark(cls.cases)

    def test_benchmark_covers_all_57_implemented_rules_with_three_terminals(self) -> None:
        self.assertEqual(len(IMPLEMENTED_RESEARCH_RULE_IDS), 57)
        by_rule: dict[str, set[str]] = {}
        for case in self.cases:
            by_rule.setdefault(case.rule_id, set()).add(case.kind)

        self.assertEqual(set(by_rule), set(IMPLEMENTED_RESEARCH_RULE_IDS))
        for rid, kinds in by_rule.items():
            self.assertTrue(
                {"positive", "negative", "unanalyzed"} <= kinds,
                f"{rid} missing required closed-set kinds: got {kinds}",
            )

    def test_all_golden_cases_pass_end_to_end(self) -> None:
        self.assertEqual(self.report["schema_version"], BENCHMARK_SCHEMA_VERSION)
        failures = [item for item in self.report["cases"] if not item["passed"]]
        self.assertEqual(
            failures,
            [],
            "Golden benchmark failures:\n"
            + "\n".join(f"- {f['case_id']}: {f['errors']}" for f in failures),
        )
        summary = self.report["summary"]
        self.assertTrue(summary["all_passed"])
        self.assertEqual(summary["rules_covered"], 57)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertGreaterEqual(summary["total_cases"], 183)

    def test_gatekeeper_and_threshold_special_cases_pass(self) -> None:
        specials = {item["case_id"]: item for item in self.report["cases"] if item["kind"] in ("gatekeeper", "threshold")}
        self.assertIn("gatekeeper.django_destructive_migration", specials)
        self.assertIn("gatekeeper.drf_permission_policy_downgrade", specials)
        self.assertIn("gatekeeper.drf_global_settings_permission_weakened", specials)
        self.assertIn("gatekeeper.fastapi_auth_dependency_removed", specials)
        self.assertIn("gatekeeper.alembic_destructive_migration", specials)
        self.assertIn("threshold.deep_control_flow_relaxed", specials)
        self.assertIn("threshold.hardcoded_secret_min_length", specials)
        for cid, item in specials.items():
            self.assertTrue(item["passed"], f"{cid} failed: {item['errors']}")

    def test_markdown_renderer_includes_all_24_rules(self) -> None:
        md = render_golden_benchmark_markdown(self.report)
        for rid in IMPLEMENTED_RESEARCH_RULE_IDS:
            self.assertIn(f"`{rid}`", md)
        self.assertIn("**PASS**", md)

    def test_eval_cli_golden_bench_writes_json_and_markdown(self) -> None:
        tmp = make_temp_dir("prisk-bench-cli-")
        self.addCleanup(shutil.rmtree, tmp, True)
        json_out = tmp / "report.json"
        md_out = tmp / "report.md"
        # Run CLI on a fast subset by patching run_golden_benchmark to reuse cls.report
        import prisk.cli.eval_cli as eval_cli_mod

        original = eval_cli_mod.run_golden_benchmark
        eval_cli_mod.run_golden_benchmark = lambda: self.report  # type: ignore[assignment]
        try:
            code = eval_cli_main([
                "golden-bench",
                "--json-output",
                str(json_out),
                "--markdown-output",
                str(md_out),
            ])
        finally:
            eval_cli_mod.run_golden_benchmark = original
        self.assertEqual(code, 0)
        self.assertTrue(json_out.is_file())
        self.assertTrue(md_out.is_file())
        loaded = json.loads(json_out.read_text(encoding="utf-8"))
        self.assertTrue(loaded["summary"]["all_passed"])


if __name__ == "__main__":
    unittest.main()
