from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = ROOT / "backend" / "data" / "rules" / "rule-registry.json"
SCHEMA_PATH = ROOT / "docs" / "schemas" / "rule-metadata.schema.json"
KNOWLEDGE_BASE = ROOT / "docs" / "rules"


class RuleRegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8-sig"))

    def test_registry_has_expected_families(self) -> None:
        self.assertEqual(self.registry["schema_version"], "rule-registry.v2")
        rules = self.registry["rules"]
        self.assertEqual(len(rules), 62)
        self.assertEqual(
            {rule["rule_family"] for rule in rules},
            {"code_smell", "backend_contract", "breaking_impact"},
        )
        self.assertEqual(sum(rule["rule_family"] == "code_smell" for rule in rules), 14)
        self.assertEqual(sum(rule["rule_family"] == "backend_contract" for rule in rules), 27)
        self.assertEqual(sum(rule["rule_family"] == "breaking_impact" for rule in rules), 21)

        active = [rule for rule in rules if rule["lifecycle"] in {"implemented", "validated"}]
        self.assertEqual(len(active), 57)
        self.assertEqual(
            {
                p: sum(r["classification"]["pack"] == p for r in active)
                for p in ("python", "workflow", "django", "drf", "fastapi", "pydantic", "sqlalchemy", "alembic")
            },
            {
                "python": 12,
                "workflow": 1,
                "django": 12,
                "drf": 11,
                "fastapi": 7,
                "pydantic": 5,
                "sqlalchemy": 5,
                "alembic": 4,
            },
        )
        self.assertEqual(
            {
                q: sum(r["classification"]["quality_attr"] == q for r in active)
                for q in ("security", "reliability", "compatibility", "maintainability", "process")
            },
            {"security": 23, "reliability": 17, "compatibility": 15, "maintainability": 1, "process": 1},
        )
        self.assertEqual(
            {
                b: sum(r["classification"]["breaking_impact"] == b for r in active)
                for b in ("breaking", "contract_change", "none")
            },
            {"breaking": 23, "contract_change": 1, "none": 33},
        )

    def test_every_rule_contains_paper_ready_sections(self) -> None:
        required = {
            "rule_id", "name", "version", "rule_family", "lifecycle", "owner",
            "classification", "rationale", "definition", "basis", "limitations",
            "validation_obligation",
        }
        classification = {
            "risk_nature", "dependency_level", "applicability", "target_layer",
            "evidence_type", "severity", "gatekeeper",
            "quality_attr", "breaking_impact", "language", "pack", "requires",
        }
        for rule in self.registry["rules"]:
            self.assertRegex(rule["rule_id"], r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
            self.assertIn(rule["rule_id"].split(".", 1)[0], {"api", "auth", "data", "config", "code", "workflow"})
            self.assertTrue(required.issubset(rule), rule["rule_id"])
            self.assertTrue(classification.issubset(rule["classification"]), rule["rule_id"])
            self.assertIn(rule["classification"]["severity"], {"Critical", "High", "Medium", "Low"})
            self.assertIn(rule["classification"]["risk_nature"], {"pr_intrinsic", "external_impact"})
            self.assertIn(rule["classification"]["dependency_level"], {"language", "framework", "database", "process"})
            self.assertIn("gatekeeper_condition", rule["classification"])
            self.assertTrue(all(isinstance(feature, dict) for feature in rule["definition"]["trigger_features"]))
            self.assertIn(
                rule["validation_obligation"]["level"],
                {"literature_inherited", "empirical_required", "implementation_only"},
            )

    def test_schema_declares_the_same_top_level_contract(self) -> None:
        self.assertEqual(self.schema["properties"]["schema_version"]["const"], "rule-registry.v2")
        self.assertEqual(self.schema["properties"]["rules"]["type"], "array")
        rule_required = set(self.schema["$defs"]["rule"]["required"])
        self.assertIn("validation_obligation", rule_required)
        self.assertIn("limitations", rule_required)
        self.assertIn("trigger_features", self.schema["$defs"]["rule"]["properties"]["definition"]["required"])
        self.assertEqual(
            self.schema["$defs"]["rule"]["properties"]["rule_family"]["enum"],
            ["code_smell", "backend_contract", "breaking_impact"],
        )
        self.assertTrue(self.schema["$defs"]["rule"]["properties"]["rule_family"].get("deprecated"))
        cls_props = self.schema["$defs"]["rule"]["properties"]["classification"]["properties"]
        self.assertEqual(
            cls_props["quality_attr"]["enum"],
            ["security", "compatibility", "reliability", "maintainability", "process"],
        )
        self.assertEqual(
            cls_props["breaking_impact"]["enum"],
            ["none", "contract_change", "breaking"],
        )
        self.assertEqual(cls_props["pack"]["pattern"], "^[a-z][a-z0-9_]*$")

    def test_registered_and_implemented_rules_have_linked_matching_cards(self) -> None:
        index = (KNOWLEDGE_BASE / "README.md").read_text(encoding="utf-8")
        validated = [rule["rule_id"] for rule in self.registry["rules"] if rule["lifecycle"] == "validated"]
        implemented = [rule["rule_id"] for rule in self.registry["rules"] if rule["lifecycle"] == "implemented"]
        self.assertEqual(
            implemented,
            [
                "auth.drf_throttle_bypassed",
                "code.tls_verification_disabled",
                "config.fastapi_cors_wildcard_credentials",
                "auth.pydantic_sensitive_field_exposed",
                "config.pydantic_settings_weakened",
            ],
        )
        self.assertEqual(
            validated,
            [
                "code.swallowed_exception",
                "code.bare_exception",
                "code.dynamic_execution",
                "code.hardcoded_secret",
                "code.unmanaged_open",
                "code.deep_control_flow",
                "code.global_mutable_state",
                "workflow.test_collaboration_gap",
                "api.drf_public_parameter_added",
                "api.drf_public_parameter_removed",
                "api.django_url_pattern_changed",
                "api.drf_viewset_action_changed",
                "auth.drf_permission_decorator_removed",
                "auth.drf_permission_policy_downgrade",
                "data.django_destructive_migration",
                "data.django_non_null_constraint_tightened",
                "data.django_raw_sql_execution",
                "config.django_sensitive_settings_changed",
                "code.mutable_default_argument",
                "code.assert_in_production",
                "auth.django_csrf_exempt_added",
                "auth.drf_queryset_scope_tighten_bypassed",
                "data.django_signal_receiver_leak",
                "data.django_field_rename_without_db_column",
                "api.drf_serializer_fields_all_exposed",
                "api.drf_pagination_disabled",
                "auth.drf_authentication_bypassed",
                "auth.drf_serializer_readonly_relaxed",
                "config.drf_global_settings_weakened",
                "data.django_irreversible_migration",
                "data.django_unique_constraint_added",
                "data.django_cascade_delete_introduced",
                "code.http_request_without_timeout",
                "code.unsafe_subprocess_or_deserialization",
                "auth.fastapi_auth_dependency_removed",
                "auth.fastapi_router_dependencies_weakened",
                "api.fastapi_route_contract_changed",
                "api.fastapi_response_model_removed",
                "code.fastapi_blocking_call_in_async_route",
                "api.fastapi_router_or_middleware_removed",
                "api.pydantic_required_field_added",
                "api.pydantic_field_removed_or_type_changed",
                "api.pydantic_validator_removed_or_weakened",
                "data.sqlalchemy_raw_sql_execution",
                "data.sqlalchemy_non_null_tightened",
                "data.sqlalchemy_cascade_delete_introduced",
                "data.sqlalchemy_unique_constraint_added",
                "data.sqlalchemy_column_removed_or_renamed",
                "data.alembic_destructive_migration",
                "data.alembic_irreversible_migration",
                "data.alembic_non_null_constraint_tightened",
                "data.alembic_raw_sql_or_unique_lock",
            ],
        )
        registered = [rule["rule_id"] for rule in self.registry["rules"] if rule["lifecycle"] == "registered"]
        self.assertEqual(registered, [])

    def test_draft_backend_contract_cards_are_linked_and_not_runtime_rules(self) -> None:
        from prisk.domain.rules import RULE_CATALOG

        index = (KNOWLEDGE_BASE / "README.md").read_text(encoding="utf-8")
        catalog_ids = {item["rule_id"] for item in RULE_CATALOG}
        # All 24 active research rules (23 validated + 1 implemented) live in RULE_CATALOG
        self.assertIn("api.django_url_pattern_changed", catalog_ids)
        self.assertIn("data.django_raw_sql_execution", catalog_ids)
        self.assertTrue({"code.hardcoded_secret", "code.global_mutable_state"} <= catalog_ids)
        for lifecycle in ("registered", "implemented", "validated"):
            entries = [rule for rule in self.registry["rules"] if rule["lifecycle"] == lifecycle]
            for rule in entries:
                rule_id = rule["rule_id"]
                pattern = rf"\[`{re.escape(rule_id)}`\]\(([^)]+)\) · `{lifecycle}`"
                match = re.search(pattern, index)
                self.assertIsNotNone(match, rule_id)
                path = KNOWLEDGE_BASE / match.group(1)
                self.assertTrue(path.is_file(), rule_id)
                content = path.read_text(encoding="utf-8")
                self.assertIn(f"`{rule_id}`", content)
                _assert_split_card_identity(self, content, rule)


def _assert_split_card_identity(test: unittest.TestCase, content: str, rule: dict) -> None:
    """Template cards keep version, family, and lifecycle in separate rows."""
    test.assertRegex(content, rf"(?m)^\| 版本 \| `{re.escape(rule['version'])}` \|$")
    test.assertRegex(content, rf"(?m)^\| 规则阵营 \| `{re.escape(rule['rule_family'])}` \|$")
    test.assertRegex(content, rf"(?m)^\| 生命周期 \| `{re.escape(rule['lifecycle'])}` \|$")
    for key in ("risk_nature", "dependency_level", "severity"):
        test.assertIn(f"`{rule['classification'][key]}`", content)


def _lifecycle_tokens(text: str) -> set[str]:
    row = re.findall(r"^\|\s*生命周期\s*\|\s*`([a-z]+)`\s*\|", text, re.MULTILINE)
    combined = re.findall(r"`v\d+`\s*/\s*`[a-z_]+`\s*/\s*`([a-z]+)`", text)
    return set(row + combined)


class LifecycleFieldConsistencyTests(unittest.TestCase):
    """Card tables and the registry share schema lifecycle. No second status field."""

    def setUp(self) -> None:
        self.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8-sig"))
        self.allowed = set(self.schema["$defs"]["rule"]["properties"]["lifecycle"]["enum"])

    def test_schema_lifecycle_enum_is_unchanged(self) -> None:
        self.assertEqual(
            self.schema["$defs"]["rule"]["properties"]["lifecycle"]["enum"],
            ["draft", "registered", "implemented", "validated", "deprecated"],
        )

    def test_every_card_lifecycle_matches_registry_and_stays_in_enum(self) -> None:
        by_id = {rule["rule_id"]: rule for rule in self.registry["rules"]}
        seen: set[str] = set()
        card_root = KNOWLEDGE_BASE / "catalog"
        for path in card_root.rglob("*.md"):
            if path.name == "README.md":
                continue
            text = path.read_text(encoding="utf-8")
            match = re.search(r"^\|\s*规则 ID\s*\|\s*`([^`]+)`\s*\|", text, re.MULTILINE)
            self.assertIsNotNone(match, path)
            rule_id = match.group(1)
            self.assertIn(rule_id, by_id, path)
            tokens = _lifecycle_tokens(text)
            self.assertEqual(tokens, {by_id[rule_id]["lifecycle"]}, path)
            self.assertTrue(tokens <= self.allowed, path)
            seen.add(rule_id)
        self.assertGreaterEqual(len(seen), 20)
        self.assertTrue(seen <= set(by_id))

    def test_readiness_scope_is_current_twenty_cards(self) -> None:
        """014 audits the 20 task-011 candidates. Later cards are not forbidden."""
        page = (KNOWLEDGE_BASE / "v1.1-card-readiness.md").read_text(encoding="utf-8")
        self.assertIn("20 条候选", page)
        self.assertIn("不是登记册里全部 23 条", page)
        for rule_id in (
            "code.dead_code_after_exit",
            "auth.drf_object_permission_bypass",
            "auth.django_permission_module_changed",
        ):
            self.assertIn(rule_id, page)
        self.assertIn("不是禁止以后的任务为它们写卡片", page)
        self.assertIn("不表示分类元数据的其余栏已经一致", page)
        self.assertIn("不声称分类元数据已经对齐", page)

    def test_large_change_scope_classification_is_provisional_high_pr_intrinsic(self) -> None:
        rule = next(item for item in self.registry["rules"] if item["rule_id"] == "workflow.large_change_scope")
        self.assertEqual(rule["lifecycle"], "draft")
        self.assertEqual(rule["classification"]["severity"], "High")
        self.assertEqual(rule["classification"]["risk_nature"], "pr_intrinsic")
        self.assertEqual(rule["classification"]["dependency_level"], "process")
        self.assertFalse(rule["classification"]["gatekeeper"])
        self.assertIsNone(rule["classification"]["gatekeeper_condition"])
        self.assertEqual(rule["definition"]["impact_type"], "pr_intrinsic_risk")
        lifecycles = [item["lifecycle"] for item in self.registry["rules"]]
        # 52 validated (34 v2.0 + 17 Task 063 + 1 Task 064) + 5 implemented (2 rare Task 044 + 3 rare v2.2) + 5 drafts.
        self.assertEqual(lifecycles.count("draft"), 5)
        self.assertEqual(lifecycles.count("implemented"), 5)
        self.assertEqual(lifecycles.count("registered"), 0)
        self.assertEqual(lifecycles.count("validated"), 52)
        self.assertEqual(lifecycles.count("deprecated"), 0)

        card = (KNOWLEDGE_BASE / "catalog/breaking_impact/workflow.large_change_scope.md").read_text(encoding="utf-8")
        self.assertRegex(card, r"(?m)^\| 版本 \| `v1` \|$")
        self.assertRegex(card, r"(?m)^\| 规则阵营 \| `breaking_impact` \|$")
        self.assertRegex(card, r"(?m)^\| 生命周期 \| `draft` \|$")
        self.assertRegex(card, r"(?m)^\| 风险性质 \| `pr_intrinsic` \|$")
        self.assertRegex(card, r"(?m)^\| 依赖层级 \| `process`")
        self.assertRegex(card, r"(?m)^\| 严重度 \| `High` \|$")
        self.assertRegex(card, r"(?m)^\| 一票抬升 \| `false` \|$")
        self.assertRegex(card, r"(?m)^\| 一票抬升条件 \| `null` \|$")
        self.assertIn("后续算法阶段可以修订", card)
        self.assertIn("这不是终局", card)
        self.assertNotIn("不改任何一边", card)

        page = (KNOWLEDGE_BASE / "v1.1-card-readiness.md").read_text(encoding="utf-8")
        self.assertIn("后续算法阶段可以修订，不是终局", page)
        self.assertIn("`definition.impact_type` 改为 `pr_intrinsic_risk`", page)
        screen = (KNOWLEDGE_BASE / "structural-feasibility.md").read_text(encoding="utf-8")
        self.assertIn("两边写成 `High` / `pr_intrinsic`", screen)
        self.assertIn("这不是终局", screen)

    def test_knowledge_base_badges_use_registry_lifecycle(self) -> None:
        index = (KNOWLEDGE_BASE / "README.md").read_text(encoding="utf-8")
        for rule in self.registry["rules"]:
            rule_id = rule["rule_id"]
            lifecycle = rule["lifecycle"]
            badge = re.search(rf"\[`{re.escape(rule_id)}`\]\(([^)]+)\) · `([a-z]+)`", index)
            if badge is None:
                continue
            self.assertEqual(badge.group(2), lifecycle, rule_id)
            content = (KNOWLEDGE_BASE / badge.group(1)).read_text(encoding="utf-8")
            self.assertEqual(_lifecycle_tokens(content), {lifecycle}, rule_id)


class Task016DraftCardTests(unittest.TestCase):
    """Six additional draft cards stay out of the runtime catalog and the 011 counts."""

    def setUp(self) -> None:
        self.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))
        self.by_id = {rule["rule_id"]: rule for rule in self.registry["rules"]}

    def test_six_new_cards_are_draft_and_not_runtime_rules(self) -> None:
        from prisk.domain.rules import RULE_CATALOG

        all_six = {
            "code.mutable_default_argument": ("code_smell", "Medium", "pr_intrinsic", "language"),
            "code.assert_in_production": ("code_smell", "Medium", "pr_intrinsic", "language"),
            "auth.django_csrf_exempt_added": ("backend_contract", "High", "external_impact", "framework"),
            "auth.drf_queryset_scope_tighten_bypassed": ("backend_contract", "High", "external_impact", "framework"),
            "data.django_signal_receiver_leak": ("backend_contract", "Medium", "pr_intrinsic", "framework"),
            "data.django_field_rename_without_db_column": ("breaking_impact", "High", "external_impact", "database"),
        }
        catalog_ids = {item["rule_id"] for item in RULE_CATALOG}
        for rule_id in all_six:
            self.assertIn(rule_id, catalog_ids)
            self.assertEqual(self.by_id[rule_id]["lifecycle"], "validated")
        index = (KNOWLEDGE_BASE / "README.md").read_text(encoding="utf-8")
        screen = (KNOWLEDGE_BASE / "structural-feasibility.md").read_text(encoding="utf-8")
        self.assertIn("8 + 10 + 2 = 20", screen)
        self.assertIn("task_016_additional_candidates:", screen)
        self.assertIn("不把 8 / 10 / 2 重计", screen)
        readiness = (KNOWLEDGE_BASE / "v1.1-card-readiness.md").read_text(encoding="utf-8")
        self.assertIn("不是登记册里全部 23 条", readiness)
        for rule_id, (family, severity, risk, level) in all_six.items():
            rule = self.by_id[rule_id]
            self.assertEqual(rule["lifecycle"], "validated", rule_id)
            self.assertEqual(rule["rule_family"], family, rule_id)
            self.assertEqual(rule["classification"]["severity"], severity, rule_id)
            self.assertEqual(rule["classification"]["risk_nature"], risk, rule_id)
            self.assertEqual(rule["classification"]["dependency_level"], level, rule_id)
            self.assertFalse(rule["classification"]["gatekeeper"], rule_id)
            self.assertIsNone(rule["classification"]["gatekeeper_condition"], rule_id)
            badge = re.search(rf"\[`{re.escape(rule_id)}`\]\(([^)]+)\) · `validated`", index)
            self.assertIsNotNone(badge, rule_id)
            card = (KNOWLEDGE_BASE / badge.group(1)).read_text(encoding="utf-8")
            self.assertEqual(_lifecycle_tokens(card), {"validated"}, rule_id)
            self.assertNotIn("NetBox 试点结果", card.replace("也没有 NetBox 试点结果", ""))
        mutable = (KNOWLEDGE_BASE / "catalog/code_smell/code.global_mutable_state.md").read_text(encoding="utf-8")
        self.assertIn("code.mutable_default_argument.md", mutable)
        self.assertEqual(_lifecycle_tokens(mutable), {"validated"})
        gap = self.by_id["code.global_mutable_state"]["rationale"]["coverage_gap"]
        self.assertIn("code.mutable_default_argument", gap)
        self.assertEqual(self.by_id["code.global_mutable_state"]["lifecycle"], "validated")


