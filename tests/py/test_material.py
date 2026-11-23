import pytest

from mat3ra.mcp_server.material import get_material, save_material

GALLIUM_ARSENIDE_NAME = "GaAs, Gallium Arsenide, FCC (F-43m) 3D (Bulk), mp-2534"
SAVED_GALLIUM_ARSENIDE = {
    **get_material(GALLIUM_ARSENIDE_NAME),
    "_id": "material-id",
    "owner": {"slug": "account-slug"},
}


@pytest.mark.parametrize("query", [GALLIUM_ARSENIDE_NAME, "mp-2534"])
def test_get_material(query):
    assert get_material(query)["name"] == GALLIUM_ARSENIDE_NAME


def test_get_material_ambiguous():
    with pytest.raises(ValueError, match="TiN, Titanium Nitride"):
        get_material("TiN")


def test_save_material(client):
    client.my_account.id = "account-id"
    client.materials.list.return_value = [SAVED_GALLIUM_ARSENIDE]

    assert save_material("mp-2534") == {
        "material_id": "material-id",
        "name": GALLIUM_ARSENIDE_NAME,
        "page_url": "https://platform.mat3ra.com/account-slug/materials/material-id",
    }
    client.materials.create.assert_not_called()
