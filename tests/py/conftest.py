from unittest.mock import MagicMock

import pytest
from mat3ra.api_client import APIClient


@pytest.fixture
def client(monkeypatch):
    """
    Mocked API client returned by APIClient.authenticate.
    """
    client = MagicMock(host="platform.mat3ra.com", port=443, secure=True)
    monkeypatch.setattr(APIClient, "authenticate", MagicMock(return_value=client))
    return client
