from collections import Counter
from pathlib import Path

MIME_TYPE_BY_SUFFIX = {".md": "text/markdown", ".py": "text/x-python"}


def read_pages(content_path: Path) -> dict[str, str]:
    """
    Returns the text of every non-blank file in content_path with a suffix of MIME_TYPE_BY_SUFFIX, by its path there.
    """
    file_paths = sorted(path for path in content_path.rglob("*") if path.suffix in MIME_TYPE_BY_SUFFIX)
    text_by_path = {path.relative_to(content_path).as_posix(): path.read_text(encoding="utf-8") for path in file_paths}
    return {path: text for path, text in text_by_path.items() if text.strip()}


def get_folder_listing(text_by_path: dict[str, str], path: str, row_limit: int) -> str:
    """
    Returns the folder's sub-folders with their page count, then its files.
    """
    prefix = f"{path}/" if path else ""
    relative_paths = [page_path[len(prefix) :] for page_path in text_by_path if page_path.startswith(prefix)]
    page_count_by_subfolder = Counter(path.split("/")[0] for path in relative_paths if "/" in path)
    rows = [f"{prefix}{name}/ (pages: {count})" for name, count in page_count_by_subfolder.items()]
    rows += [prefix + relative_path for relative_path in relative_paths if "/" not in relative_path]
    if len(rows) > row_limit:
        rows = rows[:row_limit] + [f"... rows not shown: {len(rows) - row_limit}; narrow them with search_examples."]
    return "\n".join(rows)


def find_pages(text_by_path: dict[str, str], query: str) -> list[str]:
    """
    Returns the paths of the files whose path or text holds every word of query, more of them in the path first.
    """
    words = set(query.casefold().split())
    paths = [path for path, text in text_by_path.items() if all(word in f"{path}\n{text}".casefold() for word in words)]
    return sorted(paths, key=lambda path: -sum(word in path.casefold() for word in words))
