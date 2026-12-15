"""Tests for the beginner project. No API key needed.

They start the real mcp_server.py and talk to it through the real MCPClient.
Only Claude itself is replaced, by a scripted stand-in.

Run from the cli_project folder:  uv run python -m unittest discover tests -v
"""

import contextlib
import io
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from anthropic.types import Message, TextBlock, ToolUseBlock, Usage  # noqa: E402
from prompt_toolkit.application import create_app_session  # noqa: E402
from prompt_toolkit.completion import CompleteEvent  # noqa: E402
from prompt_toolkit.document import Document  # noqa: E402
from prompt_toolkit.input import create_pipe_input  # noqa: E402
from prompt_toolkit.output import DummyOutput  # noqa: E402

from core.claude import Claude  # noqa: E402
from core.cli import CliApp, UnifiedCompleter  # noqa: E402
from core.cli_chat import CliChat  # noqa: E402
from core.tools import ToolManager  # noqa: E402
from mcp_client import MCPClient  # noqa: E402


def connect() -> MCPClient:
    return MCPClient(command=sys.executable, args=["mcp_server.py"])


def claude_message(*content, stop_reason="end_turn") -> Message:
    return Message(
        id="msg_test",
        type="message",
        role="assistant",
        model="scripted",
        content=list(content),
        stop_reason=stop_reason,
        usage=Usage(input_tokens=0, output_tokens=0),
    )


