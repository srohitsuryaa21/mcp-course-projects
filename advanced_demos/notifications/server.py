"""Notifications: a slow tool tells you how it is getting on while it works."""

import asyncio

from mcp.server.fastmcp import Context, FastMCP

mcp = FastMCP("NotificationsDemo", log_level="ERROR")


@mcp.tool()
async def add(a: int, b: int, ctx: Context) -> int:
    """Add two numbers, slowly."""
    await ctx.info("Preparing to add...")
    await ctx.report_progress(20, 100)

    await asyncio.sleep(0.5)

    await ctx.info("OK, adding...")
    await ctx.report_progress(80, 100)

    return a + b


if __name__ == "__main__":
    mcp.run(transport="stdio")
