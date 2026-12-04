import asyncio

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import create_resource, read_doc, search_examples
from mat3ra.mcp_server.utils.content import get_folder_listing, get_page_text, get_source_line, read_pages

EXAMPLES_PATH = "api-examples/other/materials_designer"
VACANCY_PATH = f"{EXAMPLES_PATH}/specific_examples/vacancy_boron_nitride"
READ_DOC_CASES = [
    {"path": VACANCY_PATH, "page_path": VACANCY_PATH},
    {"path": f"/{VACANCY_PATH}.ipynb", "page_path": VACANCY_PATH},
    {"path": "espresso-tools/README.md", "page_path": "espresso-tools/README.md"},
]


@pytest.fixture
def examples(content_path, monkeypatch):
    """
    The library read from the content folder of content_path.
    """
    monkeypatch.setattr(library, "CONTENT_PATH", content_path)
    monkeypatch.setattr(library, "PAGE_BY_PATH", read_pages(content_path))


def test_read_doc_root(examples):
    listing = get_folder_listing(library.PAGE_BY_PATH, "", library.FOLDER_ROW_LIMIT)
    assert read_doc("") == f"{get_source_line(library.CONTENT_PATH)}\n{listing}"


def test_read_doc_root_without_content(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "CONTENT_PATH", tmp_path / "content")
    monkeypatch.setattr(library, "PAGE_BY_PATH", read_pages(library.CONTENT_PATH))
    assert read_doc("") == ""


@pytest.mark.parametrize("case", READ_DOC_CASES)
def test_read_doc_page(case, examples):
    assert read_doc(case["path"]) == get_page_text(library.PAGE_BY_PATH, case["page_path"])


def test_read_doc_folder(examples):
    assert read_doc(EXAMPLES_PATH) == get_folder_listing(library.PAGE_BY_PATH, EXAMPLES_PATH, library.FOLDER_ROW_LIMIT)


def test_read_doc_unknown_path(examples):
    with pytest.raises(ValueError) as error:
        read_doc(f"{EXAMPLES_PATH}/specific_examples/missing/page")
    assert str(error.value) == (
        f"'{EXAMPLES_PATH}/specific_examples/missing/page' is not in the library. "
        f"'{EXAMPLES_PATH}/specific_examples' holds:\n{read_doc(f'{EXAMPLES_PATH}/specific_examples')}"
    )


def test_search_examples(examples, monkeypatch):
    monkeypatch.setattr(library, "SEARCH_ROW_LIMIT", 1)
    assert search_examples("formation energy").splitlines() == [
        f"{VACANCY_PATH}_SIMULATION: Formation energy of the defect | Computes the energy of the vacancy in h-BN.",
        "... 1 more pages: add words to the query to narrow them.",
    ]


def test_resource(examples):
    resource = create_resource(VACANCY_PATH)

    assert (str(resource.uri), resource.name) == (f"mat3ra://{VACANCY_PATH}", "Vacancy in boron nitride")
    assert asyncio.run(resource.read()) == read_doc(VACANCY_PATH)
