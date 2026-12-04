import asyncio
import json
from importlib.metadata import version

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import create_resource, read_doc, search_examples

EXAMPLES_COMMIT = "a6e0756418e562c32f22904cc3ad771d02c34626"
VACANCY_PATH = "examples/specific_examples/vacancy_boron_nitride"
VACANCY_TEXT = (
    "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022. Its formation energy is in the "
    "simulation.\n\n```python\nfrom mat3ra.made.tools.helpers import create_vacancy\n\nhelp(create_vacancy)\n```"
)
CELLS_BY_PATH = {
    "create_slab": [
        {"cell_type": "markdown", "source": ""},
        {"cell_type": "markdown", "source": "# Create a slab\n\nCreate a slab from a bulk material."},
        {"cell_type": "code", "source": "from mat3ra.made.tools.helpers import create_slab\n\nhelp(create_slab)"},
    ],
    "specific_examples/Introduction": [
        {
            "cell_type": "markdown",
            "source": "# Specific Examples\n\nStructures and simulations from publications.\n\n"
            "| [Vacancy in h-BN](vacancy_boron_nitride.ipynb) |",
        }
    ],
    "specific_examples/vacancy_boron_nitride": [
        {
            "cell_type": "markdown",
            "source": "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022. Its formation "
            "energy is in the simulation.",
        },
        {"cell_type": "code", "source": "from mat3ra.made.tools.helpers import create_vacancy\n\nhelp(create_vacancy)"},
    ],
    "specific_examples/vacancy_boron_nitride_SIMULATION": [
        {
            "cell_type": "markdown",
            "source": "# Formation energy of the defect\n\n> The QPOD database, 2022.\n\nComputes the energy of the vacancy in h-BN.",
        },
        {"cell_type": "code", "source": "from mat3ra.api_client import APIClient\n\nclient = APIClient.authenticate()"},
    ],
}
READ_DOC_CASES = [
    {
        "path": "examples",
        "text": "examples/specific_examples/ (3 pages): Structures and simulations from publications.\n"
        "examples/create_slab: Create a slab | Create a slab from a bulk material.",
    },
    {"path": f"{VACANCY_PATH}.ipynb", "text": f"Companion: {VACANCY_PATH}_SIMULATION (Formation energy of the defect)"},
    {"path": VACANCY_PATH, "text": f"Companion: {VACANCY_PATH}_SIMULATION (Formation energy of the defect)"},
    {"path": f"{VACANCY_PATH}_SIMULATION", "text": f"Companion: {VACANCY_PATH} (Vacancy in boron nitride)"},
    {"path": "examples/create_slab", "text": "# Create a slab"},
]
SEARCH_CASES = [
    {
        "query": "Bertoldo VACANCY",
        "rows": [
            f"{VACANCY_PATH}: Vacancy in boron nitride | A vacancy in h-BN, as in Bertoldo et al. 2022. Its "
            "formation energy is in the simulation."
        ],
    },
    {
        "query": "formation energy",
        "rows": [
            f"{VACANCY_PATH}_SIMULATION: Formation energy of the defect | Computes the energy of the vacancy in h-BN.",
            f"{VACANCY_PATH}: Vacancy in boron nitride | A vacancy in h-BN, as in Bertoldo et al. 2022. Its "
            "formation energy is in the simulation.",
        ],
    },
    {
        "query": "h-BN",
        "rows": [
            f"{VACANCY_PATH}: Vacancy in boron nitride | A vacancy in h-BN, as in Bertoldo et al. 2022. Its "
            "formation energy is in the simulation.",
            f"{VACANCY_PATH}_SIMULATION: Formation energy of the defect | Computes the energy of the vacancy in h-BN.",
            "examples/specific_examples/Introduction: Specific Examples | Structures and simulations from publications.",
        ],
    },
    {"query": "vacancy slab", "rows": []},
]


@pytest.fixture
def examples(tmp_path, monkeypatch):
    """
    The library read from a content folder of the four notebooks of CELLS_BY_PATH and the api-examples commit.
    """
    for path, cells in CELLS_BY_PATH.items():
        (tmp_path / f"{path}.ipynb").parent.mkdir(exist_ok=True)
        (tmp_path / f"{path}.ipynb").write_text(json.dumps({"cells": cells}))
    (tmp_path / library.COMMIT_FILE_NAME).write_text(f"{EXAMPLES_COMMIT}\n")
    monkeypatch.setattr(library, "CONTENT_PATH", tmp_path)
    monkeypatch.setattr(library, "PAGE_BY_PATH", library.read_pages())


def test_read_doc_root(examples):
    source_line, first_row = read_doc("").splitlines()[:2]
    assert source_line.startswith(f"api-examples {EXAMPLES_COMMIT}; ")
    assert f"mat3ra-made {version('mat3ra-made')}" in source_line
    assert first_row == "examples/ (4 pages): "


def test_read_doc_root_without_content(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "CONTENT_PATH", tmp_path / "content")
    monkeypatch.setattr(library, "PAGE_BY_PATH", library.read_pages())
    assert read_doc("") == ""


@pytest.mark.parametrize("case", READ_DOC_CASES)
def test_read_doc(case, examples):
    assert read_doc(case["path"]).startswith(case["text"])


def test_read_doc_page_text(examples):
    assert read_doc(VACANCY_PATH).split("\n\n", 1)[1] == VACANCY_TEXT


def test_read_doc_unknown_path(examples):
    with pytest.raises(ValueError) as error:
        read_doc("examples/specific_examples/missing/page")
    assert str(error.value).startswith("'examples/specific_examples/missing/page' is not in the library. ")
    assert f"'examples/specific_examples' holds:\n{read_doc('examples/specific_examples')}" in str(error.value)


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_search_examples(case, examples):
    assert search_examples(case["query"]).splitlines() == case["rows"]


def test_resource(examples):
    resource = create_resource(VACANCY_PATH)

    assert (str(resource.uri), resource.name) == (f"mat3ra://{VACANCY_PATH}", "Vacancy in boron nitride")
    assert asyncio.run(resource.read()) == read_doc(VACANCY_PATH)


def test_row_limits(examples, monkeypatch):
    monkeypatch.setattr(library, "FOLDER_ROW_LIMIT", 1)
    monkeypatch.setattr(library, "SEARCH_ROW_LIMIT", 1)
    assert read_doc("examples").splitlines()[1:] == ["... 1 more rows: narrow them with search_examples."]
    assert search_examples("formation energy").splitlines()[1:] == [
        "... 1 more pages: add words to the query to narrow them."
    ]
