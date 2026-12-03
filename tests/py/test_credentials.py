import json
import os
import subprocess
import sys

import pytest
from mat3ra.api_client.endpoints.jobs import JobEndpoints
from mcp.server.fastmcp import FastMCP
from mcp.server.lowlevel.server import request_ctx
from mcp.shared.context import RequestContext
from starlette.testclient import TestClient

from mat3ra.mcp_server import job
from mat3ra.mcp_server.credentials.environment import EnvironmentCredentialSource
from mat3ra.mcp_server.credentials.factory import CREDENTIAL_SOURCE_ENV_VAR, create_credential_source
from mat3ra.mcp_server.credentials.request import RequestHeaderCredentialSource
from mat3ra.mcp_server.credentials.utils import ACCOUNT_ID_HEADER, AUTH_TOKEN_HEADER, AUTHORIZATION_HEADER

SERVER_URL = "http://localhost:8000"
JOB_STATUS_REQUEST = (
    '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"job_status","arguments":{"job_id":"job-id"}}}'
)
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
CREDENTIAL_SOURCE_CASES = [
    {"name": "environment", "class": EnvironmentCredentialSource, "sign_in_tools": {"login"}},
    {"name": "request_headers", "class": RequestHeaderCredentialSource, "sign_in_tools": set()},
]
TOOLS_OF_EVERY_SOURCE = {
    "get_material",
    "save_material",
    "get_workflows",
    "create_job",
    "submit_job",
    "job_status",
    "get_property",
}
SERVER_SUMMARY_SCRIPT = """
import asyncio, json, runpy
from mat3ra.mcp_server.server import app
app.run = lambda transport: None
runpy.run_module("mat3ra.mcp_server")
tools = [tool.name for tool in asyncio.run(app.list_tools())]
print(json.dumps({"tools": tools, "instructions": app.instructions}))
"""


@pytest.fixture(scope="module")
def hosted_http_client():
    """
    HTTP client of a server that offers job_status the way the hosted server does: stateless, one POST per call.
    """
    hosted_app = FastMCP("mat3ra", stateless_http=True, json_response=True)
    hosted_app.add_tool(job.job_status)
    with TestClient(hosted_app.streamable_http_app(), base_url=SERVER_URL) as http_client:
        yield http_client


@pytest.fixture
def platform_credentials(monkeypatch):
    """
    Credentials of each request that reaches the platform's jobs endpoint, with the job tools reading request headers.
    """
    credentials = []

    def get_job(endpoints: JobEndpoints, job_id: str) -> dict:
        credentials.append(endpoints.auth.get_headers())
        return {"status": "finished", "compute": {}}

    monkeypatch.setattr(JobEndpoints, "get", get_job)
    monkeypatch.setattr(job, "credential_source", RequestHeaderCredentialSource())
    return credentials


def call_job_status(http_client: TestClient, headers: dict) -> dict:
    """
    Returns the result of a job_status call sent with the headers.
    """
    response = http_client.post(
        "/mcp",
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        content=JOB_STATUS_REQUEST,
    )
    return response.json()["result"]


@pytest.mark.parametrize("case", CREDENTIAL_SOURCE_CASES)
def test_create_credential_source(case):
    assert type(create_credential_source(case["name"])) is case["class"]


def test_create_credential_source_unknown():
    with pytest.raises(ValueError, match="request_headers"):
        create_credential_source("unknown")


def test_environment_api_client(client):
    assert EnvironmentCredentialSource().get_api_client() is client


@pytest.mark.parametrize("environment", ENVIRONMENT_CASES)
def test_each_caller_acts_as_itself(environment, hosted_http_client, platform_credentials, monkeypatch):
    for name, value in environment.items():
        monkeypatch.setenv(name, value)

    results = [call_job_status(hosted_http_client, caller) for caller in CALLERS]

    assert platform_credentials == CALLERS
    assert [json.loads(result["content"][0]["text"])["status"] for result in results] == ["finished", "finished"]


@pytest.mark.parametrize("case", SIGNED_IN_CASES)
def test_signed_in_caller(case, hosted_http_client, platform_credentials):
    result = call_job_status(hosted_http_client, case["headers"])

    assert not result.get("isError")
    assert platform_credentials == [case["platform_headers"]]


@pytest.mark.parametrize("headers", INCOMPLETE_HEADERS_CASES)
def test_incomplete_headers(headers, hosted_http_client, platform_credentials):
    result = call_job_status(hosted_http_client, headers)

    message = result["content"][0]["text"]
    assert result["isError"]
    assert ACCOUNT_ID_HEADER in message and AUTH_TOKEN_HEADER in message and AUTHORIZATION_HEADER in message
    assert platform_credentials == []


def test_call_without_http_request():
    context = request_ctx.set(RequestContext(request_id=1, meta=None, session=None, lifespan_context=None))
    try:
        with pytest.raises(ValueError, match=AUTH_TOKEN_HEADER):
            RequestHeaderCredentialSource().get_api_client()
    finally:
        request_ctx.reset(context)


@pytest.mark.parametrize("case", CREDENTIAL_SOURCE_CASES)
def test_server_tools_and_instructions(case):
    environment = {**os.environ, CREDENTIAL_SOURCE_ENV_VAR: case["name"], "PYTHONPATH": os.pathsep.join(sys.path)}

    output = subprocess.run(
        [sys.executable, "-c", SERVER_SUMMARY_SCRIPT], env=environment, capture_output=True, text=True, check=True
    ).stdout
    summary = json.loads(output.splitlines()[-1])

    assert set(summary["tools"]) == TOOLS_OF_EVERY_SOURCE | case["sign_in_tools"]
    assert case["class"].sign_in_instruction in summary["instructions"]
