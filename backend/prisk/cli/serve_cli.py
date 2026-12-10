"""Developer CLI ``prisk serve`` for starting the local FastAPI service and optional workbench."""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

import uvicorn

from ..adapters.api import create_app
from ..paths import netbox_samples_path, project_root
from ..services.sample_service import SampleBundleData


EXIT_OK = 0
EXIT_ERROR = 2


def configure_parser(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument(
        "--samples",
        type=Path,
        default=None,
        help="可选冻结样本包路径（.jsonl / .jsonl.gz）；默认自动加载随仓 48 条 NetBox 样本",
    )
    parser.add_argument(
        "--no-samples",
        action="store_true",
        help="禁用冻结样本加载，仅以本地 Git 分支审计模式启动",
    )
    parser.add_argument("--host", default="127.0.0.1", help="API 监听主机地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8765, help="API 监听端口（默认 8765）")
    parser.add_argument("--log-level", default="info", help="Uvicorn 日志级别（默认 info）")
    parser.add_argument(
        "--reload",
        action="store_true",
        help="开启后端热重载模式（适用于本地研发调试）",
    )
    parser.add_argument(
        "--with-frontend",
        action="store_true",
        help="同时启动仓库内 frontend/ Next.js 交互审查工作台",
    )
    parser.add_argument(
        "--frontend-port",
        type=int,
        default=3000,
        help="联动启动前端工作台时的监听端口（默认 3000，仅配合 --with-frontend 生效）",
    )
    parser.add_argument(
        "--open",
        dest="open_browser",
        action="store_true",
        help="服务就绪后自动在默认浏览器中打开前端工作台（或 OpenAPI 文档）",
    )
    return parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prisk serve",
        description="启动 Prisk v2.0 本地 FastAPI (/api/v1) 审计服务与可选前端工作台",
    )
    return configure_parser(parser)


def _resolve_sample_path(samples: Path | None, *, no_samples: bool) -> Path | None:
    if samples is not None and no_samples:
        raise ValueError("不能同时指定 --samples 和 --no-samples")
    if no_samples:
        return None
    if samples is not None:
        if not samples.is_file():
            raise FileNotFoundError(f"样本包文件不存在: {samples}")
        return samples
    default_path = netbox_samples_path()
    return default_path if default_path.is_file() else None


def _start_frontend_process(*, api_host: str, api_port: int, frontend_port: int) -> subprocess.Popen[Any]:
    frontend_dir = project_root() / "frontend"
    if not (frontend_dir / "package.json").is_file():
        raise FileNotFoundError(f"未找到前端工作台目录: {frontend_dir}")
    if not (frontend_dir / "node_modules").is_dir():
        raise FileNotFoundError(
            f"前端依赖尚未安装（缺少 {frontend_dir / 'node_modules'}），请先运行: npm --prefix frontend ci"
        )
    npm_bin = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_bin:
        raise FileNotFoundError("未找到 npm 命令，请确认已安装 Node.js 或省略 --with-frontend 单独启动后端")

    proxy_host = "127.0.0.1" if api_host in {"0.0.0.0", "::"} else api_host
    env = os.environ.copy()
    env["PRISK_API_ORIGIN"] = f"http://{proxy_host}:{api_port}"
    env["PORT"] = str(frontend_port)
    return subprocess.Popen(
        [npm_bin, "run", "dev", "--", "--port", str(frontend_port)],
        cwd=frontend_dir,
        env=env,
    )


def _stop_process(proc: subprocess.Popen[Any] | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    pid = getattr(proc, "pid", None)
    if os.name == "nt" and isinstance(pid, int) and pid > 0:
        # On Windows, npm.cmd spawns a child node.exe (Next.js) that proc.terminate() alone can leave orphaned.
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        try:
            proc.wait(timeout=5)
            return
        except subprocess.TimeoutExpired:
            pass

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=3)


def _wait_and_open_browser(
    *,
    host: str,
    port: int,
    url: str,
    stop_event: threading.Event,
    timeout_seconds: float = 20.0,
) -> None:
    probe_host = "127.0.0.1" if host in {"0.0.0.0", "::", "localhost"} else host
    deadline = time.monotonic() + timeout_seconds
    while not stop_event.is_set() and time.monotonic() < deadline:
        try:
            with socket.create_connection((probe_host, port), timeout=0.5):
                if not stop_event.is_set():
                    webbrowser.open(url)
                return
        except OSError:
            stop_event.wait(0.25)


def _schedule_browser_open(
    *,
    host: str,
    port: int,
    url: str,
    stop_event: threading.Event,
) -> threading.Thread:
    thread = threading.Thread(
        target=_wait_and_open_browser,
        kwargs={"host": host, "port": port, "url": url, "stop_event": stop_event},
        name="prisk-browser-open",
        daemon=True,
    )
    thread.start()
    return thread


def run_serve(args: argparse.Namespace) -> int:
    try:
        sample_path = _resolve_sample_path(args.samples, no_samples=bool(args.no_samples))
    except (ValueError, FileNotFoundError) as exc:
        print(f"prisk serve error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    bundle: SampleBundleData | None = None
    if sample_path is not None:
        if args.reload:
            banner = f"samples: {sample_path.name} (reload factory)"
        else:
            bundle = SampleBundleData(sample_path)
            banner = f"samples: {len(bundle.pr_numbers())} PRs ({sample_path.name}, preset: {bundle.default_preset})"
    else:
        banner = "samples: none (local Git branch audit only)"

    frontend_proc: subprocess.Popen[Any] | None = None
    if args.with_frontend:
        try:
            frontend_proc = _start_frontend_process(
                api_host=args.host,
                api_port=args.port,
                frontend_port=args.frontend_port,
            )
        except (FileNotFoundError, OSError) as exc:
            print(f"prisk serve error: {exc}", file=sys.stderr)
            return EXIT_ERROR

    browser_host = "127.0.0.1" if args.host in {"0.0.0.0", "::"} else args.host
    print(f"Prisk API v2.0 (FastAPI /api/v1): http://{args.host}:{args.port} [{banner}]")
    print(f"Health Check: http://{browser_host}:{args.port}/api/v1/health")
    print(f"OpenAPI Docs: http://{browser_host}:{args.port}/docs")
    if frontend_proc is not None:
        print(f"Frontend Workbench: http://localhost:{args.frontend_port}")

    stop_open_event = threading.Event()
    if getattr(args, "open_browser", False):
        if frontend_proc is not None:
            target_url = f"http://localhost:{args.frontend_port}"
            _schedule_browser_open(
                host="127.0.0.1",
                port=args.frontend_port,
                url=target_url,
                stop_event=stop_open_event,
            )
        else:
            target_url = f"http://{browser_host}:{args.port}/docs"
            _schedule_browser_open(
                host=browser_host,
                port=args.port,
                url=target_url,
                stop_event=stop_open_event,
            )

    try:
        if args.reload:
            if sample_path is not None:
                os.environ["PRISK_SAMPLES_PATH"] = str(sample_path)
                os.environ.pop("PRISK_DISABLE_SAMPLES", None)
            else:
                os.environ["PRISK_DISABLE_SAMPLES"] = "1"
                os.environ.pop("PRISK_SAMPLES_PATH", None)
            uvicorn.run(
                "prisk.adapters.api:create_default_app",
                factory=True,
                reload=True,
                host=args.host,
                port=args.port,
                log_level=args.log_level,
            )
        else:
            app = create_app(sample_bundle=bundle)
            uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level)
    except KeyboardInterrupt:
        pass
    finally:
        stop_open_event.set()
        _stop_process(frontend_proc)

    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run_serve(args)
