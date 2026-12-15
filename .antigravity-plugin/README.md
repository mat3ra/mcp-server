# Mat3ra

Create, modify, and delete materials, workflows, and simulation jobs on the [Mat3ra](https://mat3ra.com) platform directly from Antigravity; submitting a job uses platform credits.

## What's Included

- **Hosted Mat3ra MCP server (`platform`)**: Connects to `https://mcp.mat3ra.com/mcp` with browser-based OAuth sign-in — nothing runs on your machine for MCP calls. Search and read runnable `mat3ra-notebooks` examples (`made`, `wode`, `api-client`) and manage materials, bank entries, workflows, jobs, files, properties, charges, projects, and clusters.
- **Submission confirmation hook (`confirm-job-submission`)**: Always prompts for explicit confirmation before `jobs_submit` runs, since submitting starts a run charged to your platform credits.

## Prerequisites

- A [Mat3ra](https://platform.mat3ra.com) account (not required to search or read examples).
- Optional: [uv](https://docs.astral.sh/uv/getting-started/installation/) if you ask Antigravity to execute local Python example scripts with `mat3ra-made` or `mat3ra-api-client`.

## First Use

1. **Connect your account:** Ask `"List my Mat3ra projects"`. The first tool that needs your account opens the Mat3ra OAuth sign-in page in your browser. A sign-in lasts 12 hours; `mcp.mat3ra.com` passes calls to the platform with your token and stores neither.
2. **Run a calculation:** Ask `"Create a Quantum ESPRESSO total-energy job for silicon"`. Read-only tools run without interrupting; mutating tools declare write annotations, and `jobs_submit` always prompts for explicit confirmation before starting a run.
3. **Build structures in Python:** Ask `"Build a Si(001) slab in Python with mat3ra-made"`. Antigravity searches the `mat3ra-notebooks` examples first (no sign-in needed) so scripts use current Mat3ra APIs.

## Tools

| Tool | Description |
| :--- | :--- |
| `search_examples(query)` | Search `mat3ra-notebooks` examples (structures, interfaces, defects, workflows, API patterns). No sign-in required. |
| `read_examples(path="")` | Read an example notebook as Markdown, or list folders and `mat3ra-*` package versions. No sign-in required. |
| `materials_*`, `bank_materials_*` | List, inspect, copy, create, update, delete, import, and organize materials and Bank entries. |
| `workflows_*`, `bank_workflows_*` | List, inspect, copy, create, and update workflows and curated Bank workflows. |
| `jobs_*` | Build compute configs, create jobs by IDs, inspect summaries and output files, update settings, terminate, and submit *(always prompts for confirmation)*. |
| `properties_*`, `charges_*`, `projects_*`, `clusters_*` | List and read computed job properties, charges, projects, and available compute clusters. |

## Documentation

- [Mat3ra MCP Server Documentation](https://docs.mat3ra.com/developers/mcp-server/overview/)
- [Source Repository](https://github.com/mat3ra/mcp-server)
