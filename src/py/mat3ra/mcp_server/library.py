import ast
import json
import os
import shlex
import tarfile
from collections import Counter
from itertools import groupby
from pathlib import PurePosixPath
from urllib.request import urlopen

from mcp.server.fastmcp.resources import TextResource

from .server import app

ARCHIVE_URL = "https://github.com/mat3ra/api-examples/archive/{commit}.tar.gz"
NOTEBOOK_FOLDER = "/other/materials_designer/"
DOWNLOAD_TIMEOUT_SECONDS = 60
SIMULATION_SUFFIX = "_SIMULATION"
INTRODUCTION_NAME = "Introduction"
SEARCH_ROW_LIMIT = 10
FOLDER_ROW_LIMIT = 100
REQUIREMENT_BY_MODULE = {
    "mat3ra.notebooks_utils": "mat3ra-notebooks-utils[jupyterlite]",
    "mat3ra.made": "mat3ra-made[tools]",
    "mat3ra.api_client": "mat3ra-api-client[tools]",
}
# A plotly figure shown outside a browser needs nbformat, which no mat3ra package requires.
NBFORMAT_IMPORTS = ("plotly", "plot_strain_vs_area")


def get_cell_text(cell: dict) -> str:
    """
    Returns a markdown cell as it is, a code cell in a Python fence.
    """
    source = "".join(cell["source"])
    return source if cell["cell_type"] == "markdown" else f"```python\n{source}\n```"


def read_settings(cells: list[dict]) -> dict[str, dict]:
    """
    Returns the top-level assignments of a literal to an UPPER_CASE name in the code cells, by name: the default, the
    comment after it on its line, the cell's index and the value's node.
    """
    setting_by_name = {}
    for cell_index, cell in enumerate(cells):
        source = "".join(cell["source"])
        for node in ast.parse(source).body if cell["cell_type"] == "code" else []:
            if not (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "").isupper()):
                continue
            try:
                default = ast.literal_eval(node.value)
            except ValueError:
                continue
            line_end = source.encode().split(b"\n")[node.end_lineno - 1][node.end_col_offset :].decode()
            setting_by_name[node.targets[0].id] = {
                "default": default,
                "comment": line_end.partition("#")[2].strip(),
                "cell_index": cell_index,
                "value": node.value,
            }
    return setting_by_name


def read_page(notebook_path: PurePosixPath, notebook: bytes) -> dict:
    """
    Returns the notebook's path ("examples", then its file path in the folder without suffix), title (first "# " line),
    first paragraph of prose, text, also casefolded for search, cells and settings. Blank cells are left out.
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
        "settings": read_settings(cells),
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
    and its settings with defaults and comments if it has any.
    """
    companion_path = (
        path.removesuffix(SIMULATION_SUFFIX) if path.endswith(SIMULATION_SUFFIX) else path + SIMULATION_SUFFIX
    )
    companion = PAGE_BY_PATH.get(companion_path)
    companion_line = f"Companion: {companion_path} ({companion['title']})\n\n" if companion else ""
    setting_lines = [
        f"{name} = {setting['default']!r}  # {setting['comment']}".removesuffix("  # ")
        for name, setting in PAGE_BY_PATH[path]["settings"].items()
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


def get_code_with_settings(page: dict, settings: dict) -> dict[int, str]:
    """
    Returns the code of the page's code cells by index, each given setting's value in place of its default.
    """
    setting_by_name = page["settings"]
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
    # The last setting is replaced first, so that the positions of those before it still hold.
    for name in reversed([name for name in setting_by_name if name in settings]):
        default, value, node = setting_by_name[name]["default"], settings[name], setting_by_name[name]["value"]
        if not isinstance(value, (float, int) if isinstance(default, float) else type(default)):
            raise ValueError(
                f"{name} takes {type(default).__name__} values like its default {default!r}, not {value!r}."
            )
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


def get_requirements(codes: list[str]) -> list[str]:
    """
    Returns the pip requirements of the mat3ra packages the code imports, and nbformat where it shows a plotly figure.
    """
    nodes = [node for code in codes for node in ast.walk(ast.parse(code))]
    imported_names = {alias.name for node in nodes if isinstance(node, ast.Import) for alias in node.names} | {
        f"{node.module}.{alias.name}" for node in nodes if isinstance(node, ast.ImportFrom) for alias in node.names
    }
    modules = {".".join(name.split(".")[:2]) for name in imported_names if name.startswith("mat3ra.")}
    nbformat = ["nbformat"] if any(word in name for name in imported_names for word in NBFORMAT_IMPORTS) else []
    return sorted(REQUIREMENT_BY_MODULE.get(module, module.replace(".", "-")) for module in modules) + nbformat


@app.tool()
def get_script(path: str, settings: dict = {}) -> str:
    """
    Returns a notebook of Mat3ra's examples as one Python script to save and run on the user's computer: a header with
    what to pip install, how to run it and the settings used, then the notebook's cells inside async def main(), text as
    comments. settings, e.g. {"MATERIAL_NAME": "Germanium"}, replace the defaults read_doc lists. The server runs none
    of it.
    """
    page = PAGE_BY_PATH[path]
    code_by_cell_index = get_code_with_settings(page, settings)
    setting_lines = [
        f"#     {name} = {value!r}"
        for name, value in ({name: setting["default"] for name, setting in page["settings"].items()} | settings).items()
    ]
    header = [
        f"# {page['title']} ({path} of Mat3ra's examples)",
        "# Install: " + shlex.join(["pip", "install", *get_requirements(list(code_by_cell_index.values()))]),
        f"# Run: python {path.rpartition('/')[2]}.py",
        "# Settings:",
        *setting_lines,
    ]
    body = [
        indent_code(code_by_cell_index[cell_index])
        if cell_index in code_by_cell_index
        else "\n".join(f"    # {line}" for line in "".join(cell["source"]).splitlines())
        for cell_index, cell in enumerate(page["cells"])
    ] + ([] if code_by_cell_index else ["    pass"])
    return (
        "\n".join(header)
        + "\n\nimport asyncio\n\n\nasync def main():\n"
        + "\n\n".join(body)
        + "\n\n\nasyncio.run(main())\n"
    )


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
