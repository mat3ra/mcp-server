import html
from http import HTTPStatus
from unittest.mock import create_autospec
import re
from urllib.parse import unquote
from xml.etree import ElementTree

import mat3ra.notebooks as notebooks
import pytest
from mat3ra.mcp_server import server
from mat3ra.mcp_server.credentials.source import CredentialSource
from mat3ra.mcp_server.credentials.utils import PROTECTED_RESOURCE_METADATA_PATH
from mat3ra.mcp_server.examples import search_examples
from mat3ra.mcp_server.server import CALL_TOOL_REQUEST, OPENAI_APPS_CHALLENGE_PATH, Server, app
from mcp.types import ToolAnnotations
from starlette.testclient import TestClient

SERVER_URL = "http://localhost:8000"
DOCUMENTATION_URL = "https://docs.example.com/mcp-server/"
OPENAI_APPS_CHALLENGE = "token-issued-by-the-directory"
# A tool is refused unless it has a title and says whether it only reads.
UNLABELED_TOOL_CASES = [
    {"title": None, "annotations": ToolAnnotations(readOnlyHint=True), "missing": "title"},
    {"title": "Search the examples", "annotations": None, "missing": "readOnlyHint"},
    {"title": "Search the examples", "annotations": ToolAnnotations(destructiveHint=False), "missing": "readOnlyHint"},
]
SIGN_IN_METADATA_PATHS = [PROTECTED_RESOURCE_METADATA_PATH, f"{PROTECTED_RESOURCE_METADATA_PATH}/mcp"]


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


def test_verify_domain_for_openai(http_client, monkeypatch):
    assert http_client.get(OPENAI_APPS_CHALLENGE_PATH).status_code == HTTPStatus.NOT_FOUND

    monkeypatch.setattr(server, "OPENAI_APPS_CHALLENGE", OPENAI_APPS_CHALLENGE)
    response = http_client.get(OPENAI_APPS_CHALLENGE_PATH)

    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == OPENAI_APPS_CHALLENGE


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


@pytest.mark.parametrize("path", SIGN_IN_METADATA_PATHS)
def test_local_server_does_not_describe_sign_in(path, http_client):
    assert http_client.get(path).status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize("case", UNLABELED_TOOL_CASES)
def test_add_tool_without_title_or_hint(case):
    server = Server("mat3ra", credential_source=create_autospec(CredentialSource, instance=True))

    with pytest.raises(ValueError, match=f"search_examples.*{case['missing']}"):
        server.add_tool(search_examples, title=case["title"], annotations=case["annotations"])
