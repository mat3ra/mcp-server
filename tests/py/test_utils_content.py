from importlib.metadata import version

import pytest

from mat3ra.mcp_server.utils.content import find_pages, get_folder_listing, get_page_text, get_source_line, read_pages

EXAMPLES_PATH = "api-examples/other/materials_designer"
VACANCY_PATH = f"{EXAMPLES_PATH}/specific_examples/vacancy_boron_nitride"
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
        "path": "espresso-tools/README.md",
        "title": "Quantum ESPRESSO tools",
        "description": "Scripts that prepare pw.x inputs.",
        "text": "# Quantum ESPRESSO tools\n\nScripts that prepare pw.x inputs.",
    },
    {
        "path": "espresso-tools/relax.py",
        "title": "relax",
        "description": "",
        "text": "# Relaxes a structure with pw.x.\nprint('relax')\n",
    },
]
PAGE_TEXT_CASES = [
    {"path": VACANCY_PATH, "text": f"Companion: {VACANCY_PATH}_SIMULATION (Formation energy of the defect)\n\n"},
    {"path": f"{VACANCY_PATH}_SIMULATION", "text": f"Companion: {VACANCY_PATH} (Vacancy in boron nitride)\n\n"},
    {"path": f"{EXAMPLES_PATH}/create_slab", "text": ""},
]
FOLDER_LISTING_CASES = [
    {"path": "", "row_limit": 100, "rows": ["api-examples/ (4 pages): ", "espresso-tools/ (2 pages): "]},
    {
        "path": "espresso-tools",
        "row_limit": 100,
        "rows": [
            "espresso-tools/README.md: Quantum ESPRESSO tools | Scripts that prepare pw.x inputs.",
            "espresso-tools/relax.py: relax | ",
        ],
    },
    {
        "path": EXAMPLES_PATH,
        "row_limit": 100,
        "rows": [
            f"{EXAMPLES_PATH}/specific_examples/ (3 pages): Structures and simulations from publications.",
            f"{EXAMPLES_PATH}/create_slab: Create a slab | Create a slab from a bulk material.",
        ],
    },
    {
        "path": EXAMPLES_PATH,
        "row_limit": 1,
        "rows": [
            f"{EXAMPLES_PATH}/specific_examples/ (3 pages): Structures and simulations from publications.",
            "... 1 more rows: narrow them with search_examples.",
        ],
    },
]
SEARCH_CASES = [
    {"query": "Bertoldo VACANCY", "paths": [VACANCY_PATH]},
    {"query": "formation energy", "paths": [f"{VACANCY_PATH}_SIMULATION", VACANCY_PATH]},
    {
        "query": "h-BN",
        "paths": [VACANCY_PATH, f"{VACANCY_PATH}_SIMULATION", f"{EXAMPLES_PATH}/specific_examples/Introduction"],
    },
    {"query": "pw.x", "paths": ["espresso-tools/README.md", "espresso-tools/relax.py"]},
    {"query": "vacancy slab", "paths": []},
]


@pytest.mark.parametrize("case", PAGE_CASES)
def test_read_pages(case, content_path):
    page = read_pages(content_path)[case["path"]]
    assert {key: page[key] for key in case} == case


def test_read_pages_without_content(tmp_path):
    assert read_pages(tmp_path / "content") == {}


def test_get_source_line(content_path):
    source_line = get_source_line(content_path)
    assert source_line.startswith(
        "api-examples a6e0756418e562c32f22904cc3ad771d02c34626; espresso-tools 0123456789abcdef0123456789abcdef01234567; "
    )
    assert f"mat3ra-made {version('mat3ra-made')}" in source_line


@pytest.mark.parametrize("case", PAGE_TEXT_CASES)
def test_get_page_text(case, content_path):
    page_by_path = read_pages(content_path)
    assert get_page_text(page_by_path, case["path"]) == case["text"] + page_by_path[case["path"]]["text"]


@pytest.mark.parametrize("case", FOLDER_LISTING_CASES)
def test_get_folder_listing(case, content_path):
    assert get_folder_listing(read_pages(content_path), case["path"], case["row_limit"]).splitlines() == case["rows"]


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_find_pages(case, content_path):
    assert [page["path"] for page in find_pages(read_pages(content_path), case["query"])] == case["paths"]
