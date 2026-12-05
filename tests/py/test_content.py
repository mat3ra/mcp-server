import asyncio

import pytest

from mat3ra.mcp_server import content
from mat3ra.mcp_server.content import create_resource

RESOURCE_CASES = [
    {"path": "espresso/examples/relax.py", "mime_type": "text/x-python"},
    {"path": "made/create_slab.md", "mime_type": "text/markdown"},
]


@pytest.mark.parametrize("case", RESOURCE_CASES)
def test_create_resource(case, content_path, monkeypatch):
    monkeypatch.setattr(content, "CONTENT_PATH", content_path)
    resource = create_resource(case["path"])

    assert (str(resource.uri), resource.mime_type) == (f"mat3ra://{case['path']}", case["mime_type"])
    assert asyncio.run(resource.read()) == (content_path / case["path"]).read_text()
