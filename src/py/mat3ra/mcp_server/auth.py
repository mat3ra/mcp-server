from mat3ra.api_client import CLIENT_ID, SCOPE, APIClient
from mat3ra.api_client.tools.auth import build_oidc_base_url_from_env, request_device_flow_state
from mat3ra.api_client.tools.auth.token import (
    add_token_to_cache,
    get_token_from_cache,
    get_token_request_form_data,
    read_token_cache,
    request_token_data,
    store_token_data_in_environment,
    write_token_cache,
)

device_flow_state_by_oidc_base_url = {}


def start_device_login(oidc_base_url: str) -> dict:
    """
    Returns the pending device login's URL and code; requests a device login if none is pending.
    """
    if oidc_base_url not in device_flow_state_by_oidc_base_url:
        device_flow_state_by_oidc_base_url[oidc_base_url] = request_device_flow_state(oidc_base_url, CLIENT_ID, SCOPE)
    device_flow_state = device_flow_state_by_oidc_base_url[oidc_base_url]
    return {
        "verification_url": device_flow_state["verification_uri_complete"],
        "user_code": device_flow_state["user_code"],
    }


async def finish_device_login(oidc_base_url: str) -> None:
    """
    Requests the pending device login's token once; caches it if confirmed, keeps the login pending otherwise.
    """
    device_flow_state = device_flow_state_by_oidc_base_url.pop(oidc_base_url)
    form_data = get_token_request_form_data(CLIENT_ID, device_flow_state["device_code"])
    token_data = request_token_data(f"{oidc_base_url}/token", form_data)
    if not token_data:
        device_flow_state_by_oidc_base_url[oidc_base_url] = device_flow_state
        return
    token_cache = await read_token_cache()
    add_token_to_cache(token_cache, oidc_base_url, token_data)
    await write_token_cache(token_cache)


async def login() -> dict:
    """
    Signs in to Mat3ra; returns the account name, or a URL and code to confirm in a browser, then call again.
    """
    oidc_base_url = build_oidc_base_url_from_env()
    if oidc_base_url in device_flow_state_by_oidc_base_url:
        await finish_device_login(oidc_base_url)
    token_data = get_token_from_cache(await read_token_cache(), oidc_base_url)
    if token_data is None:
        return start_device_login(oidc_base_url)
    store_token_data_in_environment(token_data)
    return {"account": APIClient.authenticate().my_account.name}
