# MCP advanced topics: small demos

One folder per topic from the "Model Context Protocol: Advanced Topics" course.
These were written from scratch for practice. They are not Anthropic's course files.

Run these from this folder:

| Topic | Command |
|---|---|
| Sampling | `uv run sampling/client.py --offline` (drop `--offline` to use real Claude) |
| Logs and progress | `uv run notifications/client.py` |
| Roots | `uv run roots/client.py` |
| JSON messages over stdio | `uv run raw_messages/show_messages.py` |
| StreamableHTTP modes | `uv run http_transport/compare_modes.py` |
| All tests | `uv run python -m unittest test_demos` |

Only real sampling needs an API key. It reads the key and model from `../cli_project/.env`.

## What changed after the course

The MCP specification of 2026-07-28 deprecated sampling, roots and logging. It also removed
the `initialize` handshake and HTTP sessions, so every server is stateless. These demos use
version 1.x of the Python library, which still works the way the course teaches.

See https://modelcontextprotocol.io/specification/2026-07-28/changelog
