"""Dedicated unit and end-to-end tests for the SQLAlchemy Rule Pack (5 rules)."""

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


class SqlAlchemyPackTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()

    def _run_pair(
        self,
        base_files: dict[str, str],
        head_files: dict[str, str],
        *,
        packs: tuple[str, ...] | None = ("python", "workflow", "sqlalchemy"),
        config: dict | None = None,
    ) -> dict:
        repo = make_temp_dir("prisk-sqlalchemy-pack-")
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

    def test_zero_config_full_fastapi_stack_activates_34_rules_and_excludes_django_drf(self) -> None:
        pyproject = (
            "[project]\n"
            "name = 'modern-fastapi-app'\n"
            "dependencies = ['fastapi>=0.115', 'pydantic>=2.9', 'sqlalchemy>=2.0', 'alembic>=1.13']\n"
        )
        base = {
            "backend/pyproject.toml": pyproject,
            "backend/app/repo.py": (
                "from sqlalchemy import text\n\n"
                "def ping(session):\n"
                "    return session.execute(text('SELECT 1')).scalar()\n"
            ),
        }
        head = {
            "backend/pyproject.toml": pyproject,
            "backend/app/repo.py": (
                "from sqlalchemy import text\n\n"
                "def ping(session, table: str):\n"
                "    return session.execute(text(f'SELECT count(*) FROM {table}')).scalar()\n"
            ),
        }
        report = self._run_pair(base, head, packs=None)
        pack_res = report["summary"]["pack_resolution"]
        self.assertEqual(pack_res["source"], "manifest")
        self.assertEqual(
            set(pack_res["active_packs"]),
            {"python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"},
        )
        self.assertEqual(len(report["rule_outcomes"]), 34)
        outcome_ids = {item["rule_id"] for item in report["rule_outcomes"]}
        self.assertFalse(any(".django_" in rid or ".drf_" in rid for rid in outcome_ids))
        self.assertEqual(len(pack_res["excluded_by_stack"]), 23)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_raw_sql_execution")["state"], "Hit")

    def test_raw_sql_dynamic_variants_and_static_orm_exemptions(self) -> None:
        base = {"app/queries.py": "from sqlalchemy import select, text\n"}
        head_hit = {
            "app/queries.py": (
                "from sqlalchemy import select, text\n\n"
                "def bad_concat(session, uid: str):\n"
                "    session.execute(text('SELECT * FROM users WHERE id = ' + uid))\n"
                "    session.exec_driver_sql('DELETE FROM audit WHERE user = %s' % uid)\n"
                "    session.execute('SELECT * FROM items WHERE k = {}'.format(uid))\n"
            )
        }
        report = self._run_pair(base, head_hit)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_raw_sql_execution")["state"], "Hit")
        raw_findings = [f for f in report["findings"] if f["rule_id"] == "data.sqlalchemy_raw_sql_execution"]
        self.assertEqual(len(raw_findings), 3)

        head_safe = {
            "app/queries.py": (
                "from sqlalchemy import select, text\n\n"
                "def good(session, uid: int):\n"
                "    stmt = select(User).where(User.id == uid)\n"
                "    session.execute(stmt)\n"
                "    session.execute(text('SELECT 1'))\n"
                "    session.execute(text('SELECT * FROM users WHERE id = :uid'), {'uid': uid})\n"
                "    session.execute(text('SELECT * ' + 'FROM users'))\n"
            )
        }
        safe_report = self._run_pair(base, head_safe)
        self.assertEqual(self._rule_outcome(safe_report, "data.sqlalchemy_raw_sql_execution")["state"], "NotFound")

    def test_cross_file_declarative_base_1_4_and_2_0_non_null_tightening(self) -> None:
        base = {
            "app/db.py": (
                "from sqlalchemy.orm import declarative_base\n\n"
                "Base = declarative_base()\n"
            ),
            "app/models.py": (
                "from sqlalchemy import Column, Integer, String\n"
                "from app.db import Base\n\n"
                "class Customer(Base):\n"
                "    id = Column(Integer, primary_key=True)\n"
                "    phone = Column(String(32), nullable=True)\n"
            ),
        }
        head = {
            "app/db.py": base["app/db.py"],
            "app/models.py": (
                "from sqlalchemy import Column, Integer, String\n"
                "from app.db import Base\n\n"
                "class Customer(Base):\n"
                "    id = Column(Integer, primary_key=True)\n"
                "    phone = Column(String(32), nullable=False)\n"
            ),
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_non_null_tightened")["state"], "Hit")

    def test_sqlalchemy_2_0_implicit_mapped_nullability_and_new_model_exemption(self) -> None:
        # Tightening Mapped[str | None] -> Mapped[str] hits without explicit nullable=False
        base = {
            "app/models.py": (
                "from sqlalchemy import String\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Account(Base):\n"
                "    __tablename__ = 'accounts'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    nickname: Mapped[str | None] = mapped_column(String(64))\n"
            )
        }
        head = {
            "app/models.py": (
                "from sqlalchemy import String\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Account(Base):\n"
                "    __tablename__ = 'accounts'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    nickname: Mapped[str] = mapped_column(String(64))\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_non_null_tightened")["state"], "Hit")

        # Brand-new table class with non-null, unique, and CASCADE FK must all stay NotFound.
        brand_new = {
            "app/models.py": (
                "from sqlalchemy import ForeignKey, String\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class NewChild(Base):\n"
                "    __tablename__ = 'new_children'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    code: Mapped[str] = mapped_column(String(32), unique=True)\n"
                "    parent_id: Mapped[int] = mapped_column(ForeignKey('parents.id', ondelete='CASCADE'))\n"
            )
        }
        new_report = self._run_pair({"app/models.py": "from sqlalchemy.orm import DeclarativeBase\nclass Base(DeclarativeBase): pass\n"}, brand_new)
        self.assertEqual(self._rule_outcome(new_report, "data.sqlalchemy_non_null_tightened")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(new_report, "data.sqlalchemy_unique_constraint_added")["state"], "NotFound")
        self.assertEqual(self._rule_outcome(new_report, "data.sqlalchemy_cascade_delete_introduced")["state"], "NotFound")

    def test_cascade_added_on_existing_model_and_relationship_excluded(self) -> None:
        base = {
            "app/models.py": (
                "from sqlalchemy import ForeignKey\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Invoice(Base):\n"
                "    __tablename__ = 'invoices'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    items = relationship('InvoiceItem')\n"
            )
        }
        head_rel_only = {
            "app/models.py": (
                "from sqlalchemy import ForeignKey\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Invoice(Base):\n"
                "    __tablename__ = 'invoices'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    items = relationship('InvoiceItem', cascade='all, delete-orphan')\n"
            )
        }
        rel_report = self._run_pair(base, head_rel_only)
        self.assertEqual(self._rule_outcome(rel_report, "data.sqlalchemy_cascade_delete_introduced")["state"], "NotFound")

        head_fk_added = {
            "app/models.py": (
                "from sqlalchemy import ForeignKey\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Invoice(Base):\n"
                "    __tablename__ = 'invoices'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    items = relationship('InvoiceItem')\n"
                "    org_id: Mapped[int] = mapped_column(ForeignKey('orgs.id', ondelete='cascade'))\n"
            )
        }
        fk_report = self._run_pair(base, head_fk_added)
        self.assertEqual(self._rule_outcome(fk_report, "data.sqlalchemy_cascade_delete_introduced")["state"], "Hit")

    def test_table_args_unique_constraint_and_pure_column_deletion(self) -> None:
        base = {
            "app/models.py": (
                "from sqlalchemy import String, UniqueConstraint\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Member(Base):\n"
                "    __tablename__ = 'members'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    org_id: Mapped[int] = mapped_column()\n"
                "    email: Mapped[str] = mapped_column(String(255))\n"
                "    legacy_code: Mapped[str | None] = mapped_column(String(32))\n"
            )
        }
        head_unique = {
            "app/models.py": (
                "from sqlalchemy import String, UniqueConstraint\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Member(Base):\n"
                "    __tablename__ = 'members'\n"
                "    __table_args__ = (UniqueConstraint('org_id', 'email', name='uq_member_org_email'),)\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    org_id: Mapped[int] = mapped_column()\n"
                "    email: Mapped[str] = mapped_column(String(255))\n"
                "    legacy_code: Mapped[str | None] = mapped_column(String(32))\n"
            )
        }
        uq_report = self._run_pair(base, head_unique)
        self.assertEqual(self._rule_outcome(uq_report, "data.sqlalchemy_unique_constraint_added")["state"], "Hit")

        # Pure deletion of one column line (zero additions in head)
        head_deleted = {
            "app/models.py": (
                "from sqlalchemy import String, UniqueConstraint\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Member(Base):\n"
                "    __tablename__ = 'members'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    org_id: Mapped[int] = mapped_column()\n"
                "    email: Mapped[str] = mapped_column(String(255))\n"
            )
        }
        del_report = self._run_pair(base, head_deleted)
        self.assertEqual(self._rule_outcome(del_report, "data.sqlalchemy_column_removed_or_renamed")["state"], "Hit")

    def test_large_model_exceeding_2000_chars_still_detects_non_null_tightening(self) -> None:
        filler = "\n".join(
            f"    field_{i:02d}: Mapped[str | None] = mapped_column(String(128), comment='column documentation filler {i:02d}')"
            for i in range(40)
        )
        base_src = (
            "from sqlalchemy import String\n"
            "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
            "class Base(DeclarativeBase): pass\n\n"
            "class HugeEntity(Base):\n"
            "    __tablename__ = 'huge_entities'\n"
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            f"{filler}\n"
            "    status_note: Mapped[str | None] = mapped_column(String(64))\n"
        )
        self.assertGreater(len(base_src), 2500)
        head_src = base_src.replace(
            "    status_note: Mapped[str | None] = mapped_column(String(64))",
            "    status_note: Mapped[str] = mapped_column(String(64), nullable=False)",
        )
        report = self._run_pair({"app/models.py": base_src}, {"app/models.py": head_src})
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_non_null_tightened")["state"], "Hit")

    def test_preset_routing_for_sqlalchemy_rules(self) -> None:
        base = {"app/a.py": "x = 1\n"}
        head = {"app/a.py": "x = 2\n"}
        bal = self._run_pair(base, head, config={"preset": PRESET_BALANCED})
        sec = self._run_pair(base, head, config={"preset": PRESET_SECURITY_FOCUS})
        rel = self._run_pair(base, head, config={"preset": PRESET_RELEASE_MIGRATION})
        day = self._run_pair(base, head, config={"preset": PRESET_DAILY_REVIEW})

        sa_bal = {r for r in bal["config_snapshot"]["enabled_rules"] if ".sqlalchemy_" in r}
        sa_sec = {r for r in sec["config_snapshot"]["enabled_rules"] if ".sqlalchemy_" in r}
        sa_rel = {r for r in rel["config_snapshot"]["enabled_rules"] if ".sqlalchemy_" in r}
        sa_day = {r for r in day["config_snapshot"]["enabled_rules"] if ".sqlalchemy_" in r}
        self.assertEqual(len(sa_bal), 5)
        self.assertEqual(sa_sec, {"data.sqlalchemy_raw_sql_execution"})
        self.assertEqual(len(sa_rel), 5)
        self.assertEqual(sa_day, set())

    def test_pure_column_addition_does_not_reflag_preexisting_table_args_unique_constraint(self) -> None:
        base = {
            "app/models.py": (
                "from sqlalchemy import Column, Integer, String, UniqueConstraint\n"
                "from sqlalchemy.orm import DeclarativeBase\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class CaseType(Base):\n"
                "    __tablename__ = 'case_type'\n"
                "    __table_args__ = (UniqueConstraint('name', 'project_id'),)\n"
                "    id = Column(Integer, primary_key=True)\n"
                "    name = Column(String)\n"
            )
        }
        head = {
            "app/models.py": (
                "from sqlalchemy import Column, Integer, String, UniqueConstraint\n"
                "from sqlalchemy.orm import DeclarativeBase\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class CaseType(Base):\n"
                "    __tablename__ = 'case_type'\n"
                "    __table_args__ = (UniqueConstraint('name', 'project_id'),)\n"
                "    id = Column(Integer, primary_key=True)\n"
                "    name = Column(String)\n"
                "    notes = Column(String, nullable=True)\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_unique_constraint_added")["state"], "NotFound")

    def test_non_sqlalchemy_text_import_collision_is_ignored(self) -> None:
        base = {
            "app/backoffice.py": (
                "from sqlalchemy import select\n"
                "from tagflow import tag, text\n\n"
                "def render(name: str):\n"
                "    text('hello')\n"
            )
        }
        head = {
            "app/backoffice.py": (
                "from sqlalchemy import select\n"
                "from tagflow import tag, text\n\n"
                "def render(name: str):\n"
                "    text(f'Are you sure you want to restore {name}?')\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_raw_sql_execution")["state"], "Unanalyzed")

    def test_asymmetric_2000_char_truncation_keeps_added_and_removed_columns_exact(self) -> None:
        base_filler = "\n".join(
            f"    keep_{i:02d}: Mapped[str] = mapped_column(String(128), comment='untouched column filler {i:02d}')"
            for i in range(18)
        )
        # Base > 2000 chars (truncated), Head <= 2000 chars (complete)
        base_big = (
            "from sqlalchemy import String\n"
            "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
            "class Base(DeclarativeBase): pass\n\n"
            "class QA(Base):\n"
            "    __tablename__ = 'qas'\n"
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            f"{base_filler}\n"
            "    old_answer: Mapped[str | None] = mapped_column(String(256), comment='legacy answer payload to drop in refactor')\n"
            "    old_note: Mapped[str | None] = mapped_column(String(256), comment='legacy note payload to drop in refactor')\n"
            "    old_meta: Mapped[str | None] = mapped_column(String(256), comment='legacy meta payload to drop in refactor')\n"
        )
        head_small = (
            "from sqlalchemy import String\n"
            "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n\n"
            "class Base(DeclarativeBase): pass\n\n"
            "class QA(Base):\n"
            "    __tablename__ = 'qas'\n"
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            f"{base_filler}\n"
            "    is_proxy: Mapped[bool] = mapped_column(default=False)\n"
        )
        self.assertGreater(len(base_big), 2000)
        self.assertLess(len(head_small), 2000)

        shrink_report = self._run_pair({"app/models.py": base_big}, {"app/models.py": head_small})
        self.assertEqual(self._rule_outcome(shrink_report, "data.sqlalchemy_column_removed_or_renamed")["state"], "Hit")
        finding = next(f for f in shrink_report["findings"] if f["rule_id"] == "data.sqlalchemy_column_removed_or_renamed")
        self.assertEqual(finding["evidence"][0]["removed_columns"], ["old_answer", "old_meta", "old_note"])
        self.assertEqual(finding["evidence"][0]["added_columns"], ["is_proxy"])

        # Reverse direction: Base <= 2000 chars (complete), Head > 2000 chars (truncated) with only additions
        grow_head = (
            head_small
            + "    extra_a: Mapped[str | None] = mapped_column(String(256), comment='newly added optional detail field A')\n"
            + "    extra_b: Mapped[str | None] = mapped_column(String(256), comment='newly added optional detail field B')\n"
            + "    extra_c: Mapped[str | None] = mapped_column(String(256), comment='newly added optional detail field C')\n"
        )
        self.assertGreater(len(grow_head), 2000)
        grow_report = self._run_pair({"app/models.py": head_small}, {"app/models.py": grow_head})
        self.assertEqual(self._rule_outcome(grow_report, "data.sqlalchemy_column_removed_or_renamed")["state"], "NotFound")

    def test_query_expression_virtual_attribute_does_not_trigger_non_null_tightened(self) -> None:
        base = {
            "app/models.py": (
                "from sqlalchemy import String, literal\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, query_expression\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Category(Base):\n"
                "    __tablename__ = 'categories'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    name: Mapped[str] = mapped_column(String(64))\n"
            )
        }
        head = {
            "app/models.py": (
                "from sqlalchemy import String, literal\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, query_expression\n\n"
                "class Base(DeclarativeBase): pass\n\n"
                "class Category(Base):\n"
                "    __tablename__ = 'categories'\n"
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    name: Mapped[str] = mapped_column(String(64))\n"
                "    recipe_count: Mapped[int] = query_expression(default_expr=literal(0))\n"
            )
        }
        report = self._run_pair(base, head)
        self.assertEqual(self._rule_outcome(report, "data.sqlalchemy_non_null_tightened")["state"], "NotFound")


if __name__ == "__main__":
    unittest.main()
