import json
import os
import tarfile
from collections import Counter
from itertools import groupby
from pathlib import PurePosixPath
from urllib.request import urlopen

from mcp.server.fastmcp.resources import TextResource

from .server import app

ARCHIVE_URL = "https://github.com/mat3ra/api-examples/archive/{commit}.tar.gz"
EXAMPLES_COMMIT = os.environ.get("MAT3RA_EXAMPLES_COMMIT", "main")
NOTEBOOK_FOLDER = "/other/materials_designer/"
DOWNLOAD_TIMEOUT_SECONDS = 60
SIMULATION_SUFFIX = "_SIMULATION"
INTRODUCTION_NAME = "Introduction"
SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100


def get_cell_text(cell: dict) -> str:
    """
    Returns a markdown cell as it is, a code cell in a Python fence.
    """
    source = "".join(cell["source"])
    return source if cell["cell_type"] == "markdown" else f"```python\n{source}\n```"


def read_page(notebook_path: PurePosixPath, notebook: bytes) -> dict:
    """
    Returns the notebook's path ("examples", then its file path in the folder without suffix), title (first "# " line),
    first paragraph of prose, and text, also casefolded for search. Blank cells are left out.
    """
    cells = [cell for cell in json.loads(notebook)["cells"] if "".join(cell["source"]).strip()]
    markdown = "\n\n".join(get_cell_text(cell) for cell in cells if cell["cell_type"] == "markdown")
    lines = [line.strip() for line in markdown.splitlines()]
    text = "\n\n".join(get_cell_text(cell) for cell in cells)
    paragraphs = groupby(lines, key=lambda line: bool(line) and not line.startswith(("#", "<", ">")))
    return {
        "path": f"examples/{notebook_path.with_suffix('').as_posix()}",
        "title": next((line[2:] for line in lines if line.startswith("# ")), notebook_path.stem),
        "description": next((" ".join(paragraph) for is_prose, paragraph in paragraphs if is_prose), ""),
        "text": text,
        "casefolded_text": text.casefold(),
    }


def read_pages(commit: str) -> dict[str, dict]:
    """
    Returns the page of every notebook in other/materials_designer of api-examples at the commit, by its path.
    """
    with (
        urlopen(ARCHIVE_URL.format(commit=commit), timeout=DOWNLOAD_TIMEOUT_SECONDS) as response,
        tarfile.open(fileobj=response, mode="r|gz") as archive,
    ):
        notebook_by_path = {
            PurePosixPath(member.name.partition(NOTEBOOK_FOLDER)[2]): archive.extractfile(member).read()
            for member in archive
            if member.isfile() and NOTEBOOK_FOLDER in member.name and member.name.endswith(".ipynb")
        }
    pages = [read_page(notebook_path, notebook) for notebook_path, notebook in sorted(notebook_by_path.items())]
    return {page["path"]: page for page in pages}


PAGE_BY_PATH = {}


def get_page_text(path: str) -> str:
    """
    Returns the page's text, after a line naming its companion (structure X, simulation X_SIMULATION) if it has one.
    """
    companion_path = (
        path.removesuffix(SIMULATION_SUFFIX) if path.endswith(SIMULATION_SUFFIX) else path + SIMULATION_SUFFIX
    )
    companion = PAGE_BY_PATH.get(companion_path)
    companion_line = f"Companion: {companion_path} ({companion['title']})\n\n" if companion else ""
    return companion_line + PAGE_BY_PATH[path]["text"]


def get_folder_listing(path: str) -> str:
    """
    Returns the folder's sub-folders with page count and introduction, then its pages with title and first paragraph.
    """
    prefix = f"{path}/" if path else ""
    relative_paths = [page_path[len(prefix) :] for page_path in PAGE_BY_PATH if page_path.startswith(prefix)]
    page_count_by_subfolder = Counter(
        relative_path.split("/")[0] for relative_path in relative_paths if "/" in relative_path
    )
    rows = [
        f"{prefix}{name}/ ({count} pages): "
        + PAGE_BY_PATH.get(f"{prefix}{name}/{INTRODUCTION_NAME}", {}).get("description", "")
        for name, count in page_count_by_subfolder.items()
    ] + [
        f"{prefix}{relative_path}: {PAGE_BY_PATH[prefix + relative_path]['title']} | "
        + PAGE_BY_PATH[prefix + relative_path]["description"]
        for relative_path in relative_paths
        if "/" not in relative_path
    ]
    if len(rows) > FOLDER_ROW_LIMIT:
        rows = rows[:FOLDER_ROW_LIMIT] + [
            f"... {len(rows) - FOLDER_ROW_LIMIT} more rows: narrow them with search_docs."
        ]
    return "\n".join(rows)


@app.tool()
def search_docs(query: str) -> str:
    """
    Searches Mat3ra's examples (worked notebooks of mat3ra-made, mat3ra-standata and mat3ra-api-client; reproductions
    of published structures and simulations, searchable by author or material) for every word of query in title, text
    or code; returns path, title and first paragraph, title matches first.
    """
    words = set(query.casefold().split())
    pages = [page for page in PAGE_BY_PATH.values() if all(word in page["casefolded_text"] for word in words)]
    pages.sort(
        key=lambda page: (
            -sum(word in page["title"].casefold() for word in words),
            page["path"].endswith(INTRODUCTION_NAME),
        )
    )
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
        return get_page_text(path)
    folder_path = path
    while folder_path and not any(page_path.startswith(f"{folder_path}/") for page_path in PAGE_BY_PATH):
        folder_path = folder_path.rpartition("/")[0]
    if folder_path != path:
        raise ValueError(f"'{path}' is not in the library. '{folder_path}' holds:\n{get_folder_listing(folder_path)}")
    source_line = "" if path else f"Examples of mat3ra/api-examples at {EXAMPLES_COMMIT}\n\n"
    return source_line + get_folder_listing(path)


def create_resource(path: str) -> TextResource:
    """
    Returns the page as a Markdown resource at mat3ra://<path>, named by its title, with read_doc's text.
    """
    return TextResource(
        uri=f"mat3ra://{path}",
        name=PAGE_BY_PATH[path]["title"],
        description=PAGE_BY_PATH[path]["description"],
        mime_type="text/markdown",
        text=get_page_text(path),
    )


def add_pages() -> None:
    """
    Reads the pages of api-examples at the commit MAT3RA_EXAMPLES_COMMIT names, main when unset, each also a resource.
    """
    PAGE_BY_PATH.update(read_pages(os.environ.get("MAT3RA_EXAMPLES_COMMIT", "main")))
    for page_path in PAGE_BY_PATH:
        app.add_resource(create_resource(page_path))
