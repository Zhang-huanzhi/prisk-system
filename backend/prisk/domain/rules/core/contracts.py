"""Framework-agnostic Rule Pack plugin contracts and taxonomy constants."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Protocol


RULE_DOMAINS: frozenset[str] = frozenset({"api", "auth", "data", "config", "code", "workflow"})
DOMAIN_ORDER: tuple[str, ...] = ("api", "auth", "data", "config", "code", "workflow")
DOMAIN_LABELS: dict[str, str] = {
    "api": "接口行为",
    "auth": "认证与权限",
    "data": "数据与持久化",
    "config": "应用配置",
    "code": "代码结构",
    "workflow": "过程协同",
}

QUALITY_ATTRS: frozenset[str] = frozenset({
    "security",
    "compatibility",
    "reliability",
    "maintainability",
    "process",
})
QUALITY_ATTR_ORDER: tuple[str, ...] = (
    "security",
    "compatibility",
    "reliability",
    "maintainability",
    "process",
)
QUALITY_ATTR_LABELS: dict[str, str] = {
    "security": "安全性",
    "compatibility": "兼容性",
    "reliability": "可靠性",
    "maintainability": "可维护性",
    "process": "过程协同",
}

BREAKING_IMPACTS: frozenset[str] = frozenset({
    "none",
    "contract_change",
    "breaking",
})
BREAKING_IMPACT_ORDER: tuple[str, ...] = ("breaking", "contract_change", "none")
BREAKING_IMPACT_LABELS: dict[str, str] = {
    "breaking": "破坏性变更",
    "contract_change": "契约变化",
    "none": "无破坏影响",
}

PACK_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
RULE_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")


def rule_domain(rule_id: str) -> str:
    """Return the domain prefix encoded in a two-part snake_case rule ID."""
    return rule_id.split(".", 1)[0]


@dataclass(frozen=True)
class RuleParamSpec:
    """Runtime-tunable threshold parameter schema for a rule."""

    name: str
    value_type: type
    min_value: int
    max_value: int
    default_value: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.value_type.__name__,
            "min": self.min_value,
            "max": self.max_value,
            "default": self.default_value,
        }


@dataclass(frozen=True)
class RuntimeRuleBinding:
    """Runtime execution contract bound to a rule ID (no duplicated research metadata)."""

    rule_id: str
    suggested_action: str
    enabled_by_default: bool = True
    params: tuple[RuleParamSpec, ...] = ()
    pack: str = ""


@dataclass(frozen=True)
class CollectorBatchResult:
    """Unified output returned by every Rule Pack collector."""

    findings: list[dict[str, Any]]
    gaps: list[dict[str, Any]]
    traces: dict[str, dict[str, Any]]
    workflow_terminals: dict[str, tuple[str, list[dict[str, Any]]]] = field(default_factory=dict)
    summary_flags: dict[str, bool] = field(default_factory=dict)


class PackCollectorFn(Protocol):
    """Unified callable signature implemented by Rule Pack collectors."""

    def __call__(
        self,
        structure_record: dict[str, Any],
        enabled: set[str],
        *,
        rule_thresholds: dict[str, dict[str, Any]] | None = None,
    ) -> CollectorBatchResult: ...


@dataclass(frozen=True)
class PackCollectorSpec:
    """Named collector registered by a PackManifest."""

    name: str
    collector: PackCollectorFn


class GatekeeperHook(Protocol):
    """Structural one-vote risk lift hook contributed by a Rule Pack."""

    rule_id: str

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]: ...


@dataclass(frozen=True)
class PackManifest:
    """Declarative runtime plugin manifest for one Rule Pack."""

    pack_id: str
    display_name: str
    description: str
    always_on: bool = False
    requires: tuple[str, ...] = ()
    pypi_packages: tuple[str, ...] = ()
    import_markers: tuple[str, ...] = ()
    bindings: tuple[RuntimeRuleBinding, ...] = ()
    collectors: tuple[PackCollectorSpec, ...] = ()
    gatekeeper_hooks: tuple[GatekeeperHook, ...] = ()
