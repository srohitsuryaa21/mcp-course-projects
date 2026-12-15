"""See the actual JSON messages, with no MCP library on the client side.

Over stdio the client starts the server as a program, writes one JSON message per
line to its standard input, and reads one JSON message per line from its output.

Run:  uv run raw_messages/show_messages.py
"""

import json
import subprocess
import sys
from pathlib import Path

SERVER = Path(__file__).resolve().parent.parent / "notifications" / "server.py"


def talk() -> list[tuple[str, dict]]:
    """Hold a whole conversation; return every (direction, message) in order."""
    transcript = []
    process = subprocess.Popen(
        [sys.executable, str(SERVER)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        encoding="utf-8",
    )

    def send(message: dict):
        transcript.append(("client -> server", message))
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()

    def read_until_result(request_id: int):
        for line in process.stdout:
            message = json.loads(line)
            transcript.append(("server -> client", message))
            if message.get("id") == request_id:
                return
        raise RuntimeError("The server stopped before answering")

    try:
        # 1-3. The handshake: request, result, then a "thanks, ready" notification.
        send(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "raw-demo", "version": "1.0"},
                },
            }
        )
        read_until_result(1)
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})

        # 4. A tool call. The progressToken is how we ask for progress updates.
        send(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "add",
                    "arguments": {"a": 1, "b": 3},
                    "_meta": {"progressToken": "my-call"},
                },
            }
        )
        read_until_result(2)
    finally:
        process.stdin.close()
        process.wait(timeout=10)
        process.stdout.close()
    return transcript


def kind(message: dict) -> str:
    if "method" not in message:
        return "RESULT: answers the request with the same id"
    if "id" in message:
        return "REQUEST: has an id, so it expects an answer"
    return "NOTIFICATION: no id, so nobody answers it"


if __name__ == "__main__":
    for direction, message in talk():
        print(f"\n{direction}   [{kind(message)}]")
        print(json.dumps(message, indent=2))
