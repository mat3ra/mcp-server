import json
from xml.etree import ElementTree

import pytest
from starlette.testclient import TestClient

from mat3ra.mcp_server.favicon import FAVICON_SVG
from mat3ra.mcp_server.material import get_material
from mat3ra.mcp_server.server import CALL_TOOL_REQUEST, app

SERVER_URL = "http://localhost:8000"


@pytest.fixture(scope="module")
def http_client():
    """
    Client of the server's HTTP app with its MCP session manager running.
    """
    with TestClient(app.streamable_http_app(), base_url=SERVER_URL) as client:
        yield client


def test_describe(http_client):
    response = http_client.get("/")

    assert response.headers["content-type"].startswith("text/plain")
    assert f"curl -s {SERVER_URL}/mcp " in response.text
    assert app.instructions in response.text


def test_favicon(http_client):
    response = http_client.get("/favicon.ico")

    assert response.headers["content-type"] == "image/svg+xml"
    assert response.text == FAVICON_SVG
    assert ElementTree.fromstring(response.text).tag == "{http://www.w3.org/2000/svg}svg"
    assert "prefers-color-scheme" in response.text


def test_call_tool(http_client):
    response = http_client.post(
        "/mcp",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        content=CALL_TOOL_REQUEST,
    )

    assert response.headers["content-type"] == "application/json"
    assert json.loads(response.json()["result"]["content"][0]["text"]) == get_material("nickel")
