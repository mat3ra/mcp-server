from collections import Counter
from importlib.metadata import distributions
from itertools import groupby
from pathlib import Path, PurePosixPath

from .notebook import read_notebook

NOTEBOOK_SUFFIX = ".ipynb"
# "<repository name> <commit>" for each repository the pages were taken from, one per line.
COMMITS_FILE_NAME = ".commits"
SIMULATION_SUFFIX = "_SIMULATION"
INTRODUCTION_NAME = "Introduction"


def read_markdown(markdown: str) -> tuple[str, str]:
    """
    Returns a Markdown file as its prose and its text.
    """
    return markdown, markdown


def read_python(code: str) -> tuple[str, str]:
    """
    Returns a Python file as no prose, so that its title is its file name, and its text.
    """
    return "", code


# The prose (where a page's title and first paragraph are found) and text of each file served, by its suffix.
READER_BY_SUFFIX = {NOTEBOOK_SUFFIX: read_notebook, ".md": read_markdown, ".py": read_python}


def read_page(file_path: PurePosixPath, content: str) -> dict:
    """
    Returns the file's path (a notebook's without its suffix), title (first "# " line of prose), first paragraph of
    prose, and text, also casefolded for search.
    """
    markdown, text = READER_BY_SUFFIX[file_path.suffix](content)
    lines = [line.strip() for line in markdown.splitlines()]
    paragraphs = groupby(lines, key=lambda line: bool(line) and not line.startswith(("#", "<", ">")))
    return {
        "path": file_path.as_posix().removesuffix(NOTEBOOK_SUFFIX),
        "title": next((line[2:] for line in lines if line.startswith("# ")), file_path.stem),
        "description": next((" ".join(paragraph) for is_prose, paragraph in paragraphs if is_prose), ""),
        "text": text,
        "casefolded_text": text.casefold(),
    }


def read_pages(content_path: Path) -> dict[str, dict]:
    """
    Returns the page of every file in content_path that READER_BY_SUFFIX reads, by its path; none when there is no
    such folder. Pages with no text are left out.
    """
    file_paths = sorted(path for path in content_path.rglob("*") if path.suffix in READER_BY_SUFFIX)
    pages = [read_page(path.relative_to(content_path), path.read_text(encoding="utf-8")) for path in file_paths]
    return {page["path"]: page for page in pages if page["text"].strip()}


def get_source_line(content_path: Path) -> str:
    """
    Returns each repository in content_path with the commit its pages were taken from, then the installed mat3ra-*
    packages with their versions.
    """
    sources = (content_path / COMMITS_FILE_NAME).read_text().splitlines()
    packages = sorted(
        {
            f"{distribution.name} {distribution.version}"
            for distribution in distributions()
            if distribution.name.startswith("mat3ra-")
        }
    )
    return "; ".join([*sources, ", ".join(packages)])


def get_page_text(page_by_path: dict[str, dict], path: str) -> str:
    """
    Returns the page's text, after a line naming its companion (structure X, simulation X_SIMULATION) if it has one.
    """
    companion_path = (
        path.removesuffix(SIMULATION_SUFFIX) if path.endswith(SIMULATION_SUFFIX) else path + SIMULATION_SUFFIX
    )
    companion = page_by_path.get(companion_path)
    companion_line = f"Companion: {companion_path} ({companion['title']})\n\n" if companion else ""
    return companion_line + page_by_path[path]["text"]


def get_folder_listing(page_by_path: dict[str, dict], path: str, row_limit: int) -> str:
    """
    Returns the folder's sub-folders with page count and introduction, then its pages with title and first paragraph.
    """
    prefix = f"{path}/" if path else ""
    relative_paths = [page_path[len(prefix) :] for page_path in page_by_path if page_path.startswith(prefix)]
    page_count_by_subfolder = Counter(
        relative_path.split("/")[0] for relative_path in relative_paths if "/" in relative_path
    )
    rows = [
        f"{prefix}{name}/ ({count} pages): "
        + page_by_path.get(f"{prefix}{name}/{INTRODUCTION_NAME}", {}).get("description", "")
        for name, count in page_count_by_subfolder.items()
    ] + [
        f"{prefix}{relative_path}: {page_by_path[prefix + relative_path]['title']} | "
        + page_by_path[prefix + relative_path]["description"]
        for relative_path in relative_paths
        if "/" not in relative_path
    ]
    if len(rows) > row_limit:
        rows = rows[:row_limit] + [f"... {len(rows) - row_limit} more rows: narrow them with search_examples."]
    return "\n".join(rows)


def find_pages(page_by_path: dict[str, dict], query: str) -> list[dict]:
    """
    Returns the pages holding every word of query in title, text or code, title matches first, introductions last.
    """
    words = set(query.casefold().split())
    pages = [page for page in page_by_path.values() if all(word in page["casefolded_text"] for word in words)]
    pages.sort(
        key=lambda page: (
            -sum(word in page["title"].casefold() for word in words),
            page["path"].endswith(INTRODUCTION_NAME),
        )
    )
    return pages
