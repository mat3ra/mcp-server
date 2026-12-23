import json
from http import HTTPStatus
from unittest.mock import create_autospec

import pytest
from mat3ra.mcp_server.credentials.source import CredentialSource
from mat3ra.mcp_server.domain_verification import (
    DOMAIN_VERIFICATION_TOKENS_ENV_VAR,
    WELL_KNOWN_PATH,
    DomainVerification,
)
from mat3ra.mcp_server.server import Server
from starlette.testclient import TestClient

TOKENS_BY_FILE_NAME = {"example-directory-challenge": "token-of-the-directory", "example-search-site": "another-token"}
# With the variable unset, as for a local server, no file is served.
ENVIRONMENT_CASES = [
    {"name": "tokens", "tokens_by_file_name": TOKENS_BY_FILE_NAME},
    {"name": "unset", "tokens_by_file_name": {}},
]


@pytest.mark.parametrize("case", ENVIRONMENT_CASES, ids=lambda case: case["name"])
def test_domain_verification_from_environment(case, monkeypatch):
    monkeypatch.delenv(DOMAIN_VERIFICATION_TOKENS_ENV_VAR, raising=False)
    if case["tokens_by_file_name"]:
        monkeypatch.setenv(DOMAIN_VERIFICATION_TOKENS_ENV_VAR, json.dumps(case["tokens_by_file_name"]))
    app = Server("mat3ra", credential_source=create_autospec(CredentialSource, instance=True))

    DomainVerification.from_environment().register_routes(app)

    with TestClient(app.streamable_http_app()) as client:
        for file_name, token in case["tokens_by_file_name"].items():
            response = client.get(f"{WELL_KNOWN_PATH}/{file_name}")
            assert response.headers["content-type"].startswith("text/plain")
            assert response.text == token
        assert client.get(f"{WELL_KNOWN_PATH}/file-with-no-token").status_code == HTTPStatus.NOT_FOUND
