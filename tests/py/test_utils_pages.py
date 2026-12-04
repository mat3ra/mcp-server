import pytest

from mat3ra.mcp_server.utils.pages import find_pages, get_folder_listing, read_pages

VACANCY_PATH = "made/specific_examples/vacancy_boron_nitride.md"
FORMATION_ENERGY_PATH = "made/specific_examples/vacancy_boron_nitride_formation_energy.md"
PAGE_PATHS = [
    "espresso/README.md",
    "espresso/examples/relax.py",
    "made/create_slab.md",
    VACANCY_PATH,
    FORMATION_ENERGY_PATH,
]
FOLDER_LISTING_CASES = [
    {"path": "", "row_limit": 100, "rows": ["espresso/ (pages: 2)", "made/ (pages: 3)"]},
    {"path": "espresso", "row_limit": 100, "rows": ["espresso/examples/ (pages: 1)", "espresso/README.md"]},
    {"path": "made", "row_limit": 100, "rows": ["made/specific_examples/ (pages: 2)", "made/create_slab.md"]},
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
    {"query": "relax", "paths": ["espresso/examples/relax.py"]},
    {"query": "vacancy slab", "paths": []},
]


def test_read_pages(content_path):
    text_by_path = read_pages(content_path)
    assert list(text_by_path) == PAGE_PATHS
    assert text_by_path["espresso/README.md"] == (content_path / "espresso/README.md").read_text()


def test_read_pages_without_content(tmp_path):
    assert read_pages(tmp_path / "content") == {}


@pytest.mark.parametrize("case", FOLDER_LISTING_CASES)
def test_get_folder_listing(case, content_path):
    assert get_folder_listing(read_pages(content_path), case["path"], case["row_limit"]).splitlines() == case["rows"]


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_find_pages(case, content_path):
    assert find_pages(read_pages(content_path), case["query"]) == case["paths"]
