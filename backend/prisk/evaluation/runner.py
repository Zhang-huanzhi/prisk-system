"""Service orchestration for v1.4 formal evaluation isolation, sampling, repo materialization, and aggregation."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import random
import shutil
import subprocess
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from ..domain.scoring import PRESET_BALANCED, PRESETS
from ..domain.rules import RULE_CATALOG
from .metrics import (
    DEFAULT_TARGET_REPO,
    EMPIRICAL_REPORT_SCHEMA_VERSION,
    VALID_TRACKS,
    build_calibration_report,
    build_distribution_audit_report,
    build_exclusion_payload,
    build_v2_validation_report,
    build_v22_validation_report,
    compare_preset_runs,
    evaluate_annotations,
    extract_hit_slices,
    infer_cohort_label,
    load_config_payload,
    load_dataset_records,
    load_exclusion_numbers_from_sources,
    render_calibration_report_markdown,
    render_distribution_audit_markdown,
    render_empirical_report_markdown,
    render_hit_slices_markdown,
    render_v2_validation_markdown,
    render_v22_validation_markdown,
    summarize_rule_outcomes,
    verify_dataset_isolation,
)
from ..paths import project_root
from ..services.analysis_cache import AnalysisSnapshotCache, get_analysis_cache
from ..services.analysis_service import BRANCH_REPORT_SCHEMA_VERSION, analyze_branches

GhRunner = Callable[[list[str]], Any]

DEFAULT_SAMPLE_WINDOWS: tuple[tuple[str, str], ...] = (
    ("2020-01-01", "2022-06-30"),
    ("2022-07-01", "2024-06-30"),
    ("2024-07-01", "2026-10-31"),
)

DEFAULT_TARGETED_TERMS: tuple[str, ...] = (
    "csrf_exempt",
    "permission",
    "migrations",
    "raw sql",
)

BOT_LOGINS = frozenset({
    "dependabot",
    "dependabot[bot]",
    "renovate",
    "renovate[bot]",
    "pre-commit-ci",
    "pre-commit-ci[bot]",
    "github-actions",
    "github-actions[bot]",
})


def default_survey_path() -> Path:
    """Return the frozen v1.0.0 NetBox survey JSONL path."""
    return project_root() / "docs" / "versions" / "v1.0.0" / "02-PR采样&定风险场景" / "artifacts" / "netbox-survey.jsonl"


def default_pilot_manifest_path() -> Path:
    """Return the frozen v1.1.0 pilot evaluation manifest path."""
    return project_root() / "docs" / "evaluation" / "pilot-v1.1" / "manifest.json"


def default_exclusion_list_path() -> Path:
    """Return the v1.4 permanent exclusion list JSON path."""
    return project_root() / "docs" / "evaluation" / "formal-v1.4" / "exclusion-list.json"


def _default_gh_executable() -> str:
    found = shutil.which("gh")
    if found:
        return found
    win_candidate = Path(r"C:\Program Files\GitHub CLI\gh.exe")
    if win_candidate.exists():
        return str(win_candidate)
    raise RuntimeError("未找到 gh CLI，请先安装并完成 GitHub CLI 认证。")


def default_gh_runner(args: list[str]) -> Any:
    """Invoke `gh` CLI and parse JSON stdout safely."""
    gh_exe = _default_gh_executable()
    completed = subprocess.run(
        [gh_exe, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or f"exit={completed.returncode}"
        raise RuntimeError(f"gh 命令执行失败 ({' '.join(args)}): {detail}")
    raw = completed.stdout.strip()
    if not raw:
        return {}
    return json.loads(raw)


def _make_fast_gh_runner() -> GhRunner:
    """Build a direct HTTPS GitHub API runner using the local `gh auth token` (avoids per-request subprocess overhead)."""
    try:
        gh_exe = _default_gh_executable()
        tok = subprocess.run([gh_exe, "auth", "token"], capture_output=True, text=True, encoding="utf-8", check=False)
        token = tok.stdout.strip() if tok.returncode == 0 else ""
    except RuntimeError:
        token = ""
    if not token:
        return default_gh_runner

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "prisk-eval/1.4",
    }

    def _fast_runner(args: list[str]) -> Any:
        if len(args) >= 2 and args[0] == "api":
            endpoint = args[1].lstrip("/")
            url = endpoint if endpoint.startswith("https://") else f"https://api.github.com/{endpoint}"
            req = Request(url, headers=headers, method="GET")
            try:
                with urlopen(req, timeout=30) as resp:
                    raw = resp.read().decode("utf-8", errors="replace").strip()
                    return json.loads(raw) if raw else {}
            except HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace").strip()
                raise RuntimeError(f"GitHub API HTTP {exc.code} ({endpoint}): {body[:200]}") from exc
            except URLError as exc:
                raise RuntimeError(f"GitHub API 网络错误 ({endpoint}): {exc.reason}") from exc
        return default_gh_runner(args)

    return _fast_runner


def load_exclusion_numbers(
    *,
    survey_path: Path | None = None,
    pilot_manifest_path: Path | None = None,
    exclusion_json_path: Path | None = None,
    strict_sync: bool = True,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Load permanent exclusion PR numbers across v1.0 survey, v1.1 pilot manifest, and v1.4 exclusion JSON."""
    survey = survey_path or default_survey_path()
    pilot = pilot_manifest_path or default_pilot_manifest_path()
    exclusion_json = exclusion_json_path if exclusion_json_path is not None else default_exclusion_list_path()
    active_json = exclusion_json if strict_sync and exclusion_json.exists() else (
        exclusion_json if exclusion_json_path is not None else None
    )
    return load_exclusion_numbers_from_sources(
        survey_path=survey,
        pilot_manifest_path=pilot,
        exclusion_json_path=active_json,
        default_repo=default_repo,
    )


