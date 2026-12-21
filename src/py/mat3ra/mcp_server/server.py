import html
import os
from pathlib import Path
from string import Template

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response

from .application import Application
from .credentials import credential_source
from .credentials.utils import PROTECTED_RESOURCE_METADATA_PATH, SIGN_IN_SCOPES

DOCUMENTATION_URL_ENV_VAR = "MAT3RA_MCP_DOCUMENTATION_URL"
# Where a browser that opens the server's address is sent. Unset, the server shows its own page instead.
DOCUMENTATION_URL = os.environ.get(DOCUMENTATION_URL_ENV_VAR, "")
HTML_DIRECTORY = Path(__file__).parent / "html"
# Read once, when the server starts: a package installed without the files fails here, not at the first request.
INDEX_PAGE_TEMPLATE = Template((HTML_DIRECTORY / "index.html").read_text())
DESCRIPTION_TEMPLATE = Template((HTML_DIRECTORY / "llms.txt").read_text())
LIST_TOOLS_REQUEST = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
CALL_TOOL_REQUEST = (
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_examples","arguments":{"query":"silicon"}}}'
)

app = Application(
    "mat3ra",
    credential_source=credential_source,
    instructions=(
        "Before writing code, find the example file with search_examples and read it with read_examples. "
        "To run example code, use "
        '`uv run --no-project --python 3.11 --with "mat3ra-notebooks-utils[all]" <script>.py`. '
        "Before choosing a material or workflow, read with read_examples "
        "api/material/get_materials_by_formula.md and api/workflow/get_workflows.md. "
        f"Before a calculation: {credential_source.sign_in_instruction}."
    ),
    host=os.environ.get("FASTMCP_HOST", "127.0.0.1"),
    port=int(os.environ.get("FASTMCP_PORT", 8000)),
    stateless_http=True,
    json_response=True,
)


def get_description(request: Request) -> str:
    """
    Returns the lines of html/llms.txt for the address the request came to: what this server is, its MCP address,
    the curl lines that list and call its tools, and the call order.
    """
    return DESCRIPTION_TEMPLATE.substitute(
        mcp_url=request.url.replace(path=app.settings.streamable_http_path),
        list_tools_request=LIST_TOOLS_REQUEST,
        call_tool_request=CALL_TOOL_REQUEST,
        instructions=app.instructions,
    )


@app.custom_route("/", methods=["GET"])
async def describe(request: Request) -> Response:
    """
    Redirects to the documentation page if the server is configured with one; otherwise returns the page
    html/index.html, which shows the server's description.
    """
    if DOCUMENTATION_URL:
        return RedirectResponse(DOCUMENTATION_URL, status_code=302)
    return HTMLResponse(INDEX_PAGE_TEMPLATE.substitute(description=html.escape(get_description(request), quote=False)))


@app.custom_route("/llms.txt", methods=["GET"])
async def describe_as_text(request: Request) -> PlainTextResponse:
    """
    Returns the server's description as plain text, for agents and command-line clients.
    """
    return PlainTextResponse(get_description(request))


@app.custom_route(PROTECTED_RESOURCE_METADATA_PATH, methods=["GET"])
@app.custom_route(f"{PROTECTED_RESOURCE_METADATA_PATH}{app.settings.streamable_http_path}", methods=["GET"])
async def describe_sign_in(request: Request) -> Response:
    """
    Returns the protected resource metadata (RFC 9728): the MCP address and the server that signs users in for it,
    which is how an MCP client finds where to sign in with OAuth. Not found if the server takes no access tokens.
    """
    if not credential_source.authorization_servers:
        return PlainTextResponse("Not Found", status_code=404)
    return JSONResponse(
        {
            "resource": str(request.url.replace(path=app.settings.streamable_http_path, query="")),
            "authorization_servers": credential_source.authorization_servers,
            "scopes_supported": SIGN_IN_SCOPES,
            "bearer_methods_supported": ["header"],
            "resource_name": "Mat3ra",
        }
    )
