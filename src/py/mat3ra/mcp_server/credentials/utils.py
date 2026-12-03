from collections.abc import Mapping

from mat3ra.api_client import AuthContext

ACCOUNT_ID_HEADER = "X-Account-Id"
AUTH_TOKEN_HEADER = "X-Auth-Token"
AUTHORIZATION_HEADER = "Authorization"
BEARER_PREFIX = "Bearer "


def get_auth_context_from_headers(headers: Mapping[str, str]) -> AuthContext:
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
