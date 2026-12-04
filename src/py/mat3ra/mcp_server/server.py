import html
import os
from pathlib import Path
from string import Template

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse

from .credentials import credential_source

# Read once, when the server starts: a package installed without the file fails here, not at the first request.
INDEX_PAGE_TEMPLATE = Template((Path(__file__).parent / "html" / "index.html").read_text())
LIST_TOOLS_REQUEST = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
CALL_TOOL_REQUEST = (
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_material","arguments":{"query":"nickel"}}}'
)

app = FastMCP(
    "mat3ra",
    instructions=(
        "Before writing any Python that uses mat3ra packages, find the worked example with search_docs and read it "
        "with read_doc. "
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
async def describe(request: Request) -> HTMLResponse:
    """
    Returns the page html/index.html: what this server is, its MCP address, the curl lines that list and call its
    tools, and the call order.
    """
    return HTMLResponse(
        INDEX_PAGE_TEMPLATE.substitute(
            mcp_url=html.escape(str(request.url.replace(path=app.settings.streamable_http_path)), quote=False),
            list_tools_request=html.escape(LIST_TOOLS_REQUEST, quote=False),
            call_tool_request=html.escape(CALL_TOOL_REQUEST, quote=False),
            instructions=html.escape(app.instructions, quote=False),
        )
    )
