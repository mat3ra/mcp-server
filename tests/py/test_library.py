import asyncio
import json

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import create_resource, read_doc, search_docs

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
    {"path": "", "text": "examples/ (4 pages): "},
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
def examples(monkeypatch, tmp_path):
    """
    The library built from the four notebooks of CELLS_BY_PATH.
    """
    (tmp_path / "examples" / "specific_examples").mkdir(parents=True)
    for path, cells in CELLS_BY_PATH.items():
        (tmp_path / "examples" / f"{path}.ipynb").write_text(json.dumps({"cells": cells}))
    monkeypatch.setattr(library, "PAGE_BY_PATH", library.read_pages(tmp_path / "examples"))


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
def test_search_docs(case, examples):
    assert search_docs(case["query"]).splitlines() == case["rows"]


def test_resource(examples):
    resource = create_resource(VACANCY_PATH)

    assert (str(resource.uri), resource.name) == (f"mat3ra://{VACANCY_PATH}", "Vacancy in boron nitride")
    assert asyncio.run(resource.read()) == read_doc(VACANCY_PATH)


def test_row_limits(examples, monkeypatch):
    monkeypatch.setattr(library, "FOLDER_ROW_LIMIT", 1)
    monkeypatch.setattr(library, "SEARCH_ROW_LIMIT", 1)
    assert read_doc("examples").splitlines()[1:] == ["... 1 more rows: narrow them with search_docs."]
    assert search_docs("formation energy").splitlines()[1:] == [
        "... 1 more pages: add words to the query to narrow them."
    ]
