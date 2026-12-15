"""Run:  uv run roots/client.py"""

import asyncio
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ListRootsResult, Root

HERE = Path(__file__).resolve().parent
FILES = HERE / "sample_files"


async def approved_folders(context) -> ListRootsResult:
    """The client's answer when the server asks which folders it may use."""
    return ListRootsResult(
        roots=[Root(uri=(FILES / "allowed").as_uri(), name="Allowed folder")]
    )


@asynccontextmanager
async def connect():
    server = StdioServerParameters(
        command=sys.executable, args=[str(HERE / "server.py")]
    )
    async with stdio_client(server) as (read, write):
        async with ClientSession(
            read, write, list_roots_callback=approved_folders
        ) as session:
            await session.initialize()
            yield session


async def main():
    attempts = [
        ("Folder inside the root", "read_dir", FILES / "allowed"),
        ("File inside the root", "read_file", FILES / "allowed" / "hello.txt"),
        ("File outside the root", "read_file", FILES / "secret" / "diary.txt"),
        (
            "Sneaky ../ path",
            "read_file",
            f"{FILES / 'allowed'}/../secret/diary.txt",
        ),
    ]
    async with connect() as session:
        for label, tool, path in attempts:
            result = await session.call_tool(tool, {"path": str(path)})
            verdict = "BLOCKED" if result.isError else "OK     "
            print(f"{verdict} {label}: {result.content[0].text.strip()}")


if __name__ == "__main__":
    asyncio.run(main())
