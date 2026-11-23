import pytest

from mat3ra.mcp_server.material import get_material

GALLIUM_ARSENIDE_NAME = "GaAs, Gallium Arsenide, FCC (F-43m) 3D (Bulk), mp-2534"


@pytest.mark.parametrize("query", [GALLIUM_ARSENIDE_NAME, "mp-2534"])
def test_get_material(query):
    assert get_material(query)["name"] == GALLIUM_ARSENIDE_NAME


def test_get_material_ambiguous():
    with pytest.raises(ValueError, match="TiN, Titanium Nitride"):
        get_material("TiN")
