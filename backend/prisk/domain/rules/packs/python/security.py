"""Python pack security & reliability rules (assert in production, HTTP timeout, TLS, subprocess/deser)."""

from __future__ import annotations

import ast
from typing import Any

from ....diff.path_classifier import classify_collaboration_path
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_PATH as _REASON_PATH,
    base_evidence as _batch_evidence,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _batch_changed,
    has_changed_lines as _changed,
    make_finding as _batch_finding,
    make_finding as _finding,
    nodes_by_side as _batch_nodes,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_statement as _parse_statement,
    record_path as _batch_path,
    record_path as _path,
)


ASSERT_PROD_ID = "code.assert_in_production"

HTTP_TIMEOUT_ID = "code.http_request_without_timeout"
TLS_VERIFY_DISABLED_ID = "code.tls_verification_disabled"
UNSAFE_SUBPROCESS_DESER_ID = "code.unsafe_subprocess_or_deserialization"

CODE_SECURITY_RULE_IDS: frozenset[str] = frozenset({
    HTTP_TIMEOUT_ID,
    TLS_VERIFY_DISABLED_ID,
    UNSAFE_SUBPROCESS_DESER_ID,
})

_HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete", "head", "options", "request"})
_SUBPROCESS_FUNCS = frozenset({"run", "Popen", "call", "check_call", "check_output"})
_OS_SHELL_FUNCS = frozenset({"system", "popen"})
_UNSAFE_DESER_MODULES = frozenset({"pickle", "cPickle", "_pickle", "marshal"})
_SAFE_YAML_LOADERS = frozenset({"SafeLoader", "CSafeLoader", "BaseLoader", "CBaseLoader"})
_UNSAFE_YAML_LOADERS = frozenset({"Loader", "CLoader", "UnsafeLoader", "CUnsafeLoader", "FullLoader", "CFullLoader"})


def _is_test_file(file_item: dict[str, Any], path: str) -> bool:
    return file_item.get("role") == "test" or classify_collaboration_path(path) == "test"


def _parse_call(segment: str, *, truncated: bool) -> ast.Call | None:
    if truncated:
        return None
    tree = _parse_expr(segment)
    return tree if isinstance(tree, ast.Call) else None


def _dotted_callee(callee: str) -> tuple[str | None, str | None]:
    cleaned = callee.strip()
    if not cleaned:
        return None, None
    parts = [part.strip() for part in cleaned.split(".") if part.strip()]
    if len(parts) == 1:
        return None, parts[0]
    return ".".join(parts[:-1]), parts[-1]


