"""Django pack settings rules and global default-permission GatekeeperHook."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any

from ....ast.framework_bases import DRF_GLOBAL_SETTING_NAMES, SENSITIVE_SETTING_NAMES
from ...core.base import (
    REASON_DETAILS,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_statement as _parse_statement,
    record_path as _path,
)


SENSITIVE_RULE_ID = "config.django_sensitive_settings_changed"
DRF_GLOBAL_SETTINGS_RULE_ID = "config.drf_global_settings_weakened"
CONFIG_RULE_IDS: frozenset[str] = frozenset({
    SENSITIVE_RULE_ID,
    DRF_GLOBAL_SETTINGS_RULE_ID,
})

_CORS_OPEN_SETTING_NAMES: frozenset[str] = frozenset({
    "CORS_ALLOW_ALL_ORIGINS",
    "CORS_ORIGIN_ALLOW_ALL",
})
_DRF_CONTROLLED_KEYS: frozenset[str] = frozenset({
    "DEFAULT_PERMISSION_CLASSES",
    "DEFAULT_AUTHENTICATION_CLASSES",
    "DEFAULT_THROTTLE_CLASSES",
    "DEFAULT_PAGINATION_CLASS",
})
_REASON_DETAILS = REASON_DETAILS
_GLOBAL_PERM_EMPTY = re.compile(
    r"""["']DEFAULT_PERMISSION_CLASSES["']\s*[:\]]\s*(?:=\s*)?(?:\[\s*\]|\(\s*\))"""
)
_GLOBAL_PERM_ALLOW_ANY = re.compile(
    r"""["']DEFAULT_PERMISSION_CLASSES["']\s*[:\]]\s*(?:=\s*)?[\[\(][^\]\)]*\bAllowAny\b"""
)


def _parse_assignment(segment: str) -> tuple[str | None, ast.AST | None]:
    prepared = textwrap.dedent(segment).strip("\n")
    if not prepared.strip():
        return None, None
    try:
        tree = ast.parse(prepared)
    except SyntaxError:
        return None, None
    if len(tree.body) != 1:
        return None, None
    statement = tree.body[0]
    if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
        return statement.targets[0].id, statement.value
    if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
        return statement.target.id, statement.value
    return None, None


def _const_bool(value: ast.AST | None) -> bool | None:
    if isinstance(value, ast.Constant) and isinstance(value.value, bool):
        return value.value
    return None


def _str_list_has_star(value: ast.AST | None) -> bool | None:
    if not isinstance(value, (ast.List, ast.Tuple)):
        return None
    texts: list[str] = []
    for element in value.elts:
        if isinstance(element, ast.Constant) and isinstance(element.value, str):
            texts.append(element.value)
        else:
            return None
    return "*" in texts


def _password_literal(value: ast.AST | None) -> str | None | object:
    missing = object()
    if not isinstance(value, ast.Dict):
        return missing
    for key, item in zip(value.keys, value.values):
        if isinstance(key, ast.Constant) and key.value == "default" and isinstance(item, ast.Dict):
            for nested_key, nested_value in zip(item.keys, item.values):
                if isinstance(nested_key, ast.Constant) and nested_key.value == "PASSWORD":
                    if isinstance(nested_value, ast.Constant) and isinstance(nested_value.value, str):
                        return nested_value.value
                    return None
            return None
        if isinstance(key, ast.Constant) and key.value == "PASSWORD":
            if isinstance(item, ast.Constant) and isinstance(item.value, str):
                return item.value
            return None
    return missing


