import pytest

from mat3ra.mcp_server.utils.files import create_search_table, find_files, get_folder_listing, read_files

VACANCY_PATH = "made/specific_examples/vacancy_boron_nitride.md"
FORMATION_ENERGY_PATH = "made/specific_examples/vacancy_boron_nitride_formation_energy.md"
FILE_PATHS = [
    "espresso/README.md",
    "espresso/examples/relax.py",
    "made/create_slab.md",
    VACANCY_PATH,
    FORMATION_ENERGY_PATH,
]
FOLDER_LISTING_CASES = [
    {"path": "", "row_limit": 100, "rows": ["espresso/ (files: 2)", "made/ (files: 3)"]},
    {"path": "espresso", "row_limit": 100, "rows": ["espresso/examples/ (files: 1)", "espresso/README.md"]},
    {"path": "made", "row_limit": 100, "rows": ["made/specific_examples/ (files: 2)", "made/create_slab.md"]},
    {
        "path": "made",
        "row_limit": 1,
        "rows": ["made/specific_examples/ (files: 2)", "... rows not shown: 1; narrow them with search_examples."],
    },
]
SEARCH_CASES = [
    {"query": "Bertoldo VACANCY", "paths": [VACANCY_PATH, FORMATION_ENERGY_PATH]},
    {"query": "formation energy", "paths": [FORMATION_ENERGY_PATH, VACANCY_PATH, "espresso/examples/relax.py"]},
    {"query": "h-BN", "paths": [FORMATION_ENERGY_PATH, VACANCY_PATH]},
    {"query": "pw.x", "paths": ["espresso/README.md", "espresso/examples/relax.py"]},
    {"query": "relax", "paths": ["espresso/examples/relax.py"]},
    {"query": "vacancy slab", "paths": ["made/create_slab.md", FORMATION_ENERGY_PATH, VACANCY_PATH]},
    {"query": 'NOT "relax', "paths": ["espresso/examples/relax.py"]},
    {"query": "", "paths": []},
]


def test_read_files(content_path):
    text_by_path = read_files(content_path)
    assert list(text_by_path) == FILE_PATHS
    assert text_by_path["espresso/README.md"] == (content_path / "espresso/README.md").read_text()


def test_read_files_without_content(tmp_path):
    assert read_files(tmp_path / "content") == {}


@pytest.mark.parametrize("case", FOLDER_LISTING_CASES)
def test_get_folder_listing(case, content_path):
    assert get_folder_listing(read_files(content_path), case["path"], case["row_limit"]).splitlines() == case["rows"]


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_find_files(case, content_path):
    assert find_files(create_search_table(read_files(content_path)), case["query"]) == case["paths"]
