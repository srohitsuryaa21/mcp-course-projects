"""Roots: the client says which folders are OK, and the server must check."""

from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from mcp.server.fastmcp import Context, FastMCP

mcp = FastMCP("RootsDemo", log_level="ERROR")


async def root_folders(ctx: Context) -> list[Path]:
    result = await ctx.session.list_roots()
    return [
        Path(url2pathname(urlparse(str(root.uri)).path)).resolve()
        for root in result.roots
    ]


async def allowed_path(path: str, ctx: Context) -> Path:
    """MCP does not enforce roots for us. This check is what keeps files safe."""
    # resolve() first, so "allowed/../secret" cannot sneak past the check.
    requested = Path(path).resolve()
    if not any(requested.is_relative_to(root) for root in await root_folders(ctx)):
        raise ValueError(f"Not allowed: {path} is outside the approved folders")
    return requested


@mcp.tool()
async def list_roots(ctx: Context) -> list[str]:
    """List the folders this server may use."""
    return [str(folder) for folder in await root_folders(ctx)]


@mcp.tool()
async def read_dir(path: str, ctx: Context) -> list[str]:
    """List the files in a folder."""
    folder = await allowed_path(path, ctx)
    return sorted(entry.name for entry in folder.iterdir())


@mcp.tool()
async def read_file(path: str, ctx: Context) -> str:
    """Read a text file."""
    return (await allowed_path(path, ctx)).read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run(transport="stdio")
