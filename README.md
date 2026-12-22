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

The [Mat3ra plugin](plugins/openai) includes the MCP server configuration, the `run-calculation` skill, and
starter prompts for materials simulations. The [Codex marketplace](.agents/plugins/marketplace.json) installs
the local version. It runs the latest `mat3ra-mcp-server` from PyPI with `uvx`.

### Install in Codex or ChatGPT desktop

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and make sure `uvx` is on your PATH.
Register the marketplace with the Codex CLI and install Mat3ra.

```bash
codex plugin marketplace add mat3ra/mcp-server
codex plugin add mat3ra@mat3ra
```

To install through the ChatGPT desktop app, run just the first command, restart the app, open the Plugins
Directory, choose the **Mat3ra** source and select **Install**. Start a new local chat after installing.

Try “Prepare a dielectric tensor and optical spectra calculation for bulk silicon.” Follow the sign-in link
and approve the device in your browser. The skill instructs the assistant to resume automatically, show the
job link and compute settings, and ask in chat before starting a paid run. Decline to leave the job unsubmitted.
On approval, the assistant submits once, monitors the job and reports the results. The confirmation is a skill
instruction. Direct MCP calls bypass this prompt.

### Distribute to a workspace

In **Admin → Plugins → Add → Import marketplace**, enter `https://github.com/mat3ra/mcp-server` as the
source, leave **Path** empty and select the Git ref to distribute. After import, configure access and
installation in the workspace. See [GitHub marketplace sync](https://learn.chatgpt.com/docs/enterprise/plugin-management).
The desktop package requires local execution. Each successful plugin check also produces a
`mat3ra-openai-desktop` ZIP in the GitHub Actions run.

### Prepare a hosted package for ChatGPT on the web

Browser-only sessions need the [hosted server](docs/hosted-service.md). For a directory submission,
register an OpenAI OAuth client with Mat3ra and set `MAT3RA_OPENAI_CLIENT_ID` to its public client ID.
With Python 3.10 or later in a virtual environment, run the following from the repository root.

```bash
mkdir -p dist
curl -fsS https://platform.mat3ra.com/.well-known/oauth-authorization-server -o dist/discovery.json
python plugins/package_hosted_openai.py --client-id "${MAT3RA_OPENAI_CLIENT_ID:?}" \
    --discovery dist/discovery.json --output dist/mat3ra-openai-hosted.zip
```

The builder reuses the listing, icon and skill and replaces the local launcher with
`https://mcp.mat3ra.com/mcp`. Public example tools work anonymously. Account tools use OAuth.
Upload the hosted ZIP through [OpenAI's submission portal](https://developers.openai.com/plugins/deploy/submission),
register the dashboard callback URL with Mat3ra and enter any client secret only in the dashboard.
Verify sign-in and the paid-run prompt before requesting review. Building the ZIP does not publish it.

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
