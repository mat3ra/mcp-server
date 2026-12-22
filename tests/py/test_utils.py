import asyncio

import pytest
from conftest import TEXT_BY_PATH
from mat3ra.api_client.mcp import get_tools
from mat3ra.mcp_server.utils import create_resource, get_tool_annotations, get_tool_title

RESOURCE_CASES = [
    {"path": "espresso/examples/relax.py", "mime_type": "text/x-python", "title": None},
    {"path": "made/create_slab.md", "mime_type": "text/markdown", "title": "Create a slab"},
]

READING_TOOL_NAMES = {
    "bank_materials_list",
    "bank_workflows_list",
    "charges_get_by_job",
    "clusters_list",
    "jobs_build_compute_config",
    "jobs_get",
    "jobs_get_page_url",
    "jobs_get_summary",
    "jobs_list_files",
    "jobs_read_file",
    "materials_get",
    "materials_get_page_url",
    "materials_list",
    "projects_list",
    "properties_get_for_job",
    "properties_list_for_job",
    "read_examples",
    "search_examples",
    "workflows_get",
    "workflows_get_page_url",
    "workflows_list",
}
TOOL_NAMES = [tool.__name__ for tool in get_tools(None)] + ["search_examples", "read_examples", "login"]
UNCLEAR_TOOL_NAMES = ["materials_export", "jobs_get_or_create"]


@pytest.mark.parametrize("case", RESOURCE_CASES)
def test_create_resource(case, notebooks_content):
    resource = create_resource(case["path"])

    assert (str(resource.uri), resource.mime_type, resource.title) == (
        f"mat3ra://{case['path']}",
        case["mime_type"],
        case["title"],
    )
    assert asyncio.run(resource.read()) == TEXT_BY_PATH[case["path"]]


@pytest.mark.parametrize("name", TOOL_NAMES)
def test_get_tool_annotations(name):
    annotations = get_tool_annotations(name)

    assert annotations.readOnlyHint == (name in READING_TOOL_NAMES)
    assert annotations.destructiveHint != annotations.readOnlyHint


@pytest.mark.parametrize("name", UNCLEAR_TOOL_NAMES)
def test_get_tool_annotations_of_unclear_name(name):
    with pytest.raises(ValueError, match=name):
        get_tool_annotations(name)


def test_get_tool_title():
    assert get_tool_title("jobs_read_file") == "Jobs read file"
