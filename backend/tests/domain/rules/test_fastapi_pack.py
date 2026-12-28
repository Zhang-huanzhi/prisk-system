"""Dedicated unit and end-to-end tests for the FastAPI Rule Pack (7 rules + 1 GatekeeperHook)."""

from __future__ import annotations

import shutil
import unittest

from prisk.domain.scoring import PRESET_BALANCED, PRESET_SECURITY_FOCUS
from prisk.services.analysis_cache import clear_analysis_cache
from prisk.services.analysis_service import analyze_branches
from tests.support import git, make_temp_dir


class FastApiPackTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def _run_pair(
        self,
        base_files: dict[str, str],
        head_files: dict[str, str],
        *,
        packs: tuple[str, ...] | None = ("python", "workflow", "fastapi"),
        config: dict | None = None,
    ) -> dict:
        repo = make_temp_dir("prisk-fastapi-pack-")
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
        return analyze_branches(repo, "main", "feature/change", packs=packs, config=config)

    @staticmethod
    def _rule_outcome(report: dict, rule_id: str) -> dict:
        return next(item for item in report["rule_outcomes"] if item["rule_id"] == rule_id)

    def test_zero_config_pyproject_activates_fastapi_pydantic_and_excludes_django_drf(self) -> None:
        pyproject = (
            "[project]\n"
            "name = 'demo-fastapi'\n"
            "dependencies = ['fastapi>=0.115', 'pydantic>=2.9', 'pydantic-settings>=2.5']\n"
        )
        base = {
            "backend/pyproject.toml": pyproject,
            "backend/app/routes.py": (
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter()\n\n"
                "@router.post('/posts')\n"
                "def create_post(user=Depends(validate_csrf)):\n"
                "    return {'ok': True}\n"
            ),
        }
        head = {
            "backend/pyproject.toml": pyproject,
            "backend/app/routes.py": (
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter()\n\n"
                "@router.post('/posts')\n"
                "def create_post():\n"
                "    return {'ok': True}\n"
            ),
        }
        report = self._run_pair(base, head, packs=None)
        pack_res = report["summary"]["pack_resolution"]
        self.assertEqual(pack_res["source"], "manifest")
        self.assertEqual(set(pack_res["active_packs"]), {"python", "workflow", "fastapi", "pydantic"})
        outcome_ids = {item["rule_id"] for item in report["rule_outcomes"]}
        self.assertFalse(any(".django_" in rid or ".drf_" in rid for rid in outcome_ids))
        self.assertIn("data.django_destructive_migration", pack_res["excluded_by_stack"])
        self.assertIn("auth.drf_permission_policy_downgrade", pack_res["excluded_by_stack"])
        self.assertEqual(self._rule_outcome(report, "auth.fastapi_auth_dependency_removed")["state"], "Hit")
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(report["risk_level"], "high")

    def test_auth_dependency_annotated_optional_downgrade_and_custom_names(self) -> None:
        base = {
            "app/routes.py": (
                "from typing import Annotated\n"
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter()\n\n"
                "@router.post('/articles')\n"
                "def create_article(user: Annotated[User, Depends(get_current_user)]):\n"
                "    return user\n"
            )
        }
        head = {
            "app/routes.py": (
                "from typing import Annotated\n"
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter()\n\n"
                "@router.post('/articles')\n"
                "def create_article(user: Annotated[User | None, Depends(get_optional_current_user)]):\n"
                "    return user\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "auth.fastapi_auth_dependency_removed")["state"], "Hit")
        finding = next(f for f in report["findings"] if f["rule_id"] == "auth.fastapi_auth_dependency_removed")
        self.assertEqual(finding["evidence"][0]["removal_kind"], "downgraded_to_optional")

    def test_gatekeeper_disabled_does_not_ghost_trigger(self) -> None:
        base = {
            "app/routes.py": (
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter()\n\n"
                "@router.post('/secret')\n"
                "def secret(u=Depends(require_admin)):\n"
                "    return 1\n"
            )
        }
        head = {
            "app/routes.py": (
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter()\n\n"
                "@router.post('/secret')\n"
                "def secret():\n"
                "    return 1\n"
            )
        }
        report = self._run_pair(
            base,
            head,
            config={
                "preset": PRESET_SECURITY_FOCUS,
                "disable_rules": ["auth.fastapi_auth_dependency_removed"],
            },
        )
        self.assertFalse(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(report["score_basis"]["gatekeeper_structural_rule_ids"], [])

    def test_response_model_generic_subscript_preserved_vs_explicit_none(self) -> None:
        base = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/feed', response_model=Page[PostResponse])\n"
                "async def get_feed() -> Page[PostResponse]:\n"
                "    return []\n"
            )
        }
        head_preserved = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/feed', response_model=Page[PostResponse])\n"
                "async def get_feed() -> Page[PostResponse]:\n"
                "    return load_feed()\n"
            )
        }
        rep_ok = self._run_pair(base, head_preserved)
        self.assertEqual(self._rule_outcome(rep_ok, "api.fastapi_response_model_removed")["state"], "NotFound")

        head_none = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/feed', response_model=None)\n"
                "async def get_feed() -> Page[PostResponse]:\n"
                "    return load_feed()\n"
            )
        }
        rep_hit = self._run_pair(base, head_none)
        self.assertEqual(self._rule_outcome(rep_hit, "api.fastapi_response_model_removed")["state"], "Hit")

    def test_blocking_call_ignores_nested_sync_helper_and_sync_route(self) -> None:
        base = {
            "app/routes.py": (
                "import time\n"
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/work')\n"
                "async def do_work():\n"
                "    return 1\n"
            )
        }
        head_nested_sync = {
            "app/routes.py": (
                "import time\n"
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/work')\n"
                "async def do_work():\n"
                "    def _sync_job():\n"
                "        time.sleep(0.1)\n"
                "    return await run_in_threadpool(_sync_job)\n"
            )
        }
        rep_nested = self._run_pair(base, head_nested_sync)
        self.assertEqual(self._rule_outcome(rep_nested, "code.fastapi_blocking_call_in_async_route")["state"], "NotFound")

        head_direct = {
            "app/routes.py": (
                "import time\n"
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/work')\n"
                "async def do_work():\n"
                "    time.sleep(1)\n"
                "    return 1\n"
            )
        }
        rep_direct = self._run_pair(base, head_direct)
        self.assertEqual(self._rule_outcome(rep_direct, "code.fastapi_blocking_call_in_async_route")["state"], "Hit")

    def test_route_sync_to_async_refactor_does_not_false_positive_as_removed(self) -> None:
        base = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/health')\n"
                "def health():\n"
                "    return {'ok': True}\n"
            )
        }
        head = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/health')\n"
                "async def health():\n"
                "    return {'ok': True}\n"
            )
        }
        report = self._run_pair(base, head, config={"preset": PRESET_BALANCED})
        self.assertEqual(self._rule_outcome(report, "api.fastapi_route_contract_changed")["state"], "NotFound")

    def test_router_prefix_change_and_middleware_decorator_removal(self) -> None:
        base = {
            "app/main.py": (
                "from fastapi import FastAPI\n\n"
                "app = FastAPI()\n"
                "app.include_router(items_router, prefix='/api/v1')\n\n"
                "@app.middleware('http')\n"
                "async def audit_middleware(request, call_next):\n"
                "    return await call_next(request)\n"
            )
        }
        head = {
            "app/main.py": (
                "from fastapi import FastAPI\n\n"
                "app = FastAPI()\n"
                "app.include_router(items_router, prefix='/api/v2')\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.fastapi_router_or_middleware_removed")["state"], "Hit")
        hits = [f for f in report["findings"] if f["rule_id"] == "api.fastapi_router_or_middleware_removed"]
        kinds = {h["evidence"][0]["change_kind"] for h in hits}
        self.assertIn("prefix_changed", kinds)
        self.assertIn("removed", kinds)

    def test_pure_deletion_inside_route_body_or_router_tags_does_not_false_positive(self) -> None:
        base = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/items')\n"
                "def list_items():\n"
                "    debug_flag = True\n"
                "    return []\n"
            ),
            "app/main.py": (
                "from fastapi import FastAPI\n\n"
                "app = FastAPI()\n"
                "app.include_router(\n"
                "    users_router,\n"
                "    prefix='/api/v1',\n"
                "    tags=['legacy'],\n"
                ")\n"
            ),
        }
        head = {
            "app/routes.py": (
                "from fastapi import APIRouter\n\n"
                "router = APIRouter()\n\n"
                "@router.get('/items')\n"
                "def list_items():\n"
                "    return []\n"
            ),
            "app/main.py": (
                "from fastapi import FastAPI\n\n"
                "app = FastAPI()\n"
                "app.include_router(\n"
                "    users_router,\n"
                "    prefix='/api/v1',\n"
                ")\n"
            ),
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.fastapi_route_contract_changed")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "api.fastapi_router_or_middleware_removed")["state"], "NotFound")

    def test_pure_deletion_of_multiline_router_dependencies_hits(self) -> None:
        base = {
            "app/routes.py": (
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter(\n"
                "    prefix='/admin',\n"
                "    dependencies=[Depends(require_admin)],\n"
                ")\n"
            )
        }
        head = {
            "app/routes.py": (
                "from fastapi import APIRouter, Depends\n\n"
                "router = APIRouter(\n"
                "    prefix='/admin',\n"
                ")\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "auth.fastapi_router_dependencies_weakened")["state"], "Hit")

    def test_annotated_dependency_alias_refactor_avoids_false_positives_and_gatekeeper_misfire(self) -> None:
        base = {
            "app/views.py": (
                "from fastapi import APIRouter, Depends\n"
                "router = APIRouter()\n"
                "@router.get('/me')\n"
                "def get_me(db_session: Session = Depends(get_db), current_user: User = Depends(get_current_user)):\n"
                "    return current_user\n"
            )
        }
        head = {
            "app/views.py": (
                "from fastapi import APIRouter\n"
                "from app.deps import CurrentUser, DbSession\n"
                "router = APIRouter()\n"
                "@router.get('/me')\n"
                "def get_me(db_session: DbSession, current_user: CurrentUser):\n"
                "    return current_user\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.fastapi_route_contract_changed")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "auth.fastapi_auth_dependency_removed")["state"], "NotFound")
        self.assertFalse(report["score_basis"]["gatekeeper_lift"])

    def test_delete_no_body_and_raw_http_response_allow_response_model_none_and_broker_middleware_ignored(self) -> None:
        base = {
            "app/views.py": (
                "from fastapi import APIRouter\n"
                "router = APIRouter()\n"
                "@router.delete('/items/{item_id}')\n"
                "def delete_item(item_id: int):\n"
                "    remove(item_id)\n"
            ),
            "app/worker.py": (
                "import dramatiq\n"
                "broker = dramatiq.get_broker()\n"
                "broker.add_middleware(AsyncIO())\n"
            ),
        }
        head = {
            "app/views.py": (
                "from fastapi import APIRouter\n"
                "router = APIRouter()\n"
                "@router.delete('/items/{item_id}', response_model=None)\n"
                "def delete_item(item_id: int):\n"
                "    remove(item_id)\n\n"
                "@router.post('/redirect', response_model=None)\n"
                "async def do_redirect() -> HXRedirectResponse | None:\n"
                "    return HXRedirectResponse('/')\n"
            ),
            "app/worker.py": (
                "import dramatiq\n"
                "broker = dramatiq.get_broker()\n"
            ),
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "api.fastapi_response_model_removed")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "api.fastapi_router_or_middleware_removed")["state"], "Unanalyzed")

    def test_renamed_auth_alias_and_deleted_route_do_not_trigger_auth_removal_gatekeeper(self) -> None:
        base = {
            "app/views.py": (
                "from fastapi import APIRouter, Depends\n"
                "router = APIRouter()\n\n"
                "@router.get('/issue')\n"
                "async def get_issue(backoffice_user=Depends(get_backoffice_user)):\n"
                "    return {}\n\n"
                "@router.delete('/signal', dependencies=[Depends(PermissionsDependency([AdminPerm]))])\n"
                "def delete_signal(signal_id: int):\n"
                "    return None\n"
            )
        }
        head = {
            "app/views.py": (
                "from fastapi import APIRouter, Depends\n"
                "from app.auth import AdminUser\n"
                "router = APIRouter()\n\n"
                "@router.get('/issue')\n"
                "async def get_issue(auth_subject: AdminUser):\n"
                "    return {}\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "auth.fastapi_auth_dependency_removed")["state"], "NotFound")
        self.assertFalse(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(self._rule_outcome(report, "api.fastapi_route_contract_changed")["state"], "Hit")


if __name__ == "__main__":
    unittest.main()
