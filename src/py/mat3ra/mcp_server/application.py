from collections.abc import Sequence
from typing import Any

import requests
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ContentBlock
from starlette.applications import Starlette

from .credentials.sign_in_required_middleware import SignInRequiredMiddleware
from .credentials.source import CredentialSource


class Application(FastMCP):
    """
    The MCP server, which tells its credential source when the platform rejects the credentials of a tool call.
    """

    def __init__(self, *args: Any, credential_source: CredentialSource, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.credential_source = credential_source

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Sequence[ContentBlock] | dict[str, Any]:
        """
        Returns the tool's result, or raises its error.
        """
        try:
            return await super().call_tool(name, arguments)
        except ToolError as error:
            cause = error.__cause__
            # A response with an error status is falsy, so it is compared with None.
            if isinstance(cause, requests.HTTPError) and cause.response is not None:
                if cause.response.status_code == requests.codes.unauthorized:
                    self.credential_source.handle_rejected_credentials()
            raise

    def streamable_http_app(self) -> Starlette:
        """
        Returns the HTTP app, which answers 401 to a request that has to sign in.
        """
        http_app = super().streamable_http_app()
        http_app.add_middleware(SignInRequiredMiddleware)
        return http_app
