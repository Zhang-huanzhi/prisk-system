"""Automated static architecture boundary, dependency direction, and legacy-purge guards."""

from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path

from prisk.domain.rules import (
    BREAKING_IMPACTS,
    DEFAULT_PACK_REGISTRY,
    DEFAULT_RULE_REGISTRY,
    QUALITY_ATTRS,
)
from prisk.paths import project_root, rule_registry_path


_FORBIDDEN_SYMBOLS_RE = re.compile(
    r"stage0[0-9]|legacy_baseline|framework_upgrade|PRESET_FRAMEWORK_UPGRADE|demo_service|DemoData"
    r"|test_collaboration_weight|test_collaboration_enabled"
    r"|api\.signature_changed|auth\.permission_structure_changed"
    r"|data\.transaction_structure_changed|config\.configuration_structure_changed"
    r"|code\.exception_structure_changed"
)

_FORBIDDEN_FRAMEWORK_LITERALS_RE = re.compile(
    r"\b(?:DeleteModel|RemoveField|permission_classes|AllowAny|DEFAULT_PERMISSION_CLASSES"
    r"|REST_FRAMEWORK|FastAPI|drop_table|drop_column|django|drf)\b"
)


def _imported_prisk_modules(file_path: Path, package_root: Path) -> set[str]:
    """Return dotted ``prisk.*`` target module names imported by ``file_path`` (relative or absolute)."""
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    rel_parts = file_path.relative_to(package_root).with_suffix("").parts
    current_pkg_parts = rel_parts[:-1]

    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "prisk" or alias.name.startswith("prisk."):
                    imported.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                up = node.level - 1
                base = current_pkg_parts[: len(current_pkg_parts) - up] if up <= len(current_pkg_parts) else ()
                target_parts = (*base, *(node.module.split(".") if node.module else ()))
                prefix = ".".join(("prisk", *target_parts))
                imported.add(prefix)
                if node.names:
                    for alias in node.names:
                        if alias.name != "*":
                            imported.add(f"{prefix}.{alias.name}" if prefix else alias.name)
            elif node.module and (node.module == "prisk" or node.module.startswith("prisk.")):
                imported.add(node.module)
                if node.names:
                    for alias in node.names:
                        if alias.name != "*":
                            imported.add(f"{node.module}.{alias.name}")
    return imported


