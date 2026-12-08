from mat3ra.api_client.constants import build_base_url
from mat3ra.api_client.tools.material import get_or_create_material
from mat3ra.made.material import Material
from mat3ra.standata.materials import Materials

from .credentials import credential_source
from .server import app


@app.tool()
def get_standata_material(query: str) -> dict:
    """
    Returns the Standata material whose name, filename, id, formula or common name is query, or raises with candidates.
    """
    matches = [
        material
        for filename, material in zip(Materials.get_names(), Materials.get_as_list())
        if query in (filename, material["name"], material["external"]["id"])
    ] or [
        material
        for material in Materials.get_as_list()
        if query.casefold() in material["name"].casefold().split(", ")[:2]
    ]
    if len(matches) != 1:
        candidates = [material["name"] for material in Materials.get_by_name(query)]
        raise ValueError(f"'{query}' matches {len(matches)} Standata materials exactly. Candidates: {candidates}")
    return matches[0]


@app.tool()
def save_material(query: str) -> dict:
    """
    Saves get_standata_material(query) to the account, reusing an identical one;
    returns material_id for create_job, name, URL.
    """
    client = credential_source.get_api_client()
    material = get_or_create_material(client, Material.create(get_standata_material(query)), client.my_account.id)
    material_path = f"/{material['owner']['slug']}/materials/{material['_id']}"
    return {
        "material_id": material["_id"],
        "name": material["name"],
        "page_url": build_base_url(client.host, client.port, client.secure, material_path),
    }
