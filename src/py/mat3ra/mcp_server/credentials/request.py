from mat3ra.api_client import APIClient
from mcp.server.lowlevel.server import request_ctx

from .source import CredentialSource
from .utils import (
    ACCOUNT_ID_HEADER,
    AUTH_TOKEN_HEADER,
    AUTHORIZATION_HEADER,
    SIGN_IN_REJECTED_STATE,
    get_access_token_from_headers,
    get_auth_context_from_headers,
)


class RequestHeaderCredentialSource(CredentialSource):
    """
    The credentials each request carries in its headers: the server stores none, so no caller acts as another.
    """

    sign_in_instruction = (
        f"sign-in is the {ACCOUNT_ID_HEADER} and {AUTH_TOKEN_HEADER} headers, or an {AUTHORIZATION_HEADER}: Bearer "
        "header, that the MCP client sends; ask the user to set them if a tool reports them missing"
    )

    def get_api_client(self) -> APIClient:
        """
        Returns the API client of the account whose credentials the calling request carries, or raises without them.
        """
        request = request_ctx.get().request
        headers = request.headers if request else {}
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
            setattr(request.state, SIGN_IN_REJECTED_STATE, True)
