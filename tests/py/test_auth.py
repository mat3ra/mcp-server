import asyncio
import json
import os
import time
from unittest.mock import MagicMock

import pytest
from mat3ra.api_client.tools.auth import build_oidc_base_url_from_env
from mat3ra.api_client.tools.auth import token as token_store
from mat3ra.mcp_server import auth

TOKEN_DATA = {"access_token": "access-token", "expires_in": 3600}
DEVICE_FLOW_STATE = {
    "device_code": "code",
    "user_code": "USER-CODE",
    "verification_uri_complete": "https://verify",
    "polling_interval_seconds": 5,
    "expires_in_seconds": 600,
}
SIGNED_IN = {"account": "account-name"}
LOGIN_REQUIRED = {"verification_url": "https://verify", "user_code": "USER-CODE"}
LOGIN_CASES = [
    {"cached": True, "token_responses": [], "device_logins": 0, "expected": [SIGNED_IN]},
    {"cached": False, "token_responses": [TOKEN_DATA], "device_logins": 1, "expected": [LOGIN_REQUIRED, SIGNED_IN]},
    {
        "cached": False,
        "token_responses": [{}, TOKEN_DATA],
        "device_logins": 1,
        "expected": [LOGIN_REQUIRED, LOGIN_REQUIRED, SIGNED_IN],
    },
]


@pytest.mark.parametrize("case", LOGIN_CASES)
def test_login(case, client, monkeypatch, tmp_path):
    oidc_base_url = build_oidc_base_url_from_env()
    token_cache = {oidc_base_url: {**TOKEN_DATA, "expires_at": time.time() + 3600}} if case["cached"] else {}
    (tmp_path / "oidc_token_cache.json").write_text(json.dumps(token_cache))
    monkeypatch.setattr(token_store, "OIDC_TOKEN_CACHE_FILENAME", str(tmp_path / "oidc_token_cache.json"))
    monkeypatch.setenv("OIDC_ACCESS_TOKEN", "")
    monkeypatch.setattr(auth, "device_flow_state_by_oidc_base_url", {})
    request_device_flow_state = MagicMock(return_value=DEVICE_FLOW_STATE)
    monkeypatch.setattr(auth, "request_token_data", MagicMock(side_effect=case["token_responses"]))
    monkeypatch.setattr(auth, "request_device_flow_state", request_device_flow_state)
    client.my_account.name = "account-name"

    assert [asyncio.run(auth.login()) for _ in case["expected"]] == case["expected"]
    assert os.environ["OIDC_ACCESS_TOKEN"] == "access-token"
    assert request_device_flow_state.call_count == case["device_logins"]
