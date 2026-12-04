import copy
import json
import os
import subprocess
import sys
from unittest.mock import MagicMock, create_autospec, patch

import pytest
import requests
from mat3ra.api_client.endpoints import BaseEndpoint
from mat3ra.ide.compute import Compute, QueueName
from mat3ra.jode import Job
from mat3ra.standata.materials import Materials
from mcp.server.fastmcp import FastMCP
from mcp.server.lowlevel.server import request_ctx
from mcp.shared.context import RequestContext
from starlette.testclient import TestClient

from mat3ra.mcp_server import job, material
from mat3ra.mcp_server.credentials.environment import EnvironmentCredentialSource
from mat3ra.mcp_server.credentials.factory import CREDENTIAL_SOURCE_ENV_VAR, create_credential_source
from mat3ra.mcp_server.credentials.request import RequestHeaderCredentialSource
from mat3ra.mcp_server.credentials.utils import ACCOUNT_ID_HEADER, AUTH_TOKEN_HEADER, AUTHORIZATION_HEADER

SERVER_URL = "http://localhost:8000"
JOB_STATUS_CALL = {"name": "job_status", "arguments": {"job_id": "job-id"}}
SAVE_MATERIAL_CALL = {"name": "save_material", "arguments": {"query": "nickel"}}
ACCOUNT_TOOL_CALLS = [
    SAVE_MATERIAL_CALL,
    {
        "name": "create_job",
        "arguments": {
            "material_ids": ["material-id"],
            "workflow_name": "total_energy",
            "job_name": "Job",
            "application_name": "espresso",
        },
    },
    {"name": "submit_job", "arguments": {"job_id": "job-id"}},
    JOB_STATUS_CALL,
    {"name": "get_property", "arguments": {"job_id": "job-id", "property_name": "total_energy"}},
]
PLATFORM_DATA_BY_REQUEST = {
    ("GET", "jobs/job-id"): {"status": "finished", "compute": {}},
    ("POST", "jobs/job-id/submit"): None,
    ("GET", "properties"): [],
    ("GET", "materials"): [],
    ("PUT", "materials/create"): {"_id": "material-id", "name": "Ni", "owner": {"slug": "account-slug"}},
    ("GET", "materials/material-id"): {**Materials.get_by_name_first_match("Silicon"), "_id": "material-id"},
    ("GET", "other/clusters"): [{"hostname": "cluster-001.mat3ra.com", "queues": []}],
    ("GET", "projects"): [{"_id": "project-id"}],
    ("PUT", "jobs/create"): Job(
        _id="job-id",
        name="Job",
        status="pre-submission",
        owner={"slug": "account-slug"},
        _project={"_id": "project-id", "slug": "project-slug"},
        compute=Compute(queue=QueueName.D).to_dict(),
    ).to_dict(),
}
BEARER_CALLERS = [
    {"headers": {AUTHORIZATION_HEADER: "Bearer access-token-of-alice"}, "account_id": "alice-account-id"},
    {"headers": {AUTHORIZATION_HEADER: "Bearer access-token-of-bob"}, "account_id": "bob-account-id"},
]
ACCOUNT_ID_BY_AUTHORIZATION = {
    caller["headers"][AUTHORIZATION_HEADER]: caller["account_id"] for caller in BEARER_CALLERS
}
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
    "search_docs",
    "read_doc",
    "get_script",
}
SERVER_SUMMARY_SCRIPT = """
import asyncio, json, runpy
from mat3ra.mcp_server import library
from mat3ra.mcp_server.server import app
app.run = lambda transport: None
library.add_pages = lambda: None
runpy.run_module("mat3ra.mcp_server")
tools = [tool.name for tool in asyncio.run(app.list_tools())]
print(json.dumps({"tools": tools, "instructions": app.instructions}))
"""


@pytest.fixture(scope="module")
def hosted_http_client():
    """
    HTTP client of a server that offers the account tools the way the hosted server does: stateless, one POST per call.
    """
    hosted_app = FastMCP("mat3ra", stateless_http=True, json_response=True)
    for tool in (material.save_material, job.create_job, job.submit_job, job.job_status, job.get_property):
        hosted_app.add_tool(tool)
    with TestClient(hosted_app.streamable_http_app(), base_url=SERVER_URL) as http_client:
        yield http_client


