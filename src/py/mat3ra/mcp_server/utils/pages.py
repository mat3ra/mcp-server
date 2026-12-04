import json
import re
from collections import Counter
from itertools import accumulate, groupby
from pathlib import Path

FRONT_MATTER_PATTERN = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
FENCE_MARKERS = ("```", "~~~")
# CommonMark: a line indented by four spaces or a tab is code, not prose.
INDENTED_CODE_PREFIXES = ("    ", "\t")
NOT_PROSE_PREFIXES = ("#", "<", ">", "!!!")


def get_python_block(source: str) -> str:
    """
    Returns Python source in a Markdown fence.
    """
    return f"```python\n{source.rstrip()}\n```"


def get_cell_text(cell: dict) -> str:
    """
    Returns a markdown cell as it is, a code cell in a Python fence.
    """
    source = "".join(cell["source"])
    return source if cell["cell_type"] == "markdown" else get_python_block(source)


def read_notebook(notebook_json: str) -> str:
    """
    Returns the notebook as Markdown. Blank cells are left out.
    """
    cells = [cell for cell in json.loads(notebook_json)["cells"] if "".join(cell["source"]).strip()]
    return "\n\n".join(get_cell_text(cell) for cell in cells)


MARKDOWN_READER_BY_SUFFIX = {".ipynb": read_notebook, ".md": str, ".py": get_python_block}


def is_prose_line(line: str) -> bool:
    """
    Returns whether the stripped line is prose: not blank and not a heading, HTML, a quote or an admonition.
    """
    return bool(line) and not line.startswith(NOT_PROSE_PREFIXES)


def get_prose_lines(markdown: str) -> list[str]:
    """
    Returns the stripped lines of markdown outside its ``` and ~~~ fences and its leading YAML front matter; an
    indented line is returned blank.
    """
    lines = [
        "" if line.startswith(INDENTED_CODE_PREFIXES) else line.strip()
        for line in FRONT_MATTER_PATTERN.sub("", markdown).splitlines()
    ]
    fence_counts = accumulate(line.startswith(FENCE_MARKERS) for line in lines)
    return [
        line
        for line, fence_count in zip(lines, fence_counts)
        if fence_count % 2 == 0 and not line.startswith(FENCE_MARKERS)
    ]


def read_page(file_path: Path, content: str) -> dict:
    """
    Returns the file's path, title (first "# " line of prose, else its file name), first paragraph of prose, and text;
    path and text casefolded together for search.
    """
    text = MARKDOWN_READER_BY_SUFFIX[file_path.suffix](content)
    lines = get_prose_lines(text)
    return {
        "path": file_path.as_posix(),
        "title": next((line[2:] for line in lines if line.startswith("# ")), file_path.stem),
        "description": next(
            (" ".join(paragraph) for is_prose, paragraph in groupby(lines, is_prose_line) if is_prose), ""
        ),
        "text": text,
        "search_text": f"{file_path.as_posix()}\n{text}".casefold(),
    }


def get_page_row(page: dict) -> str:
    """
    Returns the page's path and title, then its first paragraph of prose when it has one.
    """
    return " | ".join(filter(None, [f"{page['path']}: {page['title']}", page["description"]]))


def read_pages(content_path: Path) -> dict[str, dict]:
    """
    Returns the page of every file in content_path that MARKDOWN_READER_BY_SUFFIX reads, by its path; none when there
    is no such folder. Blank files are left out.
    """
    file_paths = sorted(path for path in content_path.rglob("*") if path.suffix in MARKDOWN_READER_BY_SUFFIX)
    content_by_path = {path.relative_to(content_path): path.read_text(encoding="utf-8") for path in file_paths}
    pages = [read_page(path, content) for path, content in content_by_path.items() if content.strip()]
    return {page["path"]: page for page in pages}


def get_folder_listing(page_by_path: dict[str, dict], path: str, row_limit: int) -> str:
    """
    Returns the folder's sub-folders with their page count, then its pages with title and first paragraph.
    """
    prefix = f"{path}/" if path else ""
    relative_paths = [page_path[len(prefix) :] for page_path in page_by_path if page_path.startswith(prefix)]
    page_count_by_subfolder = Counter(
        relative_path.split("/")[0] for relative_path in relative_paths if "/" in relative_path
    )
    rows = [f"{prefix}{name}/ (pages: {count})" for name, count in page_count_by_subfolder.items()] + [
        get_page_row(page_by_path[prefix + relative_path])
        for relative_path in relative_paths
        if "/" not in relative_path
    ]
    if len(rows) > row_limit:
        rows = rows[:row_limit] + [f"... rows not shown: {len(rows) - row_limit}; narrow them with search_examples."]
    return "\n".join(rows)


def find_pages(page_by_path: dict[str, dict], query: str) -> list[dict]:
    """
    Returns the pages holding every word of query in path, title, text or code, title matches first.
    """
    words = set(query.casefold().split())
    pages = [page for page in page_by_path.values() if all(word in page["search_text"] for word in words)]
    pages.sort(key=lambda page: -sum(word in page["title"].casefold() for word in words))
    return pages
