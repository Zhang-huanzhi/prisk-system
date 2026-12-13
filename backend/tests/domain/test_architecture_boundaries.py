"""Automated static architecture boundary, dependency direction, and legacy-purge guards."""

from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path

from prisk.domain.rules import DEFAULT_RULE_REGISTRY
from prisk.paths import project_root, rule_registry_path


_FORBIDDEN_SYMBOLS_RE = re.compile(
    r"stage0[0-9]|legacy_baseline|framework_upgrade|PRESET_FRAMEWORK_UPGRADE|demo_service|DemoData"
    r"|test_collaboration_weight|test_collaboration_enabled"
    r"|api\.signature_changed|auth\.permission_structure_changed"
    r"|data\.transaction_structure_changed|config\.configuration_structure_changed"
    r"|code\.exception_structure_changed"
)


def _imported_prisk_top_packages(file_path: Path, package_root: Path) -> set[str]:
    """Return top-level ``prisk.<pkg>`` names imported by ``file_path`` (relative or absolute)."""
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    rel_parts = file_path.relative_to(package_root).with_suffix("").parts
    current_pkg_parts = rel_parts[:-1] if rel_parts[-1] != "__init__" else rel_parts[:-1]

    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if len(parts) >= 2 and parts[0] == "prisk":
                    imported.add(parts[1])
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                up = node.level - 1
                base = current_pkg_parts[: len(current_pkg_parts) - up] if up <= len(current_pkg_parts) else ()
                target_parts = (*base, *(node.module.split(".") if node.module else ()))
                if target_parts:
                    imported.add(target_parts[0])
                elif node.names:
                    for alias in node.names:
                        imported.add(alias.name)
            elif node.module:
                parts = node.module.split(".")
                if len(parts) >= 2 and parts[0] == "prisk":
                    imported.add(parts[1])
    return imported


class ArchitectureBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = project_root()
        self.prisk_root = self.root / "backend" / "prisk"
        self.frontend_src = self.root / "frontend" / "src"

    def test_domain_has_zero_imports_from_outer_layers(self) -> None:
        forbidden = {"adapters", "services", "evaluation", "cli"}
        violations: list[str] = []
        for py_file in sorted((self.prisk_root / "domain").rglob("*.py")):
            hits = _imported_prisk_top_packages(py_file, self.prisk_root) & forbidden
            if hits:
                violations.append(f"{py_file.relative_to(self.root)} imports {sorted(hits)}")
        self.assertEqual(violations, [], f"Domain layer must not depend on outer layers: {violations}")

    def test_online_layers_have_zero_imports_from_evaluation(self) -> None:
        violations: list[str] = []
        for layer in ("domain", "services", "adapters"):
            for py_file in sorted((self.prisk_root / layer).rglob("*.py")):
                hits = _imported_prisk_top_packages(py_file, self.prisk_root) & {"evaluation"}
                if hits:
                    violations.append(f"{py_file.relative_to(self.root)} imports evaluation")
        self.assertEqual(violations, [], f"Online layers must remain decoupled from evaluation: {violations}")

    def test_zero_stage0x_and_legacy_symbols_across_backend_and_frontend(self) -> None:
        violations: list[str] = []
        targets = list(self.prisk_root.rglob("*.py")) + [
            p for p in self.frontend_src.rglob("*") if p.suffix in {".ts", ".tsx"}
        ]
        for path in sorted(targets):
            text = path.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), start=1):
                match = _FORBIDDEN_SYMBOLS_RE.search(line)
                if match:
                    violations.append(f"{path.relative_to(self.root)}:{lineno}: matched {match.group(0)!r}")
        self.assertEqual(violations, [], "\n".join(violations))

    def test_rule_registry_is_single_source_bijection_with_json(self) -> None:
        raw = json.loads(rule_registry_path().read_text(encoding="utf-8-sig"))
        active_json = {
            item["rule_id"]: item
            for item in raw["rules"]
            if item.get("lifecycle") in {"implemented", "validated"}
        }
        self.assertEqual(len(DEFAULT_RULE_REGISTRY.specs()), 36)
        self.assertEqual(DEFAULT_RULE_REGISTRY.rule_id_set(), set(active_json))
        self.assertEqual(len(DEFAULT_RULE_REGISTRY.collector_groups()), 6)
        self.assertEqual(
            set(DEFAULT_RULE_REGISTRY.gatekeeper_specs()),
            {
                "data.django_destructive_migration",
                "auth.drf_permission_policy_downgrade",
                "config.drf_global_settings_weakened",
            },
        )
        self.assertEqual(
            set(DEFAULT_RULE_REGISTRY.param_schemas()),
            {"code.deep_control_flow", "code.hardcoded_secret"},
        )
        for spec in DEFAULT_RULE_REGISTRY.specs():
            reg = active_json[spec.rule_id]
            self.assertEqual(spec.name, reg["name"])
            self.assertEqual(spec.severity, reg["classification"]["severity"].lower())
            self.assertEqual(spec.gatekeeper, bool(reg["classification"]["gatekeeper"]))

    def test_framework_bases_has_zero_netbox_hardcoding(self) -> None:
        fb_path = self.prisk_root / "domain" / "ast" / "framework_bases.py"
        content = fb_path.read_text(encoding="utf-8")
        for forbidden_base in ("NetBoxModelViewSet", "PrimaryModelSerializer", "NetBoxModel"):
            self.assertNotIn(
                forbidden_base,
                content,
                f"Generic framework_bases.py must not hardcode repository-specific class {forbidden_base!r}",
            )


if __name__ == "__main__":
    unittest.main()
