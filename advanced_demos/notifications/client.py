"""Run:  uv run notifications/client.py"""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import LoggingMessageNotificationParams

HERE = Path(__file__).resolve().parent


async def print_log(params: LoggingMessageNotificationParams):
    print(f"   [log] {params.data}")


async def print_progress(progress: float, total: float | None, message: str | None):
    print(f"   [progress] {progress / total:.0%}" if total else f"   [progress] {progress}")


async def run(on_log=print_log, on_progress=print_progress) -> str:
    server = StdioServerParameters(
        command=sys.executable, args=[str(HERE / "server.py")]
    )
    async with stdio_client(server) as (read, write):
        # Logs are handled for the whole session, progress for each tool call.
        async with ClientSession(read, write, logging_callback=on_log) as session:
            await session.initialize()
            result = await session.call_tool(
                "add", {"a": 1, "b": 3}, progress_callback=on_progress
            )
            return result.content[0].text


if __name__ == "__main__":
    print("Answer:", asyncio.run(run()))
