import html
import os
from collections.abc import Sequence
from pathlib import Path
from string import Template
from typing import Any

from mat3ra.api_client.mcp import get_tools
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import AnyFunction, ContentBlock, ToolAnnotations
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response

from .annotations import ANNOTATIONS_BY_OPERATION_TYPE
from .credentials import credential_source
from .credentials.source import CredentialSource
from .credentials.utils import PROTECTED_RESOURCE_METADATA_PATH, SIGN_IN_SCOPES, is_rejected_by_platform
from .middleware import SignInRequiredMiddleware

DOCUMENTATION_URL_ENV_VAR = "MAT3RA_MCP_DOCUMENTATION_URL"
# Where a browser that opens the server's address is sent. Unset, the server shows its own page instead.
DOCUMENTATION_URL = os.environ.get(DOCUMENTATION_URL_ENV_VAR, "")
OPENAI_APPS_CHALLENGE_ENV_VAR = "MAT3RA_MCP_OPENAI_APPS_CHALLENGE"
OPENAI_APPS_CHALLENGE_PATH = "/.well-known/openai-apps-challenge"
# The token the OpenAI plugin directory issued for this server's address, which it reads back to check that the
# plugin's publisher runs the server. Unset, the server has none to give.
OPENAI_APPS_CHALLENGE = os.environ.get(OPENAI_APPS_CHALLENGE_ENV_VAR, "")
HTML_DIRECTORY = Path(__file__).parent / "html"
# Read once, when the server starts: a package installed without the files fails here, not at the first request.
INDEX_PAGE_TEMPLATE = Template((HTML_DIRECTORY / "index.html").read_text())
DESCRIPTION_TEMPLATE = Template((HTML_DIRECTORY / "llms.txt").read_text())
LIST_TOOLS_REQUEST = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
CALL_TOOL_REQUEST = (
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_examples","arguments":{"query":"silicon"}}}'
)


class Server(FastMCP):
    """
    The MCP server, which tells its credential source when the platform rejects the credentials of a tool call.
    """

    def __init__(self, *args: Any, credential_source: CredentialSource, **kwargs: Any):
        """
        Takes the arguments of FastMCP, and the source of the credentials its tools act with.
        """
        super().__init__(*args, **kwargs)
        self.credential_source = credential_source

    def add_tool(
        self,
        function: AnyFunction,
        name: str | None = None,
        title: str | None = None,
        description: str | None = None,
        annotations: ToolAnnotations | None = None,
        **options: Any,
    ) -> None:
        """
        Adds the tool; raises if it has no title, or does not say whether it only reads. Clients show the title to a
        person, and ask before running a tool that does not only read, so neither is left to a default.
        """
        tool_name = name or function.__name__
        if not title:
            raise ValueError(f"The tool '{tool_name}' needs a title.")
        if annotations is None or annotations.readOnlyHint is None:
            raise ValueError(f"The tool '{tool_name}' needs a readOnlyHint.")
        super().add_tool(function, name=name, title=title, description=description, annotations=annotations, **options)

    def add_platform_tools(self) -> None:
        """
        Adds the tools of api-client, which act on the platform with the credentials of the credential source. Each
        comes with its title and with the hints of its operation type.
        """
        for tool in get_tools(self.credential_source.get_api_client):
            self.add_tool(tool, title=tool.title, annotations=ANNOTATIONS_BY_OPERATION_TYPE[tool.operation_type])

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Sequence[ContentBlock] | dict[str, Any]:
        """
        Returns the tool's result, or raises its error.
        """
        try:
            return await super().call_tool(name, arguments)
        except ToolError as error:
            if is_rejected_by_platform(error.__cause__):
                self.credential_source.handle_rejected_credentials()
            raise

    def streamable_http_app(self) -> Starlette:
        """
        Returns the HTTP app, which answers 401 to a request that has to sign in.
        """
        http_app = super().streamable_http_app()
        http_app.add_middleware(
            SignInRequiredMiddleware, metadata_path=PROTECTED_RESOURCE_METADATA_PATH, scopes=SIGN_IN_SCOPES
        )
        return http_app


# What the server tells every client that connects, a sentence each. The credential source says how to sign in and,
# where the server runs on the caller's machine, how to run example code.
INSTRUCTIONS = " ".join(
    sentence
    for sentence in (
        "Before writing code, find the example file with search_examples and read it with read_examples.",
        credential_source.run_examples_instruction,
        "Before choosing a material or workflow, read with read_examples "
        "api/material/get_materials_by_formula.md and api/workflow/get_workflows.md.",
        f"Before a calculation: {credential_source.sign_in_instruction}.",
    )
    if sentence
)

app = Server(
    "mat3ra",
    credential_source=credential_source,
    instructions=INSTRUCTIONS,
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


@app.custom_route(OPENAI_APPS_CHALLENGE_PATH, methods=["GET"])
async def verify_domain_for_openai(request: Request) -> PlainTextResponse:
    """
    Returns the OpenAI plugin directory's verification token as plain text, or 404 if the server is configured with
    none.
    """
    if not OPENAI_APPS_CHALLENGE:
        return PlainTextResponse("Not Found", status_code=404)
    return PlainTextResponse(OPENAI_APPS_CHALLENGE)
