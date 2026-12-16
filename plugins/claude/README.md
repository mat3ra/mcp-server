# Mat3ra plugin for Claude

Work with the [Mat3ra](https://mat3ra.com) materials simulation platform from Claude: find materials and workflows,
create and submit simulation jobs, and read their results. Claude can also search Mat3ra's example notebooks, so that
the Python code it writes follows working examples.

## Requirements

- A Mat3ra account.
- [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.12, 3.13 or 3.14 on the machine Claude
  runs on. The plugin does not install either.

## Install

```bash
claude plugin marketplace add mat3ra/mcp-server
claude plugin install mat3ra@mat3ra
```

Or, in Claude Code:

```text
/plugin install mat3ra --marketplace mat3ra/mcp-server
```

## First use

1. "Sign in to Mat3ra." Claude opens the sign-in page in your browser, or shows its URL and code. Confirm there, then
   tell Claude to continue.
2. "Create a Quantum ESPRESSO total-energy job for silicon, then submit it." Claude creates the job and, before
   submitting it, asks you to allow it, because submitting starts a paid run.

## What the plugin runs

- **A local MCP server.** `server.py` starts the open-source
  [mat3ra-mcp-server](https://github.com/mat3ra/mcp-server) package. The first start downloads it and its dependencies
  from PyPI, at the exact versions and hashes in `uv.lock`.
- **A hook.** Before each `jobs_submit` call, it makes Claude Code ask for your permission. It only prints that answer;
  it reads and sends nothing.

Other tools can change your account too, for example by deleting a material or stopping a job. For these, Claude's usual
permission prompts apply.

## Data

- The server sends your requests, such as the materials and jobs you ask for, to the Mat3ra platform at
  `platform.mat3ra.com` over HTTPS, as the account you signed in with. It sends them nowhere else.
- The access token from signing in is saved on your machine, in `~/.mat3ra/oidc_token_cache.json`. Delete that file to
  remove the saved sign-in.
- If the environment Claude runs in already sets Mat3ra's own variables, the server uses them: `OIDC_ACCESS_TOKEN`, or
  `ACCOUNT_ID` and `AUTH_TOKEN`, to sign in, and `API_HOST` to reach another Mat3ra host.
- The example notebooks are searched locally.

## Help

Documentation is at <https://docs.mat3ra.com/developers/mcp-server/overview/>. Report problems at
<https://github.com/mat3ra/mcp-server/issues> or to info@mat3ra.com.
