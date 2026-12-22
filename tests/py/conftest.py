from unittest.mock import MagicMock

import mat3ra.notebooks as notebooks
import pytest
from mat3ra.api_client import APIClient

TEXT_BY_PATH = {
    "espresso/README.md": "# Quantum ESPRESSO tools\n\nScripts that prepare pw.x inputs.\n",
    "espresso/examples/relax.py": "# Moves the atoms to their lowest-energy positions with pw.x.\nprint('done')\n",
    "made/create_slab.md": "# Create a slab\n\nCreate a slab from a bulk material.\n\n"
    "```python\nhelp(create_slab)\n```\n",
    "made/specific_examples/vacancy_boron_nitride.md": "# Vacancy in boron nitride\n\nA vacancy in h-BN.\n",
    "made/specific_examples/vacancy_boron_nitride_formation_energy.md": "# Formation energy of the defect\n",
}
# The tools the server has whatever its credential source, besides those of api-client.
EXAMPLE_TOOL_NAMES = {"search_examples", "read_examples"}


@pytest.fixture
def notebooks_content(monkeypatch):
    """
    mat3ra-notebooks serving the files of TEXT_BY_PATH, as it serves its Markdown notebooks and Python files.
    """
    monkeypatch.setattr(notebooks, "TEXT_BY_PATH", TEXT_BY_PATH)


@pytest.fixture
def client(monkeypatch):
    """
    Mocked API client returned by APIClient.authenticate.
    """
    client = MagicMock(host="platform.mat3ra.com", port=443, secure=True)
    monkeypatch.setattr(APIClient, "authenticate", MagicMock(return_value=client))
    return client
