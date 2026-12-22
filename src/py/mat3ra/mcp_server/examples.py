import mat3ra.notebooks as notebooks
from mat3ra.api_client.mcp import READ

from .annotations import ANNOTATIONS_BY_OPERATION_TYPE
from .server import app
from .utils import get_folder_listing, get_source_line

SEARCH_ROW_LIMIT = 10
# The example tools read the files this server carries and change nothing.
EXAMPLE_TOOL_ANNOTATIONS = ANNOTATIONS_BY_OPERATION_TYPE[READ]


@app.tool(title="Search the examples", annotations=EXAMPLE_TOOL_ANNOTATIONS)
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


@app.tool(title="Read the examples", annotations=EXAMPLE_TOOL_ANNOTATIONS)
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
