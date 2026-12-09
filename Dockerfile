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
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTMCP_HOST=0.0.0.0 \
    MAT3RA_MCP_CREDENTIAL_SOURCE=request_headers \
    MAT3RA_MCP_DOCUMENTATION_URL=https://docs.mat3ra.com/developers/mcp-server/overview/ \
    FORWARDED_ALLOW_IPS="*"

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src/ ./src/

# The server takes its version from git tags, and the build context carries no git metadata, so it
# is given one here. Its dependencies are the latest releases on PyPI at build time.
RUN SETUPTOOLS_SCM_PRETEND_VERSION_FOR_MAT3RA_MCP_SERVER=0.0.0 pip install .

# Starts the server as the entrypoint does, up to the point of listening, and lists its tools and
# resources.
# Six failures would otherwise wait for the first request from outside: a dependency missing a
# module the tools import, an image that offers the shared login, a page the server serves that
# never reached the installed package, account tools that were not registered, no example files in
# the image, and instructions that name example files the installed mat3ra-notebooks does not have.
# The server reads html/index.html when it is imported, so the page fails here too: it passes every
# test run from a checkout, where the file is read from the source tree, and only shows in a build
# like this one, which has no git metadata to list the package's files from. The last check stops
# the build when mcp-server is merged before mat3ra-notebooks is released with the files the
# instructions name; releasing in that order is the fix, not a code change.
RUN python -c "\
import asyncio, re, runpy;\
import mat3ra.notebooks;\
from mat3ra.api_client.mcp import get_tools;\
from mat3ra.mcp_server.server import app;\
app.run = lambda transport: None;\
runpy.run_module('mat3ra.mcp_server');\
tools = sorted(tool.name for tool in asyncio.run(app.list_tools()));\
print('tools:', ', '.join(tools));\
assert 'login' not in tools, 'this image offers the login shared by every caller';\
assert {tool.__name__ for tool in get_tools(None)} <= set(tools), 'account tools are missing';\
assert asyncio.run(app.list_resources()), 'the image has no example files from mat3ra-notebooks';\
assert set(re.findall(r'api/[\\w/.-]+\\.md', app.instructions)) <= set(mat3ra.notebooks.TEXT_BY_PATH), 'the instructions name example files that mat3ra-notebooks does not have'"

RUN useradd --create-home mat3ra
USER mat3ra

# Cloud Run injects PORT; the default keeps `docker run -p 8080:8080` working unmodified.
ENTRYPOINT ["sh", "-c", "FASTMCP_PORT=${PORT:-8080} exec python -m mat3ra.mcp_server http"]
