import ast
import json
import os
import tarfile
from collections import Counter
from functools import partial
from itertools import groupby
from pathlib import PurePosixPath
from urllib.request import urlopen

from mcp.server.fastmcp.resources import FunctionResource

from .server import app

ARCHIVE_URL = "https://github.com/mat3ra/api-examples/archive/{commit}.tar.gz"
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


def read_settings(cells: list[dict]) -> dict[str, dict]:
    """
    Returns the top-level assignments of a literal to an UPPER_CASE name in the code cells, by name in source order: the
    default, the cell's index and the value's node. A name assigned more than once is set by its last assignment.
    """
    setting_by_name = {}
    for cell_index, cell in enumerate(cells):
        source = "".join(cell["source"])
        for node in ast.parse(source).body if cell["cell_type"] == "code" else []:
            if not (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "").isupper()):
                continue
            try:
                default = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
            setting_by_name.pop(node.targets[0].id, None)
            setting_by_name[node.targets[0].id] = {"default": default, "cell_index": cell_index, "value": node.value}
    return setting_by_name


def read_page(notebook_path: PurePosixPath, notebook: bytes) -> dict:
    """
    Returns the notebook's path ("examples", then its file path in the folder without suffix), title (first "# " line),
    first paragraph of prose, text, also casefolded for search, and cells. Blank cells are left out.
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
        "cells": cells,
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
    Returns the page's text, after a line naming its companion (structure X, simulation X_SIMULATION) if it has one
    and its settings with defaults if it has any.
    """
    companion_path = (
        path.removesuffix(SIMULATION_SUFFIX) if path.endswith(SIMULATION_SUFFIX) else path + SIMULATION_SUFFIX
    )
    companion = PAGE_BY_PATH.get(companion_path)
    companion_line = f"Companion: {companion_path} ({companion['title']})\n\n" if companion else ""
    setting_lines = [
        f"{name} = {setting['default']!r}" for name, setting in read_settings(PAGE_BY_PATH[path]["cells"]).items()
    ]
    settings_block = "Settings (get_script sets them):\n" + "\n".join(setting_lines) + "\n\n" if setting_lines else ""
    return companion_line + settings_block + PAGE_BY_PATH[path]["text"]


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
    return get_folder_listing(path)


def get_code_with_settings(page: dict, setting_by_name: dict[str, dict], settings: dict) -> dict[int, str]:
    """
    Returns the code of the page's code cells by index, each given setting's value in place of its default.
    """
    unknown_names = sorted(settings.keys() - setting_by_name.keys())
    if unknown_names:
        raise ValueError(
            f"{', '.join(unknown_names)}: not settings of {page['path']}. Its settings: {', '.join(setting_by_name)}."
        )
    lines_by_cell_index = {
        cell_index: "".join(cell["source"]).encode().split(b"\n")
        for cell_index, cell in enumerate(page["cells"])
        if cell["cell_type"] == "code"
    }
    # Reversed source order: a value is replaced before those above it, so their positions still hold.
    for name in reversed([name for name in setting_by_name if name in settings]):
        value, node = settings[name], setting_by_name[name]["value"]
        lines = lines_by_cell_index[setting_by_name[name]["cell_index"]]
        lines[node.lineno - 1 : node.end_lineno] = [
            lines[node.lineno - 1][: node.col_offset]
            + repr(value).encode()
            + lines[node.end_lineno - 1][node.end_col_offset :]
        ]
    return {cell_index: b"\n".join(lines).decode() for cell_index, lines in lines_by_cell_index.items()}


def indent_code(code: str) -> str:
    """
    Returns the code indented one level, except the lines that continue a multi-line string, so that it stays as it is.
    """
    string_line_numbers = {
        line_number
        for node in ast.walk(ast.parse(code))
        if isinstance(node, (ast.Constant, ast.JoinedStr))
        for line_number in range(node.lineno + 1, node.end_lineno + 1)
    }
    return "\n".join(
        line if line_number in string_line_numbers else f"    {line}"
        for line_number, line in enumerate(code.split("\n"), 1)
    )


@app.tool()
def get_script(path: str, settings: dict = {}) -> str:
    """
    Returns a notebook of Mat3ra's examples as one Python script to save and run on the user's computer: a header with
    what to pip install, how to run it and the settings used, then the notebook's cells inside async def main(), text as
    comments. settings, e.g. {"MATERIAL_NAME": "Germanium"}, replace the defaults read_doc lists, each value as given.
    The server runs none of it.
    """
    path = path.strip("/").removesuffix(".ipynb")
    if path not in PAGE_BY_PATH:
        raise ValueError(f"'{path}' is not a notebook. {read_doc(path)}")
    page = PAGE_BY_PATH[path]
    setting_by_name = read_settings(page["cells"])
    code_by_cell_index = get_code_with_settings(page, setting_by_name, settings)
    setting_lines = [
        f"#     {name} = {value!r}"
        for name, value in ({name: setting["default"] for name, setting in setting_by_name.items()} | settings).items()
    ]
    header = [
        f"# {page['title']} ({path} of Mat3ra's examples)",
        "# Install: pip install 'mat3ra-notebooks-utils[all]' nbformat",
        f"# Run: python {path.rpartition('/')[2]}.py",
        "# Settings:",
        *setting_lines,
    ]
    body = [
        indent_code(code_by_cell_index[cell_index])
        if cell_index in code_by_cell_index
        else "\n".join(f"    # {line}" for line in "".join(cell["source"]).splitlines())
        for cell_index, cell in enumerate(page["cells"])
    ] + ([] if any(ast.parse(code).body for code in code_by_cell_index.values()) else ["    pass"])
    return (
        "\n".join(header)
        + "\n\nimport asyncio\n\n\nasync def main():\n"
        + "\n\n".join(body)
        + "\n\n\nasyncio.run(main())\n"
    )


def create_resource(path: str) -> FunctionResource:
    """
    Returns the page as a Markdown resource at mat3ra://<path>, named by its title, with read_doc's text when read.
    """
    return FunctionResource(
        uri=f"mat3ra://{path}",
        name=PAGE_BY_PATH[path]["title"],
        description=PAGE_BY_PATH[path]["description"],
        mime_type="text/markdown",
        fn=partial(get_page_text, path),
    )


def add_pages() -> None:
    """
    Reads the pages of api-examples at the commit MAT3RA_EXAMPLES_COMMIT names, main when unset, each also a resource.
    """
    PAGE_BY_PATH.update(read_pages(os.environ.get("MAT3RA_EXAMPLES_COMMIT", "main")))
    for page_path in PAGE_BY_PATH:
        app.add_resource(create_resource(page_path))
