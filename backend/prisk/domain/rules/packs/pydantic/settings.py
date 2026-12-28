"""Pydantic BaseSettings security-sensitive default weakening rule."""

from __future__ import annotations

import ast
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    record_path as _path,
)
from .common import (
    changed_head_field_names,
    class_header_untouched,
    classify_pydantic_class,
    collect_side_classes,
    extract_class_model_inventory,
)


SETTINGS_WEAKENED_ID = "config.pydantic_settings_weakened"

_DANGER_TRUE_SETTINGS: frozenset[str] = frozenset({
    "debug",
    "testing",
    "allow_insecure",
    "allow_insecure_cookies",
    "skip_auth",
    "disable_auth",
    "bypass_auth",
    "cors_allow_all_origins",
})

_DANGER_FALSE_SETTINGS: frozenset[str] = frozenset({
    "cookie_secure",
    "session_cookie_secure",
    "csrf_cookie_secure",
    "cookie_httponly",
    "verify_ssl",
    "ssl_verify",
    "tls_verify",
    "https_only",
    "secure_cookies",
    "csrf_enabled",
    "auth_enabled",
})

_ENV_SETTINGS: frozenset[str] = frozenset({"app_env", "env", "environment"})
_PROD_ENVS: frozenset[str] = frozenset({"prod", "production", "staging", "live"})
_DEV_ENVS: frozenset[str] = frozenset({"dev", "development", "local", "debug", "test", "testing"})

_WILDCARD_ORIGIN_SETTINGS: frozenset[str] = frozenset({
    "cors_allow_origins",
    "cors_origins",
    "allowed_origins",
    "allowed_hosts",
})

_SECRET_DEFAULT_SETTINGS: frozenset[str] = frozenset({
    "secret_key",
    "jwt_secret",
    "jwt_secret_key",
    "signing_key",
    "auth_secret",
})


def _unwrap_default_ast(value_ast: ast.AST | None) -> ast.AST | None:
    """Return the effective default value AST, unwrapping ``Field(default=...)``."""
    if value_ast is None:
        return None
    if isinstance(value_ast, ast.Call) and _expr_last_segment(value_ast.func) == "Field":
        for kw in value_ast.keywords:
            if kw.arg == "default":
                if isinstance(kw.value, ast.Constant) and kw.value.value is Ellipsis:
                    return None
                return kw.value
        if value_ast.args:
            first = value_ast.args[0]
            if isinstance(first, ast.Constant) and first.value is Ellipsis:
                return None
            return first
        return None
    return value_ast


def _contains_wildcard_str(node: ast.AST | None) -> str:
    if node is None:
        return "absent"
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return "wildcard" if node.value.strip() == "*" else "safe"
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        if any(isinstance(e, ast.Starred) for e in node.elts):
            return "unsupported"
        has_dynamic = False
        for elem in node.elts:
            if isinstance(elem, ast.Constant) and isinstance(elem.value, str):
                if elem.value.strip() == "*":
                    return "wildcard"
            else:
                has_dynamic = True
        return "unsupported" if has_dynamic else "safe"
    return "unsupported"


def _setting_category(name: str) -> str | None:
    lower = name.lower()
    if lower in _DANGER_TRUE_SETTINGS or lower.startswith(("allow_insecure", "skip_auth", "disable_auth", "bypass_auth")):
        return "danger_true"
    if lower in _DANGER_FALSE_SETTINGS:
        return "danger_false"
    if lower in _ENV_SETTINGS:
        return "env"
    if lower in _WILDCARD_ORIGIN_SETTINGS:
        return "wildcard_origins"
    if lower in _SECRET_DEFAULT_SETTINGS:
        return "secret_default"
    return None


