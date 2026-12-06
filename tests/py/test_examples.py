from importlib.metadata import version

import mat3ra.notebooks as notebooks
import pytest
from conftest import TEXT_BY_PATH
from mat3ra.mcp_server import examples, utils
from mat3ra.mcp_server.examples import read_examples, search_examples

FILE_PATH = "espresso/examples/relax.py"
FILES = [("made/create_slab.md", "Create a slab"), (FILE_PATH, "")]
OVERFLOW_ROW = "... files not shown: 1; they rank lower, and more specific words move the wanted file up."
SEARCH_CASES = [
    {"row_limit": 2, "rows": ["made/create_slab.md — Create a slab", FILE_PATH]},
    {"row_limit": 1, "rows": ["made/create_slab.md — Create a slab", OVERFLOW_ROW]},
]


def test_read_examples_root(notebooks_content):
    assert f"mat3ra-notebooks {version('mat3ra-notebooks')}" in read_examples("").splitlines()[0]


def test_read_examples_file(notebooks_content):
    assert read_examples(f"/{FILE_PATH}") == TEXT_BY_PATH[FILE_PATH]


def test_read_examples_folder(notebooks_content, monkeypatch):
    monkeypatch.setattr(utils, "FOLDER_ROW_LIMIT", 1)
    assert read_examples("made").splitlines() == [
        "made/specific_examples/ (files: 2)",
        "... rows not shown: 1; narrow them with search_examples.",
    ]


def test_read_examples_unknown_path(notebooks_content):
    with pytest.raises(ValueError) as error:
        read_examples("espresso/examples/missing.py")
    assert str(error.value) == (
        f"'espresso/examples/missing.py' is not in the library. 'espresso/examples' holds:\n{FILE_PATH}"
    )


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_search_examples(case, monkeypatch):
    monkeypatch.setattr(notebooks, "find_files", lambda query: FILES)
    monkeypatch.setattr(examples, "SEARCH_ROW_LIMIT", case["row_limit"])
    assert search_examples("slab").splitlines() == case["rows"]