def _imported_prisk_top_packages(file_path: Path, package_root: Path) -> set[str]:
    out: set[str] = set()
    for module in _imported_prisk_modules(file_path, package_root):
        parts = module.split(".")
        if len(parts) >= 2 and parts[0] == "prisk":
            out.add(parts[1])
    return out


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

    def test_rules_core_has_zero_imports_from_packs(self) -> None:
        core_dir = self.prisk_root / "domain" / "rules" / "core"
        violations: list[str] = []
        for py_file in sorted(core_dir.rglob("*.py")):
            hits = [
                mod for mod in _imported_prisk_modules(py_file, self.prisk_root)
                if mod == "prisk.domain.rules.packs" or mod.startswith("prisk.domain.rules.packs.")
            ]
            if hits:
                violations.append(f"{py_file.relative_to(self.root)} imports {sorted(hits)}")
        self.assertEqual(violations, [], f"domain/rules/core must never import packs: {violations}")

    def test_pack_cross_imports_respect_requires_dag(self) -> None:
        packs_dir = self.prisk_root / "domain" / "rules" / "packs"
        known_packs = set(DEFAULT_PACK_REGISTRY.pack_ids())
        violations: list[str] = []
        for pack_id in sorted(known_packs):
            manifest = DEFAULT_PACK_REGISTRY.manifest(pack_id)
            assert manifest is not None
            allowed = set(manifest.requires) | {pack_id}
            for py_file in sorted((packs_dir / pack_id).rglob("*.py")):
                for mod in _imported_prisk_modules(py_file, self.prisk_root):
                    prefix = "prisk.domain.rules.packs."
                    if not mod.startswith(prefix):
                        continue
                    target = mod[len(prefix):].split(".", 1)[0]
                    if target in known_packs and target not in allowed:
                        violations.append(
                            f"{py_file.relative_to(self.root)} imports pack {target!r} not in requires={manifest.requires}"
                        )
        self.assertEqual(violations, [], "\n".join(violations))

    def test_core_engine_and_gatekeeper_have_zero_framework_or_rule_literals(self) -> None:
        strict_targets = [
            self.prisk_root / "domain" / "rules" / "core" / "engine.py",
            self.prisk_root / "domain" / "scoring" / "gatekeeper.py",
        ]
        detector_targets = [
            self.prisk_root / "domain" / "rules" / "core" / "stack_detector.py",
        ]
        active_rule_ids = set(DEFAULT_RULE_REGISTRY.rule_id_set())
        known_packs = set(DEFAULT_PACK_REGISTRY.pack_ids())
        framework_packs = {
            m.pack_id for m in DEFAULT_PACK_REGISTRY.manifests() if not m.always_on
        }
        violations: list[str] = []
        for path in (*strict_targets, *detector_targets):
            banned_packs = known_packs if path in strict_targets else framework_packs
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    val = node.value
                    if val in active_rule_ids or val in banned_packs:
                        violations.append(f"{path.relative_to(self.root)}:{node.lineno}: literal {val!r}")
                    if _FORBIDDEN_FRAMEWORK_LITERALS_RE.search(val):
                        violations.append(f"{path.relative_to(self.root)}:{node.lineno}: framework literal {val!r}")
            for lineno, line in enumerate(text.splitlines(), start=1):
                match = _FORBIDDEN_FRAMEWORK_LITERALS_RE.search(line)
                if match:
                    violations.append(f"{path.relative_to(self.root)}:{lineno}: matched {match.group(0)!r}")
        self.assertEqual(violations, [], "\n".join(violations))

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
        self.assertEqual(raw.get("schema_version"), "rule-registry.v2")
        active_json = {
            item["rule_id"]: item
            for item in raw["rules"]
            if item.get("lifecycle") in {"implemented", "validated"}
        }
        # Invariant checks instead of hardcoded rule/group counts.
        self.assertGreater(len(DEFAULT_PACK_REGISTRY.pack_ids()), 0)
        self.assertEqual(DEFAULT_RULE_REGISTRY.rule_id_set(), set(active_json))
        self.assertEqual(len(DEFAULT_RULE_REGISTRY.specs()), len(active_json))
        self.assertEqual(
            {c.name for c in DEFAULT_RULE_REGISTRY.collector_specs()},
            set(DEFAULT_PACK_REGISTRY.pack_ids()),
        )

        # GatekeeperHook targets must form a subset of gatekeeper=True active rules.
        gk_specs = DEFAULT_RULE_REGISTRY.gatekeeper_specs()
        hook_ids = {hook.rule_id for hook in DEFAULT_RULE_REGISTRY.gatekeeper_hooks()}
        self.assertTrue(hook_ids.issubset(gk_specs))
        for hook in DEFAULT_RULE_REGISTRY.gatekeeper_hooks():
            self.assertTrue(callable(getattr(hook, "detect", None)))

        binding_packs = DEFAULT_PACK_REGISTRY.binding_pack_map()
        for spec in DEFAULT_RULE_REGISTRY.specs():
            reg = active_json[spec.rule_id]
            cls = reg["classification"]
            self.assertEqual(spec.name, reg["name"])
            self.assertEqual(spec.severity, cls["severity"].lower())
            self.assertEqual(spec.gatekeeper, bool(cls["gatekeeper"]))
            self.assertEqual(spec.pack, cls["pack"])
            self.assertEqual(binding_packs[spec.rule_id], spec.pack)
            self.assertEqual(tuple(sorted(spec.requires)), tuple(sorted(cls["requires"])))
            self.assertIn(spec.quality_attr, QUALITY_ATTRS)
            self.assertIn(spec.breaking_impact, BREAKING_IMPACTS)
            manifest = DEFAULT_PACK_REGISTRY.manifest(spec.pack)
            self.assertIsNotNone(manifest)
            assert manifest is not None
            self.assertEqual(tuple(sorted(manifest.requires)), tuple(sorted(spec.requires)))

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