def _evaluate_setting_delta(
    fname: str,
    category: str,
    base_val: ast.AST | None,
    head_val: ast.AST | None,
) -> tuple[str, str | None]:
    """Return ``('hit' | 'ok' | 'unsupported', reason_text)``."""
    b_def = _unwrap_default_ast(base_val)
    h_def = _unwrap_default_ast(head_val)

    if category == "danger_true":
        if h_def is None:
            return "ok", None
        if not (isinstance(h_def, ast.Constant) and isinstance(h_def.value, bool)):
            return "unsupported", None
        b_is_true = isinstance(b_def, ast.Constant) and b_def.value is True
        if h_def.value is True and not b_is_true:
            return "hit", f"{fname}=True"
        return "ok", None

    if category == "danger_false":
        if h_def is None:
            return "ok", None
        if not (isinstance(h_def, ast.Constant) and isinstance(h_def.value, bool)):
            return "unsupported", None
        b_is_false = isinstance(b_def, ast.Constant) and b_def.value is False
        if h_def.value is False and not b_is_false:
            return "hit", f"{fname}=False"
        return "ok", None

    if category == "env":
        if h_def is None:
            return "ok", None
        if not (isinstance(h_def, ast.Constant) and isinstance(h_def.value, str)):
            return "unsupported", None
        h_env = h_def.value.strip().lower()
        b_env = b_def.value.strip().lower() if isinstance(b_def, ast.Constant) and isinstance(b_def.value, str) else None
        if b_env in _PROD_ENVS and h_env in _DEV_ENVS:
            return "hit", f"{fname}: {b_env!r} → {h_env!r}"
        return "ok", None

    if category == "wildcard_origins":
        h_state = _contains_wildcard_str(h_def)
        b_state = _contains_wildcard_str(b_def)
        if h_state == "unsupported":
            return "unsupported", None
        if h_state == "wildcard" and b_state != "wildcard":
            return "hit", f"{fname} 放宽为通配符 '*'"
        return "ok", None

    if category == "secret_default":
        if h_def is None:
            return "ok", None
        if isinstance(h_def, ast.Constant) and isinstance(h_def.value, str):
            b_has_str = isinstance(b_def, ast.Constant) and isinstance(b_def.value, str) and bool(b_def.value)
            if h_def.value and not b_has_str:
                return "hit", f"{fname} 新增硬编码默认值"
            return "ok", None
        return "unsupported", None

    return "ok", None


def _collect_settings_weakened(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if SETTINGS_WEAKENED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_pydantic_class(head_cls, include_model=False, include_settings=True)
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        head_inv = extract_class_model_inventory(head_cls, file_item, "head")
        if head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        base_fields: dict[str, dict[str, Any]] = {}
        base_cls = base_classes.get(qname)
        if base_cls is not None:
            base_inv = extract_class_model_inventory(base_cls, file_item, "base")
            if base_inv["status"] != "ok":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_fields = base_inv["fields"]

        candidate_fields = (
            changed_head_field_names(file_item, qname)
            if (base_cls is None and class_header_untouched(head_cls)) or not head_inv["complete"]
            else set(head_inv["fields"])
        )
        weakened: list[str] = []
        has_unsupported = False
        for fname, h_meta in sorted(head_inv["fields"].items()):
            if fname not in candidate_fields:
                continue
            category = _setting_category(fname)
            if category is None:
                continue
            b_meta = base_fields.get(fname)
            b_val = b_meta["value_ast"] if b_meta is not None else None
            verdict, reason = _evaluate_setting_delta(fname, category, b_val, h_meta["value_ast"])
            if verdict == "hit" and reason:
                weakened.append(reason)
            elif verdict == "unsupported":
                has_unsupported = True

        if has_unsupported and not weakened:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        examined += 1
        if weakened:
            findings.append(_finding(
                SETTINGS_WEAKENED_ID,
                f"Pydantic BaseSettings {qname} 存在安全配置默认值放宽：{'；'.join(weakened)}。",
                _base_evidence(
                    path,
                    head_cls,
                    impact_type="external_impact",
                    settings_class=qname,
                    weakened_settings=weakened,
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


PYDANTIC_SETTINGS_COLLECTORS = {
    SETTINGS_WEAKENED_ID: _collect_settings_weakened,
}
