from unittest.mock import MagicMock

import pytest
from mat3ra.api_client import APIClient

TEXT_BY_FILE_PATH = {
    "made/create_slab.md": "# Create a slab\n\nCreate a slab from a bulk material.\n\n"
    "```python\nhelp(create_slab)\n```\n",
    "made/specific_examples/vacancy_boron_nitride.md": "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in "
    "Bertoldo et al. 2022. Its formation energy is in the simulation.\n\n```python\nhelp(create_vacancy)\n```\n",
    "made/specific_examples/vacancy_boron_nitride_formation_energy.md": "# Formation energy of the defect\n\n"
    "Computes the energy of the vacancy in h-BN.\n",
    "espresso/README.md": "# Quantum ESPRESSO tools\n\nScripts that prepare pw.x inputs.\n",
    "espresso/examples/relax.py": "# Moves the atoms to their lowest-energy positions with pw.x.\nprint('done')\n",
    "espresso/__init__.py": "",
    "sources.txt": "api-examples a6e0756418e562c32f22904cc3ad771d02c34626\n"
    "espresso-tools 0123456789abcdef0123456789abcdef01234567\n",
}


@pytest.fixture
def content_path(tmp_path):
    """
    A content folder of two repositories (api-examples served as made, espresso-tools served as espresso) as
    scripts/build_content.py writes it, notebooks converted to Markdown: the files of TEXT_BY_FILE_PATH.
    """
    for path, text in TEXT_BY_FILE_PATH.items():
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
