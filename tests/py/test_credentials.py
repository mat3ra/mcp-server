import asyncio
import copy
import functools
import json
import os
import subprocess
import sys
from http import HTTPStatus
from unittest.mock import AsyncMock, create_autospec

import pytest
import requests
from conftest import EXAMPLE_TOOL_NAMES
from httpx import Response
from mat3ra.api_client.endpoints import BaseEndpoint
from mat3ra.api_client.mcp import get_tools
from mat3ra.mcp_server.annotations import ANNOTATIONS_BY_OPERATION_TYPE
from mat3ra.mcp_server.credentials.environment import EnvironmentCredentialSource
from mat3ra.mcp_server.credentials.factory import CREDENTIAL_SOURCE_ENV_VAR, create_credential_source
from mat3ra.mcp_server.credentials.request import RequestHeaderCredentialSource
from mat3ra.mcp_server.middleware import SignInRequiredMiddleware
from mat3ra.mcp_server.server import Server
from mat3ra.mcp_server.credentials.utils import (
    ACCOUNT_ID_HEADER,
    AUTH_TOKEN_HEADER,
    AUTHORIZATION_HEADER,
    PROTECTED_RESOURCE_METADATA_PATH,
    SIGN_IN_SCOPES,
    get_platform_url,
)
from mcp.server.lowlevel.server import request_ctx
from mcp.shared.context import RequestContext
from starlette.testclient import TestClient

SERVER_URL = "http://localhost:8000"
JOBS_GET_CALL = {"name": "jobs_get", "arguments": {"id_": "job-id"}}
ACCOUNT_TOOL_CALLS = [JOBS_GET_CALL]
PLATFORM_DATA_BY_REQUEST = {("GET", "jobs/job-id"): {"status": "finished", "compute": {}}}
CALLERS = [
    {ACCOUNT_ID_HEADER: "account-one", AUTH_TOKEN_HEADER: "token-one"},
    {ACCOUNT_ID_HEADER: "account-two", AUTH_TOKEN_HEADER: "token-two"},
]
ENVIRONMENT_CASES = [
    {},
    {"OIDC_ACCESS_TOKEN": "environment-access-token", "ACCOUNT_ID": "environment-account", "AUTH_TOKEN": "token"},
]
API_TOKEN_HEADERS = {ACCOUNT_ID_HEADER: "account-one", AUTH_TOKEN_HEADER: "token-one"}
ACCESS_TOKEN_HEADERS = {AUTHORIZATION_HEADER: "Bearer access-token-one"}
ACCESS_TOKEN_PLATFORM_HEADERS = {"Authorization": "Bearer access-token-one"}
SIGNED_IN_CASES = [
    {"headers": ACCESS_TOKEN_HEADERS, "platform_headers": ACCESS_TOKEN_PLATFORM_HEADERS},
    {
        "headers": {AUTHORIZATION_HEADER.lower(): "Bearer access-token-one"},
        "platform_headers": ACCESS_TOKEN_PLATFORM_HEADERS,
    },
    {"headers": {**ACCESS_TOKEN_HEADERS, **API_TOKEN_HEADERS}, "platform_headers": ACCESS_TOKEN_PLATFORM_HEADERS},
    {"headers": {AUTHORIZATION_HEADER: "Bearer ", **API_TOKEN_HEADERS}, "platform_headers": API_TOKEN_HEADERS},
    {
        "headers": {AUTHORIZATION_HEADER: "Basic dXNlcjpwYXNz", **API_TOKEN_HEADERS},
        "platform_headers": API_TOKEN_HEADERS,
    },
]
INCOMPLETE_HEADERS_CASES = [
    {},
    {ACCOUNT_ID_HEADER: "account-one"},
    {AUTH_TOKEN_HEADER: "token-one"},
    {AUTHORIZATION_HEADER: "Bearer "},
    {AUTHORIZATION_HEADER: "Basic dXNlcjpwYXNz"},
]
# Only the server on its owner's machine says how to run example code: the command is for that machine.
CREDENTIAL_SOURCE_CASES = [
    {
        "name": "environment",
        "class": EnvironmentCredentialSource,
        "sign_in_tools": {"login"},
        "tells_how_to_run_examples": True,
    },
    {
        "name": "request_headers",
        "class": RequestHeaderCredentialSource,
        "sign_in_tools": set(),
        "tells_how_to_run_examples": False,
    },
]
RUN_EXAMPLES_COMMAND = "uv run"
# An access token the platform rejects can be renewed by the client, which a 401 tells it to do.
PLATFORM_ERROR_CASES = [
    {"headers": ACCESS_TOKEN_HEADERS, "platform_status": HTTPStatus.UNAUTHORIZED, "status": HTTPStatus.UNAUTHORIZED},
    {"headers": ACCESS_TOKEN_HEADERS, "platform_status": HTTPStatus.FORBIDDEN, "status": HTTPStatus.OK},
    {"headers": ACCESS_TOKEN_HEADERS, "platform_status": HTTPStatus.NOT_FOUND, "status": HTTPStatus.OK},
    {"headers": API_TOKEN_HEADERS, "platform_status": HTTPStatus.UNAUTHORIZED, "status": HTTPStatus.OK},
]
PLATFORM_URL_CASES = [
    {"environment": {}, "platform_url": "https://platform.mat3ra.com"},
    {
        "environment": {"API_HOST": "localhost", "API_PORT": "3000", "API_SECURE": "false"},
        "platform_url": "http://localhost:3000",
    },
]
MCP_PATH = "/mcp"
SIGN_IN_METADATA_PATHS = [PROTECTED_RESOURCE_METADATA_PATH, f"{PROTECTED_RESOURCE_METADATA_PATH}{MCP_PATH}"]
API_CLIENT_TOOLS = get_tools(None)
# Tools pinned by name, so that a wrong mapping of operation types fails: whether each only reads, and is destructive.
PINNED_TOOL_HINTS = {
    "materials_list": (True, False),
    "materials_copy": (False, False),
    "jobs_submit": (False, True),
    "materials_delete": (False, True),
}
TOOLS_OF_EVERY_SOURCE = {tool.__name__ for tool in API_CLIENT_TOOLS} | EXAMPLE_TOOL_NAMES
SERVER_SUMMARY_SCRIPT = """
import asyncio, json, runpy
from mat3ra.mcp_server.server import app
app.run = lambda transport: None
runpy.run_module("mat3ra.mcp_server")
tools = [tool.model_dump() for tool in asyncio.run(app.list_tools())]
print(json.dumps({"tools": tools, "instructions": app.instructions}))
"""


