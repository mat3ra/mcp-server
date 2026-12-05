from importlib.metadata import distributions
from pathlib import Path

from mcp.server.fastmcp.resources import FileResource

from .server import app
from .utils.files import MIME_TYPE_BY_SUFFIX, create_search_table, read_files

# The folders content.yml lists, each under its `served_as` name, copied here by scripts/build_content.py.
CONTENT_PATH = Path(__file__).parent / "content"
# Written by scripts/build_content.py: one line per repository the files were copied from, "<name> <commit>".
SOURCES_FILE_NAME = "sources.txt"

TEXT_BY_PATH = read_files(CONTENT_PATH)
SEARCH_TABLE = create_search_table(TEXT_BY_PATH)


def get_source_line(content_path: Path) -> str:
    """
    Returns each repository in content_path with the commit its files were taken from, then the installed mat3ra-*
    packages with their versions.
    """
    sources = (content_path / SOURCES_FILE_NAME).read_text().splitlines()
    packages = sorted(
        {
            f"{distribution.name} {distribution.version}"
            for distribution in distributions()
            if distribution.name.startswith("mat3ra-")
        }
    )
    return "; ".join([*sources, ", ".join(packages)])


def create_resource(path: str) -> FileResource:
    """
    Returns the file at path in CONTENT_PATH as the resource mat3ra://<path>.
    """
    return FileResource(
        uri=f"mat3ra://{path}",
        path=CONTENT_PATH.resolve() / path,
        mime_type=MIME_TYPE_BY_SUFFIX[Path(path).suffix],
    )


for file_path in TEXT_BY_PATH:
    app.add_resource(create_resource(file_path))
