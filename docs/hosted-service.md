# The hosted server

The server also runs on Cloud Run at `https://mcp.mat3ra.com/mcp`, so using it needs an MCP client
and a Mat3ra account, not a Python environment.

Anyone can reach it. It holds no login of its own: every request carries its caller's API token,
the server passes that token to the platform for the length of the call, and keeps nothing.

The page for people who use the service is on the documentation site:
<https://docs.mat3ra.com/developers/mcp-server/overview/>. A browser that opens
`https://mcp.mat3ra.com` is redirected there. The image names the page in
`MAT3RA_MCP_DOCUMENTATION_URL`; a server started without that variable, as a local one is, shows
its own page instead. Either way, `/llms.txt` gives the server's address and the lines that call
it as plain text. This file is for whoever deploys the service.

A service that lists the server, such as a plugin directory, checks who runs it by issuing a token
and reading it back from a file under `/.well-known`. The image names each file and its token in
`MAT3RA_MCP_DOMAIN_VERIFICATION_TOKENS`, a JSON object; a server started without that variable
serves none.

## 1. Connect

Generate an API token on the platform: Account Preferences → **API Token** → `Generate new token`
([how](https://docs.mat3ra.com/accounts/ui/preferences/api/)). It gives two values, an account id
and a token. They are the `X-Account-Id` and `X-Auth-Token` headers of the
[REST API](https://docs.mat3ra.com/rest-api/authentication/), and the server expects them under
those names.

Claude Code:

```bash
claude mcp add --transport http mat3ra https://mcp.mat3ra.com/mcp --header "X-Account-Id: ACCOUNT_ID" --header "X-Auth-Token: AUTH_TOKEN"
```

Or in `.mcp.json`, reading the values from the environment so the file can be committed:

```json
{
    "mcpServers": {
        "mat3ra": {
            "type": "http",
            "url": "https://mcp.mat3ra.com/mcp",
            "headers": {
                "X-Account-Id": "${MAT3RA_ACCOUNT_ID}",
                "X-Auth-Token": "${MAT3RA_AUTH_TOKEN}"
            }
        }
    }
}
```

Every tool other than `search_examples` and `read_examples` answers with an error naming the two
headers when they are missing, and with the platform's own `401` when they are wrong.

Without an MCP client, each tool call is one POST, as for the local server:

```bash
curl -s https://mcp.mat3ra.com/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -H "X-Account-Id: $MAT3RA_ACCOUNT_ID" -H "X-Auth-Token: $MAT3RA_AUTH_TOKEN" -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"jobs_get","arguments":{"id_":"JOB_ID"}}}'
```

### 1.1. Or with a signed-in access token

Instead of the two headers, a request can carry `Authorization: Bearer ACCESS_TOKEN`, with the
access token of a device login: the sign-in the local `login` tool and the api-examples notebooks
use, confirmed in a browser. When a request has both, the access token wins. An access token
expires and the server does not refresh it, so an API token suits a client
configured once; an access token suits a quick check from a machine already signed in.

```bash
claude mcp add --transport http mat3ra https://mcp.mat3ra.com/mcp --header "Authorization: Bearer $MAT3RA_ACCESS_TOKEN"
```

### 1.2. Or with OAuth, from Claude

A client that cannot send custom headers, such as a connector added in the claude.ai web app, signs in with OAuth
through the platform. The server tells it where:

- A call of a tool that needs an account, sent with no credentials, gets status `401` and a `WWW-Authenticate` header
  that names `/.well-known/oauth-protected-resource/mcp` and the scopes to request. Listing the tools, and the tools
  that need no account, work without signing in.
- That address names the MCP address and the platform as its authorization server. The platform's own discovery
  document is at `https://platform.mat3ra.com/.well-known/oauth-authorization-server`.

The client has to be one of the platform's OIDC clients, and the MCP address one of its resource servers: both are in
the platform's app settings (`oidc.clients`, `oidc.resourceServers`). In Claude, add a custom connector with the
address `https://mcp.mat3ra.com/mcp`, sign-in method OAuth, and that client's id and secret.

A rejected access token gets `401` too, so that the client signs in again; a sign-in lasts 12 hours. An incomplete or
rejected API token is reported in the tool's answer instead, with status `200`, because only its owner can replace it.

## 2. Why headers and not the `login` tool

The local server signs in with `login`, which stores the token in the server process. That is
right for a server one person runs for themselves. On a server anyone can reach, one stored login
is everyone's login: after the first person signs in, every other caller acts as them without
being asked.

So the server takes its credentials from one of two sources, chosen by
`MAT3RA_MCP_CREDENTIAL_SOURCE`:

| Value | Credentials | `login` tool | Used by |
| --- | --- | --- | --- |
| `environment` (default) | The login saved on this machine | Yes | stdio and local HTTP |
| `request_headers` | The API token each request carries | No | The hosted image |

The image sets `request_headers` itself, its build fails if the server would offer `login`, and
the deploy workflow checks the running service for the same thing. Do not override the variable on
the service.

## 3. One-time project setup (admins)

The workflow deploys to an existing Google Cloud project that already has an Artifact Registry
repository and a GitHub identity pool. `gcloud auth login` first, and set `PROJECT_ID` to that
project's id.

```bash
PROJECT_ID=PROJECT_ID
REGION=us-central1
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
DEPLOYER="mcp-server-deployer@$PROJECT_ID.iam.gserviceaccount.com"
RUNTIME="mcp-server-runtime@$PROJECT_ID.iam.gserviceaccount.com"
```

**Let this repository use the identity pool.** The provider's condition names the repositories
allowed to exchange a GitHub token for Google credentials. Read it before changing it, and keep
every repository it already names: `CURRENT_CONDITION` below is the condition the first command
prints.

```bash
gcloud iam workload-identity-pools providers describe github-actions \
    --project="$PROJECT_ID" --location=global --workload-identity-pool=github \
    --format="value(attributeCondition)"

gcloud iam workload-identity-pools providers update-oidc github-actions \
    --project="$PROJECT_ID" --location=global --workload-identity-pool=github \
    --attribute-condition="CURRENT_CONDITION || assertion.repository=='mat3ra/mcp-server'"
```

**Two service accounts.** The deployer can change the service. The runtime identity can do
nothing: the container calls the platform over the internet with the caller's token and needs
nothing from the project.

```bash
gcloud iam service-accounts create mcp-server-deployer --project="$PROJECT_ID"
gcloud iam service-accounts create mcp-server-runtime --project="$PROJECT_ID"

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:$DEPLOYER" --role="roles/run.admin"
gcloud artifacts repositories add-iam-policy-binding agents \
    --project="$PROJECT_ID" --location="$REGION" \
    --member="serviceAccount:$DEPLOYER" --role="roles/artifactregistry.writer"
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME" --project="$PROJECT_ID" \
    --member="serviceAccount:$DEPLOYER" --role="roles/iam.serviceAccountUser"
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER" --project="$PROJECT_ID" \
    --role="roles/iam.workloadIdentityUser" \
    --member="principalSet://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/github/attribute.repository/mat3ra/mcp-server"
```

**Repository variables** the workflow reads (Settings → Secrets and variables → Actions →
Variables). It fails in seconds naming any that is missing.

```bash
gh variable set GCP_PROJECT_ID --repo mat3ra/mcp-server --body "$PROJECT_ID"
gh variable set GCP_REGION --repo mat3ra/mcp-server --body "$REGION"
gh variable set GCP_ARTIFACT_REPOSITORY --repo mat3ra/mcp-server --body agents
gh variable set GCP_WORKLOAD_IDENTITY_PROVIDER --repo mat3ra/mcp-server \
    --body "projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/github/providers/github-actions"
gh variable set GCP_DEPLOY_SERVICE_ACCOUNT --repo mat3ra/mcp-server --body "$DEPLOYER"
gh variable set GCP_RUNTIME_SERVICE_ACCOUNT --repo mat3ra/mcp-server --body "$RUNTIME"
gh variable set GCP_SERVICE_DOMAIN --repo mat3ra/mcp-server --body mcp.mat3ra.com
```

`GCP_SERVICE_DOMAIN` is optional. Without it the service is deployed and reachable at its
`run.app` address only.

## 4. Deploy

The service follows `main`: every push to `main`, a merged pull request among them, runs the
`deploy-service` workflow and replaces what is running.

To deploy without a push, run the workflow from the Actions tab, or:

```bash
gh workflow run deploy-service.yml --repo mat3ra/mcp-server
```

That deploys `main` again. To put another branch on the live service, to try a change before it
is merged, fill in **Branch to build and deploy** in the Actions tab, or:

```bash
gh workflow run deploy-service.yml --repo mat3ra/mcp-server --field branch=BRANCH
```

The service then runs that branch until the next deploy, so run the workflow for `main` again when
done. The branch to deploy is not the branch the run is started from ("Use workflow from", or
`--ref`): that one only chooses which copy of the workflow file runs, and is `main` unless
changed.

The example files `search_examples` and `read_examples` serve come from the `mat3ra-notebooks` package. Each build
installs its newest release; `read_examples` with `""` names the version the service runs.

The workflow builds the image, deploys it, then asks the service three things without
credentials: that it answers at all, that it does not offer `login`, and that the documentation
page its address redirects to exists. The first catches a deployment that is still private. `gcloud` can finish a deploy with only a warning when an organisation policy that
restricts IAM members to its own domain refuses the public grant; if that is the cause, replace
`--allow-unauthenticated` in the workflow with `--no-invoker-iam-check`.

The service scales to zero when idle. The first call after a quiet period waits for the container
to import its dependencies, several seconds; raise `--min-instances` in the workflow if that
grates.

## 5. The mcp.mat3ra.com address

With `GCP_SERVICE_DOMAIN` set, the workflow maps the domain to the service and prints the DNS
record the mapping needs in the run's summary.

Cloud Run refuses a mapping from a caller who cannot prove it owns the domain. Once: on the
verified `mat3ra.com` property in [Google Search Console](https://search.google.com/search-console),
add the deployer service account's email as an **owner** (Settings → Users and permissions). If
that is not possible, a person who is a verified owner can create the mapping once by hand, and
the workflow then leaves it alone:

```bash
gcloud beta run domain-mappings create --service mcp-server --domain mcp.mat3ra.com \
    --project "$PROJECT_ID" --region "$REGION"
```

Then create the record the summary prints. For a subdomain it is a CNAME to
`ghs.googlehosted.com.`; `mat3ra.com` is in Route53, so with `ZONE_ID` from
`aws route53 list-hosted-zones-by-name --dns-name mat3ra.com`:

```bash
aws route53 change-resource-record-sets --hosted-zone-id ZONE_ID --change-batch '{
    "Changes": [{
        "Action": "UPSERT",
        "ResourceRecordSet": {
            "Name": "mcp.mat3ra.com",
            "Type": "CNAME",
            "TTL": 300,
            "ResourceRecords": [{ "Value": "ghs.googlehosted.com." }]
        }
    }]
}'
```

The certificate is issued on its own once DNS resolves, in minutes to an hour. `mat3ra.com` has no
CAA records today. If one is ever added, it must allow `pki.goog` for this name or the certificate
stays pending.

## 6. Troubleshooting

| Symptom | Cause |
| --- | --- |
| A tool answers "Set the X-Account-Id and X-Auth-Token headers" | The client sends neither an API token nor an access token, or only one of the two API token headers |
| A tool call gets HTTP status `401` | The request carries no credentials, or the access token in `Authorization: Bearer` expired or is wrong; sign in |
| A tool answers `Error 401: You must be logged in to do this` | The token was deleted, or the account id is not the one the token belongs to |
| The first call after a while is slow | Cold start with `--min-instances 0` |
| Workflow: "Repository variable … is not set" | Section 3 |
| Workflow: `PERMISSION_DENIED` on the token exchange | The provider's condition does not name this repository, or `GCP_WORKLOAD_IDENTITY_PROVIDER` is not the full resource name |
| Workflow: `iam.serviceaccounts.actAs` | The deployer lacks `roles/iam.serviceAccountUser` on the runtime service account |
| Workflow: the image build fails listing tools | The latest release of a dependency no longer provides a module the tools import |
| Workflow: "does not answer an anonymous request" | The service is private — section 4 |
| Workflow: "offers the login tool" | `MAT3RA_MCP_CREDENTIAL_SOURCE` was overridden on the service — section 2 |
| Workflow: the domain mapping fails on verification | The deployer service account is not a verified owner of `mat3ra.com` — section 5 |
| The domain serves no certificate | The DNS record is missing or still propagating |
