"""Start the HTTP server in each mode and show what still works.

Run:  uv run http_transport/compare_modes.py
"""

import asyncio
import socket
import subprocess
import sys
import time
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import ListRootsResult, Root

HERE = Path(__file__).resolve().parent
MODES = {
    "normal (remembers you)": [],
    "--stateless": ["--stateless"],
    "--json": ["--json"],
    "--stateless --json": ["--stateless", "--json"],
}


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_until_up(port: int, process: subprocess.Popen):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("The server stopped while starting")
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
            return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError("The server did not start")


async def try_server(port: int) -> dict:
    logs, progress = [], []

    async def on_log(params):
        logs.append(params.data)

    async def on_progress(done, total, message):
        progress.append(done)

    async def on_roots(context):
        return ListRootsResult(roots=[Root(uri=HERE.as_uri())])

    async with streamable_http_client(f"http://127.0.0.1:{port}/mcp") as streams:
        read, write, get_session_id = streams
        async with ClientSession(
            read, write, logging_callback=on_log, list_roots_callback=on_roots
        ) as session:
            await session.initialize()
            added = await session.call_tool(
                "add", {"a": 1, "b": 3}, progress_callback=on_progress
            )
            asked = await session.call_tool("ask_client_for_roots", {})
            return {
                "answer": added.content[0].text,
                "session id": get_session_id() is not None,
                "logs": bool(logs),
                "progress": bool(progress),
                "server can ask client": not asked.isError,
            }


def run_mode(flags: list[str]) -> dict:
    port = free_port()
    process = subprocess.Popen(
        [sys.executable, str(HERE / "server.py"), "--port", str(port), *flags],
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_until_up(port, process)
        return asyncio.run(try_server(port))
    finally:
        process.terminate()
        process.wait(timeout=10)


if __name__ == "__main__":
    for name, flags in MODES.items():
        print(f"\n{name}")
        for feature, value in run_mode(flags).items():
            shown = {True: "yes", False: "no"}.get(value, value)
            print(f"   {feature:<22} {shown}")
