from importlib.metadata import distributions
from pathlib import Path

from mcp.server.fastmcp.resources import FileResource

from .server import app
from .utils.pages import MIME_TYPE_BY_SUFFIX, find_pages, get_folder_listing, read_pages

# The folders content.yml lists, each under its `served_as` name, copied here by scripts/build_content.sh.
CONTENT_PATH = Path(__file__).parent / "content"
# Written by scripts/build_content.sh: one line per repository the pages were copied from, "<name> <commit>".
SOURCES_FILE_NAME = "sources.txt"
SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100

TEXT_BY_PATH = read_pages(CONTENT_PATH)


def get_source_line(content_path: Path) -> str:
    """
    Returns each repository in content_path with the commit its pages were taken from, then the installed mat3ra-*
    packages with their versions.
    """
    sources = (content_path / SOURCES_FILE_NAME).read_text().splitlines()
    packages = sorted(
        {
            f"{distribution.name} {distribution.version}"
            for distribution in distributions()
            if distribution.name.startswith("mat3ra-")
        }
    )
    return "; ".join([*sources, ", ".join(packages)])


@app.tool()
def search_examples(query: str) -> str:
    """
    Searches the examples and docs this server carries for files whose path or text holds every word of query; returns
    their paths, those with more of the words in the path first.
    """
    paths = find_pages(TEXT_BY_PATH, query)
    rows = paths[:SEARCH_ROW_LIMIT]
    if len(paths) > SEARCH_ROW_LIMIT:
        rows.append(f"... pages not shown: {len(paths) - SEARCH_ROW_LIMIT}; add words to the query to narrow them.")
    return "\n".join(rows)


@app.tool()
def read_doc(path: str = "") -> str:
    """
    Reads the examples and docs this server carries: a file returns its text, a folder lists its sub-folders and files;
    "" lists the sources with their commits, then the top folders.
    """
    path = path.strip("/")
    if path in TEXT_BY_PATH:
        return TEXT_BY_PATH[path]
    folder_path = path
    while folder_path and not any(page_path.startswith(f"{folder_path}/") for page_path in TEXT_BY_PATH):
        folder_path = folder_path.rpartition("/")[0]
    if folder_path != path:
        raise ValueError(
            f"'{path}' is not in the library. '{folder_path}' holds:\n"
            + get_folder_listing(TEXT_BY_PATH, folder_path, FOLDER_ROW_LIMIT)
        )
    listing = get_folder_listing(TEXT_BY_PATH, path, FOLDER_ROW_LIMIT)
    return listing if path or not TEXT_BY_PATH else f"{get_source_line(CONTENT_PATH)}\n{listing}"


def create_resource(path: str) -> FileResource:
    """
    Returns the file at path in CONTENT_PATH as the resource mat3ra://<path>.
    """
    return FileResource(
        uri=f"mat3ra://{path}",
        path=CONTENT_PATH.resolve() / path,
        mime_type=MIME_TYPE_BY_SUFFIX[Path(path).suffix],
    )


for page_path in TEXT_BY_PATH:
    app.add_resource(create_resource(page_path))
