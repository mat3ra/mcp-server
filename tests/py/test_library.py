import asyncio
from importlib.metadata import version

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import create_resource, read_doc, search_examples
from mat3ra.mcp_server.utils.pages import read_pages

PAGE_PATH = "espresso/examples/relax.py"
SOURCES_LINE_START = (
    "api-examples a6e0756418e562c32f22904cc3ad771d02c34626; espresso-tools 0123456789abcdef0123456789abcdef01234567; "
)


@pytest.fixture
def library_on_content(content_path, monkeypatch):
    """
    The library reading its pages from content_path.
    """
    monkeypatch.setattr(library, "CONTENT_PATH", content_path)
    monkeypatch.setattr(library, "PAGE_BY_PATH", read_pages(content_path))


def test_read_doc_root(library_on_content):
    source_line, *rows = read_doc("").splitlines()
    assert source_line.startswith(SOURCES_LINE_START)
    assert f"mat3ra-made {version('mat3ra-made')}" in source_line
    assert rows == ["espresso/ (pages: 2)", "made/ (pages: 3)"]


def test_read_doc_root_without_content(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "CONTENT_PATH", tmp_path / "content")
    monkeypatch.setattr(library, "PAGE_BY_PATH", read_pages(library.CONTENT_PATH))
    assert read_doc("") == ""


def test_read_doc_page(library_on_content):
    assert read_doc(f"/{PAGE_PATH}") == library.PAGE_BY_PATH[PAGE_PATH]["text"]


def test_read_doc_folder(library_on_content):
    assert read_doc("espresso/examples") == "espresso/examples/relax.py: relax"


def test_read_doc_unknown_path(library_on_content):
    with pytest.raises(ValueError) as error:
        read_doc("espresso/examples/missing.py")
    assert str(error.value) == (
        "'espresso/examples/missing.py' is not in the library. 'espresso/examples' holds:\n"
        "espresso/examples/relax.py: relax"
    )


def test_search_examples(library_on_content, monkeypatch):
    monkeypatch.setattr(library, "SEARCH_ROW_LIMIT", 1)
    assert search_examples("pw.x").splitlines() == [
        "espresso/README.md: Quantum ESPRESSO tools | Scripts that prepare pw.x inputs.",
        "... pages not shown: 1; add words to the query to narrow them.",
    ]


def test_resource(library_on_content):
    resource = create_resource(PAGE_PATH)

    assert (str(resource.uri), resource.name) == (f"mat3ra://{PAGE_PATH}", "relax")
    assert asyncio.run(resource.read()) == read_doc(PAGE_PATH)
