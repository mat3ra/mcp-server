from mat3ra.standata.materials import Materials


def get_material(query: str) -> dict:
    """
    Returns the Standata material whose name, filename or source id (mp-..., 2dm-...) equals the query; raises
    with the candidate names when there is no exact match or more than one.
    """
    matches = [
        material
        for filename, material in zip(Materials.get_names(), Materials.get_as_list())
        if query in (filename, material["name"], material["external"]["id"])
    ]
    if len(matches) != 1:
        candidates = [material["name"] for material in matches or Materials.get_by_name(query)]
        raise ValueError(f"'{query}' matches {len(matches)} Standata materials exactly. Candidates: {candidates}")
    return matches[0]
