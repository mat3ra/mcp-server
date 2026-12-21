from collections.abc import Mapping

import requests
from mat3ra.api_client import APIClient, AuthContext

ACCOUNT_ID_HEADER = "X-Account-Id"
AUTH_TOKEN_HEADER = "X-Auth-Token"
AUTHORIZATION_HEADER = "Authorization"
BEARER_PREFIX = "Bearer "
# Set in the state of a request that has to be answered with 401: it carries no credentials, or an access token the
# platform rejected.
SIGN_IN_REQUIRED_STATE = "sign_in_required"
# Where an MCP client reads which authorization server signs users in for this server (RFC 9728). Clients look for it
# with the MCP path appended first, then without.
PROTECTED_RESOURCE_METADATA_PATH = "/.well-known/oauth-protected-resource"
# The scopes a client requests at sign-in. The platform refuses a request that names none.
SIGN_IN_SCOPES = ["openid", "profile", "email"]
DEFAULT_PORT_BY_SCHEME = {"https": 443, "http": 80}


def get_platform_url() -> str:
    """
    Returns the address of the platform, which is the issuer of its OIDC provider.
    """
    environment = APIClient.env()
    scheme = "https" if environment.secure else "http"
    port = "" if environment.port == DEFAULT_PORT_BY_SCHEME[scheme] else f":{environment.port}"
    return f"{scheme}://{environment.host}{port}"


def is_rejected_by_platform(error: BaseException | None) -> bool:
    """
    Returns whether the error is the platform's answer that the credentials of a request are not valid.
    """
    # A response with an error status is falsy, so it is compared with None.
    is_platform_answer = isinstance(error, requests.HTTPError) and error.response is not None
    return is_platform_answer and error.response.status_code == requests.codes.unauthorized


def has_credentials(headers: Mapping[str, str]) -> bool:
    """
    Returns whether the headers carry any credential, complete or not.
    """
    return any(headers.get(name) for name in (AUTHORIZATION_HEADER, ACCOUNT_ID_HEADER, AUTH_TOKEN_HEADER))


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
