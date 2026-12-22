# mat3ra-mcp-server

MCP server for the Mat3ra platform and the `mat3ra` plugins for Claude, Codex and ChatGPT.

## 1. What it can do in your account

The server acts on the Mat3ra account you sign in with. Its tools can:

- **Read**: list and get materials, workflows, jobs, projects and clusters; read a job's files, properties and charge;
  search the Mat3ra bank and the worked examples.
- **Create**: create, copy and import materials and workflows; create jobs and sets.
- **Change**: update materials, workflows and jobs; move materials and jobs into sets; terminate a running job.
- **Delete**: delete a material. Deleting is permanent.
- **Spend credits**: submit a job, which starts a run charged to your account's platform credits. Credits may be
  purchased or granted, so a run does not always cost money.

Every tool says whether it only reads or can change something, so a client such as Claude can ask you before running
those that create, copy, import, change, delete, submit or terminate, and run the ones that only read without asking.

## 2. Install

```bash
pip install mat3ra-mcp-server
```

Or from a checkout of this repository, `pip install .`.

The example files `search_examples` and `read_examples` serve come from the `mat3ra-notebooks` package, installed
with the server. Agents run example code with [uv](https://docs.astral.sh/uv/getting-started/installation/), which
fetches Python 3.11 and the packages itself.

## 3. Run

```bash
python -m mat3ra.mcp_server
```

The server speaks MCP over stdio. In an MCP client's configuration of its servers:

```json
{
    "mcpServers": {
        "mat3ra": { "command": "python", "args": ["-m", "mat3ra.mcp_server"] }
    }
}
```

## 4. Plugins

Both plugins connect to the hosted server in [.mcp.json](.mcp.json) and share the
[calculation skill](skills/run-calculation/SKILL.md).

### 4.1. Claude (Anthropic)

The plugin `mat3ra` connects Claude to the hosted server at `https://mcp.mat3ra.com/mcp`. There is nothing to install
besides the plugin. Through it Claude can read, create, change and delete entities in your Mat3ra account and submit
jobs that use its credits, as listed under [What it can do in your account](#1-what-it-can-do-in-your-account).

```bash
claude plugin marketplace add mat3ra/mcp-server
claude plugin install mat3ra@mat3ra
```

In Cowork and in the Claude apps, add the marketplace `mat3ra/mcp-server` in the plugin settings, install `mat3ra`
from it, and connect its connector.

First use: ask "List my Mat3ra projects." The first tool that needs your account asks you to connect, and the Mat3ra
sign-in page opens in your browser. A sign-in lasts 12 hours. Finding examples needs no sign-in.

`plugins/claude` holds only the hook. The plugin adds its own question before `jobs_submit`, since submitting spends
credits, and that one is asked even where you have allowed the tool. In plain `claude -p` it becomes a refusal, so a
job is not submitted without a person.

The plugin runs nothing on your machine except the hook that prints that question. Tool calls go to `mcp.mat3ra.com`,
which passes them to the platform with your sign-in and stores neither.

The Claude apps and Cowork sign in as the platform's OIDC client `claude`. Claude Code names itself by its own
metadata document, which the platform accepts (app settings, `oidc.clientIdMetadataDocumentUrls`).

Without the plugin, Claude Code can start the local server itself:

```bash
claude mcp add mat3ra -- python -m mat3ra.mcp_server
```

### 4.2. Codex and ChatGPT (OpenAI)

The plugin can [read and change your Mat3ra account](#1-what-it-can-do-in-your-account), including submitting
jobs that use platform credits. To install it in Codex, run both commands.

```bash
codex plugin marketplace add mat3ra/mcp-server
codex plugin add mat3ra@mat3ra
```

For ChatGPT desktop, run just the first command, restart the app and install `mat3ra` from the Mat3ra
source in the Plugins Directory.

In a new chat, ask "Find the dielectric tensor example for silicon." Examples are public. When you ask
to list your projects or create a job, follow the prompt to sign in to Mat3ra.

Try "Run a dielectric tensor and optical spectra calculation for bulk silicon." The calculation skill
shows the job link and compute settings and asks in chat before using credits. Approve to submit and
monitor the job, or decline to leave it unsubmitted.

## 5. Run as a local server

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

## 6. Hosted server

The server also runs at `https://mcp.mat3ra.com/mcp`. It keeps no login: each request carries its caller's API token, or the access token of a device login as `Authorization: Bearer`, and there is no `login` tool. It also gives a client no command for running example code: that command is for your own machine, and only the local server gives it.

```bash
claude mcp add --transport http mat3ra https://mcp.mat3ra.com/mcp --header "X-Account-Id: ACCOUNT_ID" --header "X-Auth-Token: AUTH_TOKEN"
```

Generating the token, deploying the server, and why it signs in this way are in [docs/hosted-service.md](https://github.com/mat3ra/mcp-server/blob/main/docs/hosted-service.md).

## 7. Tools

| Tool | Description |
|---|---|
| `search_examples(query)` | Returns the paths and titles of the example files of `mat3ra-notebooks` whose path or text contains any word of the query, e.g. `Bertoldo vacancy boron nitride`, best match first, a word in the path counting more than one in the text. |
| `read_examples(path="")` | Returns a file's text, or a folder's sub-folders and files; `""` is the root. A file's path is its path in `mat3ra-notebooks`, e.g. `made/create_slab.md` (a notebook, converted to Markdown), and each file is also the resource `mat3ra://<path>`. The root names the versions of the installed `mat3ra-*` packages, `mat3ra-notebooks` among them. |
| `login()` | Signs in with a device login and opens its page in the browser; returns the account name, or the URL and code to confirm, then call again. |
| `materials_list`, `jobs_create_by_ids`, … | One tool per API client operation in `mat3ra.api_client.mcp.OPERATIONS`, named `<endpoint>_<method>`, with the method's arguments and docstring: materials, bank materials and workflows, workflows, jobs, sets, properties, charges, projects, clusters. |
