"""Unified developer CLI entry point (``prisk check`` and ``prisk serve``)."""

from __future__ import annotations

import argparse
import sys

from ..adapters.api import APP_VERSION
from . import check_cli, serve_cli


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prisk",
        description="Prisk-System 开发者统一 CLI：本地分支审计门禁（check）与 FastAPI/工作台服务（serve）",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"prisk {APP_VERSION}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser(
        "check",
        help="对本地 Git 仓库的 base..head 已提交变更执行只读结构审计与 CI 门禁检查",
        description="对本地 Git 仓库的 base..head 已提交变更执行只读三点 Diff 结构审计与 CI 门禁检查",
    )
    check_cli.configure_parser(check_parser)

    serve_parser = subparsers.add_parser(
        "serve",
        help="启动本地 FastAPI (/api/v1) 审计服务与可选前端工作台",
        description="启动 Prisk v2.0 本地 FastAPI (/api/v1) 审计服务与可选 Next.js 审查工作台",
    )
    serve_cli.configure_parser(serve_parser)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return check_cli.run_check(args)
    if args.command == "serve":
        return serve_cli.run_serve(args)
    parser.error(f"未知子命令: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
