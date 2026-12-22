from functools import partial

from mat3ra.api_client import APIClient
from mcp.server.fastmcp import FastMCP
from mcp.server.lowlevel.server import request_ctx
from starlette.requests import Request
from starlette.responses import JSONResponse

from ..middleware import SignInRequiredMiddleware

from .source import CredentialSource
from .utils import (
    ACCOUNT_ID_HEADER,
    AUTH_TOKEN_HEADER,
    AUTHORIZATION_HEADER,
    PROTECTED_RESOURCE_METADATA_PATH,
    RESOURCE_NAME,
    SIGN_IN_SCOPES,
    get_access_token_from_headers,
    get_auth_context_from_headers,
    get_platform_url,
    has_credentials,
)


class RequestHeaderCredentialSource(CredentialSource):
    """
    The credentials each request carries in its headers: the server stores none, so no caller acts as another.
    """

    # None: this server is not on the caller's machine, and a remote server does not tell a client what to run there.
    run_examples_instruction = ""
    sign_in_instruction = (
        f"the MCP client signs in, with OAuth or with the {ACCOUNT_ID_HEADER} and {AUTH_TOKEN_HEADER} headers, or an "
        f"{AUTHORIZATION_HEADER}: Bearer header; if a tool reports them missing, ask the user to connect or to set them"
    )

    def register_routes(self, app: FastMCP) -> None:
        """
        Registers the protected resource metadata, where clients look for it: with the MCP path appended, and without.
        """
        mcp_path = app.settings.streamable_http_path
        describe_sign_in = partial(self.describe_sign_in, mcp_path)
        for path in (f"{PROTECTED_RESOURCE_METADATA_PATH}{mcp_path}", PROTECTED_RESOURCE_METADATA_PATH):
            app.custom_route(path, methods=["GET"])(describe_sign_in)

    async def describe_sign_in(self, mcp_path: str, request: Request) -> JSONResponse:
        """
        Returns the protected resource metadata (RFC 9728): the MCP address the request came to, and the platform,
        whose OIDC provider signs users in for it. It is how an MCP client finds where to sign in with OAuth.
        """
        return JSONResponse(
            {
                "resource": str(request.url.replace(path=mcp_path, query="")),
                "authorization_servers": [get_platform_url()],
                "scopes_supported": SIGN_IN_SCOPES,
                "bearer_methods_supported": ["header"],
                "resource_name": RESOURCE_NAME,
            }
        )

    def get_api_client(self) -> APIClient:
        """
        Returns the API client of the account whose credentials the calling request carries, or raises without them.
        A request with no credentials at all is marked for a 401 response, on which an MCP client signs the user in.
        """
        request = request_ctx.get().request
        headers = request.headers if request else {}
        if request and not has_credentials(headers):
            SignInRequiredMiddleware.require_sign_in(request)
        environment = APIClient.env()
        return APIClient(
            host=environment.host,
            port=environment.port,
            version=environment.version,
            secure=environment.secure,
            auth=get_auth_context_from_headers(headers),
        )

    def handle_rejected_credentials(self) -> None:
        """
        Marks the calling request for a 401 response if it carried an access token: those expire, and the client can get
        a new one. An API token is set by hand, so its caller needs the error message instead.
        """
        request = request_ctx.get().request
        if request and get_access_token_from_headers(request.headers):
            SignInRequiredMiddleware.require_sign_in(request)
