"""Command entry for the Prisk v2.0 FastAPI local service."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

from ..adapters.api import create_app
from ..paths import netbox_samples_path
from ..services.sample_service import SampleBundleData


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="启动 Prisk v2.0 本地 FastAPI 审计服务")
    parser.add_argument(
        "--samples",
        type=Path,
        default=None,
        help="可选冻结样本包路径（.jsonl / .jsonl.gz）；默认自动加载随仓 48 条 NetBox 样本",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--log-level", default="info")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    sample_path: Path | None = args.samples
    if sample_path is None and netbox_samples_path().is_file():
        sample_path = netbox_samples_path()

    bundle: SampleBundleData | None = None
    if sample_path is not None:
        if not sample_path.is_file():
            raise SystemExit(f"样本包文件不存在: {sample_path}")
        bundle = SampleBundleData(sample_path)
        banner = f"samples: {len(bundle.pr_numbers())} PRs ({sample_path.name}, preset: {bundle.default_preset})"
    else:
        banner = "samples: none (local Git branch audit only)"

    app = create_app(sample_bundle=bundle)
    print(f"Prisk API v2.0 (FastAPI): http://{args.host}:{args.port} [{banner}]")
    print(f"OpenAPI Docs: http://{args.host}:{args.port}/docs")
    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
