import json
from unittest.mock import MagicMock

import pytest
from mat3ra.api_client import APIClient

CELLS_BY_NOTEBOOK_PATH = {
    "api-examples/other/materials_designer/create_slab": [
        {"cell_type": "markdown", "source": ""},
        {"cell_type": "markdown", "source": "# Create a slab\n\nCreate a slab from a bulk material."},
        {"cell_type": "code", "source": "from mat3ra.made.tools.helpers import create_slab\n\nhelp(create_slab)"},
    ],
    "api-examples/other/materials_designer/specific_examples/Introduction": [
        {
            "cell_type": "markdown",
            "source": "# Specific Examples\n\nStructures and simulations from publications.\n\n"
            "| [Vacancy in h-BN](vacancy_boron_nitride.ipynb) |",
        }
    ],
    "api-examples/other/materials_designer/specific_examples/vacancy_boron_nitride": [
        {
            "cell_type": "markdown",
            "source": "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022. Its formation "
            "energy is in the simulation.",
        },
        {"cell_type": "code", "source": "from mat3ra.made.tools.helpers import create_vacancy\n\nhelp(create_vacancy)"},
    ],
    "api-examples/other/materials_designer/specific_examples/vacancy_boron_nitride_SIMULATION": [
        {
            "cell_type": "markdown",
            "source": "# Formation energy of the defect\n\n> The QPOD database, 2022.\n\nComputes the energy of the vacancy in h-BN.",
        },
        {"cell_type": "code", "source": "from mat3ra.api_client import APIClient\n\nclient = APIClient.authenticate()"},
    ],
}
TEXT_BY_FILE_PATH = {
    "espresso-tools/README.md": "# Quantum ESPRESSO tools\n\nScripts that prepare pw.x inputs.",
    "espresso-tools/relax.py": "# Relaxes a structure with pw.x.\nprint('relax')\n",
    "espresso-tools/__init__.py": "",
    "api-examples/.commit": "a6e0756418e562c32f22904cc3ad771d02c34626\n",
    "espresso-tools/.commit": "0123456789abcdef0123456789abcdef01234567\n",
}


@pytest.fixture
def content_path(tmp_path):
    """
    A content folder of two repositories, as scripts/build_content.sh writes it: the notebooks of
    CELLS_BY_NOTEBOOK_PATH and the files of TEXT_BY_FILE_PATH, the commit of each repository among them.
    """
    text_by_file_path = {
        **{f"{path}.ipynb": json.dumps({"cells": cells}) for path, cells in CELLS_BY_NOTEBOOK_PATH.items()},
        **TEXT_BY_FILE_PATH,
    }
    for path, text in text_by_file_path.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text)
    return tmp_path


@pytest.fixture
def client(monkeypatch):
    """
    Mocked API client returned by APIClient.authenticate.
    """
    client = MagicMock(host="platform.mat3ra.com", port=443, secure=True)
    monkeypatch.setattr(APIClient, "authenticate", MagicMock(return_value=client))
    return client
