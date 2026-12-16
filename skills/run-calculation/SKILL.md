---
name: run-calculation
description: Set up, confirm, run, monitor, and report a materials-science calculation on the Mat3ra platform.
---

# Run a Mat3ra calculation

Use the Mat3ra MCP tools to turn the user's scientific request into a platform job. Keep material, workflow,
compute, status, and result values grounded in tool responses.

## Prepare the job

1. Call `login`. If it returns a verification URL and code, give them to the user, then poll `login` periodically
   until it returns the signed-in account or the device code expires. Browser approval is the confirmation: do not
   ask the user to send another chat message before continuing.
2. Follow the Mat3ra server instructions for finding and reading relevant examples before writing or running code.
3. Find the material in the user's account with `materials_list` or in the curated bank with
   `bank_materials_list`. Reuse an exact account match or copy the selected bank material with
   `bank_materials_copy`. If multiple scientifically different matches remain, ask the user to choose.
4. Find a matching curated workflow with `bank_workflows_list` and copy it with `bank_workflows_copy`. Do not infer
   a method, application, or scientific setting that would materially change the requested calculation.
5. Select the user's project and an available cluster, then construct compute settings with
   `jobs_build_compute_config`. Use settings the user supplied; otherwise use the tool defaults and report them.
6. Create an unsubmitted job with `jobs_create_by_ids`. Apply requested workflow or input changes with
   `jobs_update`, then read the job back with `jobs_get`.

Use the available tool descriptions for their exact parameters. Do not guess identifiers or object shapes.

## Confirm the paid run

Before calling `jobs_submit`:

1. Call `jobs_get_summary` and `jobs_get_page_url`.
2. Show the material, workflow, cluster, queue, node and processor counts, time limit, and job page. State that
   submission starts a paid run.
3. Ask the user to confirm this specific job and wait for an affirmative answer in the current conversation. The
   initial request to run a calculation is not this checkpoint confirmation.

If the user changes a setting, update the job, read it back, show the revised summary, and ask again. If the answer
is absent, ambiguous, or negative, leave the job unsubmitted and report its page URL.

## Monitor and report

1. After confirmation, call `jobs_submit` once.
2. Poll `jobs_get` at a reasonable interval until the job reaches a terminal status. Do not resubmit while waiting.
   If monitoring cannot continue, report the latest status and job page instead of claiming completion.
3. For a successful job, call `properties_list_for_job`, then use `properties_get_for_job` for the properties that
   answer the request. Preserve values and units exactly as returned.
4. For an unsuccessful job, inspect its summary and relevant output using `jobs_list_files` and `jobs_read_file`.
   Report the platform error without inventing a cause.
5. Finish with the job status, requested results, and job page. Distinguish values returned by Mat3ra from any
   interpretation or recommendation.