@pytest.fixture(scope="module")
def hosted_http_client():
    """
    HTTP client of a server that offers the account tools the way the hosted server does: stateless, one POST per call.
    """
    credential_source = RequestHeaderCredentialSource()
    hosted_app = Server("mat3ra", credential_source=credential_source, stateless_http=True, json_response=True)
    hosted_app.add_platform_tools()
    credential_source.register_routes(hosted_app)
    with TestClient(hosted_app.streamable_http_app(), base_url=SERVER_URL) as http_client:
        yield http_client


def get_platform_data(endpoint: BaseEndpoint, method: str, endpoint_path: str, params=None, data=None, headers=None):
    """
    Returns the data the platform answers an endpoint request with.
    """
    return copy.deepcopy(PLATFORM_DATA_BY_REQUEST[(method, endpoint_path)])


@pytest.fixture
def platform(monkeypatch):
    """
    The platform's endpoints, mocked at the request.
    """
    platform = {"endpoint_request": create_autospec(BaseEndpoint.request, side_effect=get_platform_data)}
    monkeypatch.setattr(BaseEndpoint, "request", platform["endpoint_request"])
    return platform


def pop_platform_credentials(platform: dict) -> list[dict]:
    """
    Returns the credentials of each platform request since the last call.
    """
    credentials = [call.args[0].auth.get_headers() for call in platform["endpoint_request"].call_args_list]
    platform["endpoint_request"].reset_mock()
    return credentials


