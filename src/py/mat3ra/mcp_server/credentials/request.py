from mat3ra.api_client import APIClient
from mcp.server.lowlevel.server import request_ctx
from starlette.requests import Request

from .source import CredentialSource
from .utils import (
    ACCOUNT_ID_HEADER,
    AUTH_TOKEN_HEADER,
    AUTHORIZATION_HEADER,
    SIGN_IN_REQUIRED_STATE,
    get_access_token_from_headers,
    get_auth_context_from_headers,
    get_platform_url,
    has_credentials,
)


class RequestHeaderCredentialSource(CredentialSource):
    """
    The credentials each request carries in its headers: the server stores none, so no caller acts as another.
    """

    sign_in_instruction = (
        f"the MCP client signs in, with OAuth or with the {ACCOUNT_ID_HEADER} and {AUTH_TOKEN_HEADER} headers, or an "
        f"{AUTHORIZATION_HEADER}: Bearer header; if a tool reports them missing, ask the user to connect or to set them"
    )

    @property
    def authorization_servers(self) -> list[str]:
        """
        The platform, whose OIDC provider issues the access tokens this server takes.
        """
        return [get_platform_url()]

    def get_api_client(self) -> APIClient:
        """
        Returns the API client of the account whose credentials the calling request carries, or raises without them.
        A request with no credentials at all is marked for a 401 response, on which an MCP client signs the user in.
        """
        request = request_ctx.get().request
        headers = request.headers if request else {}
        if request and not has_credentials(headers):
            self.require_sign_in(request)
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
            self.require_sign_in(request)

    @staticmethod
    def require_sign_in(request: Request) -> None:
        """
        Marks the request for a 401 response.
        """
        setattr(request.state, SIGN_IN_REQUIRED_STATE, True)