def classify_sensitive_direction(
    name: str,
    *,
    base_segment: str | None,
    head_segment: str | None,
    truncated: bool = False,
) -> dict[str, Any]:
    """Return direction: hit | not_found | unanalyzed for one sensitive setting."""
    if name not in SENSITIVE_SETTING_NAMES:
        return {"direction": "unanalyzed", "reason": "missing_framework_context", "setting_name": name}
    if truncated:
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}
    head_name, head_value = _parse_assignment(head_segment or "")
    base_name, base_value = _parse_assignment(base_segment or "")
    if head_segment and head_name not in {None, name}:
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}
    if head_segment and head_name is None and head_value is None:
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    if name == "DEBUG":
        head_bool = _const_bool(head_value)
        base_bool = _const_bool(base_value)
        if head_bool is True and base_bool is not True:
            return {"direction": "hit", "reason": "loosened", "setting_name": name}
        if head_bool is False and base_bool is True:
            return {"direction": "not_found", "reason": "tightened", "setting_name": name}
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    if name in {"CSRF_COOKIE_SECURE", "SESSION_COOKIE_SECURE"}:
        head_bool = _const_bool(head_value)
        base_bool = _const_bool(base_value)
        if head_bool is False and base_bool is not False:
            return {"direction": "hit", "reason": "loosened", "setting_name": name}
        if head_bool is True and base_bool is False:
            return {"direction": "not_found", "reason": "tightened", "setting_name": name}
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    if name == "ALLOWED_HOSTS":
        head_star = _str_list_has_star(head_value)
        base_star = _str_list_has_star(base_value) if base_segment else False
        if head_star is None or (base_segment and base_star is None and base_value is not None):
            return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}
        if head_star is True and base_star is not True:
            return {"direction": "hit", "reason": "loosened", "setting_name": name}
        if head_star is False and base_star is True:
            return {"direction": "not_found", "reason": "tightened", "setting_name": name}
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    if name == "SECRET_KEY":
        head_str = head_value.value if isinstance(head_value, ast.Constant) and isinstance(head_value.value, str) else None
        base_str = base_value.value if isinstance(base_value, ast.Constant) and isinstance(base_value.value, str) else None
        if head_str and (base_str is None or head_str != base_str):
            return {"direction": "hit", "reason": "loosened", "setting_name": name}
        if base_str and head_value is not None and head_str is None:
            return {"direction": "not_found", "reason": "tightened", "setting_name": name}
        if head_segment is None and base_segment:
            return {"direction": "hit", "reason": "removed", "setting_name": name}
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    if name == "SECRET_KEY_FALLBACKS":
        def _literal_strs(value: ast.AST | None) -> list[str] | None:
            if not isinstance(value, (ast.List, ast.Tuple)):
                return None
            out: list[str] = []
            for element in value.elts:
                if isinstance(element, ast.Constant) and isinstance(element.value, str):
                    out.append(element.value)
                else:
                    return None
            return out
        head_list = _literal_strs(head_value)
        base_list = _literal_strs(base_value) if base_segment else []
        if head_list is None or (base_segment and base_list is None and base_value is not None):
            return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}
        if head_list and (not base_list or any(item not in (base_list or []) for item in head_list)):
            return {"direction": "hit", "reason": "loosened", "setting_name": name}
        if base_list and (not head_list or len(head_list) < len(base_list)):
            return {"direction": "not_found", "reason": "tightened", "setting_name": name}
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    if name == "DATABASES":
        missing = object()
        head_password = _password_literal(head_value)
        base_password = _password_literal(base_value) if base_segment else missing
        if head_password is missing or (base_segment and base_password is missing and base_value is not None):
            return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}
        if isinstance(head_password, str) and head_password and head_password != base_password:
            return {"direction": "hit", "reason": "loosened", "setting_name": name}
        if isinstance(base_password, str) and base_password and head_password is None:
            return {"direction": "not_found", "reason": "tightened", "setting_name": name}
        return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}

    return {"direction": "unanalyzed", "reason": "unsupported_structure_details", "setting_name": name}


def _module_level_field(node: dict[str, Any]) -> bool:
    details = node.get("details") if isinstance(node.get("details"), dict) else {}
    scope = details.get("scope")
    if scope == "<module>":
        return True
    qname = str(node.get("qualified_name") or node.get("name") or "")
    return qname.startswith("<module>.") or ("." not in qname)