def get_platform_data(endpoint: BaseEndpoint, method: str, endpoint_path: str, params=None, data=None, headers=None):
    """
    Returns the data the platform answers an endpoint request with.
    """
    return copy.deepcopy(PLATFORM_DATA_BY_REQUEST[(method, endpoint_path)])


def get_users_me(url: str, headers: dict, timeout: int) -> MagicMock:
    """
    Returns the platform's answer to /users/me: the default account of whoever the headers sign in as.
    """
    account_id = ACCOUNT_ID_BY_AUTHORIZATION.get(headers.get(AUTHORIZATION_HEADER), headers.get(ACCOUNT_ID_HEADER))
    user_data = {"user": {"entity": {"defaultAccountId": account_id}}, "accounts": []}
    return MagicMock(json=MagicMock(return_value={"data": user_data}))


@pytest.fixture
def platform(monkeypatch):
    """
    The platform's endpoints and /users/me, mocked at the request, with the account tools reading request headers.
    """
    platform = {
        "endpoint_request": create_autospec(BaseEndpoint.request, side_effect=get_platform_data),
        "users_me": MagicMock(side_effect=get_users_me),
    }
    monkeypatch.setattr(BaseEndpoint, "request", platform["endpoint_request"])
    monkeypatch.setattr(requests, "get", platform["users_me"])
    monkeypatch.setattr(job, "credential_source", RequestHeaderCredentialSource())
    monkeypatch.setattr(material, "credential_source", RequestHeaderCredentialSource())
    return platform


def pop_platform_credentials(platform: dict) -> list[dict]:
    """
    Returns the credentials of each platform request since the last call: endpoint requests, then /users/me.
    """
    credentials = [call.args[0].auth.get_headers() for call in platform["endpoint_request"].call_args_list]
    credentials += [call.kwargs["headers"] for call in platform["users_me"].call_args_list]
    platform["endpoint_request"].reset_mock()
    platform["users_me"].reset_mock()
    return credentials


def get_owner_ids(platform: dict) -> list[str]:
    """
    Returns the owner account id each materials request names: in the query of a list, in the body of a create.
    """
    return [
        json.loads(call.kwargs["params"]["query"])["owner._id"]
        if call.args[1] == "GET"
        else json.loads(call.kwargs["data"])["owner"]["_id"]
        for call in platform["endpoint_request"].call_args_list
    ]


def call_tool(http_client: TestClient, headers: dict, tool_call: dict) -> dict:
    """
    Returns the result of a tool call sent with the headers.
    """
    response = http_client.post(
        "/mcp",
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": tool_call},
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


@pytest.mark.parametrize("environment", ENVIRONMENT_CASES)
def test_each_bearer_caller_saves_to_its_own_account(environment, hosted_http_client, platform, monkeypatch):
    for name, value in environment.items():
        monkeypatch.setenv(name, value)

    with patch.dict(os.environ):
        for caller in BEARER_CALLERS:
            result = call_tool(hosted_http_client, caller["headers"], SAVE_MATERIAL_CALL)
            owner_ids = get_owner_ids(platform)
            credentials = pop_platform_credentials(platform)

            assert not result.get("isError"), result["content"][0]["text"]
            assert [sent for sent in credentials if sent != caller["headers"]] == []
            assert owner_ids == [caller["account_id"], caller["account_id"]]


@pytest.mark.parametrize("case", SIGNED_IN_CASES)
def test_signed_in_caller(case, hosted_http_client, platform):
    result = call_tool(hosted_http_client, case["headers"], JOB_STATUS_CALL)

    assert not result.get("isError")
    assert pop_platform_credentials(platform) == [case["platform_headers"]]


@pytest.mark.parametrize("headers", INCOMPLETE_HEADERS_CASES)
def test_incomplete_headers(headers, hosted_http_client, platform):
    result = call_tool(hosted_http_client, headers, JOB_STATUS_CALL)

    message = result["content"][0]["text"]
    assert result["isError"]
    assert ACCOUNT_ID_HEADER in message and AUTH_TOKEN_HEADER in message and AUTHORIZATION_HEADER in message
    assert pop_platform_credentials(platform) == []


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
