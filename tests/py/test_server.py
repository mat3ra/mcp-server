import html
import json
import re
from urllib.parse import unquote
from xml.etree import ElementTree

import pytest
from starlette.testclient import TestClient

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
    text = html.unescape(response.text)

    assert response.headers["content-type"].startswith("text/html")
    assert f"\nMCP address: {SERVER_URL}/mcp\n" in text
    assert f"\ncurl -s {SERVER_URL}/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -d " in text
    assert f"-d '{CALL_TOOL_REQUEST}'\n" in text
    assert app.instructions in text
    assert "$" not in text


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
    assert json.loads(response.json()["result"]["content"][0]["text"]) == get_material("nickel")
