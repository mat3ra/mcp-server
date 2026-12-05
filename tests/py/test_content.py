import asyncio

import pytest
from conftest import TEXT_BY_PATH
from mat3ra.mcp_server.content import create_resource

RESOURCE_CASES = [
    {"path": "espresso/examples/relax.py", "mime_type": "text/x-python", "title": None},
    {"path": "made/create_slab.md", "mime_type": "text/markdown", "title": "Create a slab"},
]


@pytest.mark.parametrize("case", RESOURCE_CASES)
def test_create_resource(case, notebooks_content):
    resource = create_resource(case["path"])

    assert (str(resource.uri), resource.mime_type, resource.title) == (
        f"mat3ra://{case['path']}",
        case["mime_type"],
        case["title"],
    )
    assert asyncio.run(resource.read()) == TEXT_BY_PATH[case["path"]]
