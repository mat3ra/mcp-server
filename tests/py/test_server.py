import html
import importlib
import json
import re
from urllib.parse import unquote
from xml.etree import ElementTree

import mat3ra.notebooks as notebooks
import pytest
from mat3ra.mcp_server import server
from mat3ra.mcp_server.examples import search_examples
from mat3ra.mcp_server.server import CALL_TOOL_REQUEST, app
from starlette.testclient import TestClient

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


@pytest.fixture
def reload_server_with_environment(monkeypatch):
    """
    Reloads the server module under the API environment given, and again under the original one afterwards.
    """

    def reload(host=None, port=None, secure=None):
        for name, value in {"API_HOST": host, "API_PORT": port, "API_SECURE": secure}.items():
            if value is None:
                monkeypatch.delenv(name, raising=False)
            else:
                monkeypatch.setenv(name, value)
        return importlib.reload(server)

    yield reload
    monkeypatch.undo()
    importlib.reload(server)


def test_instructions_give_the_job_page_of_the_platform(reload_server_with_environment):
    reloaded = reload_server_with_environment()

    assert "https://platform.mat3ra.com/<owner.slug>/projects/<_project.slug>/jobs/<_id>;" in reloaded.app.instructions


def test_instructions_give_the_job_page_of_the_client_host(reload_server_with_environment):
    reloaded = reload_server_with_environment("localhost", "3000", "false")

    assert "http://localhost:3000/<owner.slug>/projects/<_project.slug>/jobs/<_id>;" in reloaded.app.instructions