def sync_exclusion_list(
    *,
    survey_path: Path | None = None,
    pilot_manifest_path: Path | None = None,
    output_path: Path | None = None,
    check_only: bool = False,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Generate or verify docs/evaluation/formal-v1.4/exclusion-list.json against frozen historical sets."""
    survey = survey_path or default_survey_path()
    pilot = pilot_manifest_path or default_pilot_manifest_path()
    target = output_path or default_exclusion_list_path()
    payload = build_exclusion_payload(
        survey_path=survey,
        pilot_manifest_path=pilot,
        default_repo=default_repo,
    )
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if check_only:
        if not target.exists():
            raise ValueError(f"永久排除清单尚不存在: {target}")
        existing = json.loads(target.read_text(encoding="utf-8"))
        if existing != payload:
            raise ValueError(f"永久排除清单与 v1.0/v1.1 源清单不一致，请运行 sync-exclusion 更新: {target}")
        return payload

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding="utf-8")
    return payload


def check_isolation_files(
    dataset_paths: list[Path],
    *,
    exclusion_json_path: Path | None = None,
    survey_path: Path | None = None,
    pilot_manifest_path: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
    require_sha: bool = True,
    require_track: bool = False,
) -> dict[str, Any]:
    """Validate one or more candidate dataset files against historical exclusions and against one another."""
    exclusion = load_exclusion_numbers(
        survey_path=survey_path,
        pilot_manifest_path=pilot_manifest_path,
        exclusion_json_path=exclusion_json_path,
        default_repo=default_repo,
    )
    excluded_by_repo = {
        repo: set(numbers)
        for repo, numbers in exclusion["excluded_by_repo"].items()
    }

    per_file: list[dict[str, Any]] = []
    combined_records: list[dict[str, Any]] = []
    for path in dataset_paths:
        records = load_dataset_records(path, default_repo=default_repo)
        combined_records.extend(records)
        result = verify_dataset_isolation(
            records,
            exclusion_by_repo=excluded_by_repo,
            default_repo=default_repo,
            require_sha=require_sha,
            require_track=require_track,
        )
        per_file.append({"path": str(path), **result})

    combined = verify_dataset_isolation(
        combined_records,
        exclusion_by_repo=excluded_by_repo,
        default_repo=default_repo,
        require_sha=require_sha,
        require_track=require_track,
    )
    return {
        "ok": all(item["ok"] for item in per_file) and combined["ok"],
        "excluded_count": exclusion["count"],
        "files": per_file,
        "combined": combined,
    }


def _is_bot_or_release_pr(pr: dict[str, Any]) -> str | None:
    title = str(pr.get("title") or "").strip()
    if title.lower().startswith("release "):
        return "release_pr"
    user = pr.get("user") or {}
    login = str(user.get("login") or "").strip().lower()
    user_type = str(user.get("type") or "").strip()
    if user_type == "Bot" or login in BOT_LOGINS or login.endswith("[bot]"):
        return "bot_author"
    return None


def _size_band(files_changed: int) -> str:
    if files_changed <= 5:
        return "small"
    if files_changed <= 20:
        return "medium"
    return "large"


def _stratified_select(
    candidates: list[dict[str, Any]],
    *,
    target_count: int,
    seed: int,
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    buckets: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in candidates:
        buckets[(str(item.get("sample_window") or ""), str(item.get("size_band") or ""))].append(item)

    ordered_keys = sorted(buckets)
    for key in ordered_keys:
        buckets[key].sort(key=lambda row: int(row["pr_number"]))
        rng.shuffle(buckets[key])

    selected: list[dict[str, Any]] = []
    while len(selected) < target_count:
        progressed = False
        for key in ordered_keys:
            if len(selected) >= target_count:
                break
            bucket = buckets[key]
            if bucket:
                selected.append(bucket.pop(0))
                progressed = True
        if not progressed:
            break
    selected.sort(key=lambda row: int(row["pr_number"]))
    return selected


def sample_github_prs(
    *,
    repo: str = DEFAULT_TARGET_REPO,
    track: str = "track_a_random",
    cohort: str | None = None,
    target_count: int = 36,
    seed: int = 20261113,
    windows: list[tuple[str, str]] | None = None,
    query_terms: list[str] | None = None,
    per_query_limit: int = 30,
    max_changed_files: int | None = 80,
    extra_exclude_paths: list[Path] | None = None,
    output_path: Path | None = None,
    manifest_path: Path | None = None,
    gh_runner: GhRunner | None = None,
    survey_path: Path | None = None,
    pilot_manifest_path: Path | None = None,
    exclusion_json_path: Path | None = None,
) -> dict[str, Any]:
    """Sample merged Python-touching PRs from GitHub while strictly enforcing historical isolation."""
    if track not in VALID_TRACKS:
        raise ValueError(f"不支持的 track: {track}；可选值为 {sorted(VALID_TRACKS)}")
    if target_count < 1:
        raise ValueError("target_count 必须大于 0")

    runner = gh_runner if gh_runner is not None else _make_fast_gh_runner()
    exclusion = load_exclusion_numbers(
        survey_path=survey_path,
        pilot_manifest_path=pilot_manifest_path,
        exclusion_json_path=exclusion_json_path,
        default_repo=DEFAULT_TARGET_REPO,
    )
    excluded_numbers: set[int] = set(exclusion["excluded_by_repo"].get(repo, []))
    for extra_path in extra_exclude_paths or []:
        for row in load_dataset_records(extra_path, default_repo=repo):
            if (row.get("repo") or repo) == repo:
                num = row.get("pr_number") if isinstance(row.get("pr_number"), int) else row.get("number")
                if isinstance(num, int):
                    excluded_numbers.add(num)

    active_windows = windows or list(DEFAULT_SAMPLE_WINDOWS)
    if track == "track_b_targeted":
        terms = list(query_terms or DEFAULT_TARGETED_TERMS)
    else:
        terms = [""]

    seen_candidates: set[int] = set()
    candidates: list[dict[str, Any]] = []
    skip_counts: defaultdict[str, int] = defaultdict(int)

    for start_date, end_date in active_windows:
        window_label = f"{start_date}..{end_date}"
        for term in terms:
            query = f"repo:{repo} is:pr is:merged merged:{window_label}"
            if term:
                query = f"{query} {term}"
            encoded_query = quote(query, safe="")
            search_resp = runner([
                "api",
                f"search/issues?q={encoded_query}&sort=created&order=asc&per_page={per_query_limit}",
            ])
            items = search_resp.get("items", []) if isinstance(search_resp, dict) else []
            for issue in items:
                pr_number = issue.get("number")
                if not isinstance(pr_number, int) or pr_number <= 0:
                    continue
                if pr_number in excluded_numbers:
                    skip_counts["excluded_historical"] += 1
                    continue
                if pr_number in seen_candidates:
                    skip_counts["duplicate_candidate"] += 1
                    continue
                seen_candidates.add(pr_number)

                issue_skip = _is_bot_or_release_pr(issue)
                if issue_skip:
                    skip_counts[issue_skip] += 1
                    continue

                pr_detail = runner(["api", f"repos/{repo}/pulls/{pr_number}"])
                if not isinstance(pr_detail, dict):
                    skip_counts["invalid_pr_payload"] += 1
                    continue
                skip_reason = _is_bot_or_release_pr(pr_detail)
                if skip_reason:
                    skip_counts[skip_reason] += 1
                    continue

                base_sha = (pr_detail.get("base") or {}).get("sha")
                head_sha = (pr_detail.get("head") or {}).get("sha")
                merge_sha = pr_detail.get("merge_commit_sha")
                if not (base_sha and head_sha):
                    skip_counts["missing_sha"] += 1
                    continue
                if not merge_sha:
                    skip_counts["missing_merge_sha"] += 1
                    continue

                raw_changed_files = pr_detail.get("changed_files")
                if max_changed_files is not None and isinstance(raw_changed_files, int) and raw_changed_files > max_changed_files:
                    skip_counts["too_many_files"] += 1
                    continue

                files_resp = runner(["api", f"repos/{repo}/pulls/{pr_number}/files?per_page=100"])
                file_items = files_resp if isinstance(files_resp, list) else []
                py_files = [
                    f.get("filename")
                    for f in file_items
                    if isinstance(f, dict) and str(f.get("filename") or "").endswith(".py")
                ]
                if not py_files:
                    skip_counts["no_python_changes"] += 1
                    continue

                changed_files = int(raw_changed_files or len(file_items))
                if max_changed_files is not None and changed_files > max_changed_files:
                    skip_counts["too_many_files"] += 1
                    continue

                resolved_cohort = cohort or infer_cohort_label(repo, track)
                candidates.append({
                    "repo": repo,
                    "pr_number": pr_number,
                    "track": track,
                    "cohort": resolved_cohort,
                    "title": pr_detail.get("title") or "",
                    "url": pr_detail.get("html_url") or f"https://github.com/{repo}/pull/{pr_number}",
                    "author": (pr_detail.get("user") or {}).get("login") or "",
                    "merged_at": pr_detail.get("merged_at"),
                    "sample_window": window_label,
                    "matched_term": term or None,
                    "base_sha": base_sha,
                    "head_sha": head_sha,
                    "merge_commit_sha": merge_sha,
                    "changed_files": changed_files,
                    "additions": int(pr_detail.get("additions") or 0),
                    "deletions": int(pr_detail.get("deletions") or 0),
                    "size_band": _size_band(changed_files),
                    "python_files": sorted(str(path) for path in py_files),
                })

    selected = _stratified_select(candidates, target_count=target_count, seed=seed)
    isolation = verify_dataset_isolation(
        selected,
        exclusion_by_repo=exclusion["excluded_by_repo"],
        default_repo=repo,
        require_sha=True,
        require_track=True,
        raise_on_error=True,
    )

    by_window: defaultdict[str, int] = defaultdict(int)
    by_size_band: defaultdict[str, int] = defaultdict(int)
    for row in selected:
        by_window[str(row["sample_window"])] += 1
        by_size_band[str(row["size_band"])] += 1

    manifest = {
        "schema_version": "prisk.eval.sample.v1",
        "repo": repo,
        "track": track,
        "seed": seed,
        "target_count": target_count,
        "selected_count": len(selected),
        "candidate_count": len(candidates),
        "windows": [f"{start}..{end}" for start, end in active_windows],
        "query_terms": terms if any(terms) else [],
        "skipped_counts": dict(sorted(skip_counts.items())),
        "by_window": dict(sorted(by_window.items())),
        "by_size_band": dict(sorted(by_size_band.items())),
        "isolation": isolation,
        "output_path": str(output_path) if output_path else None,
        "records": selected,
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        lines = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in selected)
        output_path.write_text(lines, encoding="utf-8")
    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_to_write = {k: v for k, v in manifest.items() if k != "records"}
        manifest_path.write_text(
            json.dumps(manifest_to_write, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return manifest


def _run_git(repo_dir: Path, args: list[str]) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or f"exit={completed.returncode}"
        raise RuntimeError(f"git {' '.join(args)} 失败: {detail}")
    return completed.stdout


def _fetch_repo_file_bytes(
    runner: GhRunner,
    repo: str,
    file_path: str,
    ref: str,
) -> bytes:
    encoded_path = quote(file_path, safe="/")
    payload = runner(["api", f"repos/{repo}/contents/{encoded_path}?ref={quote(ref, safe='')}"])
    if isinstance(payload, dict) and payload.get("encoding") == "base64" and "content" in payload:
        return base64.b64decode(str(payload["content"]).encode("ascii"))
    if isinstance(payload, dict) and payload.get("sha"):
        blob = runner(["api", f"repos/{repo}/git/blobs/{payload['sha']}"])
        if isinstance(blob, dict) and blob.get("encoding") == "base64" and "content" in blob:
            return base64.b64decode(str(blob["content"]).encode("ascii"))
    raise RuntimeError(f"无法读取仓库文件 base64 内容: {repo}:{file_path}@{ref}")


def _is_python_file(path: str) -> bool:
    lower = path.lower()
    return lower.endswith(".py") or lower.endswith(".pyi")


def materialize_two_commit_repo(
    *,
    repo: str,
    pr_number: int,
    workspace_dir: Path,
    base_ref: str | None = None,
    head_ref: str | None = None,
    changed_files: list[dict[str, Any]] | None = None,
    file_fetcher: Callable[[str, str], bytes] | None = None,
    gh_runner: GhRunner | None = None,
    python_only_content: bool = False,
) -> dict[str, Any]:
    """Create a disposable two-commit local git repo representing base^1 -> merge/head for a PR."""
    runner = gh_runner if gh_runner is not None else _make_fast_gh_runner()
    if changed_files is None or base_ref is None or head_ref is None:
        pr_detail = runner(["api", f"repos/{repo}/pulls/{pr_number}"])
        merge_sha = pr_detail.get("merge_commit_sha")
        if not merge_sha:
            raise ValueError(f"PR #{pr_number} 缺少 merge_commit_sha，无法物化双提交仓库")
        commit_detail = runner(["api", f"repos/{repo}/commits/{merge_sha}"])
        parents = commit_detail.get("parents") or []
        if not parents or not parents[0].get("sha"):
            raise ValueError(f"PR #{pr_number} merge_commit 缺少第一父提交")
        base_ref = base_ref or str(parents[0]["sha"])
        head_ref = head_ref or str(merge_sha)
        changed_files = changed_files or runner(["api", f"repos/{repo}/pulls/{pr_number}/files?per_page=100"])

    if file_fetcher is None:
        def _default_fetcher(path: str, ref: str) -> bytes:
            return _fetch_repo_file_bytes(runner, repo, path, ref)
        fetch_bytes = _default_fetcher
    else:
        fetch_bytes = file_fetcher

    repo_dir = workspace_dir / f"pr_{pr_number}"
    if repo_dir.exists():
        shutil.rmtree(repo_dir)
    repo_dir.mkdir(parents=True, exist_ok=True)

    _run_git(repo_dir, ["init"])
    _run_git(repo_dir, ["config", "user.name", "Prisk Eval"])
    _run_git(repo_dir, ["config", "user.email", "eval@prisk.local"])

    skipped_files: list[dict[str, str]] = []
    fetch_requests: list[tuple[str, str, str]] = []
    fetched_map: dict[tuple[str, str], bytes] = {}
    for item in changed_files:
        status = str(item.get("status") or "modified")
        filename = str(item.get("filename"))
        base_path = str(item.get("previous_filename") or filename)
        if status != "added":
            if python_only_content and not _is_python_file(base_path):
                fetched_map[("base", base_path)] = b"prisk-non-python-base\n"
            else:
                fetch_requests.append(("base", base_path, str(base_ref)))
        if status != "removed":
            if python_only_content and not _is_python_file(filename):
                fetched_map[("head", filename)] = b"prisk-non-python-head\n"
            else:
                fetch_requests.append(("head", filename, str(head_ref)))

    def _fetch_one(req: tuple[str, str, str]) -> tuple[str, str, bytes | None, str | None]:
        side, fpath, ref = req
        try:
            return side, fpath, fetch_bytes(fpath, ref), None
        except RuntimeError as exc:
            if _is_python_file(fpath):
                raise
            return side, fpath, None, str(exc)

    if len(fetch_requests) > 1 and file_fetcher is None:
        with ThreadPoolExecutor(max_workers=min(8, len(fetch_requests))) as pool:
            fetch_results = list(pool.map(_fetch_one, fetch_requests))
    else:
        fetch_results = [_fetch_one(req) for req in fetch_requests]

    for side, fpath, data, err in fetch_results:
        if err is not None or data is None:
            skipped_files.append({"side": side, "path": fpath, "reason": err or "missing"})
        else:
            fetched_map[(side, fpath)] = data

    base_written = 0
    for item in changed_files:
        status = str(item.get("status") or "modified")
        if status == "added":
            continue
        base_path = str(item.get("previous_filename") or item.get("filename"))
        content = fetched_map.get(("base", base_path))
        if content is None:
            continue
        target = repo_dir / base_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        base_written += 1

    if base_written == 0:
        (repo_dir / ".prisk-base").write_text("empty base\n", encoding="utf-8")
    _run_git(repo_dir, ["add", "-A"])
    _run_git(repo_dir, ["commit", "-m", f"base for PR #{pr_number}"])
    local_base_sha = _run_git(repo_dir, ["rev-parse", "HEAD"]).strip()

    for item in changed_files:
        status = str(item.get("status") or "modified")
        filename = str(item.get("filename"))
        previous = item.get("previous_filename")
        if status == "renamed" and previous:
            old_target = repo_dir / str(previous)
            if old_target.exists():
                old_target.unlink()
        if status == "removed":
            old_target = repo_dir / filename
            if old_target.exists():
                old_target.unlink()
            continue
        content = fetched_map.get(("head", filename))
        if content is None:
            continue
        new_target = repo_dir / filename
        new_target.parent.mkdir(parents=True, exist_ok=True)
        new_target.write_bytes(content)

    _run_git(repo_dir, ["add", "-A"])
    _run_git(repo_dir, ["commit", "--allow-empty", "-m", f"head for PR #{pr_number}"])
    local_head_sha = _run_git(repo_dir, ["rev-parse", "HEAD"]).strip()

    numstat = _run_git(repo_dir, ["diff", "--numstat", "-M", local_base_sha, local_head_sha]).splitlines()
    diff_files = [line for line in numstat if line.strip()]
    return {
        "repo": repo,
        "pr_number": pr_number,
        "repo_dir": str(repo_dir),
        "remote_base_sha": base_ref,
        "remote_head_sha": head_ref,
        "base_sha": local_base_sha,
        "head_sha": local_head_sha,
        "expected_files": len(changed_files),
        "materialized_diff_files": len(diff_files),
        "skipped_files": skipped_files,
    }


def _compact_branch_report(
    report: dict[str, Any],
    *,
    sample_row: dict[str, Any],
    materialized: dict[str, Any],
) -> dict[str, Any]:
    """Strip giant raw diff hunks while preserving findings, evidence slices, rule_outcomes, and config_snapshot."""
    compact_files = [
        {
            "path": item.get("path"),
            "status": item.get("status"),
            "role": item.get("role"),
            "is_python": item.get("is_python"),
            "additions": item.get("additions"),
            "deletions": item.get("deletions"),
            "parse_status": item.get("parse_status"),
            "parse_errors": item.get("parse_errors"),
        }
        for item in report.get("files", [])
        if isinstance(item, dict)
    ]
    repo = str(sample_row.get("repo") or DEFAULT_TARGET_REPO)
    pr_number = int(sample_row["pr_number"])
    track = sample_row.get("track")
    cohort = sample_row.get("cohort") or infer_cohort_label(repo, track if isinstance(track, str) else None)
    return {
        "schema_version": report.get("schema_version", BRANCH_REPORT_SCHEMA_VERSION),
        "status": report.get("status", "ok"),
        "repo": repo,
        "pr_number": pr_number,
        "track": track,
        "cohort": cohort,
        "title": sample_row.get("title") or "",
        "url": sample_row.get("url") or f"https://github.com/{repo}/pull/{pr_number}",
        "merged_at": sample_row.get("merged_at"),
        "size_band": sample_row.get("size_band"),
        "remote_base_sha": materialized.get("remote_base_sha"),
        "remote_head_sha": materialized.get("remote_head_sha"),
        "expected_files": materialized.get("expected_files"),
        "materialized_diff_files": materialized.get("materialized_diff_files"),
        "skipped_files": materialized.get("skipped_files", []),
        "config_snapshot": report.get("config_snapshot"),
        "score": report.get("score"),
        "risk_level": report.get("risk_level"),
        "score_basis": report.get("score_basis"),
        "summary": report.get("summary"),
        "files": compact_files,
        "findings": report.get("findings", []),
        "rule_outcomes": report.get("rule_outcomes", []),
        "rule_outcome_availability": report.get("rule_outcome_availability", "recorded"),
    }


def _normalize_local_repo_map(local_repos: dict[str, Path] | None) -> dict[str, Path]:
    if not local_repos:
        return {}
    return {
        str(repo).strip().lower(): Path(path).expanduser().resolve()
        for repo, path in local_repos.items()
        if str(repo).strip()
    }


def _resolve_local_pr_commits(local_repo: Path, sample_row: dict[str, Any]) -> tuple[str, str]:
    """Resolve (base_sha, head_sha) for a PR inside a local Git clone (supports --bare repos)."""
    merge_sha = sample_row.get("merge_commit_sha")
    pr_number = sample_row.get("pr_number")
    if isinstance(merge_sha, str) and merge_sha.strip():
        target_sha = merge_sha.strip()
        try:
            head_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{target_sha}^{{commit}}"]).strip()
            base_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{head_sha}^1^{{commit}}"]).strip()
            return base_sha, head_sha
        except RuntimeError:
            # Attempt a targeted on-demand fetch if this merge commit is outside default refs;
            # fall back to raw base_sha/head_sha when upstream history was rewritten or offline.
            try:
                _run_git(local_repo, ["fetch", "--no-tags", "origin", target_sha])
                head_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{target_sha}^{{commit}}"]).strip()
                base_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{head_sha}^1^{{commit}}"]).strip()
                return base_sha, head_sha
            except RuntimeError:
                pass

    raw_base = str(sample_row.get("base_sha") or "").strip()
    raw_head = str(sample_row.get("head_sha") or "").strip()
    if raw_base and raw_head:
        try:
            base_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{raw_base}^{{commit}}"]).strip()
            head_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{raw_head}^{{commit}}"]).strip()
            return base_sha, head_sha
        except RuntimeError as exc:
            if pr_number:
                _run_git(local_repo, ["fetch", "--no-tags", "origin", f"pull/{pr_number}/head"])
                base_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{raw_base}^{{commit}}"]).strip()
                head_sha = _run_git(local_repo, ["rev-parse", "--verify", f"{raw_head}^{{commit}}"]).strip()
                return base_sha, head_sha
            raise exc

    raise ValueError(f"PR #{pr_number} 缺少可用的 merge_commit_sha 或 base_sha/head_sha")


def run_branch_report_batch(
    dataset_paths: list[Path],
    *,
    output_path: Path,
    preset: str | None = PRESET_BALANCED,
    config_path: Path | None = None,
    resume: bool = True,
    gh_runner: GhRunner | None = None,
    file_fetcher: Callable[[str, str], bytes] | None = None,
    local_repos: dict[str, Path] | None = None,
    project_config_path: Path | None = None,
    disable_cross_file_resolution: bool = False,
    exclusion_json_path: Path | None = None,
    survey_path: Path | None = None,
    pilot_manifest_path: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Run analyze_branches across isolated PR datasets via local bare clones or two-commit materialization."""
    if not dataset_paths:
        raise ValueError("至少需要提供一个正式样本数据集路径")
    started = time.perf_counter()

    isolation = check_isolation_files(
        dataset_paths,
        exclusion_json_path=exclusion_json_path,
        survey_path=survey_path,
        pilot_manifest_path=pilot_manifest_path,
        default_repo=default_repo,
        require_sha=True,
        require_track=True,
    )
    if not isolation["ok"]:
        raise ValueError(
            "批跑前物理隔离校验未通过，已中止执行: "
            f"overlaps={len(isolation['combined']['overlap_prs'])}, "
            f"duplicates={len(isolation['combined']['duplicate_prs'])}, "
            f"invalid={len(isolation['combined']['invalid_records'])}"
        )

    config_payload = load_config_payload(preset=preset, config_path=config_path) or {"preset": PRESET_BALANCED}
    local_repo_map = _normalize_local_repo_map(local_repos)

    all_rows: list[dict[str, Any]] = []
    for path in dataset_paths:
        all_rows.extend(load_dataset_records(path, default_repo=default_repo))

    needs_remote = any(
        str(row.get("repo") or default_repo).strip().lower() not in local_repo_map
        for row in all_rows
    )
    active_runner = (
        gh_runner
        if gh_runner is not None
        else (_make_fast_gh_runner() if needs_remote else None)
    )

    existing_ok: dict[tuple[str, int], dict[str, Any]] = {}
    if resume and output_path.exists():
        for row in load_dataset_records(output_path, default_repo=default_repo):
            pr_num = row.get("pr_number")
            repo_name = str(row.get("repo") or default_repo)
            if isinstance(pr_num, int) and row.get("status") == "ok":
                existing_ok[(repo_name, pr_num)] = row

    def _process_one(sample_row: dict[str, Any]) -> tuple[dict[str, Any], str]:
        repo = str(sample_row.get("repo") or default_repo)
        pr_number = int(sample_row["pr_number"])
        key = (repo, pr_number)
        if key in existing_ok:
            return existing_ok[key], "reused"

        local_repo_path = local_repo_map.get(repo.strip().lower())
        if local_repo_path is not None:
            try:
                base_sha, head_sha = _resolve_local_pr_commits(local_repo_path, sample_row)
                report = analyze_branches(
                    local_repo_path,
                    base_sha,
                    head_sha,
                    project={"name": repo, "path": str(local_repo_path)},
                    config=config_payload,
                    project_config_path=project_config_path,
                    disable_cross_file_resolution=disable_cross_file_resolution,
                    refresh=True,
                    cache=AnalysisSnapshotCache(max_size=4),
                )
                materialized = {
                    "remote_base_sha": base_sha,
                    "remote_head_sha": head_sha,
                    "expected_files": sample_row.get("changed_files"),
                    "materialized_diff_files": len(report.get("files") or []),
                    "skipped_files": [],
                }
                rec = _compact_branch_report(report, sample_row=sample_row, materialized=materialized)
                return rec, "ok"
            except Exception as exc:  # pragma: no cover - captured explicitly as error record
                track = sample_row.get("track")
                rec = {
                    "schema_version": BRANCH_REPORT_SCHEMA_VERSION,
                    "status": "error",
                    "repo": repo,
                    "pr_number": pr_number,
                    "track": track,
                    "cohort": sample_row.get("cohort") or infer_cohort_label(repo, track if isinstance(track, str) else None),
                    "title": sample_row.get("title") or "",
                    "url": sample_row.get("url") or f"https://github.com/{repo}/pull/{pr_number}",
                    "error": str(exc),
                    "findings": [],
                    "rule_outcomes": [],
                }
                return rec, "error"

        tmp_dir = Path(tempfile.mkdtemp(prefix=f"prisk-batch-{pr_number}-"))
        try:
            materialized = materialize_two_commit_repo(
                repo=repo,
                pr_number=pr_number,
                workspace_dir=tmp_dir,
                file_fetcher=file_fetcher,
                gh_runner=active_runner,
                python_only_content=(gh_runner is None and file_fetcher is None),
            )
            repo_dir = Path(materialized["repo_dir"])
            report = analyze_branches(
                repo_dir,
                materialized["base_sha"],
                materialized["head_sha"],
                project={"name": repo, "path": str(repo_dir)},
                config=config_payload,
                project_config_path=project_config_path,
                refresh=True,
                cache=AnalysisSnapshotCache(max_size=4),
            )
            rec = _compact_branch_report(report, sample_row=sample_row, materialized=materialized)
            return rec, "ok"
        except Exception as exc:  # pragma: no cover - captured explicitly as error record
            track = sample_row.get("track")
            rec = {
                "schema_version": BRANCH_REPORT_SCHEMA_VERSION,
                "status": "error",
                "repo": repo,
                "pr_number": pr_number,
                "track": track,
                "cohort": sample_row.get("cohort") or infer_cohort_label(repo, track if isinstance(track, str) else None),
                "title": sample_row.get("title") or "",
                "url": sample_row.get("url") or f"https://github.com/{repo}/pull/{pr_number}",
                "error": str(exc),
                "findings": [],
                "rule_outcomes": [],
            }
            return rec, "error"
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_records: list[dict[str, Any]] = []
    reused_count = 0
    executed_ok = 0
    executed_error = 0

    pr_workers = 4 if (gh_runner is None and file_fetcher is None) else 1
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        if pr_workers > 1:
            with ThreadPoolExecutor(max_workers=pr_workers) as pool:
                for rec, outcome_kind in pool.map(_process_one, all_rows):
                    if outcome_kind == "reused":
                        reused_count += 1
                    elif outcome_kind == "ok":
                        executed_ok += 1
                    else:
                        executed_error += 1
                    final_records.append(rec)
                    handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    handle.flush()
        else:
            for sample_row in all_rows:
                rec, outcome_kind = _process_one(sample_row)
                if outcome_kind == "reused":
                    reused_count += 1
                elif outcome_kind == "ok":
                    executed_ok += 1
                else:
                    executed_error += 1
                final_records.append(rec)
                handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
                handle.flush()

    by_cohort: defaultdict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "ok": 0, "error": 0})
    for rec in final_records:
        c = str(rec.get("cohort") or "unknown")
        by_cohort[c]["total"] += 1
        if rec.get("status") == "ok":
            by_cohort[c]["ok"] += 1
        else:
            by_cohort[c]["error"] += 1

    elapsed_s = round(time.perf_counter() - started, 2)
    return {
        "schema_version": "prisk.eval.batch.v1",
        "output_path": str(output_path),
        "total_prs": len(final_records),
        "ok_prs": sum(1 for rec in final_records if rec.get("status") == "ok"),
        "error_prs": sum(1 for rec in final_records if rec.get("status") != "ok"),
        "reused_ok_prs": reused_count,
        "newly_ok_prs": executed_ok,
        "newly_error_prs": executed_error,
        "by_cohort": dict(sorted(by_cohort.items())),
        "isolation_ok": True,
        "elapsed_seconds": elapsed_s,
    }


