"""Dedicated unit and end-to-end tests for the Alembic Rule Pack (4 rules + 1 GatekeeperHook)."""

from __future__ import annotations

import shutil
import unittest

from prisk.domain.scoring import (
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_RELEASE_MIGRATION,
    PRESET_SECURITY_FOCUS,
)
from prisk.services.analysis_cache import clear_analysis_cache
from prisk.services.analysis_service import analyze_branches
from tests.support import git, make_temp_dir


class AlembicPackTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def _run_pair(
        self,
        base_files: dict[str, str],
        head_files: dict[str, str],
        *,
        packs: tuple[str, ...] | None = ("python", "workflow", "alembic"),
        config: dict | None = None,
    ) -> dict:
        repo = make_temp_dir("prisk-alembic-pack-")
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

    def test_downgrade_drop_table_never_triggers_destructive_gatekeeper_and_no_workflow_noise(self) -> None:
        head = {
            "backend/alembic/versions/2026_01_01_init_posts.py": (
                "from alembic import op\n"
                "import sqlalchemy as sa\n\n"
                "def upgrade() -> None:\n"
                "    op.create_table('posts', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('slug', sa.String(64), nullable=False))\n"
                "    op.create_index('ix_posts_slug', 'posts', ['slug'], unique=True)\n\n"
                "def downgrade() -> None:\n"
                "    op.drop_index('ix_posts_slug', table_name='posts')\n"
                "    op.drop_table('posts')\n"
            )
        }
        report = self._run_pair({"README.md": "init\n"}, {"README.md": "init\n", **head})
        self.assertEqual(self._rule_outcome(report, "data.alembic_destructive_migration")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "data.alembic_irreversible_migration")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "data.alembic_non_null_constraint_tightened")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "data.alembic_raw_sql_or_unique_lock")["state"], "NotFound")
        # Pure Alembic migration PR must not trigger workflow.test_collaboration_gap
        self.assertEqual(self._rule_outcome(report, "workflow.test_collaboration_gap")["state"], "NotFound")
        self.assertFalse(report["score_basis"]["gatekeeper_lift"])

    def test_batch_alter_table_destructive_non_null_and_unique_in_migrations_versions_path(self) -> None:
        head = {
            "app/migrations/versions/0007_batch_changes.py": (
                "from alembic import op\n"
                "import sqlalchemy as sa\n\n"
                "def upgrade() -> None:\n"
                "    with op.batch_alter_table('orders') as batch_op:\n"
                "        batch_op.drop_column('obsolete_col')\n"
                "        batch_op.add_column(sa.Column('currency', sa.String(3), nullable=False))\n"
                "        batch_op.create_unique_constraint('uq_orders_ref', ['reference_code'])\n\n"
                "def downgrade() -> None:\n"
                "    raise NotImplementedError('irreversible')\n"
            )
        }
        report = self._run_pair({"README.md": "init\n"}, {"README.md": "init\n", **head})
        self.assertEqual(self._rule_outcome(report, "data.alembic_destructive_migration")["state"], "Hit")
        self.assertEqual(self._rule_outcome(report, "data.alembic_irreversible_migration")["state"], "Hit")
        self.assertEqual(self._rule_outcome(report, "data.alembic_non_null_constraint_tightened")["state"], "Hit")
        self.assertEqual(self._rule_outcome(report, "data.alembic_raw_sql_or_unique_lock")["state"], "Hit")
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(report["risk_level"], "high")
        self.assertIn("data.alembic_destructive_migration", report["score_basis"]["gatekeeper_structural_rule_ids"])

    def test_gatekeeper_disabled_does_not_ghost_lift(self) -> None:
        head = {
            "alembic/versions/0008_drop_table.py": (
                "from alembic import op\n\n"
                "def upgrade() -> None:\n"
                "    op.drop_table('legacy_logs')\n\n"
                "def downgrade() -> None:\n"
                "    pass\n"
            )
        }
        report = self._run_pair(
            {"README.md": "init\n"},
            {"README.md": "init\n", **head},
            config={
                "preset": PRESET_BALANCED,
                "disable_rules": ["data.alembic_destructive_migration"],
            },
        )
        self.assertFalse(report["score_basis"]["gatekeeper_lift"])
        self.assertNotIn("data.alembic_destructive_migration", {o["rule_id"] for o in report["rule_outcomes"]})

    def test_merge_revision_exempt_and_missing_downgrade_hits(self) -> None:
        merge_head = {
            "alembic/versions/0009_merge_heads.py": (
                "from alembic import op\n\n"
                "def upgrade() -> None:\n"
                "    \"\"\"Merge branch heads.\"\"\"\n"
                "    pass\n\n"
                "def downgrade() -> None:\n"
                "    pass\n"
            )
        }
        merge_report = self._run_pair({"README.md": "init\n"}, {"README.md": "init\n", **merge_head})
        self.assertEqual(self._rule_outcome(merge_report, "data.alembic_irreversible_migration")["state"], "NotFound")

        missing_dg_head = {
            "alembic/versions/0010_missing_downgrade.py": (
                "from alembic import op\n"
                "import sqlalchemy as sa\n\n"
                "def upgrade() -> None:\n"
                "    op.add_column('users', sa.Column('note', sa.String(100), nullable=True))\n"
            )
        }
        missing_report = self._run_pair({"README.md": "init\n"}, {"README.md": "init\n", **missing_dg_head})
        self.assertEqual(self._rule_outcome(missing_report, "data.alembic_irreversible_migration")["state"], "Hit")

    def test_existing_nullable_false_exempt_and_op_execute_hits(self) -> None:
        head = {
            "alembic/versions/0011_alter_type_and_sql.py": (
                "from alembic import op\n"
                "import sqlalchemy as sa\n\n"
                "def upgrade() -> None:\n"
                "    op.alter_column('users', 'name', existing_type=sa.String(50), type_=sa.String(120), existing_nullable=False, nullable=False)\n"
                "    op.execute('UPDATE users SET active = true WHERE active IS NULL')\n\n"
                "def downgrade() -> None:\n"
                "    op.alter_column('users', 'name', existing_type=sa.String(120), type_=sa.String(50), existing_nullable=False, nullable=False)\n"
            )
        }
        report = self._run_pair({"README.md": "init\n"}, {"README.md": "init\n", **head})
        # Column was already non-null (existing_nullable=False), so alter_column is NOT tightening nullability.
        self.assertEqual(self._rule_outcome(report, "data.alembic_non_null_constraint_tightened")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(report, "data.alembic_raw_sql_or_unique_lock")["state"], "Hit")

    def test_preset_routing_for_alembic_rules(self) -> None:
        base = {"README.md": "1\n"}
        head = {"README.md": "2\n"}
        bal = self._run_pair(base, head, config={"preset": PRESET_BALANCED})
        sec = self._run_pair(base, head, config={"preset": PRESET_SECURITY_FOCUS})
        rel = self._run_pair(base, head, config={"preset": PRESET_RELEASE_MIGRATION})
        day = self._run_pair(base, head, config={"preset": PRESET_DAILY_REVIEW})

        self.assertEqual(len([r for r in bal["config_snapshot"]["enabled_rules"] if ".alembic_" in r]), 4)
        self.assertEqual([r for r in sec["config_snapshot"]["enabled_rules"] if ".alembic_" in r], [])
        self.assertEqual(len([r for r in rel["config_snapshot"]["enabled_rules"] if ".alembic_" in r]), 4)
        self.assertEqual([r for r in day["config_snapshot"]["enabled_rules"] if ".alembic_" in r], [])

    def test_revisions_branched_versions_path_triggers_alembic_rules_and_excludes_test_gap(self) -> None:
        head = {
            "src/dispatch/database/revisions/tenant/versions/2023-01-30_drop_col.py": (
                "from alembic import op\n\n"
                "def upgrade():\n"
                "    op.drop_column('case', 'assignee_id')\n\n"
                "def downgrade():\n"
                "    pass\n"
            )
        }
        report = self._run_pair({"README.md": "1\n"}, {"README.md": "1\n", **head})
        self.assertEqual(self._rule_outcome(report, "data.alembic_destructive_migration")["state"], "Hit")
        self.assertEqual(self._rule_outcome(report, "data.alembic_irreversible_migration")["state"], "Hit")
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])
        self.assertEqual(self._rule_outcome(report, "workflow.test_collaboration_gap")["state"], "NotFound")


if __name__ == "__main__":
    unittest.main()
