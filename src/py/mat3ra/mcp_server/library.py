from importlib.metadata import distributions

import mat3ra.notebooks as notebooks

from .server import app

SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100


def get_source_line() -> str:
    """
    Returns the installed mat3ra-* packages with their versions; mat3ra-notebooks among them holds the examples.
    """
    packages = sorted(
        {
            f"{distribution.name} {distribution.version}"
            for distribution in distributions()
            if distribution.name.startswith("mat3ra-")
        }
    )
    return ", ".join(packages)


def get_folder_listing(path: str) -> str:
    """
    Returns the folder's sub-folders with their file count, then its files, at most FOLDER_ROW_LIMIT rows.
    """
    rows = notebooks.list_folder(path)
    if len(rows) > FOLDER_ROW_LIMIT:
        rows = rows[:FOLDER_ROW_LIMIT] + [
            f"... rows not shown: {len(rows) - FOLDER_ROW_LIMIT}; narrow them with search_examples."
        ]
    return "\n".join(rows)


@app.tool()
def search_examples(query: str) -> str:
    """
    Searches the example files this server carries for those whose path or text holds any word of query; returns
    their paths with their titles, best match first, a word in the path counting more than one in the text.
    """
    files = notebooks.find_files(query)
    rows = [f"{path} — {title}" if title else path for path, title in files[:SEARCH_ROW_LIMIT]]
    if len(files) > SEARCH_ROW_LIMIT:
        rows.append(
            f"... files not shown: {len(files) - SEARCH_ROW_LIMIT}; they rank lower, and more specific words move the "
            "wanted file up."
        )
    return "\n".join(rows)


@app.tool()
def read_examples(path: str = "") -> str:
    """
    Reads the example files this server carries: a file returns its text, a folder lists its sub-folders and files;
    "" lists the package versions, mat3ra-notebooks among them, then the top folders.
    """
    path = path.strip("/")
    if path in notebooks.TEXT_BY_PATH:
        return notebooks.TEXT_BY_PATH[path]
    folder_path = path
    while folder_path and not notebooks.list_folder(folder_path):
        folder_path = folder_path.rpartition("/")[0]
    if folder_path != path:
        raise ValueError(f"'{path}' is not in the library. '{folder_path}' holds:\n" + get_folder_listing(folder_path))
    listing = get_folder_listing(path)
    return listing if path else f"{get_source_line()}\n{listing}"
