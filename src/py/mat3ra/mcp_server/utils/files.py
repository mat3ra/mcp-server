import re
import sqlite3
from collections import Counter
from pathlib import Path

MIME_TYPE_BY_SUFFIX = {".md": "text/markdown", ".py": "text/x-python"}


def read_files(content_path: Path) -> dict[str, str]:
    """
    Returns the text of every non-blank file in content_path with a suffix of MIME_TYPE_BY_SUFFIX, by its path there.
    """
    file_paths = sorted(path for path in content_path.rglob("*") if path.suffix in MIME_TYPE_BY_SUFFIX)
    text_by_path = {path.relative_to(content_path).as_posix(): path.read_text(encoding="utf-8") for path in file_paths}
    return {path: text for path, text in text_by_path.items() if text.strip()}


def get_folder_listing(text_by_path: dict[str, str], path: str, row_limit: int) -> str:
    """
    Returns the folder's sub-folders with their file count, then its files.
    """
    prefix = f"{path}/" if path else ""
    relative_paths = [file_path[len(prefix) :] for file_path in text_by_path if file_path.startswith(prefix)]
    file_count_by_subfolder = Counter(
        relative_path.split("/")[0] for relative_path in relative_paths if "/" in relative_path
    )
    rows = [f"{prefix}{name}/ (files: {count})" for name, count in file_count_by_subfolder.items()]
    rows += [prefix + relative_path for relative_path in relative_paths if "/" not in relative_path]
    if len(rows) > row_limit:
        rows = rows[:row_limit] + [f"... rows not shown: {len(rows) - row_limit}; narrow them with search_examples."]
    return "\n".join(rows)


def create_search_table(text_by_path: dict[str, str]) -> sqlite3.Connection:
    """
    Returns an in-memory SQLite full-text table of the files, their path and text, for find_files.
    """
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE VIRTUAL TABLE files USING fts5(path, text)")
    connection.executemany("INSERT INTO files VALUES (?, ?)", text_by_path.items())
    return connection


def find_files(search_table: sqlite3.Connection, query: str) -> list[str]:
    """
    Returns the paths of the files whose path or text holds any word of query, best match first; a word in the path
    counts five times one in the text.
    """
    # Each word quoted, so FTS5 operators such as OR and NOT are searched as words; no words gives "", matching nothing.
    match = '"' + '" OR "'.join(re.findall(r"\w+", query)) + '"'
    rows = search_table.execute("SELECT path FROM files WHERE files MATCH ? ORDER BY bm25(files, 5.0, 1.0)", (match,))
    return [path for (path,) in rows]
