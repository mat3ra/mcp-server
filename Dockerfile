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
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTMCP_HOST=0.0.0.0 \
    MAT3RA_MCP_CREDENTIAL_SOURCE=request_headers \
    FORWARDED_ALLOW_IPS="*"

WORKDIR /app

COPY pyproject.toml README.md requirements-unreleased.txt ./
COPY src/ ./src/

# These three packages take their version from git tags, and neither this build context nor a
# commit archive carries git metadata, so each is given its version here. The two archive versions
# sit just above the latest release of their package, so that no other requirement swaps them for
# the PyPI build. Both lines go when requirements-unreleased.txt does.
#
# One pip run for the pins and the project together: resolved separately, the second run would be
# free to move what the first one pinned.
RUN SETUPTOOLS_SCM_PRETEND_VERSION_FOR_MAT3RA_MCP_SERVER=0.0.0 \
    SETUPTOOLS_SCM_PRETEND_VERSION_FOR_MAT3RA_API_CLIENT=2026.11.4.post1.dev0 \
    SETUPTOOLS_SCM_PRETEND_VERSION_FOR_MAT3RA_WODE=2026.11.24.post1.dev0 \
    pip install -r requirements-unreleased.txt .

# Starts the server as the entrypoint does, up to the point of listening, and lists its tools.
# Three failures would otherwise wait for the first request from outside: a dependency missing a
# module the tools import, an image that offers the shared login, and a file the server serves
# that never reached the installed package. The last one passes every test run from a checkout,
# where the file is read from the source tree, and only fails in a build like this one, which has
# no git metadata to list the package's files from.
RUN python -c "\
import asyncio, runpy;\
from mat3ra.mcp_server.server import FAVICON_PATH, app;\
assert FAVICON_PATH.is_file(), 'the favicon is missing from the installed package: ' + str(FAVICON_PATH);\
app.run = lambda transport: None;\
runpy.run_module('mat3ra.mcp_server');\
tools = sorted(tool.name for tool in asyncio.run(app.list_tools()));\
print('tools:', ', '.join(tools));\
assert 'login' not in tools, 'this image offers the login shared by every caller';\
assert {'save_material', 'create_job', 'submit_job', 'job_status', 'get_property'} <= set(tools), 'account tools are missing'"

RUN useradd --create-home mat3ra
USER mat3ra

# Cloud Run injects PORT; the default keeps `docker run -p 8080:8080` working unmodified.
ENTRYPOINT ["sh", "-c", "FASTMCP_PORT=${PORT:-8080} exec python -m mat3ra.mcp_server http"]