class ScriptedClaude(Claude):
    """Returns prepared replies and records what it was sent."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def chat(self, messages, tools=None, **kwargs):
        self.calls.append({"messages": list(messages), "tools": tools})
        return self.replies.pop(0)


def text_of(result) -> str:
    return "".join(item.text for item in result.content)


class ServerAndClient(unittest.IsolatedAsyncioTestCase):
    async def test_lists_tools_and_prompts(self):
        async with connect() as client:
            tools = {t.name for t in await client.list_tools()}
            prompts = {p.name for p in await client.list_prompts()}
        self.assertEqual(tools, {"read_doc_contents", "edit_document"})
        self.assertEqual(prompts, {"format", "summarize"})

    async def test_resources(self):
        async with connect() as client:
            ids = await client.read_resource("docs://documents")
            plan = await client.read_resource("docs://documents/plan.md")
        self.assertIn("plan.md", ids)
        self.assertEqual(len(ids), 6)
        self.assertIn("implementation", plan)

    async def test_edit_changes_the_document(self):
        async with connect() as client:
            edited = await client.call_tool(
                "edit_document",
                {"doc_id": "report.pdf", "old_str": "20m", "new_str": "25m"},
            )
            after = await client.call_tool(
                "read_doc_contents", {"doc_id": "report.pdf"}
            )
        self.assertFalse(edited.isError)
        self.assertIn("25m", text_of(after))

    async def test_edit_reports_text_that_is_not_there(self):
        async with connect() as client:
            result = await client.call_tool(
                "edit_document",
                {"doc_id": "report.pdf", "old_str": "zzz", "new_str": "y"},
            )
        self.assertTrue(result.isError)

    async def test_unknown_document_is_an_error(self):
        async with connect() as client:
            result = await client.call_tool(
                "read_doc_contents", {"doc_id": "nope.md"}
            )
        self.assertTrue(result.isError)

    async def test_prompts_mention_the_document(self):
        async with connect() as client:
            for name in ("format", "summarize"):
                messages = await client.get_prompt(name, {"doc_id": "plan.md"})
                self.assertIn("plan.md", messages[0].content.text)


class ChatLoop(unittest.IsolatedAsyncioTestCase):
    async def test_full_tool_loop(self):
        claude = ScriptedClaude(
            [
                claude_message(
                    ToolUseBlock(
                        id="t1",
                        type="tool_use",
                        name="read_doc_contents",
                        input={"doc_id": "report.pdf"},
                    ),
                    stop_reason="tool_use",
                ),
                claude_message(TextBlock(type="text", text="It is 20m tall.")),
            ]
        )
        async with connect() as client:
            chat = CliChat(client, {"doc_client": client}, claude)
            answer = await chat.run("How tall is the tower?")

        self.assertEqual(answer, "It is 20m tall.")
        tool_result = claude.calls[1]["messages"][-1]["content"][0]
        self.assertEqual(tool_result["tool_use_id"], "t1")
        self.assertFalse(tool_result["is_error"])
        self.assertIn("20m condenser tower", tool_result["content"])

    async def test_at_mention_puts_document_in_the_question(self):
        claude = ScriptedClaude([claude_message(TextBlock(type="text", text="ok"))])
        async with connect() as client:
            chat = CliChat(client, {"doc_client": client}, claude)
            await chat.run("Explain @deposition.md")
        self.assertIn("Angela Smith", claude.calls[0]["messages"][0]["content"])

    async def test_at_mention_followed_by_punctuation(self):
        claude = ScriptedClaude([claude_message(TextBlock(type="text", text="ok"))])
        async with connect() as client:
            chat = CliChat(client, {"doc_client": client}, claude)
            await chat.run("Who testified in @deposition.md?")
        self.assertIn("Angela Smith", claude.calls[0]["messages"][0]["content"])

    async def test_summarize_command(self):
        claude = ScriptedClaude([claude_message(TextBlock(type="text", text="ok"))])
        async with connect() as client:
            chat = CliChat(client, {"doc_client": client}, claude)
            await chat.run("/summarize plan.md")
        self.assertIn("plan.md", claude.calls[0]["messages"][0]["content"])

    async def test_command_without_document_explains_itself(self):
        async with connect() as client:
            chat = CliChat(client, {"doc_client": client}, ScriptedClaude([]))
            with self.assertRaisesRegex(ValueError, "Usage: /format"):
                await chat.run("/format")

    async def test_crashing_tool_is_reported_to_claude(self):
        class BrokenClient:
            async def list_tools(self):
                return [SimpleNamespace(name="boom")]

            async def call_tool(self, name, tool_input):
                raise RuntimeError("connection lost")

        request = claude_message(
            ToolUseBlock(id="t1", type="tool_use", name="boom", input={}),
            stop_reason="tool_use",
        )
        [result] = await ToolManager.execute_tool_requests(
            {"broken": BrokenClient()}, request
        )
        self.assertTrue(result["is_error"])
        self.assertIn("connection lost", result["content"])


class ChatScreen(unittest.IsolatedAsyncioTestCase):
    async def test_bad_command_does_not_end_the_chat(self):
        claude = ScriptedClaude(
            [claude_message(TextBlock(type="text", text="Still here!"))]
        )
        screen = io.StringIO()
        with create_pipe_input() as keyboard:
            with create_app_session(input=keyboard, output=DummyOutput()):
                async with connect() as client:
                    app = CliApp(CliChat(client, {"doc_client": client}, claude))
                    await app.initialize()
                    # A bad command, then a question, then Ctrl+D to leave.
                    keyboard.send_text("/format\rhello\r\x04")
                    with contextlib.redirect_stdout(screen):
                        await app.run()
        self.assertIn("Usage: /format", screen.getvalue())
        self.assertIn("Still here!", screen.getvalue())


class Completion(unittest.TestCase):
    def complete(self, text, docs):
        completer = UnifiedCompleter()
        completer.update_resources(docs)
        completer.update_prompts([SimpleNamespace(name="format", description="")])
        return [
            c.text
            for c in completer.get_completions(Document(text), CompleteEvent())
        ]

    def test_half_typed_document_after_a_command(self):
        self.assertEqual(
            self.complete("/format pl", ["plan.md", "guide.md"]), ["plan.md"]
        )

    def test_at_mention(self):
        self.assertEqual(
            self.complete("read @gu", ["plan.md", "guide.md"]), ["guide.md"]
        )


if __name__ == "__main__":
    unittest.main()