def _build_preset_specs(
    presets: list[str] | None,
    config_paths: list[Path] | None,
) -> list[tuple[str, dict[str, Any]]]:
    specs: list[tuple[str, dict[str, Any]]] = []
    if not presets and not config_paths:
        return [(name, {"preset": name}) for name in PRESETS]
    for name in presets or []:
        payload = load_config_payload(preset=name)
        assert payload is not None
        specs.append((name, payload))
    for path in config_paths or []:
        payload = load_config_payload(config_path=path)
        assert payload is not None
        specs.append((path.stem, payload))
    return specs


def run_empirical_aggregation(
    rule_results_path: Path | None = None,
    *,
    reports_path: Path | None = None,
    structures_path: Path | None = None,
    dataset_path: Path | None = None,
    annotations_path: Path | None = None,
    presets: list[str] | None = None,
    config_paths: list[Path] | None = None,
    json_output: Path | None = None,
    markdown_output: Path | None = None,
    hit_slices_output: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Aggregate branch-report or rule-result outcomes, Hit slices, annotations, and preset comparisons."""
    source_path = reports_path or rule_results_path
    if source_path is None:
        raise ValueError("必须提供 --reports 或 --rule-results 路径之一")
    rule_records = load_dataset_records(source_path, default_repo=default_repo)
    structure_records = (
        load_dataset_records(structures_path, default_repo=default_repo)
        if structures_path is not None
        else None
    )

    track_by_key: dict[tuple[str, int], str] = {}
    cohort_by_key: dict[tuple[str, int], str] = {}
    if dataset_path is not None:
        for row in load_dataset_records(dataset_path, default_repo=default_repo):
            pr_number = row.get("pr_number") if isinstance(row.get("pr_number"), int) else row.get("number")
            track = row.get("track")
            cohort = row.get("cohort")
            repo = str(row.get("repo") or default_repo)
            if isinstance(pr_number, int):
                if isinstance(track, str):
                    track_by_key[(repo, pr_number)] = track
                if isinstance(cohort, str) and cohort.strip():
                    cohort_by_key[(repo, pr_number)] = cohort.strip()

    outcomes = summarize_rule_outcomes(
        rule_records,
        structure_records=structure_records,
        track_by_key=track_by_key or None,
        cohort_by_key=cohort_by_key or None,
    )

    annotation_summary = None
    if annotations_path is not None:
        annotation_rows = load_dataset_records(annotations_path, default_repo=default_repo)
        annotation_summary = evaluate_annotations(annotation_rows, default_repo=default_repo)

    preset_comparison = None
    if presets or config_paths:
        specs = _build_preset_specs(presets, config_paths)
        preset_comparison = compare_preset_runs(
            rule_records,
            specs,
            structure_records=structure_records,
        )

    hit_slices = extract_hit_slices(rule_records, research_only=True) if hit_slices_output is not None else None

    report = {
        "schema_version": EMPIRICAL_REPORT_SCHEMA_VERSION,
        "input_paths": {
            "reports": str(reports_path) if reports_path else None,
            "rule_results": str(rule_results_path) if rule_results_path else None,
            "structures": str(structures_path) if structures_path else None,
            "dataset": str(dataset_path) if dataset_path else None,
            "annotations": str(annotations_path) if annotations_path else None,
            "hit_slices_output": str(hit_slices_output) if hit_slices_output else None,
        },
        "outcomes": outcomes,
        "annotations": annotation_summary,
        "preset_comparison": preset_comparison,
        "hit_slices_summary": (
            {
                "total_hits": hit_slices["total_hits"],
                "rules_triggered": hit_slices["rules_triggered"],
            }
            if hit_slices is not None
            else None
        ),
    }
    markdown = render_empirical_report_markdown(report)
    if json_output is not None:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if markdown_output is not None:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(markdown, encoding="utf-8", newline="\n")
    if hit_slices_output is not None and hit_slices is not None:
        hit_slices_output.parent.mkdir(parents=True, exist_ok=True)
        hit_slices_output.write_text(render_hit_slices_markdown(hit_slices), encoding="utf-8", newline="\n")
    return report


def run_preset_comparison(
    rule_results_path: Path | None = None,
    *,
    reports_path: Path | None = None,
    structures_path: Path | None = None,
    presets: list[str] | None = None,
    config_paths: list[Path] | None = None,
    json_output: Path | None = None,
    markdown_output: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Compare scoring distributions across preset/custom configs with config.snapshot.v1 digests."""
    source_path = reports_path or rule_results_path
    if source_path is None:
        raise ValueError("必须提供 --reports 或 --rule-results 路径之一")
    rule_records = load_dataset_records(source_path, default_repo=default_repo)
    structure_records = (
        load_dataset_records(structures_path, default_repo=default_repo)
        if structures_path is not None
        else None
    )
    specs = _build_preset_specs(presets, config_paths)
    comparison = compare_preset_runs(
        rule_records,
        specs,
        structure_records=structure_records,
    )
    if json_output is not None:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(
            json.dumps(comparison, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if markdown_output is not None:
        outcomes = summarize_rule_outcomes(rule_records, structure_records=structure_records)
        markdown = render_empirical_report_markdown({
            "outcomes": outcomes,
            "annotations": None,
            "preset_comparison": comparison,
        })
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(markdown, encoding="utf-8")
    return comparison


def run_calibration_report(
    reports_path: Path,
    *,
    json_output: Path | None = None,
    markdown_output: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Generate reproducible Task 035 calibration, noise-governance, and Gatekeeper ablation report."""
    records = load_dataset_records(reports_path, default_repo=default_repo)
    report = build_calibration_report(records)
    if json_output is not None:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if markdown_output is not None:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(render_calibration_report_markdown(report), encoding="utf-8", newline="\n")
    return report


def run_distribution_audit(
    reports_path: Path,
    *,
    batch1_reports_path: Path | None = None,
    json_output: Path | None = None,
    markdown_output: Path | None = None,
    perturbation_trials: int = 10,
    perturbation_seed: int = 20261202,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Run Task 037 distribution shape, out-of-sample, and weight sensitivity audit."""
    records = load_dataset_records(reports_path, default_repo=default_repo)
    batch1_keys: set[tuple[str, int]] | None = None
    if batch1_reports_path is not None:
        b1_rows = load_dataset_records(batch1_reports_path, default_repo=default_repo)
        batch1_keys = {
            (str(r.get("repo") or default_repo), int(r["pr_number"]))
            for r in b1_rows
            if isinstance(r.get("pr_number"), int)
        }
    report = build_distribution_audit_report(
        records,
        batch1_keys=batch1_keys,
        perturbation_trials=perturbation_trials,
        perturbation_seed=perturbation_seed,
    )
    if json_output is not None:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if markdown_output is not None:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(render_distribution_audit_markdown(report), encoding="utf-8", newline="\n")
    return report


def run_v2_validation_report(
    reports_path: Path,
    *,
    single_file_reports_path: Path | None = None,
    json_output: Path | None = None,
    markdown_output: Path | None = None,
    hit_slices_output: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Generate the v2.0 multi-DRF empirical report (A/B blind-spot reduction, 36-rule audit, 4-preset distinction)."""
    records = load_dataset_records(reports_path, default_repo=default_repo)
    single_file_records = (
        load_dataset_records(single_file_reports_path, default_repo=default_repo)
        if single_file_reports_path is not None
        else None
    )
    report = build_v2_validation_report(
        records,
        single_file_reports=single_file_records,
        default_repo=default_repo,
    )
    if json_output is not None:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if markdown_output is not None:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(render_v2_validation_markdown(report), encoding="utf-8", newline="\n")
    if hit_slices_output is not None:
        slices = extract_hit_slices(records, research_only=True)
        hit_slices_output.parent.mkdir(parents=True, exist_ok=True)
        hit_slices_output.write_text(render_hit_slices_markdown(slices, max_items_per_rule=40), encoding="utf-8", newline="\n")
    return report


def run_v22_validation_report(
    reports_path: Path,
    *,
    drf_baseline_reports_path: Path | None = None,
    json_output: Path | None = None,
    markdown_output: Path | None = None,
    hit_slices_output: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Generate the v2.2 multi-pack public FastAPI empirical report and optional DRF cross-paradigm comparison."""
    records = load_dataset_records(reports_path, default_repo=default_repo)
    drf_records = (
        load_dataset_records(drf_baseline_reports_path, default_repo=default_repo)
        if drf_baseline_reports_path is not None
        else None
    )
    report = build_v22_validation_report(
        records,
        drf_baseline_reports=drf_records,
        default_repo=default_repo,
    )
    if json_output is not None:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if markdown_output is not None:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(render_v22_validation_markdown(report), encoding="utf-8", newline="\n")
    if hit_slices_output is not None:
        slices = extract_hit_slices(records, research_only=True)
        hit_slices_output.parent.mkdir(parents=True, exist_ok=True)
        hit_slices_output.write_text(render_hit_slices_markdown(slices, max_items_per_rule=40), encoding="utf-8", newline="\n")
    return report


SAMPLE_BUNDLE_SCHEMA_VERSION = "prisk.sample-bundle.v2"
_THRESHOLD_SENSITIVE_NODE_KINDS = frozenset({"control_flow", "literal_binding"})


def _truncate_hunks(hunks: list[dict[str, Any]], max_lines: int) -> list[dict[str, Any]]:
    if max_lines <= 0:
        return hunks
    kept: list[dict[str, Any]] = []
    seen = 0
    for hunk in hunks:
        lines = hunk.get("lines") or []
        remaining = max_lines - seen
        if remaining <= 0:
            break
        if len(lines) <= remaining:
            kept.append(hunk)
            seen += len(lines)
        else:
            kept.append({**hunk, "lines": lines[:remaining]})
            seen = max_lines
            break
    return kept


def _extract_threshold_structure(structure: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(structure, dict):
        return None
    compact_files: list[dict[str, Any]] = []
    for file_item in structure.get("files", []):
        if not isinstance(file_item, dict):
            continue
        nodes = [
            node
            for node in file_item.get("nodes", [])
            if isinstance(node, dict) and node.get("kind") in _THRESHOLD_SENSITIVE_NODE_KINDS
        ]
        compact_files.append({
            "path": file_item.get("path"),
            "role": file_item.get("role"),
            "is_python": file_item.get("is_python", False),
            "status": file_item.get("status"),
            "parse_status": file_item.get("parse_status", {}),
            "errors": file_item.get("errors", []),
            "structural_changes": [],
            "nodes": nodes,
        })
    return {
        "schema_version": structure.get("schema_version", "prisk.structure.v2"),
        "status": structure.get("status", "ok"),
        "repo": structure.get("repo"),
        "pr_number": structure.get("pr_number", 0),
        "files": compact_files,
        "errors": structure.get("errors", []),
    }


def _read_sample_bundle_records(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    opener = gzip.open if path.suffix == ".gz" else Path.open
    with opener(path, "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def build_sample_bundle(
    dataset_paths: list[Path],
    *,
    output_path: Path,
    max_hunk_lines_per_file: int = 600,
    resume: bool = True,
    gh_runner: GhRunner | None = None,
    file_fetcher: Callable[[str, str], bytes] | None = None,
    local_repos: dict[str, Path] | None = None,
    project_config_path: Path | None = None,
    disable_cross_file_resolution: bool = False,
    exclusion_json_path: Path | None = None,
    default_repo: str = DEFAULT_TARGET_REPO,
) -> dict[str, Any]:
    """Build a compact, full-diff, all-active-rule interactive sample bundle (.jsonl or .jsonl.gz)."""
    if not dataset_paths:
        raise ValueError("至少需要提供一个样本数据集路径")
    started = time.perf_counter()

    isolation = check_isolation_files(
        dataset_paths,
        exclusion_json_path=exclusion_json_path,
        default_repo=default_repo,
        require_sha=True,
        require_track=True,
    )
    if not isolation["ok"]:
        raise ValueError("样本打包前物理隔离校验未通过")

    local_repo_map = _normalize_local_repo_map(local_repos)
    all_rows: list[dict[str, Any]] = []
    for path in dataset_paths:
        all_rows.extend(load_dataset_records(path, default_repo=default_repo))

    seen_pr_numbers: dict[int, str] = {}
    for row in all_rows:
        pr_num = int(row["pr_number"])
        repo_name = str(row.get("repo") or default_repo)
        if pr_num in seen_pr_numbers and seen_pr_numbers[pr_num] != repo_name:
            raise ValueError(
                f"多仓样本包存在重复 PR 编号 #{pr_num}: {seen_pr_numbers[pr_num]} 与 {repo_name}，请更换其中一条以保持唯一性"
            )
        seen_pr_numbers[pr_num] = repo_name

    existing_ok: dict[tuple[str, int], dict[str, Any]] = {}
    if resume and output_path.is_file():
        for row in _read_sample_bundle_records(output_path):
            pr_num = row.get("pr_number")
            repo_name = str(row.get("repo") or default_repo)
            if isinstance(pr_num, int) and row.get("status") == "ok":
                existing_ok[(repo_name, pr_num)] = row

    all_active_config = {"preset": PRESET_BALANCED}
    needs_remote = any(
        str(row.get("repo") or default_repo).strip().lower() not in local_repo_map
        for row in all_rows
    )
    active_runner = (
        gh_runner
        if gh_runner is not None
        else (_make_fast_gh_runner() if needs_remote else None)
    )

    def _build_one(sample_row: dict[str, Any]) -> tuple[dict[str, Any], str]:
        repo = str(sample_row.get("repo") or default_repo)
        pr_number = int(sample_row["pr_number"])
        key = (repo, pr_number)
        if key in existing_ok:
            return existing_ok[key], "reused"

        local_repo_path = local_repo_map.get(repo.strip().lower())
        tmp_dir: Path | None = None
        try:
            local_cache = AnalysisSnapshotCache(max_size=4)
            if local_repo_path is not None:
                base_sha, head_sha = _resolve_local_pr_commits(local_repo_path, sample_row)
                report = analyze_branches(
                    local_repo_path,
                    base_sha,
                    head_sha,
                    project={"name": repo, "path": str(local_repo_path)},
                    config=all_active_config,
                    project_config_path=project_config_path,
                    refresh=True,
                    cache=local_cache,
                )
                remote_base_sha = base_sha
                remote_head_sha = head_sha
            else:
                tmp_dir = Path(tempfile.mkdtemp(prefix=f"prisk-sample-{pr_number}-"))
                materialized = materialize_two_commit_repo(
                    repo=repo,
                    pr_number=pr_number,
                    workspace_dir=tmp_dir,
                    file_fetcher=file_fetcher,
                    gh_runner=active_runner,
                    python_only_content=(gh_runner is None and file_fetcher is None),
                )
                repo_dir = Path(materialized["repo_dir"]).expanduser().resolve()
                report = analyze_branches(
                    repo_dir,
                    materialized["base_sha"],
                    materialized["head_sha"],
                    project={"name": repo, "path": str(repo_dir)},
                    config=all_active_config,
                    project_config_path=project_config_path,
                    refresh=True,
                    cache=local_cache,
                )
                remote_base_sha = materialized.get("remote_base_sha")
                remote_head_sha = materialized.get("remote_head_sha")

            cache_key = str((report.get("snapshot_meta") or {}).get("cache_key") or "")
            cached_entry = local_cache.get(cache_key) if cache_key else None
            threshold_structure = _extract_threshold_structure(
                cached_entry.structure if cached_entry is not None else None
            )

            files_payload = []
            for file_item in report.get("files", []):
                if not isinstance(file_item, dict):
                    continue
                files_payload.append({
                    "path": file_item.get("path"),
                    "old_path": file_item.get("old_path"),
                    "new_path": file_item.get("new_path"),
                    "status": file_item.get("status"),
                    "role": file_item.get("role"),
                    "is_python": bool(file_item.get("is_python", False)),
                    "binary": bool(file_item.get("binary", False)),
                    "additions": int(file_item.get("additions") or 0),
                    "deletions": int(file_item.get("deletions") or 0),
                    "hunks": _truncate_hunks(file_item.get("hunks") or [], max_hunk_lines_per_file),
                    "parse_status": file_item.get("parse_status") or {},
                    "parse_errors": file_item.get("parse_errors") or [],
                })

            track = sample_row.get("track")
            cohort = sample_row.get("cohort") or infer_cohort_label(repo, track if isinstance(track, str) else None)
            record = {
                "schema_version": SAMPLE_BUNDLE_SCHEMA_VERSION,
                "status": report.get("status", "ok"),
                "repo": repo,
                "pr_number": pr_number,
                "track": track,
                "cohort": cohort,
                "title": sample_row.get("title") or f"Pull Request #{pr_number}",
                "author": sample_row.get("author"),
                "url": sample_row.get("url") or f"https://github.com/{repo}/pull/{pr_number}",
                "merged_at": sample_row.get("merged_at"),
                "base_sha": remote_base_sha or sample_row.get("base_sha"),
                "head_sha": remote_head_sha or sample_row.get("head_sha"),
                "summary": report.get("summary") or {},
                "files": files_payload,
                "all_findings": report.get("findings", []),
                "all_rule_outcomes": report.get("rule_outcomes", []),
                "threshold_structure": threshold_structure,
            }
            return record, "ok"
        except Exception as exc:  # pragma: no cover
            track = sample_row.get("track")
            return {
                "schema_version": SAMPLE_BUNDLE_SCHEMA_VERSION,
                "status": "error",
                "repo": repo,
                "pr_number": pr_number,
                "track": track,
                "cohort": sample_row.get("cohort") or infer_cohort_label(repo, track if isinstance(track, str) else None),
                "title": sample_row.get("title") or f"Pull Request #{pr_number}",
                "error": str(exc),
                "files": [],
                "all_findings": [],
                "all_rule_outcomes": [],
            }, "error"
        finally:
            if tmp_dir is not None:
                shutil.rmtree(tmp_dir, ignore_errors=True)

    pr_workers = 4 if (gh_runner is None and file_fetcher is None) else 1
    results: list[dict[str, Any]] = []
    reused = 0
    newly_ok = 0
    newly_err = 0

    if pr_workers > 1:
        with ThreadPoolExecutor(max_workers=pr_workers) as pool:
            for rec, kind in pool.map(_build_one, all_rows):
                if kind == "reused":
                    reused += 1
                elif kind == "ok":
                    newly_ok += 1
                else:
                    newly_err += 1
                results.append(rec)
    else:
        for row in all_rows:
            rec, kind = _build_one(row)
            if kind == "reused":
                reused += 1
            elif kind == "ok":
                newly_ok += 1
            else:
                newly_err += 1
            results.append(rec)

    results.sort(key=lambda item: (str(item.get("repo") or ""), int(item.get("pr_number") or 0)))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix == ".gz":
        with gzip.open(output_path, "wt", encoding="utf-8", compresslevel=9, newline="\n") as handle:
            for rec in results:
                handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
    else:
        with output_path.open("w", encoding="utf-8", newline="\n") as handle:
            for rec in results:
                handle.write(json.dumps(rec, ensure_ascii=False) + "\n")

    size_bytes = output_path.stat().st_size
    return {
        "schema_version": SAMPLE_BUNDLE_SCHEMA_VERSION,
        "output_path": str(output_path),
        "size_kb": round(size_bytes / 1024, 1),
        "total_prs": len(results),
        "ok_prs": sum(1 for r in results if r.get("status") == "ok"),
        "error_prs": sum(1 for r in results if r.get("status") != "ok"),
        "reused_ok_prs": reused,
        "newly_ok_prs": newly_ok,
        "newly_error_prs": newly_err,
        "elapsed_seconds": round(time.perf_counter() - started, 2),
    }
