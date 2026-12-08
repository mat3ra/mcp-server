import pytest
from mat3ra.mcp_server.material import get_standata_material, save_material

GALLIUM_ARSENIDE_NAME = "GaAs, Gallium Arsenide, FCC (F-43m) 3D (Bulk), mp-2534"
NICKEL_NAME = "Ni, Nickel, FCC (Fm-3m) 3D (Bulk), mp-23"
SILICON_NAME = "Si, Silicon, FCC (Fd-3m) 3D (Bulk), mp-149"
GET_MATERIAL_CASES = [
    {"query": GALLIUM_ARSENIDE_NAME, "name": GALLIUM_ARSENIDE_NAME},
    {"query": "mp-2534", "name": GALLIUM_ARSENIDE_NAME},
    {"query": "GaAs", "name": GALLIUM_ARSENIDE_NAME},
    {"query": "nickel", "name": NICKEL_NAME},
    {"query": "Ni", "name": NICKEL_NAME},
    {"query": "silicon", "name": SILICON_NAME},
]
SAVED_GALLIUM_ARSENIDE = {
    **get_standata_material(GALLIUM_ARSENIDE_NAME),
    "_id": "material-id",
    "owner": {"slug": "account-slug"},
}


@pytest.mark.parametrize("case", GET_MATERIAL_CASES)
def test_get_standata_material(case):
    assert get_standata_material(case["query"])["name"] == case["name"]


def test_get_standata_material_ambiguous():
    with pytest.raises(ValueError, match="TiN, Titanium Nitride"):
        get_standata_material("TiN")


def test_save_material(client):
    client.my_account.id = "account-id"
    client.materials.list.return_value = [SAVED_GALLIUM_ARSENIDE]

    assert save_material("mp-2534") == {
        "material_id": "material-id",
        "name": GALLIUM_ARSENIDE_NAME,
        "page_url": "https://platform.mat3ra.com/account-slug/materials/material-id",
    }
    client.materials.create.assert_not_called()
