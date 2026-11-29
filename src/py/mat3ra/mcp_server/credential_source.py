import os
from abc import ABC, abstractmethod

from mat3ra.api_client import APIClient, AuthContext
from mcp.server.lowlevel.server import request_ctx

CREDENTIAL_SOURCE_ENV_VAR = "MAT3RA_MCP_CREDENTIAL_SOURCE"
ACCOUNT_ID_HEADER = "X-Account-Id"
AUTH_TOKEN_HEADER = "X-Auth-Token"
AUTHORIZATION_HEADER = "Authorization"
BEARER_PREFIX = "Bearer "


class CredentialSource(ABC):
    """
    Where the Mat3ra credentials of a tool call come from.
    """

    sign_in_instruction: str

    @abstractmethod
    def get_api_client(self) -> APIClient:
        """
        Returns the API client the current tool call acts with.
        """

    def register_tools(self) -> None:
        """
        Registers the tools a caller signs in with; none unless the source has one.
        """


class EnvironmentCredentialSource(CredentialSource):
    """
    The login saved on this machine, shared by every call: for a server only its owner can reach.
    """

    sign_in_instruction = "log in with login"

    def get_api_client(self) -> APIClient:
        """
        Returns the API client of the login the login tool stored in the environment.
        """
        return APIClient.authenticate()

    def register_tools(self) -> None:
        """
        Registers the login tool.
        """
        from . import auth  # noqa: F401


def get_auth_context_from_headers(headers) -> AuthContext:
    """
    Returns the credentials the headers carry: a signed-in access token (Authorization: Bearer) if there is one,
    otherwise an API token (X-Account-Id and X-Auth-Token); raises if they carry neither.
    """
    authorization = headers.get(AUTHORIZATION_HEADER, "")
    if authorization.startswith(BEARER_PREFIX) and authorization[len(BEARER_PREFIX) :].strip():
        return AuthContext(access_token=authorization[len(BEARER_PREFIX) :].strip())
    account_id, auth_token = headers.get(ACCOUNT_ID_HEADER), headers.get(AUTH_TOKEN_HEADER)
    if account_id and auth_token:
        return AuthContext(account_id=account_id, auth_token=auth_token)
    raise ValueError(
        f"This server acts with the credentials each request carries. Set the {ACCOUNT_ID_HEADER} and "
        f"{AUTH_TOKEN_HEADER} headers, or an {AUTHORIZATION_HEADER}: Bearer header with a signed-in access token, "
        "in the MCP client configuration."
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


CREDENTIAL_SOURCE_CLASS_BY_NAME = {
    "environment": EnvironmentCredentialSource,
    "request_headers": RequestHeaderCredentialSource,
}


def create_credential_source(name: str) -> CredentialSource:
    """
    Returns the credential source with that name, or raises with the names there are.
    """
    if name not in CREDENTIAL_SOURCE_CLASS_BY_NAME:
        raise ValueError(f"'{name}' is not a credential source. Sources: {sorted(CREDENTIAL_SOURCE_CLASS_BY_NAME)}")
    return CREDENTIAL_SOURCE_CLASS_BY_NAME[name]()


credential_source = create_credential_source(os.environ.get(CREDENTIAL_SOURCE_ENV_VAR, "environment"))