def post_tool_call(http_client: TestClient, headers: dict, tool_call: dict) -> Response:
    """
    Returns the HTTP response to a tool call sent with the headers.
    """
    return http_client.post(
        "/mcp",
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": tool_call},
    )


def call_tool(http_client: TestClient, headers: dict, tool_call: dict) -> dict:
    """
    Returns the result of a tool call sent with the headers.
    """
    return post_tool_call(http_client, headers, tool_call).json()["result"]


@pytest.mark.parametrize("case", CREDENTIAL_SOURCE_CASES)
def test_create_credential_source(case):
    assert type(create_credential_source(case["name"])) is case["class"]


def test_create_credential_source_unknown():
    with pytest.raises(ValueError, match="request_headers"):
        create_credential_source("unknown")


def test_environment_api_client(client):
    assert EnvironmentCredentialSource().get_api_client() is client


@pytest.mark.parametrize("tool_call", ACCOUNT_TOOL_CALLS, ids=[tool_call["name"] for tool_call in ACCOUNT_TOOL_CALLS])
@pytest.mark.parametrize("environment", ENVIRONMENT_CASES)
def test_each_caller_acts_as_itself(environment, tool_call, hosted_http_client, platform, monkeypatch):
    for name, value in environment.items():
        monkeypatch.setenv(name, value)

    for caller in CALLERS:
        result = call_tool(hosted_http_client, caller, tool_call)
        credentials = pop_platform_credentials(platform)

        assert not result.get("isError"), result["content"][0]["text"]
        assert credentials and [sent for sent in credentials if sent != caller] == []


@pytest.mark.parametrize("case", SIGNED_IN_CASES)
def test_signed_in_caller(case, hosted_http_client, platform):
    result = call_tool(hosted_http_client, case["headers"], JOBS_GET_CALL)

    assert not result.get("isError")
    assert pop_platform_credentials(platform) == [case["platform_headers"]]


@pytest.mark.parametrize("case", PLATFORM_ERROR_CASES)
def test_platform_error_status(case, hosted_http_client, platform):
    platform_response = requests.Response()
    platform_response.status_code = case["platform_status"]
    platform["endpoint_request"].side_effect = requests.HTTPError("Platform error", response=platform_response)

    response = post_tool_call(hosted_http_client, case["headers"], JOBS_GET_CALL)

    assert response.status_code == case["status"]
    assert ("www-authenticate" in response.headers) == (case["status"] == HTTPStatus.UNAUTHORIZED)
    assert "Platform error" in response.json()["result"]["content"][0]["text"]


def test_call_after_rejected_access_token(hosted_http_client, platform):
    platform_response = requests.Response()
    platform_response.status_code = HTTPStatus.UNAUTHORIZED
    platform["endpoint_request"].side_effect = requests.HTTPError("Platform error", response=platform_response)
    post_tool_call(hosted_http_client, ACCESS_TOKEN_HEADERS, JOBS_GET_CALL)
    platform["endpoint_request"].side_effect = get_platform_data

    response = post_tool_call(hosted_http_client, ACCESS_TOKEN_HEADERS, JOBS_GET_CALL)

    assert response.status_code == HTTPStatus.OK


@pytest.mark.parametrize("headers", INCOMPLETE_HEADERS_CASES)
def test_incomplete_headers(headers, hosted_http_client, platform):
    response = post_tool_call(hosted_http_client, headers, JOBS_GET_CALL)
    result = response.json()["result"]

    # Without any credential the client is told to sign in; an incomplete one is for its owner to fix.
    assert response.status_code == (HTTPStatus.OK if headers else HTTPStatus.UNAUTHORIZED)
    message = result["content"][0]["text"]
    assert result["isError"]
    assert ACCOUNT_ID_HEADER in message and AUTH_TOKEN_HEADER in message and AUTHORIZATION_HEADER in message
    assert pop_platform_credentials(platform) == []


