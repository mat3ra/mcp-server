import re
from collections import Counter
from itertools import accumulate, groupby
from pathlib import Path, PurePosixPath

from .notebook import get_python_block, read_notebook

FRONT_MATTER_PATTERN = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
# Every file is served as Markdown.
MARKDOWN_BY_SUFFIX = {".ipynb": read_notebook, ".md": str, ".py": get_python_block}


def get_prose_lines(markdown: str) -> list[str]:
    """
    Returns the stripped lines of markdown outside its ``` fences and its leading YAML front matter.
    """
    lines = [line.strip() for line in FRONT_MATTER_PATTERN.sub("", markdown).splitlines()]
    fence_counts = accumulate(line.startswith("```") for line in lines)
    return [
        line for line, fence_count in zip(lines, fence_counts) if fence_count % 2 == 0 and not line.startswith("```")
    ]


def read_page(file_path: PurePosixPath, content: str) -> dict:
    """
    Returns the file's path, title (first "# " line of prose, else its file name), first paragraph of prose, and text,
    also casefolded for search.
    """
    text = MARKDOWN_BY_SUFFIX[file_path.suffix](content)
    lines = get_prose_lines(text)
    paragraphs = groupby(lines, key=lambda line: bool(line) and not line.startswith(("#", "<", ">")))
    return {
        "path": file_path.as_posix(),
        "title": next((line[2:] for line in lines if line.startswith("# ")), file_path.stem),
        "description": next((" ".join(paragraph) for is_prose, paragraph in paragraphs if is_prose), ""),
        "text": text,
        "casefolded_text": text.casefold(),
    }


def read_pages(content_path: Path) -> dict[str, dict]:
    """
    Returns the page of every file in content_path that MARKDOWN_BY_SUFFIX reads, by its path; none when there is no
    such folder. Blank files are left out.
    """
    file_paths = sorted(path for path in content_path.rglob("*") if path.suffix in MARKDOWN_BY_SUFFIX)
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
    rows = [f"{prefix}{name}/ ({count} pages)" for name, count in page_count_by_subfolder.items()] + [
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
    Returns the pages holding every word of query in title, text or code, title matches first.
    """
    words = set(query.casefold().split())
    pages = [page for page in page_by_path.values() if all(word in page["casefolded_text"] for word in words)]
    pages.sort(key=lambda page: -sum(word in page["title"].casefold() for word in words))
    return pages
