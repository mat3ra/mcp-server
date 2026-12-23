# Mat3ra

Find, create and change materials, workflows and simulation jobs on the [Mat3ra](https://mat3ra.com) platform from
Antigravity. The plugin can delete materials, and submitting a job uses platform credits.

## What's included

- **Hosted Mat3ra MCP server (`platform`)**: connects to `https://mcp.mat3ra.com/mcp` and signs in to Mat3ra in your
  browser. Its tools search and read the runnable examples of `mat3ra-notebooks` and manage materials, bank entries,
  workflows, jobs, files, properties, charges, projects and clusters.
- **Submission question (`confirm-job-submission`)**: a hook that asks you before every `jobs_submit`, since
  submitting starts a run charged to your platform credits. It is the only thing the plugin runs on your machine.

## Prerequisites

- A [Mat3ra](https://platform.mat3ra.com) account. Searching and reading examples needs none.
- Optional: [uv](https://docs.astral.sh/uv/getting-started/installation/), if you ask Antigravity to run example code
  with `mat3ra-made` or `mat3ra-api-client` on your machine.

## First use

1. **Connect your account:** ask "List my Mat3ra projects". The first tool that needs your account opens the Mat3ra
   sign-in page in your browser. A sign-in lasts 12 hours. Tool calls go to `mcp.mat3ra.com`, which passes them to
   the platform with your sign-in and stores neither.
2. **Prepare a calculation:** ask "Create a Quantum ESPRESSO total-energy job for silicon". Every tool says whether it
   only reads or can change something, and `jobs_submit` always asks before it starts a run.
3. **Build structures in Python:** ask "Build a Si(001) slab in Python with mat3ra-made". Antigravity searches the
   `mat3ra-notebooks` examples first, without a sign-in, so the code uses the current Mat3ra packages.

## Tools

What the tools can read, create, change and delete in your account is listed in the repository's README, under
[What it can do in your account](https://github.com/mat3ra/mcp-server#1-what-it-can-do-in-your-account).

## Documentation and support

- [Mat3ra MCP server documentation](https://docs.mat3ra.com/developers/mcp-server/overview/)
- [Source repository](https://github.com/mat3ra/mcp-server)
- [Support](https://docs.mat3ra.com/other/support/)
- [Privacy statement](https://docs.mat3ra.com/site-policy/privacy-statement/)
- [Terms of service](https://docs.mat3ra.com/site-policy/terms-of-service/)
