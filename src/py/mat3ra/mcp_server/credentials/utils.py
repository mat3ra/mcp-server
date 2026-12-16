from collections.abc import Mapping

from mat3ra.api_client import AuthContext

ACCOUNT_ID_HEADER = "X-Account-Id"
AUTH_TOKEN_HEADER = "X-Auth-Token"
AUTHORIZATION_HEADER = "Authorization"
BEARER_PREFIX = "Bearer "
# Set in the state of a request whose access token the platform rejected.
SIGN_IN_REJECTED_STATE = "sign_in_rejected"


def get_access_token_from_headers(headers: Mapping[str, str]) -> str:
    """
    Returns the signed-in access token the headers carry (Authorization: Bearer), or an empty string.
    """
    authorization = headers.get(AUTHORIZATION_HEADER, "")
    return authorization[len(BEARER_PREFIX) :].strip() if authorization.startswith(BEARER_PREFIX) else ""


def get_auth_context_from_headers(headers: Mapping[str, str]) -> AuthContext:
    """
    Returns the credentials the headers carry: a signed-in access token (Authorization: Bearer) if there is one,
    otherwise an API token (X-Account-Id and X-Auth-Token); raises if they carry neither.
    """
    access_token = get_access_token_from_headers(headers)
    if access_token:
        return AuthContext(access_token=access_token)
    account_id, auth_token = headers.get(ACCOUNT_ID_HEADER), headers.get(AUTH_TOKEN_HEADER)
    if account_id and auth_token:
        return AuthContext(account_id=account_id, auth_token=auth_token)
    raise ValueError(
        f"This server acts with the credentials each request carries. Set the {ACCOUNT_ID_HEADER} and "
        f"{AUTH_TOKEN_HEADER} headers, or an {AUTHORIZATION_HEADER}: Bearer header with a signed-in access token, "
        "in the MCP client configuration."
    )