def _paired_base_field(file_item: dict[str, Any], head: dict[str, Any]) -> dict[str, Any] | None:
    match_key = head.get("match_key")
    name = head.get("name")
    if match_key:
        for node in _nodes(file_item, side="base", kind="field"):
            if node.get("match_key") == match_key:
                return node
    for node in _nodes(file_item, side="base", kind="field"):
        if node.get("name") == name and _module_level_field(node):
            return node
    return None


def _collect_sensitive(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if SENSITIVE_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    seen_names: set[str] = set()
    for node in _nodes(file_item, side="head", kind="field"):
        if not _changed(node):
            continue
        if not _module_level_field(node):
            continue
        name = str(node.get("name") or "")
        if name not in SENSITIVE_SETTING_NAMES:
            continue
        seen_names.add(name)
        truncated = bool(node.get("source_segment_truncated"))
        base = _paired_base_field(file_item, node)
        direction = classify_sensitive_direction(
            name,
            base_segment=None if base is None else str(base.get("source_segment") or ""),
            head_segment=str(node.get("source_segment") or ""),
            truncated=truncated or bool(base and base.get("source_segment_truncated")),
        )
        node_id = str(node.get("node_id") or "")
        if direction["direction"] == "hit":
            examined += 1
            findings.append(_finding(
                SENSITIVE_RULE_ID,
                f"敏感设置 {name} 呈放宽或不安全方向。此线索只要求复核配置方向，不表示密钥已泄露。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    setting_name=name,
                    direction=direction.get("reason"),
                ),
                "pr_intrinsic_risk",
            ))
        elif direction["direction"] == "not_found":
            examined += 1
        else:
            gaps.append({"path": path, "node_id": node_id, "reason": str(direction.get("reason") or _REASON_DETAILS)})
    # removed sensitive assignment on base only
    for node in _nodes(file_item, side="base", kind="field"):
        if not _changed(node) or not _module_level_field(node):
            continue
        name = str(node.get("name") or "")
        if name not in SENSITIVE_SETTING_NAMES or name in seen_names:
            continue
        direction = classify_sensitive_direction(
            name,
            base_segment=str(node.get("source_segment") or ""),
            head_segment=None,
            truncated=bool(node.get("source_segment_truncated")),
        )
        if direction["direction"] == "hit":
            examined += 1
            findings.append(_finding(
                SENSITIVE_RULE_ID,
                f"敏感设置 {name} 被删除。此线索只要求复核配置方向。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    setting_name=name,
                    direction=direction.get("reason"),
                ),
                "pr_intrinsic_risk",
            ))
        elif direction["direction"] == "unanalyzed":
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": str(direction.get("reason") or _REASON_DETAILS)})
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _drf_class_list_state(value: ast.AST | None) -> dict[str, Any]:
    """Classify a DRF setting list/tuple of dotted class strings or class symbols."""
    if not isinstance(value, (ast.List, ast.Tuple)):
        return {"status": "unsupported"}
    if not value.elts:
        return {"status": "ready", "empty": True, "has_allow_any": False, "items": []}
    items: list[str] = []
    for element in value.elts:
        if isinstance(element, ast.Starred):
            return {"status": "unsupported"}
        if isinstance(element, ast.Constant) and isinstance(element.value, str):
            text = element.value.strip()
            if not text:
                return {"status": "unsupported"}
            items.append(text.rsplit(".", 1)[-1])
        else:
            name = _expr_last_segment(element)
            if name is None:
                return {"status": "unsupported"}
            items.append(name)
    has_allow_any = any(item == "AllowAny" for item in items)
    return {"status": "ready", "empty": False, "has_allow_any": has_allow_any, "items": items}


def _drf_pagination_state(value: ast.AST | None) -> dict[str, Any]:
    if isinstance(value, ast.Constant) and value.value is None:
        return {"status": "ready", "is_none": True}
    if isinstance(value, ast.Constant) and isinstance(value.value, str) and value.value.strip():
        return {"status": "ready", "is_none": False}
    if isinstance(value, (ast.Name, ast.Attribute)):
        return {"status": "ready", "is_none": False}
    return {"status": "unsupported"}