def _collect_http_without_timeout(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if HTTP_TIMEOUT_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 1, "gaps": []}

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        callee = str(details.get("callee") or "")
        prefix, func_name = _dotted_callee(callee)
        if func_name is None:
            continue

        client_kind: str | None = None
        if prefix == "requests" and func_name in _HTTP_METHODS:
            client_kind = "requests"
        elif prefix == "httpx" and func_name in _HTTP_METHODS:
            client_kind = "httpx"
        elif func_name == "urlopen" and (prefix is None or prefix in {"urllib.request", "request"}):
            client_kind = "urllib"
        if client_kind is None:
            continue

        node_id = str(node.get("node_id") or "")
        call = _parse_call(
            str(node.get("source_segment") or ""),
            truncated=bool(node.get("source_segment_truncated")),
        )
        if call is None:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        has_star_kw = any(kw.arg is None for kw in call.keywords)
        has_star_arg = any(isinstance(arg, ast.Starred) for arg in call.args)

        timeout_node: ast.AST | None = None
        timeout_explicit = False
        for kw in call.keywords:
            if kw.arg == "timeout":
                timeout_explicit = True
                timeout_node = kw.value
                break
        if not timeout_explicit and client_kind == "urllib" and not has_star_arg and len(call.args) >= 3:
            timeout_explicit = True
            timeout_node = call.args[2]

        if timeout_explicit:
            examined += 1
            if isinstance(timeout_node, ast.Constant) and timeout_node.value is None:
                findings.append(_finding(
                    HTTP_TIMEOUT_ID,
                    f"外部 HTTP 调用 {callee} 显式设置 timeout=None，下游抖动时可能永久阻塞工作进程。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="pr_intrinsic_risk",
                        callee=callee,
                        client_kind=client_kind,
                        timeout_state="explicit_none",
                    ),
                    "pr_intrinsic_risk",
                ))
            continue

        if has_star_kw or (client_kind == "urllib" and has_star_arg):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        examined += 1
        if client_kind == "httpx":
            # httpx defaults to 5.0s timeout when omitted; only explicit timeout=None is unbounded.
            continue
        findings.append(_finding(
            HTTP_TIMEOUT_ID,
            f"外部 HTTP 调用 {callee} 未指定 timeout 参数，上游无响应时可能耗尽后端 Worker 线程/连接池。",
            _base_evidence(
                path,
                node,
                impact_type="pr_intrinsic_risk",
                callee=callee,
                client_kind=client_kind,
                timeout_state="missing",
            ),
            "pr_intrinsic_risk",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_tls_verification_disabled(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if TLS_VERIFY_DISABLED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 1, "gaps": []}

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        callee = str(details.get("callee") or "")
        prefix, func_name = _dotted_callee(callee)
        node_id = str(node.get("node_id") or "")

        if func_name == "_create_unverified_context" and (prefix is None or prefix == "ssl"):
            examined += 1
            findings.append(_finding(
                TLS_VERIFY_DISABLED_ID,
                f"调用 {callee} 创建未校验 TLS 证书的 SSL 上下文，存在中间人攻击（MITM）风险。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    callee=callee,
                    tls_form="unverified_context",
                ),
                "external_impact",
            ))
            continue

        is_http_client = (
            (prefix == "requests" and func_name in _HTTP_METHODS)
            or (prefix == "httpx" and (func_name in _HTTP_METHODS or func_name in {"Client", "AsyncClient"}))
        )
        if not is_http_client:
            continue

        call = _parse_call(
            str(node.get("source_segment") or ""),
            truncated=bool(node.get("source_segment_truncated")),
        )
        if call is None:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        verify_kw = next((kw for kw in call.keywords if kw.arg == "verify"), None)
        if verify_kw is None:
            examined += 1
            continue
        if isinstance(verify_kw.value, ast.Constant) and isinstance(verify_kw.value.value, bool):
            examined += 1
            if verify_kw.value.value is False:
                findings.append(_finding(
                    TLS_VERIFY_DISABLED_ID,
                    f"HTTP 调用 {callee} 显式设置 verify=False，禁用了 TLS 证书校验。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        callee=callee,
                        tls_form="verify_false",
                    ),
                    "external_impact",
                ))
        elif isinstance(verify_kw.value, ast.Constant) and isinstance(verify_kw.value.value, str):
            examined += 1
        else:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})

    for node in _nodes(file_item, side="head", kind="literal_binding"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if details.get("binding_form") != "attribute_assignment":
            continue
        binding_name = str(details.get("binding_name") or "")
        if binding_name not in {"check_hostname", "verify_mode"}:
            continue
        node_id = str(node.get("node_id") or "")
        if bool(node.get("source_segment_truncated")):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        stmt = _parse_statement(str(node.get("source_segment") or ""))
        value = None
        if isinstance(stmt, ast.Assign):
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign):
            value = stmt.value
        if value is None:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        if binding_name == "check_hostname":
            if isinstance(value, ast.Constant) and isinstance(value.value, bool):
                examined += 1
                if value.value is False:
                    findings.append(_finding(
                        TLS_VERIFY_DISABLED_ID,
                        "显式设置 check_hostname = False，关闭了 TLS 主机名校验。",
                        _base_evidence(
                            path,
                            node,
                            impact_type="external_impact",
                            attribute_name="check_hostname",
                            tls_form="check_hostname_false",
                        ),
                        "external_impact",
                    ))
            else:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
        else:
            val_name = _expr_last_segment(value)
            if val_name == "CERT_NONE":
                examined += 1
                findings.append(_finding(
                    TLS_VERIFY_DISABLED_ID,
                    "显式设置 verify_mode = CERT_NONE，关闭了 TLS 对端证书校验。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        attribute_name="verify_mode",
                        tls_form="cert_none",
                    ),
                    "external_impact",
                ))
            elif val_name in {"CERT_REQUIRED", "CERT_OPTIONAL"}:
                examined += 1
            else:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_unsafe_subprocess_or_deserialization(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if UNSAFE_SUBPROCESS_DESER_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 1, "gaps": []}

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        callee = str(details.get("callee") or "")
        prefix, func_name = _dotted_callee(callee)
        if func_name is None:
            continue
        node_id = str(node.get("node_id") or "")

        # 1. subprocess.*(..., shell=True)
        if prefix == "subprocess" and func_name in _SUBPROCESS_FUNCS:
            call = _parse_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            if call is None:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            shell_kw = next((kw for kw in call.keywords if kw.arg == "shell"), None)
            if shell_kw is not None:
                if isinstance(shell_kw.value, ast.Constant) and isinstance(shell_kw.value.value, bool):
                    examined += 1
                    if shell_kw.value.value is True:
                        findings.append(_finding(
                            UNSAFE_SUBPROCESS_DESER_ID,
                            f"调用 {callee} 时启用 shell=True，若命令含外部输入将引发命令注入（CWE-78）。",
                            _base_evidence(
                                path,
                                node,
                                impact_type="external_impact",
                                callee=callee,
                                hazard_kind="subprocess_shell_true",
                            ),
                            "external_impact",
                        ))
                else:
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            elif any(kw.arg is None for kw in call.keywords):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            else:
                examined += 1
            continue

        # 2. os.system / os.popen
        if prefix == "os" and func_name in _OS_SHELL_FUNCS:
            examined += 1
            findings.append(_finding(
                UNSAFE_SUBPROCESS_DESER_ID,
                f"调用 {callee} 通过系统 Shell 执行命令，建议改用 subprocess.run([...], shell=False) 避免命令注入。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    callee=callee,
                    hazard_kind="os_shell_call",
                ),
                "external_impact",
            ))
            continue

        # 3. pickle / cPickle / _pickle / marshal load(s) & shelve.open
        if (prefix in _UNSAFE_DESER_MODULES and func_name in {"load", "loads"}) or (
            prefix == "shelve" and func_name == "open"
        ):
            examined += 1
            findings.append(_finding(
                UNSAFE_SUBPROCESS_DESER_ID,
                f"调用 {callee} 执行不安全二进制反序列化，反序列化不可信数据可导致任意代码执行（CWE-502）。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    callee=callee,
                    hazard_kind="unsafe_deserialization",
                ),
                "external_impact",
            ))
            continue

        # 4. yaml.load / yaml.load_all without safe Loader
        if prefix == "yaml" and func_name in {"safe_load", "safe_load_all"}:
            examined += 1
            continue
        if prefix == "yaml" and func_name in {"load", "load_all"}:
            call = _parse_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            if call is None:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            has_star_kw = any(kw.arg is None for kw in call.keywords)
            has_star_arg = any(isinstance(arg, ast.Starred) for arg in call.args)
            loader_node: ast.AST | None = None
            for kw in call.keywords:
                if kw.arg == "Loader":
                    loader_node = kw.value
                    break
            if loader_node is None and not has_star_arg and len(call.args) >= 2:
                loader_node = call.args[1]

            if loader_node is None:
                if has_star_kw or has_star_arg:
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                    continue
                examined += 1
                findings.append(_finding(
                    UNSAFE_SUBPROCESS_DESER_ID,
                    f"调用 {callee} 未指定安全 Loader，建议使用 yaml.safe_load 或显式传入 SafeLoader。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        callee=callee,
                        hazard_kind="unsafe_yaml_load",
                    ),
                    "external_impact",
                ))
                continue

            loader_name = _expr_last_segment(loader_node)
            if loader_name in _SAFE_YAML_LOADERS:
                examined += 1
            elif loader_name in _UNSAFE_YAML_LOADERS:
                examined += 1
                findings.append(_finding(
                    UNSAFE_SUBPROCESS_DESER_ID,
                    f"调用 {callee} 使用非安全加载器 {loader_name}，建议改用 SafeLoader / yaml.safe_load。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        callee=callee,
                        hazard_kind="unsafe_yaml_loader",
                        loader_name=loader_name,
                    ),
                    "external_impact",
                ))
            else:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})

    return findings, gaps, {"examined": examined, "gaps": gaps}