class DraftContractConsistencyTests(unittest.TestCase):
    """Registry prose stays on the approved 011 boundaries for two drafts."""

    def setUp(self) -> None:
        self.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))

    def _rule(self, rule_id: str) -> dict:
        return next(rule for rule in self.registry["rules"] if rule["rule_id"] == rule_id)

    def test_parameter_added_target_is_same_file_surface(self) -> None:
        rule = self._rule("api.drf_public_parameter_added")
        self.assertEqual(rule["lifecycle"], "validated")
        target = rule["definition"]["target"]
        self.assertNotIn("已路由 DRF", target)
        self.assertNotIn("已路由 APIView", target)
        self.assertIn("同一文件", target)
        self.assertIn("Serializer", target)
        self.assertIn("@api_view", target)
        self.assertIn("不是表面证据", target)
        self.assertNotIn("已路由", rule["rationale"]["observed_problem"])
        card = (
            KNOWLEDGE_BASE / "catalog/backend_contract/api.drf_public_parameter_added.md"
        ).read_text(encoding="utf-8")
        self.assertIn("不把已路由写成检测前提", card)
        self.assertIn("router.register", card)
        self.assertIn("也不证明 URL 已经登记", card)

    def test_decorator_removed_suppression_is_same_file(self) -> None:
        rule = self._rule("auth.drf_permission_decorator_removed")
        self.assertEqual(rule["lifecycle"], "validated")
        trigger = rule["definition"]["trigger"]
        self.assertIn("同一文件的 head 出现 permission_classes 赋值", trigger)
        self.assertIn("无关类", trigger)
        self.assertIn("未决提议", trigger)
        card = (
            KNOWLEDGE_BASE / "catalog/backend_contract/auth.drf_permission_decorator_removed.md"
        ).read_text(encoding="utf-8")
        self.assertIn("class OtherView(APIView):", card)
        self.assertIn("permission_classes = [IsAuthenticated]", card)
        self.assertIn("设计终态是 Unanalyzed，不是 Hit", card)
        self.assertIn("收窄到同一个函数或同一个类，是未决提议", card)
        self.assertNotIn("同一所有者的 head 上出现", card)


