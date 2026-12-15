"""Sampling: the server has no AI of its own, so it asks the client to think for it."""

from mcp.server.fastmcp import Context, FastMCP
from mcp.types import SamplingMessage, TextContent

mcp = FastMCP("SamplingDemo", log_level="ERROR")


@mcp.tool()
async def summarize(text_to_summarize: str, ctx: Context) -> str:
    """Summarize some text in one sentence."""
    result = await ctx.session.create_message(
        messages=[
            SamplingMessage(
                role="user",
                content=TextContent(
                    type="text",
                    text=f"Summarize this in one sentence:\n{text_to_summarize}",
                ),
            )
        ],
        max_tokens=1000,
        system_prompt="You are a helpful summarizer.",
    )
    if result.content.type != "text":
        raise ValueError("The client did not return text")
    return result.content.text


if __name__ == "__main__":
    mcp.run(transport="stdio")
