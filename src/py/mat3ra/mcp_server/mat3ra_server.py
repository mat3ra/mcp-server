from collections.abc import Sequence
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ContentBlock
from starlette.applications import Starlette

from .credentials.source import CredentialSource
from .credentials.utils import PROTECTED_RESOURCE_METADATA_PATH, SIGN_IN_SCOPES, is_rejected_by_platform
from .middleware import SignInRequiredMiddleware


class Mat3raServer(FastMCP):
    """
    The MCP server, which tells its credential source when the platform rejects the credentials of a tool call.
    """

    def __init__(self, *args: Any, credential_source: CredentialSource, **kwargs: Any):
        """
        Takes the arguments of FastMCP, and the source of the credentials its tools act with.
        """
        super().__init__(*args, **kwargs)
        self.credential_source = credential_source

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
