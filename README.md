# mat3ra-mcp-server

MCP server for the Mat3ra platform.

## Install

```bash
pip install .
```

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

Without an MCP client, each tool call is one POST; `curl http://localhost:8000/` prints these lines and the call order:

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
| `search_docs(query)` | Returns the worked examples (notebooks of `mat3ra-made`, `mat3ra-standata` and `mat3ra-api-client`, and reproductions of published structures and simulations) whose title, text or code contain every word of the query, e.g. `Bertoldo vacancy boron nitride`, title matches first, each with its path, title and first paragraph. |
| `read_doc(path="")` | Returns a folder of the examples with its sub-folders and pages, or a page with its text and code after a line naming its structure or simulation companion; `""` is the root. Each page is also the resource `mat3ra://<path>`. The server reads the examples at start from `other/materials_designer` of api-examples at the commit `MAT3RA_EXAMPLES_COMMIT` names, `main` when unset. |
| `get_script(path, settings={})` | Returns a notebook of the examples as one Python script to run with `python` on the user's computer: a header with the `pip install` line, the run command and the settings used, then the notebook's cells inside `async def main()`, text as comments. `settings`, e.g. `{"MATERIAL_NAME": "Germanium"}`, replace the defaults `read_doc` lists first on a notebook's page; an unknown name or a value of another type is an error. The server runs none of it. |
| `login()` | Signs in with a device login; returns the account name, or a URL and code to confirm, then call again. |
| `get_material(query)` | Returns the Standata material whose name, filename, id, formula or common name is the query, e.g. `nickel` or `GaAs`. |
| `save_material(query)` | Saves the Standata material `get_material(query)` returns to the signed-in account, reusing an identical material; returns the `material_id` `create_job` takes, its name and page URL. |
| `get_workflows(query="", application_name="")` | Returns the name and application of the Standata workflows whose filename contains the query, e.g. `total_energy`, of the application if named, e.g. `espresso`. |
| `create_job(material_ids, workflow_name, job_name, cluster_name="", queue_name="D", processors_per_node=1, application_name="")` | Creates an unsubmitted job from account materials and the Standata workflow with that name, or the only one whose filename contains it, of the application if named, on the account's first cluster unless one is named; returns its id, name and page URL. |
| `submit_job(job_id)` | Submits the job to its cluster queue. |
| `job_status(job_id)` | Returns the job's status and compute errors. |
| `get_property(job_id, property_name)` | Returns the job's stored data for the property, e.g. value and units. |
