"""Run:  uv run sampling/client.py            (real Claude, needs an API key)
        uv run sampling/client.py --offline  (canned answer, no key needed)
"""

import asyncio
import os
import sys
from pathlib import Path

from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CreateMessageRequestParams, CreateMessageResult, TextContent

HERE = Path(__file__).resolve().parent
TEXT = (
    "MCP lets an AI app use tools from many servers through one shared language. "
    "The server offers tools, resources and prompts, and the client connects to it."
)


def reply(text: str, model: str) -> CreateMessageResult:
    return CreateMessageResult(
        role="assistant",
        model=model,
        content=TextContent(type="text", text=text),
    )


async def ask_claude(context, params: CreateMessageRequestParams):
    """The server asked us to think, so the CLIENT calls Claude and pays for it."""
    print("   [client] the server asked me to call Claude")
    model = os.environ["CLAUDE_MODEL"]
    request = {
        "model": model,
        "max_tokens": params.maxTokens,
        "messages": [
            {"role": m.role, "content": m.content.text} for m in params.messages
        ],
    }
    if params.systemPrompt:
        request["system"] = params.systemPrompt
    message = await AsyncAnthropic().messages.create(**request)
    return reply(
        "".join(b.text for b in message.content if b.type == "text"), message.model
    )


async def canned_answer(context, params: CreateMessageRequestParams):
    print("   [client] the server asked me to call Claude (offline: canned answer)")
    return reply("(canned) MCP is one shared language for AI tools.", "offline")


async def run(sampling_callback) -> str:
    server = StdioServerParameters(
        command=sys.executable, args=[str(HERE / "server.py")]
    )
    async with stdio_client(server) as (read, write):
        async with ClientSession(
            read, write, sampling_callback=sampling_callback
        ) as session:
            await session.initialize()
            result = await session.call_tool(
                "summarize", {"text_to_summarize": TEXT}
            )
            answer = result.content[0].text
            if result.isError:
                raise RuntimeError(answer)
            return answer


if __name__ == "__main__":
    offline = "--offline" in sys.argv
    # Share the API key and model already set up for the beginner project.
    load_dotenv(HERE.parent.parent / "cli_project" / ".env")
    if not offline and not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("No ANTHROPIC_API_KEY in cli_project/.env. Try --offline instead.")
    print("Summary:", asyncio.run(run(canned_answer if offline else ask_claude)))
