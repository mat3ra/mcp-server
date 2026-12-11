# mat3ra-mcp-server

MCP server for the Mat3ra platform.

## Install

```bash
pip install .
```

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
curl -s http://localhost:8000/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_material","arguments":{"query":"nickel"}}}'
```

## Hosted server

The server also runs at `https://mcp.mat3ra.com/mcp`. It keeps no login: each request carries its caller's API token, or the access token of a device login as `Authorization: Bearer`, and there is no `login` tool.

```bash
claude mcp add --transport http mat3ra https://mcp.mat3ra.com/mcp --header "X-Account-Id: ACCOUNT_ID" --header "X-Auth-Token: AUTH_TOKEN"
```

Generating the token, deploying the server, and why it signs in this way are in [docs/hosted-service.md](docs/hosted-service.md).

## Tools

| Tool | Description |
|---|---|
| `search_examples(query)` | Returns the paths and titles of the example files of `mat3ra-notebooks` whose path or text contains any word of the query, e.g. `Bertoldo vacancy boron nitride`, best match first, a word in the path counting more than one in the text. |
| `read_examples(path="")` | Returns a file's text, or a folder's sub-folders and files; `""` is the root. A file's path is its path in `mat3ra-notebooks`, e.g. `made/create_slab.md` (a notebook, converted to Markdown), and each file is also the resource `mat3ra://<path>`. The root names the versions of the installed `mat3ra-*` packages, `mat3ra-notebooks` among them. |
| `login()` | Signs in with a device login; returns the account name, or a URL and code to confirm, then call again. |
| `get_material(query)` | Returns the Standata material whose name, filename, id, formula or common name is the query, e.g. `nickel` or `GaAs`. |
| `save_material(query)` | Saves the Standata material `get_material(query)` returns to the signed-in account, reusing an identical material; returns the `material_id` `create_job` takes, its name and page URL. |
| `get_workflows(query="", application_name="")` | Returns the name and application of the Standata workflows whose filename contains the query, e.g. `total_energy`, of the application if named, e.g. `espresso`. |
| `create_job(material_ids, workflow_name, job_name, cluster_name="", queue_name="D", processors_per_node=1, application_name="")` | Creates an unsubmitted job from account materials and the Standata workflow with that name, or the only one whose filename contains it, of the application if named, on the account's first cluster unless one is named; returns its id, name and page URL. |
| `submit_job(job_id)` | Submits the job to its cluster queue. |
| `job_status(job_id)` | Returns the job's status and compute errors. |
| `get_property(job_id, property_name)` | Returns the job's stored data for the property, e.g. value and units. |
