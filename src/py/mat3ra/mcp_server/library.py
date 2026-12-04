from pathlib import Path

from mcp.server.fastmcp.resources import TextResource

from .server import app
from .utils.content import find_pages, get_folder_listing, get_page_text, get_source_line, read_pages

# The paths content.yml lists, each under its repository's name, put here by scripts/build_content.sh.
CONTENT_PATH = Path(__file__).parent / "content"
SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100

PAGE_BY_PATH = read_pages(CONTENT_PATH)


@app.tool()
def search_examples(query: str) -> str:
    """
    Searches Mat3ra's examples (worked notebooks of mat3ra-made, mat3ra-standata and mat3ra-api-client; reproductions
    of published structures and simulations, searchable by author or material) for every word of query in title, text
    or code; returns path, title and first paragraph, title matches first.
    """
    pages = find_pages(PAGE_BY_PATH, query)
    rows = [f"{page['path']}: {page['title']} | {page['description']}" for page in pages[:SEARCH_ROW_LIMIT]]
    if len(pages) > SEARCH_ROW_LIMIT:
        rows.append(f"... {len(pages) - SEARCH_ROW_LIMIT} more pages: add words to the query to narrow them.")
    return "\n".join(rows)


@app.tool()
def read_doc(path: str = "") -> str:
    """
    Reads Mat3ra's examples (worked notebooks of mat3ra-made, mat3ra-standata and mat3ra-api-client; reproductions of
    published structures and simulations): a folder lists its sub-folders and pages, a page returns its text and code;
    "" is the root.
    """
    path = path.strip("/").removesuffix(".ipynb")
    if path in PAGE_BY_PATH:
        return get_page_text(PAGE_BY_PATH, path)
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
        text=get_page_text(PAGE_BY_PATH, path),
    )


for page_path in PAGE_BY_PATH:
    app.add_resource(create_resource(page_path))
