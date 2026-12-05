import html
import os
from pathlib import Path
from string import Template

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response

from .credentials import credential_source

DOCUMENTATION_URL_ENV_VAR = "MAT3RA_MCP_DOCUMENTATION_URL"
# Where a browser that opens the server's address is sent. Unset, the server shows its own page instead.
DOCUMENTATION_URL = os.environ.get(DOCUMENTATION_URL_ENV_VAR, "")
HTML_DIRECTORY = Path(__file__).parent / "html"
# Read once, when the server starts: a package installed without the files fails here, not at the first request.
INDEX_PAGE_TEMPLATE = Template((HTML_DIRECTORY / "index.html").read_text())
DESCRIPTION_TEMPLATE = Template((HTML_DIRECTORY / "llms.txt").read_text())
LIST_TOOLS_REQUEST = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
CALL_TOOL_REQUEST = (
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_material","arguments":{"query":"nickel"}}}'
)

app = FastMCP(
    "mat3ra",
    instructions=(
        "Before writing code, find the example file with search_examples and read it with read_examples. "
        "To run example code, install it on Python 3.10 or 3.11, the versions its pinned pymatgen and numpy have "
        'wheels for: pip install "mat3ra-made[tools]" mat3ra-standata mat3ra-api-client. '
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
