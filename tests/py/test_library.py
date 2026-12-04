import ast
import asyncio
import io
import json
import tarfile
from unittest.mock import MagicMock

import pytest

from mat3ra.mcp_server import library
from mat3ra.mcp_server.library import create_resource, get_script, read_doc, search_docs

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
        {
            "cell_type": "code",
            "source": "from mat3ra.notebooks_utils.packages import install_packages\n\n"
            'await install_packages("made")\n\nMILLER_INDICES = [0, 0, 1]  # of the surface\nTHICKNESS = 3\n'
            "VACUUM = 10.0  # angstrom",
        },
        {"cell_type": "markdown", "source": "## Plot"},
        {
            "cell_type": "code",
            "source": "from mat3ra.notebooks_utils.ipython.plot._plotly import render_figure\n\n"
            'LABEL = f"Slab {THICKNESS}"\nDESCRIPTION = """A slab\n    of nickel – 10 Å"""  # in the plot\nUSE_ORTHOGONAL_C = True\n'
            "THICKNESS = 4",
        },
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
    {
        "path": "examples/create_slab",
        "text": "Settings (get_script sets them):\nMILLER_INDICES = [0, 0, 1]\nVACUUM = 10.0\n"
        "DESCRIPTION = 'A slab\\n    of nickel – 10 Å'\nUSE_ORTHOGONAL_C = True\nTHICKNESS = 4\n\n# Create a slab",
    },
]
SLAB_SCRIPT_HEADER = (
    "# Create a slab (examples/create_slab of Mat3ra's examples)\n"
    "# Install: pip install 'mat3ra-notebooks-utils[all]' nbformat\n"
    "# Run: python create_slab.py\n# Settings:\n#     MILLER_INDICES = [0, 0, 1]\n"
)
GET_SCRIPT_CASES = [
    {
        "path": "examples/create_slab.ipynb",
        "settings": {},
        "header": SLAB_SCRIPT_HEADER + "#     VACUUM = 10.0\n#     DESCRIPTION = 'A slab\\n    of nickel – 10 Å'\n"
        "#     USE_ORTHOGONAL_C = True\n#     THICKNESS = 4\n\n",
    },
    {
        "path": "examples/create_slab",
        "settings": {"THICKNESS": 5, "VACUUM": 12, "DESCRIPTION": "A thick slab", "USE_ORTHOGONAL_C": False},
        "header": SLAB_SCRIPT_HEADER + "#     VACUUM = 12\n#     DESCRIPTION = 'A thick slab'\n"
        "#     USE_ORTHOGONAL_C = False\n#     THICKNESS = 5\n\n",
    },
]
GET_SCRIPT_ERROR_CASES = [
    {
        "path": "examples/create_slab",
        "settings": {"THICKNES": 5},
        "error": "THICKNES: not settings of examples/create_slab. "
        "Its settings: MILLER_INDICES, VACUUM, DESCRIPTION, USE_ORTHOGONAL_C, THICKNESS.",
    },
    {"path": "examples/create_slap", "settings": {}, "error": "'examples/create_slap' is not in the library. "},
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
def examples(monkeypatch):
    """
    The library built from an api-examples archive of the four notebooks of CELLS_BY_PATH, a file that is not a notebook
    in their folder and a notebook outside it; returns the patched urlopen.
    """
    content_by_name = {
        f"other/materials_designer/{path}.ipynb": json.dumps({"cells": cells}).encode()
        for path, cells in CELLS_BY_PATH.items()
    } | {"other/materials_designer/__init__.py": b"", "other/stray.ipynb": json.dumps({"cells": []}).encode()}
    archive_file = io.BytesIO()
    with tarfile.open(fileobj=archive_file, mode="w:gz") as archive:
        for name, content in content_by_name.items():
            member = tarfile.TarInfo(f"api-examples-{EXAMPLES_COMMIT}/{name}")
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))
    urlopen = MagicMock(return_value=io.BytesIO(archive_file.getvalue()))
    monkeypatch.setattr(library, "urlopen", urlopen)
    monkeypatch.setattr(library, "PAGE_BY_PATH", library.read_pages(EXAMPLES_COMMIT))
    return urlopen


def test_read_pages(examples):
    examples.assert_called_once_with(
        f"https://github.com/mat3ra/api-examples/archive/{EXAMPLES_COMMIT}.tar.gz",
        timeout=library.DOWNLOAD_TIMEOUT_SECONDS,
    )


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


@pytest.mark.parametrize("case", GET_SCRIPT_CASES)
def test_get_script(case, examples):
    script = get_script(case["path"], case["settings"])
    compile(script, "create_slab.py", "exec")
    cell_nodes = [
        node
        for cell in CELLS_BY_PATH["create_slab"]
        if cell["cell_type"] == "code"
        for node in ast.parse(cell["source"]).body
    ]
    last_assignment_by_name = {node.targets[0].id: node for node in cell_nodes if isinstance(node, ast.Assign)}
    for name, value in case["settings"].items():
        last_assignment_by_name[name].value = ast.Constant(value)

    assert script.startswith(case["header"])
    assert "\n    # ## Plot\n" in script
    assert ast.dump(ast.Module(ast.parse(script).body[-2].body, [])) == ast.dump(ast.Module(cell_nodes, []))


@pytest.mark.parametrize("case", GET_SCRIPT_ERROR_CASES)
def test_get_script_error(case, examples):
    with pytest.raises(ValueError) as error:
        get_script(case["path"], case["settings"])
    assert str(error.value).startswith(case["error"])