def _parse_drf_dict(segment: str | None, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    if not segment or not segment.strip():
        return {"status": "absent", "entries": {}}
    name, value = _parse_assignment(segment)
    if name != "REST_FRAMEWORK" or not isinstance(value, ast.Dict):
        return {"status": "unsupported"}
    entries: dict[str, ast.AST] = {}
    for key, val in zip(value.keys, value.values):
        if key is None:
            return {"status": "unsupported"}
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            return {"status": "unsupported"}
        entries[key.value] = val
    return {"status": "ready", "entries": entries}


def _evaluate_drf_key_change(
    key_name: str,
    base_val: ast.AST | None,
    head_val: ast.AST | None,
) -> dict[str, Any]:
    """Return direction ('hit' | 'not_found' | 'unanalyzed') and metadata for one controlled DRF key."""
    if key_name == "DEFAULT_PERMISSION_CLASSES":
        base_state = _drf_class_list_state(base_val) if base_val is not None else None
        head_state = _drf_class_list_state(head_val) if head_val is not None else None
        if (base_state and base_state["status"] != "ready") or (head_state and head_state["status"] != "ready"):
            return {"direction": "unanalyzed", "reason": _REASON_DETAILS}
        base_weak = bool(base_state and (base_state["empty"] or base_state["has_allow_any"]))
        if head_state is None:
            if base_state is not None and not base_weak:
                return {
                    "direction": "hit",
                    "reason": "removed",
                    "gatekeeper_eligible": True,
                    "detail": "移除了全局 DEFAULT_PERMISSION_CLASSES（DRF 默认将回退为 AllowAny）",
                }
            return {"direction": "not_found"}
        head_weak = bool(head_state["empty"] or head_state["has_allow_any"])
        if head_weak and not base_weak:
            form = "empty" if head_state["empty"] else "AllowAny"
            return {
                "direction": "hit",
                "reason": f"loosened:{form}",
                "gatekeeper_eligible": True,
                "detail": f"全局 DEFAULT_PERMISSION_CLASSES 放宽为 {form}",
            }
        return {"direction": "not_found"}

    if key_name == "DEFAULT_AUTHENTICATION_CLASSES":
        base_state = _drf_class_list_state(base_val) if base_val is not None else None
        head_state = _drf_class_list_state(head_val) if head_val is not None else None
        if (base_state and base_state["status"] != "ready") or (head_state and head_state["status"] != "ready"):
            return {"direction": "unanalyzed", "reason": _REASON_DETAILS}
        base_empty = bool(base_state and base_state["empty"])
        if head_state is None:
            if base_state is not None and not base_empty:
                return {
                    "direction": "hit",
                    "reason": "removed",
                    "gatekeeper_eligible": False,
                    "detail": "移除了全局 DEFAULT_AUTHENTICATION_CLASSES",
                }
            return {"direction": "not_found"}
        if head_state["empty"] and not base_empty:
            return {
                "direction": "hit",
                "reason": "loosened:empty",
                "gatekeeper_eligible": False,
                "detail": "全局 DEFAULT_AUTHENTICATION_CLASSES 设为空列表，禁用默认认证",
            }
        return {"direction": "not_found"}

    if key_name == "DEFAULT_THROTTLE_CLASSES":
        base_state = _drf_class_list_state(base_val) if base_val is not None else None
        head_state = _drf_class_list_state(head_val) if head_val is not None else None
        if (base_state and base_state["status"] != "ready") or (head_state and head_state["status"] != "ready"):
            return {"direction": "unanalyzed", "reason": _REASON_DETAILS}
        base_empty = bool(base_state and base_state["empty"])
        if head_state is None:
            if base_state is not None and not base_empty:
                return {
                    "direction": "hit",
                    "reason": "removed",
                    "gatekeeper_eligible": False,
                    "detail": "移除了全局 DEFAULT_THROTTLE_CLASSES 限流配置",
                }
            return {"direction": "not_found"}
        if head_state["empty"] and not base_empty:
            return {
                "direction": "hit",
                "reason": "loosened:empty",
                "gatekeeper_eligible": False,
                "detail": "全局 DEFAULT_THROTTLE_CLASSES 设为空列表，关闭全局限流",
            }
        return {"direction": "not_found"}

    if key_name == "DEFAULT_PAGINATION_CLASS":
        base_state = _drf_pagination_state(base_val) if base_val is not None else None
        head_state = _drf_pagination_state(head_val) if head_val is not None else None
        if (base_state and base_state["status"] != "ready") or (head_state and head_state["status"] != "ready"):
            return {"direction": "unanalyzed", "reason": _REASON_DETAILS}
        base_is_none = bool(base_state and base_state["is_none"])
        if head_state is None:
            if base_state is not None and not base_is_none:
                return {
                    "direction": "hit",
                    "reason": "removed",
                    "gatekeeper_eligible": False,
                    "detail": "移除了全局 DEFAULT_PAGINATION_CLASS 分页配置",
                }
            return {"direction": "not_found"}
        if head_state["is_none"] and not base_is_none:
            return {
                "direction": "hit",
                "reason": "loosened:none",
                "gatekeeper_eligible": False,
                "detail": "全局 DEFAULT_PAGINATION_CLASS 设为 None，禁用全局默认分页",
            }
        return {"direction": "not_found"}

    return {"direction": "not_found"}


def _collect_drf_global_settings(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if DRF_GLOBAL_SETTINGS_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    # 1. Module-level REST_FRAMEWORK = {...} and CORS_ALLOW_ALL_ORIGINS / CORS_ORIGIN_ALLOW_ALL
    for node in _nodes(file_item, side="head", kind="field"):
        if not _changed(node) or not _module_level_field(node):
            continue
        name = str(node.get("name") or "")
        if name not in DRF_GLOBAL_SETTING_NAMES:
            continue
        node_id = str(node.get("node_id") or "")
        base = _paired_base_field(file_item, node)

        if name in _CORS_OPEN_SETTING_NAMES:
            if bool(node.get("source_segment_truncated")) or bool(base and base.get("source_segment_truncated")):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            head_n, head_val = _parse_assignment(str(node.get("source_segment") or ""))
            base_n, base_val = _parse_assignment(str((base or {}).get("source_segment") or ""))
            head_bool = _const_bool(head_val) if head_n == name else None
            base_bool = _const_bool(base_val) if (base is not None and base_n == name) else None
            if head_bool is None or (base is not None and base_bool is None and base_val is not None):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if head_bool is True and base_bool is not True:
                findings.append(_finding(
                    DRF_GLOBAL_SETTINGS_RULE_ID,
                    f"全局跨域配置 {name} = True，允许任意来源跨域访问 API。此线索不表示生产环境已暴露。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        setting_name=name,
                        setting_key=name,
                        direction="loosened",
                        gatekeeper_eligible=False,
                    ),
                    "external_impact",
                ))
            continue

        # REST_FRAMEWORK dict
        head_dict = _parse_drf_dict(
            str(node.get("source_segment") or ""),
            truncated=bool(node.get("source_segment_truncated")),
        )
        base_dict = _parse_drf_dict(
            None if base is None else str(base.get("source_segment") or ""),
            truncated=bool(base and base.get("source_segment_truncated")),
        )
        if head_dict["status"] != "ready" or base_dict["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        base_entries = base_dict.get("entries") or {}
        head_entries = head_dict.get("entries") or {}
        examined += 1
        for key in sorted(_DRF_CONTROLLED_KEYS):
            if key not in base_entries and key not in head_entries:
                continue
            eval_res = _evaluate_drf_key_change(key, base_entries.get(key), head_entries.get(key))
            if eval_res["direction"] == "unanalyzed":
                gaps.append({"path": path, "node_id": node_id, "reason": str(eval_res.get("reason") or _REASON_DETAILS)})
            elif eval_res["direction"] == "hit":
                findings.append(_finding(
                    DRF_GLOBAL_SETTINGS_RULE_ID,
                    f"REST_FRAMEWORK[{key!r}] 放宽：{eval_res['detail']}。此线索不表示生产环境已暴露。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        setting_name="REST_FRAMEWORK",
                        setting_key=key,
                        direction=eval_res.get("reason"),
                        gatekeeper_eligible=bool(eval_res.get("gatekeeper_eligible")),
                    ),
                    "external_impact",
                ))

    # 2. Subscript updates: REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] = [...]
    base_subscripts = {
        str((node.get("details") or {}).get("key_name") or ""): node
        for node in _nodes(file_item, side="base", kind="setting_subscript")
        if (node.get("details") or {}).get("key_readable") is True
    }
    for node in _nodes(file_item, side="head", kind="setting_subscript"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        node_id = str(node.get("node_id") or "")
        if details.get("key_readable") is not True or bool(node.get("source_segment_truncated")):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        key_name = str(details.get("key_name") or "")
        if key_name not in _DRF_CONTROLLED_KEYS:
            examined += 1
            continue
        head_stmt = _parse_statement(str(node.get("source_segment") or ""))
        head_val = head_stmt.value if isinstance(head_stmt, (ast.Assign, ast.AnnAssign)) else None
        base_node = base_subscripts.get(key_name)
        base_val = None
        if base_node is not None:
            if bool(base_node.get("source_segment_truncated")):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_stmt = _parse_statement(str(base_node.get("source_segment") or ""))
            base_val = base_stmt.value if isinstance(base_stmt, (ast.Assign, ast.AnnAssign)) else None
        eval_res = _evaluate_drf_key_change(key_name, base_val, head_val)
        if eval_res["direction"] == "unanalyzed":
            gaps.append({"path": path, "node_id": node_id, "reason": str(eval_res.get("reason") or _REASON_DETAILS)})
        else:
            examined += 1
            if eval_res["direction"] == "hit":
                findings.append(_finding(
                    DRF_GLOBAL_SETTINGS_RULE_ID,
                    f"REST_FRAMEWORK[{key_name!r}] 放宽：{eval_res['detail']}。此线索不表示生产环境已暴露。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        setting_name="REST_FRAMEWORK",
                        setting_key=key_name,
                        direction=eval_res.get("reason"),
                        gatekeeper_eligible=bool(eval_res.get("gatekeeper_eligible")),
                    ),
                    "external_impact",
                ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


class DrfGlobalPermissionHook:
    """Structural GatekeeperHook for DEFAULT_PERMISSION_CLASSES emptied or containing AllowAny."""

    rule_id = DRF_GLOBAL_SETTINGS_RULE_ID

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
        hits: list[dict[str, str]] = []
        for file_item in structure_or_report.get("files") or []:
            if not isinstance(file_item, dict):
                continue
            path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
            for node in file_item.get("nodes") or []:
                if not isinstance(node, dict) or node.get("side") not in {None, "head"}:
                    continue
                if not node.get("changed_lines"):
                    continue
                segment_text = node.get("source_segment")
                if isinstance(segment_text, str) and "DEFAULT_PERMISSION_CLASSES" in segment_text and (
                    _GLOBAL_PERM_EMPTY.search(segment_text) or _GLOBAL_PERM_ALLOW_ANY.search(segment_text)
                ):
                    hits.append({
                        "rule_id": self.rule_id,
                        "path": path,
                        "node_id": str(node.get("node_id") or ""),
                        "operation": "global_permission_AllowAny_or_empty",
                    })
        return hits


DJANGO_SETTINGS_COLLECTORS = {
    SENSITIVE_RULE_ID: _collect_sensitive,
    DRF_GLOBAL_SETTINGS_RULE_ID: _collect_drf_global_settings,
}
