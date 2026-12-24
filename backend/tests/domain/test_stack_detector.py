"""Unit tests for framework-agnostic L1 zero-config stack detection."""

from __future__ import annotations

import unittest

from prisk.domain.ports import SourceAccessError
from prisk.domain.rules import (
    DEFAULT_PACK_REGISTRY,
    SOURCE_ALWAYS_ON_ONLY,
    SOURCE_CLI_OR_API,
    SOURCE_IMPORT_FALLBACK,
    SOURCE_MANIFEST,
    SOURCE_PROJECT_CONFIG,
    PackManifest,
    PackRegistry,
    RuntimeRuleBinding,
    normalize_package_name,
    resolve_active_packs,
)


def _make_loader(files: dict[str, str]):
    def loader(sha: str, rel_path: str) -> str:
        key = f"{sha}:{rel_path}"
        if key in files:
            return files[key]
        if rel_path in files:
            return files[rel_path]
        raise SourceAccessError(f"missing {rel_path}")

    return loader


def _make_lister(paths: list[str]):
    def lister(sha: str, *, max_depth: int = 2) -> list[str]:
        _ = sha
        return sorted(p for p in paths if p.count("/") <= max_depth)

    return lister


class StackDetectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = PackRegistry([
            PackManifest(
                pack_id="core_lang",
                display_name="Core",
                description="always on",
                always_on=True,
                bindings=(RuntimeRuleBinding(rule_id="code.core_a", suggested_action="ok"),),
            ),
            PackManifest(
                pack_id="alpha",
                display_name="Alpha",
                description="base framework",
                pypi_packages=("alpha-web", "Alpha.Extras"),
                import_markers=("alpha_web",),
                bindings=(RuntimeRuleBinding(rule_id="api.alpha_route", suggested_action="ok"),),
            ),
            PackManifest(
                pack_id="beta",
                display_name="Beta",
                description="extension framework",
                requires=("alpha",),
                pypi_packages=("beta_rest",),
                import_markers=("beta_rest",),
                bindings=(RuntimeRuleBinding(rule_id="auth.beta_perm", suggested_action="ok"),),
            ),
        ])

    def test_pep503_normalization(self) -> None:
        self.assertEqual(normalize_package_name("My_Pkg.Core--Sub"), "my-pkg-core-sub")

    def test_l1_precedence_cli_over_config_over_manifest_over_import(self) -> None:
        files = {
            "pyproject.toml": '[project]\ndependencies = ["alpha-web>=1.0"]\n',
            "src/app.py": "import beta_rest.views\n",
        }
        changed = [{"new_path": "src/app.py", "is_python": True}]

        # 1. CLI/API beats config and manifest
        r_cli = resolve_active_packs(
            self.registry,
            explicit_packs=["beta"],
            config_packs=[],
            head_sha="h",
            source_loader=_make_loader(files),
            file_lister=_make_lister(["pyproject.toml"]),
            changed_files=changed,
        )
        self.assertEqual(r_cli.source, SOURCE_CLI_OR_API)
        self.assertEqual(r_cli.active_packs, ("core_lang", "alpha", "beta"))
        self.assertEqual(r_cli.skipped_packs, ())
        self.assertEqual(r_cli.excluded_by_stack, ())

        # 2. Empty explicit list yields always_on only
        r_empty = resolve_active_packs(
            self.registry,
            explicit_packs=[],
            config_packs=["beta"],
            head_sha="h",
            source_loader=_make_loader(files),
        )
        self.assertEqual(r_empty.source, SOURCE_CLI_OR_API)
        self.assertEqual(r_empty.active_packs, ("core_lang",))
        self.assertEqual(r_empty.skipped_packs, ("alpha", "beta"))
        self.assertEqual(r_empty.excluded_by_stack, ("api.alpha_route", "auth.beta_perm"))

        # 3. Project config beats manifest
        r_cfg = resolve_active_packs(
            self.registry,
            config_packs=["beta"],
            head_sha="h",
            source_loader=_make_loader(files),
            file_lister=_make_lister(["pyproject.toml"]),
            changed_files=changed,
        )
        self.assertEqual(r_cfg.source, SOURCE_PROJECT_CONFIG)
        self.assertEqual(r_cfg.active_packs, ("core_lang", "alpha", "beta"))

        # 4. Manifest beats import fallback (beta import ignored when pyproject exists without beta_rest)
        r_man = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(files),
            file_lister=_make_lister(["pyproject.toml"]),
            changed_files=changed,
        )
        self.assertEqual(r_man.source, SOURCE_MANIFEST)
        self.assertEqual(r_man.active_packs, ("core_lang", "alpha"))
        self.assertEqual(r_man.excluded_by_stack, ("auth.beta_perm",))

    def test_monorepo_depth_limit_and_runtime_unsupported_deps(self) -> None:
        files = {
            "backend/pyproject.toml": (
                "[project]\n"
                'dependencies = ["Alpha_Web[standard]>=2.0", "httpx>=0.27", "redis==5.0"]\n'
                "[project.optional-dependencies]\n"
                'dev = ["pytest>=8.0", "ruff>=0.4"]\n'
                'prod = ["gunicorn>=22"]\n'
                "[dependency-groups]\n"
                'test = ["coverage>=7"]\n'
            ),
            "backend/requirements-dev.txt": "mypy==1.10\n",
            "services/api/requirements.txt": (
                "# comment\n"
                "-r other.txt\n"
                "--index-url https://pypi.org/simple\n"
                "-e .\n"
                "celery[redis]>=5.3; python_version >= '3.11'  # broker\n"
            ),
            "a/b/c/pyproject.toml": '[project]\ndependencies = ["beta-rest>=1.0"]\n',
        }
        paths = list(files.keys())
        res = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(files),
            file_lister=_make_lister(paths),
        )
        self.assertEqual(res.source, SOURCE_MANIFEST)
        # Depth 3 a/b/c/pyproject.toml must be ignored, so beta is NOT activated.
        self.assertEqual(res.active_packs, ("core_lang", "alpha"))
        self.assertEqual(
            res.manifest_files,
            ("backend/pyproject.toml", "backend/requirements-dev.txt", "services/api/requirements.txt"),
        )
        self.assertEqual(
            res.detected_unsupported_deps,
            ("celery", "gunicorn", "httpx", "redis"),
        )

    def test_poetry_pipfile_and_setup_cfg_parsing(self) -> None:
        poetry_files = {
            "pyproject.toml": (
                "[tool.poetry.dependencies]\n"
                'python = "^3.12"\n'
                '"beta.rest" = "^2.0"\n'
                'cachetools = "^5.3"\n'
                "[tool.poetry.group.dev.dependencies]\n"
                'pytest = "^8.0"\n'
            ),
        }
        r_poetry = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(poetry_files),
            file_lister=_make_lister(["pyproject.toml"]),
        )
        self.assertEqual(r_poetry.active_packs, ("core_lang", "alpha", "beta"))
        self.assertEqual(r_poetry.detected_unsupported_deps, ("cachetools",))

        pipfile_files = {
            "Pipfile": '[packages]\nalpha-web = "*"\nstructlog = "*"\n[dev-packages]\nblack = "*"\n',
        }
        r_pip = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(pipfile_files),
            file_lister=_make_lister(["Pipfile"]),
        )
        self.assertEqual(r_pip.active_packs, ("core_lang", "alpha"))
        self.assertEqual(r_pip.detected_unsupported_deps, ("structlog",))

        setup_cfg_files = {
            "setup.cfg": (
                "[options]\n"
                "install_requires =\n"
                "    alpha-web>=1.0\n"
                "    pydantic>=2.0\n"
                "[options.extras_require]\n"
                "dev =\n"
                "    flake8\n"
            ),
        }
        r_cfg = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(setup_cfg_files),
            file_lister=_make_lister(["setup.cfg"]),
        )
        self.assertEqual(r_cfg.active_packs, ("core_lang", "alpha"))
        self.assertEqual(r_cfg.detected_unsupported_deps, ("pydantic",))

    def test_manifest_without_framework_match_does_not_fallback_to_imports(self) -> None:
        files = {
            "pyproject.toml": '[project]\nname = "plain"\ndependencies = ["click>=8.0"]\n',
            "app.py": "from alpha_web import app\n",
        }
        res = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(files),
            file_lister=_make_lister(["pyproject.toml"]),
            changed_files=[{"new_path": "app.py", "is_python": True}],
        )
        self.assertEqual(res.source, SOURCE_MANIFEST)
        self.assertEqual(res.active_packs, ("core_lang",))
        self.assertEqual(res.detected_unsupported_deps, ("click",))

    def test_import_fallback_and_always_on_when_no_manifests(self) -> None:
        files = {"app.py": "from beta_rest.views import Base\n"}
        r_fb = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader(files),
            file_lister=_make_lister(["app.py"]),
            changed_files=[{"new_path": "app.py", "is_python": True}],
        )
        self.assertEqual(r_fb.source, SOURCE_IMPORT_FALLBACK)
        self.assertEqual(r_fb.active_packs, ("core_lang", "alpha", "beta"))

        # Deleted file falls back to base_sha
        r_del = resolve_active_packs(
            self.registry,
            head_sha="h",
            base_sha="b",
            source_loader=_make_loader({"b:old.py": "import alpha_web\n"}),
            file_lister=_make_lister([]),
            changed_files=[{"old_path": "old.py", "new_path": None, "is_python": True}],
        )
        self.assertEqual(r_del.source, SOURCE_IMPORT_FALLBACK)
        self.assertEqual(r_del.active_packs, ("core_lang", "alpha"))

        r_none = resolve_active_packs(
            self.registry,
            head_sha="h",
            source_loader=_make_loader({"app.py": "import json\n"}),
            file_lister=_make_lister(["app.py"]),
            changed_files=[{"new_path": "app.py", "is_python": True}],
        )
        self.assertEqual(r_none.source, SOURCE_ALWAYS_ON_ONLY)
        self.assertEqual(r_none.active_packs, ("core_lang",))

    def test_unknown_explicit_pack_rejected_and_default_registry_closure(self) -> None:
        with self.assertRaises(ValueError):
            resolve_active_packs(self.registry, explicit_packs=["nonexistent"])

        res = resolve_active_packs(DEFAULT_PACK_REGISTRY, explicit_packs=["drf"])
        self.assertEqual(res.active_packs, ("python", "workflow", "django", "drf"))


if __name__ == "__main__":
    unittest.main()
