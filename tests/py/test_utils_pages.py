import pytest

from mat3ra.mcp_server.utils.pages import find_pages, get_folder_listing, read_pages

VACANCY_PATH = "made/specific_examples/vacancy_boron_nitride.ipynb"
SIMULATION_PATH = "made/specific_examples/vacancy_boron_nitride_SIMULATION.ipynb"
VACANCY_TEXT = (
    "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022. Its formation energy is in the "
    "simulation.\n\n```python\nfrom mat3ra.made.tools.helpers import create_vacancy\n\nhelp(create_vacancy)\n```"
)
PAGE_CASES = [
    {
        "path": VACANCY_PATH,
        "title": "Vacancy in boron nitride",
        "description": "A vacancy in h-BN, as in Bertoldo et al. 2022. Its formation energy is in the simulation.",
        "text": VACANCY_TEXT,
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
        "text": "```python\n# Relaxes a structure with pw.x.\nprint('relax')\n\n```",
    },
]
FOLDER_LISTING_CASES = [
    {"path": "", "row_limit": 100, "rows": ["espresso/ (2 pages)", "made/ (3 pages)"]},
    {
        "path": "espresso",
        "row_limit": 100,
        "rows": [
            "espresso/examples/ (1 pages)",
            "espresso/README.md: Quantum ESPRESSO tools | Scripts that prepare pw.x inputs.",
        ],
    },
    {
        "path": "made",
        "row_limit": 100,
        "rows": [
            "made/specific_examples/ (2 pages)",
            "made/create_slab.ipynb: Create a slab | Create a slab from a bulk material.",
        ],
    },
    {
        "path": "made",
        "row_limit": 1,
        "rows": ["made/specific_examples/ (2 pages)", "... 1 more rows: narrow them with search_examples."],
    },
]
SEARCH_CASES = [
    {"query": "Bertoldo VACANCY", "paths": [VACANCY_PATH]},
    {"query": "formation energy", "paths": [SIMULATION_PATH, VACANCY_PATH]},
    {"query": "h-BN", "paths": [VACANCY_PATH, SIMULATION_PATH]},
    {"query": "pw.x", "paths": ["espresso/README.md", "espresso/examples/relax.py"]},
    {"query": "ESPRESSO tools", "paths": ["espresso/README.md"]},
    {"query": "vacancy slab", "paths": []},
]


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
