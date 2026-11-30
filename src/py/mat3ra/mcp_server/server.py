import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import FileResponse, PlainTextResponse

from .credential_source import credential_source

FAVICON_PATH = Path(__file__).with_name("favicon.svg")
LIST_TOOLS_REQUEST = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
CALL_TOOL_REQUEST = (
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_material","arguments":{"query":"nickel"}}}'
)

app = FastMCP(
    "mat3ra",
    instructions=(
        f"To run a calculation: {credential_source.sign_in_instruction}; find or save the material with "
        "save_material; find the workflow name and application with get_workflows; create the job with create_job; "
        "show the user its settings and page link; submit it with submit_job; report its status with job_status; "
        "once it is finished, read the result with get_property."
    ),
    host=os.environ.get("FASTMCP_HOST", "127.0.0.1"),
    port=int(os.environ.get("FASTMCP_PORT", 8000)),
    stateless_http=True,
    json_response=True,
)


@app.custom_route("/", methods=["GET"])
async def describe(request: Request) -> PlainTextResponse:
    """
    Returns what this server is, its MCP address, the curl lines that list and call its tools, and the call order.
    """
    mcp_url = request.url.replace(path=app.settings.streamable_http_path)
    curl = f"curl -s {mcp_url} -H 'Content-Type: application/json' -H 'Accept: application/json' -d"
    return PlainTextResponse(
        "Mat3ra MCP server: tools to find materials and run calculations on the Mat3ra platform.\n"
        f"MCP address: {mcp_url}\n"
        "An MCP client can add this address as an HTTP MCP server. Otherwise, each tool call is one POST:\n"
        f"List the tools:\n{curl} '{LIST_TOOLS_REQUEST}'\n"
        f"Call a tool:\n{curl} '{CALL_TOOL_REQUEST}'\n"
        f"{app.instructions}\n"
    )


@app.custom_route("/favicon.ico", methods=["GET"])
async def favicon(request: Request) -> FileResponse:
    """
    Returns the Mat3ra icon for the browser tab: an SVG, at the one address a browser asks for on a page without HTML.
    """
    return FileResponse(FAVICON_PATH, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})
