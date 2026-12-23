# The hosted Mat3ra MCP server: streamable HTTP, acting for each caller with the API token that
# caller's own request carries. Nothing about any account is stored in the container.
#
# Build:  docker build -t mat3ra-mcp-server .
# Run:    docker run --rm -p 8080:8080 mat3ra-mcp-server      # http://localhost:8080/mcp

FROM python:3.11-slim

# FASTMCP_HOST: a container is reached over its network interface, never over loopback.
#
# MAT3RA_MCP_CREDENTIAL_SOURCE: set here rather than at deploy time, so that an image started
# without any configuration is still safe to expose. The server's own default, "environment", is
# one login shared by every caller — right for a server only its owner can reach, and never for
# this image.
#
# FORWARDED_ALLOW_IPS: Cloud Run ends TLS in front of the container, so every request arrives over
# plain HTTP with the scheme the caller used in X-Forwarded-Proto. uvicorn believes that header
# only from loopback unless told otherwise, and without it the server gives its own address as
# http:// on the page that tells people which lines to copy. Believing it from any source is safe
# here: that page is the only thing the scheme changes.
#
# MAT3RA_MCP_DOCUMENTATION_URL: where a browser that opens the service's address is sent. The
# documentation is published separately from this image: the page must be live before an image
# naming it is deployed, and the deploy workflow checks that it answers.
#
# MAT3RA_MCP_DOMAIN_VERIFICATION_TOKENS: a JSON object of the tokens that other services issued
# for mcp.mat3ra.com, by the file name under /.well-known where each reads its token back to check
# who runs this service. openai-apps-challenge is the OpenAI plugin directory's, for the Mat3ra
# plugin. A token is public by design.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTMCP_HOST=0.0.0.0 \
    MAT3RA_MCP_CREDENTIAL_SOURCE=request_headers \
    MAT3RA_MCP_DOCUMENTATION_URL=https://docs.mat3ra.com/developers/mcp-server/overview/ \
    MAT3RA_MCP_DOMAIN_VERIFICATION_TOKENS='{"openai-apps-challenge": "IGQi0Wj5FTZIhFS8Q35X9FNs_DfZoatmb_5zL-DFrnw"}' \
    FORWARDED_ALLOW_IPS="*"

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src/ ./src/

# The server takes its version from git tags, and the build context carries no git metadata, so it
# is given one here. Its dependencies are the latest releases on PyPI at build time.
RUN SETUPTOOLS_SCM_PRETEND_VERSION_FOR_MAT3RA_MCP_SERVER=0.0.0 pip install .

# Starts the server as the entrypoint does, up to the point of listening, and lists its tools and
# resources.
# Three failures would otherwise wait for the first request from outside: a dependency missing a
# module the tools import, an image that offers the shared login, and a page the server serves
# that never reached the installed package. The server reads html/index.html when it is imported,
# so the last one fails here too: it passes every test run from a checkout, where the file is
# read from the source tree, and only shows in a build like this one, which has no git metadata
# to list the package's files from.
RUN python -c "\
import asyncio, runpy;\
from mat3ra.mcp_server.server import app;\
app.run = lambda transport: None;\
runpy.run_module('mat3ra.mcp_server');\
tools = sorted(tool.name for tool in asyncio.run(app.list_tools()));\
print('tools:', ', '.join(tools));\
assert 'login' not in tools, 'this image offers the login shared by every caller';\
assert asyncio.run(app.list_resources()), 'the image has no example files from mat3ra-notebooks'"

RUN useradd --create-home mat3ra
USER mat3ra

# Cloud Run injects PORT; the default keeps `docker run -p 8080:8080` working unmodified.
ENTRYPOINT ["sh", "-c", "FASTMCP_PORT=${PORT:-8080} exec python -m mat3ra.mcp_server http"]
