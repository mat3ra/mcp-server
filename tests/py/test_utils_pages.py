import json
from pathlib import Path

import pytest

from mat3ra.mcp_server.utils.pages import (
    find_pages,
    get_cell_text,
    get_folder_listing,
    read_notebook,
    read_page,
    read_pages,
)

VACANCY_PATH = "made/specific_examples/vacancy_boron_nitride.ipynb"
FORMATION_ENERGY_PATH = "made/specific_examples/vacancy_boron_nitride_formation_energy.ipynb"
VACANCY_TEXT = (
    "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022. Its formation energy is in the "
    "simulation.\n\n```python\nfrom mat3ra.made.tools.helpers import create_vacancy\n\nhelp(create_vacancy)\n```"
)
CELL_TEXT_CASES = [
    {"cell": {"cell_type": "markdown", "source": ["# Title\n", "Prose."]}, "text": "# Title\nProse."},
    {"cell": {"cell_type": "code", "source": "help(create_slab)\n"}, "text": "```python\nhelp(create_slab)\n```"},
]
NOTEBOOK = {
    "cells": [
        {"cell_type": "markdown", "source": "# Create a slab"},
        {"cell_type": "code", "source": " \n"},
        {"cell_type": "code", "source": "help(create_slab)"},
        {"cell_type": "markdown", "source": "Prose."},
    ]
}
MARKDOWN_WITH_FENCES = (
    "~~~bash\n# set the pseudopotential folder\n~~~\n# Relaxation\n\n!!! warning\n    Needs pw.x 7.2 or later.\n\n"
    "Runs pw.x on a slab."
)
PAGE_CASES = [
    {
        "path": VACANCY_PATH,
        "title": "Vacancy in boron nitride",
        "description": "A vacancy in h-BN, as in Bertoldo et al. 2022. Its formation energy is in the simulation.",
        "text": VACANCY_TEXT,
    },
    {
        "path": FORMATION_ENERGY_PATH,
        "title": "Formation energy of the defect",
        "description": "Computes the energy of the vacancy in h-BN.",
    },
    {
        "path": "espresso/README.md",
        "title": "Quantum ESPRESSO tools",
        "description": "Scripts that prepare pw.x inputs.",
        "text": "---\nrender_macros: true\n---\n# Quantum ESPRESSO tools\n\nScripts that prepare pw.x inputs.",
    },
    {
        "path": "espresso/examples/relax.py",
        "title": "relax",
        "description": "",
        "text": "```python\n# Moves the atoms to their lowest-energy positions with pw.x.\nprint('done')\n```",
    },
]
FOLDER_LISTING_CASES = [
    {"path": "", "row_limit": 100, "rows": ["espresso/ (pages: 2)", "made/ (pages: 3)"]},
    {
        "path": "espresso",
        "row_limit": 100,
        "rows": [
            "espresso/examples/ (pages: 1)",
            "espresso/README.md: Quantum ESPRESSO tools | Scripts that prepare pw.x inputs.",
        ],
    },
    {"path": "espresso/examples", "row_limit": 100, "rows": ["espresso/examples/relax.py: relax"]},
    {
        "path": "made",
        "row_limit": 100,
        "rows": [
            "made/specific_examples/ (pages: 2)",
            "made/create_slab.ipynb: Create a slab | Create a slab from a bulk material.",
        ],
    },
    {
        "path": "made",
        "row_limit": 1,
        "rows": ["made/specific_examples/ (pages: 2)", "... rows not shown: 1; narrow them with search_examples."],
    },
]
SEARCH_CASES = [
    {"query": "Bertoldo VACANCY", "paths": [VACANCY_PATH]},
    {"query": "formation energy", "paths": [FORMATION_ENERGY_PATH, VACANCY_PATH]},
    {"query": "h-BN", "paths": [VACANCY_PATH, FORMATION_ENERGY_PATH]},
    {"query": "pw.x", "paths": ["espresso/README.md", "espresso/examples/relax.py"]},
    {"query": "ESPRESSO tools", "paths": ["espresso/README.md"]},
    {"query": "relax", "paths": ["espresso/examples/relax.py"]},
    {"query": "vacancy slab", "paths": []},
]


@pytest.mark.parametrize("case", CELL_TEXT_CASES)
def test_get_cell_text(case):
    assert get_cell_text(case["cell"]) == case["text"]


def test_read_notebook():
    assert read_notebook(json.dumps(NOTEBOOK)) == "# Create a slab\n\n```python\nhelp(create_slab)\n```\n\nProse."


def test_read_page_prose():
    page = read_page(Path("docs/relaxation.md"), MARKDOWN_WITH_FENCES)
    assert (page["title"], page["description"]) == ("Relaxation", "Runs pw.x on a slab.")


@pytest.mark.parametrize("case", PAGE_CASES)
def test_read_pages(case, content_path):
    page = read_pages(content_path)[case["path"]]
    assert {key: page[key] for key in case} == case


def test_read_pages_without_content(tmp_path):
    assert read_pages(tmp_path / "content") == {}


@pytest.mark.parametrize("case", FOLDER_LISTING_CASES)
def test_get_folder_listing(case, content_path):
    assert get_folder_listing(read_pages(content_path), case["path"], case["row_limit"]).splitlines() == case["rows"]


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_find_pages(case, content_path):
    assert [page["path"] for page in find_pages(read_pages(content_path), case["query"])] == case["paths"]
