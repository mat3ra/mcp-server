import runpy
import sys
from unittest.mock import MagicMock

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.server import app

MAIN_CASES = [{"arguments": [], "transport": "stdio"}, {"arguments": ["http"], "transport": "streamable-http"}]


@pytest.mark.parametrize("case", MAIN_CASES)
def test_main(case, monkeypatch):
    run = MagicMock()
    monkeypatch.setattr(app, "run", run)
    monkeypatch.setattr(library, "add_pages", MagicMock())
    monkeypatch.setattr(sys, "argv", ["mat3ra.mcp_server", *case["arguments"]])

    runpy.run_module("mat3ra.mcp_server")

    run.assert_called_once_with(transport=case["transport"])


def test_host(monkeypatch):
    monkeypatch.setenv("FASTMCP_HOST", "0.0.0.0")

    server = runpy.run_module("mat3ra.mcp_server.server")

    assert server["app"].settings.host == "0.0.0.0"
