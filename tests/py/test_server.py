import html
import json
import os
import re
import subprocess
import sys
from urllib.parse import unquote
from xml.etree import ElementTree

import mat3ra.notebooks as notebooks
import pytest
from mat3ra.mcp_server import server
from mat3ra.mcp_server.examples import search_examples
from mat3ra.mcp_server.server import CALL_TOOL_REQUEST, app
from starlette.testclient import TestClient
from test_credentials import SERVER_SUMMARY_SCRIPT

SERVER_URL = "http://localhost:8000"
DOCUMENTATION_URL = "https://docs.example.com/mcp-server/"


@pytest.fixture(scope="module")
def http_client():
    """
    Client of the server's HTTP app with its MCP session manager running.
    """
    with TestClient(app.streamable_http_app(), base_url=SERVER_URL) as client:
        yield client


def test_describe(http_client):
    response = http_client.get("/")
    text = html.unescape(response.text)

    assert response.headers["content-type"].startswith("text/html")
    assert http_client.get("/llms.txt").text in text


def test_describe_redirects_to_documentation(http_client, monkeypatch):
    monkeypatch.setattr(server, "DOCUMENTATION_URL", DOCUMENTATION_URL)

    response = http_client.get("/", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"] == DOCUMENTATION_URL
    assert http_client.get("/llms.txt").status_code == 200


def test_describe_as_text(http_client):
    response = http_client.get("/llms.txt")
    lines = response.text.splitlines()

    assert response.headers["content-type"].startswith("text/plain")
    assert f"MCP address: {SERVER_URL}/mcp" in lines
    assert (
        f"curl -s {SERVER_URL}/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' "
        f"-d '{CALL_TOOL_REQUEST}'" in lines
    )
    assert lines[-1] == app.instructions
    assert "$" not in response.text


def test_favicon(http_client):
    page = http_client.get("/").text
    icon_url = re.search(r'<link rel="icon" type="image/svg\+xml" href="data:image/svg\+xml,([^"]+)"', page).group(1)
    icon = unquote(icon_url)

    assert ElementTree.fromstring(icon).tag == "{http://www.w3.org/2000/svg}svg"
    assert "prefers-color-scheme" in icon


def test_call_tool(http_client):
    response = http_client.post(
        "/mcp",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        content=CALL_TOOL_REQUEST,
    )

    assert response.headers["content-type"] == "application/json"
    assert response.json()["result"]["content"][0]["text"] == search_examples("silicon")


def test_instructions_name_examples_the_library_has():
    paths = re.findall(r"api/[\w/.-]+\.md", app.instructions)

    assert paths
    assert set(paths) <= set(notebooks.TEXT_BY_PATH)


@pytest.mark.parametrize(
    "api_environment, job_page",
    [
        ({}, "https://platform.mat3ra.com/<owner.slug>/projects/<_project.slug>/jobs/<_id>;"),
        (
            {"API_HOST": "localhost", "API_PORT": "3000", "API_SECURE": "false"},
            "http://localhost:3000/<owner.slug>/projects/<_project.slug>/jobs/<_id>;",
        ),
    ],
)
def test_instructions_give_the_job_page(api_environment, job_page):
    environment = {k: v for k, v in os.environ.items() if not k.startswith("API_")}
    environment.update(api_environment, PYTHONPATH=os.pathsep.join(sys.path))

    output = subprocess.run(
        [sys.executable, "-c", SERVER_SUMMARY_SCRIPT], env=environment, capture_output=True, text=True, check=True
    ).stdout
    summary = json.loads(output.splitlines()[-1])

    assert job_page in summary["instructions"]
