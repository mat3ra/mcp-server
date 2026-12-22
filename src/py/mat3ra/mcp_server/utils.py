from importlib.metadata import distributions
from pathlib import Path

import mat3ra.notebooks as notebooks
from mcp.server.fastmcp.resources import TextResource
from mcp.types import ToolAnnotations

MIME_TYPE_BY_SUFFIX = {".md": "text/markdown", ".py": "text/x-python"}
FOLDER_ROW_LIMIT = 100
# The words of a tool's name that say what it does. A tool that only reads can run without asking the user; one that
# writes asks first. A new tool with neither kind of word has to be added here: see get_tool_annotations.
READING_WORDS = {"list", "get", "read", "search", "build"}
WRITING_WORDS = {"create", "update", "delete", "copy", "import", "move", "submit", "terminate", "login"}


def get_tool_title(name: str) -> str:
    """
    Returns the name of a tool as a client shows it to a person: "jobs_read_file" as "Jobs read file".
    """
    return name.replace("_", " ").capitalize()


def get_tool_annotations(name: str) -> ToolAnnotations:
    """
    Returns whether the tool only reads or also writes, told by the words of its name; raises for a name that says
    neither, or both.
    """
    words = set(name.split("_"))
    is_reading, is_writing = bool(words & READING_WORDS), bool(words & WRITING_WORDS)
    if is_reading == is_writing:
        raise ValueError(f"'{name}' does not say whether the tool reads or writes: name its verb in utils.py.")
    return ToolAnnotations(readOnlyHint=is_reading, destructiveHint=is_writing)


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
