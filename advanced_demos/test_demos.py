"""Tests for every demo. No API key needed.

Run from the advanced_demos folder:  uv run python -m unittest test_demos -v
"""

import importlib.util
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load(relative_path: str):
    name = relative_path.replace("/", "_").removesuffix(".py")
    spec = importlib.util.spec_from_file_location(name, HERE / relative_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Sampling(unittest.IsolatedAsyncioTestCase):
    async def test_server_gets_the_clients_answer(self):
        client = load("sampling/client.py")
        self.assertIn("(canned)", await client.run(client.canned_answer))

    async def test_request_sent_to_claude(self):
        client = load("sampling/client.py")
        sent = {}

        class FakeAnthropic:
            def __init__(self):
                self.messages = self

            async def create(self, **request):
                sent.update(request)
                block = SimpleNamespace(type="text", text="A summary.")
                return SimpleNamespace(content=[block], model=request["model"])

        with (
            patch.object(client, "AsyncAnthropic", FakeAnthropic),
            patch.dict(os.environ, {"CLAUDE_MODEL": "test-model"}),
        ):
            self.assertEqual(await client.run(client.ask_claude), "A summary.")
        self.assertEqual(sent["model"], "test-model")
        self.assertEqual(sent["system"], "You are a helpful summarizer.")
        self.assertIn(client.TEXT, sent["messages"][0]["content"])


class Notifications(unittest.IsolatedAsyncioTestCase):
    async def test_logs_and_progress_arrive(self):
        logs, progress = [], []

        async def on_log(params):
            logs.append(params.data)

        async def on_progress(done, total, message):
            progress.append((done, total))

        answer = await load("notifications/client.py").run(on_log, on_progress)
        self.assertEqual(answer, "4")
        self.assertEqual(logs, ["Preparing to add...", "OK, adding..."])
        self.assertEqual(progress, [(20, 100), (80, 100)])


class Roots(unittest.IsolatedAsyncioTestCase):
    async def test_only_the_approved_folder_is_readable(self):
        client = load("roots/client.py")
        allowed = client.FILES / "allowed"
        cases = [
            (allowed / "hello.txt", False),
            (client.FILES / "secret" / "diary.txt", True),
            (f"{allowed}/../secret/diary.txt", True),
            (f"{allowed}-evil/file.txt", True),
        ]
        async with client.connect() as session:
            for path, blocked in cases:
                with self.subTest(path=str(path)):
                    result = await session.call_tool("read_file", {"path": str(path)})
                    self.assertEqual(result.isError, blocked)
                    if blocked:
                        self.assertIn("Not allowed", result.content[0].text)


class RawMessages(unittest.TestCase):
    def test_conversation(self):
        transcript = load("raw_messages/show_messages.py").talk()
        methods = [m.get("method", "result") for _, m in transcript]
        self.assertEqual(
            methods[:4],
            ["initialize", "result", "notifications/initialized", "tools/call"],
        )
        self.assertEqual(transcript[-1][1]["result"]["content"][0]["text"], "4")


class HttpTransport(unittest.TestCase):
    def test_what_each_mode_supports(self):
        demo = load("http_transport/compare_modes.py")
        # flags: (session id, logs, progress, server can ask client)
        expected = {
            (): (True, True, True, True),
            ("--stateless",): (False, True, True, False),
            ("--json",): (True, False, False, True),
            ("--stateless", "--json"): (False, False, False, False),
        }
        for flags, features in expected.items():
            with self.subTest(flags=flags):
                answer, *got = demo.run_mode(list(flags)).values()
                self.assertEqual(answer, "4")
                self.assertEqual(tuple(got), features)


if __name__ == "__main__":
    unittest.main()