class Task017CardContractTests(unittest.TestCase):
    """017 card contracts. Detectors are intentionally unchanged."""

    def setUp(self) -> None:
        self.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))
        self.by_id = {rule["rule_id"]: rule for rule in self.registry["rules"]}

    def test_gatekeeper_conditions_match_the_cards(self) -> None:
        destructive = self.by_id["data.django_destructive_migration"]
        self.assertTrue(destructive["classification"]["gatekeeper"])
        condition = destructive["classification"]["gatekeeper_condition"]
        self.assertIn("DeleteModel", condition)
        self.assertIn("RemoveField", condition)
        self.assertIn("不是 DeleteField", condition)
        self.assertNotIn("裸 RunSQL", condition)
        card = (KNOWLEDGE_BASE / "catalog/breaking_impact/data.django_destructive_migration.md").read_text(encoding="utf-8")
        self.assertRegex(card, r"(?m)^\| 一票抬升 \| `true` \|$")
        self.assertIn(condition, card)

        policy = self.by_id["auth.drf_permission_policy_downgrade"]
        self.assertTrue(policy["classification"]["gatekeeper"])
        allow = policy["classification"]["gatekeeper_condition"]
        self.assertIn("AllowAny", allow)
        self.assertIn("空列表", allow)
        card = (KNOWLEDGE_BASE / "catalog/backend_contract/auth.drf_permission_policy_downgrade.md").read_text(encoding="utf-8")
        self.assertRegex(card, r"(?m)^\| 一票抬升 \| `true` \|$")
        self.assertIn(allow, card)

    def test_known_framework_bases_are_written_and_not_runtime(self) -> None:
        from prisk.domain.rules import RULE_CATALOG

        mapping = (KNOWLEDGE_BASE / "known-framework-bases.md").read_text(encoding="utf-8")
        self.assertIn("HyperlinkedModelSerializer", mapping)
        self.assertIn("GenericAPIView", mapping)
        self.assertIn(".prisk.toml", mapping)
        self.assertIn("base_mappings", mapping)
        self.assertIn("restrict_queryset", mapping)
        catalog_ids = {item["rule_id"] for item in RULE_CATALOG}
        self.assertIn("api.drf_viewset_action_changed", catalog_ids)
        self.assertEqual(self.by_id["api.drf_viewset_action_changed"]["lifecycle"], "validated")
        added = (KNOWLEDGE_BASE / "catalog/backend_contract/api.drf_public_parameter_added.md").read_text(encoding="utf-8")
        self.assertIn("known-framework-bases.md", added)
        self.assertIn("省略 `required` 仍然 Unanalyzed", added)

    def test_detector_followups_stay_documented(self) -> None:
        bare = (KNOWLEDGE_BASE / "catalog/code_smell/code.bare_exception.md").read_text(encoding="utf-8")
        self.assertIn("except Exception", bare)
        self.assertIn("BROAD_HANDLER_NAMES", bare)
        self.assertIn("不是本规则的 Hit", bare)
        self.assertEqual(self.by_id["code.bare_exception"]["definition"]["trigger_features"][0]["threshold"], ["bare", "BaseException"])
        opened = (KNOWLEDGE_BASE / "catalog/code_smell/code.unmanaged_open.md").read_text(encoding="utf-8")
        self.assertIn("Path(...).open", opened)
        self.assertIn("Task 020 后 Path.open 运行时与合同一致", opened)
        non_null = (KNOWLEDGE_BASE / "catalog/breaking_impact/data.django_non_null_constraint_tightened.md").read_text(encoding="utf-8")
        self.assertIn("不能只因为省略了 `null=True` 就 Hit", non_null)
        sensitive = (KNOWLEDGE_BASE / "catalog/backend_contract/config.django_sensitive_settings_changed.md").read_text(encoding="utf-8")
        self.assertIn("`DEBUG = True` 改为 `DEBUG = False`，记 NotFound", sensitive)
        removed = (KNOWLEDGE_BASE / "catalog/backend_contract/api.drf_public_parameter_removed.md").read_text(encoding="utf-8")
        self.assertIn("Meta.fields", removed)
        self.assertIn("unsupported_stage04_details", removed)


