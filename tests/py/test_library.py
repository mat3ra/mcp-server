from importlib.metadata import version

import pytest
from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import read_examples, search_examples
from mat3ra.mcp_server.utils.files import create_search_table, read_files

FILE_PATH = "espresso/examples/relax.py"
SOURCES_LINE_START = (
    "api-examples a6e0756418e562c32f22904cc3ad771d02c34626; espresso-tools 0123456789abcdef0123456789abcdef01234567; "
)


@pytest.fixture
def library_on_content(content_path, monkeypatch):
    """
    The library reading its files from content_path.
    """
    monkeypatch.setattr(library, "CONTENT_PATH", content_path)
    monkeypatch.setattr(library, "TEXT_BY_PATH", read_files(content_path))
    monkeypatch.setattr(library, "SEARCH_TABLE", create_search_table(library.TEXT_BY_PATH))


def test_read_examples_root(library_on_content):
    source_line, *rows = read_examples("").splitlines()
    assert source_line.startswith(SOURCES_LINE_START)
    assert f"mat3ra-made {version('mat3ra-made')}" in source_line
    assert rows == ["espresso/ (files: 2)", "made/ (files: 3)"]


def test_read_examples_root_without_content(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "CONTENT_PATH", tmp_path / "content")
    monkeypatch.setattr(library, "TEXT_BY_PATH", read_files(library.CONTENT_PATH))
    assert read_examples("") == ""


def test_read_examples_file(library_on_content, content_path):
    assert read_examples(f"/{FILE_PATH}") == (content_path / FILE_PATH).read_text()


def test_read_examples_folder(library_on_content):
    assert read_examples("espresso/examples") == FILE_PATH


def test_read_examples_unknown_path(library_on_content):
    with pytest.raises(ValueError) as error:
        read_examples("espresso/examples/missing.py")
    assert str(error.value) == (
        f"'espresso/examples/missing.py' is not in the library. 'espresso/examples' holds:\n{FILE_PATH}"
    )


def test_search_examples(library_on_content, monkeypatch):
    monkeypatch.setattr(library, "SEARCH_ROW_LIMIT", 1)
    assert search_examples("pw.x").splitlines() == [
        "espresso/README.md",
        "... files not shown: 1; they rank lower, and more specific words move the wanted file up.",
    ]
