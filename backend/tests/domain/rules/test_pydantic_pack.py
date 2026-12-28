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

    def test_pep604_and_pep585_equivalent_type_syntax_is_not_breaking_change(self) -> None:
        base = {
            "app/schemas.py": (
                "from datetime import datetime\n"
                "from typing import List, Optional\n"
                "from pydantic import BaseModel\n\n"
                "class EventOut(BaseModel):\n"
                "    ended_at: Optional[datetime] = None\n"
                "    tags: Optional[List[str]] = []\n"
            )
        }
        head = {
            "app/schemas.py": (
                "from datetime import datetime\n"
                "from pydantic import BaseModel\n\n"
                "class EventOut(BaseModel):\n"
                "    ended_at: datetime | None = None\n"
                "    tags: list[str] | None = []\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.pydantic_field_removed_or_type_changed")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "code.global_mutable_state")["state"], "NotFound")

    def test_csrf_token_response_is_exempt_while_csrf_secret_still_triggers(self) -> None:
        base = {
            "app/auth_schemas.py": (
                "from pydantic import BaseModel\n\n"
                "class UserOut(BaseModel):\n"
                "    id: int\n"
            )
        }
        head_csrf_token = {
            "app/auth_schemas.py": (
                "from pydantic import BaseModel\n\n"
                "class UserOut(BaseModel):\n"
                "    id: int\n\n"
                "class CsrfResponse(BaseModel):\n"
                "    csrf_token: str\n\n"
                "class LoginResponse(BaseModel):\n"
                "    user: UserOut\n"
                "    csrf_token: str\n"
            )
        }
        report_token = self._run_pair(base, head_csrf_token)
        self.assertEqual(self._rule_outcome(report_token, "auth.pydantic_sensitive_field_exposed")["state"], "NotFound")

        head_csrf_secret = {
            "app/auth_schemas.py": (
                "from pydantic import BaseModel\n\n"
                "class UserOut(BaseModel):\n"
                "    id: int\n\n"
                "class CsrfResponse(BaseModel):\n"
                "    csrf_secret: str\n"
            )
        }
        report_secret = self._run_pair(base, head_csrf_secret)
        self.assertEqual(self._rule_outcome(report_secret, "auth.pydantic_sensitive_field_exposed")["state"], "Hit")

    def test_str_enum_class_does_not_emit_missing_framework_context(self) -> None:
        base = {
            "app/enums.py": (
                "from enum import Enum\n\n"
                "class QAStatus(str, Enum):\n"
                "    UNANSWERED = 'unanswered'\n"
            )
        }
        head = {
            "app/enums.py": (
                "from enum import Enum\n\n"
                "class QAStatus(str, Enum):\n"
                "    UNANSWERED = 'unanswered'\n"
                "    ANSWERED = 'answered'\n"
            )
        }
        report = self._run_pair(base, head)
        outcome = self._rule_outcome(report, "api.pydantic_required_field_added")
        self.assertEqual(outcome["state"], "Unanalyzed")
        reasons = {r.get("reason") for r in outcome.get("reasons") or []}
        self.assertEqual(reasons, {"context_not_established"})

    def test_serialize_as_any_wrapper_is_not_breaking_type_change(self) -> None:
        base = {
            "app/events.py": (
                "from pydantic import BaseModel, SerializeAsAny\n\n"
                "class PayloadBase(BaseModel):\n"
                "    kind: str\n\n"
                "class Event(BaseModel):\n"
                "    document_data: PayloadBase\n"
            )
        }
        head = {
            "app/events.py": (
                "from pydantic import BaseModel, SerializeAsAny\n\n"
                "class PayloadBase(BaseModel):\n"
                "    kind: str\n\n"
                "class Event(BaseModel):\n"
                "    document_data: SerializeAsAny[PayloadBase]\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.pydantic_field_removed_or_type_changed")["state"], "NotFound")

    def test_large_truncated_settings_and_model_fallback_detects_real_changes(self) -> None:
        filler = "\n".join(
            f"    setting_item_{i:02d}: str = 'configuration documentation filler value number {i:02d}'"
            for i in range(38)
        )
        base_settings = (
            "from pydantic_settings import BaseSettings\n\n"
            "class LargeSettings(BaseSettings):\n"
            f"{filler}\n"
            "    cookie_secure: bool = True\n"
        )
        head_settings = base_settings.replace("cookie_secure: bool = True", "cookie_secure: bool = False")
        self.assertGreater(len(base_settings), 2500)
        settings_report = self._run_pair({"app/config.py": base_settings}, {"app/config.py": head_settings})
        self.assertEqual(self._rule_outcome(settings_report, "config.pydantic_settings_weakened")["state"], "Hit")

        model_filler = "\n".join(
            f"    attr_{i:02d}: str = 'large pydantic schema field description filler {i:02d}'"
            for i in range(38)
        )
        base_model = (
            "from pydantic import BaseModel\n\n"
            "class LargeRecipe(BaseModel):\n"
            f"{model_filler}\n"
            "    legacy_tag: str = ''\n"
        )
        head_model = base_model.replace("    legacy_tag: str = ''\n", "    required_slug: str\n")
        self.assertGreater(len(base_model), 2500)
        model_report = self._run_pair({"app/schemas.py": base_model}, {"app/schemas.py": head_model})
        self.assertEqual(self._rule_outcome(model_report, "api.pydantic_required_field_added")["state"], "Hit")
        self.assertEqual(self._rule_outcome(model_report, "api.pydantic_field_removed_or_type_changed")["state"], "Hit")

        # Growing a class past the 2000-char boundary must NOT falsely flag an untouched @field_validator as removed.
        medium_filler = "\n".join(
            f"    cfg_{i:02d}: str = 'configuration documentation filler string {i:02d}'"
            for i in range(25)
        )
        base_grow = (
            "from pydantic import field_validator\n"
            "from pydantic_settings import BaseSettings\n\n"
            "class GrowingSettings(BaseSettings):\n"
            f"{medium_filler}\n"
            "    app_timezone: str = 'UTC'\n\n"
            "    @field_validator('app_timezone')\n"
            "    @classmethod\n"
            "    def validate_timezone(cls, v: str) -> str:\n"
            "        return v\n"
        )
        extra_fields = "\n".join(
            f"    auth_cfg_{i:02d}: str = 'extra auth setting documentation filler {i:02d}'"
            for i in range(15)
        )
        head_grow = base_grow.replace("    app_timezone: str = 'UTC'\n", f"    app_timezone: str = 'UTC'\n{extra_fields}\n")
        self.assertLess(len(base_grow), 2000)
        self.assertGreater(len(head_grow), 2000)
        grow_report = self._run_pair({"app/config.py": base_grow}, {"app/config.py": head_grow})
        self.assertEqual(self._rule_outcome(grow_report, "api.pydantic_validator_removed_or_weakened")["state"], "NotFound")


if __name__ == "__main__":
    unittest.main()