HISTORICAL_BASELINE_RULE_IDS = frozenset({
    "api.signature_changed",
    "auth.permission_structure_changed",
    "data.transaction_structure_changed",
    "config.configuration_structure_changed",
    "code.exception_structure_changed",
})

STALE_IMPLEMENTED_PHRASES = (
    "没有检测器",
    "尚未接入检测器",
    "今天不会执行抬升",
    "BROAD_HANDLER_NAMES 仍包含",
    "运行时仍排除属性调用",
    "仍被运行时漏掉",
    "映射表不由运行时执行",
    "检测器还不读这张表",
    "不生成运行时 Finding",
    "\x0b",
)


def _validate_against_schema(node: object, schema: dict, root_schema: dict, path: str = "$") -> list[str]:
    """Minimal self-contained JSON Schema validator covering the rule-metadata schema subset."""
    errors: list[str] = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if ref.startswith("#/$defs/"):
            target = root_schema["$defs"][ref.split("/", 2)[2]]
            return _validate_against_schema(node, target, root_schema, path)
    if "const" in schema and node != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {node!r}")
    if "enum" in schema and node not in schema["enum"]:
        errors.append(f"{path}: value {node!r} not in enum {schema['enum']!r}")
    expected_type = schema.get("type")
    if expected_type is not None:
        allowed_types = expected_type if isinstance(expected_type, list) else [expected_type]
        type_ok = False
        for t in allowed_types:
            if t == "object" and isinstance(node, dict):
                type_ok = True
            elif t == "array" and isinstance(node, list):
                type_ok = True
            elif t == "string" and isinstance(node, str):
                type_ok = True
            elif t == "boolean" and isinstance(node, bool):
                type_ok = True
            elif t == "null" and node is None:
                type_ok = True
        if not type_ok:
            errors.append(f"{path}: expected type {allowed_types}, got {type(node).__name__}")
            return errors
    if isinstance(node, str):
        if "minLength" in schema and len(node) < schema["minLength"]:
            errors.append(f"{path}: string shorter than minLength {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], node):
            errors.append(f"{path}: string {node!r} does not match pattern {schema['pattern']!r}")
    if isinstance(node, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in node:
                errors.append(f"{path}: missing required key {req!r}")
        if schema.get("additionalProperties") is False:
            extra = set(node) - set(props)
            if extra:
                errors.append(f"{path}: unexpected additional keys {sorted(extra)}")
        for key, value in node.items():
            if key in props:
                errors.extend(_validate_against_schema(value, props[key], root_schema, f"{path}.{key}"))
    if isinstance(node, list) and "items" in schema:
        for idx, item in enumerate(node):
            errors.extend(_validate_against_schema(item, schema["items"], root_schema, f"{path}[{idx}]"))
    return errors


class RuleContractAlignmentTests(unittest.TestCase):
    """Task 033/035 three-way contract guards across runtime code, registry, schema, and cards."""

    def setUp(self) -> None:
        self.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8-sig"))
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8-sig"))
        self.active_research = [
            r for r in self.registry["rules"] if r["lifecycle"] in {"implemented", "validated"}
        ]

    def test_registry_strictly_matches_json_schema(self) -> None:
        errors = _validate_against_schema(self.registry, self.schema, self.schema)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_runtime_catalog_and_registry_implemented_rules_align_three_way(self) -> None:
        from prisk.domain.scoring import gatekeeper_rules
        from prisk.domain.rules import RULE_CATALOG

        catalog_by_id = {item["rule_id"]: item for item in RULE_CATALOG}
        runtime_research_ids = set(catalog_by_id)
        registry_active_ids = {rule["rule_id"] for rule in self.active_research}
        self.assertEqual(len(registry_active_ids), 57)
        self.assertEqual(runtime_research_ids, registry_active_ids)

        runtime_gk = set(gatekeeper_rules())
        registry_gk = {rule["rule_id"] for rule in self.active_research if rule["classification"]["gatekeeper"]}
        self.assertEqual(runtime_gk, registry_gk)

        index_text = (KNOWLEDGE_BASE / "README.md").read_text(encoding="utf-8")
        for rule in self.active_research:
            rid = rule["rule_id"]
            lifecycle = rule["lifecycle"]
            # Runtime severity == registry severity
            self.assertEqual(
                catalog_by_id[rid]["severity"].lower(),
                rule["classification"]["severity"].lower(),
                f"Severity mismatch for {rid}",
            )
            # Card severity & gatekeeper == registry
            match = re.search(rf"\[`{re.escape(rid)}`\]\(([^)]+)\) · `{lifecycle}`", index_text)
            self.assertIsNotNone(match, f"Missing card link for {rid} ({lifecycle})")
            card_text = (KNOWLEDGE_BASE / match.group(1)).read_text(encoding="utf-8")
            self.assertRegex(
                card_text,
                rf"(?m)^\|\s*严重度\s*\|\s*`{re.escape(rule['classification']['severity'])}`\s*\|$",
                f"Card severity mismatch for {rid}",
            )
            expected_gk = "true" if rule["classification"]["gatekeeper"] else "false"
            self.assertRegex(
                card_text,
                rf"(?m)^\|\s*一票抬升\s*\|\s*`{expected_gk}`\s*\|$",
                f"Card gatekeeper mismatch for {rid}",
            )

    def test_implemented_rules_have_authoritative_references_and_no_stale_phrases(self) -> None:
        index_text = (KNOWLEDGE_BASE / "README.md").read_text(encoding="utf-8")
        for rule in self.registry["rules"]:
            rid = rule["rule_id"]
            refs = rule["basis"]["references"]
            self.assertGreaterEqual(len(refs), 1, f"{rid} needs at least 1 basis reference")
            for ref in refs:
                self.assertNotIn("待补充", ref, rid)
        for rule in self.active_research:
            rid = rule["rule_id"]
            lifecycle = rule["lifecycle"]
            refs = rule["basis"]["references"]
            self.assertGreaterEqual(len(refs), 2, f"{rid} needs at least 2 authoritative references")

            registry_blob = json.dumps(rule, ensure_ascii=False)
            for stale in STALE_IMPLEMENTED_PHRASES:
                self.assertNotIn(stale, registry_blob, f"Stale phrase {stale!r} in registry for {rid}")

            match = re.search(rf"\[`{re.escape(rid)}`\]\(([^)]+)\) · `{lifecycle}`", index_text)
            self.assertIsNotNone(match, rid)
            card_text = (KNOWLEDGE_BASE / match.group(1)).read_text(encoding="utf-8")
            for stale in STALE_IMPLEMENTED_PHRASES:
                self.assertNotIn(stale, card_text, f"Stale phrase {stale!r} in card for {rid}")

    def test_rules_manual_matches_generator(self) -> None:
        import importlib.util

        script_path = ROOT / "backend" / "scripts" / "generate_rules_manual.py"
        spec = importlib.util.spec_from_file_location("prisk_generate_rules_manual", script_path)
        self.assertIsNotNone(spec)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        manual_path = KNOWLEDGE_BASE / "README.md"
        self.assertTrue(manual_path.is_file(), f"Missing generated rules manual: {manual_path}")
        expected = module.render_rules_manual()
        actual = manual_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(
            actual,
            expected,
            "docs/rules/README.md drifted from DEFAULT_RULE_REGISTRY / PRESETS. "
            "Run: backend/.venv/Scripts/python.exe backend/scripts/generate_rules_manual.py",
        )

    def test_runtime_rule_specs_preserve_full_card_metadata(self) -> None:
        from prisk.domain.rules import DEFAULT_RULE_REGISTRY, enriched_rule_detail
        from prisk.domain.scoring import DEFAULT_PRESET, PRESETS

        default_cfg = PRESETS[DEFAULT_PRESET]
        for raw_rule in self.active_research:
            rid = raw_rule["rule_id"]
            spec = DEFAULT_RULE_REGISTRY.spec(rid)
            self.assertIsNotNone(spec, rid)
            assert spec is not None

            self.assertEqual(spec.version, raw_rule["version"], rid)
            self.assertEqual(spec.owner, raw_rule["owner"], rid)
            self.assertEqual(list(spec.applicability), raw_rule["classification"]["applicability"], rid)
            self.assertEqual(list(spec.target_layer), raw_rule["classification"]["target_layer"], rid)
            self.assertEqual(spec.rationale.to_dict(), raw_rule["rationale"], rid)
            self.assertEqual(spec.basis.to_dict(), raw_rule["basis"], rid)
            self.assertEqual(spec.limitations_detail.to_dict(), raw_rule["limitations"], rid)
            self.assertEqual(spec.validation_obligation.to_dict(), raw_rule["validation_obligation"], rid)

            defn_dict = spec.definition.to_dict()
            self.assertEqual(defn_dict["target"], raw_rule["definition"]["target"], rid)
            self.assertEqual(defn_dict["trigger"], raw_rule["definition"]["trigger"], rid)
            self.assertEqual(defn_dict["non_trigger"], raw_rule["definition"]["non_trigger"], rid)
            self.assertEqual(defn_dict["inputs"], raw_rule["definition"]["inputs"], rid)
            self.assertEqual(defn_dict["finding"], raw_rule["definition"]["finding"], rid)
            self.assertEqual(defn_dict["evidence_location"], raw_rule["definition"]["evidence_location"], rid)
            self.assertEqual(defn_dict["context_slice"], raw_rule["definition"]["context_slice"], rid)
            self.assertEqual(defn_dict["impact_type"], raw_rule["definition"]["impact_type"], rid)
            self.assertEqual(
                len(defn_dict["trigger_features"]),
                len(raw_rule["definition"]["trigger_features"]),
                rid,
            )

            detail = enriched_rule_detail(
                rid,
                default_weights=default_cfg["rule_weights"],
                default_enabled=set(default_cfg["enabled_rules"]),
                presets=PRESETS,
            )
            self.assertIsNotNone(detail, rid)
            assert detail is not None
            self.assertEqual(set(detail["preset_membership"].keys()), set(PRESETS.keys()), rid)

        self.assertIsNone(enriched_rule_detail("unknown.nonexistent_rule"))


if __name__ == "__main__":
    unittest.main()
