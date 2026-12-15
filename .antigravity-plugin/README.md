# Mat3ra

Run computational materials science simulations and structure-building workflows on the [Mat3ra](https://mat3ra.com) platform directly from Antigravity.

## What's Included

- **Mat3ra MCP server (`mat3ra`)**: Search and read runnable `mat3ra-notebooks` examples (`made`, `wode`, `api-client`), sign in via Mat3ra device login, and manage materials, bank entries, workflows, jobs, files, properties, charges, projects, and clusters through the generated `mat3ra-api-client` tools.
- **Submission confirmation hook (`confirm-job-submission`)**: Always prompts for explicit confirmation before `jobs_submit` runs so paid cluster jobs are never submitted accidentally.

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) on `PATH` (used to run the latest `mat3ra-mcp-server` package from PyPI and to run local Python example scripts).
- A [Mat3ra](https://platform.mat3ra.com) account.

## First Use

1. **Sign in:** Ask `"Sign in to Mat3ra and check my account"`. Antigravity calls `login`, opens the verification page in your browser, and shows the URL and one-time code. Confirm in your browser — the token is cached locally in `~/.mat3ra/oidc_token_cache.json` and automatically reused by local Python scripts using `mat3ra-api-client`.
2. **Run a calculation:** Ask `"Create a Quantum ESPRESSO total-energy job for silicon"`. Review the job settings and page link; if you ask to submit, Antigravity will prompt for confirmation before starting the run.
3. **Build structures in Python:** Ask `"Build a Si(001) slab in Python with mat3ra-made"`. Antigravity searches the bundled `mat3ra-notebooks` examples first so scripts use current Mat3ra APIs.

## Tools

| Tool | Description |
| :--- | :--- |
| `search_examples(query)` | Search bundled `mat3ra-notebooks` examples (structures, interfaces, defects, workflows, API patterns). |
| `read_examples(path="")` | Read an example notebook as Markdown, or list folders and installed `mat3ra-*` package versions. |
| `login()` | Sign in to Mat3ra via OIDC device flow (opens the sign-in page in your browser on a new login). |
| `materials_*`, `bank_materials_*` | List, inspect, copy, create, update, delete, import, and organize materials and Bank entries. |
| `workflows_*`, `bank_workflows_*` | List, inspect, copy, create, and update workflows and curated Bank workflows. |
| `jobs_*` | Build compute configs, create jobs by IDs, inspect summaries and output files, update settings, terminate, and submit *(always prompts for confirmation)*. |
| `properties_*`, `charges_*`, `projects_*`, `clusters_*` | List and read computed job properties, charges, projects, and available compute clusters. |

## Documentation

- [Mat3ra Documentation](https://docs.mat3ra.com)
- [Source Repository](https://github.com/mat3ra/mcp-server)
