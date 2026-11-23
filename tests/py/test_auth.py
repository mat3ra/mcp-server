import asyncio
import json
import os
import time

import pytest
from mat3ra.notebooks_utils.core.api import token_store
from mat3ra.notebooks_utils.core.api.auth import get_oidc_base_url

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
LOGIN_CASES = [{"cached": True, "expected": [SIGNED_IN]}, {"cached": False, "expected": [LOGIN_REQUIRED, SIGNED_IN]}]


async def poll_for_token_data(oidc_base_url, client_id, device_code, polling_interval_seconds, expires_in_seconds):
    return TOKEN_DATA


@pytest.mark.parametrize("case", LOGIN_CASES)
def test_login(case, client, monkeypatch, tmp_path):
    oidc_base_url = get_oidc_base_url()
    token_cache = {oidc_base_url: {**TOKEN_DATA, "expires_at": time.time() + 3600}} if case["cached"] else {}
    (tmp_path / "oidc_token_cache.json").write_text(json.dumps(token_cache))
    monkeypatch.setattr(token_store, "_FILE_PATH", str(tmp_path / "oidc_token_cache.json"))
    monkeypatch.setenv("OIDC_ACCESS_TOKEN", "")
    monkeypatch.setattr(auth, "device_flow_state_by_oidc_base_url", {})
    monkeypatch.setattr(auth, "_poll_for_token_data", poll_for_token_data)
    monkeypatch.setattr(auth, "request_device_flow_state", lambda *arguments: DEVICE_FLOW_STATE)
    client.my_account.name = "account-name"

    assert [asyncio.run(auth.login()) for _ in case["expected"]] == case["expected"]
    assert os.environ["OIDC_ACCESS_TOKEN"] == "access-token"
