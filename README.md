# mat3ra-mcp-server

MCP server for the Mat3ra platform.

## Install

```bash
pip install mat3ra-mcp-server
```

Or from a checkout of this repository, `pip install .`.

The example files `search_examples` and `read_examples` serve come from the `mat3ra-notebooks` package, installed
with the server. Agents run example code with [uv](https://docs.astral.sh/uv/getting-started/installation/), which
fetches Python 3.11 and the packages itself.

## Run

```bash
python -m mat3ra.mcp_server
```

The server speaks MCP over stdio. In an MCP client configuration, e.g. `.mcp.json`:

```json
{
    "mcpServers": {
        "mat3ra": { "command": "python", "args": ["-m", "mat3ra.mcp_server"] }
    }
}
```

## Connect from Claude Code

```bash
claude mcp add mat3ra -- python -m mat3ra.mcp_server
```

## OpenAI plugin for ChatGPT and Codex

The repository is an [Agent Plugins](https://developers.openai.com/plugins) package. It starts the latest
`mat3ra-mcp-server` from PyPI with `uvx` and includes a `run-calculation` skill that signs in, prepares a job, shows
its settings, asks before the paid submission, monitors it, and reads its results. Install
[uv](https://docs.astral.sh/uv/getting-started/installation/) first.

In Codex, add the Mat3ra marketplace and install the plugin:

```bash
codex plugin marketplace add mat3ra/mcp-server
codex plugin add mat3ra@mat3ra
```

In the ChatGPT desktop app, add the same marketplace, open the Plugins Directory, choose the `mat3ra` source, and
install `mat3ra`. Start a new conversation after installation so the tools and skill are loaded.

Ask, for example, "Run a Quantum ESPRESSO total-energy calculation for silicon." On first use, the plugin opens the
Mat3ra device sign-in. It creates the job without submitting it, shows the material, workflow, and compute settings,
and waits for confirmation before starting the paid run.

This package uses a local stdio MCP server and therefore runs in ChatGPT desktop and Codex sessions with a local
executor, not in web-only sessions.

## Claude Code plugin

The plugin `mat3ra` runs the latest `mat3ra-mcp-server` from PyPI with `uvx` and asks before each `submit_job`,
since submitting starts a paid run. It needs [uv](https://docs.astral.sh/uv/getting-started/installation/) on the
machine Claude runs on.

```bash
claude plugin marketplace add mat3ra/mcp-server
claude plugin install mat3ra@mat3ra
```

In Cowork, add the marketplace `mat3ra/mcp-server` in the plugin settings and install `mat3ra` from it; `uv` must be
installed where Cowork runs Claude Code.

First use, in either:

1. "Sign in to Mat3ra." — Claude calls `login` and shows a URL and code; open it, confirm, then tell Claude to
   continue. The login is saved where Claude runs.
2. "Create a Quantum ESPRESSO total-energy job for silicon, then submit it." — Claude creates the job and, before
   submitting, asks you to allow it.

In plain `claude -p` the question becomes a refusal, so `submit_job` does not run without a person.

## Run as a local server

```bash
python -m mat3ra.mcp_server http
```

The server listens at `http://localhost:8000/mcp`, on this machine only; set `FASTMCP_PORT` to use another port.
It acts with the platform login saved on this machine and is for local use.

```bash
claude mcp add --transport http mat3ra http://localhost:8000/mcp
```

Without an MCP client, each tool call is one POST; `curl http://localhost:8000/llms.txt` prints these lines and the call order:

```bash
curl -s http://localhost:8000/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
curl -s http://localhost:8000/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_examples","arguments":{"query":"silicon"}}}'
```

## Hosted server

The server also runs at `https://mcp.mat3ra.com/mcp`. It keeps no login: each request carries its caller's API token, or the access token of a device login as `Authorization: Bearer`, and there is no `login` tool.

```bash
claude mcp add --transport http mat3ra https://mcp.mat3ra.com/mcp --header "X-Account-Id: ACCOUNT_ID" --header "X-Auth-Token: AUTH_TOKEN"
```

Generating the token, deploying the server, and why it signs in this way are in [docs/hosted-service.md](https://github.com/mat3ra/mcp-server/blob/main/docs/hosted-service.md).

## Tools

| Tool | Description |
|---|---|
| `search_examples(query)` | Returns the paths and titles of the example files of `mat3ra-notebooks` whose path or text contains any word of the query, e.g. `Bertoldo vacancy boron nitride`, best match first, a word in the path counting more than one in the text. |
| `read_examples(path="")` | Returns a file's text, or a folder's sub-folders and files; `""` is the root. A file's path is its path in `mat3ra-notebooks`, e.g. `made/create_slab.md` (a notebook, converted to Markdown), and each file is also the resource `mat3ra://<path>`. The root names the versions of the installed `mat3ra-*` packages, `mat3ra-notebooks` among them. |
| `login()` | Signs in with a device login and opens its page in the browser; returns the account name, or the URL and code to confirm, then call again. |
| `materials_list`, `jobs_create_by_ids`, … | One tool per API client operation in `mat3ra.api_client.mcp.OPERATIONS`, named `<endpoint>_<method>`, with the method's arguments and docstring: materials, bank materials and workflows, workflows, jobs, sets, properties, charges, projects, clusters. |
