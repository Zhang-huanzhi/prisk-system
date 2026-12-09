"""Rules domain package backed by the unified single-source RuleRegistry."""

from .catalog import (
    DOMAIN_LABELS,
    RULE_CATALOG,
    RULE_DOMAINS,
    RULE_ID_SET,
    RULE_IDS,
    RULES_BY_ID,
    enriched_rule_catalog,
    rule_domain,
    rule_name,
    validate_rule_catalog,
)
from .engine import RULE_EVALUATION_SCHEMA_VERSION, RULE_SCHEMA_VERSION, evaluate_rules
from .registry import (
    DEFAULT_RULE_REGISTRY,
    CollectorGroup,
    RuleParamSpec,
    RuleRegistry,
    RuleSpec,
    RuntimeRuleBinding,
)
from .workflow import COLLABORATION_RULE_ID

__all__ = [
    "COLLABORATION_RULE_ID",
    "DEFAULT_RULE_REGISTRY",
    "DOMAIN_LABELS",
    "RULE_CATALOG",
    "RULE_DOMAINS",
    "RULE_EVALUATION_SCHEMA_VERSION",
    "RULE_ID_SET",
    "RULE_IDS",
    "RULE_SCHEMA_VERSION",
    "RULES_BY_ID",
    "CollectorGroup",
    "RuleParamSpec",
    "RuleRegistry",
    "RuleSpec",
    "RuntimeRuleBinding",
    "enriched_rule_catalog",
    "evaluate_rules",
    "rule_domain",
    "rule_name",
    "validate_rule_catalog",
]
