# mat3ra-mcp-server

MCP server for the Mat3ra platform.

## Install

```bash
pip install .
```

The example files `search_examples` and `read_examples` serve come from the `mat3ra-notebooks` package, installed
with the server.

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

Generating the token, deploying the server, and why it signs in this way are in [docs/hosted-service.md](docs/hosted-service.md).

## Tools

| Tool | Description |
|---|---|
| `search_examples(query)` | Returns the paths and titles of the example files of `mat3ra-notebooks` whose path or text contains any word of the query, e.g. `Bertoldo vacancy boron nitride`, best match first, a word in the path counting more than one in the text. |
| `read_examples(path="")` | Returns a file's text, or a folder's sub-folders and files; `""` is the root. A file's path is its path in `mat3ra-notebooks`, e.g. `made/create_slab.md` (a notebook, converted to Markdown), and each file is also the resource `mat3ra://<path>`. The root names the versions of the installed `mat3ra-*` packages, `mat3ra-notebooks` among them. |
| `login()` | Signs in with a device login and opens its page in the browser; returns the account name, or the URL and code to confirm, then call again. |
| `materials_list`, `jobs_create_by_ids`, … | One tool per API client operation in `mat3ra.api_client.mcp.OPERATIONS`, named `<endpoint>_<method>`, with the method's arguments and docstring: materials, bank materials and workflows, workflows, jobs, sets, properties, charges, projects, clusters. |
