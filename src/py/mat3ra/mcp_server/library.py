import json
from collections import Counter
from itertools import groupby
from pathlib import Path

from mcp.server.fastmcp.resources import TextResource

from .server import app

EXAMPLES_FOLDER = Path("examples")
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


def read_page(notebook_path: Path, folder: Path) -> dict:
    """
    Returns the notebook's path (folder name, then file path without suffix), title (first "# " line), first paragraph
    of prose, and text.
    """
    cells = json.loads(notebook_path.read_text())["cells"]
    markdown = "\n\n".join(get_cell_text(cell) for cell in cells if cell["cell_type"] == "markdown")
    lines = [line.strip() for line in markdown.splitlines()]
    paragraphs = groupby(lines, key=lambda line: bool(line) and not line.startswith(("#", "<")))
    return {
        "path": f"{folder.name}/{notebook_path.relative_to(folder).with_suffix('').as_posix()}",
        "title": next((line[2:] for line in lines if line.startswith("# ")), notebook_path.stem),
        "description": next((" ".join(paragraph) for is_prose, paragraph in paragraphs if is_prose), ""),
        "text": "\n\n".join(get_cell_text(cell) for cell in cells),
    }


def read_pages(folder: Path) -> dict[str, dict]:
    """
    Returns the page of every notebook under the folder by its path; none when the folder does not exist.
    """
    pages = [read_page(notebook_path, folder) for notebook_path in sorted(folder.rglob("*.ipynb"))]
    return {page["path"]: page for page in pages}


PAGE_BY_PATH = read_pages(EXAMPLES_FOLDER)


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


def get_matching_line(page: dict, words: list[str]) -> str:
    """
    Returns the line of the page's text holding the most of the words, other than the title line unless it alone does.
    """
    lines = [line.strip() for line in page["text"].splitlines()]
    return max(
        lines,
        key=lambda line: (
            any(word in line.casefold() for word in words),
            line != f"# {page['title']}",
            sum(word in line.casefold() for word in words),
        ),
    )


@app.tool()
def search_docs(query: str) -> str:
    """
    Searches Mat3ra's examples (worked notebooks of mat3ra-made, mat3ra-standata and mat3ra-api-client; reproductions
    of published structures and simulations, searchable by author or material) for every word of query in title, text
    or code; returns path, title and matching line, title matches first. Search before writing any Python that uses
    mat3ra packages, then read the page with read_doc.
    """
    words = query.casefold().split()
    pages = [page for page in PAGE_BY_PATH.values() if all(word in page["text"].casefold() for word in words)]
    pages.sort(key=lambda page: -sum(word in page["title"].casefold() for word in words))
    rows = [f"{page['path']}: {page['title']} | {get_matching_line(page, words)}" for page in pages[:SEARCH_ROW_LIMIT]]
    if len(pages) > SEARCH_ROW_LIMIT:
        rows.append(f"... {len(pages) - SEARCH_ROW_LIMIT} more pages: add words to the query to narrow them.")
    return "\n".join(rows)


@app.tool()
def read_doc(path: str = "") -> str:
    """
    Reads Mat3ra's examples (worked notebooks of mat3ra-made, mat3ra-standata and mat3ra-api-client; reproductions of
    published structures and simulations): a folder lists its sub-folders and pages, a page returns its text and code;
    "" is the root. Read the example before writing any Python that uses mat3ra packages; search_docs finds it.
    """
    path = path.strip("/").removesuffix(".ipynb")
    if path in PAGE_BY_PATH:
        return get_page_text(path)
    folder_path = path
    while folder_path and not any(page_path.startswith(f"{folder_path}/") for page_path in PAGE_BY_PATH):
        folder_path = folder_path.rpartition("/")[0]
    if folder_path != path:
        raise ValueError(f"'{path}' is not in the library. '{folder_path}' holds:\n{get_folder_listing(folder_path)}")
    return get_folder_listing(path)


def create_resource(path: str) -> TextResource:
    """
    Returns the page as a Markdown resource at mat3ra://<path>, named by its title, with read_doc's text.
    """
    return TextResource(
        uri=f"mat3ra://{path}", name=PAGE_BY_PATH[path]["title"], mime_type="text/markdown", text=get_page_text(path)
    )


for page_path in PAGE_BY_PATH:
    app.add_resource(create_resource(page_path))
