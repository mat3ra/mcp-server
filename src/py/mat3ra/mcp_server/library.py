from .content import CONTENT_PATH, SEARCH_TABLE, TEXT_BY_PATH, get_source_line
from .server import app
from .utils.files import find_files, get_folder_listing

SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100


@app.tool()
def search_examples(query: str) -> str:
    """
    Searches the examples and docs this server carries for files whose path or text holds any word of query; returns
    their paths, best match first, a word in the path counting more than one in the text.
    """
    paths = find_files(SEARCH_TABLE, query)
    rows = paths[:SEARCH_ROW_LIMIT]
    if len(paths) > SEARCH_ROW_LIMIT:
        rows.append(
            f"... files not shown: {len(paths) - SEARCH_ROW_LIMIT}; they rank lower, and more specific words move the "
            "wanted file up."
        )
    return "\n".join(rows)


@app.tool()
def read_example(path: str = "") -> str:
    """
    Reads the examples and docs this server carries: a file returns its text, a folder lists its sub-folders and files;
    "" lists the sources with their commits, then the top folders.
    """
    path = path.strip("/")
    if path in TEXT_BY_PATH:
        return TEXT_BY_PATH[path]
    folder_path = path
    while folder_path and not any(file_path.startswith(f"{folder_path}/") for file_path in TEXT_BY_PATH):
        folder_path = folder_path.rpartition("/")[0]
    if folder_path != path:
        raise ValueError(
            f"'{path}' is not in the library. '{folder_path}' holds:\n"
            + get_folder_listing(TEXT_BY_PATH, folder_path, FOLDER_ROW_LIMIT)
        )
    listing = get_folder_listing(TEXT_BY_PATH, path, FOLDER_ROW_LIMIT)
    return listing if path or not TEXT_BY_PATH else f"{get_source_line(CONTENT_PATH)}\n{listing}"
