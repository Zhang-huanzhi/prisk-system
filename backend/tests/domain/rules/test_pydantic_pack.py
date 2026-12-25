"""Dedicated unit and end-to-end tests for the Pydantic Rule Pack (5 rules + cross-file base resolution)."""

from __future__ import annotations

import shutil
import unittest

from prisk.services.analysis_cache import clear_analysis_cache
from prisk.services.analysis_service import analyze_branches
from tests.support import git, make_temp_dir


class PydanticPackTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def _run_pair(
        self,
        base_files: dict[str, str],
        head_files: dict[str, str],
        *,
        packs: tuple[str, ...] = ("python", "workflow", "pydantic"),
    ) -> dict:
        repo = make_temp_dir("prisk-pydantic-pack-")
        self.addCleanup(shutil.rmtree, repo, True)
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.email", "test@example.com")
        git(repo, "config", "user.name", "Test")
        for rel, content in base_files.items():
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "base")
        git(repo, "checkout", "-b", "feature/change")
        for rel in set(base_files) - set(head_files):
            (repo / rel).unlink()
        for rel, content in head_files.items():
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "head")
        return analyze_branches(repo, "main", "feature/change", packs=packs)

    @staticmethod
    def _rule_outcome(report: dict, rule_id: str) -> dict:
        return next(item for item in report["rule_outcomes"] if item["rule_id"] == rule_id)

    def test_cross_file_base_model_inheritance_resolves_zero_config(self) -> None:
        base_schema = (
            "from pydantic import BaseModel\n\n"
            "class EntityBase(BaseModel):\n"
            "    id: int\n"
        )
        base = {
            "app/__init__.py": "",
            "app/base.py": base_schema,
            "app/users.py": (
                "from app.base import EntityBase\n\n"
                "class UserCreate(EntityBase):\n"
                "    email: str\n"
            ),
        }
        head = {
            "app/__init__.py": "",
            "app/base.py": base_schema,
            "app/users.py": (
                "from app.base import EntityBase\n\n"
                "class UserCreate(EntityBase):\n"
                "    email: str\n"
                "    org_code: str\n"
            ),
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.pydantic_required_field_added")["state"], "Hit")

    def test_sensitive_field_detected_via_same_file_generic_response_model_and_ignored_on_create(self) -> None:
        base = {
            "app/endpoints.py": (
                "from fastapi import APIRouter\n"
                "from pydantic import BaseModel\n\n"
                "router = APIRouter()\n\n"
                "class AccountPayload(BaseModel):\n"
                "    id: int\n\n"
                "class UserCreate(BaseModel):\n"
                "    email: str\n\n"
                "@router.get('/accounts', response_model=Page[AccountPayload])\n"
                "def list_accounts():\n"
                "    return []\n"
            )
        }
        head = {
            "app/endpoints.py": (
                "from fastapi import APIRouter\n"
                "from pydantic import BaseModel\n\n"
                "router = APIRouter()\n\n"
                "class AccountPayload(BaseModel):\n"
                "    id: int\n"
                "    api_secret: str\n\n"
                "class UserCreate(BaseModel):\n"
                "    email: str\n"
                "    password: str\n\n"
                "@router.get('/accounts', response_model=Page[AccountPayload])\n"
                "def list_accounts():\n"
                "    return []\n"
            )
        }
        report = self._run_pair(base, head, packs=("python", "workflow", "fastapi", "pydantic"))
        self.assertEqual(self._rule_outcome(report, "auth.pydantic_sensitive_field_exposed")["state"], "Hit")
        hits = [f for f in report["findings"] if f["rule_id"] == "auth.pydantic_sensitive_field_exposed"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["evidence"][0]["model_name"], "AccountPayload")
        self.assertTrue(hits[0]["evidence"][0]["referenced_by_response_model"])

    def test_validator_target_dropped_and_pattern_weakened(self) -> None:
        base = {
            "app/schemas.py": (
                "from pydantic import BaseModel, Field, field_validator\n\n"
                "class Profile(BaseModel):\n"
                "    slug: str = Field(pattern='^[a-z0-9-]+$')\n"
                "    bio: str = ''\n\n"
                "    @field_validator('slug', 'bio')\n"
                "    @classmethod\n"
                "    def strip_text(cls, v: str) -> str:\n"
                "        return v.strip()\n"
            )
        }
        head = {
            "app/schemas.py": (
                "from pydantic import BaseModel, Field, field_validator\n\n"
                "class Profile(BaseModel):\n"
                "    slug: str = Field(pattern='.*')\n"
                "    bio: str = ''\n\n"
                "    @field_validator('slug')\n"
                "    @classmethod\n"
                "    def strip_text(cls, v: str) -> str:\n"
                "        return v.strip()\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.pydantic_validator_removed_or_weakened")["state"], "Hit")
        finding = next(f for f in report["findings"] if f["rule_id"] == "api.pydantic_validator_removed_or_weakened")
        self.assertGreaterEqual(len(finding["evidence"][0]["weakened_constraints"]), 2)

    def test_base_settings_env_rollback_and_hardcoded_secret_default(self) -> None:
        base = {
            "app/settings.py": (
                "from pydantic_settings import BaseSettings\n\n"
                "class AppSettings(BaseSettings):\n"
                "    app_env: str = 'production'\n"
                "    secret_key: str\n"
            )
        }
        head = {
            "app/settings.py": (
                "from pydantic_settings import BaseSettings\n\n"
                "class AppSettings(BaseSettings):\n"
                "    app_env: str = 'development'\n"
                "    secret_key: str = 'dev-insecure-default'\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "config.pydantic_settings_weakened")["state"], "Hit")
        finding = next(f for f in report["findings"] if f["rule_id"] == "config.pydantic_settings_weakened")
        self.assertEqual(len(finding["evidence"][0]["weakened_settings"]), 2)

    def test_pure_deletion_of_field_and_validator_hits(self) -> None:
        base = {
            "app/schemas.py": (
                "from pydantic import BaseModel, field_validator\n\n"
                "class UserOut(BaseModel):\n"
                "    id: int\n"
                "    username: str\n\n"
                "    @field_validator('username')\n"
                "    @classmethod\n"
                "    def check_username(cls, v: str) -> str:\n"
                "        return v.strip()\n"
            )
        }
        head = {
            "app/schemas.py": (
                "from pydantic import BaseModel, field_validator\n\n"
                "class UserOut(BaseModel):\n"
                "    id: int\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.pydantic_field_removed_or_type_changed")["state"], "Hit")
        self.assertEqual(self._rule_outcome(report, "api.pydantic_validator_removed_or_weakened")["state"], "Hit")


if __name__ == "__main__":
    unittest.main()
