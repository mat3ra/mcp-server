from importlib.metadata import distributions
from pathlib import Path

import mat3ra.notebooks as notebooks
from mcp.server.fastmcp.resources import TextResource

MIME_TYPE_BY_SUFFIX = {".md": "text/markdown", ".py": "text/x-python"}
FOLDER_ROW_LIMIT = 100


def create_resource(path: str) -> TextResource:
    """
    Returns the file at path in mat3ra-notebooks as the resource mat3ra://<path>, titled by its first heading.
    """
    return TextResource(
        uri=f"mat3ra://{path}",
        title=notebooks.get_title(path) or None,
        mime_type=MIME_TYPE_BY_SUFFIX[Path(path).suffix],
        text=notebooks.TEXT_BY_PATH[path],
    )


def get_source_line() -> str:
    """
    Returns the installed mat3ra-* packages with their versions; mat3ra-notebooks among them holds the examples.
    """
    packages = sorted(
        {
            f"{distribution.name} {distribution.version}"
            for distribution in distributions()
            if distribution.name.startswith("mat3ra-")
        }
    )
    return ", ".join(packages)


def get_folder_listing(path: str) -> str:
    """
    Returns the folder's sub-folders with their file count, then its files, at most FOLDER_ROW_LIMIT rows.
    """
    rows = notebooks.list_folder(path)
    if len(rows) > FOLDER_ROW_LIMIT:
        rows = rows[:FOLDER_ROW_LIMIT] + [
            f"... rows not shown: {len(rows) - FOLDER_ROW_LIMIT}; narrow them with search_examples."
        ]
    return "\n".join(rows)
