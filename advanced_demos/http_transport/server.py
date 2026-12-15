"""StreamableHTTP: the same kind of server, reachable over the web.

Run:  uv run http_transport/server.py [--port 8000] [--stateless] [--json]
"""

import argparse
import asyncio

from mcp.server.fastmcp import Context, FastMCP

parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int, default=8000)
parser.add_argument(
    "--stateless", action="store_true", help="keep no memory between requests"
)
parser.add_argument(
    "--json", action="store_true", help="send one final answer, no live stream"
)
options = parser.parse_args()

mcp = FastMCP(
    "HttpDemo",
    host="127.0.0.1",
    port=options.port,
    stateless_http=options.stateless,
    json_response=options.json,
    log_level="ERROR",
)


@mcp.tool()
async def add(a: int, b: int, ctx: Context) -> int:
    """Add two numbers, sending logs and progress along the way."""
    await ctx.info("Adding...")
    await ctx.report_progress(50, 100)
    await asyncio.sleep(0.2)
    return a + b


@mcp.tool()
async def ask_client_for_roots(ctx: Context) -> int:
    """Ask the client a question back, and count the folders in its answer."""
    result = await asyncio.wait_for(ctx.session.list_roots(), timeout=3)
    return len(result.roots)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
