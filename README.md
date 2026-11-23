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

## Tools

| Tool | Description |
|---|---|
| `login()` | Signs in with a device login; returns the account name, or a URL and code to confirm, then call again. |
| `get_material(query)` | Returns the Standata material whose name, filename, id, formula or common name is the query, e.g. `nickel` or `GaAs`. |
| `save_material(query)` | Saves the Standata material `get_material(query)` returns to the signed-in account, reusing an identical material; returns the `material_id` `create_job` takes, its name and page URL. |
| `create_job(material_ids, workflow_name, job_name, cluster_name="", queue_name="D", processors_per_node=1)` | Creates an unsubmitted job from account materials and a Standata workflow, on the account's first cluster unless one is named; returns its id, name and page URL. |
| `submit_job(job_id)` | Submits the job to its cluster queue. |
| `job_status(job_id)` | Returns the job's status and compute errors. |
| `get_property(job_id, property_name)` | Returns the job's stored data for the property, e.g. value and units. |
