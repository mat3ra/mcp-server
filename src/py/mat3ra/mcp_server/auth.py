from mat3ra.api_client import CLIENT_ID, SCOPE, APIClient
from mat3ra.notebooks_utils.core.api.auth import (
    _poll_for_token_data,
    get_oidc_base_url,
    request_device_flow_state,
    store_token_data_in_environment,
)
from mat3ra.notebooks_utils.token_store import load_token, save_token

device_flow_state_by_oidc_base_url = {}


def start_device_login(oidc_base_url: str) -> dict:
    """
    Requests a device login and keeps it for the next login call to wait on.
    """
    device_flow_state = request_device_flow_state(oidc_base_url, CLIENT_ID, SCOPE)
    device_flow_state_by_oidc_base_url[oidc_base_url] = device_flow_state
    return {
        "verification_url": device_flow_state["verification_uri_complete"],
        "user_code": device_flow_state["user_code"],
    }


async def finish_device_login(oidc_base_url: str) -> None:
    """
    Waits for the pending device login to be confirmed and caches its token.
    """
    device_flow_state = device_flow_state_by_oidc_base_url.pop(oidc_base_url)
    token_data = await _poll_for_token_data(
        oidc_base_url,
        CLIENT_ID,
        device_flow_state["device_code"],
        device_flow_state["polling_interval_seconds"],
        device_flow_state["expires_in_seconds"],
    )
    await save_token(oidc_base_url, token_data)


async def login() -> dict:
    """
    Signs in to Mat3ra; returns the account name, or a URL and code to confirm in a browser, then call again.
    """
    oidc_base_url = get_oidc_base_url()
    if oidc_base_url in device_flow_state_by_oidc_base_url:
        await finish_device_login(oidc_base_url)
    token_data = await load_token(oidc_base_url)
    if token_data is None:
        return start_device_login(oidc_base_url)
    store_token_data_in_environment(token_data)
    return {"account": APIClient.authenticate().my_account.name}
