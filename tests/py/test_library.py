import asyncio
from importlib.metadata import version

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import create_resource, get_source_line, read_doc, search_examples
from mat3ra.mcp_server.utils.pages import get_folder_listing, read_pages

VACANCY_PATH = "made/specific_examples/vacancy_boron_nitride.ipynb"
PAGE_CASES = [
    {"path": VACANCY_PATH, "title": "Vacancy in boron nitride"},
    {"path": "espresso/README.md", "title": "Quantum ESPRESSO tools"},
    {"path": "espresso/examples/relax.py", "title": "relax"},
]
FOLDER_PATHS = ["made", "espresso", "espresso/examples"]


@pytest.fixture
def examples(content_path, monkeypatch):
    """
    The library read from the content folder of content_path.
    """
    monkeypatch.setattr(library, "CONTENT_PATH", content_path)
    monkeypatch.setattr(library, "PAGE_BY_PATH", read_pages(content_path))


def test_get_source_line(content_path):
    source_line = get_source_line(content_path)
    assert source_line.startswith(
        "api-examples a6e0756418e562c32f22904cc3ad771d02c34626; espresso-tools 0123456789abcdef0123456789abcdef01234567; "
    )
    assert f"mat3ra-made {version('mat3ra-made')}" in source_line


def test_read_doc_root(examples):
    listing = get_folder_listing(library.PAGE_BY_PATH, "", library.FOLDER_ROW_LIMIT)
    assert read_doc("") == f"{get_source_line(library.CONTENT_PATH)}\n{listing}"


def test_read_doc_root_without_content(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "CONTENT_PATH", tmp_path / "content")
    monkeypatch.setattr(library, "PAGE_BY_PATH", read_pages(library.CONTENT_PATH))
    assert read_doc("") == ""


@pytest.mark.parametrize("case", PAGE_CASES)
def test_read_doc_page(case, examples):
    assert read_doc(f"/{case['path']}") == library.PAGE_BY_PATH[case["path"]]["text"]


@pytest.mark.parametrize("path", FOLDER_PATHS)
def test_read_doc_folder(path, examples):
    assert read_doc(path) == get_folder_listing(library.PAGE_BY_PATH, path, library.FOLDER_ROW_LIMIT)


def test_read_doc_unknown_path(examples):
    with pytest.raises(ValueError) as error:
        read_doc("espresso/examples/missing.py")
    assert str(error.value) == (
        "'espresso/examples/missing.py' is not in the library. "
        f"'espresso/examples' holds:\n{read_doc('espresso/examples')}"
    )


def test_search_examples(examples, monkeypatch):
    monkeypatch.setattr(library, "SEARCH_ROW_LIMIT", 1)
    assert search_examples("pw.x").splitlines() == [
        "espresso/README.md: Quantum ESPRESSO tools | Scripts that prepare pw.x inputs.",
        "... 1 of 2 pages shown: add words to the query to narrow them.",
    ]


@pytest.mark.parametrize("case", PAGE_CASES)
def test_resource(case, examples):
    resource = create_resource(case["path"])

    assert (str(resource.uri), resource.name) == (f"mat3ra://{case['path']}", case["title"])
    assert asyncio.run(resource.read()) == read_doc(case["path"])
