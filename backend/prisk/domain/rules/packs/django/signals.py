"""Django pack signal rule: receiver connection without dispatch_uid."""

from __future__ import annotations

import ast
import re
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    decorator_name as _decorator_name,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    record_path as _path,
)


SIGNAL_LEAK_ID = "data.django_signal_receiver_leak"

_SIGNAL_NAMES = frozenset({
    "pre_save", "post_save", "pre_delete", "post_delete", "m2m_changed",
    "pre_init", "post_init", "class_prepared", "pre_migrate", "post_migrate",
})
_OUT_OF_SET_SIGNALS = frozenset({
    "request_started", "request_finished", "got_request_exception",
    "user_logged_in", "user_logged_out", "user_login_failed",
})
_TASK_SIGNALS = frozenset({
    "before_task_publish", "after_task_publish", "task_prerun", "task_postrun",
    "task_retry", "task_success", "task_failure", "task_internal_error",
    "task_received", "task_revoked", "task_rejected", "task_unknown", "task_sent",
})
_SIGNAL_CONNECT_KEYWORDS = frozenset({"sender", "weak", "dispatch_uid"})
_CUSTOM_SIGNAL_BINDING = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:[A-Za-z0-9_.]+\.)?Signal\s*\(")


def _signal_from_receiver_call(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    tree = _parse_expr(segment)
    if tree is None:
        return {"status": "unsupported"}
    if not isinstance(tree, ast.Call) or _expr_last_segment(tree.func) != "receiver":
        return {"status": "other"}
    if not tree.args:
        return {"status": "unsupported"}
    names: list[str] = []
    first = tree.args[0]
    candidates = first.elts if isinstance(first, (ast.List, ast.Tuple)) else [first]
    for item in candidates:
        name = _expr_last_segment(item)
        if name is None:
            return {"status": "unsupported"}
        names.append(name)
    if any(name in _SIGNAL_NAMES for name in names):
        return {"status": "closed", "signals": names}
    return {"status": "framework", "signals": names}


def _custom_signal_names(file_item: dict[str, Any]) -> set[str]:
    """Names bound to ``Signal(...)`` in head nodes of the same file."""
    names: set[str] = set()
    for node in _nodes(file_item, side="head"):
        if node.get("kind") not in {"field", "literal_binding"}:
            continue
        match = _CUSTOM_SIGNAL_BINDING.match(str(node.get("source_segment") or ""))
        if match:
            names.add(match.group(1))
    return names


def _collect_signal_leak(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if SIGNAL_LEAK_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    seen_receiver_segments: set[str] = set()
    custom_signals = _custom_signal_names(file_item)
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        callee = str(details.get("callee") or "")
        last = _last_segment(callee)
        node_id = str(node.get("node_id") or "")
        keyword_names = details.get("keyword_names")
        if not isinstance(keyword_names, list):
            keyword_names = []
        has_star_kwargs = any(item is None for item in keyword_names)
        kw_set = {str(item) for item in keyword_names if isinstance(item, str)}
        if last == "connect":
            if "." not in callee:
                # Bare connect(...) is not a signal registration surface on the card.
                continue
            receiver = callee.rsplit(".", 1)[0]
            signal_name = _last_segment(receiver)
            if signal_name is None:
                # Card section 6: an unreadable receiver is a known miss, not a gap.
                continue
            if signal_name not in _SIGNAL_NAMES:
                # Card: names outside the closed set (request_finished, task signals,
                # custom Signal()) are Unanalyzed with missing_framework_context.
                if (
                    signal_name in _OUT_OF_SET_SIGNALS
                    or signal_name in _TASK_SIGNALS
                    or signal_name in custom_signals
                    or kw_set & _SIGNAL_CONNECT_KEYWORDS
                ):
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if has_star_kwargs:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            args_count = details.get("args_count")
            if not isinstance(args_count, int):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if args_count >= 4:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if "dispatch_uid" in kw_set:
                continue
            findings.append(_finding(
                SIGNAL_LEAK_ID,
                f"信号 {signal_name}.connect 缺少 dispatch_uid。此线索不表示接收器已重复执行。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    signal_name=signal_name,
                    connect_form="connect",
                    keyword_names=sorted(kw_set),
                    args_count=args_count,
                ),
                "pr_intrinsic_risk",
            ))
            continue
        if last == "receiver":
            segment = str(node.get("source_segment") or "")
            classified = _signal_from_receiver_call(
                segment,
                truncated=bool(node.get("source_segment_truncated")),
            )
            if classified["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if classified["status"] == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if classified["status"] != "closed":
                examined += 1
                continue
            if has_star_kwargs:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            seen_receiver_segments.add(segment)
            if "dispatch_uid" in kw_set:
                continue
            signal_name = next(name for name in classified["signals"] if name in _SIGNAL_NAMES)
            findings.append(_finding(
                SIGNAL_LEAK_ID,
                f"@receiver({signal_name}) 缺少 dispatch_uid。此线索不表示接收器已重复执行。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    signal_name=signal_name,
                    connect_form="receiver",
                    keyword_names=sorted(kw_set),
                ),
                "pr_intrinsic_risk",
            ))
    for node in _nodes(file_item, side="head", kind="decorator"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        expression = str(details.get("expression") or node.get("source_segment") or "")
        if _decorator_name(expression) != "receiver":
            continue
        if expression in seen_receiver_segments:
            continue
        node_id = str(node.get("node_id") or "")
        classified = _signal_from_receiver_call(expression, truncated=bool(node.get("source_segment_truncated")))
        if classified["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if classified["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if classified["status"] != "closed":
            continue
        examined += 1
        if "dispatch_uid" in expression:
            continue
        signal_name = next(name for name in classified["signals"] if name in _SIGNAL_NAMES)
        findings.append(_finding(
            SIGNAL_LEAK_ID,
            f"@receiver({signal_name}) 缺少 dispatch_uid。此线索不表示接收器已重复执行。",
            _base_evidence(
                path, node,
                impact_type="pr_intrinsic_risk",
                signal_name=signal_name,
                connect_form="receiver",
            ),
            "pr_intrinsic_risk",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}

DJANGO_SIGNAL_COLLECTORS = {
    SIGNAL_LEAK_ID: _collect_signal_leak,
}
