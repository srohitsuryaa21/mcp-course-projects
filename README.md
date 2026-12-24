<img src="demo/logo.svg" width="76" height="76" alt="">

# MCP course projects

**[Try the live demo](https://srohitsuryaa21.github.io/mcp-course-projects/)**

Hands-on work for Anthropic's two Model Context Protocol (MCP) courses. MCP is a standard way to connect AI apps like Claude to outside tools and data.

| Course | Certificate | Project |
|---|---|---|
| [Introduction to Model Context Protocol](https://academy.claude.com/courses/introduction-to-model-context-protocol) | [Verify](https://academy.claude.com/verify/443a036c830c594c6829f8144a8dbaa6) | [`cli_project`](cli_project): a command-line chat app with its own MCP server and client |
| [Model Context Protocol: Advanced topics](https://academy.claude.com/courses/model-context-protocol-advanced-topics) | [Verify](https://academy.claude.com/verify/bb732a16d4142776a2b9644abcf6f004) | [`advanced_demos`](advanced_demos): five small demos, one for each topic |

## Run it

You need [uv](https://docs.astral.sh/uv/) and an Anthropic API key.

```bash
git clone https://github.com/srohitsuryaa21/mcp-course-projects.git
cd mcp-course-projects/cli_project
cp .env.example .env    # then add your API key to .env
uv run main.py
```

Try these in the chat:

```
> What does @report.pdf say?
> /summarize plan.md
> /format spec.txt
```

## Project 1: document chat

How it was built, step by step:

1. **Tools** in [`mcp_server.py`](cli_project/mcp_server.py): `read_doc_contents` and `edit_document`. Claude decides when to use them.
2. **Resources**: a list of documents and the contents of each one. The app fetches them when you type `@document`.
3. **Prompts**: `format` and `summarize`. The user starts them by typing `/command`.
4. **Client** in [`mcp_client.py`](cli_project/mcp_client.py): connects to the server, lists and calls tools, and reads resources and prompts.
5. **Chat loop** in [`core/chat.py`](cli_project/core/chat.py): sends the question to Claude, runs any tool it asks for, returns the result, and repeats until Claude answers.

Beyond the course version: added the `summarize` prompt, fixed several crashes and an `@mention` bug, and added tests.

## Project 2: advanced topics

| Topic | What the demo shows |
|---|---|
| [Sampling](advanced_demos/sampling) | A server asks the client to call Claude for it |
| [Notifications](advanced_demos/notifications) | A slow tool sends logs and progress |
| [Roots](advanced_demos/roots) | A server reads only the folders the client approved |
| [JSON messages over stdio](advanced_demos/raw_messages) | The real messages between client and server |
| [StreamableHTTP](advanced_demos/http_transport) | What works in normal, stateless and JSON modes |

Commands for each demo are in [its README](advanced_demos/README.md).

The MCP specification of 2026-07-28 deprecated sampling, roots and logging. They are here because the course teaches them.

## Tests

No API key needed:

```bash
cd cli_project && uv run python -m unittest discover tests
cd ../advanced_demos && uv run python -m unittest test_demos
```

## Credits

`cli_project` is based on the project files from Anthropic's course. The advanced demos were written separately and are not Anthropic's course files. Built with help from [Claude Code](https://claude.com/claude-code).
