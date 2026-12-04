import asyncio
import json
from pathlib import Path

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import FOLDER_ROW_LIMIT, SEARCH_ROW_LIMIT, create_resource, read_doc, search_docs

EXAMPLES_FOLDER = Path(__file__).parent.parent / "fixtures" / "examples"
VACANCY_PATH = "examples/specific_examples/vacancy_boron_nitride"
VACANCY_TEXT = (
    "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022. Its formation energy is in the "
    "simulation.\n\n```python\nfrom mat3ra.made.tools.helpers import create_vacancy\n\nhelp(create_vacancy)\n```"
)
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
    {"path": "examples/create_slab", "text": ""},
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
    {"query": "vacancy slab", "rows": []},
]


@pytest.fixture
def examples(monkeypatch):
    """
    The library built from the four fixture notebooks.
    """
    monkeypatch.setattr(library, "PAGE_BY_PATH", library.read_pages(EXAMPLES_FOLDER))


@pytest.fixture
def generated_examples(monkeypatch, tmp_path):
    """
    The library built from a folder of a thousand generated notebooks.
    """
    (tmp_path / "examples" / "generated").mkdir(parents=True)
    for index in range(1000):
        cells = [{"cell_type": "markdown", "source": f"# Page {index:04d}\n\nGenerated page."}]
        (tmp_path / "examples" / "generated" / f"page_{index:04d}.ipynb").write_text(json.dumps({"cells": cells}))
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


def test_thousand_pages(generated_examples):
    folder_rows = read_doc("examples/generated").splitlines()
    search_rows = search_docs("generated").splitlines()

    assert read_doc("") == "examples/ (1000 pages): "
    assert (len(folder_rows), folder_rows[-1]) == (
        FOLDER_ROW_LIMIT + 1,
        "... 900 more rows: narrow them with search_docs.",
    )
    assert search_rows[-1] == f"... {1000 - SEARCH_ROW_LIMIT} more pages: add words to the query to narrow them."
    assert search_docs("0999") == "examples/generated/page_0999: Page 0999 | # Page 0999"
