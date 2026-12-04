from importlib.metadata import distributions
from pathlib import Path

from mcp.server.fastmcp.resources import TextResource

from .server import app
from .utils.pages import find_pages, get_folder_listing, read_pages

# The folders content.yml lists, each under its `served_as` name, copied here by scripts/build_content.sh.
CONTENT_PATH = Path(__file__).parent / "content"
# Written by scripts/build_content.sh: one line per repository the pages were copied from, "<name> <commit>".
SOURCES_FILE_NAME = "sources.txt"
SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100

PAGE_BY_PATH = read_pages(CONTENT_PATH)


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
    Searches the examples and docs this server carries for every word of query in title, text or code; returns path,
    title and first paragraph, title matches first.
    """
    pages = find_pages(PAGE_BY_PATH, query)
    rows = [f"{page['path']}: {page['title']} | {page['description']}" for page in pages[:SEARCH_ROW_LIMIT]]
    if len(pages) > SEARCH_ROW_LIMIT:
        rows.append(f"... {SEARCH_ROW_LIMIT} of {len(pages)} pages shown: add words to the query to narrow them.")
    return "\n".join(rows)


@app.tool()
def read_doc(path: str = "") -> str:
    """
    Reads the examples and docs this server carries: a folder lists its sub-folders and pages, a page returns its text
    and code; "" lists the sources with their commits.
    """
    path = path.strip("/")
    if path in PAGE_BY_PATH:
        return PAGE_BY_PATH[path]["text"]
    folder_path = path
    while folder_path and not any(page_path.startswith(f"{folder_path}/") for page_path in PAGE_BY_PATH):
        folder_path = folder_path.rpartition("/")[0]
    if folder_path != path:
        raise ValueError(
            f"'{path}' is not in the library. '{folder_path}' holds:\n"
            + get_folder_listing(PAGE_BY_PATH, folder_path, FOLDER_ROW_LIMIT)
        )
    listing = get_folder_listing(PAGE_BY_PATH, path, FOLDER_ROW_LIMIT)
    return listing if path or not PAGE_BY_PATH else f"{get_source_line(CONTENT_PATH)}\n{listing}"


def create_resource(path: str) -> TextResource:
    """
    Returns the page as a Markdown resource at mat3ra://<path>, named by its title, with read_doc's text.
    """
    return TextResource(
        uri=f"mat3ra://{path}",
        name=PAGE_BY_PATH[path]["title"],
        description=PAGE_BY_PATH[path]["description"],
        mime_type="text/markdown",
        text=PAGE_BY_PATH[path]["text"],
    )


for page_path in PAGE_BY_PATH:
    app.add_resource(create_resource(page_path))