CODE_SECURITY_COLLECTORS = {
    HTTP_TIMEOUT_ID: _collect_http_without_timeout,
    TLS_VERIFY_DISABLED_ID: _collect_tls_verification_disabled,
    UNSAFE_SUBPROCESS_DESER_ID: _collect_unsafe_subprocess_or_deserialization,
}


def _collect_assert_in_production(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if ASSERT_PROD_ID not in enabled:
        return [], [], {"examined": 0, "gaps": []}

    path = _batch_path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    assert_nodes = _batch_nodes(file_item, side="head", kind="assert_statement")
    if not assert_nodes:
        return [], [], {"examined": 0, "gaps": []}

    path_class = classify_collaboration_path(path)

    for node in assert_nodes:
        if not _batch_changed(node):
            examined += 1
            continue

        if path_class == "unknown":
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_PATH})
            continue

        if path_class != "production":
            # Test or non_production paths (migrations, settings, docs) do not trigger
            examined += 1
            continue

        examined += 1
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        test_expr = details.get("test_expression")
        msg_expr = details.get("msg_expression")
        findings.append(_batch_finding(
            ASSERT_PROD_ID,
            f"生产代码路径 {path} 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。",
            _batch_evidence(
                path, node,
                impact_type="pr_intrinsic_risk",
                path_class="production",
                test_expression=test_expr,
                msg_expression=msg_expr,
            ),
            "pr_intrinsic_risk",
        ))

    return findings, gaps, {"examined": examined, "gaps": gaps}

PYTHON_SECURITY_RULE_IDS: frozenset[str] = CODE_SECURITY_RULE_IDS | frozenset({ASSERT_PROD_ID})

PYTHON_SECURITY_COLLECTORS = {
    ASSERT_PROD_ID: _collect_assert_in_production,
    **CODE_SECURITY_COLLECTORS,
}