def test_sign_in_challenge(hosted_http_client, platform):
    response = hosted_http_client.post(
        f"{MCP_PATH}?session=1",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": JOBS_GET_CALL},
    )

    challenge = response.headers["www-authenticate"]
    assert f'resource_metadata="{SERVER_URL}{PROTECTED_RESOURCE_METADATA_PATH}{MCP_PATH}"' in challenge
    assert f'scope="{" ".join(SIGN_IN_SCOPES)}"' in challenge


@pytest.mark.parametrize("path", SIGN_IN_METADATA_PATHS)
def test_describe_sign_in(path, hosted_http_client):
    metadata = hosted_http_client.get(f"{path}?session=1").json()

    assert metadata["resource"] == f"{SERVER_URL}{MCP_PATH}"
    assert metadata["authorization_servers"] == [get_platform_url()]
    assert metadata["scopes_supported"] == SIGN_IN_SCOPES


def test_middleware_passes_on_what_is_not_http():
    app, receive, send = AsyncMock(), AsyncMock(), AsyncMock()
    middleware = SignInRequiredMiddleware(app, metadata_path=PROTECTED_RESOURCE_METADATA_PATH, scopes=SIGN_IN_SCOPES)
    scope = {"type": "lifespan"}

    asyncio.run(middleware(scope, receive, send))

    app.assert_awaited_once_with(scope, receive, send)


@pytest.mark.parametrize("case", PLATFORM_URL_CASES)
def test_get_platform_url(case, monkeypatch):
    for name, value in case["environment"].items():
        monkeypatch.setenv(name, value)

    assert get_platform_url() == case["platform_url"]


def test_call_without_http_request():
    context = request_ctx.set(RequestContext(request_id=1, meta=None, session=None, lifespan_context=None))
    try:
        with pytest.raises(ValueError, match=AUTH_TOKEN_HEADER):
            RequestHeaderCredentialSource().get_api_client()
    finally:
        request_ctx.reset(context)


@functools.cache
def get_server_summary(credential_source_name: str) -> dict:
    """
    Returns the tools and the instructions of a server started with the credential source.
    """
    environment = {
        **os.environ,
        CREDENTIAL_SOURCE_ENV_VAR: credential_source_name,
        "PYTHONPATH": os.pathsep.join(sys.path),
    }
    output = subprocess.run(
        [sys.executable, "-c", SERVER_SUMMARY_SCRIPT], env=environment, capture_output=True, text=True, check=True
    ).stdout
    return json.loads(output.splitlines()[-1])


@pytest.mark.parametrize("case", CREDENTIAL_SOURCE_CASES)
def test_server_tools_and_instructions(case):
    summary = get_server_summary(case["name"])

    assert {tool["name"] for tool in summary["tools"]} == TOOLS_OF_EVERY_SOURCE | case["sign_in_tools"]
    assert case["class"].sign_in_instruction in summary["instructions"]
    assert (RUN_EXAMPLES_COMMAND in summary["instructions"]) == case["tells_how_to_run_examples"]


@pytest.mark.parametrize("case", CREDENTIAL_SOURCE_CASES)
def test_server_tools_say_what_they_do(case):
    summary = get_server_summary(case["name"])
    hints_by_name = {tool["name"]: tool["annotations"] for tool in summary["tools"]}

    assert all(tool["title"] for tool in summary["tools"])
    assert all(hints["readOnlyHint"] is not None for hints in hints_by_name.values())
    # The OpenAI plugin directory asks for all three hints on every tool, with none left to its default.
    assert all(hints["destructiveHint"] is not None for hints in hints_by_name.values())
    assert all(hints["openWorldHint"] is False for hints in hints_by_name.values())
    for tool in API_CLIENT_TOOLS:
        assert hints_by_name[tool.__name__] == ANNOTATIONS_BY_OPERATION_TYPE[tool.operation_type].model_dump()
    for name, (is_read_only, is_destructive) in PINNED_TOOL_HINTS.items():
        assert (hints_by_name[name]["readOnlyHint"], hints_by_name[name]["destructiveHint"]) == (
            is_read_only,
            is_destructive,
        )
    assert all(hints_by_name[name]["readOnlyHint"] for name in EXAMPLE_TOOL_NAMES)
